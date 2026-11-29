# FurniCall AI

A local-first multilingual furniture sales telecaller prototype for owner demonstrations.

## Demo goals

- Browser-based two-way voice conversation in Kannada, Hindi and English.
- Furniture catalogue Q&A and lead qualification.
- Owner dashboard with leads, transcripts and demo call outcomes.
- Separate adapters for real PSTN calling; no real phone calls are made by the browser simulator.

## Cost strategy

The default demo has no hosted API dependency:
- FastAPI + SQLite for the backend and local CRM.
- Next.js for the owner dashboard.
- Ollama for local chat completion.
- Bolo Speech as an optional local speech server (STT/TTS).
- Pipecat is the planned real-time voice orchestration integration.

Actual calls to public mobile/landline numbers require a compliant telecom provider and are not $0. Never use the simulator to imply that a PSTN call occurred. The initial Exotel adapter and setup guide are in [docs/telephony-exotel.md](docs/telephony-exotel.md); outbound calling remains blocked until a real bidirectional media bridge is deployed and verified.

## Requirements

- Windows 10/11
- Python 3.11 or 3.12
- Node.js LTS
- Ollama (optional for chat; install a model such as `qwen2.5:3b`)
- Bolo Speech (optional voice provider; verify model licences and machine fit)

## Quick start

### Backend

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

### Frontend

In another PowerShell window:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open http://localhost:3000. Backend docs: http://localhost:8000/docs.

### Optional local LLM

Install Ollama from https://ollama.com and pull a model:

```powershell
ollama pull qwen2.5:3b
```

Set `LLM_PROVIDER=ollama` in `backend/.env`. Without Ollama, the demo uses a deterministic local sales-dialogue fallback so the dashboard and lead flow can be showcased.

## Prototype limitations

- Browser voice uses the browser's Web Speech API when available; browser speech voices vary by operating system and installed language packs. For reliable multilingual voice, configure Bolo Speech.
- Browser microphone interaction is not a phone call.
- The Exotel API adapter, admin-protected endpoints, consent records and status callback are implemented as an integration foundation. Sarvam Voice Agents can connect to Exotel using the Voicebot applet; completed inbound calls can sync transcripts and extracted lead details into the FurniCall CRM webhook. Human handoff and production provider onboarding still require separate configuration.
- Promotional outbound calls remain disabled until registered sender/telemarketer onboarding, DND preference scrubbing and provider-approved 140-series routing are confirmed.
- Demo catalogue and leads are synthetic.

## Repository structure

See `docs/architecture.md` and `docs/roadmap.md`.


## Deploy a public demo on Render

1. Open https://dashboard.render.com/blueprints and connect this GitHub repository.
2. Select the `main` branch and apply the Blueprint.
3. Render creates `furnicall-api` and `furnicall-web` from `render.yaml`.
4. Wait for both services to finish deploying. Open the web service URL and check the API at `/health` and `/docs`.

The free services may sleep when idle and take time to wake. The SQLite database is stored on an ephemeral filesystem and can be reset during redeploy/restart; this is acceptable only for a disposable demo. Use a managed persistent database before relying on stored customer leads. The hosted browser simulator does not place real telephone calls.


## Sarvam Voice Agents + Exotel CRM integration

See [docs/integrations/sarvam-exotel-crm.md](docs/integrations/sarvam-exotel-crm.md) for the Exotel-to-Sarvam call flow, the FurniCall inbound CRM webhook URL, signed webhook setup, environment variables and end-to-end test checklist.
