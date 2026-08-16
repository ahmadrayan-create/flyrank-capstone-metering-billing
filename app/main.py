from fastapi import FastAPI
from app.api import checkout, webhooks

app = FastAPI(title="FlyRank Metering & Billing API")

app.include_router(checkout.router)
app.include_router(webhooks.router)