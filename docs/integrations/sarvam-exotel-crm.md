# Sarvam Voice Agents + Exotel + FurniCall CRM

## Call flow

1. A customer calls the Exotel number.
2. The Exotel Call Flow's Voicebot applet connects to Sarvam at
   `https://apps.sarvam.ai/api/app-runtime/channels/exotel`.
3. Sarvam runs the FurniCall Voice Agent and handles the conversation.
4. When the inbound call ends, Sarvam POSTs its deployment webhook payload to FurniCall.
5. FurniCall verifies the webhook and stores the interaction, transcript and extracted customer details. It creates or updates the lead and adds a row to the existing dashboard call history.

The Exotel Voicebot URL is **not** the FurniCall CRM webhook URL. They serve different purposes.

## FurniCall webhook URL

After the backend is deployed, use:

```
https://YOUR-FURNICALL-API.onrender.com/api/webhooks/sarvam/inbound
```

Do not put this URL into Exotel's Voicebot applet. Configure it as the webhook for the Sarvam inbound deployment.

## Authentication (recommended: signed webhook)

1. In Sarvam, open **Settings → Webhooks → Add webhook**.
2. Name it `FurniCall CRM`.
3. Set the callback URL to the FurniCall webhook URL above.
4. Create it and copy the signing secret immediately (Sarvam only shows it once).
5. In Render, open the `furnicall-api` service → Environment and add:
   - `SARVAM_WEBHOOK_SIGNING_SECRET` = the full signing secret, including `whsec_`.
6. Save and redeploy.
7. In Sarvam's inbound deployment configuration, select the saved `FurniCall CRM` webhook.

FurniCall validates `Sarvam-Signature` and `Sarvam-Timestamp` against the raw request body and rejects signed deliveries older than five minutes.

### One-off URL fallback

If you cannot select a saved webhook, set a long random value as Render environment variable `SARVAM_WEBHOOK_TOKEN` and use this callback URL in Sarvam:

```
https://YOUR-FURNICALL-API.onrender.com/api/webhooks/sarvam/inbound?token=YOUR_LONG_RANDOM_TOKEN
```

Keep the token private. Do not commit it to GitHub or paste it into screenshots.

## CRM field mapping

FurniCall reads the inbound payload's `user_phone_number`, `interaction_id`, `duration`, `interaction_transcript`, `final_agent_variables` and `output_agent_variables`.

The agent variables should use these names where possible:

| Agent variable | CRM field |
|---|---|
| `customer_name` | Lead name |
| `language` / `preferred_language` | Lead language |
| `product_interest` | Product interest |
| `budget` / `budget_range` | Budget |
| `call_outcome` | Call outcome |
| `follow_up_required` | Lead warm status and follow-up note |

The handler is tolerant of a few common alternate names. If a caller already exists, FurniCall updates the latest lead for that phone number instead of creating another one. Repeated delivery of the same `interaction_id` is idempotent.

## Verify after deployment

- API health: `GET /health`
- OpenAPI docs: `/docs`
- Webhook: `POST /api/webhooks/sarvam/inbound`
- CRM leads: `GET /api/leads`
- Dashboard call history: `GET /api/calls`

A real inbound call is the final end-to-end test. Test calls should use a number and account authorised for this purpose. Avoid using real customer data until persistent database storage, access controls and retention policies are configured.
