from .scout import load_json

BUYING_SIGNALS = {
    "looking for": 5, "i am looking for": 5, "looking to purchase": 5,
    "want to purchase": 5, "seeking an existing": 5, "need": 4,
    "i need": 5, "recommend": 4, "best tool": 3, "alternative to": 4,
    "hire": 5, "purchase": 5, "buy": 4, "anyone using": 3,
    "where can i get": 5, "can someone build": 4, "suggest a": 3,
    "which ea": 4, "mt5 robot": 3, "trading bot": 2,
    "i want to": 4, "i would like": 4, "wanted": 4,
}
NEGATIVE_SIGNALS = {
    "job vacancy": -4, "course assignment": -3, "definition": -2,
    "giveaway": -3, "free download": -2, "cracked": -5,
    "pirated": -5, "torrent": -5, "signal group": -2,
}
EXISTING_PRODUCT_TERMS = (
    "existing ea", "existing robot", "existing trading robot",
    "ready-made", "ready made", "purchase an existing",
    "buy an existing", "looking to purchase", "already developed",
    "fully developed", "existing mt5", "existing scalping ea",
    "already have a working", "open to buying", "buying or licensing",
    "existing strategy", "acquire existing", "acquire an existing",
    "acquisition of existing", "existing fully functional",
    "looking for one existing", "one existing mt5 trading strategy"
)
PURCHASE_EXISTING_SIGNALS = (
    "looking to purchase", "want to purchase", "purchase an existing",
    "buy an existing", "open to buying", "buying or licensing",
    "looking to acquire", "acquire existing", "acquire an existing",
    "acquisition of existing", "looking for one existing",
    "existing ea ready for immediate delivery"
)
SELLER_SIGNALS = (
    "purchasing my existing", "purchasing my own", "my existing trading strategy",
    "my own proprietary", "sales partner", "commercialize a proprietary",
    "selling my ea", "selling my trading", "sell my ea", "i have developed my own"
)
SOURCE_CODE_REQUIREMENTS = (
    "complete mq5 source code", "full mq5 source code",
    "complete source code", "full source code",
    "full commercial rights", "source code, intellectual property"
)
CUSTOM_BUILD_TERMS = (
    "build", "develop", "custom", "code", "programmer",
    "developer needed", "upgrade", "modify", "improve"
)

def score_item(item, products):
    if item.get("source_type") == "news":
        return None
    title = item.get("title", "").lower()
    text = f'{item.get("title","")} {item.get("summary","")}'.lower()
    # A marketplace listing is itself a request, but still needs product-specific fit.
    buying_hits = [k for k in BUYING_SIGNALS if k in text]
    if not buying_hits:
        return None
    results = []
    for product in products:
        keyword_hits = [k for k in product["keywords"] if k.lower() in text]
        if not keyword_hits:
            continue
        if product["id"] == "mql5-product-223046":
            wants_existing = any(term in text for term in EXISTING_PRODUCT_TERMS)
            wants_purchase = any(term in text for term in PURCHASE_EXISTING_SIGNALS)
            asks_custom_build = any(term in text for term in CUSTOM_BUILD_TERMS)
            is_selling_own_product = any(term in text for term in SELLER_SIGNALS)
            requires_source = any(term in text for term in SOURCE_CODE_REQUIREMENTS)
            if item.get("source_type") == "marketplace_request":
                if is_selling_own_product or requires_source:
                    continue
                if not wants_existing or not wants_purchase:
                    continue
                if asks_custom_build and not wants_purchase:
                    continue
        negative_hits = [k for k in NEGATIVE_SIGNALS if k in text]
        score = min(10, len(keyword_hits) * 2 + sum(BUYING_SIGNALS[k] for k in buying_hits))
        score = max(0, min(10, score + sum(NEGATIVE_SIGNALS[k] for k in negative_hits)))
        if score < 4:
            continue
        results.append((score, product, keyword_hits, buying_hits, negative_hits))
    if not results:
        return None
    score, product, keyword_hits, buying_hits, negative_hits = max(results, key=lambda x: x[0])
    return {
        **item, "score": score, "product_id": product["id"],
        "product_name": product["name"], "product_url": product["url"],
        "keyword_matches": ", ".join(keyword_hits),
        "intent_matches": ", ".join(buying_hits),
        "negative_matches": ", ".join(negative_hits),
        "signal_quality": ("high-intent public request — product fit unverified" if item.get("source_type") == "marketplace_request" and score >= 8 else ("high-intent public request" if score >= 8 else "possible buyer request — verify manually")),
        "product_fit_status": "needs_manual_verification" if item.get("source_type") == "marketplace_request" else "candidate",
        "lead_status": "new"
    }

def rank(items):
    products = load_json("config/products.json")
    scored = [score_item(item, products) for item in items]
    return sorted((x for x in scored if x), key=lambda x: (-x["score"], x["title"].lower()))
