"""
Conservative product-page scraper.

Use only sites that permit automated access. This implementation:
- accepts only public HTTP(S) URLs
- rejects localhost/private/reserved IP addresses (basic SSRF protection)
- checks robots.txt before fetching
- uses a descriptive User-Agent and request timeout
- limits response size
- extracts standard Product JSON-LD / Open Graph metadata
It does not bypass logins, CAPTCHAs, paywalls, bot protection or site restrictions.
"""
import ipaddress
import json
import re
import socket
from dataclasses import dataclass
from urllib.parse import urlparse, urljoin
import requests
from bs4 import BeautifulSoup
from ..config import settings

@dataclass
class ScrapedProduct:
    title: str
    price: float
    currency: str
    availability: str | None

class ScrapeError(Exception):
    pass

def validate_public_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ScrapeError("Only valid public HTTP or HTTPS URLs are supported.")
    host = parsed.hostname.lower()
    if host in {"localhost"} or host.endswith(".localhost") or host.endswith(".local"):
        raise ScrapeError("Local and private network addresses are not allowed.")
    try:
        addresses = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
        for item in addresses:
            ip = ipaddress.ip_address(item[4][0])
            if not ip.is_global:
                raise ScrapeError("Private, loopback, and reserved IP addresses are not allowed.")
    except socket.gaierror:
        raise ScrapeError("The website hostname could not be resolved.")
    return host

def _robots_allows(url: str, user_agent: str) -> bool:
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        response = requests.get(robots_url, headers={"User-Agent": user_agent}, timeout=5, allow_redirects=False)
        if response.status_code == 404:
            return True
        if response.status_code >= 400 or 300 <= response.status_code < 400:
            return False
        from urllib.robotparser import RobotFileParser
        parser = RobotFileParser()
        parser.set_url(robots_url)
        parser.parse(response.text.splitlines())
        return parser.can_fetch(user_agent, url)
    except requests.RequestException:
        return False

def _walk_jsonld(value):
    if isinstance(value, list):
        for item in value:
            yield from _walk_jsonld(item)
    elif isinstance(value, dict):
        typ = value.get("@type", [])
        types = typ if isinstance(typ, list) else [typ]
        if any(str(t).lower() == "product" for t in types):
            yield value
        if "@graph" in value:
            yield from _walk_jsonld(value["@graph"])

def _extract_offer(product):
    offers = product.get("offers")
    if isinstance(offers, list):
        offers = offers[0] if offers else None
    if isinstance(offers, dict) and isinstance(offers.get("offers"), list):
        offers = offers["offers"][0] if offers["offers"] else None
    if not isinstance(offers, dict):
        return None
    raw_price = offers.get("price") or offers.get("lowPrice")
    if raw_price is None:
        spec = offers.get("priceSpecification")
        if isinstance(spec, dict):
            raw_price = spec.get("price")
    try:
        price = float(re.sub(r"[^0-9.]", "", str(raw_price)))
    except (TypeError, ValueError):
        return None
    if price <= 0:
        return None
    currency = str(offers.get("priceCurrency") or "INR").upper()[:8]
    availability = offers.get("availability")
    if isinstance(availability, str):
        availability = availability.rsplit("/", 1)[-1]
    return price, currency, availability

def parse_product_html(html: str, page_url: str) -> ScrapedProduct:
    soup = BeautifulSoup(html, "html.parser")
    title = None
    price = currency = availability = None

    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.string or script.get_text())
        except (json.JSONDecodeError, TypeError):
            continue
        for product in _walk_jsonld(data):
            title = title or product.get("name")
            offer = _extract_offer(product)
            if offer:
                price, currency, availability = offer
                break
        if price:
            break

    if not title:
        og_title = soup.find("meta", property="og:title")
        title = (og_title.get("content") if og_title else None) or (soup.title.get_text(strip=True) if soup.title else None)
    if not price:
        meta_price = (
            soup.find("meta", property="product:price:amount")
            or soup.find("meta", property="og:price:amount")
            or soup.find("meta", attrs={"itemprop": "price"})
        )
        raw = meta_price.get("content") if meta_price else None
        try:
            price = float(re.sub(r"[^0-9.]", "", str(raw)))
        except (TypeError, ValueError):
            price = None
        meta_currency = soup.find("meta", property="product:price:currency") or soup.find("meta", property="og:price:currency")
        currency = (meta_currency.get("content") if meta_currency else None) or "INR"

    if not title or not price or price <= 0:
        raise ScrapeError("Could not find a product title and price. This site may use unsupported markup or restrict automated access.")
    return ScrapedProduct(str(title).strip()[:300], float(price), str(currency or "INR").upper()[:8], availability)

def scrape_product(url: str) -> tuple[str, ScrapedProduct]:
    host = validate_public_url(url)
    try:
        # Follow redirects manually so every destination is checked before fetching.
        current_url = url
        response = None
        for _ in range(4):
            validate_public_url(current_url)
            if not _robots_allows(current_url, settings.user_agent):
                raise ScrapeError("robots.txt does not permit this page to be fetched, or the robots policy could not be checked.")
            response = requests.get(
                current_url,
                headers={"User-Agent": settings.user_agent, "Accept": "text/html,application/xhtml+xml"},
                timeout=settings.request_timeout_seconds,
                stream=True,
                allow_redirects=False,
            )
            if response.status_code in (301, 302, 303, 307, 308):
                location = response.headers.get("location")
                response.close()
                if not location:
                    raise ScrapeError("The website returned a redirect without a destination.")
                current_url = urljoin(current_url, location)
                continue
            break
        else:
            raise ScrapeError("The website redirected too many times.")
        if response is None:
            raise ScrapeError("No response received from the website.")
        response.raise_for_status()
        final_url = current_url
        final_host = validate_public_url(final_url)
        content_type = response.headers.get("content-type", "").lower()
        if "html" not in content_type:
            raise ScrapeError("The URL did not return an HTML page.")
        chunks, size = [], 0
        for chunk in response.iter_content(8192):
            size += len(chunk)
            if size > settings.max_response_bytes:
                raise ScrapeError("The page is larger than the configured response-size limit.")
            chunks.append(chunk)
        html = b"".join(chunks).decode(response.encoding or "utf-8", errors="replace")
        return final_host, parse_product_html(html, final_url)
    except requests.RequestException as exc:
        raise ScrapeError(f"Unable to fetch product page: {exc}") from exc
