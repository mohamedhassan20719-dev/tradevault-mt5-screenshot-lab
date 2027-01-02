# Madar Tech Sales Playbook

## Daily workflow
1. Collect public RSS/community signals and public MQL5 listings.
2. Rank explicit buying language separately from product fit.
3. Check each source manually for freshness, open status, and actual purchase intent.
4. Compare the buyer's requirements with the product's verified specification.
5. Update the CRM with evidence, fit status, source date, and the correct next action.
6. Prepare an individual platform reply or Gmail draft only when the contact route is permitted and verified.
7. Review clicks and confirmed orders in Payhip/MQL5 analytics; do not treat clicks as sales.

## CRM statuses
- new
- needs_fit_review
- qualified
- draft_ready
- approved_to_send
- contacted
- replied
- interested
- won
- lost
- do_not_contact

Update status only with evidence. Never treat a keyword match as a verified buyer.

## Product-fit gates
- Payhip prompt library: target people explicitly asking for a paid, ready-made AI prompt collection for a concrete workflow. Exclude free-only requests, generic discussion, prompt sellers, and unrelated custom-development jobs.
- MQL5: use the seller profile `https://www.mql5.com/en/users/mohamed20719/seller` as the canonical catalog source. The scheduled research run discovers individual product links from that page and writes `output/mql5_seller_catalog.json`. Treat each discovered listing as a separate product; inspect its current specifications, pricing, delivery terms and buyer requirements before outreach.
- Target people explicitly seeking an existing ready-made MT5 EA only when all stated requirements are supported by that specific live listing and evidence.
- Hold MQL5 prospects requiring full MQ5 source code, unrestricted IP transfer, a guaranteed win rate, or independently verified live-account profitability unless those exact deliverables and evidence are available.
- The MQL5 product currently configured as product 223046 has source-code and performance evidence marked not verified. Verify the listing and ownership before changing those fields.

## Contact-channel rules
- MQL5 freelance requests: reply through the original MQL5 job thread only if the request is still open and platform rules permit a vendor response. Never harvest profile emails.
- Gmail: use only a verified professional email published by the prospect's own business or an explicit business-contact invitation. Save a one-to-one draft; show recipient, source, subject and body to the user.
- No automated or bulk sending. Obtain explicit approval for the exact message and recipient before sending.
- Respect opt-outs and avoid duplicate contact.

## Conversion measurement
Use UTM-tagged links where the destination supports analytics. Confirm actual orders in Payhip/MQL5 analytics; a UTM link does not itself prove a click or sale.

## Limits
GitHub Actions runs on a schedule and is not a 24/7 agent. It does not authenticate to Gmail. The Gmail connector can create drafts within ChatGPT after a verified recipient is found, but the scheduled GitHub workflow cannot access that connector.
