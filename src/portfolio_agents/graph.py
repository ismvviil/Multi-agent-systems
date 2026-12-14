"""Builds the supervisor/worker StateGraph.

START -> team_supervisor --(next)--> {read_portfolio_agent, search_agent, doc_writer_agent}
             ^                                  |
             +-------- every worker reports back+
team_supervisor --(FINISH)--> END
"""

from __future__ import annotations

from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from portfolio_agents.agents import DOC_WRITER, READ_PORTFOLIO, SEARCH, SUPERVISOR, WORKERS
from portfolio_agents.agents.supervisor import FINISH, make_supervisor
from portfolio_agents.agents.workers import (
    make_doc_writer_agent,
    make_read_portfolio_agent,
    make_search_agent,
)
from portfolio_agents.config import get_settings
from portfolio_agents.state import TeamState


def build_graph(
    llm: BaseChatModel | None = None, search_tool: BaseTool | None = None
) -> CompiledStateGraph:
    """Dependencies are injectable so the graph can be tested with fakes."""
    if llm is None:
        from portfolio_agents.llm import get_llm

        llm = get_llm()
    if search_tool is None:
        from portfolio_agents.tools.search_tools import get_tavily_tool

        search_tool = get_tavily_tool()

    builder = StateGraph(TeamState)
    builder.add_node(SUPERVISOR, make_supervisor(llm, get_settings().max_supervisor_steps))
    builder.add_node(READ_PORTFOLIO, make_read_portfolio_agent(llm))
    builder.add_node(SEARCH, make_search_agent(llm, search_tool))
    builder.add_node(DOC_WRITER, make_doc_writer_agent(llm))

    builder.add_edge(START, SUPERVISOR)
    for worker in WORKERS:
        builder.add_edge(worker, SUPERVISOR)
    builder.add_conditional_edges(
        SUPERVISOR,
        lambda state: state["next"],
        {**{w: w for w in WORKERS}, FINISH: END},
    )
    return builder.compile()
