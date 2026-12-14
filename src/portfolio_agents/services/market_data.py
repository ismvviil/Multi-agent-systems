"""Live market prices via yfinance. Failures degrade gracefully to `None`."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def fetch_latest_prices(symbols: list[str]) -> dict[str, float | None]:
    prices: dict[str, float | None] = {}
    try:
        import yfinance as yf
    except ImportError:  # pragma: no cover
        logger.warning("yfinance not installed; skipping live prices")
        return dict.fromkeys(symbols)

    for symbol in symbols:
        try:
            hist = yf.Ticker(symbol).history(period="5d")
            prices[symbol] = round(float(hist["Close"].dropna().iloc[-1]), 2)
        except Exception as exc:  # network errors, unknown tickers, empty frames
            logger.warning("Could not fetch price for %s: %s", symbol, exc)
            prices[symbol] = None
    return prices
