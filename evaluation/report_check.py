"""Report check (free, no API): sections, figures and sources of saved reports.

Run: python evaluation/report_check.py docs/sample_report.md [more reports]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from portfolio_agents.services.portfolio import compute_metrics, load_portfolio
from portfolio_agents.tools.report_tools import REQUIRED_SECTIONS

PORTFOLIO = "data/sample_portfolio.json"


def check(path: str) -> None:
    text = Path(path).read_text(encoding="utf-8")
    plain = text.replace("**", "").replace("`", "")
    headings = [line.lstrip("# ").lower() for line in plain.splitlines() if line.startswith("#")]
    sections = sum(any(s.lower() in h for h in headings) for s in REQUIRED_SECTIONS)

    portfolio = load_portfolio(PORTFOLIO)
    prices: dict[str, float] = {}
    rows: dict[str, list[str]] = {}
    for line in plain.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 7 and cells[0] in portfolio.symbols:
            money = [c for c in cells if c.startswith("$")]
            if money:
                prices[cells[0]] = float(money[-1].lstrip("$").replace(",", ""))
                rows[cells[0]] = cells

    # Recompute from the prices written in the report, and compare what the report says.
    metrics = compute_metrics(portfolio, {s: prices.get(s) for s in portfolio.symbols})
    good = total = 0
    for h in metrics.holdings:
        if h.symbol in rows and h.return_pct is not None:
            shown = [float(v) for v in re.findall(r"(-?\d+(?:\.\d+)?)%", " ".join(rows[h.symbol]))]
            for value in (h.return_pct, h.weight_pct):
                total += 1
                good += any(abs(value - s) <= 0.05 for s in shown)
    for value in (metrics.total_invested, metrics.total_market_value):
        total += 1
        good += value is not None and f"{value:,.2f}" in plain

    links = len(set(re.findall(r"\]\((https?://[^)\s]+)\)", text)))
    print(
        f"{path}: sections {sections}/{len(REQUIRED_SECTIONS)}, "
        f"holdings {len(rows)}/{len(portfolio.holdings)}, "
        f"figures correct {good}/{total}, source links {links}"
    )


if __name__ == "__main__":
    for name in sys.argv[1:] or ["docs/sample_report.md"]:
        check(name)
