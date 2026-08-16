# app/api/usage.py
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlmodel import Session, select, func
from app.database import get_session
from app.models import Tenant, UsageEvent, PlanName
from app.config import settings
from app.services.cost import CostService

# Removed redundant prefix="/v1/usage" since main.py scopes usage under /v1
router = APIRouter(tags=["Usage & Projections"])

PLAN_LIMITS = {
    PlanName.free: settings.free_tokens,
    PlanName.pro: settings.pro_tokens,
}

@router.get("/usage")
def get_tenant_usage(
    x_tenant_id: int = Header(..., alias="X-Tenant-ID"),
    session: Session = Depends(get_session),
):
    """Retrieves cumulative aggregate usage statistics, plan limits, and accrued cost calculations."""
    tenant = session.get(Tenant, x_tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    usage_stmt = select(func.coalesce(func.sum(UsageEvent.quantity), 0)).where(
        UsageEvent.tenant_id == x_tenant_id,
        UsageEvent.event_type != "api_call"
    )
    total_used = session.exec(usage_stmt).first() or 0

    plan_limit = PLAN_LIMITS.get(tenant.plan, settings.free_tokens)
    cost_service = CostService(session)
    cost_data = cost_service.calculate_current_cost(x_tenant_id)

    return {
        "tenant_id": x_tenant_id,
        "plan": tenant.plan,
        "used_tokens": total_used,
        "token_limit": plan_limit,
        "usage_percentage": round((total_used / plan_limit) * 100, 2) if plan_limit else 0,
        "cost": cost_data,
    }


@router.get("/usage/projection/{tenant_id}")
def get_usage_projection(tenant_id: int, session: Session = Depends(get_session)):
    tenant = session.get(Tenant, tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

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