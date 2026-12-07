import os
from pydantic import BaseModel

class Settings(BaseModel):
    app_name: str = "Price Comparison API"
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://priceapp:pricepass@localhost:5432/price_comparison"
    )
    request_timeout_seconds: int = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "12"))
    user_agent: str = os.getenv(
        "SCRAPER_USER_AGENT",
        "PriceComparisonPortfolioBot/1.0 (personal research; contact: admin@example.com)"
    )
    max_response_bytes: int = int(os.getenv("MAX_RESPONSE_BYTES", "2000000"))

settings = Settings()
