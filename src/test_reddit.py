import requests

def test_reddit_json():
    print("Testing Reddit JSON...")
    # Try a specific subreddit first
    url = "https://www.reddit.com/r/web3/top.json?limit=5&t=month"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
    
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            data = response.json()
            posts = data.get('data', {}).get('children', [])
            print(f"Successfully found {len(posts)} posts.")
            for post in posts:
                p = post['data']
                print(f"- {p['title']} (Score: {p['score']})")
                print(f"  URL: https://reddit.com{p['permalink']}")
        else:
            print(f"Failed with status code: {response.status_code}")
    except Exception as e:
        print(f"Error fetching Reddit JSON: {e}")

if __name__ == "__main__":
    test_reddit_json()
