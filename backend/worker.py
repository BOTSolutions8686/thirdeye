import os
import threading
import time
import logging
import urllib.request
import urllib.error
from datetime import datetime
from database import SessionLocal
from models import Job, Transcript, UserSettings
from services.notifications import send_transcript_ready_email, send_transcript_error_email
from services.summarizer import generate_summary

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

WORKER_DIR = os.path.dirname(os.path.abspath(__file__))
QUEUE_DIR = os.path.join(WORKER_DIR, "queue")
TRANSCRIPTS_DIR = os.path.join(WORKER_DIR, "transcripts")

# Transcription mode — read from env
WHISPER_MODE = os.getenv("WHISPER_MODE", "local")  # local or remote
WHISPER_REMOTE_URL = os.getenv("WHISPER_REMOTE_URL", "")  # e.g. http://100.72.154.108:8001
TRANSCRIBER_API_KEY = os.getenv("TRANSCRIBER_API_KEY", "transcriber-key-change-me")


class TranscriptionWorker:
    def __init__(self):
        self.QUEUE_DIR = QUEUE_DIR
        self.TRANSCRIPTS_DIR = TRANSCRIPTS_DIR
        self.poll_interval = 10
        self.running = False

        if WHISPER_MODE == "local":
            self._init_local()
        else:
            logger.info(f"Remote transcription mode — using {WHISPER_REMOTE_URL}")
            self.model = None
            self.diarization = None

    def _init_local(self):
        from faster_whisper import WhisperModel
        from pyannote.audio import Pipeline

        whisper_model_size = os.getenv("WHISPER_MODEL", "large-v3")
        logger.info(f"Loading Whisper {whisper_model_size}...")
        self.model = WhisperModel(whisper_model_size, device="cpu", compute_type="int8")
        logger.info("Whisper model loaded.")

        hf_token = os.getenv("HF_TOKEN")
        if hf_token:
            try:
                logger.info("Loading pyannote diarization pipeline...")
                self.diarization = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    token=hf_token
                )
                logger.info("Diarization pipeline loaded.")
            except Exception as e:
                logger.warning(f"Diarization failed to load: {e}. Speaker labels disabled.")
                self.diarization = None
        else:
            logger.info("No HF_TOKEN — diarization disabled.")
            self.diarization = None

    def start(self):
        self.running = True
        thread = threading.Thread(target=self._run, daemon=True)
        thread.start()
        logger.info("Transcription worker started.")

    def stop(self):
        self.running = False

    def _run(self):
        while self.running:
            try:
                self._process_next_job()
            except Exception as e:
                logger.error(f"Worker thread error: {e}")
            time.sleep(self.poll_interval)

    def _process_next_job(self):
        db = SessionLocal()
        try:
            job = db.query(Job).filter(
                Job.status == "PENDING",
                Job.audio_path != ""
            ).order_by(Job.created_at).first()
            if not job:
                return

            logger.info(f"Processing job {job.id} — {job.meeting_title or 'untitled'}")
            job.status = "PROCESSING"
            job.updated_at = datetime.utcnow()
            db.commit()

            self._transcribe(job.id)

        except Exception as e:
            logger.error(f"Error picking up job: {e}")
        finally:
            db.close()

    def _transcribe(self, job_id: int):
        db = SessionLocal()
        user_settings = None
        try:
            job = db.query(Job).filter(Job.id == job_id).first()

            audio_path = job.audio_path
            if not os.path.isabs(audio_path):
                audio_path = os.path.join(self.QUEUE_DIR, os.path.basename(audio_path))

            logger.info(f"Transcribing: {audio_path}")

            if WHISPER_MODE == "remote":
                result = self._transcribe_remote(audio_path)
            else:
                result = self._transcribe_local(audio_path)

            transcript_text = result["transcript"]
            word_count = result["word_count"]

            transcript_file = os.path.join(self.TRANSCRIPTS_DIR, f"{job.id}.txt")
            with open(transcript_file, "w", encoding="utf-8") as f:
                f.write(transcript_text)

            transcript = Transcript(job_id=job.id, raw_text=transcript_text, word_count=word_count)
            db.add(transcript)

            job.status = "COMPLETED"
            job.transcript_path = transcript_file
            job.updated_at = datetime.utcnow()
            db.commit()
            logger.info(f"Job {job.id} completed. Words: {word_count}")

            if job.user_id:
                user_settings = db.query(UserSettings).filter(UserSettings.user_id == job.user_id).first()

            summary = generate_summary(transcript_text, job.meeting_title or "Meeting", user_settings)
            send_transcript_ready_email(job, transcript, summary, user_settings)

        except Exception as e:
            logger.error(f"Transcription error for job {job_id}: {e}")
            try:
                job.status = "ERROR"
                job.error_message = str(e)
                job.updated_at = datetime.utcnow()
                db.commit()
                send_transcript_error_email(job, user_settings)
            except Exception:
                pass
        finally:
            db.close()

    def _transcribe_remote(self, audio_path: str) -> dict:
        """Send audio to remote transcriber service and get transcript back."""
        if not WHISPER_REMOTE_URL:
            raise ValueError("WHISPER_REMOTE_URL not configured")

        url = f"{WHISPER_REMOTE_URL.rstrip('/')}/transcribe?api_key={TRANSCRIBER_API_KEY}"

        with open(audio_path, "rb") as f:
            audio_data = f.read()

        filename = os.path.basename(audio_path)
        boundary = "----ThirdEyeBoundary"
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            f"Content-Type: audio/webm\r\n\r\n"
        ).encode() + audio_data + f"\r\n--{boundary}--\r\n".encode()

        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST"
        )

        logger.info(f"Sending to remote transcriber: {url}")
        with urllib.request.urlopen(req, timeout=600) as response:
            import json
            result = json.loads(response.read())
            logger.info(f"Remote transcription done. Words: {result.get('word_count', 0)}")
            return result

    def _transcribe_local(self, audio_path: str) -> dict:
        """Run Whisper locally."""
        # Convert to WAV first
        wav_path = audio_path.rsplit('.', 1)[0] + '_converted.wav'
        ret = os.system(f'ffmpeg -y -i "{audio_path}" -ar 16000 -ac 1 -f wav "{wav_path}" 2>/dev/null')
        process_path = wav_path if ret == 0 and os.path.exists(wav_path) else audio_path
        logger.info(f"Converted to WAV: {process_path}")

        segments, info = self.model.transcribe(
            process_path,
            language=None,
            beam_size=5,
            vad_filter=False,
            word_timestamps=False,
            condition_on_previous_text=False,
            temperature=0.0
        )
        whisper_segments = list(segments)
        logger.info(f"Whisper done. {len(whisper_segments)} segments.")

        if self.diarization and len(whisper_segments) > 0:
            try:
                logger.info("Running diarization...")
                diarization_result = self.diarization(process_path)
                annotation = diarization_result.speaker_diarization
                speaker_turns = []
                for turn, _, speaker in annotation.itertracks(yield_label=True):
                    if turn.start is not None and turn.end is not None:
                        speaker_turns.append((turn.start, turn.end, speaker))
                logger.info(f"Found {len(speaker_turns)} speaker turns")

                lines = []
                for seg in whisper_segments:
                    mid = (seg.start + seg.end) / 2
                    speaker = self._find_speaker(mid, speaker_turns)
                    label = self._format_speaker(speaker)
                    lines.append(f"{label}: {seg.text.strip()}")
                transcript_text = "\n".join(lines)
            except Exception as e:
                logger.warning(f"Diarization failed: {e}")
                transcript_text = "\n".join([s.text.strip() for s in whisper_segments])
        else:
            transcript_text = "\n".join([s.text.strip() for s in whisper_segments])

        # Cleanup temp WAV
        if os.path.exists(wav_path):
            try: os.unlink(wav_path)
            except: pass

        return {"transcript": transcript_text, "word_count": len(transcript_text.split())}

    def _find_speaker(self, timestamp, speaker_turns):
        if not speaker_turns:
            return "SPEAKER_00"
        for start, end, speaker in speaker_turns:
            if start is not None and end is not None and start <= timestamp <= end:
                return speaker
        valid = [(s, e, sp) for s, e, sp in speaker_turns if s is not None and e is not None]
        if not valid:
            return "SPEAKER_00"
        return min(valid, key=lambda t: min(abs(timestamp - t[0]), abs(timestamp - t[1])))[2]

    def _format_speaker(self, speaker_id):
        try:
            return f"Speaker {int(speaker_id.split('_')[-1]) + 1}"
        except:
            return speaker_id


worker = TranscriptionWorker()

def start_worker():
    worker.start()
