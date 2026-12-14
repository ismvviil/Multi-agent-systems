"""Tools for the doc_writer_agent."""

from __future__ import annotations

import re
from datetime import datetime

from langchain_core.tools import tool

from portfolio_agents.config import get_settings

REQUIRED_SECTIONS = [
    "Introduction on market landscape",
    "Portfolio Overview",
    "Investment Strategy",
    "Performance Analysis",
    "Recommendations",
    "Conclusion",
    "References",
]


def missing_sections(content: str) -> list[str]:
    lowered = content.lower()
    return [s for s in REQUIRED_SECTIONS if s.lower() not in lowered]


@tool
def write_report(content: str, file_name: str = "") -> str:
    """Save the final Markdown report to the reports directory and return its path.

    The report must contain all required sections; otherwise nothing is saved and the
    missing sections are returned so they can be added.
    """
    missing = missing_sections(content)
    if missing:
        return f"ERROR: report not saved, missing sections: {', '.join(missing)}"
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", file_name.removesuffix(".md")).strip("_")
    stem = stem or f"portfolio_report_{datetime.now():%Y%m%d_%H%M%S}"
    out_dir = get_settings().reports_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{stem}.md"
    path.write_text(content, encoding="utf-8")
    return f"Report saved to {path}"
