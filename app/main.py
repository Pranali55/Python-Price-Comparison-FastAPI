from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from .database import create_tables, get_db
from .models import Product, Offer
from .schemas import ProductCreate, ProductOut, ScrapeResult
from .services.scraper import scrape_product, ScrapeError
from .services.demo import DEMO_PRODUCTS

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield

app = FastAPI(title="Python Price Comparison", version="1.0.0",
              description="Compare product prices from public product pages that permit automated access.",
              lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

def product_payload(product: Product):
    offers = sorted(product.offers, key=lambda o: o.price)
    best = offers[0] if offers else None
    return {"id": product.id, "name": product.name, "best_price": best.price if best else None,
            "currency": best.currency if best else None, "offers_count": len(offers),
            "offers": [{"id": o.id, "source_url": o.source_url, "source_domain": o.source_domain,
                        "price": o.price, "currency": o.currency, "availability": o.availability,
                        "checked_at": o.checked_at} for o in offers]}

@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    products = db.scalars(select(Product).options(selectinload(Product.offers)).order_by(Product.id.desc())).all()
    return templates.TemplateResponse("index.html", {"request": request, "products": [product_payload(p) for p in products]})

@app.get("/health")
def health():
    return {"status": "ok", "service": "python-price-comparison"}

@app.get("/api/products")
def list_products(db: Session = Depends(get_db)):
    products = db.scalars(select(Product).options(selectinload(Product.offers)).order_by(Product.id.desc())).all()
    return [product_payload(p) for p in products]

@app.post("/api/products", response_model=ScrapeResult, status_code=201)
def add_product(payload: ProductCreate, db: Session = Depends(get_db)):
    url = str(payload.url)
    try:
        domain, scraped = scrape_product(url)
    except ScrapeError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    product = Product(name=payload.name.strip() or scraped.title)
    db.add(product)
    db.flush()
    offer = Offer(product_id=product.id, source_url=url, source_domain=domain,
                  price=scraped.price, currency=scraped.currency, availability=scraped.availability)
    db.add(offer)
    db.commit()
    return {"product_id": product.id, "product_name": product.name, "source_domain": domain,
            "price": scraped.price, "currency": scraped.currency, "availability": scraped.availability,
            "message": "Price captured successfully."}

@app.post("/api/products/{product_id}/refresh")
def refresh_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    # Re-fetch each previously recorded source for this product.
    existing = db.scalars(select(Offer).where(Offer.product_id == product_id)).all()
    if not existing:
        raise HTTPException(status_code=404, detail="No product source URLs are saved.")
    refreshed = []
    for old in existing:
        try:
            domain, scraped = scrape_product(old.source_url)
            db.add(Offer(product_id=product_id, source_url=old.source_url, source_domain=domain,
                         price=scraped.price, currency=scraped.currency, availability=scraped.availability))
            refreshed.append({"domain": domain, "price": scraped.price, "currency": scraped.currency})
        except ScrapeError as exc:
            refreshed.append({"domain": old.source_domain, "error": str(exc)})
    db.commit()
    return {"product_id": product_id, "results": refreshed}

@app.delete("/api/products/{product_id}", status_code=204)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    db.delete(product)
    db.commit()
    return None

@app.post("/api/demo")
def load_demo(db: Session = Depends(get_db)):
    count = 0
    for item in DEMO_PRODUCTS:
        product = Product(name=item["name"])
        db.add(product)
        db.flush()
        for offer_data in item["offers"]:
            db.add(Offer(product_id=product.id, source_url=offer_data.source_url,
                         source_domain=offer_data.source_domain, price=offer_data.price,
                         currency=offer_data.currency, availability=offer_data.availability))
            count += 1
    db.commit()
    return {"message": "Demo comparison data loaded.", "products_created": len(DEMO_PRODUCTS), "offers_created": count}
