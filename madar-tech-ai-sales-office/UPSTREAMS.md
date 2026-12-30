# Open-source projects reviewed

This project reuses workflow ideas and public interfaces, not unlicensed source files. Each upstream project remains independently licensed and maintained by its authors.

| Project | License / operating model | Pattern adopted here | Not imported |
|---|---|---|---|
| [AI-Invention/lead-pipeline](https://github.com/AI-Invention/lead-pipeline) | MIT; uses Apify, Google Sheets and SMTP configuration | Separate discovery, CRM, outreach-draft and reply-tracking stages | Apify scraping, bulk SMTP sender and Google Sheets credentials |
| [RobertIonutF/open-leadflow](https://github.com/RobertIonutF/open-leadflow) | MIT; mock adapters and approval gates | Evidence-backed qualification, explicit next action, review-first workflow | Full React/Node application, booking stack and mock-only CRM adapters |
| [NForce-ai/SDRbot](https://github.com/NForce-ai/SDRbot) | MIT; provider/API-key based | Modular prospect research, CRM persistence and safe action planning | LangChain/DeepAgents runtime, Apollo/Lusha/Hunter paid enrichment, CRM write access |
| [Kandid-ai/AgentSDR](https://github.com/Kandid-ai/AgentSDR) | MIT; self-hosted with provider accounts and database | Unified lead lifecycle, reply classification concept, suppression and approval-first sending | Next.js/PostgreSQL/Unipile/OpenRouter stack and channel automation |
| [kandarpa02/lead_agent](https://github.com/kandarpa02/lead_agent) | Open-source; FastAPI/PostgreSQL and configurable model provider | Source evidence, qualification audit, channel-specific drafts and manual approval | Docker/PostgreSQL server and model-provider credentials |

## What is implemented in Madar Tech
- Public RSS plus public Hacker News comment search; each signal retains its original URL.
- Product-fit and explicit buying-language scoring; news is not treated as a buyer.
- Persistent CRM, deduplication, action queue, reviewable response drafts and mobile HTML dashboard.
- UTM-tagged product URLs and weekly English-only content drafts.
- Human approval is required. The system does not fabricate contacts, scrape logged-in profiles, send unsolicited messages or claim sales.

## Why the full upstream apps are not bundled
Copying complete SDR applications into a scheduled Python workflow would not make their external services work. Their documented deployments need combinations of API keys, OAuth setup, mailboxes, databases, third-party enrichment subscriptions, or a continuously running host. Bundling unused code would increase security and maintenance risk without creating verified prospects or traffic.

## Attribution
Upstream names and links are provided for attribution and further review. No upstream repository is represented as an official dependency or as having been installed as a running service. Consult each repository's LICENSE and current documentation before separately reusing its source.
