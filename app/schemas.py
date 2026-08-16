# app/schemas.py
from pydantic import BaseModel, Field
from typing import Optional
from app.models import PlanName

class GenerateRequest(BaseModel):
    prompt: str
    input_tokens: int = Field(default=10, ge=0)
    output_tokens: int = Field(default=20, ge=0)
    cached_input_tokens: int = Field(default=0, ge=0)
    reasoning_tokens: int = Field(default=0, ge=0)

class GenerateResponse(BaseModel):
    status: str
    tenant_id: int
    processed_tokens: int
    response: str

class TenantResponse(BaseModel):
    id: int
    name: str
    plan: PlanName
    stripe_customer_id: Optional[str] = None

class CostBreakdownResponse(BaseModel):
    tenant_id: int
    total_micro_cents: int
    token_cost_cents: int
    base_fee_cents: int
    total_cost_cents: int

class UsageResponse(BaseModel):
    tenant_id: int
    plan: PlanName
    used_tokens: int
    token_limit: int
    usage_percentage: float
    cost: CostBreakdownResponse

class WebhookResponse(BaseModel):
    status: str
    reason: Optional[str] = None