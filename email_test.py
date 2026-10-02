import os
import smtplib
from email.message import EmailMessage

# --- Config (recommended: use environment variables) ---
GMAIL_USER = os.environ.get("GMAIL_USER")          # e.g. "you@gmail.com"
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD")  # 16-char app password

TO_EMAIL = "mathewchu041405@gmail.com"
SUBJECT = "Test email from Python"
BODY = """Hi!

This is a test email sent via Gmail SMTP using an app password.

— Python script
"""

def send_email():
    if not GMAIL_USER or not GMAIL_APP_PASSWORD:
        raise RuntimeError(
            "Missing env vars. Set GMAIL_USER and GMAIL_APP_PASSWORD before running."
        )

    msg = EmailMessage()
    msg["From"] = GMAIL_USER
    msg["To"] = TO_EMAIL
    msg["Subject"] = SUBJECT
    msg.set_content(BODY)

    # Gmail SMTP (TLS)
    with smtplib.SMTP("smtp.gmail.com", 587) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.login(GMAIL_USER, GMAIL_APP_PASSWORD)
        smtp.send_message(msg)

    print("Sent!")

if __name__ == "__main__":
    send_email()