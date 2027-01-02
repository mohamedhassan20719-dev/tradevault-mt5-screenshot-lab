# Madar Tech Gmail review-first outreach

## Approved operating policy
- Provider: Gmail.
- Mode: draft-only. Every message must be reviewed and explicitly approved by the user before sending.
- Automatic sending and bulk sending are disabled.
- Only verified, publicly published business contact addresses may be used. Never infer or invent an address.
- Keep outreach individualized, relevant to the recipient's public business need, and compliant with applicable law and destination-platform rules.
- Check the CRM for previous contact and honor opt-outs.
- MQL5 freelance-board prospects must be contacted through the original MQL5 platform, not by harvesting profile email addresses.

## Current integration status
- The Gmail connector is available in the current ChatGPT workspace and can list drafts. Madar-specific Gmail drafts were checked and none were present at the last check.
- The GitHub Actions workflow does not authenticate to Gmail and does not create Gmail drafts. It collects public signals and generates reviewable research outputs only.
- ChatGPT can create an individual Gmail draft after a prospect's public business email has been verified and the exact recipient, subject, and body are ready for user review.
- No Gmail credentials, OAuth tokens, or passwords belong in this repository or workflow secrets for this review-first setup.

## Activation and operating sequence
1. Collect a recent public buying-intent signal and retain its original source URL and date.
2. Open the source and confirm the request is still active and genuinely seeks a ready-made product.
3. Compare every stated requirement against the live product listing and verified product evidence. Mark unknown capabilities as unknown; do not imply a match.
4. Verify a publicly published professional business email on the prospect's own website or an explicitly invited business contact page. If no such email exists, do not create a Gmail draft; use the original platform only where permitted.
5. Check the CRM for duplicate contact and opt-outs.
6. Create one individualized Gmail draft. Show the recipient, public email source, subject, and full body to the user.
7. Send only after the user explicitly approves that exact draft and recipient.

## Product destinations
- AI prompt library: https://payhip.com/b/rpYKf
- MQL5 product currently configured in the CRM: https://www.mql5.com/en/market/product/223046

This document describes the approved operating procedure. It does not claim that any email has been sent or that a buyer has been converted.
