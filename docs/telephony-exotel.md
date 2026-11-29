# Exotel telephony setup (India)

FurniCall's Exotel adapter is a guarded integration foundation. It does not place calls until the real-time bidirectional audio bridge has been deployed and tested.

## Number strategy: retain the current mobile number for inbound reachability

1. Create/verify an Exotel business account and complete business KYC.
2. Ask Exotel to provision the correct business virtual number (ExoPhone) and explain that the use case is an AI furniture sales agent in Kannada, Hindi and English.
3. Ask Exotel to confirm the correct registered-sender / telemarketer onboarding, DLT registration, consent acquisition and DND preference scrubbing requirements for promotional AI calls.
4. Ask your mobile operator whether unconditional call forwarding from your existing mobile number to the ExoPhone is supported for your plan and whether any forwarding charge applies. Do not enable forwarding until Exotel confirms the ExoPhone route is ready.
5. Configure the ExoPhone inbound route in Exotel to an App Bazaar Voicebot flow (or an ExoML/AgentStream inbound route) using the deployed FurniCall WSS media endpoint.
6. Outbound calls must use the caller ID / number series approved for the call category by Exotel and the telecom provider. Do not spoof the personal mobile number. A personal SIM cannot be remotely controlled by this app.

## Exotel credentials

Set these only in Render → furnicall-api → Environment. Never commit credentials:

- EXOTEL_ACCOUNT_SID
- EXOTEL_API_KEY
- EXOTEL_API_TOKEN
- EXOTEL_CALLER_ID
- EXOTEL_STREAM_URL — secure wss:// endpoint for the deployed AgentStream bridge
- EXOTEL_STATUS_CALLBACK_URL — https://<your-api-host>/api/telephony/exotel/status
- EXOTEL_STATUS_TOKEN — long random secret
- FURNICALL_ADMIN_TOKEN — separate long random secret for dashboard/admin API calls
- EXOTEL_MEDIA_READY=false until the media bridge has been verified end-to-end

Promotional-call gates default to disabled:

- EXOTEL_DLT_REGISTERED=false
- EXOTEL_DND_SCRUBBING_ENABLED=false
- EXOTEL_PROMOTIONAL_CALLS_ENABLED=false
- EXOTEL_PROMOTIONAL_CALLER_ID= — must be the provider-approved promotional caller ID/140-series number

Do not set the promotional flags to true based only on a dashboard checkbox. Obtain confirmation from Exotel / the access provider that the sender, telemarketer, number series and preference-scrubbing arrangement are active.

## Current API endpoints

- GET /api/telephony/readiness — safe configuration status; no credentials exposed.
- POST /api/telephony/consents — admin-token protected; records a consent reference, phone, purpose, capture source and evidence note.
- POST /api/telephony/consents/{consent_reference}/revoke — admin-token protected; revokes a consent record immediately.
- POST /api/telephony/outbound — admin-token protected; requires a matching active consent record for the destination number and call purpose. Promotional calls are blocked until the required compliance configuration is present.
- POST /api/telephony/exotel/status?token=... — receives Exotel terminal status callback.
- GET /api/telephony/calls — admin-token protected call list.

All administrative requests must include X-Admin-Token: <FURNICALL_ADMIN_TOKEN>. First create a consent record through /api/telephony/consents using evidence captured outside the call (for example, a website opt-in or an in-store request). Outbound then checks that the consent reference is active and matches both the phone number and purpose. Revoke it through the revoke endpoint when permission is withdrawn.

The outbound endpoint intentionally returns HTTP 409 until EXOTEL_MEDIA_READY=true and a valid EXOTEL_STREAM_URL are configured. This prevents calls being connected to a missing/silent bot. The AgentStream media bridge (speech recognition, conversational turn-taking, TTS, barge-in and call teardown) is the next implementation milestone; do not enable calls before it exists.

## Existing mobile number and Android

The existing number can remain the advertised contact number if the operator supports forwarding to the ExoPhone. Inbound call forwarding is a carrier feature; Android does not grant the server control of the SIM. Outbound calls from FurniCall use the Exotel-provisioned caller ID, not the handset's SIM number. Calls transferred to a human can ring the Android phone.

## India compliance checklist

Furniture sales prospecting is promotional communication. Before any promotional automated/AI calls, confirm the current TRAI/TCCCPR and access-provider requirements with Exotel, including registered sender/telemarketer onboarding, consent acquisition, DND preference scrubbing and the assigned 140-series route. Store proof of consent, respect revocation/opt-out, enforce permitted calling windows, identify the AI and business, and provide a clear way to stop further calls. Service/customer-requested callback is a different call purpose but still needs a genuine customer request and the provider's approved route.

Do not upload customer contact lists or start bulk campaigns until these controls are operational.
