# app/models.py
from __future__ import annotations
from sqlmodel import SQLModel, Field, UniqueConstraint
from typing import Optional
from datetime import datetime
from enum import Enum

class PlanName(str, Enum):
    free = "free"
    pro = "pro"
    enterprise = "enterprise"

class Tenant(SQLModel, table=True):
    __tablename__ = "tenants"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    stripe_customer_id: Optional[str] = None
    plan: PlanName = PlanName.free
    created_at: datetime = Field(default_factory=datetime.utcnow)

class UsageEvent(SQLModel, table=True):
    __tablename__ = "usage_events"
    __table_args__ = (
        UniqueConstraint("tenant_id", "idempotency_key", name="unique_tenant_idempotency"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    tenant_id: int = Field(foreign_key="tenants.id", index=True)
    event_type: str = Field(index=True)  # Indexed as requested by audit ("input_token", "output_token", etc.)
    quantity: int
    idempotency_key: str = Field(index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

class Subscription(SQLModel, table=True):
    __tablename__ = "subscriptions"

    id: Optional[int] = Field(default=None, primary_key=True)
    tenant_id: int = Field(index=True, foreign_key="tenants.id")
    stripe_subscription_id: str = Field(unique=True, index=True)
    status: str
    current_period_end: datetime
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ProcessedStripeEvent(SQLModel, table=True):
    __tablename__ = "processed_stripe_events"

    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: str = Field(unique=True, index=True)
    processed_at: datetime = Field(default_factory=datetime.utcnow)