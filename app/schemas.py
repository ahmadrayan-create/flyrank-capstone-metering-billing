from pydantic import BaseModel
from typing import Optional
from app.models import PlanName

class GenerateRequest(BaseModel):
    prompt: str
    tokens: int = 100
    idempotency_key: str

class GenerateResponse(BaseModel):
    status: str
    tenant_id: int
    event_type: str
    quantity: int
    remaining_quota: int
    cost_cents: int

class TenantResponse(BaseModel):
    id: int
    name: str
    plan: PlanName
    stripe_customer_id: Optional[str] = None