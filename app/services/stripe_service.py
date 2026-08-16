import stripe
from app.config import settings

stripe.api_key = settings.stripe_secret_key

class StripeService:
    @staticmethod
    def create_checkout_session(tenant_id: int, customer_email: str, success_url: str, cancel_url: str) -> str:
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            customer_email=customer_email,
            line_items=[{
                "price": settings.stripe_pro_price_id,
                "quantity": 1,
            }],
            mode="subscription",
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={"tenant_id": str(tenant_id)},
        )
        return checkout_session.url