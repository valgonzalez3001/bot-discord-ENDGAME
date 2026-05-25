import os
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()


EMAIL_TEMPLATES = {
    "es": {
        "subject": "Duda sin resolver en Discord",
        "body": """
Hola,

Un usuario ha indicado que su duda no ha sido resuelta.

Usuario: {username}
Canal: {channel_name}

Duda original:
{question}

Por favor, revisa el canal de Discord y contacta con el usuario.

Un saludo.
""",
    },
    "en": {
        "subject": "Unresolved question in Discord",
        "body": """
Hello,

A user has indicated that their question has not been resolved.

User: {username}
Channel: {channel_name}

Original question:
{question}

Please review the Discord channel and contact the user.

Best regards.
""",
    },
}

EMAIL_LANGUAGE_FALLBACKS = {
    "fi": "en",
    "sr": "en",
}


def send_unresolved_email(username: str, question: str, channel_name: str, language: str = "es"):
    gmail_user = os.getenv("GMAIL_USER")
    gmail_password = os.getenv("GMAIL_APP_PASSWORD")
    owner_email = os.getenv("OWNER_EMAIL")

    email_language = EMAIL_LANGUAGE_FALLBACKS.get(language, language)
    template = EMAIL_TEMPLATES.get(email_language, EMAIL_TEMPLATES["es"])
    subject = template["subject"]
    body = template["body"].format(
        username=username,
        channel_name=channel_name,
        question=question,
    )

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = gmail_user
    msg["To"] = owner_email

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(gmail_user, gmail_password)
        server.send_message(msg)
