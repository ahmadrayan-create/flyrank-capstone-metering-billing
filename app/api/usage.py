from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select, func
from app.database import get_session
from app.models import Tenant, UsageEvent, PlanName
from app.config import settings

router = APIRouter(prefix="/v1/usage", tags=["Usage & Projections"])

@router.get("/projection/{tenant_id}")
def get_usage_projection(tenant_id: int, session: Session = Depends(get_session)):
    tenant = session.get(Tenant, tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    # Calculate current usage
    api_calls = session.exec(
        select(func.coalesce(func.sum(UsageEvent.quantity), 0)).where(
            UsageEvent.tenant_id == tenant_id,
            UsageEvent.event_type == "api_call"
        )
    ).one()

    limit = settings.free_api_calls if tenant.plan == PlanName.free else settings.pro_api_calls
    remaining = max(0, limit - int(api_calls))

    return {
        "tenant_id": tenant.id,
        "plan": tenant.plan,
        "api_calls_used": int(api_calls),
        "api_calls_limit": limit,
        "remaining_calls": remaining,
        "projection_message": f"At current rates, tenant has {remaining} calls remaining before quota enforcement triggers."
    }