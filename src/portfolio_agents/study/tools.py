"""Tools of the study team."""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.tools import tool

from portfolio_agents.config import get_settings

PASS_MARK = 12.0  # out of 20


@tool
def read_student(path: str) -> str:
    """Read a student JSON file and return the profile with the average and weak subjects."""
    try:
        student = json.loads(Path(path).read_text(encoding="utf-8"))
        grades: dict[str, float] = student["grades"]
        student["average"] = round(sum(grades.values()) / len(grades), 2)
        student["weak_subjects"] = sorted(
            (s for s, g in grades.items() if g < PASS_MARK), key=grades.get
        )
        return json.dumps(student, indent=2)
    except Exception as exc:
        return f"ERROR reading student file: {exc}"


@tool
def save_study_plan(content: str) -> str:
    """Save the Markdown study plan and return its path."""
    out_dir = get_settings().reports_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "study_plan.md"
    path.write_text(content, encoding="utf-8")
    return f"Study plan saved to {path}"
