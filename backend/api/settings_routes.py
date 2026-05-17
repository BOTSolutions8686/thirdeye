import os
import smtplib
from email.mime.text import MIMEText
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User, UserSettings, UserSettingsResponse, UserSettingsUpdate
from auth import get_current_user

router = APIRouter(prefix="/settings", tags=["settings"])


def get_or_create_settings(db: Session, user: User) -> UserSettings:
    settings = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if not settings:
        settings = UserSettings(user_id=user.id, llm_provider="disabled")
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


@router.get("/", response_model=UserSettingsResponse)
def get_settings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    settings = get_or_create_settings(db, current_user)
    return settings


@router.put("/", response_model=UserSettingsResponse)
def update_settings(
    update: UserSettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    settings = get_or_create_settings(db, current_user)

    # Update only provided fields
    update_data = update.model_dump(exclude_none=True)
    for key, value in update_data.items():
        setattr(settings, key, value)

    db.commit()
    db.refresh(settings)
    return settings


@router.post("/test-smtp")
def test_smtp(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    settings = get_or_create_settings(db, current_user)

    # Use user settings with fallback to .env
    host = settings.smtp_host or os.getenv("SMTP_HOST", "email-smtp.us-east-1.amazonaws.com")
    port = settings.smtp_port or int(os.getenv("SMTP_PORT", "587"))
    username = settings.smtp_username or os.getenv("SMTP_USERNAME")
    password = settings.smtp_password or os.getenv("SMTP_PASSWORD")
    from_addr = settings.smtp_from or os.getenv("SMTP_FROM") or username
    to_addr = settings.notification_email or current_user.email

    if not username or not password:
        return {"success": False, "error": "SMTP credentials not configured"}

    try:
        msg = MIMEText("Your ThirdEye SMTP settings are working correctly.")
        msg["Subject"] = "ThirdEye — SMTP Test"
        msg["From"] = from_addr
        msg["To"] = to_addr

        with smtplib.SMTP(host, port) as server:
            server.ehlo()
            server.starttls()
            server.login(username, password)
            server.sendmail(from_addr, [to_addr], msg.as_string())

        return {"success": True, "message": f"Test email sent to {to_addr}"}

    except Exception as e:
        return {"success": False, "error": str(e)}
