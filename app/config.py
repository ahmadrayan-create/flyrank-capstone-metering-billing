# app/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database & Core
    database_url: str = "postgresql+psycopg://billing:billing@localhost:5432/billing"
    
    # Stripe Configuration (Standardized naming)
    stripe_secret_key: str = "sk_test_mock"
    stripe_webhook_secret: str = "whsec_mock"
    stripe_pro_price_id: str = "price_mock_pro"

    # Plan Quotas
    free_api_calls: int = 1000
    free_tokens: int = 100_000
    pro_api_calls: int = 50_000
    pro_tokens: int = 5_000_000

    # Pricing in micro-cents (1/100th of a cent) to avoid floats (Deduplicated & Unified)
    price_api_call_cents: int = 1
    price_input_token: int = 1       # micro-cents per token
    price_cached_input_token: int = 0
    price_output_token: int = 3
    price_reasoning_token: int = 3


settings = Settings()