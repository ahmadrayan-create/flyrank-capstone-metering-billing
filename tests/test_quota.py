import pytest
from fastapi import HTTPException
from sqlmodel import Session
from app.models import Tenant, PlanName, UsageEvent
from app.services.quota import QuotaService
from app.config import settings

def test_quota_boundaries(session: Session):
    tenant = Tenant(name="Quota Tenant", plan=PlanName.free)
    session.add(tenant)
    session.commit()
    session.refresh(tenant)

    quota_svc = QuotaService(session)
    limit = settings.free_api_calls

    # 1. Just under the limit (limit - 1)
    event_under = UsageEvent(
        tenant_id=tenant.id, 
        event_type="api_call", 
        quantity=limit - 1, 
        idempotency_key="key-under"
    )
    session.add(event_under)
    session.commit()

    # Should allow 1 more unit (hitting exact limit)
    assert quota_svc.check_and_consume(tenant, "api_call", 1) is True

    # 2. Record that final unit to reach the exact limit
    event_at = UsageEvent(
        tenant_id=tenant.id, 
        event_type="api_call", 
        quantity=1, 
        idempotency_key="key-at"
    )
    session.add(event_at)
    session.commit()

    # 3. Exceeding limit should raise 402 PAYMENT_REQUIRED for free tier
    with pytest.raises(HTTPException) as exc_info:
        quota_svc.check_and_consume(tenant, "api_call", 1)
    
    assert exc_info.value.status_code == 402
    assert exc_info.value.detail["error"] == "quota_exceeded"