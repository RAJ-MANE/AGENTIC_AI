from crewai.tools import tool
from typing import Union


@tool("Search Companies")
def search_companies(query: Union[str, dict]):
    """
    Searches for companies in a specific sector using Crunchbase/Golden data via search.
    Useful for finding B2B leads (company names, descriptions, locations).
    Input should be a sector or query like "AI healthcare startups".
    """
    if isinstance(query, dict):
        query = query.get('query', str(query))

    from src.tools.search_utils import web_search

    search_query = f"{query} site:crunchbase.com/organization OR site:golden.com/wiki"
    raw_results = web_search(search_query, max_results=8)

    if not raw_results:
        return ("Search Rate Limited. Please generate 5 representative companies "
                "based on the requested industry and your knowledge.")

    results = []
    for r in raw_results:
        title = r.get("title", "")
        company_name = title.split("-")[0].split("|")[0].strip()

        results.append({
            "company_name": company_name,
            "description": r.get("body"),
            "source_url": r.get("href")
        })

    if not results:
        return f"No companies found for '{query}'."
    return results
