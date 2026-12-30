from .scout import load_json

BUYING_SIGNALS = {
    "looking for": 5, "recommend": 3, "need a": 4, "need": 2,
    "best tool": 4, "alternative to": 4, "hire": 3, "budget": 3,
    "price": 2, "purchase": 4, "buy": 3, "software for": 3,
    "expert advisor": 3, "automation": 2, "prompt library": 4,
}
NEGATIVE_SIGNALS = {"job vacancy": -3, "course assignment": -2, "definition": -1}

def score_item(item, products):
    text = f'{item.get("title","")} {item.get("summary","")}'.lower()
    results = []
    for product in products:
        keyword_hits = [k for k in product["keywords"] if k.lower() in text]
        buying_hits = [k for k in BUYING_SIGNALS if k in text]
        score = min(10, len(keyword_hits) * 2 + sum(BUYING_SIGNALS[k] for k in buying_hits))
        score += sum(v for k, v in NEGATIVE_SIGNALS.items() if k in text)
        score = max(0, min(10, score))
        if keyword_hits:
            results.append((score, product, keyword_hits, buying_hits))
    if not results:
        return None
    score, product, keyword_hits, buying_hits = max(results, key=lambda x: x[0])
    return {
        **item, "score": score, "product_id": product["id"],
        "product_name": product["name"], "product_url": product["url"],
        "keyword_matches": ", ".join(keyword_hits),
        "intent_matches": ", ".join(buying_hits),
        "signal_quality": "strong public signal" if score >= 7 else "possible relevance" if score >= 4 else "weak relevance"
    }

def rank(items):
    products = load_json("config/products.json")
    scored = [score_item(item, products) for item in items]
    return sorted((x for x in scored if x), key=lambda x: (-x["score"], x["title"].lower()))
