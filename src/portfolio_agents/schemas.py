"""Domain models for portfolios and computed analytics."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field, RootModel, field_validator


class Holding(BaseModel):
    symbol: str
    sector: str
    quantity: float = Field(gt=0)
    purchase_price: float = Field(gt=0)
    total_invested: float = Field(gt=0)
    purchase_date: date

    @field_validator("symbol")
    @classmethod
    def _upper(cls, v: str) -> str:
        return v.strip().upper()


class Portfolio(RootModel[list[Holding]]):
    """A portfolio is a JSON list of holdings."""

    @property
    def holdings(self) -> list[Holding]:
        return self.root

    @property
    def symbols(self) -> list[str]:
        return [h.symbol for h in self.root]


class HoldingMetrics(BaseModel):
    symbol: str
    sector: str
    quantity: float
    purchase_price: float
    total_invested: float
    purchase_date: date
    current_price: float | None = None
    market_value: float | None = None
    gain_loss: float | None = None
    return_pct: float | None = None
    weight_pct: float = 0.0


class PortfolioMetrics(BaseModel):
    total_invested: float
    total_market_value: float | None
    total_gain_loss: float | None
    total_return_pct: float | None
    sector_allocation_pct: dict[str, float]
    holdings: list[HoldingMetrics]
    best_performer: str | None = None
    worst_performer: str | None = None
    concentration_warnings: list[str] = []
