import json
import re
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

SELLER_URL = "https://www.mql5.com/en/users/mohamed20719/seller"
PRODUCT_RE = re.compile(r"^/en/market/product/(\\d+)(?:$|[/?#])")

class _CatalogParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.products = {}
        self.current = None
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {"script", "style", "noscript", "svg"}:
            self.skip += 1
            return
        if self.skip:
            return
        if tag == "a":
            href = attrs.get("href", "")
            match = PRODUCT_RE.match(href)
            if match:
                self.current = [match.group(1), href, []]

    def handle_data(self, data):
        if not self.skip and self.current and data.strip():
            self.current[2].append(data.strip())

    def handle_endtag(self, tag):
        if self.skip:
            if tag in {"script", "style", "noscript", "svg"}:
                self.skip -= 1
            return
        if tag == "a" and self.current:
            product_id, href, title_parts = self.current
            title = re.sub(r"\\s+", " ", " ".join(title_parts)).strip()
            url = "https://www.mql5.com" + href.split("?")[0]
            existing = self.products.get(product_id, {})
            self.products[product_id] = {
                "id": product_id,
                "title": title or existing.get("title", ""),
                "url": url,
                "seller_catalog_url": SELLER_URL
            }
            self.current = None

def discover_seller_catalog():
    request = urllib.request.Request(
        SELLER_URL,
        headers={"User-Agent": "Mozilla/5.0 (compatible; MadarTechSalesOffice/3.0; public catalog research)"}
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        html = response.read(4_000_000).decode("utf-8", errors="replace")
    parser = _CatalogParser()
    parser.feed(html)
    return sorted(parser.products.values(), key=lambda p: p["id"])
