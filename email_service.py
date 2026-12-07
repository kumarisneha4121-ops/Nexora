import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()


def send_email(to_address, subject, body):
    sender_email = os.getenv("SENDER_EMAIL") or os.getenv("BOT_EMAIL")
    raw_password = os.getenv("SENDER_PASSWORD") or os.getenv("BOT_PASSWORD") or ""
    sender_password = raw_password.replace(" ", "")

    if not sender_email or not sender_password:
        raise ValueError("Missing SENDER_EMAIL or SENDER_PASSWORD in .env")

    msg = MIMEMultipart()
    msg["From"] = f"Nexora AI Agent <{sender_email}>"
    msg["To"] = to_address
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, to_address, msg.as_string())

    print(f"Success: Email sent to {to_address}")
    return f"Success: Email sent to {to_address}"