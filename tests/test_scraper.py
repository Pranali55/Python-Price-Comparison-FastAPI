import unittest
from app.services.scraper import parse_product_html, ScrapeError, validate_public_url

class ScraperTests(unittest.TestCase):
    def test_parse_jsonld_product(self):
        html = """<html><head><script type="application/ld+json">
        {"@context":"https://schema.org","@type":"Product","name":"Test Headphones",
         "offers":{"@type":"Offer","price":"1234.50","priceCurrency":"INR","availability":"https://schema.org/InStock"}}
        </script></head></html>"""
        product = parse_product_html(html, "https://shop.example/item")
        self.assertEqual(product.title, "Test Headphones")
        self.assertEqual(product.price, 1234.5)
        self.assertEqual(product.currency, "INR")

    def test_missing_price_rejected(self):
        with self.assertRaises(ScrapeError):
            parse_product_html("<html><title>Only title</title></html>", "https://shop.example")

    def test_localhost_rejected(self):
        with self.assertRaises(ScrapeError):
            validate_public_url("http://localhost:8000/item")

if __name__ == "__main__":
    unittest.main()
