from src.tools.linkedin_tool import search_linkedin
from duckduckgo_search import DDGS

def test_linkedin_search():
    print("Testing Real LinkedIn Search via DuckDuckGo...")
    try:
        query = "software engineer google"
        print(f"Searching for: {query}")
        
        # Determine if we can run this
        # search_linkedin is a structured tool, we need to invoke it or call its func
        # The @tool decorator wraps the function, so we might need to call .func() or .run() depending on crewai version
        # But usually in unit test we can just call it if it's a function, but @tool makes it a Tool object.
        # Let's try to simulate what the agent does.
        
        # Direct DDGS test first to ensure network is okay
        with DDGS() as ddgs:
            results = list(ddgs.text("site:linkedin.com/in/ software engineer google", max_results=1))
            if not results:
                print("WARNING: Direct DuckDuckGo search returned no results. Network might be blocking.")
            else:
                print("Direct DDGS success.")

        # Now test the tool wrapper
        # The tool object is callable in recent crewai versions or has a run method
        result = search_linkedin.run(query) 
        print("Tool Result:")
        print(result)
        
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    test_linkedin_search()
