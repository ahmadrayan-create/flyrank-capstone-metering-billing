from sqlmodel import Session
from app.models import Tenant, PlanName
from app.services.cost import CostService

def test_cost_calculation(session: Session):
    tenant = Tenant(name="Pro Tenant", plan=PlanName.pro)
    session.add(tenant)
    session.commit()
    session.refresh(tenant)

    cost_svc = CostService(session)
    cost_cents = cost_svc.calculate_current_cost(tenant.id)
    
    # Verify cost returns integer cents (e.g., 2900 for $29.00)
    assert isinstance(cost_cents, int)
    assert cost_cents == 2900