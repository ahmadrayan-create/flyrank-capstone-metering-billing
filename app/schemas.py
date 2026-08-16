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
    plan: PlanName
    output: str
    tokens_used: int
    cost_micro_cents: int

class TenantResponse(BaseModel):
    id: int
    name: str
    plan: PlanName
    stripe_customer_id: Optional[str] = None