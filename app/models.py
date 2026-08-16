from __future__ import annotations
from sqlmodel import SQLModel, Field, UniqueConstraint
from typing import Optional
from datetime import datetime
from enum import Enum

class PlanName(str, Enum):
    free = "free"
    pro = "pro"

class Tenant(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    stripe_customer_id: Optional[str] = None
    plan: PlanName = PlanName.free
    created_at: datetime = Field(default_factory=datetime.utcnow)

class UsageEvent(SQLModel, table=True):
    __table_args__ = (
        UniqueConstraint("tenant_id", "idempotency_key", name="unique_tenant_idempotency"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    tenant_id: int = Field(foreign_key="tenant.id", index=True)
    event_type: str                     # "api_call" | "tokens"
    quantity: int
    idempotency_key: str = Field(index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)