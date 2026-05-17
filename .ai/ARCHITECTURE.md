# ARCHITECTURE — ThirdEye

## Stack

| Component | Choice | Reason |
|---|---|---|
| Backend | FastAPI (Python) | Whisper is Python-native, async support |
| Database | SQLite | No overhead for internal use, single server |
| Transcription | faster-whisper large-v3 | Best quality, Metal acceleration on Mac Mini, zero cost |
| Job Queue | SQLite-backed background thread | Simple, no Redis needed |
| Extension | Chrome MV3, vanilla JS | No framework bloat, stable |
| Audio Format | WAV (PCM) | Whisper works best with this |
| Auth (Phase 1) | API key | Simple for internal Donna integration |
| Auth (Phase 2) | Google OAuth2 | For SaaS multi-user |
| Notifications | Webhook to Donna | Already have this infrastructure |
| Drive Upload | Google Drive API v3 | Official, reliable |

## System Diagram

```
[Google Meet Tab]
      ↓ chrome.tabCapture
[Chrome Extension]
      ↓ POST /jobs/{id}/upload (chunked WAV)
[FastAPI Backend — Mac Mini]
      ↓ writes to /queue/
[Whisper Worker — background thread]
      ↓ transcribes → /transcripts/{id}.txt
[FastAPI Backend]
      ↓ webhook
[Donna Agent] → ERPNext ticket / action
      ↓ Drive API
[User's Google Drive]
      ↓ notification
[User]
```

## Directory Layout

```
/Projects/Thirdeye/
├── .ai/                  ← Project brain (Claude reads this)
├── .qwen/                ← Qwen session prompts
│   └── PROMPT.md
├── backend/
│   ├── main.py           ← FastAPI app entry point
│   ├── database.py       ← SQLite setup + helpers
│   ├── models.py         ← Pydantic + DB models
│   ├── worker.py         ← Whisper transcription worker
│   ├── api/
│   │   ├── jobs.py       ← Job management endpoints
│   │   └── transcripts.py ← Transcript fetch endpoints (Donna)
│   └── services/
│       ├── drive.py      ← Google Drive upload
│       └── notifications.py ← Webhook/email notifications
├── extension/
│   ├── manifest.json
│   ├── popup.html
│   ├── popup.js
│   ├── background.js
│   └── content_script.js
├── queue/                ← Audio files waiting for transcription
├── transcripts/          ← Completed transcript text files
└── README.md
```

## Key Decisions

### Why faster-whisper over whisper.cpp
- Python-native — no subprocess calls
- Same quality, faster on Apple Silicon via CTranslate2
- Easier to integrate with FastAPI worker

### Why SQLite over PostgreSQL
- Internal use only, single Mac Mini
- No connection pooling needed
- Zero setup overhead
- Can migrate to PostgreSQL later if SaaS

### Why no Redis
- Job queue is simple (linear, no priority)
- SQLite job status table + background thread is sufficient
- Reduces dependencies

### Why vanilla JS extension
- MV3 has strict CSP — frameworks add complexity
- Internal use = no need for UI polish
- Easier to debug
