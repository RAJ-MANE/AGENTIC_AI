import os
import praw
from crewai.tools import tool
from src.config import config

from typing import Union

@tool("Search Reddit")
def search_reddit(query: Union[str, dict]):
    """
    Searches Reddit for a given query and returns relevant post titles and content.
    Useful for finding discussions, trends, and pain points on a specific topic.
    """
    import requests
    import urllib.parse
    import json
    
    # Handle dictionary input (auto-correction for some LLM behaviors)
    if isinstance(query, dict):
        query = query.get('query', str(query))
    elif isinstance(query, str):
        # Sometimes it comes as a json string
        try:
            potential_dict = json.loads(query)
            if isinstance(potential_dict, dict) and 'query' in potential_dict:
                query = potential_dict['query']
        except:
            pass
    
    # If query mentions a specific subreddit, use that. Otherwise search globally.
    # Simple heuristic: if query starts with "r/", use that subreddit.
    subreddit = "all"
    search_term = query
    
    # Try to map topic to a subreddit if possible, or just search 'all'
    if "web3" in query.lower():
        subreddit = "web3"
    elif "marketing" in query.lower():
        subreddit = "marketing"
    elif "saas" in query.lower():
        subreddit = "SaaS"

    # We will search in the specific subreddit if we found one relevant, or just use the query string search
    # actually, strict search is better.
    
    base_url = f"https://www.reddit.com/r/{subreddit}/search.json"
    params = {
        'q': query,
        'restrict_sr': 'on' if subreddit != "all" else 'off',
        'limit': 10,
        'sort': 'relevance',
        't': 'month'
    }
    
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
    
    try:
        response = requests.get(base_url, headers=headers, params=params)
        if response.status_code != 200:
             # Fallback to r/all if specific sub failed
             response = requests.get(f"https://www.reddit.com/search.json?q={urllib.parse.quote(query)}&limit=10", headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            posts = data.get('data', {}).get('children', [])
            
            if not posts:
                 return f"No results found for '{query}' on Reddit."

            results = []
            for post in posts:
                p = post['data']
                results.append({
                    "title": p.get('title'),
                    "score": p.get('score'),
                    "url": f"https://reddit.com{p.get('permalink')}",
                    "text": p.get('selftext', '')[:500] + "...",
                    "subreddit": p.get('subreddit'),
                    "num_comments": p.get('num_comments')
                })
            return results
        else:
            return f"Error searching Reddit: HTTP {response.status_code}"
            
    except Exception as e:
        return f"Error searching Reddit: {str(e)}"

if __name__ == "__main__":
    # Test
    pass
