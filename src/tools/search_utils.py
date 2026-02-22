"""
search_utils.py — Multi-service web search with automatic fallback.

Search cascade:  Serper.dev (Google) → DuckDuckGo

Both company_tool and linkedin_tool use this for reliable search results.
"""

import os
import time


def web_search(query: str, max_results: int = 8) -> list:
    """
    Run a web search using the best available service.
    Returns a list of dicts: [{title, body, href}, ...]
    Falls through: Serper.dev → DuckDuckGo
    """
    results = _search_serper(query, max_results)
    if results is not None:
        return results

    results = _search_ddg(query, max_results)
    if results is not None:
        return results

    return []  # all services failed


def _search_serper(query: str, max_results: int) -> list | None:
    """Search via Serper.dev (Google SERP API)."""
    api_key = os.environ.get("SERPER_API_KEY", "")
    if not api_key:
        return None

    try:
        import requests
        resp = requests.post(
            "https://google.serper.dev/search",
            json={"q": query, "num": max_results},
            headers={"X-API-KEY": api_key, "Content-Type": "application/json"},
            timeout=15,
        )
        if resp.status_code == 200:
            data = resp.json()
            results = []
            for item in data.get("organic", [])[:max_results]:
                results.append({
                    "title": item.get("title", ""),
                    "body": item.get("snippet", ""),
                    "href": item.get("link", ""),
                })
            if results:
                print(f"[Serper.dev] ✓ {len(results)} results for '{query[:50]}'")
                return results
        elif resp.status_code == 429:
            print("[Serper.dev] Rate limited, falling back")
        else:
            print(f"[Serper.dev] HTTP {resp.status_code}, falling back")
    except Exception as e:
        print(f"[Serper.dev] Error: {e}, falling back")

    return None


def _search_ddg(query: str, max_results: int) -> list | None:
    """Search via DuckDuckGo (free, no API key)."""
    try:
        from duckduckgo_search import DDGS

        for backend in ['api', 'html', 'lite']:
            try:
                with DDGS() as ddgs:
                    raw = list(ddgs.text(query, max_results=max_results, backend=backend))
                    if raw:
                        results = []
                        for r in raw:
                            results.append({
                                "title": r.get("title", ""),
                                "body": r.get("body", ""),
                                "href": r.get("href", ""),
                            })
                        print(f"[DuckDuckGo/{backend}] ✓ {len(results)} results for '{query[:50]}'")
                        return results
            except Exception:
                time.sleep(1)
                continue
    except Exception as e:
        print(f"[DuckDuckGo] Error: {e}")

    print(f"[Search] All services failed for '{query[:50]}'")
    return None
