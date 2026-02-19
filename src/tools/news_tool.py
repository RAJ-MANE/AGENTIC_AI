from crewai.tools import tool
from duckduckgo_search import DDGS
from typing import Union
import time

@tool("Search News")
def search_news(query: Union[str, dict]):
    """
    Searches for the latest news articles on a given topic.
    Returns titles, snippets, and URLs of recent news.
    Useful for finding current events, press releases, and major announcements.
    """
    if isinstance(query, dict):
        query = query.get('query', str(query))

    results = []
    try:
        with DDGS() as ddgs:
            # backend='news' fetches news articles
            news_gen = ddgs.news(query, max_results=5)
            for r in news_gen:
                results.append({
                    "title": r.get("title"),
                    "snippet": r.get("body"),
                    "url": r.get("url"),
                    "source": r.get("source"),
                    "date": r.get("date")
                })
        if not results:
            return f"No news found for '{query}'."
        return results
    except Exception as e:
        return f"Error searching news: {str(e)}"
