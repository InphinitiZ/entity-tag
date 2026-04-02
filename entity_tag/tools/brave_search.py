import requests


def brave_search(query: str, api_key: str, count: int = 5) -> str:
    """Search the web using Brave Search API. Returns formatted results as text."""
    if not api_key:
        return "Error: Brave Search API key not configured. Set brave.api_key in config.yaml."

    url = "https://api.search.brave.com/res/v1/web/search"
    headers = {
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "X-Subscription-Token": api_key,
    }
    params = {"q": query, "count": count}

    try:
        resp = requests.get(url, headers=headers, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        return f"Error: search failed: {e}"

    results = data.get("web", {}).get("results", [])
    if not results:
        return "No results found."

    lines = []
    for r in results:
        title = r.get("title", "")
        desc = r.get("description", "")
        url = r.get("url", "")
        lines.append(f"- {title}\n  {desc}\n  {url}")
    return "\n\n".join(lines)
