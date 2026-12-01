import os
import smtplib
import ssl
from email.message import EmailMessage


def send_email(to_email: str, subject: str, body: str) -> bool:
    smtp_host = os.getenv("SMTP_HOST")
    app_environment = os.getenv("APP_ENV", "development").lower()

    if not smtp_host:
        if app_environment == "production":
            raise RuntimeError("SMTP_HOST must be configured in production")

        print("\n--- DEVELOPMENT EMAIL PREVIEW ---")
        print(f"To: {to_email}")
        print(f"Subject: {subject}")
        print(body)
        print("--- END EMAIL PREVIEW ---\n")
        return False

    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME", "")
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    from_email = os.getenv("SMTP_FROM", smtp_username)

    if not from_email:
        raise RuntimeError("Set SMTP_FROM or SMTP_USERNAME")

    message = EmailMessage()
    message["From"] = from_email
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(body)

    with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
        server.starttls(context=ssl.create_default_context())

        if smtp_username:
            server.login(smtp_username, smtp_password)

        server.send_message(message)

    return True