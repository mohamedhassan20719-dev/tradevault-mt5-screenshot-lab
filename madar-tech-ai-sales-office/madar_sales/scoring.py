from .scout import load_json

BUYING_SIGNALS = {
    "looking for": 5, "recommend": 3, "need a": 4, "need": 2,
    "best tool": 4, "alternative to": 4, "hire": 3, "budget": 3,
    "price": 2, "purchase": 4, "buy": 3, "software for": 3,
    "expert advisor": 3, "automation": 2, "prompt library": 4,
    "anyone using": 3, "where can i get": 4, "can someone build": 3,
    "suggest a": 3, "which ea": 4, "mt5 robot": 4, "trading bot": 3,
}
NEGATIVE_SIGNALS = {
    "job vacancy": -4, "course assignment": -3, "definition": -2,
    "giveaway": -3, "free download": -2, "cracked": -5,
    "pirated": -5, "torrent": -5, "signal group": -2,
}

def score_item(item, products):
    # News articles are market intelligence, never prospect records.
    if item.get("source_type") == "news":
        return None
    text = f'{item.get("title","")} {item.get("summary","")}'.lower()
    results = []
    for product in products:
        keyword_hits = [k for k in product["keywords"] if k.lower() in text]
        if not keyword_hits:
            continue
        buying_hits = [k for k in BUYING_SIGNALS if k in text]
        negative_hits = [k for k in NEGATIVE_SIGNALS if k in text]
        score = min(10, len(keyword_hits) * 2 + sum(BUYING_SIGNALS[k] for k in buying_hits))
        score = max(0, min(10, score + sum(NEGATIVE_SIGNALS[k] for k in negative_hits)))
        # News headlines are weaker buying-intent evidence than a public request/post.
        if item.get("source_type") == "news":
            score = max(0, score - 2)
        results.append((score, product, keyword_hits, buying_hits, negative_hits))
    if not results:
        return None
    score, product, keyword_hits, buying_hits, negative_hits = max(results, key=lambda x: x[0])
    if score < 3:
        return None
    return {
        **item, "score": score, "product_id": product["id"],
        "product_name": product["name"], "product_url": product["url"],
        "keyword_matches": ", ".join(keyword_hits),
        "intent_matches": ", ".join(buying_hits),
        "negative_matches": ", ".join(negative_hits),
        "signal_quality": "high-intent public request" if score >= 8 and buying_hits else "qualified relevance" if score >= 5 else "review before contact",
        "lead_status": "new"
    }

def rank(items):
    products = load_json("config/products.json")
    scored = [score_item(item, products) for item in items]
    return sorted((x for x in scored if x), key=lambda x: (-x["score"], x["title"].lower()))
