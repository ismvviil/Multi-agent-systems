"""Study team: study_supervisor -> {student_reader, resource_finder, plan_writer}."""

from __future__ import annotations

from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from portfolio_agents.agents import load_prompt
from portfolio_agents.agents.supervisor import FINISH, make_route, make_supervisor
from portfolio_agents.agents.workers import make_worker
from portfolio_agents.config import get_settings
from portfolio_agents.state import TeamState
from portfolio_agents.study.tools import read_student, save_study_plan

SUPERVISOR = "study_supervisor"
WORKERS = ("student_reader", "resource_finder", "plan_writer")


def build_study_graph(llm: BaseChatModel, search_tool: BaseTool) -> CompiledStateGraph:
    tools = {
        "student_reader": [read_student],
        "resource_finder": [search_tool],
        "plan_writer": [save_study_plan],
    }
    builder = StateGraph(TeamState)
    builder.add_node(
        SUPERVISOR,
        make_supervisor(
            llm,
            get_settings().max_supervisor_steps,
            prompt_name="study_supervisor",
            route=make_route(WORKERS),
        ),
    )
    for name in WORKERS:
        builder.add_node(name, make_worker(name, llm, tools[name], load_prompt(name)))
        builder.add_edge(name, SUPERVISOR)
    builder.add_edge(START, SUPERVISOR)
    builder.add_conditional_edges(
        SUPERVISOR,
        lambda state: state["next"],
        {**{w: w for w in WORKERS}, FINISH: END},
    )
    return builder.compile()
