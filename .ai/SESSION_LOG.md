# SESSION LOG — ThirdEye

## Last Updated
2026-05-18 — Session 6

## Current State
Full product complete. Two services running on Mac Mini:
- Main backend: port 8000 (web app, API, dashboard, auth, jobs)
- Transcriber service: port 8001 (Whisper + diarization, callable remotely)

Both accessible via Tailscale at 100.72.154.108.
GitHub repo: https://github.com/BOTSolutions8686/thirdeye

## Architecture
```
User browser → ThirdEye backend (port 8000)
                    ↓ audio file
               Transcriber service (port 8001) — Whisper + pyannote
                    ↓ transcript
               Backend → Ollama (port 11434) → summary
                    ↓
               Email notification (AWS SES)
```

## For DigitalOcean Deployment
Server .env needs:
- WHISPER_MODE=remote
- WHISPER_REMOTE_URL=http://100.72.154.108:8001
- TRANSCRIBER_API_KEY=transcriber-key-change-me
- All other SMTP/auth settings

Mac Mini runs:
- Transcriber service (port 8001) — always on
- Ollama (port 11434) — for summarization
- Both accessible via Tailscale

## Next Session
- Deploy to DigitalOcean $6 server
- Configure server .env with remote Whisper URL
- Test end-to-end with DO server → Mac Mini transcription

## Completed
- [P1-T01] ✅ Auth system (JWT)
- [P1-T02] ✅ User settings (SMTP, LLM config)
- [P1-T03] ✅ HTML email + AI summarization
- [P1-T04] ✅ Dashboard login UI + settings page
- [P1-T05] ✅ Transcriber service (remote Whisper)
- [P1-T06] ✅ GitHub public repo
