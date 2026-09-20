import os
import serpapi
from dotenv import load_dotenv

load_dotenv()

client = serpapi.Client(api_key=os.getenv("SERPAPI_KEY"))

def search_web(query):
    results = client.search({
        "engine": "google",
        "q": query
    })

    extracted = []

    for result in results.get("organic_results", [])[:5]:
        extracted.append({
            "title": result.get("title"),
            "link": result.get("link"),
            "snippet": result.get("snippet")
        })

    return extracted
