import re
import requests
import subprocess
import os
from bs4 import BeautifulSoup
from crewai.tools import tool

# ─── Email‑extraction regex ────────────────────────────────────────────────
_EMAIL_RE = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
)

# Generic / junk addresses we should ignore
_IGNORE_EMAILS = {
    "example.com", "sentry.io", "wixpress.com", "googleapis.com",
    "w3.org", "schema.org", "facebook.com", "twitter.com",
    "youtube.com", "instagram.com", "linkedin.com", "github.com",
}


def _is_junk_email(email: str) -> bool:
    """Return True if the email is a generic/tracking address we should skip."""
    domain = email.split("@")[-1].lower()
    if domain in _IGNORE_EMAILS:
        return True
    # Skip common no-reply / system addresses
    local = email.split("@")[0].lower()
    if local in ("noreply", "no-reply", "support", "admin", "webmaster",
                 "info", "mailer-daemon", "postmaster"):
        return True
    return False


def extract_emails_from_html(html: str) -> list[str]:
    """Pull real email addresses from raw HTML using regex + filtering."""
    raw = _EMAIL_RE.findall(html)
    seen = set()
    clean = []
    for em in raw:
        em_lower = em.lower()
        if em_lower not in seen and not _is_junk_email(em):
            seen.add(em_lower)
            clean.append(em)
    return clean


def extract_emails_with_hunter(domain: str) -> list[dict]:
    """
    Query Hunter.io for verified emails on a domain.
    Returns list of dicts: [{"email": "...", "first_name": "...", "last_name": "...", "position": "..."}]
    Free tier: 25 requests/month.
    """
    api_key = os.environ.get("HUNTER_API_KEY", "")
    if not api_key:
        return []

    try:
        resp = requests.get(
            "https://api.hunter.io/v2/domain-search",
            params={"domain": domain, "api_key": api_key, "limit": 5},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json().get("data", {})
        emails_raw = data.get("emails", [])
        results = []
        for e in emails_raw:
            results.append({
                "email": e.get("value", ""),
                "first_name": e.get("first_name", ""),
                "last_name": e.get("last_name", ""),
                "position": e.get("position", ""),
            })
        return results
    except Exception as exc:
        print(f"[Hunter.io] Error for {domain}: {exc}")
        return []


def _domain_from_url(url: str) -> str:
    """Extract the root domain from a URL."""
    domain = url.replace("https://", "").replace("http://", "").split("/")[0]
    return domain.replace("www.", "")


# ─── Scrape tool (CrewAI) ──────────────────────────────────────────────────
@tool("Scrape Company Website")
def scrape_website(url: str) -> str:
    """Useful to scrape and extract text from a company website URL to find recent news, products, or company vision for highly personalized outreach. Uses OpenClaw agent for intelligent browsing with a BeautifulSoup fallback."""
    if not url.startswith('http'):
        url = 'https://' + url

    # ── Strategy 1: OpenClaw CLI agent ──────────────────────────────
    result = _try_openclaw(url)
    if result:
        return result

    # ── Strategy 2: Classic requests + BeautifulSoup fallback ───────
    return _fallback_scrape(url)


def scrape_and_extract_emails(url: str) -> dict:
    """
    Scrape a URL and return both summary text AND extracted emails.

    Returns:
        {
            "summary": "...",
            "emails_from_page": ["a@b.com", ...],
            "emails_from_hunter": [{"email": "...", "first_name": "...", ...}],
        }
    """
    if not url.startswith('http'):
        url = 'https://' + url

    summary = ""
    page_emails = []

    # --- Scrape the page ---
    try:
        headers = {
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/124.0.0.0 Safari/537.36'
            )
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        # Extract emails from raw HTML before cleaning
        page_emails = extract_emails_from_html(response.text)

        soup = BeautifulSoup(response.content, 'html.parser')

        # Also grab mailto: links explicitly
        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"]
            if href.startswith("mailto:"):
                email = href.replace("mailto:", "").split("?")[0].strip()
                if email and not _is_junk_email(email) and email.lower() not in {e.lower() for e in page_emails}:
                    page_emails.append(email)

        # Build text summary
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
        summary = soup.get_text(separator=' ', strip=True)[:3000]

    except Exception as e:
        summary = f"Error scraping {url}: {str(e)}"

    # --- Hunter.io lookup ---
    domain = _domain_from_url(url)
    hunter_emails = extract_emails_with_hunter(domain)

    return {
        "summary": summary,
        "emails_from_page": page_emails,
        "emails_from_hunter": hunter_emails,
    }


def _try_openclaw(url: str) -> str | None:
    """Attempt to scrape using the OpenClaw CLI agent. Returns None on any failure."""
    try:
        prompt = (
            f"Navigate to {url}, read the homepage and 'About Us' or 'Team' pages "
            f"if they exist. Summarize the company's core value proposition, products, "
            f"target audience, and any recent news. Return ONLY the markdown summary."
        )

        cmd = [
            "openclaw",
            "agent",
            "--local",
            "--session-id", f"scraper-{abs(hash(url)) % 10000}",
            "--message", prompt,
        ]

        env = os.environ.copy()
        env.setdefault("OPENAI_API_KEY", "ollama")

        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            shell=True,
        )

        stdout, stderr = process.communicate(timeout=90)

        if process.returncode != 0:
            print(f"[OpenClaw] Non-zero exit for {url}: {stderr[:200]}")
            return None

        text = stdout.strip()
        if not text:
            return None

        return text[:3000]

    except subprocess.TimeoutExpired:
        process.kill()
        print(f"[OpenClaw] Timed out for {url}")
        return None
    except Exception as e:
        print(f"[OpenClaw] Error for {url}: {e}")
        return None


def _fallback_scrape(url: str) -> str:
    """Classic HTTP scraper using requests + BeautifulSoup."""
    try:
        headers = {
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/124.0.0.0 Safari/537.36'
            )
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, 'html.parser')

        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        text = soup.get_text(separator=' ', strip=True)
        return text[:3000]
    except Exception as e:
        return (
            f"Error scraping {url}: {str(e)}\n"
            "Please rely on DuckDuckGo searches for this company instead."
        )
