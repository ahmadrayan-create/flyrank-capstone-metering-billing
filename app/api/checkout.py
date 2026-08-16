# app/api/checkout.py
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session
from app.database import get_session
from app.models import Tenant
from app.services.stripe_service import StripeService

# Removed redundant prefix="/v1" since main.py already scopes it under /v1
router = APIRouter(tags=["Stripe Checkout"])

@router.post("/checkout")
def create_checkout(tenant_id: int, email: str, session: Session = Depends(get_session)):
    tenant = session.get(Tenant, tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    success_url = "http://localhost:8000/success"
    cancel_url = "http://localhost:8000/cancel"
    
    checkout_url = StripeService.create_checkout_session(
        tenant_id=tenant.id,
        customer_email=email,
        success_url=success_url,
        cancel_url=cancel_url
    )
    return {"checkout_url": checkout_url}