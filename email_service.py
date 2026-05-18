import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv

load_dotenv()

def send_email(to_address, subject, body):
    sender_email = os.getenv("BOT_EMAIL")
    sender_password = os.getenv("BOT_PASSWORD")

    if not sender_email or not sender_password:
        return "Error: Bot email credentials not found in .env"

    try:
        
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = to_address
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls() 
        server.login(sender_email, sender_password)
        text = msg.as_string()
        server.sendmail(sender_email, to_address, text)
        server.quit()

        return f"Success: Email sent to {to_address}"

    except Exception as e:
        return f"Failed to send email: {str(e)}"