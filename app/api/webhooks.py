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

    # Safely handle dictionary or StripeObject structures
    event_id = event.get("id") if isinstance(event, dict) else getattr(event, "id", None)
    event_type = event.get("type") if isinstance(event, dict) else getattr(event, "type", None)

    if event_id in PROCESSED_EVENTS:
        return {"status": "already_processed"}

    if event_type == "checkout.session.completed":
        event_data = event.get("data", {}) if isinstance(event, dict) else getattr(event, "data", {})
        session_data = event_data.get("object", {}) if isinstance(event_data, dict) else getattr(event_data, "object", {})

        def get_val(obj, key):
            return obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)

        metadata = get_val(session_data, "metadata") or {}

        # Extract tenant_id from client_reference_id or metadata
        raw_tenant_id = (
            get_val(session_data, "client_reference_id") 
            or get_val(metadata, "tenant_id")
        )

        # Extract target plan tier from metadata
        raw_plan = (
            get_val(metadata, "tier") 
            or get_val(metadata, "plan") 
            or "pro"
        )

        if raw_tenant_id is not None:
            try:
                tenant_id = int(raw_tenant_id)
                tenant = session.get(Tenant, tenant_id)
                if tenant:
                    # Match plan enum or default to pro
                    if isinstance(raw_plan, str) and raw_plan.lower() in PlanName.__members__:
                        tenant.plan = PlanName[raw_plan.lower()]
                    else:
                        tenant.plan = PlanName.pro

                    session.add(tenant)
                    session.commit()
                    session.refresh(tenant)
            except (ValueError, TypeError):
                pass

    if event_id:
        PROCESSED_EVENTS.add(event_id)
    return {"status": "success"}