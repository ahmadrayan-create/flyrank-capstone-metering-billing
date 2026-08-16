from fastapi import HTTPException, status
from sqlmodel import select, func
from app.models import UsageEvent, Tenant, PlanName
from app.config import settings

class QuotaService:
    def __init__(self, session):
        self.session = session

    def check_and_consume(self, tenant: Tenant, event_type: str, quantity: int):
        used = self._current_usage(tenant.id, event_type)
        limit = self._limit(tenant.plan, event_type)

        if used + quantity > limit:
            if tenant.plan == PlanName.free:
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail={
                        "error": "quota_exceeded",
                        "message": f"Free plan limit of {limit} {event_type} reached. Upgrade to Pro.",
                        "used": used,
                        "limit": limit,
                    }
                )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "quota_exceeded",
                    "message": f"Plan limit of {limit} {event_type} exceeded.",
                    "used": used,
                    "limit": limit,
                }
            )
        return True

    def _current_usage(self, tenant_id: int, event_type: str) -> int:
        result = self.session.exec(
            select(func.coalesce(func.sum(UsageEvent.quantity), 0)).where(
                UsageEvent.tenant_id == tenant_id,
                UsageEvent.event_type == event_type,
            )
        ).one()
        return int(result)

    def _limit(self, plan: PlanName, event_type: str) -> int:
        if plan == PlanName.free:
            return settings.free_api_calls if event_type == "api_call" else settings.free_tokens
        return settings.pro_api_calls if event_type == "api_call" else settings.pro_tokens