# TASKS — ThirdEye

## Status Key
- [ ] Not started
- [~] Started but not verified working
- [x] Done AND tested

---

## PHASE 1 — Backend Core

### T01 — FastAPI Backend Skeleton
**Status:** [x]
**Description:** Basic FastAPI app with SQLite, job model, and /health endpoint.
**Output:** `backend/main.py`, `backend/database.py`, `backend/models.py`
**Acceptance:** Server starts, /health returns 200, SQLite file created on first run.

### T02 — Whisper Transcription Worker
**Status:** [x]
**Description:** Background worker that picks up audio files from a queue folder, transcribes using faster-whisper, saves transcript to disk.
**Output:** `backend/worker.py`
**Acceptance:** Drop a .wav file in /queue, worker picks it up, produces .txt in /transcripts.
**Depends on:** T01

### T03 — Upload + Job API Endpoints
**Status:** [x]
**Description:** POST /jobs/start (creates job), POST /jobs/{id}/upload (receives audio file), GET /jobs/{id}/status (returns status + transcript when done).
**Output:** `backend/api/jobs.py`
**Acceptance:** Can create a job, upload a file, poll status, receive transcript text.
**Depends on:** T01, T02

---

## PHASE 2 — Chrome Extension

### T04 — Extension Scaffold
**Status:** [x]
**Description:** Manifest V3 Chrome extension with popup UI. Detects if current tab is a Google Meet. Shows Start/Stop recording button.
**Output:** `extension/manifest.json`, `extension/popup.html`, `extension/popup.js`
**Acceptance:** Extension loads in Chrome, popup shows correct state on Meet vs non-Meet tab.

### T05 — Tab Audio Capture
**Status:** [x]
**Description:** content_script.js captures Meet tab audio using chrome.tabCapture, encodes to WAV chunks, sends to backend.
**Output:** `extension/content_script.js`, `extension/background.js`
**Acceptance:** Audio captured from Meet tab, chunks received by backend /upload endpoint.
**Depends on:** T03, T04

---

## PHASE 3 — Delivery

### T06 — Google Drive Upload
**Status:** [ ]
**Description:** Once transcription complete, upload .txt to user's Google Drive folder via Drive API.
**Output:** `backend/services/drive.py`
**Acceptance:** Completed transcript appears in designated Google Drive folder.
**Depends on:** T03

### T07 — Donna Integration Endpoint
**Status:** [x]
**Description:** GET /transcripts endpoint returning list of completed transcripts with metadata. Donna fetches this to create ERPNext tickets.
**Output:** `backend/api/transcripts.py`
**Acceptance:** Donna can fetch transcript list and content via API key auth.
**Depends on:** T03

### T08 — Notification System
**Status:** [x]
**Description:** Webhook or email notification fired when transcription job completes.
**Output:** `backend/services/notifications.py`
**Acceptance:** User receives notification with transcript link within 1 minute of completion.
**Depends on:** T07

---

## PHASE 4 — Auth & Polish (post-MVP)

### T00 — Real Meeting Test (PRIORITY — do first next session)
**Status:** [ ]
**Description:** Test full pipeline with real meeting audio. MacBook Air Chrome extension → Mac Mini backend via Tailscale.
**Steps:**
1. Get Mac Mini Tailscale IP: `tailscale ip`
2. Update BACKEND_URL in extension/offscreen.js to Tailscale IP
3. Start backend: `uvicorn main:app --host 0.0.0.0 --port 8000`
4. Join a real Google Meet on MacBook Air
5. Record 2-3 minutes
6. Stop → confirm email received with proper transcript
**Acceptance:** Email received with coherent transcript from real meeting audio.

### T09 — Google OAuth
**Status:** [ ]
**Description:** OAuth2 flow for user login via Google account. Token storage.
**Depends on:** T03

### T10 — Web Dashboard
**Status:** [ ]
**Description:** Simple web UI to view transcripts, manage settings.
**Depends on:** T07, T09
