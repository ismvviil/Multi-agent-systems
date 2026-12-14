"""Agent node factories."""

from importlib.resources import files

READ_PORTFOLIO = "read_portfolio_agent"
SEARCH = "search_agent"
DOC_WRITER = "doc_writer_agent"
SUPERVISOR = "team_supervisor"
WORKERS = (READ_PORTFOLIO, SEARCH, DOC_WRITER)


def load_prompt(name: str) -> str:
    return files("portfolio_agents.prompts").joinpath(f"{name}.md").read_text(encoding="utf-8")
