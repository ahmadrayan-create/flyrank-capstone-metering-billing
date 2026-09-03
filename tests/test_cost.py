from sqlmodel import Session
from app.models import Tenant, PlanName
from app.services.cost import CostService

def test_cost_calculation(session: Session):
    tenant = Tenant(name="Pro Tenant", plan=PlanName.pro)
    session.add(tenant)
    session.commit()
    session.refresh(tenant)

    cost_svc = CostService(session)
    cost_data = cost_svc.calculate_current_cost(tenant.id)
    
    # Verify cost service returns structured dictionary details
    assert isinstance(cost_data, dict)
    assert "total_cost_cents" in cost_data
    
    total_cost_cents = cost_data["total_cost_cents"]
    assert isinstance(total_cost_cents, int)
    assert total_cost_cents == 2900