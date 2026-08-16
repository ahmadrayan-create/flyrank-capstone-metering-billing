from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlmodel import Session
from app.database import get_session
from app.models import Tenant
from app.schemas import GenerateRequest
from app.services.meter import MeterService
from app.services.quota import QuotaService
from app.services.cost import calculate_token_cost

router = APIRouter(prefix="/v1", tags=["Generation"])

@router.post("/generate")
def generate(
    body: GenerateRequest,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    tenant_id: int = Header(..., alias="X-Tenant-ID"),
    session: Session = Depends(get_session),
):
    tenant = session.get(Tenant, tenant_id)
    if not tenant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found")

    quota_svc = QuotaService(session)
    meter_svc = MeterService(session)

    total_tokens = (
        body.input_tokens
        + body.output_tokens
        + body.cached_input_tokens
        + body.reasoning_tokens
    )

    # 1. Enforce quota boundaries (triggers 402/429 if exceeded)
    quota_svc.check_and_consume(tenant, "api_call", 1)
    quota_svc.check_and_consume(tenant, "tokens", total_tokens)

    # 2. Record usage idempotently
    meter_svc.record(tenant.id, "api_call", 1, f"{idempotency_key}:call")
    meter_svc.record(tenant.id, "tokens", total_tokens, f"{idempotency_key}:tokens")

    # 3. Calculate micro-cent token cost
    cost = calculate_token_cost(
        input_tokens=body.input_tokens,
        cached_input_tokens=body.cached_input_tokens,
        output_tokens=body.output_tokens,
        reasoning_tokens=body.reasoning_tokens,
    )

    return {
        "status": "success",
        "tenant_id": tenant.id,
        "plan": tenant.plan,
        "output": f"Simulated response for: '{body.prompt}'",
        "tokens_used": total_tokens,
        "cost_micro_cents": cost,
    }