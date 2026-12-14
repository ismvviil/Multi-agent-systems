"""Worker agents: each is a ReAct agent wrapped as a graph node.

A worker runs on the shared conversation, then reports back to the supervisor with a single
message tagged with its name. This keeps the shared state small and makes the hand-off explicit.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import date
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langchain_core.tools import BaseTool
from langgraph.prebuilt import create_react_agent

from portfolio_agents.agents import DOC_WRITER, READ_PORTFOLIO, SEARCH, load_prompt
from portfolio_agents.state import TeamState
from portfolio_agents.tools.portfolio_tools import analyze_portfolio, read_portfolio
from portfolio_agents.tools.report_tools import write_report

WorkerNode = Callable[[TeamState], dict[str, Any]]


def _content_text(content: Any) -> str:
    """Gemini may return content as a list of parts; flatten it to text."""
    if isinstance(content, str):
        return content
    return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)


def make_worker(
    name: str, llm: BaseChatModel, tools: Sequence[BaseTool], prompt: str
) -> WorkerNode:
    dated_prompt = f"{prompt}\nToday's date is {date.today():%B %d, %Y}."
    agent = create_react_agent(llm, list(tools), prompt=dated_prompt, name=name)

    def node(state: TeamState) -> dict[str, Any]:
        result = agent.invoke({"messages": state["messages"]})
        answer = _content_text(result["messages"][-1].content)
        return {"messages": [HumanMessage(content=answer, name=name)]}

    node.__name__ = name
    return node


def make_read_portfolio_agent(llm: BaseChatModel) -> WorkerNode:
    return make_worker(
        READ_PORTFOLIO, llm, [analyze_portfolio, read_portfolio], load_prompt("read_portfolio")
    )


def make_search_agent(llm: BaseChatModel, search_tool: BaseTool) -> WorkerNode:
    return make_worker(SEARCH, llm, [search_tool], load_prompt("search"))


def make_doc_writer_agent(llm: BaseChatModel) -> WorkerNode:
    return make_worker(DOC_WRITER, llm, [write_report], load_prompt("doc_writer"))
