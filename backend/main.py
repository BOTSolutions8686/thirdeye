from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
import os
from database import init_db, get_db
from models import Job, JobResponse
from worker import start_worker
from api.jobs import router as jobs_router
from api.transcripts import router as transcripts_router
from api.auth_routes import router as auth_router
from api.settings_routes import router as settings_router

# Base directory — all relative paths resolve from here
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
QUEUE_DIR = os.path.join(BASE_DIR, "queue")
TRANSCRIPTS_DIR = os.path.join(BASE_DIR, "transcripts")
DASHBOARD_DIR = os.path.join(BASE_DIR, "..", "dashboard")

app = FastAPI(title="ThirdEye API")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(settings_router)
app.include_router(jobs_router)
app.include_router(transcripts_router)

@app.on_event("startup")
async def startup_event():
    init_db()
    os.makedirs(QUEUE_DIR, exist_ok=True)
    os.makedirs(TRANSCRIPTS_DIR, exist_ok=True)
    start_worker()

@app.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    return {
        "status": "ok",
        "version": "0.1.0"
    }

@app.get("/jobs", response_model=list[JobResponse])
async def get_jobs(db: Session = Depends(get_db)):
    jobs = db.query(Job).all()
    return jobs

@app.get("/recorder")
async def recorder():
    return FileResponse(os.path.join(DASHBOARD_DIR, "recorder.html"))

# Serve dashboard — must be last
app.mount("/", StaticFiles(directory=DASHBOARD_DIR, html=True), name="dashboard")
