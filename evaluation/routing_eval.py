"""Routing evaluation: does the supervisor call the right workers, in the right order?

The supervisor uses the real LLM. The workers are faked, so no Tavily search or price
download happens. Run: python evaluation/routing_eval.py
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from langchain_core.messages import HumanMessage

from portfolio_agents.agents.supervisor import FINISH, make_supervisor
from portfolio_agents.config import get_settings
from portfolio_agents.llm import get_llm

READ, SEARCH, WRITE = "read_portfolio_agent", "search_agent", "doc_writer_agent"
FILE = "data/sample_portfolio.json"
RESULTS = Path("evaluation/routing_results.json")
MAX_CALLS = 30  # hard limit on API quota
PAUSE_SECONDS = 13  # stay under free-tier rate limits
BUSY_RETRIES = 3  # extra tries when the model answers 503 (overloaded)

CASES: list[tuple[str, list[str]]] = [
    (f"Write a full investment report for {FILE}", [READ, SEARCH, WRITE]),
    (f"Summarize the holdings and risks in {FILE}", [READ]),
    ("What is the latest news on the semiconductor sector?", [SEARCH]),
    (f"What is my total return for {FILE}?", [READ]),
    ("What is the market outlook for energy stocks?", [SEARCH]),
    (f"Which sector has the biggest weight in {FILE}?", [READ]),
    (f"Analyze {FILE} and find recent news on its biggest holding. No report.", [READ, SEARCH]),
    (f"Read {FILE} and write an investment report about it", [READ, SEARCH, WRITE]),
]

# What each faked worker answers.
REPLIES = {
    READ: "Portfolio loaded: 7 holdings. Total return 84%. Technology is 55.7%, AAPL is 28.8%. "
    "Concentration warnings for Technology and AAPL.",
    SEARCH: "Research found: recent market, sector and company news, each with a source URL.",
    WRITE: "Report saved to reports/report.md. Summary: strong return, too much Technology.",
}


def main() -> int:
    llm = get_llm()
    llm.max_retries = 1
    supervisor = make_supervisor(llm, get_settings().max_supervisor_steps)
    results, calls = load_previous(), 0
    done = {r["query"] for r in results}

    for query, expected in CASES:
        if query in done:
            continue
        state = {"messages": [HumanMessage(content=query)], "steps": 0}
        actual: list[str] = []
        finished = False
        busy = 0
        while calls < MAX_CALLS and len(actual) <= len(expected):
            time.sleep(PAUSE_SECONDS if calls else 0)
            calls += 1
            try:
                decision = supervisor(state)
            except Exception as exc:  # quota or outage: keep what we have
                if "503" in str(exc) and busy < BUSY_RETRIES:
                    busy += 1
                    time.sleep(45)
                    continue
                message = re.sub(r"AIza[\w-]+", "<key>", str(exc))[:300]
                print(f"Stopped after {calls} calls: {type(exc).__name__}: {message}")
                return save(results, calls)
            state["steps"] = decision["steps"]
            if decision["next"] == FINISH:
                finished = True
                break
            actual.append(decision["next"])
            reply = REPLIES[decision["next"]]
            state["messages"].append(HumanMessage(content=reply, name=decision["next"]))
        ok = finished and actual == expected
        results.append({"query": query, "expected": expected, "actual": actual, "correct": ok})
        print(f"{'OK  ' if ok else 'FAIL'} {query} -> {actual}", flush=True)

    return save(results, calls)


def load_previous() -> list[dict]:
    """Results of an interrupted run with the same model, so they are not paid twice."""
    if not RESULTS.is_file():
        return []
    data = json.loads(RESULTS.read_text(encoding="utf-8"))
    if data["model"] != get_settings().gemini_model or data["completed"] == data["total"]:
        return []
    return data["cases"]


def save(results: list[dict], calls: int) -> int:
    correct = sum(r["correct"] for r in results)
    summary = {
        "model": get_settings().gemini_model,
        "correct": correct,
        "completed": len(results),
        "total": len(CASES),
        "llm_calls_last_run": calls,
        "cases": results,
    }
    RESULTS.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"\n{correct}/{len(results)} correct ({len(CASES)} cases), {calls} LLM calls")
    return 0 if len(results) == len(CASES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
