from sqlmodel import Session, select, func
from app.models import UsageEvent, Tenant, PlanName
from app.config import settings


def calculate_token_cost(
    input_tokens: int = 0,
    output_tokens: int = 0,
    cached_tokens: int = 0,
    reasoning_tokens: int = 0,
) -> int:
    """
    Calculate total cost in integer micro-cents using token counts and configured pricing.
    Uses pure integer arithmetic to prevent floating-point rounding errors.
    """
    input_rate = getattr(settings, "price_input_token", getattr(settings, "INPUT_TOKEN_COST_MICRO_CENTS", 1))
    output_rate = getattr(settings, "price_output_token", getattr(settings, "OUTPUT_TOKEN_COST_MICRO_CENTS", 3))
    cached_rate = getattr(settings, "price_cached_input_token", getattr(settings, "CACHED_TOKEN_COST_MICRO_CENTS", 0))
    reasoning_rate = getattr(settings, "price_reasoning_token", getattr(settings, "REASONING_TOKEN_COST_MICRO_CENTS", 2))

    total_cost = (
        (input_tokens * input_rate) +
        (output_tokens * output_rate) +
        (cached_tokens * cached_rate) +
        (reasoning_tokens * reasoning_rate)
    )
    
    return int(total_cost)


class CostService:
    def __init__(self, session: Session):
        self.session = session

    def calculate_current_cost(self, tenant_id: int) -> int:
        """Returns total cost (base fee + usage) as an integer. Never use floats."""
        tenant = self.session.get(Tenant, tenant_id)
        if not tenant:
            return 0

        # Base subscription fee (e.g., 2900 cents for $29.00 Pro plan, 0 for Free)
        base_fee = 2900 if tenant.plan == PlanName.pro else 0

        # Sum up specific token usage types
        input_tokens = self._sum_usage(tenant_id, "input_token")
        cached_input_tokens = self._sum_usage(tenant_id, "cached_input_token")
        output_tokens = self._sum_usage(tenant_id, "output_token")
        reasoning_tokens = self._sum_usage(tenant_id, "reasoning_token")

        token_cost = (
            input_tokens * getattr(settings, "price_input_token", 1)
            + cached_input_tokens * getattr(settings, "price_cached_input_token", 0)
            + output_tokens * getattr(settings, "price_output_token", 3)
            + reasoning_tokens * getattr(settings, "price_reasoning_token", 2)
        )
        
        return int(base_fee + token_cost)

    def _sum_usage(self, tenant_id: int, event_type: str) -> int:
        result = self.session.exec(
            select(func.coalesce(func.sum(UsageEvent.quantity), 0)).where(
                UsageEvent.tenant_id == tenant_id,
                UsageEvent.event_type == event_type,
            )
        ).one()
        return int(result)