import smtplib
import os
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

class SMTPClient:
    def __init__(self):
        self.email = os.getenv("SMTP_EMAIL")
        self.password = os.getenv("SMTP_PASSWORD")
        self.server_addr = "smtp.gmail.com"
        self.port = 587
        
        if not self.email or not self.password:
            print("⚠️ WARNING: SMTP credentials missing in .env (SMTP_EMAIL, SMTP_PASSWORD)")

    def send_email(self, to_email, subject, body):
        if not self.email or not self.password:
            print(f"❌ Cannot send to {to_email}: Missing credentials.")
            return False
            
        try:
            message = MIMEMultipart()
            message['From'] = f"Agent Outreach <{self.email}>"
            message['To'] = to_email
            message['Subject'] = subject
            message.attach(MIMEText(body, 'plain'))

            server = smtplib.SMTP(self.server_addr, self.port)
            server.starttls()
            server.login(self.email, self.password)
            server.send_message(message)
            server.quit()
            
            print(f"✅ Email sent successfully to {to_email}")
            return True
        except Exception as e:
            print(f"❌ Error sending to {to_email}: {e}")
            return False

# Singleton instance
smtp_client = SMTPClient()
