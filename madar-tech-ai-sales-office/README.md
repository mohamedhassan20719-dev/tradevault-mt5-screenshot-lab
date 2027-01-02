# Madar Tech AI Sales Office

A free, GitHub Actions–ready sales intelligence workspace for Madar Tech.
It discovers public buying-intent signals, scores them, tracks evidence in a CRM,
and produces reviewable reports and outreach suggestions. It does **not** send
messages, scrape private accounts, fabricate buyers, or guarantee sales.

## Products
Edit `config/products.json` to change product names, URLs, audiences and keywords.
Buyer qualification and product-fit exclusions are defined in
`config/qualification.json`.

## Run
```bash
python -m pip install -r requirements.txt
python -m madar_sales
```
Results are written to `output/`:
- `index.html` — mobile-friendly dashboard with direct source and product links.
- `action_queue.csv` — prioritized next actions with approval required.
- `opportunities.csv`
- `drafts.md`
- `daily_report.md`
- `mql5_seller_catalog.json` — products discovered from the configured MQL5 seller profile, with direct product URLs.
- `run_summary.json`

## GitHub Actions
The workflow runs every six hours and can also be started manually from the
Actions tab. It uploads reports as workflow artifacts and persists CRM state.
It is scheduled research automation, not a continuously running service.

## Gmail and contact workflow
The Gmail connector is available in ChatGPT for review-first, individual draft
creation after a verified public business email is found. The GitHub Actions
workflow itself is not connected to Gmail and does not create or send emails.
Every draft requires user review and explicit approval before sending.
See [GMAIL_REVIEW_WORKFLOW.md](GMAIL_REVIEW_WORKFLOW.md).

## Qualification and safety
- A keyword match or public post is a lead signal, not a verified buyer.
- Separate ready-made-product buyers from custom-development requests, sellers,
  investors, and general discussion.
- Compare buyer requirements with verified product specifications before contact.
- The configured MQL5 product's source-code and live-performance evidence are
  currently marked not verified. Do not claim full MQ5 source delivery, a win
  rate, profitability, or verified live results unless independently documented.
- MQL5 job-board leads should be contacted only through MQL5 where permitted;
  do not harvest profile email addresses.
- Use only publicly published professional business contact addresses for Gmail.
  Never infer or invent email addresses.
- No automated sending, bulk outreach, or contact after opt-out.
- Do not promise profits, guaranteed returns, or guaranteed income.

## Current product destinations
- Payhip AI prompt library: https://payhip.com/b/rpYKf
- MQL5 seller catalog (canonical source for all seller products): https://www.mql5.com/en/users/mohamed20719/seller

## Research engine
The discovery layer combines configured public RSS feeds, date-sorted public
Hacker News comments, and public MQL5 freelance listings. MQL5 custom-development
jobs are not automatically treated as buyers for an existing product. See
`SALES_PLAYBOOK.md` for the daily review process and `UPSTREAMS.md` for
open-source design references.
