import csv, json, hashlib
from datetime import datetime, timezone
from pathlib import Path
from .scout import discover, load_json
from .scoring import rank, BUYING_SIGNALS
from .writer import make_draft, make_report, make_content_calendar, tracked_url
from .dashboard import build_dashboard
from .catalog import discover_seller_catalog

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
DATA = ROOT / "data"
FIELDS = ["score","signal_quality","title","summary","source","source_type","published","budget","url","product_name","product_url","keyword_matches","intent_matches","negative_matches","lead_status","product_fit_status","evidence_type","contact_channel"]

def load_crm():
    path = DATA / "lead_crm.json"
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            pass
    return {"version": 1, "leads": {}}

def run():
    OUT.mkdir(exist_ok=True)
    DATA.mkdir(exist_ok=True)
    raw, errors = discover()
    community_items = [x for x in raw if x.get("source_type") != "news"]
    market_news = [x for x in raw if x.get("source_type") == "news"]
    ranked = rank(community_items)
    crm = load_crm()
    # Remove older news-only records: they are not buyer prospects.
    valid_intent = tuple(BUYING_SIGNALS)
    crm["leads"] = {k: v for k, v in crm["leads"].items() if any(term in str(v.get("evidence", "")).lower() for term in valid_intent)}
    now = datetime.now(timezone.utc).isoformat()
    new_count = 0
    for item in ranked:
        key = hashlib.sha256(item["url"].encode("utf-8")).hexdigest()[:20]
        existing = crm["leads"].get(key, {})
        if not existing:
            new_count += 1
        crm["leads"][key] = {
            **existing,
            "id": key, "title": item["title"], "url": item["url"],
            "product_id": item["product_id"], "product_name": item["product_name"],
            "score": item["score"], "evidence": item.get("intent_matches", ""),
            "product_fit_status": item.get("product_fit_status", "candidate"),
            "source": item.get("source", ""), "first_seen": existing.get("first_seen", now),
            "last_seen": now, "status": existing.get("status", "new"),
            "next_action": existing.get("next_action", "Review source and decide whether a relevant reply is appropriate.")
        }
    (DATA / "lead_crm.json").write_text(json.dumps(crm, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUT / "action_queue.csv").open("w", newline="", encoding="utf-8-sig") as f:
        action_fields = ["priority", "lead_id", "title", "source_url", "product_name", "product_url", "evidence", "recommended_action", "contact_channel", "source_date", "budget", "product_fit_status", "approval_required"]
        writer = csv.DictWriter(f, fieldnames=action_fields)
        writer.writeheader()
        for item in ranked:
            lead_id = hashlib.sha256(item["url"].encode("utf-8")).hexdigest()[:20]
            writer.writerow({
                "priority": "high" if item["score"] >= 8 else "review",
                "lead_id": lead_id, "title": item["title"], "source_url": item["url"],
                "product_name": item["product_name"], "product_url": item["product_url"],
                "evidence": item.get("intent_matches", ""),
                "recommended_action": "Read the full public request; reply only if the product is a verified fit and the platform permits it.",
                "contact_channel": item.get("contact_channel", "Original public platform; no public business email verified"),
                "source_date": item.get("published", ""),
                "budget": item.get("budget", ""),
                "product_fit_status": item.get("product_fit_status", "candidate"),
                "approval_required": "YES"
            })
    with (OUT / "opportunities.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows({k: item.get(k, "") for k in FIELDS} for item in ranked)
    (OUT / "drafts.md").write_text(
        "# Reviewable public-response drafts\n\n" + ("\n".join(make_draft(x) for x in ranked[:30]) if ranked else "No drafts: no relevant signals found.\n"),
        encoding="utf-8"
    )
    (OUT / "daily_report.md").write_text(make_report(ranked, errors) + f"\n\nMarket-news items kept separate from buyer leads: {len(market_news)}.\n", encoding="utf-8")
    with (OUT / "market_trends.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "published", "source", "url"])
        writer.writeheader()
        writer.writerows({k: x.get(k, "") for k in ["title", "published", "source", "url"]} for x in market_news)
    products = load_json("config/products.json")
    mql5_catalog = []
    catalog_error = ""
    try:
        mql5_catalog = discover_seller_catalog()
    except Exception as exc:
        catalog_error = "{}: {}".format(type(exc).__name__, exc)
        errors.append("MQL5 seller catalog: " + catalog_error)
    (OUT / "mql5_seller_catalog.json").write_text(
        json.dumps({
            "seller_profile": "https://www.mql5.com/en/users/mohamed20719/seller",
            "discovered_at": now,
            "product_count": len(mql5_catalog),
            "products": mql5_catalog,
            "error": catalog_error
        }, ensure_ascii=False, indent=2) + "\\n",
        encoding="utf-8"
    )
    (OUT / "weekly_content_calendar.md").write_text(make_content_calendar(products), encoding="utf-8")
    with (OUT / "tracked_product_links.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["product_id", "product_name", "original_url", "tracked_url"])
        writer.writeheader()
        for p in products:
            writer.writerow({"product_id": p["id"], "product_name": p["name"], "original_url": p["url"], "tracked_url": tracked_url(p["url"], p["id"])})
    summary = {
        "public_items_collected": len(raw), "market_news_items": len(market_news), "community_items": len(community_items), "buyer_intent_signals": len(ranked),
        "qualified_opportunities": sum(1 for x in ranked if x.get("product_fit_status") == "verified_match"),
        "manual_fit_reviews": sum(1 for x in ranked if x.get("product_fit_status") == "needs_manual_verification"),
        "new_crm_records": new_count, "total_crm_records": len(crm["leads"]),
        "high_intent_requests": sum(1 for x in ranked if x["score"] >= 8 and x.get("intent_matches")),
        "feed_errors": errors, "feed_error_count": len(errors), "mql5_catalog_products": len(mql5_catalog), "automated_sending": False,
        "generated_at": now
    }
    (OUT / "run_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    build_dashboard(summary, ranked, errors)
    print(f"Collected {len(raw)} public items; buyer-intent signals {len(ranked)}; MQL5 seller products {len(mql5_catalog)}; verified product fits {summary['qualified_opportunities']}; added {new_count} CRM records; {len(errors)} feed errors.")

if __name__ == "__main__":
    run()
