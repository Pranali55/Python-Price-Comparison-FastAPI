from dataclasses import dataclass
from datetime import datetime, timezone

@dataclass
class DemoOffer:
    source_url: str
    source_domain: str
    price: float
    currency: str = "INR"
    availability: str = "InStock"
    checked_at: datetime = datetime.now(timezone.utc)

DEMO_PRODUCTS = [
    {"name": "Wireless Headphones", "offers": [
        DemoOffer("https://shop-a.example/products/headphones", "shop-a.example", 2499),
        DemoOffer("https://shop-b.example/item/headphones", "shop-b.example", 2299),
        DemoOffer("https://shop-c.example/p/headphones", "shop-c.example", 2699)]},
    {"name": "Mechanical Keyboard", "offers": [
        DemoOffer("https://shop-a.example/products/keyboard", "shop-a.example", 3499),
        DemoOffer("https://shop-b.example/item/keyboard", "shop-b.example", 3299)]},
]
