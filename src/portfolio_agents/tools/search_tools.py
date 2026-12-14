"""Web search tool for the search_agent (Tavily)."""

from __future__ import annotations

from langchain_core.tools import BaseTool

from portfolio_agents.config import get_settings


def get_tavily_tool(max_results: int = 5, topic: str = "finance") -> BaseTool:
    settings = get_settings()
    if not settings.tavily_api_key:
        raise RuntimeError("TAVILY_API_KEY is not set. Copy .env.example to .env and add it.")
    from langchain_tavily import TavilySearch

    return TavilySearch(
        max_results=max_results,
        topic=topic,
        tavily_api_key=settings.tavily_api_key,
    )
