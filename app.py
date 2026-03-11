"""
app.py — Flask web server for the Lead Generation Dashboard.
Serves the frontend and exposes API endpoints for lead management.
"""

import os
import sys
import io
import json
import re
import traceback

# Fix Windows console emoji printing issues globally
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from flask import Flask, render_template, request, jsonify, Response
from dotenv import load_dotenv

# Load env vars before anything else
load_dotenv()

from leads_db import (
    get_all_leads,
    add_lead,
    delete_lead,
    update_lead,
    get_leads_as_csv_string,
    import_from_csv_string,
)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB upload limit


def _generate_email(name, company):
    """Generate a plausible business email from name and company (fallback)."""
    if not name or not company:
        return ""
    name_parts = re.sub(r'[^a-zA-Z\s]', '', name).strip().lower().split()
    if not name_parts:
        return ""
    email_name = ".".join(name_parts[:2])
    company_clean = re.sub(r'\b(inc|llc|ltd|corp|co|pvt|private|limited|group|holdings|technologies|solutions|services)\b',
                           '', company, flags=re.IGNORECASE)
    company_domain = re.sub(r'[^a-zA-Z0-9]', '', company_clean).lower()[:20]
    if not company_domain:
        company_domain = re.sub(r'[^a-zA-Z0-9]', '', company).lower()[:20]
    if not company_domain:
        return ""
    return f"{email_name}@{company_domain}.com"


def _find_email(name, company):
    """
    Find a verified email via Hunter.io API.
    Falls back to _generate_email() if Hunter.io finds nothing.
    """
    hunter_key = os.environ.get("HUNTER_API_KEY", "")
    if not hunter_key or not name or not company:
        return _generate_email(name, company), "generated"

    # Split name into first/last
    parts = name.strip().split()
    first_name = parts[0] if parts else ""
    last_name = parts[-1] if len(parts) > 1 else ""

    if not first_name:
        return _generate_email(name, company), "generated"

    try:
        import requests as req
        resp = req.get(
            "https://api.hunter.io/v2/email-finder",
            params={
                "company": company,
                "first_name": first_name,
                "last_name": last_name,
                "api_key": hunter_key,
            },
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json().get("data", {})
            email = data.get("email", "")
            score = data.get("score", 0)
            if email and score > 30:
                print(f"[Hunter.io] Found email for {name}: {email} (score={score})")
                return email, "hunter.io"
        elif resp.status_code == 429:
            print("[Hunter.io] Rate limited, using fallback")
        else:
            print(f"[Hunter.io] API returned {resp.status_code}")
    except Exception as e:
        print(f"[Hunter.io] Error: {e}")

    return _generate_email(name, company), "generated"


# ─────────────────────────────────────────────
# Pages
# ─────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


# ─────────────────────────────────────────────
# API: Leads CRUD
# ─────────────────────────────────────────────

@app.route("/api/leads", methods=["GET"])
def api_get_leads():
    """Return all leads, optionally filtered by country."""
    try:
        leads = get_all_leads()
        country = request.args.get("country", "").strip()
        if country and country.lower() != "all":
            leads = [l for l in leads if l.get("Country", "").lower() == country.lower()]
        return jsonify({"status": "ok", "leads": leads, "count": len(leads)})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/leads", methods=["POST"])
def api_add_lead():
    """Add a single lead manually."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"status": "error", "message": "No data provided"}), 400

        lead = add_lead(data)
        return jsonify({"status": "ok", "lead": lead})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/leads/<lead_id>", methods=["DELETE"])
def api_delete_lead(lead_id):
    """Delete a lead by ID."""
    try:
        success = delete_lead(lead_id)
        if success:
            return jsonify({"status": "ok", "message": "Lead deleted"})
        return jsonify({"status": "error", "message": "Lead not found"}), 404
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


# ─────────────────────────────────────────────
# API: Analytics Tracking
# ─────────────────────────────────────────────

@app.route("/track/open/<lead_id>")
def track_open(lead_id):
    """Tracking pixel endpoint to record email opens."""
    # Find lead and increment open count
    leads = get_all_leads()
    for lead in leads:
        if str(lead.get("ID")) == lead_id:
            opens = int(lead.get("Opens") or 0)
            update_lead(lead_id, {"Opens": opens + 1, "Status": "Opened"})
            break
            
    # Return 1x1 transparent GIF
    import io
    from flask import send_file
    pixel = b'\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff\x21\xf9\x04\x01\x00\x00\x00\x00\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x01\x44\x00\x3b'
    return send_file(io.BytesIO(pixel), mimetype='image/gif')

@app.route("/track/click/<lead_id>")
def track_click(lead_id):
    """Redirect endpoint to record link clicks."""
    from flask import redirect
    url = request.args.get("url", "https://example.com")
    
    # Find lead and increment click count
    leads = get_all_leads()
    for lead in leads:
        if str(lead.get("ID")) == lead_id:
            clicks = int(lead.get("Clicks") or 0)
            update_lead(lead_id, {"Clicks": clicks + 1, "Status": "Clicked"})
            break
            
    return redirect(url)


# ─────────────────────────────────────────────
# API: CSV Import / Export
# ─────────────────────────────────────────────

@app.route("/api/import-csv", methods=["POST"])
def api_import_csv():
    """Import leads from an uploaded CSV file."""
    try:
        if "file" not in request.files:
            return jsonify({"status": "error", "message": "No file uploaded"}), 400

        file = request.files["file"]
        if not file.filename.endswith(".csv"):
            return jsonify({"status": "error", "message": "Only .csv files are accepted"}), 400

        content = file.read().decode("utf-8-sig")  # Handle BOM
        count = import_from_csv_string(content)
        return jsonify({"status": "ok", "message": f"{count} leads imported successfully", "count": count})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/export-csv", methods=["GET"])
def api_export_csv():
    """Export all leads as a downloadable CSV file."""
    try:
        csv_data = get_leads_as_csv_string()
        return Response(
            csv_data,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=leads_export.csv"},
        )
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


# ─────────────────────────────────────────────
# API: AI-Powered Lead Search
# ─────────────────────────────────────────────

def _parse_agent_output_to_leads(text, country="", source="AI Agent"):
    """
    Parse CrewAI agent text output into structured lead dicts.
    The agent outputs leads in formats like:
      - Name: John Doe
      - Title: CEO
      - Company: Acme Corp
      - Email: j.doe@acme.com
    """
    import re

    leads = []
    # Split by lead blocks (numbered items, dashes, or double newlines)
    blocks = re.split(r'\n\s*(?:\d+[\.\)]\s*|\-{3,}|\*{3,})\s*', text)

    for block in blocks:
        if len(block.strip()) < 10:
            continue

        lead = {}

        # Extract fields with flexible patterns
        name_m = re.search(r'(?:Name|Full\s*Name|Contact)\s*[:\-]\s*(.+)', block, re.IGNORECASE)
        title_m = re.search(r'(?:Title|Position|Role|Job\s*Title)\s*[:\-]\s*(.+)', block, re.IGNORECASE)
        company_m = re.search(r'(?:Company|Organization|Org|Firm)\s*[:\-]\s*(.+)', block, re.IGNORECASE)
        email_m = re.search(r'(?:Email|E-mail|Mail)\s*[:\-]\s*(.+)', block, re.IGNORECASE)
        rationale_m = re.search(r'(?:Rationale|Reason|Why|Bio|Notes?)\s*[:\-]\s*(.+)', block, re.IGNORECASE)

        if name_m:
            lead["Name"] = name_m.group(1).strip().strip("*[]")
        if title_m:
            lead["Title"] = title_m.group(1).strip().strip("*[]")
        if company_m:
            lead["Company"] = company_m.group(1).strip().strip("*[]")
        if email_m:
            lead["Email"] = email_m.group(1).strip().strip("*[]<>")
        if rationale_m:
            lead["Notes"] = rationale_m.group(1).strip().strip("*[]")[:200]

        # Only add if we got at least a name or company
        if lead.get("Name") or lead.get("Company"):
            lead.setdefault("Name", "")
            lead.setdefault("Email", "")
            lead.setdefault("Phone", "")
            lead.setdefault("Company", "")
            lead.setdefault("Title", "")
            lead.setdefault("Notes", "")
            lead["Country"] = country if country and country.lower() != "all" else ""
            lead["Source"] = source
            leads.append(lead)

    return leads


@app.route("/api/search-leads", methods=["POST"])
def api_search_leads():
    """
    Use the AI tools to search for leads based on topic + country.
    Strategy:
      1. Try direct tool calls (DuckDuckGo company + LinkedIn search)
      2. If rate-limited, fall back to CrewAI LeadGenerationCrew agent
         which uses the LLM to generate representative leads
    """
    try:
        data = request.get_json()
        topic = data.get("topic", "").strip()
        country = data.get("country", "").strip()

        if not topic:
            return jsonify({"status": "error", "message": "Topic is required"}), 400

        # Build search query with country
        search_query = topic
        if country and country.lower() != "all":
            search_query = f"{topic} companies in {country}"

        # ── Phase 1: Try direct tool calls ──
        from src.tools.company_tool import search_companies
        from src.tools.linkedin_tool import search_linkedin

        company_results = search_companies.func(search_query)
        linkedin_results = search_linkedin.func(f"{topic} professionals {country}".strip())

        generated_leads = []
        summary_notes = []
        tools_rate_limited = False

        # Parse company results
        if isinstance(company_results, list):
            for comp in company_results:
                generated_leads.append({
                    "Name": "",
                    "Email": "",
                    "Phone": "",
                    "Company": comp.get("company_name", "Unknown"),
                    "Title": "",
                    "Country": country if country and country.lower() != "all" else "",
                    "Source": "AI Search",
                    "Notes": (comp.get("description", "") or "")[:200],
                })
        else:
            tools_rate_limited = True

        # Parse LinkedIn results
        if isinstance(linkedin_results, list):
            for person in linkedin_results:
                p_name = person.get("name", "")
                p_company = person.get("company", "")
                p_title = person.get("title", "")
                p_email, email_source = _find_email(p_name, p_company)

                profile_url = person.get("profile_url", "")
                notes = profile_url
                if email_source == "hunter.io":
                    notes += " [email: verified via Hunter.io]"

                generated_leads.append({
                    "Name": p_name,
                    "Email": p_email,
                    "Phone": "",
                    "Company": p_company,
                    "Title": p_title,
                    "Country": country if country and country.lower() != "all" else "",
                    "Source": "AI Search (LinkedIn)",
                    "Notes": notes,
                })
        else:
            tools_rate_limited = True

        # ── Phase 2: If rate-limited, use CrewAI agent as fallback ──
        if not generated_leads and tools_rate_limited:
            summary_notes.append("Search tools were rate-limited. Using AI agent to generate leads...")

            try:
                from src.agents.lead_generation import LeadGenerationCrew

                crew_creator = LeadGenerationCrew()
                agent = crew_creator.create_agent()

                criteria = f"{topic} companies and decision makers"
                if country and country.lower() != "all":
                    criteria += f" in {country}"

                task = crew_creator.create_task(agent, criteria)

                from crewai import Crew
                crew = Crew(agents=[agent], tasks=[task], verbose=True)
                result = crew.kickoff()

                # Parse the agent's text output into structured leads
                result_text = str(result)
                agent_leads = _parse_agent_output_to_leads(
                    result_text,
                    country=country,
                    source="AI Agent"
                )

                if agent_leads:
                    generated_leads.extend(agent_leads)
                    summary_notes.append(f"AI Agent generated {len(agent_leads)} leads")
                else:
                    summary_notes.append("AI Agent ran but output could not be parsed into leads")

            except Exception as agent_err:
                summary_notes.append(f"AI Agent fallback failed: {str(agent_err)}")
                traceback.print_exc()

        # ── Enrich emails via Hunter.io ──
        hunter_key = os.environ.get("HUNTER_API_KEY", "")
        if hunter_key and generated_leads:
            enriched_count = 0
            for lead in generated_leads:
                # Skip if already enriched via LinkedIn path or has no name+company
                if "[email: verified via Hunter.io]" in (lead.get("Notes") or ""):
                    continue
                if lead.get("Name") and lead.get("Company"):
                    email, source = _find_email(lead["Name"], lead["Company"])
                    if email:
                        lead["Email"] = email
                        if source == "hunter.io":
                            enriched_count += 1
                            existing_notes = lead.get("Notes", "")
                            lead["Notes"] = (existing_notes + " [email: verified via Hunter.io]").strip()
            if enriched_count > 0:
                summary_notes.append(f"Hunter.io verified {enriched_count} email(s)")

        # ── AI Lead Scoring ──
        if generated_leads:
            from src.agents.evaluation import score_leads
            criteria = f"{topic} companies and decision makers"
            if country and country.lower() != "all":
                criteria += f" in {country}"
            
            scores = score_leads(generated_leads, criteria)
            for lead, score in zip(generated_leads, scores):
                lead["Score"] = score

        # ── Save to Excel ──
        if generated_leads:
            from leads_db import add_leads_bulk
            count = add_leads_bulk(generated_leads)
        else:
            count = 0

        return jsonify({
            "status": "ok",
            "message": f"Found and saved {count} leads for '{topic}'",
            "count": count,
            "notes": summary_notes,
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


# ─────────────────────────────────────────────
# API: Outreach — Email Drafting & Sending
# ─────────────────────────────────────────────

@app.route("/api/draft-emails", methods=["POST"])
def api_draft_emails():
    """
    Use the OutreachCrew agent to draft personalized cold emails
    for a list of leads. Requires Ollama to be running.
    """
    try:
        data = request.get_json()
        leads = data.get("leads", [])
        topic = data.get("topic", "Business Opportunity")

        if not leads:
            return jsonify({"status": "error", "message": "No leads selected"}), 400

        # Format leads as text for the agent
        leads_text = ""
        for i, lead in enumerate(leads, 1):
            leads_text += f"{i}. {lead.get('Name', 'Unknown')} — {lead.get('Title', '')} at {lead.get('Company', 'Unknown Company')}"
            if lead.get("Email"):
                leads_text += f" <{lead['Email']}>"
            leads_text += "\n"

        # Run the OutreachCrew agent
        from src.agents.outreach import OutreachCrew
        from crewai import Crew

        outreach_creator = OutreachCrew()
        agent = outreach_creator.create_agent()
        task = outreach_creator.create_task(agent, leads_text, f"Business outreach for {topic}")

        crew = Crew(agents=[agent], tasks=[task], verbose=True)
        result = crew.kickoff()

        result_text = str(result)

        # Parse the output into individual email drafts
        email_drafts = _parse_email_drafts(result_text, leads)

        return jsonify({
            "status": "ok",
            "drafts": email_drafts,
            "raw_output": result_text,
            "count": len(email_drafts),
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


def _parse_email_drafts(text, leads):
    """Parse the outreach agent's output into individual email drafts."""
    drafts = []

    # Try to split by the "---" separators used in the OutreachCrew format
    blocks = re.split(r'\n\s*-{3,}\s*\n', text)

    for block in blocks:
        block = block.strip()
        if len(block) < 20:
            continue

        draft = {"to_name": "", "to_email": "", "subject": "", "body": ""}

        # Extract To field: "To: Name <email>"
        to_match = re.search(r'To:\s*(.+?)(?:\s*<(.+?)>)?$', block, re.MULTILINE)
        if to_match:
            draft["to_name"] = to_match.group(1).strip()
            draft["to_email"] = (to_match.group(2) or "").strip()

        # Extract Subject
        subj_match = re.search(r'Subject:\s*(.+)', block, re.IGNORECASE)
        if subj_match:
            draft["subject"] = subj_match.group(1).strip()

        # Body is everything after the Subject line (skip To/Subject headers)
        body_match = re.search(r'Subject:.*?\n\s*\n(.*)', block, re.DOTALL | re.IGNORECASE)
        if body_match:
            draft["body"] = body_match.group(1).strip()
        elif not to_match and not subj_match:
            # If no standard format found, use the whole block as body
            draft["body"] = block

        # Try to match with provided leads for email addresses
        if not draft["to_email"] and draft["to_name"]:
            for lead in leads:
                if lead.get("Name", "").lower() in draft["to_name"].lower():
                    draft["to_email"] = lead.get("Email", "")
                    break

        if draft["body"]:
            drafts.append(draft)

    return drafts


@app.route("/api/send-email", methods=["POST"])
def api_send_email():
    """Send a single email via SMTP."""
    try:
        data = request.get_json()
        to_email = data.get("to_email", "").strip()
        subject = data.get("subject", "").strip()
        body = data.get("body", "").strip()
        lead_id = data.get("lead_id", "").strip()
        
        if lead_id:
            # Inject tracking pixel into HTML body
            host = request.host_url
            pixel_url = f"{host}track/open/{lead_id}"
            body += f'\n<img src="{pixel_url}" width="1" height="1" alt="" style="display:none;"/>'

        if not to_email or not subject or not body:
            return jsonify({"status": "error", "message": "to_email, subject, and body are all required"}), 400

        from src.utils.smtp_client import smtp_client

        success = smtp_client.send_email(to_email, subject, body)
        if success:
            if lead_id:
                update_lead(lead_id, {"Status": "Emailed"})
            return jsonify({"status": "ok", "message": f"Email sent to {to_email}"})
        else:
            return jsonify({"status": "error", "message": f"Failed to send email to {to_email}. Check SMTP credentials in .env"}), 500

    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/send-bulk", methods=["POST"])
def api_send_bulk():
    """Send multiple emails via SMTP."""
    try:
        data = request.get_json()
        emails = data.get("emails", [])

        if not emails:
            return jsonify({"status": "error", "message": "No emails to send"}), 400

        from src.utils.smtp_client import smtp_client
        import time

        sent = 0
        failed = 0
        results = []

        for email_data in emails:
            to_email = email_data.get("to_email", "").strip()
            subject = email_data.get("subject", "").strip()
            body = email_data.get("body", "").strip()
            lead_id = email_data.get("lead_id", "").strip()

            if not to_email or not subject or not body:
                results.append({"to": to_email, "status": "skipped", "reason": "Missing fields"})
                failed += 1
                continue
                
            if lead_id:
                host = request.host_url
                pixel_url = f"{host}track/open/{lead_id}"
                body += f'\n<img src="{pixel_url}" width="1" height="1" alt="" style="display:none;"/>'

            success = smtp_client.send_email(to_email, subject, body)
            if success:
                sent += 1
                results.append({"to": to_email, "status": "sent"})
                if lead_id:
                    update_lead(lead_id, {"Status": "Emailed"})
            else:
                failed += 1
                results.append({"to": to_email, "status": "failed"})

            time.sleep(1)  # Rate limiting between sends

        return jsonify({
            "status": "ok",
            "message": f"{sent} sent, {failed} failed",
            "sent": sent,
            "failed": failed,
            "results": results,
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


# ─────────────────────────────────────────────
# API: Automated Follow-Ups
# ─────────────────────────────────────────────

@app.route("/api/trigger-followups", methods=["POST"])
def api_trigger_followups():
    """Finds all leads that have been 'Emailed' but haven't replied, and sends a follow-up."""
    try:
        leads = get_all_leads()
        
        # In a real app, check timestamps (e.g. > 3 days ago). 
        # For Demo, we'll follow up with anyone who is in "Emailed" or "Opened" state.
        needs_followup = [l for l in leads if l.get("Status") in ["Emailed", "Opened"]]
        
        if not needs_followup:
            return jsonify({"status": "ok", "message": "No leads require a follow-up at this time.", "count": 0})
            
        # Optional: We could use CrewAI again to draft follow-ups.
        from src.utils.smtp_client import smtp_client
        import time
        
        sent = 0
        for lead in needs_followup:
            to_email = lead.get("Email")
            name = lead.get("Name", "there")
            lead_id = lead.get("ID")
            
            if not to_email:
                continue
                
            subject = "Following up on my previous note"
            body = f"Hi {name},\n\nHope you're having a great week! I know things get busy, so I'm just bumping this to the top of your inbox.\n\nLet me know if you have any questions.\n\nBest,\nYour AI Agent"
            
            # Inject tracking pixel 
            host = request.host_url
            pixel_url = f"{host}track/open/{lead_id}"
            body_html = body.replace("\n", "<br>") + f'<img src="{pixel_url}" width="1" height="1" alt="" style="display:none;"/>'
            
            success = smtp_client.send_email(to_email, subject, body_html)
            if success:
                sent += 1
                update_lead(lead_id, {"Status": "Followed Up"})
            time.sleep(1) # rate limit
            
        return jsonify({"status": "ok", "message": f"Successfully sent {sent} automated follow-ups.", "count": sent})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


# ─────────────────────────────────────────────
# API: CRM Integrations
# ─────────────────────────────────────────────
@app.route("/api/push-to-crm", methods=["POST"])
def api_push_to_crm():
    """Mock endpoint to demonstrate pushing selected leads to Salesforce/HubSpot."""
    try:
        data = request.get_json()
        leads = data.get("leads", [])
        crm = data.get("crm", "HubSpot")
        
        if not leads:
            return jsonify({"status": "error", "message": "No leads provided"}), 400
            
        # In real life: requests.post("https://api.hubapi.com/crm/v3/objects/contacts", headers=..., json=...)
        # Here we just mock success after 1 second
        import time
        time.sleep(1) 
        
        for lead in leads:
            update_lead(lead.get("ID"), {"Status": f"In {crm}"})
            
        return jsonify({"status": "ok", "message": f"Successfully pushed {len(leads)} leads to {crm}!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


# ─────────────────────────────────────────────
# Run
# ─────────────────────────────────────────────

if __name__ == "__main__":
    print("\n Lead Generation Dashboard starting...")
    print("   Open http://localhost:5000 in your browser\n")
    app.run(debug=True, host="0.0.0.0", port=5000)
