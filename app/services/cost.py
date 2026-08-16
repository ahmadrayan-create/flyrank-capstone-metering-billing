# app/services/cost.py
from sqlmodel import Session, select, func
from app.models import UsageEvent, Tenant, PlanName
from app.config import settings


class CostService:
    def __init__(self, session: Session):
        self.session = session

    def calculate_current_cost(self, tenant_id: int) -> dict:
        """Calculates exact tenant costs returning a detailed breakdown dictionary in integer values."""
        tenant = self.session.get(Tenant, tenant_id)
        if not tenant:
            return {
                "tenant_id": tenant_id,
                "total_micro_cents": 0,
                "token_cost_cents": 0,
                "base_fee_cents": 0,
                "total_cost_cents": 0,
            }

        # Configurable base fee (e.g., 2900 cents for Pro plan, 0 for Free)
        base_fee_cents = 2900 if tenant.plan == PlanName.pro else 0

        # Sum up specific token usage types matching generated granular event types
        input_tokens = self._sum_usage(tenant_id, "input_token")
        cached_input_tokens = self._sum_usage(tenant_id, "cached_input_token")
        output_tokens = self._sum_usage(tenant_id, "output_token")
        reasoning_tokens = self._sum_usage(tenant_id, "reasoning_token")

        total_micro_cents = (
            (input_tokens * getattr(settings, "price_input_token", 1))
            + (cached_input_tokens * getattr(settings, "price_cached_input_token", 0))
            + (output_tokens * getattr(settings, "price_output_token", 3))
            + (reasoning_tokens * getattr(settings, "price_reasoning_token", 3))
        )

        token_cost_cents = total_micro_cents // 10000
        total_cost_cents = base_fee_cents + token_cost_cents

        return {
            "tenant_id": tenant_id,
            "total_micro_cents": total_micro_cents,
            "token_cost_cents": token_cost_cents,
            "base_fee_cents": base_fee_cents,
            "total_cost_cents": total_cost_cents,
        }

    def _sum_usage(self, tenant_id: int, event_type: str) -> int:
        result = self.session.exec(
            select(func.coalesce(func.sum(UsageEvent.quantity), 0)).where(
                UsageEvent.tenant_id == tenant_id,
                UsageEvent.event_type == event_type,
            )
        ).one()
        return int(result)