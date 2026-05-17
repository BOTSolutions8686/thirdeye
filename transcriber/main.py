import os
import logging
import tempfile
import subprocess
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from faster_whisper import WhisperModel
from pyannote.audio import Pipeline
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="ThirdEye Transcriber", version="0.1.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Load models once at startup
whisper_model = None
diarization_pipeline = None

WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL", "large-v3")
HF_TOKEN = os.getenv("HF_TOKEN")
TRANSCRIBER_API_KEY = os.getenv("TRANSCRIBER_API_KEY", "transcriber-key-change-me")


@app.on_event("startup")
async def startup():
    global whisper_model, diarization_pipeline

    logger.info(f"Loading Whisper {WHISPER_MODEL_SIZE}...")
    whisper_model = WhisperModel(WHISPER_MODEL_SIZE, device="cpu", compute_type="int8")
    logger.info("Whisper loaded.")

    if HF_TOKEN:
        try:
            logger.info("Loading diarization pipeline...")
            diarization_pipeline = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                token=HF_TOKEN
            )
            logger.info("Diarization loaded.")
        except Exception as e:
            logger.warning(f"Diarization failed to load: {e}. Speaker labels disabled.")
    else:
        logger.info("No HF_TOKEN — diarization disabled.")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "whisper": WHISPER_MODEL_SIZE,
        "diarization": diarization_pipeline is not None
    }


@app.post("/transcribe")
async def transcribe(
    file: UploadFile = File(...),
    api_key: str = ""
):
    # Simple API key check
    if api_key != TRANSCRIBER_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")

    if not whisper_model:
        raise HTTPException(status_code=503, detail="Whisper model not loaded")

    # Save uploaded file to temp location
    suffix = os.path.splitext(file.filename)[1] or ".webm"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    try:
        # Convert to WAV
        wav_path = tmp_path.replace(suffix, ".wav")
        ret = os.system(f'ffmpeg -y -i "{tmp_path}" -ar 16000 -ac 1 -f wav "{wav_path}" 2>/dev/null')
        process_path = wav_path if ret == 0 and os.path.exists(wav_path) else tmp_path

        # Transcribe with Whisper
        logger.info(f"Transcribing {file.filename}...")
        segments, info = whisper_model.transcribe(
            process_path,
            language=None,
            beam_size=5,
            vad_filter=False,
            word_timestamps=False,
            condition_on_previous_text=False,
            temperature=0.0
        )
        whisper_segments = list(segments)
        logger.info(f"Whisper done. {len(whisper_segments)} segments. Language: {info.language}")

        # Diarization
        if diarization_pipeline and len(whisper_segments) > 0:
            try:
                diarization_result = diarization_pipeline(process_path)
                annotation = diarization_result.speaker_diarization

                speaker_turns = []
                for turn, _, speaker in annotation.itertracks(yield_label=True):
                    if turn.start is not None and turn.end is not None:
                        speaker_turns.append((turn.start, turn.end, speaker))

                lines = []
                for seg in whisper_segments:
                    mid = (seg.start + seg.end) / 2
                    speaker = _find_speaker(mid, speaker_turns)
                    label = _format_speaker(speaker)
                    lines.append(f"{label}: {seg.text.strip()}")
                transcript_text = "\n".join(lines)

            except Exception as e:
                logger.warning(f"Diarization failed: {e}. Using plain transcript.")
                transcript_text = "\n".join([s.text.strip() for s in whisper_segments])
        else:
            transcript_text = "\n".join([s.text.strip() for s in whisper_segments])

        word_count = len(transcript_text.split())
        logger.info(f"Done. Words: {word_count}")

        return {
            "transcript": transcript_text,
            "word_count": word_count,
            "language": info.language,
            "segments": len(whisper_segments)
        }

    finally:
        # Cleanup temp files
        for p in [tmp_path, wav_path if 'wav_path' in locals() else None]:
            if p and os.path.exists(p):
                try: os.unlink(p)
                except: pass


def _find_speaker(timestamp, speaker_turns):
    if not speaker_turns:
        return "SPEAKER_00"
    for start, end, speaker in speaker_turns:
        if start <= timestamp <= end:
            return speaker
    valid = [(s, e, sp) for s, e, sp in speaker_turns if s is not None and e is not None]
    if not valid:
        return "SPEAKER_00"
    return min(valid, key=lambda t: min(abs(timestamp - t[0]), abs(timestamp - t[1])))[2]


def _format_speaker(speaker_id):
    try:
        num = int(speaker_id.split("_")[-1]) + 1
        return f"Speaker {num}"
    except:
        return speaker_id
