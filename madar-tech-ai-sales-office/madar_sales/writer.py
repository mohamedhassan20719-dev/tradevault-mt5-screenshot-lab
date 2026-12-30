from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

def tracked_url(url, product_id):
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query.update({"utm_source": "madar_tech", "utm_medium": "organic_outreach", "utm_campaign": product_id})
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))

def make_draft(item):
    return f"""### {item['title']}
- Signal: {item['signal_quality']} (score {item['score']}/10; public signal, not a verified buyer)
- Source: {item['url']}
- Relevant product: {item['product_name']} — {item['product_url']}

**Suggested public reply (review before use):**
I saw your question about {item.get('keyword_matches', 'this topic')}. If you're still comparing options, this may be relevant: {item['product_url']}
Please check the product details and let me know if there's a specific requirement you want clarified.
"""

def make_content_calendar(products):
    lines = ["# English-only weekly marketing drafts", "", "Review facts and product claims before publishing."]
    angles = [
        ("Problem / solution", "What task takes you the most time? A focused AI workflow can help turn repeatable work into a clearer process."),
        ("Practical tip", "A useful prompt starts with a clear role, context, constraints, and a measurable output. Save prompts that consistently work."),
        ("Product walkthrough", "Explore the Madar Tech resource and review the examples to see whether they fit your workflow."),
        ("Objection handling", "Before buying any digital tool, check exactly what is included, the supported use cases, and the limitations."),
        ("Educational", "Automation is not a shortcut to guaranteed income. It is a way to make a repeatable process easier to execute."),
        ("Trading risk education", "An Expert Advisor should be evaluated with independent testing, drawdown review, and realistic execution assumptions. Past results do not guarantee future returns."),
        ("Soft CTA", "If you're researching practical AI workflows or MT5 automation tools, review the details here and decide whether they fit your needs.")
    ]
    for day, (angle, copy) in enumerate(angles, 1):
        lines += [f"## Day {day} — {angle}", copy, ""]
        for product in products:
            lines.append(f"- {product['name']}: {product['url']}")
        lines.append("")
    return "\n".join(lines)

def make_report(items, errors):
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    high = sum(1 for x in items if x["score"] >= 8 and x.get("intent_matches"))
    lines = [
        "# Madar Tech — Daily Sales Intelligence",
        f"Generated: {now}", "",
        f"- Qualified public signals: {len(items)}",
        f"- High-intent requests needing manual review: {high}",
        f"- Feed errors: {len(errors)}", "",
        "## Highest-priority opportunities"
    ]
    for item in items[:20]:
        lines += [
            f"- **{item['score']}/10 — {item['title']}**",
            f"  - Source: {item['url']}",
            f"  - Evidence: {item.get('intent_matches') or 'keyword relevance only'}",
            f"  - Product: {item['product_name']} — {item['product_url']}",
            "  - Status: new; verify context before engaging."
        ]
    if not items:
        lines.append("No relevant public signals were collected in this run.")
    if errors:
        lines += ["", "## Source errors"] + [f"- {e}" for e in errors]
    lines += [
        "", "## Important",
        "Public posts and keyword matches are not verified buyers. Do not send bulk or unsolicited messages. Engage only where relevant and permitted, respect community rules and opt-outs, and never promise trading profits."
    ]
    return "\n".join(lines) + "\n"
