from fastapi import APIRouter, Depends, HTTPException, File, UploadFile, Path
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from database import get_db
from models import Job, Transcript, JobResponse, JobCreate
import os

router = APIRouter(prefix="/jobs")

# Set QUEUE_DIR relative to this file's location
QUEUE_DIR = os.path.normpath(
    os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..", "queue"
    )
)

@router.post("/start", response_model=JobResponse, status_code=201)
async def create_job(job: JobCreate, db: Session = Depends(get_db)):
    """Create a new transcription job"""
    new_job = Job(**job.model_dump(), status="PENDING", audio_path="")
    db.add(new_job)
    db.commit()
    db.refresh(new_job)
    return new_job

@router.post("/{job_id}/upload", status_code=200)
async def upload_audio(
    job_id: int = Path(..., description="Job ID to associate with the upload"),
    file: UploadFile = File(..., description="Tab audio file"),
    db: Session = Depends(get_db)
):
    """Upload tab audio file for a job"""
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != "PENDING":
        raise HTTPException(
            status_code=400,
            detail=f"Job status must be PENDING, got {job.status}"
        )

    filename = f"{job_id}_tab.webm"
    file_path = os.path.join(QUEUE_DIR, filename)

    with open(file_path, "wb") as f:
        f.write(await file.read())

    job.audio_path = file_path
    db.commit()
    db.refresh(job)

    return {
        "job_id": job_id,
        "filename": filename,
        "status": "uploaded"
    }

@router.post("/{job_id}/upload-mic", status_code=200)
async def upload_mic_audio(
    job_id: int = Path(..., description="Job ID to associate with the mic upload"),
    file: UploadFile = File(..., description="Microphone audio file"),
    db: Session = Depends(get_db)
):
    """Upload microphone audio file for a job — will be merged with tab audio"""
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Allow upload even if tab audio already uploaded (status may be PENDING)
    filename = f"{job_id}_mic.webm"
    file_path = os.path.join(QUEUE_DIR, filename)

    with open(file_path, "wb") as f:
        f.write(await file.read())

    # Store mic path in a predictable location — worker will look for it
    return {
        "job_id": job_id,
        "filename": filename,
        "status": "mic_uploaded"
    }

@router.get("/{job_id}/status", status_code=200)
async def get_job_status(
    job_id: int = Path(..., description="Job ID to check status"),
    db: Session = Depends(get_db)
):
    """Get job status and transcript if completed"""
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    transcript_text = None
    error_message = None

    if job.status == "COMPLETED":
        transcript = db.query(Transcript).filter(Transcript.job_id == job_id).first()
        if transcript:
            transcript_text = transcript.raw_text
    elif job.status == "ERROR":
        error_message = job.error_message

    return {
        "job_id": job_id,
        "status": job.status,
        "meeting_title": job.meeting_title,
        "transcript_text": transcript_text,
        "error_message": error_message
    }
