import os
import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


def get_smtp_config(user_settings=None):
    """Get SMTP config — user settings take priority over .env"""
    if user_settings:
        host = user_settings.smtp_host or os.getenv("SMTP_HOST", "email-smtp.us-east-1.amazonaws.com")
        port = user_settings.smtp_port or int(os.getenv("SMTP_PORT", "587"))
        username = user_settings.smtp_username or os.getenv("SMTP_USERNAME")
        password = user_settings.smtp_password or os.getenv("SMTP_PASSWORD")
        from_addr = user_settings.smtp_from or os.getenv("SMTP_FROM") or username
        to_addr = user_settings.notification_email or os.getenv("NOTIFICATION_EMAIL")
    else:
        host = os.getenv("SMTP_HOST", "email-smtp.us-east-1.amazonaws.com")
        port = int(os.getenv("SMTP_PORT", "587"))
        username = os.getenv("SMTP_USERNAME")
        password = os.getenv("SMTP_PASSWORD")
        from_addr = os.getenv("SMTP_FROM") or username
        to_addr = os.getenv("NOTIFICATION_EMAIL")

    return host, port, username, password, from_addr, to_addr


def send_email(to_addr: str, subject: str, html_body: str, plain_body: str, user_settings=None):
    host, port, username, password, from_addr, _ = get_smtp_config(user_settings)

    if not username or not password:
        logger.error("SMTP credentials not configured")
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg.attach(MIMEText(plain_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(host, port) as server:
            server.ehlo()
            server.starttls()
            server.login(username, password)
            server.sendmail(from_addr, [to_addr], msg.as_string())
        logger.info(f"Email sent to {to_addr}")
    except Exception as e:
        logger.error(f"Failed to send email: {e}")


def build_transcript_email(job, transcript, summary: Optional[dict] = None) -> tuple[str, str]:
    """Build HTML and plain text email bodies."""
    meeting_title = job.meeting_title or "Untitled Meeting"
    date_str = job.created_at.strftime("%B %d, %Y at %I:%M %p") if job.created_at else ""
    word_count = transcript.word_count or 0

    # Build summary section
    summary_html = ""
    summary_plain = ""

    if summary:
        # Summary section
        summary_html += f"""
        <div style="background:#f0f7ff;border-left:4px solid #1a6fc4;padding:16px 20px;margin-bottom:24px;border-radius:0 8px 8px 0;">
            <h3 style="margin:0 0 8px;color:#1a6fc4;font-size:14px;text-transform:uppercase;letter-spacing:0.5px;">Meeting Summary</h3>
            <p style="margin:0;color:#374151;line-height:1.6;">{summary.get('summary', '')}</p>
        </div>"""
        summary_plain += f"SUMMARY\n{summary.get('summary', '')}\n\n"

        # Key points
        if summary.get("key_points"):
            points_html = "".join(f"<li style='margin-bottom:6px;color:#374151;'>{p}</li>" for p in summary["key_points"])
            summary_html += f"""
        <div style="margin-bottom:24px;">
            <h3 style="margin:0 0 12px;color:#1a1a2e;font-size:15px;">Key Points</h3>
            <ul style="margin:0;padding-left:20px;line-height:1.8;">{points_html}</ul>
        </div>"""
            summary_plain += "KEY POINTS\n" + "\n".join(f"• {p}" for p in summary["key_points"]) + "\n\n"

        # Action items
        if summary.get("action_items"):
            items_html = ""
            items_plain = ""
            for item in summary["action_items"]:
                items_html += f"""
                <tr>
                    <td style="padding:10px 12px;border-bottom:1px solid #e5e7eb;color:#374151;">{item.get('task', '')}</td>
                    <td style="padding:10px 12px;border-bottom:1px solid #e5e7eb;color:#374151;white-space:nowrap;">{item.get('owner', 'Unknown')}</td>
                    <td style="padding:10px 12px;border-bottom:1px solid #e5e7eb;color:#6b7280;white-space:nowrap;">{item.get('deadline', 'Not specified')}</td>
                </tr>"""
                items_plain += f"• {item.get('task', '')} — {item.get('owner', 'Unknown')} ({item.get('deadline', 'Not specified')})\n"

            summary_html += f"""
        <div style="margin-bottom:24px;">
            <h3 style="margin:0 0 12px;color:#1a1a2e;font-size:15px;">Action Items</h3>
            <table style="width:100%;border-collapse:collapse;font-size:14px;">
                <thead>
                    <tr style="background:#f9fafb;">
                        <th style="padding:8px 12px;text-align:left;color:#6b7280;font-weight:500;border-bottom:2px solid #e5e7eb;">Task</th>
                        <th style="padding:8px 12px;text-align:left;color:#6b7280;font-weight:500;border-bottom:2px solid #e5e7eb;">Owner</th>
                        <th style="padding:8px 12px;text-align:left;color:#6b7280;font-weight:500;border-bottom:2px solid #e5e7eb;">Deadline</th>
                    </tr>
                </thead>
                <tbody>{items_html}</tbody>
            </table>
        </div>"""
            summary_plain += "ACTION ITEMS\n" + items_plain + "\n"

        # Decisions
        if summary.get("decisions"):
            dec_html = "".join(f"<li style='margin-bottom:6px;color:#374151;'>{d}</li>" for d in summary["decisions"])
            summary_html += f"""
        <div style="margin-bottom:24px;">
            <h3 style="margin:0 0 12px;color:#1a1a2e;font-size:15px;">Decisions Made</h3>
            <ul style="margin:0;padding-left:20px;line-height:1.8;">{dec_html}</ul>
        </div>"""
            summary_plain += "DECISIONS\n" + "\n".join(f"• {d}" for d in summary["decisions"]) + "\n\n"

        # Next steps
        if summary.get("next_steps"):
            ns_html = "".join(f"<li style='margin-bottom:6px;color:#374151;'>{s}</li>" for s in summary["next_steps"])
            summary_html += f"""
        <div style="margin-bottom:24px;">
            <h3 style="margin:0 0 12px;color:#1a1a2e;font-size:15px;">Next Steps</h3>
            <ul style="margin:0;padding-left:20px;line-height:1.8;">{ns_html}</ul>
        </div>"""
            summary_plain += "NEXT STEPS\n" + "\n".join(f"• {s}" for s in summary["next_steps"]) + "\n\n"

    # Transcript section
    transcript_text = transcript.raw_text or ""
    summary_html += f"""
        <div style="margin-bottom:24px;">
            <h3 style="margin:0 0 12px;color:#1a1a2e;font-size:15px;">Full Transcript</h3>
            <div style="background:#f9fafb;border:1px solid #e5e7eb;border-radius:8px;padding:16px;font-family:monospace;font-size:13px;line-height:1.8;color:#374151;white-space:pre-wrap;max-height:400px;overflow:hidden;">{transcript_text[:3000]}{"..." if len(transcript_text) > 3000 else ""}</div>
        </div>"""
    summary_plain += f"TRANSCRIPT\n{transcript_text}\n"

    # Full HTML email
    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"></head>
<body style="margin:0;padding:0;background:#f5f7fa;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;">
    <div style="max-width:640px;margin:32px auto;background:white;border-radius:12px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,0.08);">

        <!-- Header -->
        <div style="background:#1a6fc4;padding:28px 32px;">
            <div style="color:white;font-size:22px;font-weight:700;margin-bottom:4px;">ThirdEye</div>
            <div style="color:rgba(255,255,255,0.75);font-size:13px;">Meeting Intelligence by BOT Solutions</div>
        </div>

        <!-- Meeting info -->
        <div style="padding:24px 32px;border-bottom:1px solid #e5e7eb;background:#fafafa;">
            <h2 style="margin:0 0 8px;color:#1a1a2e;font-size:20px;">{meeting_title}</h2>
            <div style="display:flex;gap:20px;flex-wrap:wrap;">
                <span style="font-size:13px;color:#6b7280;">📅 {date_str}</span>
                <span style="font-size:13px;color:#6b7280;">📝 {word_count:,} words</span>
                <span style="font-size:13px;color:#16a34a;font-weight:500;">✓ Transcript ready</span>
            </div>
        </div>

        <!-- Content -->
        <div style="padding:28px 32px;">
            {summary_html}
        </div>

        <!-- Footer -->
        <div style="padding:20px 32px;background:#f9fafb;border-top:1px solid #e5e7eb;">
            <p style="margin:0;font-size:12px;color:#9ca3af;text-align:center;">
                Powered by <strong>ThirdEye</strong> — Private AI Meeting Intelligence<br>
                <a href="https://botsolutions.tech" style="color:#1a6fc4;text-decoration:none;">BOT Solutions</a>
            </p>
        </div>
    </div>
</body>
</html>"""

    plain = f"""ThirdEye — Transcript Ready
===========================
Meeting: {meeting_title}
Date: {date_str}
Words: {word_count:,}

{summary_plain}
---
Powered by ThirdEye — BOT Solutions
https://botsolutions.tech"""

    return html, plain


def send_transcript_ready_email(job, transcript, summary: Optional[dict] = None, user_settings=None):
    _, _, _, _, _, to_addr = get_smtp_config(user_settings)
    if not to_addr:
        logger.error("No notification email configured")
        return

    meeting_title = job.meeting_title or "Untitled Meeting"
    subject = f"ThirdEye — Transcript Ready: {meeting_title}"
    html_body, plain_body = build_transcript_email(job, transcript, summary)
    send_email(to_addr, subject, html_body, plain_body, user_settings)


def send_transcript_error_email(job, user_settings=None):
    _, _, _, _, _, to_addr = get_smtp_config(user_settings)
    if not to_addr:
        return

    meeting_title = job.meeting_title or "Untitled Meeting"
    subject = f"ThirdEye — Transcription Failed: {meeting_title}"

    html = f"""<!DOCTYPE html>
<html>
<body style="font-family:-apple-system,sans-serif;background:#f5f7fa;padding:32px;">
    <div style="max-width:600px;margin:0 auto;background:white;border-radius:12px;overflow:hidden;">
        <div style="background:#1a6fc4;padding:24px 32px;color:white;font-size:20px;font-weight:700;">ThirdEye</div>
        <div style="padding:28px 32px;">
            <h2 style="color:#dc2626;margin:0 0 12px;">Transcription Failed</h2>
            <p style="color:#374151;">Meeting: <strong>{meeting_title}</strong></p>
            <p style="color:#374151;">Error: {job.error_message or 'Unknown error'}</p>
        </div>
    </div>
</body>
</html>"""

    plain = f"ThirdEye — Transcription Failed\nMeeting: {meeting_title}\nError: {job.error_message or 'Unknown error'}"
    send_email(to_addr, subject, html, plain, user_settings)
