from crewai.tools import tool
from duckduckgo_search import DDGS
from typing import Union
import time

@tool("Search Companies")
def search_companies(query: Union[str, dict]):
    """
    Searches for companies in a specific sector using Crunchbase/Golden data via search.
    Useful for finding B2B leads (company names, descriptions, locations).
    Input should be a sector or query like "AI healthcare startups".
    """
    if isinstance(query, dict):
        query = query.get('query', str(query))

    # We want to find list of companies. 
    # Best way via open web is searching aggregators.
    search_query = f"{query} site:crunchbase.com/organization OR site:golden.com/wiki"
    
    results = []
    try:
        with DDGS() as ddgs:
            # backend='api' is usually good for general web
            web_gen = ddgs.text(search_query, max_results=8)
            for r in web_gen:
                title = r.get("title", "")
                # Clean title to get company name
                company_name = title.split("-")[0].split("|")[0].strip()
                
                results.append({
                    "company_name": company_name,
                    "description": r.get("body"),
                    "source_url": r.get("href")
                })
        
        if not results:
            return f"No companies found for '{query}'."
        return results
        
    except Exception as e:
        if "Ratelimit" in str(e) or "429" in str(e) or "202" in str(e):
             return "Search Rate Limited. Please generate 5 representative companies based on the requested industry and your knowledge."
        return f"Error searching companies: {str(e)}"
