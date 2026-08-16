from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session
from app.database import get_session
from app.models import Tenant, PlanName
from app.config import settings
import stripe

router = APIRouter(tags=["Stripe Webhooks"])

PROCESSED_EVENTS = set()

@router.post("/webhooks/stripe")
async def stripe_webhook(request: Request, session: Session = Depends(get_session)):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.stripe_webhook_secret
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Guard against duplicate webhook deliveries (Idempotency)
    if event["id"] in PROCESSED_EVENTS:
        return {"status": "already_processed"}

    # Handle successful subscription checkout completion
    if event["type"] == "checkout.session.completed":
        session_data = event["data"]["object"]
        tenant_id = int(session_data["metadata"].get("tenant_id", 0))
        
        tenant = session.get(Tenant, tenant_id)
        if tenant:
            tenant.plan = PlanName.pro
            session.add(tenant)
            session.commit()

    PROCESSED_EVENTS.add(event["id"])
    return {"status": "success"}