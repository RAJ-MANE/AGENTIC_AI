import os
import re
import sys
from src.utils.smtp_client import smtp_client

def parse_and_send(report_path):
    if not os.path.exists(report_path):
        print(f"❌ Report file not found: {report_path}")
        return

    with open(report_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Find the Outreach section
    outreach_sections = re.split(r"## 📧 Drafted Outreach Campaigns", content)
    if len(outreach_sections) < 2:
        print("❌ Could not find Outreach section in report.")
        return

    outreach_content = outreach_sections[1].split("---")[0] # Get raw content before next section
    
    # Split by the triple dashes used in the drafts
    # We look for blocks between ---
    emails = re.findall(r"To: (.*?) <(.*?)>\nSubject: (.*?)\n\n(.*?)(?=---|\Z)", outreach_content, re.DOTALL)

    if not emails:
        print("❌ No emails found to send. Check the report format.")
        return

    print(f"📧 Found {len(emails)} emails in report. Starting delivery...")
    
    for name, email_addr, subject, body in emails:
        print(f"\n📤 Preparing email for: {name} ({email_addr})")
        success = smtp_client.send_email(email_addr, subject, body)
        if not success:
            print(f"⚠️ Failed to send to {email_addr}")
        
    print("\n✅ Bulk send operation complete.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m src.send_emails <report_path>")
    else:
        parse_and_send(sys.argv[1])
