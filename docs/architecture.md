# Architecture

Browser (Next.js) -> FastAPI -> local sales agent -> Ollama optional. Browser SpeechRecognition and SpeechSynthesis provide the initial no-key path. Bolo Speech is the planned local STT/TTS engine; Pipecat is the planned realtime audio orchestration layer. Benchmark models on the demo laptop and check each model licence before use.

## Telephony boundary

Browser simulation is not PSTN. Later add a provider adapter for Asterisk/SIP lab calls and an approved Indian telecom provider for public mobile/landline calls. Add consent, DND/opt-out, lawful calling windows, caller identity, recording notices, retention and audit controls before production.
