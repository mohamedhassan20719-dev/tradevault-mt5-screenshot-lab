from .scout import load_json

# Only explicit request language qualifies a community post as a prospect.
BUYING_SIGNALS = {
    "looking for": 5, "need": 4, "recommend": 4, "best tool": 3,
    "alternative to": 4, "hire": 5, "purchase": 5, "buy": 4,
    "anyone using": 3, "where can i get": 5, "can someone build": 4,
    "suggest a": 3, "which ea": 4, "mt5 robot": 3, "trading bot": 2,
}
NEGATIVE_SIGNALS = {
    "job vacancy": -4, "course assignment": -3, "definition": -2,
    "giveaway": -3, "free download": -2, "cracked": -5,
    "pirated": -5, "torrent": -5, "signal group": -2,
}

def score_item(item, products):
    if item.get("source_type") == "news":
        return None
    title = item.get("title", "").lower()
    text = f'{item.get("title","")} {item.get("summary","")}'.lower()
    # Buying intent must be explicit in the post title, not inferred from a generic article summary.
    buying_hits = [k for k in BUYING_SIGNALS if k in title]
    if not buying_hits:
        return None
    results = []
    for product in products:
        keyword_hits = [k for k in product["keywords"] if k.lower() in text]
        if not keyword_hits:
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
        "signal_quality": "high-intent public request" if score >= 8 else "possible buyer request — verify manually",
        "lead_status": "new"
    }

def rank(items):
    products = load_json("config/products.json")
    scored = [score_item(item, products) for item in items]
    return sorted((x for x in scored if x), key=lambda x: (-x["score"], x["title"].lower()))
