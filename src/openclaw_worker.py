"""
openclaw_worker.py — Autonomous background lead-generation worker.

Uses the OpenClaw CLI agent (with BeautifulSoup fallback) to periodically
discover new companies in target niches, extract contact info, and insert
them directly into the leads database.

Usage:
    python src/openclaw_worker.py                     # run once
    python src/openclaw_worker.py --loop --interval 60  # run every 60 min
"""

import os
import sys
import json
import time
import random
import subprocess
import argparse
from datetime import datetime

# Ensure project root is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from leads_db import add_leads_bulk, get_all_leads
from src.tools.scrape_tool import scrape_and_extract_emails

# ─── Configuration ──────────────────────────────────────────────────────────
NICHES = [
    "AI Startups in Healthcare",
    "B2B SaaS companies in Fintech",
    "Machine Learning companies in Cybersecurity",
    "EdTech startups using AI",
    "AI-powered Marketing Automation tools",
    "Climate Tech and Clean Energy startups",
    "DevOps and Infrastructure AI startups",
    "Generative AI tools for enterprises",
    "AI companies in Supply Chain & Logistics",
    "RPA and Intelligent Automation startups",
]

MAX_LEADS_PER_RUN = 5


# ─── Helpers ────────────────────────────────────────────────────────────────
def _search_companies(niche: str) -> list[str]:
    """Use Serper.dev (Google Search API) to find company websites for a niche."""
    api_key = os.environ.get("SERPER_API_KEY", "")
    if not api_key:
        print("[Worker] SERPER_API_KEY not set — using hardcoded demo URLs.")
        return [
            "https://www.scale.com",
            "https://www.huggingface.co",
            "https://www.cohere.com",
        ]

    import requests
    try:
        resp = requests.post(
            "https://google.serper.dev/search",
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            json={"q": niche, "num": MAX_LEADS_PER_RUN},
            timeout=10,
        )
        resp.raise_for_status()
        results = resp.json().get("organic", [])
        return [r["link"] for r in results[:MAX_LEADS_PER_RUN] if "link" in r]
    except Exception as e:
        print(f"[Worker] Serper search failed: {e}")
        return []


def _extract_leads_from_scrape(scrape_result: dict, url: str, niche: str) -> list[dict]:
    """Turn a scrape_and_extract_emails() result into one or more lead dicts."""
    company_name = url.replace("https://", "").replace("http://", "").split("/")[0]
    company_name = company_name.replace("www.", "").split(".")[0].title()

    summary = scrape_result.get("summary", "")[:500]
    page_emails = scrape_result.get("emails_from_page", [])
    hunter_contacts = scrape_result.get("emails_from_hunter", [])

    leads = []

    # Priority 1: Hunter.io contacts (have name + title)
    for contact in hunter_contacts:
        name = f"{contact.get('first_name', '')} {contact.get('last_name', '')}".strip()
        leads.append({
            "Name": name,
            "Email": contact.get("email", ""),
            "Phone": "",
            "Company": company_name,
            "Title": contact.get("position", ""),
            "Country": "",
            "Source": f"OpenClaw Worker + Hunter.io ({niche})",
            "Notes": summary,
            "Score": "",
            "Status": "New",
        })

    # Priority 2: Emails found on the page (no name usually)
    seen_emails = {c.get("email", "").lower() for c in hunter_contacts}
    for email in page_emails:
        if email.lower() not in seen_emails:
            seen_emails.add(email.lower())
            leads.append({
                "Name": "",
                "Email": email,
                "Phone": "",
                "Company": company_name,
                "Title": "",
                "Country": "",
                "Source": f"OpenClaw Worker — page scrape ({niche})",
                "Notes": summary,
                "Score": "",
                "Status": "New",
            })

    # Fallback: if no emails at all, still save the company
    if not leads:
        leads.append({
            "Name": "",
            "Email": "",
            "Phone": "",
            "Company": company_name,
            "Title": "",
            "Country": "",
            "Source": f"OpenClaw Worker ({niche})",
            "Notes": summary,
            "Score": "",
            "Status": "New",
        })

    return leads


def _is_duplicate(company: str, existing_companies: set) -> bool:
    return company.lower() in existing_companies


# ─── Main Logic ─────────────────────────────────────────────────────────────
def run_once():
    """Execute one lead-hunting cycle."""
    niche = random.choice(NICHES)
    print(f"\n{'='*60}")
    print(f"[Worker] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"[Worker] Hunting leads for: {niche}")
    print(f"{'='*60}")

    # Step 1 — find companies via web search
    urls = _search_companies(niche)
    if not urls:
        print("[Worker] No URLs found. Skipping this cycle.")
        return 0

    # Step 2 — get existing companies to avoid duplicates
    existing_leads = get_all_leads()
    existing_companies = {
        lead.get("Company", "").lower()
        for lead in existing_leads
        if lead.get("Company")
    }

    # Step 3 — scrape each URL, extract emails, and build lead records
    new_leads = []
    for url in urls:
        print(f"[Worker] Scraping: {url}")
        try:
            scrape_result = scrape_and_extract_emails(url)

            if "Error" in scrape_result.get("summary", ""):
                print(f"[Worker]   ⚠ Scrape failed, skipping: {url}")
                continue

            leads = _extract_leads_from_scrape(scrape_result, url, niche)

            for lead in leads:
                if _is_duplicate(lead["Company"], existing_companies) and lead["Email"] == "":
                    print(f"[Worker]   ⏭ Duplicate (no email), skipping: {lead['Company']}")
                    continue

                new_leads.append(lead)
                existing_companies.add(lead["Company"].lower())
                email_info = f" | 📧 {lead['Email']}" if lead['Email'] else ""
                print(f"[Worker]   ✅ Found: {lead['Company']}{email_info}")
        except Exception as e:
            print(f"[Worker]   ❌ Error processing {url}: {e}")

    # Step 4 — bulk-insert into database
    if new_leads:
        count = add_leads_bulk(new_leads)
        print(f"\n[Worker] ✅ Inserted {count} new leads into the database.")
    else:
        print("\n[Worker] No new leads found this cycle.")

    return len(new_leads)


def main():
    parser = argparse.ArgumentParser(description="OpenClaw Lead Hunting Worker")
    parser.add_argument("--loop", action="store_true", help="Run continuously")
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Minutes between cycles (default: 60)",
    )
    args = parser.parse_args()

    print("🦞 OpenClaw Lead Generation Worker")
    print(f"   Mode: {'Loop (every ' + str(args.interval) + ' min)' if args.loop else 'Single run'}")
    print()

    if args.loop:
        while True:
            try:
                run_once()
            except Exception as e:
                print(f"[Worker] ❌ Cycle error: {e}")
            print(f"\n[Worker] Sleeping {args.interval} minutes...\n")
            time.sleep(args.interval * 60)
    else:
        run_once()


if __name__ == "__main__":
    main()
