#!/bin/bash

echo "ThirdEye Installation Script"
echo "============================"

# Check OS
OS="$(uname)"

# Install FFmpeg
echo ""
echo "Installing FFmpeg..."
if [ "$OS" = "Darwin" ]; then
  if ! command -v brew &> /dev/null; then
    echo "Homebrew not found. Installing..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  fi
  brew install ffmpeg
elif [ "$OS" = "Linux" ]; then
  sudo apt-get update
  sudo apt-get install -y ffmpeg
fi

# Check Python
echo ""
echo "Checking Python..."
if command -v python3.11 &> /dev/null; then
  PYTHON=python3.11
elif command -v python3 &> /dev/null; then
  PYTHON=python3
else
  echo "Python 3.11+ not found. Please install it first."
  exit 1
fi
echo "Using $PYTHON"

# Install dependencies
echo ""
echo "Installing Python dependencies..."
$PYTHON -m pip install -r backend/requirements.txt

# Create .env if it doesn't exist
if [ ! -f backend/.env ]; then
  echo ""
  echo "Creating .env file..."
  cat > backend/.env << 'EOF'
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
EOF
  echo ".env created. Please edit backend/.env with your settings."
else
  echo ".env already exists — skipping."
fi

# Create directories
mkdir -p backend/queue
mkdir -p backend/transcripts

echo ""
echo "Installation complete!"
echo ""
echo "Next steps:"
echo "  1. Edit backend/.env with your SMTP and HuggingFace settings"
echo "  2. cd backend && uvicorn main:app --host 0.0.0.0 --port 8000"
echo "  3. Open http://localhost:8000 in your browser"
echo ""
