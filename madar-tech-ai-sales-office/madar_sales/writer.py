from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

def tracked_url(url, product_id):
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query.update({"utm_source": "madar_tech", "utm_medium": "organic_outreach", "utm_campaign": product_id})
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))

def make_draft(item):
    if item.get("source_type") == "marketplace_request":
        published = item.get("published") or "Not exposed in the public listing"
        return f"""### {item['title']}
- Signal: explicit public paid marketplace request; not a verified buyer
- Source: {item['url']}
- Public listing date: {published}
- Contact channel: {item.get('contact_channel', 'MQL5 platform only')}
- Stated budget: {item.get('budget') or 'Not exposed'}
- Product fit: not verified against the live listing; check source-code, symbol, timeframe, and performance requirements first
- Relevant product: {item['product_name']} — {item['product_url']}

**Suggested MQL5 platform message (review product specifications before sending):**
Hello, I came across your public request: “{item['title']}”.

I have a listed MT5 product here: {item['product_url']}

I don't want to claim it meets requirements that are not confirmed by its published specification. Please compare the instrument, timeframe, strategy, risk controls, and source-code requirements in your request with the product listing. If there is a clear match, I would be glad to answer questions through MQL5.

"""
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
    marketplace = sum(1 for x in items if x.get("source_type") == "marketplace_request")
    lines = [
        "# Madar Tech — Daily Sales Intelligence",
        f"Generated: {now}", "",
        f"- Public buying-intent signals: {len(items)}",
        f"- Verified product-fit matches: {sum(1 for x in items if x.get('product_fit_status') == 'verified_match')}",
        f"- Requests awaiting product-fit verification: {sum(1 for x in items if x.get('product_fit_status') == 'needs_manual_verification')}",
        f"- Explicit paid marketplace requests reviewed: {marketplace}",
        f"- High-intent requests needing manual review: {high}",
        f"- Feed errors: {len(errors)}", "",
        "## Highest-priority opportunities"
    ]
    for item in items[:30]:
        published = item.get("published") or "Not exposed by source"
        lines += [
            f"- **{item['score']}/10 — {item['title']}**",
            f"  - Source: {item['url']}",
            f"  - Source date: {published}",
            f"  - Evidence: {item.get('intent_matches') or 'keyword relevance only'}",
            f"  - Product: {item['product_name']} — {item['product_url']}",
            f"  - Contact channel: {item.get('contact_channel', 'Original public platform; no public business email verified')}",
            f"  - Budget: {item.get('budget') or 'Not exposed'}",
            f"  - Product fit: {item.get('product_fit_status', 'candidate')}",
            "  - Status: new; verify fit and platform rules before engaging."
        ]
    if not items:
        lines.append("No relevant public signals were collected in this run.")
    if errors:
        lines += ["", "## Source errors"] + [f"- {e}" for e in errors]
    lines += [
        "", "## Important",
        "Public posts and keyword matches are not verified buyers. Do not send bulk or unsolicited messages. Engage only where relevant and permitted, respect community rules and opt-outs, and never promise trading profits.",
        "The workflow prepares individualized drafts. It does not send email or platform messages; no public business email is invented or inferred."
    ]
    return "\n".join(lines) + "\n"
