# PROJECT VISION — ThirdEye

## What
A Chrome extension + backend system that records Google Meet meetings, transcribes them locally, and makes transcripts available via API and Google Drive.

## Why
BOT Solutions meetings are not captured. Donna (AI operations agent) has no meeting context. This creates a gap — decisions made in meetings never reach ERPNext or Donna.

## Primary User (Phase 1)
BOT Solutions internal team only. Controlled environment, all on Chrome.

## Core Workflow
1. User joins Google Meet
2. Chrome extension detects Meet, user clicks Record
3. Audio captured from tab
4. Sent to Mac Mini backend
5. Whisper transcribes locally (no cloud cost)
6. Transcript saved to disk + Google Drive
7. Donna fetches transcript → creates ERPNext ticket / action items
8. User notified when ready

## Phase 1 — Internal MVP
- Chrome Extension (audio capture)
- FastAPI backend on Mac Mini
- faster-whisper transcription
- Donna integration endpoint
- Basic notification

## Phase 2 — SaaS Potential
- Google OAuth for multi-user
- Web dashboard
- Possibly open source or commercial

## Non-Goals (Phase 1)
- Real-time transcription (quality over speed)
- Mobile support
- Speaker diarization (nice to have later)
- Payment integration
