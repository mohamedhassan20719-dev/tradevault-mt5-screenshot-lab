# Madar Tech AI Sales Office

A free, GitHub Actions–ready sales intelligence workspace for Madar Tech.
It discovers public buying-intent signals from RSS feeds, scores them, creates
reviewable outreach drafts, and produces daily reports. It does **not** send
messages, scrape private accounts, fabricate buyers, or guarantee sales.

## Products
Edit `config/products.json` to change product names, URLs, audiences and keywords.

## Run
```bash
python -m pip install -r requirements.txt
python -m madar_sales
```
Results are written to `output/`:
- `index.html` — mobile-friendly dashboard with direct source and product links.\n- `action_queue.csv` — prioritized next actions with approval required.\n- `opportunities.csv`
- `drafts.md`
- `daily_report.md`
- `run_summary.json`

## GitHub Actions
The workflow runs daily and can also be started manually from the Actions tab.
It uploads reports as a workflow artifact. No computer is needed after the
repository and Actions are enabled.

## Important limits
- RSS/public posts are signals, not verified purchase intent.
- Free GitHub Actions is scheduled automation, not a 24/7 server.
- The project uses no paid AI API and has no unlimited data source.
- Outreach drafts require human review and must comply with platform rules,
  consent requirements and applicable law.


## Research engine update
The discovery layer now combines configured public RSS feeds with date-sorted public Hacker News comments through the Algolia HN Search API, and public paid MQL5 freelance listings. MQL5 requests are matched conservatively: custom-development jobs are not treated as buyers for an existing product. Each returned item links to its original public discussion. A keyword match is only a signal; the dashboard keeps human review mandatory.

## Open-source design references
See `UPSTREAMS.md` for the open-source projects reviewed and the specific patterns adopted. Their full applications are not copied or deployed as nested services: several require paid providers, OAuth credentials, databases, or always-on servers that are not available in this free GitHub Actions setup.

## Gmail outreach policy
The approved outreach configuration is in `config/outreach.json`: Gmail, draft-only, and user approval required for every message. Automatic and bulk sending are disabled. See [GMAIL_REVIEW_WORKFLOW.md](GMAIL_REVIEW_WORKFLOW.md) for activation requirements. The Gmail connector identity was not verifiable during setup, so Gmail draft creation is not active yet; no messages have been sent.
