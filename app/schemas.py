from datetime import datetime
from pydantic import BaseModel, Field, HttpUrl, ConfigDict

class ProductCreate(BaseModel):
    name: str = Field(min_length=2, max_length=300)
    url: HttpUrl

class OfferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    source_url: str
    source_domain: str
    price: float
    currency: str
    availability: str | None
    checked_at: datetime

class ProductOut(BaseModel):
    id: int
    name: str
    best_price: float | None
    currency: str | None
    offers_count: int
    offers: list[OfferOut] = []

class ScrapeResult(BaseModel):
    product_id: int
    product_name: str
    source_domain: str
    price: float
    currency: str
    availability: str | None
    message: str
