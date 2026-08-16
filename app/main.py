from fastapi import FastAPI
from app.api import checkout, webhooks, generate, usage

app = FastAPI(title="FlyRank Metering & Billing API")

app.include_router(checkout.router)
app.include_router(webhooks.router)
app.include_router(generate.router)
app.include_router(usage.router)