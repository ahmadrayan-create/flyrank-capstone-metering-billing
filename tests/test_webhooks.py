from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel
from app.main import app
from app.models import Tenant, PlanName
from app.database import engine, get_session


@pytest.fixture(autouse=True)
def setup_database():
    """Ensure database tables are created before each test and dropped after."""
    SQLModel.metadata.create_all(engine)
    yield
    SQLModel.metadata.drop_all(engine)


@pytest.fixture
def session():
    """Provide a database session bound to the test database engine."""
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(session: Session):
    """Provide a TestClient with get_session overridden to share the test session."""
    app.dependency_overrides[get_session] = lambda: session
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_webhook_invalid_signature(client):
    """Ensure requests with invalid or missing Stripe signatures are rejected with 400."""
    response = client.post(
        "/v1/webhooks/stripe",
        content=b'{"id": "evt_test", "type": "checkout.session.completed"}',
        headers={"Stripe-Signature": "t=123,v1=invalid_signature_hash"}
    )
    assert response.status_code == 400


@patch("stripe.Webhook.construct_event")
def test_webhook_checkout_completed_upgrades_tenant(mock_construct_event, client, session: Session):
    """Verify that a valid checkout.session.completed webhook upgrades the tenant's tier."""
    # Create a test tenant in the shared test session
    tenant = Tenant(name="Webhook Test Tenant", plan=PlanName.free)
    session.add(tenant)
    session.commit()
    session.refresh(tenant)

    # Mock Stripe event with matching metadata mapping
    mock_construct_event.return_value = {
        "id": "evt_test_success_123",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "client_reference_id": str(tenant.id),
                "metadata": {
                    "tenant_id": str(tenant.id),
                    "tier": "pro",
                    "plan": "pro"
                }
            }
        }
    }

    response = client.post(
        "/v1/webhooks/stripe",
        content=b'{"id": "evt_test_success_123", "type": "checkout.session.completed"}',
        headers={"Stripe-Signature": "t=123,v1=valid_mock_hash"}
    )
    
    assert response.status_code == 200
    assert response.json().get("status") == "success"

    # Refresh session state and verify database update
    session.expire_all()
    updated_tenant = session.get(Tenant, tenant.id)
    assert updated_tenant.plan == PlanName.pro