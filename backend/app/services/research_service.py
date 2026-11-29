import logging
import os

from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

logger = logging.getLogger(__name__)

MAX_QUERY_CHARS = 380  # Tavily recommends queries under ~400 characters


def research_goal(
    goal: str,
    preferences: list[str] | None = None,
) -> list[dict]:
    """Search the web for resources. Never raises: research is optional,
    so any failure degrades to an empty result list."""

    api_key = os.getenv("TAVILY_API_KEY")

    if not api_key:
        logger.warning("TAVILY_API_KEY missing; skipping research")
        return []

    query = f"Reliable guides and official documentation to achieve: {goal}"

    if preferences:
        query += f". Preferences: {', '.join(preferences)}"

    query = query[:MAX_QUERY_CHARS]

    try:
        client = TavilyClient(api_key=api_key)
        response = client.search(query=query, search_depth="advanced", max_results=5)
    except Exception:
        logger.exception("Tavily search failed; continuing without research")
        return []

    return [
        {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "content": item.get("content", ""),
        }
        for item in response.get("results", [])
    ]
