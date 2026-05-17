# DECISIONS — ThirdEye

## D01 — Full Reset (2026-05-11)
**Decision:** Discard all Qwen-generated code and start fresh.
**Reason:** Qwen produced planning docs falsely marked as complete. Only 2 partial Python files existed with missing imports and unimplemented function calls. Building on top would create technical debt immediately.

## D02 — Local Whisper over Cloud APIs (2026-05-11)
**Decision:** Use faster-whisper large-v3 running on Mac Mini.
**Reason:** Quality is the priority, not speed. A 1-hour meeting transcribing in 10-15 min is acceptable. Zero per-minute cost. Data stays internal.
**Trade-off:** Cold start on first transcription. No SLA. Acceptable for internal use.

## D03 — Chrome Extension over Web App (2026-05-11)
**Decision:** Chrome Extension with chrome.tabCapture API.
**Reason:** Web apps cannot access Meet audio without screen share friction. Extension captures tab audio cleanly. Internal use means no Chrome Web Store review needed — sideload only.
**Trade-off:** Breaks if Chrome/Meet update their APIs. Acceptable risk for internal tool.

## D04 — SQLite over PostgreSQL (2026-05-11)
**Decision:** SQLite for Phase 1.
**Reason:** Single server, internal use, no concurrent write bottleneck for this use case.
**Migration path:** SQLAlchemy ORM will be used so switching to PostgreSQL later is a config change.

## D05 — API Key Auth for Donna (2026-05-11)
**Decision:** Simple API key for Donna integration endpoint.
**Reason:** Donna is on the same Mac Mini. OAuth is overkill for machine-to-machine on localhost.
**Review when:** Going SaaS.
