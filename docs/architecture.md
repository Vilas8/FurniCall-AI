# Architecture

Browser (Next.js) -> FastAPI -> multilingual furniture sales agent -> Ollama optional. Browser SpeechRecognition and SpeechSynthesis provide the initial no-key demo. Bolo Speech is a candidate local STT/TTS engine; Pipecat is a candidate realtime orchestration layer. Benchmark language quality, latency, interruptions and model licences before choosing production components.

## Telephony boundary

The browser simulator is not PSTN. The Exotel adapter provides a guarded outbound Connect Voice AI API client, status callback and call metadata. The provider streams bidirectional audio to a separate secure AgentStream WebSocket service. That media service is not yet deployed, so EXOTEL_MEDIA_READY must remain false and the API refuses to dial.

For inbound, the ExoPhone is routed through an Exotel Voicebot/App Bazaar flow or ExoML/AgentStream. The existing mobile number may forward calls to the ExoPhone if the operator supports it. Outbound caller ID is the provider-approved business number, not the personal SIM.

Before production, add/verify registered sender and telemarketer onboarding, consent evidence, DND preference scrubbing, compliant number series, calling windows, opt-out handling, AI disclosure, recording notice/retention, admin authentication, rate limiting and audit logs.
