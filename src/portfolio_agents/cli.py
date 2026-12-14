"""Command-line entry point.

Examples:
    portfolio-agents "Analyze data/sample_portfolio.json and write a full investment report"
    portfolio-agents "What is the current outlook for the semiconductor sector?"
    portfolio-agents --graph docs/graph.md
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from langchain_core.messages import HumanMessage

DEFAULT_QUERY = (
    "Analyze my portfolio at data/sample_portfolio.json, research the current market landscape "
    "for its holdings and sectors, and write a detailed investment report."
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="portfolio-agents", description=__doc__.splitlines()[0])
    parser.add_argument("query", nargs="?", default=DEFAULT_QUERY, help="Request for the team")
    parser.add_argument("--graph", type=Path, help="Write the graph as Mermaid to this file")
    parser.add_argument("-v", "--verbose", action="store_true", help="Debug logging")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    for noisy in ("httpx", "httpx2", "httpcore", "urllib3", "yfinance", "google_genai"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    from portfolio_agents.graph import build_graph

    try:
        graph = build_graph()
    except RuntimeError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1

    if args.graph:
        args.graph.parent.mkdir(parents=True, exist_ok=True)
        args.graph.write_text(
            f"```mermaid\n{graph.get_graph().draw_mermaid()}\n```\n", encoding="utf-8"
        )
        print(f"Graph written to {args.graph}")
        return 0

    print(f"\n>>> {args.query}\n")
    try:
        for update in graph.stream({"messages": [HumanMessage(content=args.query)]}):
            for node, data in update.items():
                for msg in (data or {}).get("messages", []):
                    print(f"\n===== {node} =====\n{msg.content}\n")
    except Exception as exc:  # API outages, quota, network: explain instead of a traceback
        logging.getLogger(__name__).debug("Run failed", exc_info=True)
        print(
            f"\nThe run stopped: {exc}\nPlease try again, or use -v for details.", file=sys.stderr
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
