# ThirdEye

**AI-powered meeting transcription for Google Meet — private, self-hosted, multilingual.**

ThirdEye records your Google Meet meetings, transcribes them locally using Whisper, identifies speakers, and delivers a clean transcript to your inbox. No audio ever leaves your server.

---

## Features

- 🎙 **Browser-based recorder** — no extension needed, works in any Chrome tab
- 🧠 **Local transcription** — Whisper large-v3, runs on your own hardware
- 👥 **Speaker diarization** — identifies who said what
- 🌐 **Multilingual** — English, Arabic, Urdu, and 96 other languages
- 📧 **Email delivery** — transcript sent to your inbox when ready
- 📊 **Web dashboard** — view and search all transcripts
- 🔌 **API access** — integrate with any AI agent or workflow tool

---

## Requirements

- Python 3.11+
- FFmpeg
- 16GB+ RAM (24GB recommended for Whisper large-v3)
- AWS SES account (for email notifications)
- HuggingFace account (for speaker diarization)

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/botsolutions/thirdeye.git
cd thirdeye
```

### 2. Run the install script

```bash
chmod +x install.sh
./install.sh
```

This will:
- Install Python dependencies
- Install FFmpeg via Homebrew (macOS) or apt (Linux)
- Create the `.env` configuration file
- Download Whisper large-v3 model on first run

### 3. Configure environment

Edit `.env` with your settings:

```env
# Email (AWS SES SMTP)
SMTP_HOST=email-smtp.us-east-1.amazonaws.com
SMTP_PORT=587
SMTP_USERNAME=your_ses_smtp_username
SMTP_PASSWORD=your_ses_smtp_password
SMTP_FROM=notifications@yourdomain.com

# Notifications
NOTIFICATION_EMAIL=your@email.com

# API Security
THIRDEYE_API_KEY=change-this-to-a-secure-random-key

# HuggingFace (for speaker diarization)
HF_TOKEN=hf_your_token_here
```

### 4. HuggingFace setup (for speaker diarization)

1. Create a free account at [huggingface.co](https://huggingface.co)
2. Accept license at [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
3. Accept license at [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0)
4. Accept license at [pyannote/speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1)
5. Create an access token at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
6. Add token to `.env` as `HF_TOKEN`

### 5. Start the server

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 6. Open the dashboard

Navigate to `http://localhost:8000` in your browser.

---

## Usage

### Recording a meeting

1. Open `http://your-server:8000/recorder`
2. Enter your backend URL and API key
3. Enter a meeting title (optional)
4. Click **Start Recording**
5. Allow microphone access when prompted
6. Join your Google Meet — **use speakers, not headphones** so the mic captures all voices
7. Click **Stop Recording** when done
8. You'll receive an email when the transcript is ready

### Viewing transcripts

Open `http://your-server:8000` to access the dashboard.

### API access

```bash
# List all transcripts
curl -H "X-API-Key: your-api-key" http://your-server:8000/transcripts/

# Get a specific transcript
curl -H "X-API-Key: your-api-key" http://your-server:8000/transcripts/1

# Get raw transcript text
curl -H "X-API-Key: your-api-key" http://your-server:8000/transcripts/1/raw
```

---

## Running as a service (systemd)

```ini
[Unit]
Description=ThirdEye Transcription Service
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/thirdeye/backend
ExecStart=/usr/local/bin/uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always
EnvironmentFile=/path/to/thirdeye/backend/.env

[Install]
WantedBy=multi-user.target
```

---

## Architecture

```
Browser Recorder (getUserMedia)
    ↓ WebM audio upload
FastAPI Backend
    ↓ FFmpeg converts to WAV
Whisper large-v3 (local)
    ↓ transcript text
pyannote speaker diarization
    ↓ speaker labels
Email notification (AWS SES)
    ↓
Web Dashboard / API
```

---

## Built by

[BOT Solutions](https://botsolutions.tech) — ERP implementation and AI-powered business automation.

---

## License

MIT
