# Madar Tech Gmail review-first outreach

## Approved operating policy
- Provider: Gmail.
- Mode: draft-only. Every message must be reviewed and explicitly approved by the user before sending.
- Automatic sending and bulk sending are disabled.
- Only verified, publicly published business contact addresses may be used. Never infer or invent an address.
- Keep outreach individualized, relevant to the recipient's public business need, and compliant with applicable law and the destination platform's rules.
- Check the CRM for previous contact and honor opt-outs.

## Current integration status
The repository's scheduled GitHub Actions workflow currently gathers public signals and produces reviewable drafts. It does not authenticate to Gmail or send email. The Gmail connector identity could not be verified during setup, so Gmail is not yet connected in this environment.

## What is needed to activate Gmail draft creation
1. Connect the user's Gmail account to ChatGPT and grant the Gmail permissions requested by the connector.
2. Confirm the connected mailbox identity and its primary sending address.
3. Use the Gmail connector to create drafts only. Do not call the send-message operation unless the user has reviewed that exact draft and explicitly approved sending it to the displayed recipient.
4. Keep credentials out of this repository, source files, workflow logs, and chat messages.

## Review checklist for every draft
- Recipient address is verified and publicly published for business contact.
- Recipient's public request and source URL are still available.
- The offered product is relevant; no unverified product capability or performance claim is made.
- The draft is personalized and not bulk/duplicated.
- The user has approved the exact recipient, subject, and body before sending.

## Product destinations
- AI prompt library: https://payhip.com/b/rpYKf
- MT5 product: https://www.mql5.com/en/market/product/223046

This file documents the approved policy; it does not claim that Gmail is connected or that any message has been sent.
