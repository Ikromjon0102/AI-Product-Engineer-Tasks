import re
import base64
from email.mime.text import MIMEText
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from django.conf import settings
from .models import UserToken


def send_email(to_email: str, subject: str, message_text: str, user_email: str, response_type="other", related_id=None):
    from .models import SentEmail  # ichkaridan import qilish kerak, circular importdan qochish uchun

    # Token olish
    token = UserToken.objects.filter(email=user_email).first()
    if not token:
        raise Exception("No token found for this Gmail account")

    creds = Credentials(
        token=token.access_token,
        refresh_token=token.refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
    )

    service = build("gmail", "v1", credentials=creds)

    message = MIMEText(message_text)
    message["to"] = to_email
    message["subject"] = subject

    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")
    body = {"raw": raw_message}

    sent = service.users().messages().send(userId="me", body=body).execute()

    # Log DBga yozish
    SentEmail.objects.create(
        to_email=to_email,
        subject=subject,
        body=message_text,
        related_message_id=related_id,
        response_type=response_type
    )

    return sent



def extract_order_id(text: str):
    """
    Email matnidan order_id ni ajratib olish.
    """
    text = text.lower()

    # 1. "order #12345" yoki "order id 12345"
    match = re.search(r"order(?:\s*id)?\s*[#:=-]?\s*([A-Za-z0-9\-]+)", text, re.IGNORECASE)
    if match:
        return match.group(1)

    # 2. "orderid=XYZ99" yoki "orderid: 12345"
    match = re.search(r"orderid\s*[=:]?\s*([A-Za-z0-9\-]+)", text, re.IGNORECASE)
    if match:
        return match.group(1)

    return None