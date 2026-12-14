"""Application settings, loaded from environment variables / `.env`."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    google_api_key: str = Field(default="", description="Gemini API key")
    tavily_api_key: str = Field(default="", description="Tavily search API key")
    gemini_model: str = "gemini-2.5-flash"
    llm_temperature: float = 0.2
    max_supervisor_steps: int = 12
    reports_dir: Path = Path("reports")


@lru_cache
def get_settings() -> Settings:
    return Settings()
