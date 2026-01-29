import os

from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import APIKeyHeader
from loguru import logger
from pydantic import BaseModel

# Load environment variables from .env file
load_dotenv()

app = FastAPI(
    title="Email Service API",
    description="API for sending emails using SMTP",
    version="1.0.0"
)

# SMTP Configuration
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = os.getenv("SMTP_PORT", 587)
USERNAME = os.getenv("SMTP_USERNAME", "<EMAIL>")
PASSWORD = os.getenv("SMTP_PASSWORD", "<PASSWORD>")

# API Key Configuration
API_KEY = os.getenv("API_KEY", "your-secret-api-key-here")
API_KEY_NAME = "X-API-Key"

# API Key Header
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


async def verify_api_key(api_key: str = Depends(api_key_header)):
    """
    Verify the API key from the request header.
    """
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key is missing. Please provide X-API-Key header.",
        )
    if api_key != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key.",
        )
    return api_key


class EmailRequest(BaseModel):
    email_from: str
    email_to: str
    subject: str
    body: str


def send_email_sync(email_from: str, subject: str, html_content: str, recipients: str):
    import smtplib
    from email.utils import formatdate
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText

    try:
        # Create message
        msg = MIMEMultipart('mixed')  # Use 'mixed' for attachments
        msg['Subject'] = subject
        msg['From'] = email_from
        msg['To'] = recipients
        msg['Date'] = formatdate(localtime=True)

        # Attach the HTML content
        msg.attach(MIMEText(html_content, 'html'))

        with smtplib.SMTP(SMTP_SERVER, int(SMTP_PORT), timeout=10) as server:
            server.starttls()
            server.login(USERNAME, PASSWORD)
            server.send_message(msg)
        logger.info(f"Email sent successfully to {recipients}")
        return "Email sent successfully"
    except smtplib.SMTPException as e:
        logger.error(f"Failed to send email: {str(e)}")
        return str(e)
    except Exception as e:
        logger.error(f"Unexpected error while sending email: {str(e)}")
        return str(e)


@app.post("/send-email")
async def send_email(
    request: EmailRequest,
    api_key: str = Depends(verify_api_key)
):
    """
    Send an email using SMTP.
    Requires X-API-Key header for authentication.
    """
    email_from = request.email_from
    email_to = request.email_to
    subject = request.subject
    body = request.body
    message = send_email_sync(email_from=email_from, subject=subject, html_content=body, recipients=email_to)
    return {"message": message}
