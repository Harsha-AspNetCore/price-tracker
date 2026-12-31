"""Sends email through the SMTP server that .env names, such as Mailpit."""

import os
import smtplib
from email.message import EmailMessage


def send_email(subject: str, text: str, html: str) -> None:
    """Sends one email with a plain-text body and an HTML version."""
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = os.environ["EMAIL_FROM"]
    message["To"] = os.environ["EMAIL_TO"]
    message.set_content(text)
    message.add_alternative(html, subtype="html")
    host = os.environ["SMTP_HOST"]
    port = int(os.environ["SMTP_PORT"])
    with smtplib.SMTP(host, port, timeout=10) as server:
        server.send_message(message)
