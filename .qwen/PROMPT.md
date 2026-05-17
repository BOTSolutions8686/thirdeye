# QWEN TASK — P1-T02: User Settings

## Project Context
ThirdEye is a self-hosted Google Meet transcription service. Backend is FastAPI + SQLite. Auth system already exists (JWT). This task adds per-user settings stored in the database — SMTP config, notification email, and LLM provider for AI summarization.

## Your Task
Add user settings to ThirdEye.
Files to create:
- backend/api/settings_routes.py — settings CRUD endpoints

Files to modify:
- backend/models.py — add UserSettings model and schemas

---

## Existing Code Reference

### backend/auth.py (for the get_current_user dependency)
```python
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from database import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    # Returns the User object for the authenticated user
    # Raises 401 if token is invalid
    ...
```

### backend/models.py (current User model)
```python
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
```

---

## Requirements

### backend/models.py — ADD UserSettings model (keep all existing code)

**UserSettings SQLAlchemy model:**
- id: Integer PK
- user_id: Integer FK → users.id, unique=True (one settings row per user)
- notification_email: String nullable (where to send transcript emails)
- smtp_host: String nullable
- smtp_port: Integer nullable
- smtp_username: String nullable
- smtp_password: String nullable
- smtp_from: String nullable
- llm_provider: String nullable — one of: "ollama", "anthropic", "openai", "disabled"
- llm_model: String nullable — e.g. "qwen3:14b", "claude-sonnet-4-20250514", "gpt-4o"
- llm_api_key: String nullable — API key for Anthropic or OpenAI
- llm_base_url: String nullable — base URL for Ollama e.g. "http://localhost:11434"
- updated_at: DateTime default now

**Pydantic schemas to add:**
```
UserSettingsResponse — all fields except smtp_password (omit for security), with from_attributes=True
UserSettingsUpdate — all fields optional (partial update pattern)
```

### backend/api/settings_routes.py
Router with prefix "/settings", all endpoints require JWT auth via get_current_user dependency.

**GET /settings**
- Returns current user's settings
- If no settings row exists yet: return defaults (all null, llm_provider="disabled")
- Response: UserSettingsResponse

**PUT /settings**
- Body: UserSettingsUpdate (all fields optional)
- If settings row doesn't exist: create it
- If exists: update only provided fields (ignore None values)
- Return updated UserSettingsResponse
- HTTP 200

**POST /settings/test-smtp**
- No body needed
- Uses current user's SMTP settings (fall back to .env values if user settings are null)
- Send a test email to notification_email (or user's email if notification_email is null)
- Subject: "ThirdEye — SMTP Test"
- Body: "Your SMTP settings are working correctly."
- Return {"success": true, "message": "Test email sent"} or {"success": false, "error": "..."}
- Never raise HTTP error — always return JSON with success/error

**SMTP fallback logic for test-smtp:**
```python
import os
host = user_settings.smtp_host or os.getenv("SMTP_HOST", "email-smtp.us-east-1.amazonaws.com")
port = user_settings.smtp_port or int(os.getenv("SMTP_PORT", "587"))
username = user_settings.smtp_username or os.getenv("SMTP_USERNAME")
password = user_settings.smtp_password or os.getenv("SMTP_PASSWORD")
from_addr = user_settings.smtp_from or os.getenv("SMTP_FROM", os.getenv("SMTP_USERNAME"))
to_addr = user_settings.notification_email or current_user.email
```

---

## Output
Save files to:
- /Users/talhakafeel/Library/Mobile Documents/com~apple~CloudDocs/Projects/Thirdeye/backend/api/settings_routes.py
- /Users/talhakafeel/Library/Mobile Documents/com~apple~CloudDocs/Projects/Thirdeye/backend/models.py (modify — add UserSettings model and schemas only)

---

## Do NOT
- Do not modify main.py — Claude will wire the router
- Do not remove any existing models or schemas
- Do not use async database sessions
- Do not use next(get_db()) — always use Depends(get_db)
- Do not store smtp_password in UserSettingsResponse schema
- Do not update any .ai/ markdown files
- Do not mark any tasks complete
- If unclear, add a comment explaining your assumption
