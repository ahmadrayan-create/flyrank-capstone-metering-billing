from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select
from app.main import app
from app.models import Tenant


@pytest.fixture
def client():
    return TestClient(app)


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
    # Create a test tenant starting on free tier
    tenant = Tenant(tenant_id="webhook-test-tenant", plan="free", token_balance=1000)
    session.add(tenant)
    session.commit()

    # Mock Stripe constructing a verified event
    mock_construct_event.return_value = {
        "id": "evt_test_success_123",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "client_reference_id": "webhook-test-tenant",
                "metadata": {"tier": "pro"}
            }
        }
    }

    response = client.post(
        "/v1/webhooks/stripe",
        content=b'{"id": "evt_test_success_123", "type": "checkout.session.completed"}',
        headers={"Stripe-Signature": "t=123,v1=valid_mock_hash"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data.get("status") == "success"

    # Verify database was updated
    session.expire_all()
    updated_tenant = session.exec(
        select(Tenant).where(Tenant.tenant_id == "webhook-test-tenant")
    ).first()
    assert updated_tenant.plan == "pro"