import requests

url = "http://127.0.0.1:5000/api/search-leads"
payload = {
    "topic": "Healthcare Startups",
    "country": "United States"
}

try:
    response = requests.post(url, json=payload)
    print(f"Status Code: {response.status_code}")
    print(f"Response Body: {response.text}")
except Exception as e:
    print(f"Error: {e}")
