"""Run the study team: python -m portfolio_agents.study ["your request"]"""

from __future__ import annotations

import logging
import sys

from langchain_core.messages import HumanMessage

from portfolio_agents.llm import get_llm
from portfolio_agents.study.graph import build_study_graph
from portfolio_agents.tools.search_tools import get_tavily_tool

DEFAULT_QUERY = (
    "Read the student file data/sample_student.json, find learning resources for the weak "
    "subjects and write a personalized study plan."
)


def main() -> int:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger("portfolio_agents").setLevel(logging.INFO)
    query = " ".join(sys.argv[1:]) or DEFAULT_QUERY
    print(f"\n>>> {query}\n")
    try:
        graph = build_study_graph(get_llm(), get_tavily_tool(topic="general"))
        for update in graph.stream({"messages": [HumanMessage(content=query)]}):
            for node, data in update.items():
                for msg in (data or {}).get("messages", []):
                    print(f"\n===== {node} =====\n{msg.content}\n")
    except Exception as exc:  # missing keys, API outages, network
        print(f"\nThe run stopped: {exc}", file=sys.stderr)
        return 1
    return 0


raise SystemExit(main())
