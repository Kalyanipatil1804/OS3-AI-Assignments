"""
wikipedia_tool.py
-------------------
Optional Tool 4: Wikipedia Search.
Uses Wikipedia's free public REST API (no API key required) to fetch
a short summary for a given topic/person.
"""

from typing import Dict, Any
import requests

from app.logger import get_logger

logger = get_logger(__name__)

WIKI_SUMMARY_URL = "https://en.wikipedia.org/api/rest_v1/page/summary/{title}"


class WikipediaError(Exception):
    """Raised when Wikipedia lookup fails."""
    pass


class WikipediaTool:
    """Fetches a short summary of a topic from Wikipedia."""

    def search(self, topic: str) -> Dict[str, Any]:
        """
        Fetch a summary for `topic`.

        Raises:
            WikipediaError: if the topic isn't found or the request fails.
        """
        url = WIKI_SUMMARY_URL.format(title=topic.strip().replace(" ", "_"))

        try:
            resp = requests.get(url, timeout=10)
        except requests.RequestException as exc:
            logger.error("Wikipedia API request failed: %s", exc)
            raise WikipediaError("Wikipedia service unavailable.")

        if resp.status_code == 404:
            raise WikipediaError(f"No Wikipedia page found for '{topic}'.")

        if resp.status_code != 200:
            logger.error("Wikipedia API returned status %s", resp.status_code)
            raise WikipediaError("Wikipedia service unavailable.")

        data = resp.json()
        return {
            "title": data.get("title", topic),
            "summary": data.get("extract", "No summary available."),
            "url": data.get("content_urls", {}).get("desktop", {}).get("page", ""),
        }
