from sqlmodel import Session, select
from app.models import UsageEvent
from fastapi import HTTPException

class MeterService:
    def __init__(self, session: Session):
        self.session = session

    def record(self, tenant_id: int, event_type: str, quantity: int, idempotency_key: str) -> UsageEvent:
        # 1. Check for existing event (exactly-once)
        existing = self.session.exec(
            select(UsageEvent).where(
                UsageEvent.tenant_id == tenant_id,
                UsageEvent.idempotency_key == idempotency_key
            )
        ).first()
        if existing:
            return existing          # return original — no new row

        event = UsageEvent(
            tenant_id=tenant_id,
            event_type=event_type,
            quantity=quantity,
            idempotency_key=idempotency_key,
        )
        self.session.add(event)
        self.session.commit()
        self.session.refresh(event)
        return event