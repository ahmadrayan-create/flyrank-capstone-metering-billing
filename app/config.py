from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://billing:billing@localhost:5432/billing"
    stripe_secret_key: str = "sk_test_mock"
    stripe_webhook_secret: str = "whsec_mock"
    stripe_price_pro: str = "price_mock_pro"

    # Plan Quotas
    free_api_calls: int = 1000
    free_tokens: int = 100_000
    pro_api_calls: int = 50_000
    pro_tokens: int = 5_000_000

    # Pricing in micro-cents (1/100th of a cent) to avoid floats
    price_api_call_cents: int = 1
    price_input_token: int = 3
    price_cached_input_token: int = 1
    price_output_token: int = 15
    price_reasoning_token: int = 15

    # ... existing fields ...
    price_input_token: int = 1       # micro-cents per token
    price_cached_input_token: int = 0
    price_output_token: int = 3
    price_reasoning_token: int = 3

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()