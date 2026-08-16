from sqlmodel import select
from app.models import UsageEvent
from app.services.meter import MeterService

def test_idempotent_metering(session):
    svc = MeterService(session)
    e1 = svc.record(1, "api_call", 1, "key-abc")
    e2 = svc.record(1, "api_call", 1, "key-abc")
    assert e1.id == e2.id
    assert len(session.exec(select(UsageEvent)).all()) == 1