"""Tools for the read_portfolio_agent."""

from __future__ import annotations

from langchain_core.tools import tool

from portfolio_agents.services.market_data import fetch_latest_prices
from portfolio_agents.services.portfolio import compute_metrics, load_portfolio


@tool
def read_portfolio(path: str) -> str:
    """Read a portfolio JSON file from `path` and return its holdings as JSON."""
    try:
        return load_portfolio(path).model_dump_json(indent=2)
    except Exception as exc:
        return f"ERROR reading portfolio: {exc}"


@tool
def analyze_portfolio(path: str, fetch_live_prices: bool = True) -> str:
    """Compute portfolio analytics for the portfolio at `path`.

    Returns total invested, current market value, gain/loss, return %, sector allocation,
    position weights, best/worst performers and concentration warnings. Live prices come
    from Yahoo Finance when `fetch_live_prices` is true.
    """
    try:
        portfolio = load_portfolio(path)
    except Exception as exc:
        return f"ERROR reading portfolio: {exc}"
    prices = fetch_latest_prices(portfolio.symbols) if fetch_live_prices else {}
    return compute_metrics(portfolio, prices).model_dump_json(indent=2)
