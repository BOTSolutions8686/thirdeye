# ThirdEye

**Private AI-powered meeting transcription for Google Meet — multilingual, self-hosted, with AI meeting notes.**

ThirdEye records your Google Meet meetings via a browser-based recorder, transcribes them using Whisper, identifies speakers, generates AI meeting notes (summary, action items, decisions), and delivers everything to your inbox. No audio ever leaves your infrastructure.

---

## Features

- 🎙 **Browser recorder** — no extension needed, works in any Chrome tab
- 🧠 **Local Whisper transcription** — large-v3, runs on your own hardware
- 👥 **Speaker diarization** — identifies who said what
- 🌐 **Multilingual** — English, Arabic, Urdu, and 96 other languages
- 📋 **AI meeting notes** — summary, action items, decisions, next steps
- 📧 **HTML email delivery** — beautiful transcript email when ready
- 📊 **Web dashboard** — view and manage all transcripts
- 🔐 **Authentication** — email/password login with JWT
- ⚙️ **Per-user settings** — SMTP, notification email, LLM provider
- 🔌 **REST API** — integrate with any AI agent or workflow tool
- 🖥️ **Remote Whisper mode** — run Whisper on a separate machine (Mac Mini, home server)

---

## Architecture

ThirdEye supports two deployment modes:

### Mode 1 — Single Machine (simple)
Everything runs on one server. Good for personal use or small teams.

```
Browser → ThirdEye Server (web + API + Whisper + email)
```

### Mode 2 — Split (recommended for teams)
Web app on a cheap cloud server, heavy processing on local hardware.

```
Browser → Cloud Server ($6/mo) → Mac Mini / Local Server
              web app               Whisper transcription
              dashboard             Speaker diarization
              API + auth            Ollama summarization
              email delivery
```

This keeps your audio private on your own hardware while making the app accessible to your team from anywhere.

---

## Requirements

### Main Server
- Python 3.11+
- FFmpeg
- 1GB+ RAM (web app only, no Whisper needed in remote mode)

### Transcriber Service (if running Whisper locally)
- Python 3.11+
- FFmpeg
- 16GB+ RAM recommended (Whisper large-v3 needs ~6-8GB)
- HuggingFace account (for speaker diarization)

### Optional — AI Summarization
- Ollama (local) — `qwen3:14b` or similar
- Anthropic API key — Claude
- OpenAI API key — GPT-4

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/BOTSolutions8686/thirdeye.git
cd thirdeye
```

### 2. Run the install script

```bash
chmod +x install.sh
./install.sh
```

### 3. Configure environment

```bash
cp backend/.env.example backend/.env
nano backend/.env
```

Key settings:

```env
# Email (AWS SES SMTP or any SMTP)
SMTP_HOST=email-smtp.us-east-1.amazonaws.com
SMTP_PORT=587
SMTP_USERNAME=your_smtp_username
SMTP_PASSWORD=your_smtp_password
SMTP_FROM=noreply@yourdomain.com
NOTIFICATION_EMAIL=your@email.com

# Security
THIRDEYE_API_KEY=your-random-api-key
AUTH_SECRET_KEY=your-random-jwt-secret

# Whisper mode
WHISPER_MODE=local          # or "remote"
WHISPER_MODEL=large-v3      # or medium, small

# If WHISPER_MODE=remote — point to your transcriber service
WHISPER_REMOTE_URL=http://your-mac-mini-tailscale-ip:8001
TRANSCRIBER_API_KEY=your-transcriber-key
```

### 4. Start the server

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 5. Create your account

Open `http://your-server:8000` and register.

---

## Transcriber Service (for remote Whisper mode)

Run this on your Mac Mini or local server with GPU/good CPU:

### Setup

```bash
cd transcriber
cp .env.example .env
nano .env  # add HF_TOKEN and TRANSCRIBER_API_KEY
pip install -r requirements.txt
```

### HuggingFace setup (for speaker diarization)

1. Create account at [huggingface.co](https://huggingface.co)
2. Accept license: [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
3. Accept license: [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0)
4. Accept license: [pyannote/speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1)
5. Create token at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
6. Add to `.env` as `HF_TOKEN`

### Start

```bash
uvicorn main:app --host 0.0.0.0 --port 8001
```

Verify: `curl http://localhost:8001/health`

### Keep running in background

```bash
nohup uvicorn main:app --host 0.0.0.0 --port 8001 > transcriber.log 2>&1 &
```

---

## Usage

### Recording a meeting

1. Open `http://your-server:8000/recorder`
2. Enter your backend URL and meeting title
3. Click **Start Recording**
4. Allow microphone access
5. Join your Google Meet — **use speakers, not headphones**
6. Click **Stop & Transcribe** when done
7. Transcript and meeting notes arrive by email

### AI Summarization

Configure in dashboard Settings → AI Summarization:

- **Ollama (local)** — set base URL (e.g. `http://your-mac-mini:11434`) and model
- **Anthropic** — paste your API key, choose Claude model
- **OpenAI** — paste your API key, choose GPT model

### API access

```bash
# Login and get token
curl -X POST http://your-server:8000/auth/login \
  -F "username=you@email.com" \
  -F "password=yourpassword"

# List transcripts (use token from login)
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://your-server:8000/transcripts/

# Get raw transcript
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://your-server:8000/transcripts/1/raw
```

---

## Running as a service

### Main backend (systemd)

```ini
[Unit]
Description=ThirdEye Backend
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/thirdeye/backend
ExecStart=uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always
EnvironmentFile=/path/to/thirdeye/backend/.env

[Install]
WantedBy=multi-user.target
```

### Transcriber service (systemd)

```ini
[Unit]
Description=ThirdEye Transcriber
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/thirdeye/transcriber
ExecStart=uvicorn main:app --host 0.0.0.0 --port 8001
Restart=always
EnvironmentFile=/path/to/thirdeye/transcriber/.env

[Install]
WantedBy=multi-user.target
```

---

## Tech Stack

| Component | Technology |
|---|---|
| Backend | FastAPI (Python) |
| Database | SQLite (upgradeable to PostgreSQL) |
| Transcription | faster-whisper large-v3 |
| Diarization | pyannote.audio 4.x |
| Summarization | Ollama / Anthropic / OpenAI |
| Auth | JWT (python-jose) |
| Email | SMTP (AWS SES or any provider) |
| Dashboard | React (single-file, no build step) |

---

## Built by

[BOT Solutions](https://botsolutions.tech) — ERP implementation and AI-powered business automation.

---

## License

MIT
