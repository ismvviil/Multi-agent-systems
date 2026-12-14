"""LLM factory: the single place that knows which provider is used."""

from __future__ import annotations

from langchain_core.language_models import BaseChatModel

from portfolio_agents.config import get_settings


def get_llm() -> BaseChatModel:
    from langchain_google_genai import ChatGoogleGenerativeAI

    settings = get_settings()
    if not settings.google_api_key:
        raise RuntimeError("GOOGLE_API_KEY is not set. Copy .env.example to .env and add it.")
    return ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        temperature=settings.llm_temperature,
        google_api_key=settings.google_api_key,
        max_retries=3,
    )
