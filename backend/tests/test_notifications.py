import os
from backend.services.notifications import email_service

def test_email_service():
    # Test environment variables
    os.environ["SMTP_SERVER"] = "smtp.example.com"
    os.environ["SMTP_PORT"] = "587"
    os.environ["SMTP_USERNAME"] = "test@example.com"
    os.environ["SMTP_PASSWORD"] = "password123"
    
    # Test successful send
    result = email_service.send_test_email("test@example.com", "Test Subject", "Test Body")
    assert result.success, "Failed to send test email"
    
    # Test error handling
    os.environ["SMTP_SERVER"] = "invalid.smtp.com"
    result = email_service.send_test_email("test@example.com", "Test Subject", "Test Body")
    assert not result.success, "Should fail with invalid SMTP server"

if __name__ == "__main__":
    test_email_service()