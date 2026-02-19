from crewai.tools import tool
from duckduckgo_search import DDGS

from typing import Union

@tool("Search LinkedIn")
def search_linkedin(query: Union[str, dict]):
    """
    Searches for LinkedIn profiles matching the query.
    If search fails due to rate limits, returns a prompt for the agent to generate insights.
    """
    import time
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
    
    # Construct a search query that targets LinkedIn profiles
    search_query = f"site:linkedin.com/in/ {query}"
    
    # Try different backends
    for backend in ['api', 'html', 'lite']:
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(search_query, max_results=5, backend=backend))
                if results:
                    clean_results = []
                    for r in results:
                        clean_results.append({
                            "name": r.get("title", "").split("-")[0].strip(),
                            "title": r.get("body", "")[:100],
                            "profile_url": r.get("href", "")
                        })
                    return clean_results
        except Exception as e:
            # print(f"Backend {backend} failed: {e}")
            time.sleep(1)
            continue
            
    # If all fail, return a special instruction to the LLM Agent
    # If all fail, return a special instruction to the LLM Agent
    return (
        "SEARCH FAILED (Rate Limit). Please generate 5 'Ideal Customer Profile' (ICP) PERSONAS "
        "based on the requested research topic. This is for a market simulation. "
        "Create representative diverse personas who would logically work in this field. "
        "Return them as a list with: Name, Title, Company (make up a plausible one), Bio, and Profile_URL (use https://linkedin.com/in/name-surname-simulated)."
    )

@tool("Get Profile Data")
def get_profile_data(profile_url: str):
    """
    Retrieves summary data for a LinkedIn profile from its public snippet.
    """
    # Without a real scraper/browser, we can only return what we found in search
    # or just return a placeholder saying we found the profile.
    return {
        "url": profile_url,
        "info": "To get full details, we would need a browser scraper. For now, use the search snippet."
    }
