# Madar Tech Sales Playbook

## Daily workflow
1. GitHub Actions collects public RSS items from Reddit search feeds and Google News, plus date-sorted public Hacker News comments using the Algolia HN Search API, and public paid MQL5 freelance job listings.
2. The scorer ranks relevance and explicit buying-language signals separately.
3. The CRM stores public source URLs, source dates when exposed, product fit, evidence, score, first/last seen and a review status.
4. The run produces a mobile HTML dashboard, prioritized action queue, CSV opportunity list, public-reply drafts, an English weekly content calendar, tracked product URLs and a daily report.
5. Review each source manually. Engage only when the post explicitly invites recommendations or discussion and the community permits it.

## CRM statuses
- new
- reviewed
- contacted
- replied
- interested
- won
- lost
- do_not_contact

The CRM is persisted in `data/lead_crm.json` by the GitHub Actions workflow. Update status only with evidence. Never treat a keyword match as a verified buyer.

## Conversion measurement
Use the UTM-tagged links in `output/tracked_product_links.csv` for distinct campaign attribution where the destination platform supports analytics. Compare source, clicks, product-page views and confirmed orders. A UTM link does not itself provide click tracking; confirm results in Payhip/MQL5 analytics.

## Safety and deliverability
- No automated email sending, unsolicited mass replies, scraping behind login, or fabricated contact details.
- Do not contact people who have opted out or whose post does not invite commercial replies.
- Use only publicly published professional contact information supplied in the relevant request itself. For MQL5 job posts, use the MQL5 platform rather than harvesting profile emails. Do not infer or guess email addresses.
- Do not promise profits, guaranteed returns or guaranteed income for trading products.
- Keep all marketing copy in English and review product claims before publication.

## Limits
The engine uses public RSS endpoints and GitHub Actions. RSS coverage is incomplete and can change. GitHub Actions is scheduled automation, not a continuously running service. Real buyer identity and purchase intent require manual verification.


## Open-source design references
See [UPSTREAMS.md](UPSTREAMS.md) for reviewed MIT/open-source sales-agent projects and which patterns are implemented versus which integrations are not installed.
