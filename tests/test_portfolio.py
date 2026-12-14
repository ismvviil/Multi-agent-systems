import json

import pytest
from pydantic import ValidationError

from portfolio_agents.services.portfolio import compute_metrics, load_portfolio
from portfolio_agents.tools.portfolio_tools import analyze_portfolio, read_portfolio

HOLDINGS = [
    {"symbol": "aapl", "sector": "Technology", "quantity": 10, "purchase_price": 100,
     "total_invested": 1000, "purchase_date": "2022-01-01"},
    {"symbol": "JPM", "sector": "Financials", "quantity": 10, "purchase_price": 50,
     "total_invested": 500, "purchase_date": "2022-01-01"},
]  # fmt: skip


@pytest.fixture
def portfolio_file(tmp_path):
    p = tmp_path / "p.json"
    p.write_text(json.dumps(HOLDINGS))
    return p


def test_load_portfolio_normalizes_symbols(portfolio_file):
    portfolio = load_portfolio(portfolio_file)
    assert portfolio.symbols == ["AAPL", "JPM"]


def test_load_portfolio_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_portfolio(tmp_path / "nope.json")


def test_load_portfolio_rejects_invalid(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text(json.dumps([{**HOLDINGS[0], "quantity": -1}]))
    with pytest.raises(ValidationError):
        load_portfolio(p)


def test_metrics_without_prices_uses_invested_weights(portfolio_file):
    m = compute_metrics(load_portfolio(portfolio_file))
    assert m.total_invested == 1500
    assert m.total_market_value is None
    assert m.sector_allocation_pct == {"Technology": 66.67, "Financials": 33.33}
    assert any("Technology" in w for w in m.concentration_warnings)


def test_metrics_with_prices(portfolio_file):
    m = compute_metrics(load_portfolio(portfolio_file), {"AAPL": 150.0, "JPM": 40.0})
    assert m.total_market_value == 1900
    assert m.total_gain_loss == 400
    assert m.total_return_pct == pytest.approx(26.67)
    assert m.best_performer == "AAPL"
    assert m.worst_performer == "JPM"


def test_metrics_partial_prices(portfolio_file):
    m = compute_metrics(load_portfolio(portfolio_file), {"AAPL": 150.0, "JPM": None})
    assert m.total_market_value is None
    assert m.best_performer == m.worst_performer == "AAPL"


def test_tools(portfolio_file):
    assert "AAPL" in read_portfolio.invoke({"path": str(portfolio_file)})
    out = analyze_portfolio.invoke({"path": str(portfolio_file), "fetch_live_prices": False})
    assert json.loads(out)["total_invested"] == 1500
    assert read_portfolio.invoke({"path": "missing.json"}).startswith("ERROR")


def test_sample_portfolio_is_valid():
    assert len(load_portfolio("data/sample_portfolio.json").holdings) == 7
