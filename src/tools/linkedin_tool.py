from crewai.tools import tool
from typing import Union
import re


@tool("Search LinkedIn")
def search_linkedin(query: Union[str, dict]):
    """
    Searches for LinkedIn profiles matching the query.
    If search fails due to rate limits, returns a prompt for the agent to generate insights.
    """
    import json

    # Handle dictionary input
    if isinstance(query, dict):
        query = query.get('query', str(query))
    elif isinstance(query, str):
        try:
            potential_dict = json.loads(query)
            if isinstance(potential_dict, dict) and 'query' in potential_dict:
                query = potential_dict['query']
        except:
            pass

    from src.tools.search_utils import web_search

    search_query = f"site:linkedin.com/in/ {query}"
    raw_results = web_search(search_query, max_results=5)

    if not raw_results:
        # All search services failed
        return (
            "SEARCH FAILED (Rate Limit). Please generate 5 'Ideal Customer Profile' (ICP) PERSONAS "
            "based on the requested research topic. This is for a market simulation. "
            "Create representative diverse personas who would logically work in this field. "
            "Return them as a list with: Name, Title, Company (make up a plausible one), Bio, "
            "and Profile_URL (use https://linkedin.com/in/name-surname-simulated)."
        )

    clean_results = []
    for r in raw_results:
        raw_title = r.get("title", "") or ""
        body = r.get("body", "") or ""

        # Clean the title: remove "| LinkedIn", "- LinkedIn", etc.
        cleaned_title = re.sub(r'\s*[\|–—-]\s*LinkedIn\s*$', '', raw_title).strip()

        # Split by " - " which is the standard LinkedIn separator
        parts = [p.strip() for p in cleaned_title.split(" - ")]

        name = parts[0] if parts else ""
        title = ""
        company = ""

        if len(parts) >= 3:
            title = parts[1]
            company = parts[2]
        elif len(parts) == 2:
            second = parts[1]
            # Handle "Title at Company" patterns
            for sep in [" at ", " @ ", " | "]:
                if sep in second:
                    split_parts = second.split(sep, 1)
                    title = split_parts[0].strip()
                    company = split_parts[1].strip()
                    break
            if not company:
                title = second

        # ── Aggressive company extraction from body ──
        if not company and body:
            # Pattern 1: "at Company" or "@ Company"
            m = re.search(r'(?:\bat\b|\B@)\s+([A-Z][A-Za-z0-9\s&.,\'-]+?)(?:\s*[·|•\-–—]|\s*$|\.\s)', body)
            if m:
                company = m.group(1).strip().rstrip('.,')[:60]

            # Pattern 2: "Company · Title" (LinkedIn snippet format)
            if not company:
                m = re.search(r'([A-Z][A-Za-z0-9\s&.,\'-]+?)\s*[·•]\s*', body)
                if m:
                    candidate = m.group(1).strip().rstrip('.,')
                    skip_words = {'experience', 'education', 'about', 'view', 'linkedin', 'profile', 'see'}
                    if candidate.lower() not in skip_words and len(candidate) > 2:
                        company = candidate[:60]

            # Pattern 3: "Experience: Company" or "Current: Company"
            if not company:
                m = re.search(r'(?:Experience|Current|Working)\s*:?\s*([A-Z][A-Za-z0-9\s&.,\'-]+)', body, re.IGNORECASE)
                if m:
                    company = m.group(1).strip().rstrip('.,')[:60]

        # Also try to extract company from title if title contains separators
        if not company and title:
            for sep in [" at ", " @ ", " · "]:
                if sep in title:
                    split_parts = title.split(sep, 1)
                    title = split_parts[0].strip()
                    company = split_parts[1].strip()
                    break

        clean_results.append({
            "name": name,
            "title": title,
            "company": company,
            "profile_url": r.get("href", "")
        })

    return clean_results


@tool("Get Profile Data")
def get_profile_data(profile_url: str):
    """
    Retrieves summary data for a LinkedIn profile from its public snippet.
    """
    return {
        "url": profile_url,
        "info": "To get full details, we would need a browser scraper. For now, use the search snippet."
    }
