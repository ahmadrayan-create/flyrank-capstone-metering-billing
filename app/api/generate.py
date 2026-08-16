# app/api/generate.py
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlmodel import Session
from app.database import get_session
from app.models import Tenant
from app.schemas import GenerateRequest, GenerateResponse
from app.services.meter import MeterService
from app.services.quota import QuotaService

# Removed redundant prefix="/v1" since main.py scopes it under /v1
router = APIRouter(tags=["Generation"])

@router.post("/generate", response_model=GenerateResponse)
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

    # 2. Record granular usage events idempotently so CostService can sum them up accurately
    meter_svc.record(tenant.id, "api_call", 1, f"{idempotency_key}:call")
    
    if body.input_tokens > 0:
        meter_svc.record(tenant.id, "input_token", body.input_tokens, f"{idempotency_key}:in")
    if body.output_tokens > 0:
        meter_svc.record(tenant.id, "output_token", body.output_tokens, f"{idempotency_key}:out")
    if body.cached_input_tokens > 0:
        meter_svc.record(tenant.id, "cached_input_token", body.cached_input_tokens, f"{idempotency_key}:cache")
    if body.reasoning_tokens > 0:
        meter_svc.record(tenant.id, "reasoning_token", body.reasoning_tokens, f"{idempotency_key}:reason")

    response_text = f"Simulated response for: '{body.prompt}'"

    return GenerateResponse(
        status="success",
        tenant_id=tenant.id,
        processed_tokens=total_tokens,
        response=response_text,
    )