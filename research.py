"""Web research — search, fetch, and return synthesized content from top results.

Unlike `search_google` (which just opens a browser tab), this returns actual
extracted text from result pages so Claude can answer the question directly.
Uses DuckDuckGo's HTML endpoint (no API key required).
"""

import logging
import re
from urllib.parse import quote_plus, unquote, urlparse, parse_qs

logger = logging.getLogger(__name__)

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def _fetch_page_text(url: str, max_chars: int = 4000) -> str:
    """Fetch a URL and extract the main readable text."""
    try:
        import requests
        from bs4 import BeautifulSoup
    except ImportError:
        return "(requests / beautifulsoup4 not installed)"
    try:
        r = requests.get(url, headers=_HEADERS, timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "aside", "form", "button"]):
            tag.decompose()
        title = (soup.title.string.strip() if soup.title and soup.title.string else url)
        text = soup.get_text(separator="\n", strip=True)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return f"{title}\n{text[:max_chars]}"
    except Exception as e:
        logger.debug("Fetch failed for %s: %s", url, e)
        return f"(could not fetch {url}: {e})"


def _ddg_search(query: str, num_results: int = 4) -> list[dict]:
    """Search DuckDuckGo HTML and return [{title, url}] list."""
    try:
        import requests
        from bs4 import BeautifulSoup
    except ImportError:
        return []
    try:
        url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
        r = requests.get(url, headers=_HEADERS, timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        results: list[dict] = []
        for a in soup.select("a.result__a")[: num_results * 2]:
            href = a.get("href") or ""
            # DDG redirect URLs: /l/?uddg=<encoded>...
            if href.startswith("//duckduckgo.com/l/") or href.startswith("/l/"):
                qs = parse_qs(urlparse("https:" + href if href.startswith("//") else href).query)
                target = qs.get("uddg", [""])[0]
                href = unquote(target) if target else href
            title = a.get_text(strip=True)
            if href.startswith("http") and title:
                results.append({"title": title, "url": href})
            if len(results) >= num_results:
                break
        return results
    except Exception as e:
        logger.debug("DDG search failed: %s", e)
        return []


def web_research(query: str, depth: int = 3) -> str:
    """Search the web and return aggregated text from top results.

    `depth` controls how many pages to fetch (clamped 1..5).
    """
    if not query or not query.strip():
        return "Empty query."
    depth = max(1, min(int(depth), 5))

    results = _ddg_search(query, num_results=depth)
    if not results:
        return f"No web results for '{query}'."

    blocks: list[str] = []
    for r in results:
        text = _fetch_page_text(r["url"])
        blocks.append(f"=== Source: {r['title']}\n{r['url']}\n---\n{text}")

    header = f"Web research — '{query}' ({len(blocks)} source(s)):\n\n"
    return header + "\n\n".join(blocks)


def fetch_url(url: str, max_chars: int = 8000) -> str:
    """Fetch a single URL and return its main text content."""
    if not url or not url.strip():
        return "Empty URL."
    text = _fetch_page_text(url, max_chars=max_chars)
    return f"=== {url}\n{text}"
