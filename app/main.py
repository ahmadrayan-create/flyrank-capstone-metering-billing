from fastapi import FastAPI
from app.api import checkout, webhooks, generate, usage

app = FastAPI(title="FlyRank Metering & Billing API")

app.include_router(checkout.router, prefix="/v1", tags=["Checkout"])
app.include_router(webhooks.router, prefix="/v1/webhooks", tags=["Webhooks"])
app.include_router(generate.router, prefix="/v1", tags=["Generate"])
app.include_router(usage.router, prefix="/v1", tags=["Usage"])

@app.get("/health")
def health_check():
    return {"status": "healthy"}