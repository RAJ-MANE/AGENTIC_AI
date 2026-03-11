"""
leads_db.py — Excel-backed data layer for lead management.
Uses openpyxl to read/write leads_data.xlsx.
"""

import os
import uuid
from datetime import datetime
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

EXCEL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "leads_data.xlsx")

COLUMNS = [
    "ID", "Name", "Email", "Phone", "Company", "Title", "Country", 
    "Source", "Added Date", "Notes", "Score", "Status", "Opens", "Clicks", "Follow_Up_Date"
]

HEADER_FONT = Font(name="Calibri", bold=True, size=12, color="FFFFFF")
HEADER_FILL = PatternFill(start_color="2D3436", end_color="2D3436", fill_type="solid")
HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center")
THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


def _ensure_file():
    """Create the Excel file with headers if it doesn't exist."""
    if not os.path.exists(EXCEL_FILE):
        wb = Workbook()
        ws = wb.active
        ws.title = "Leads"
        for col_idx, col_name in enumerate(COLUMNS, 1):
            cell = ws.cell(row=1, column=col_idx, value=col_name)
            cell.font = HEADER_FONT
            cell.fill = HEADER_FILL
            cell.alignment = HEADER_ALIGNMENT
            cell.border = THIN_BORDER
        # Set column widths
        widths = [36, 25, 30, 18, 30, 25, 18, 15, 20, 35, 10, 15, 10, 10, 20]
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[chr(64 + i)].width = w
        wb.save(EXCEL_FILE)
        wb.close()


def _load_workbook():
    _ensure_file()
    return load_workbook(EXCEL_FILE)


def get_all_leads():
    """Return all leads as a list of dicts."""
    wb = _load_workbook()
    ws = wb.active
    leads = []
    for row in ws.iter_rows(min_row=2, values_only=False):
        values = [cell.value for cell in row]
        if not any(values):
            continue
        lead = {}
        for i, col in enumerate(COLUMNS):
            lead[col] = values[i] if i < len(values) else ""
        leads.append(lead)
    wb.close()
    return leads


def add_lead(data: dict) -> dict:
    """Add a single lead. Returns the created lead dict."""
    wb = _load_workbook()
    ws = wb.active

    lead_id = str(uuid.uuid4())[:8]
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    row_data = [
        lead_id,
        data.get("Name", ""),
        data.get("Email", ""),
        data.get("Phone", ""),
        data.get("Company", ""),
        data.get("Title", ""),
        data.get("Country", ""),
        data.get("Source", "Manual"),
        now,
        data.get("Notes", ""),
        data.get("Score", ""),
        data.get("Status", "New"),
        data.get("Opens", 0),
        data.get("Clicks", 0),
        data.get("Follow_Up_Date", ""),
    ]

    ws.append(row_data)
    wb.save(EXCEL_FILE)
    wb.close()

    return dict(zip(COLUMNS, row_data))


def add_leads_bulk(rows: list) -> int:
    """Add multiple leads at once. Returns count of added leads."""
    wb = _load_workbook()
    ws = wb.active
    count = 0

    for data in rows:
        lead_id = str(uuid.uuid4())[:8]
        now = datetime.now().strftime("%Y-%m-%d %H:%M")

        row_data = [
            lead_id,
            data.get("Name", ""),
            data.get("Email", ""),
            data.get("Phone", ""),
            data.get("Company", ""),
            data.get("Title", ""),
            data.get("Country", ""),
            data.get("Source", data.get("Source", "CSV Import")),
            now,
            data.get("Notes", ""),
            data.get("Score", ""),
            data.get("Status", "New"),
            data.get("Opens", 0),
            data.get("Clicks", 0),
            data.get("Follow_Up_Date", ""),
        ]
        ws.append(row_data)
        count += 1

    wb.save(EXCEL_FILE)
    wb.close()
    return count


def delete_lead(lead_id: str) -> bool:
    """Delete a lead by ID. Returns True if found and deleted."""
    wb = _load_workbook()
    ws = wb.active

    for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=False), start=2):
        if row[0].value == lead_id:
            ws.delete_rows(row_idx)
            wb.save(EXCEL_FILE)
            wb.close()
            return True

    wb.close()
    return False


def update_lead(lead_id: str, updates: dict) -> bool:
    """Update specific fields of a lead by ID. Returns True if found and updated."""
    wb = _load_workbook()
    ws = wb.active

    for row in ws.iter_rows(min_row=2, values_only=False):
        if row[0].value == lead_id:
            for i, col in enumerate(COLUMNS):
                if col in updates:
                    row[i].value = updates[col]
            wb.save(EXCEL_FILE)
            wb.close()
            return True

    wb.close()
    return False


def get_leads_as_csv_string() -> str:
    """Export all leads as a CSV-formatted string."""
    import csv
    import io

    leads = get_all_leads()
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=COLUMNS)
    writer.writeheader()
    for lead in leads:
        writer.writerow(lead)

    return output.getvalue()


def import_from_csv_string(csv_content: str) -> int:
    """Import leads from CSV content string. Returns count of imported leads."""
    import csv
    import io

    reader = csv.DictReader(io.StringIO(csv_content))

    rows = []
    # Map common CSV column names to our schema
    field_map = {
        "name": "Name",
        "full_name": "Name",
        "fullname": "Name",
        "email": "Email",
        "email_address": "Email",
        "phone": "Phone",
        "phone_number": "Phone",
        "mobile": "Phone",
        "company": "Company",
        "company_name": "Company",
        "organization": "Company",
        "title": "Title",
        "job_title": "Title",
        "position": "Title",
        "role": "Title",
        "country": "Country",
        "location": "Country",
        "region": "Country",
        "notes": "Notes",
        "note": "Notes",
        "comments": "Notes",
    }

    for row in reader:
        mapped = {}
        for csv_key, csv_val in row.items():
            if csv_key is None:
                continue
            normalized_key = csv_key.strip().lower().replace(" ", "_")
            target = field_map.get(normalized_key, None)
            if target:
                mapped[target] = csv_val.strip() if csv_val else ""
            # Also try exact match (case-insensitive)
            for col in COLUMNS:
                if csv_key.strip().lower() == col.lower():
                    mapped[col] = csv_val.strip() if csv_val else ""

        mapped["Source"] = "CSV Import"
        if any(v for k, v in mapped.items() if k != "Source"):
            rows.append(mapped)

    if rows:
        return add_leads_bulk(rows)
    return 0
