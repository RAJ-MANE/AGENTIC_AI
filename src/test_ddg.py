from duckduckgo_search import DDGS
import time

def test_ddg():
    print("Testing DuckDuckGo Search...")
    backends = ['html', 'api', 'lite']
    for backend in backends:
        print(f"\nTrying backend: {backend}")
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text("site:reddit.com Web3 marketing", max_results=3, backend=backend))
                if results:
                    print(f"Successfully found {len(results)} results using {backend}.")
                    for r in results:
                        print(f"- {r.get('title')}: {r.get('href')}")
                    return # Success
                else:
                    print(f"No results found using {backend}.")
        except Exception as e:
            print(f"Error searching DDG with {backend}: {e}")
        time.sleep(2)

if __name__ == "__main__":
    test_ddg()
