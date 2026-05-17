from fastapi import APIRouter, Depends, HTTPException, Query, Response, Header
from sqlalchemy.orm import Session
import os
from typing import Optional
from models import Job, Transcript
from database import get_db

router = APIRouter(prefix="/transcripts")


def verify_api_key(x_api_key: str = Header(..., alias="X-API-Key")):
    valid_key = os.getenv("THIRDEYE_API_KEY", "thirdeye-internal-key-change-me")
    if x_api_key != valid_key:
        raise HTTPException(status_code=401, detail="Invalid API key")


@router.get("/")
async def get_transcripts(
    status: Optional[str] = Query(None),
    limit: int = Query(20, le=100),
    db: Session = Depends(get_db),
    _: None = Depends(verify_api_key)
):
    query = db.query(Job, Transcript).outerjoin(
        Transcript, Transcript.job_id == Job.id
    )

    if status:
        query = query.filter(Job.status == status)

    rows = query.order_by(Job.updated_at.desc()).limit(limit).all()

    return [
        {
            "job_id": job.id,
            "meeting_title": job.meeting_title,
            "status": job.status,
            "created_at": job.created_at.isoformat(),
            "updated_at": job.updated_at.isoformat(),
            "word_count": transcript.word_count if transcript else None
        }
        for job, transcript in rows
    ]


@router.get("/{job_id}")
async def get_transcript(
    job_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(verify_api_key)
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    transcript = db.query(Transcript).filter(Transcript.job_id == job_id).first()

    return {
        "job_id": job.id,
        "meeting_title": job.meeting_title,
        "status": job.status,
        "created_at": job.created_at.isoformat(),
        "updated_at": job.updated_at.isoformat(),
        "transcript_text": transcript.raw_text if (job.status == "COMPLETED" and transcript) else None,
        "word_count": transcript.word_count if transcript else None,
        "error_message": job.error_message
    }


@router.get("/{job_id}/raw")
async def get_transcript_raw(
    job_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(verify_api_key)
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status != "COMPLETED":
        raise HTTPException(
            status_code=404,
            detail=f"Transcript not available — job status is {job.status}"
        )

    transcript = db.query(Transcript).filter(Transcript.job_id == job_id).first()
    if not transcript:
        raise HTTPException(status_code=404, detail="Transcript record not found")

    return Response(content=transcript.raw_text, media_type="text/plain")
