from googlesearch import search
import requests
from bs4 import BeautifulSoup

def test_google():
    print("Testing Google Search...")
    query = "site:reddit.com Web3 marketing pain points"
    try:
        results = list(search(query, num_results=3, advanced=True))
        if results:
            print(f"Successfully found {len(results)} results.")
            for r in results:
                print(f"- {r.title}: {r.url}")
                print(f"  Description: {r.description[:100]}...")
        else:
            print("No results found.")
    except Exception as e:
        print(f"Error searching Google: {e}")

if __name__ == "__main__":
    test_google()
