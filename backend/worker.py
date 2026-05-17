import os
import threading
import time
import logging
from datetime import datetime
from faster_whisper import WhisperModel
from pyannote.audio import Pipeline
from database import SessionLocal
from models import Job, Transcript, UserSettings
from services.notifications import send_transcript_ready_email, send_transcript_error_email
from services.summarizer import generate_summary

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Paths relative to this file
WORKER_DIR = os.path.dirname(os.path.abspath(__file__))
QUEUE_DIR = os.path.join(WORKER_DIR, "queue")
TRANSCRIPTS_DIR = os.path.join(WORKER_DIR, "transcripts")


class TranscriptionWorker:
    def __init__(self):
        logger.info("Loading Whisper large-v3 model...")
        self.model = WhisperModel(
            model_size_or_path="large-v3",
            device="cpu",
            compute_type="int8"
        )
        logger.info("Whisper model loaded.")

        logger.info("Loading pyannote diarization pipeline...")
        hf_token = os.getenv("HF_TOKEN")
        try:
            self.diarization = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                token=hf_token
            )
            logger.info("Diarization pipeline loaded.")
        except Exception as e:
            logger.warning(f"Diarization pipeline failed to load: {e}. Will transcribe without speaker labels.")
            self.diarization = None

        self.QUEUE_DIR = QUEUE_DIR
        self.TRANSCRIPTS_DIR = TRANSCRIPTS_DIR
        self.poll_interval = 10
        self.running = False

    def start(self):
        self.running = True
        thread = threading.Thread(target=self._run, daemon=True)
        thread.start()
        logger.info("Transcription worker started.")

    def stop(self):
        self.running = False
        logger.info("Transcription worker stopped.")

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
        try:
            job = db.query(Job).filter(Job.id == job_id).first()

            audio_path = job.audio_path
            if not os.path.isabs(audio_path):
                audio_path = os.path.join(self.QUEUE_DIR, os.path.basename(audio_path))

            logger.info(f"Transcribing: {audio_path}")

            # Check if mic file exists — if so merge tab + mic
            mic_path = audio_path.replace("_tab.webm", "_mic.webm")
            wav_path = audio_path.replace("_tab.webm", "_final.wav")
            # Handle non-tab filenames (mic-only recording)
            if not audio_path.endswith("_tab.webm"):
                wav_path = audio_path.rsplit('.', 1)[0] + '.wav'
                mic_path = None  # no separate mic file

            if mic_path and os.path.exists(mic_path):
                logger.info(f"Mic file found — merging tab + mic audio")
                # Merge tab audio and mic audio — mix both streams
                merge_cmd = (
                    f'ffmpeg -y '
                    f'-i "{audio_path}" '
                    f'-i "{mic_path}" '
                    f'-filter_complex "[0:a][1:a]amix=inputs=2:duration=longest:dropout_transition=0[aout]" '
                    f'-map "[aout]" '
                    f'-ar 16000 -ac 1 -f wav "{wav_path}" 2>/dev/null'
                )
                ret = os.system(merge_cmd)
                if ret == 0 and os.path.exists(wav_path):
                    process_path = wav_path
                    logger.info(f"Merged to WAV: {wav_path}")
                else:
                    logger.warning("Merge failed — falling back to tab audio only")
                    # Fall back to just tab audio
                    convert_cmd = f'ffmpeg -y -i "{audio_path}" -ar 16000 -ac 1 -f wav "{wav_path}" 2>/dev/null'
                    os.system(convert_cmd)
                    process_path = wav_path if os.path.exists(wav_path) else audio_path
            else:
                logger.info("No mic file — converting tab audio only")
                # No mic file — just convert tab audio
                wav_path = audio_path.rsplit('.', 1)[0] + '.wav'
                convert_cmd = f'ffmpeg -y -i "{audio_path}" -ar 16000 -ac 1 -f wav "{wav_path}" 2>/dev/null'
                ret = os.system(convert_cmd)
                if ret == 0 and os.path.exists(wav_path):
                    process_path = wav_path
                    logger.info(f"Converted to WAV: {wav_path}")
                else:
                    process_path = audio_path
                    logger.warning("WAV conversion failed, using original file")

            # Step 1 — Whisper transcription with timestamps
            segments, info = self.model.transcribe(
                process_path,
                language=None,           # auto-detect per segment
                beam_size=5,
                vad_filter=False,
                word_timestamps=False,
                condition_on_previous_text=False,  # prevents language bleeding between segments
                temperature=0.0          # deterministic — reduces hallucination
            )
            whisper_segments = list(segments)
            logger.info(f"Whisper done. {len(whisper_segments)} segments.")

            # Step 2 — Diarization (who spoke when)
            if self.diarization is not None:
                try:
                    logger.info("Running diarization...")
                    diarization_result = self.diarization(process_path)
                    logger.info(f"Diarization done. Type: {type(diarization_result).__name__}, attrs: {[a for a in dir(diarization_result) if not a.startswith('_')][:10]}")

                    # Build speaker turn list
                    speaker_turns = []
                    # pyannote 4.x returns DiarizeOutput — extract Annotation from it
                    annotation = diarization_result.speaker_diarization
                    for turn, _, speaker in annotation.itertracks(yield_label=True):
                        speaker_turns.append((turn.start, turn.end, speaker))
                    logger.info(f"Found {len(speaker_turns)} speaker turns")

                    # Merge Whisper segments with speaker labels
                    transcript_lines = []
                    for seg in whisper_segments:
                        seg_mid = (seg.start + seg.end) / 2
                        speaker = self._find_speaker(seg_mid, speaker_turns)
                        label = self._format_speaker(speaker)
                        transcript_lines.append(f"{label}: {seg.text.strip()}")

                    transcript_text = "\n".join(transcript_lines)

                except Exception as e:
                    logger.warning(f"Diarization failed, falling back to plain transcript: {e}")
                    transcript_text = "\n".join([s.text.strip() for s in whisper_segments])
            else:
                # No diarization — plain transcript
                transcript_text = "\n".join([s.text.strip() for s in whisper_segments])

            word_count = len(transcript_text.split())

            transcript_file = os.path.join(self.TRANSCRIPTS_DIR, f"{job.id}.txt")
            with open(transcript_file, "w", encoding="utf-8") as f:
                f.write(transcript_text)

            transcript = Transcript(
                job_id=job.id,
                raw_text=transcript_text,
                word_count=word_count
            )
            db.add(transcript)

            job.status = "COMPLETED"
            job.transcript_path = transcript_file
            job.updated_at = datetime.utcnow()
            db.commit()
            logger.info(f"Job {job.id} completed. Words: {word_count}")

            # Get user settings for summarization and notification
            user_settings = None
            if job.user_id:
                user_settings = db.query(UserSettings).filter(UserSettings.user_id == job.user_id).first()

            # Generate summary if LLM configured
            summary = generate_summary(transcript_text, job.meeting_title or "Meeting", user_settings)
            if summary:
                logger.info(f"Summary generated for job {job.id}")
            else:
                logger.info(f"No summary generated for job {job.id}")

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

    def _find_speaker(self, timestamp, speaker_turns):
        """Find which speaker was talking at a given timestamp."""
        if not speaker_turns:
            return "SPEAKER_00"
        for start, end, speaker in speaker_turns:
            if start is not None and end is not None:
                if start <= timestamp <= end:
                    return speaker
        # If no match, find closest speaker turn
        valid_turns = [(s, e, sp) for s, e, sp in speaker_turns if s is not None and e is not None]
        if not valid_turns:
            return "SPEAKER_00"
        closest = min(valid_turns, key=lambda t: min(abs(timestamp - t[0]), abs(timestamp - t[1])))
        return closest[2]

    def _format_speaker(self, speaker_id):
        """Convert pyannote speaker ID to readable label."""
        # pyannote returns SPEAKER_00, SPEAKER_01 etc
        try:
            num = int(speaker_id.split("_")[-1]) + 1
            return f"Speaker {num}"
        except Exception:
            return speaker_id


# Single worker instance
worker = TranscriptionWorker()

def start_worker():
    worker.start()
