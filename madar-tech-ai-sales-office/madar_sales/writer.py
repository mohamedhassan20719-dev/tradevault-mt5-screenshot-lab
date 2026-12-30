from datetime import datetime, timezone

def make_draft(item):
    return f"""### {item['title']}
- Signal: {item['signal_quality']} (score {item['score']}/10; not a verified buyer)
- Source: {item['url']}
- Relevant product: {item['product_name']} — {item['product_url']}

**Suggested public reply (review before use):**
If you're still comparing options, this may be relevant: {item['product_url']}
Happy to clarify what it includes so you can decide whether it fits your needs.
"""

def make_report(items, errors):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    strong = sum(1 for x in items if x["score"] >= 7)
    lines = [
        "# Madar Tech — Daily Sales Intelligence",
        f"Generated: {now}", "",
        f"- Public signals collected: {len(items)}",
        f"- Strong relevance signals (not verified buyers): {strong}",
        f"- Feed errors: {len(errors)}", "",
        "## Highest-scoring signals"
    ]
    for item in items[:12]:
        lines += [f"- **{item['score']}/10 — {item['title']}**", f"  - {item['url']}", f"  - Product: {item['product_name']}"]
    if not items:
        lines.append("No relevant public signals were collected in this run.")
    if errors:
        lines += ["", "## Source errors"] + [f"- {e}" for e in errors]
    lines += ["", "## Interpretation", "A public keyword match is not proof of buying intent. Review each source and follow platform rules before engaging."]
    return "\n".join(lines) + "\n"
