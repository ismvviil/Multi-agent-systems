"""Pure portfolio logic: loading and metric computation (no LLM, no network)."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from portfolio_agents.schemas import HoldingMetrics, Portfolio, PortfolioMetrics

SECTOR_CONCENTRATION_LIMIT = 40.0  # % of portfolio value
POSITION_CONCENTRATION_LIMIT = 25.0


def load_portfolio(path: str | Path) -> Portfolio:
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"Portfolio file not found: {p}")
    with p.open(encoding="utf-8") as f:
        return Portfolio.model_validate(json.load(f))


def compute_metrics(
    portfolio: Portfolio, prices: dict[str, float | None] | None = None
) -> PortfolioMetrics:
    """Compute value, returns, weights and concentration risks.

    Weights use market value when every price is known, otherwise invested amount.
    """
    prices = prices or {}
    rows: list[HoldingMetrics] = []
    for h in portfolio.holdings:
        price = prices.get(h.symbol)
        row = HoldingMetrics(**h.model_dump(), current_price=price)
        if price is not None:
            row.market_value = round(price * h.quantity, 2)
            row.gain_loss = round(row.market_value - h.total_invested, 2)
            row.return_pct = round(row.gain_loss / h.total_invested * 100, 2)
        rows.append(row)

    total_invested = round(sum(r.total_invested for r in rows), 2)
    all_priced = bool(rows) and all(r.market_value is not None for r in rows)
    total_value = round(sum(r.market_value for r in rows), 2) if all_priced else None

    base = total_value if all_priced else total_invested
    sectors: dict[str, float] = defaultdict(float)
    for r in rows:
        amount = r.market_value if all_priced else r.total_invested
        r.weight_pct = round(amount / base * 100, 2) if base else 0.0
        sectors[r.sector] += r.weight_pct
    sector_alloc = {k: round(v, 2) for k, v in sorted(sectors.items(), key=lambda kv: -kv[1])}

    warnings = [
        f"Sector '{s}' is {w}% of the portfolio (limit {SECTOR_CONCENTRATION_LIMIT}%)"
        for s, w in sector_alloc.items()
        if w > SECTOR_CONCENTRATION_LIMIT
    ] + [
        f"Position {r.symbol} is {r.weight_pct}% of the portfolio "
        f"(limit {POSITION_CONCENTRATION_LIMIT}%)"
        for r in rows
        if r.weight_pct > POSITION_CONCENTRATION_LIMIT
    ]

    priced = [r for r in rows if r.return_pct is not None]
    gain = round(total_value - total_invested, 2) if total_value is not None else None
    return PortfolioMetrics(
        total_invested=total_invested,
        total_market_value=total_value,
        total_gain_loss=gain,
        total_return_pct=round(gain / total_invested * 100, 2) if gain is not None else None,
        sector_allocation_pct=sector_alloc,
        holdings=rows,
        best_performer=max(priced, key=lambda r: r.return_pct).symbol if priced else None,
        worst_performer=min(priced, key=lambda r: r.return_pct).symbol if priced else None,
        concentration_warnings=warnings,
    )
