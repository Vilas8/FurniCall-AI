# Sarvam Voice Agents + Exotel + FurniCall CRM

This phase connects Sarvam's hosted multilingual voice agent to FurniCall's existing catalogue and CRM. Exotel handles the phone network; Sarvam handles the real-time voice conversation; FurniCall remains the system of record.

## Architecture

- Inbound: caller → ExoPhone → Exotel Voicebot applet → Sarvam Voice Agent.
- During call: Sarvam API tools call FurniCall to search products and create/update leads.
- After call: Sarvam sends a signed call-result webhook to FurniCall; the backend stores the interaction/transcript and syncs qualified lead fields.
- Outbound: use Sarvam's Exotel connection and a consent-gated campaign/callback. The existing FurniCall outbound Exotel adapter remains disabled until its own media bridge is verified; do not enable both outbound paths.

## 1. Deploy the FurniCall API

Deploy the branch containing these changes to Render. Set the following environment variables on the API service (Render → furnicall-api → Environment):

- \`SARVAM_CRM_API_TOKEN\`: a long random bearer token used only by Sarvam API tools.
- \`SARVAM_WEBHOOK_SIGNING_SECRET\`: the full \`whsec_...\` signing secret returned when you create a saved webhook in Sarvam.

Do not put either value in GitHub, README files, screenshots or chat messages. Generate independent random values for the API token and webhook signing secret.

Endpoints after deployment:

- \`POST /api/integrations/sarvam/tools/product-search\` — Bearer-authenticated catalogue search.
- \`POST /api/integrations/sarvam/tools/lead-upsert\` — Bearer-authenticated lead create/update.
- \`POST /api/integrations/sarvam/webhooks/call-ended\` — HMAC-signed call-result webhook.

## 2. Create the Sarvam agent

In Sarvam Voice Agents:
1. Create a new agent, e.g. \`FurniCall Furniture Sales\`.
2. Enable Kannada, Hindi and English and select a natural voice suitable for Indian English/Kannada/Hindi. Test each language with native speakers before production.
3. Configure the agent to introduce itself as the store's AI assistant, ask the caller's preferred language, disclose that it is an AI assistant, and never invent stock, prices, discounts or delivery promises.
4. Add the two API tools below and enable them on the agent.

### Tool: search_furniture_products

- Method: POST
- URL: \`https://furnicall-api.onrender.com/api/integrations/sarvam/tools/product-search\`
- Authentication: Bearer token, using the secure Sarvam secret field containing the same value as \`SARVAM_CRM_API_TOKEN\`.
- JSON body: \`{"query":"{{search_query}}"}\`
- Description: Search FurniCall's live furniture catalogue by product name, category or customer request. Always use this tool before quoting price or availability. If no match is returned, say you will ask the store team to confirm.

### Tool: save_or_update_furniture_lead

- Method: POST
- URL: \`https://furnicall-api.onrender.com/api/integrations/sarvam/tools/lead-upsert\`
- Authentication: same Bearer token, stored securely in Sarvam.
- JSON body fields:
  - \`phone\`: caller's E.164 number from the User Identifier call-context variable.
  - \`name\`: customer's name.
  - \`language\`: Kannada, Hindi or English.
  - \`product_interest\`: product/category of interest.
  - \`budget\`: budget range if volunteered.
  - \`notes\`: short summary and requested follow-up.
  - \`status\`: new, warm, hot, cold or converted.
  - \`interaction_id\`: Sarvam Interaction ID call-context variable, if available.
- Description: Save or update the caller in FurniCall CRM after collecting their name and product interest. Confirm the phone number before saving. Never invent a number.

Use Sarvam's call-context variable picker for User Identifier and Interaction ID; do not type placeholder syntax from this guide if the builder offers a variable picker.

## 3. Add a signed Sarvam webhook

1. In Sarvam, open Settings → Webhooks → Add webhook.
2. Name: \`FurniCall CRM callback\`.
3. Callback URL: \`https://furnicall-api.onrender.com/api/integrations/sarvam/webhooks/call-ended\`.
4. Create it and copy the signing secret immediately. It is shown only once.
5. Set that exact full secret in Render as \`SARVAM_WEBHOOK_SIGNING_SECRET\`.
6. Select this saved webhook in the inbound line/deployment configuration.

The endpoint verifies Sarvam-Signature and Sarvam-Timestamp using HMAC-SHA256 over the raw request body and rejects stale signatures older than five minutes. It deduplicates by interaction_id.

## 4. Exotel connection and inbound flow

The Exotel dashboard screenshot showed \`my.exotel.com\`, which the current Exotel/Sarvam guide maps to the Singapore API region (\`api.exotel.com\`). Confirm this in Exotel API Settings before connecting; do not assume India region.

In Sarvam → Deploy → Phone Numbers → Add Connection:
- Provider: Exotel
- Account SID, API Key, API Token from Exotel → Settings → API Settings
- Base URL: use the region-specific value confirmed by Exotel (Singapore dashboard: \`api.exotel.com\`; India dashboard: \`api.in.exotel.com\`).

For the Exotel App:
1. Prefer creating a separate new App for FurniCall rather than changing the existing \`snv6b1 Landing Flow\`.
2. Add the Voicebot applet to Call Start.
3. Enter exactly: \`https://apps.sarvam.ai/api/app-runtime/channels/exotel\`
4. Do not add credentials or custom parameters to this endpoint.
5. Assign the new App to the intended ExoPhone only after testing the agent and confirming the number/account region.
6. Keep the existing app/number assignment intact until cutover is approved.

## 5. Outbound calling and human handoff

For outbound calls, use Sarvam's Exotel connection with a campaign or an explicitly customer-requested callback. Keep the FurniCall admin consent checks and Indian telecom compliance gates. Promotional furniture sales calls must not be enabled until Exotel confirms the applicable sender/telemarketer registration, DND preference scrubbing, consent and approved caller-ID/number-series requirements.

A human handoff to the Android handset is a separate Sarvam/Exotel call-transfer configuration. Configure and test the destination as an E.164 number in Sarvam only after confirming transfer support, charges and the account's routing permissions. Do not expose the personal mobile number in public agent instructions or GitHub.

## 6. Test checklist

- [ ] API health: \`GET /health\`
- [ ] Product search rejects missing/invalid bearer token.
- [ ] Product search returns catalogue entries for a known product.
- [ ] Lead upsert creates a lead and updates it on a repeated phone number.
- [ ] Webhook rejects missing/invalid signature and stale timestamp.
- [ ] A valid signed test webhook creates one Sarvam interaction and deduplicates retries.
- [ ] Sarvam test call can search catalogue and save a lead in each supported language.
- [ ] Inbound Exotel call reaches the agent and the caller hears the correct greeting.
- [ ] Human transfer works and returns cleanly when the handset is unavailable.
- [ ] No live promotional outbound campaign until compliance sign-off.

## Notes

The API currently uses SQLite on Render's ephemeral filesystem. That is suitable only for a disposable demo; lead and transcript persistence requires a persistent database before business use. Treat call transcripts and phone numbers as personal data: restrict access, define retention/deletion, and provide recording/AI notices as applicable.
