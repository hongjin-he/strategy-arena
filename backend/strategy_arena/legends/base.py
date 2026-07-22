"""
Strategy Arena — Legend Trader Base Class
Each trading school implements this interface.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List
from ..core.schema import StrategySchema, Market, TradingSchool


@dataclass
class SchoolProfile:
    school: TradingSchool
    name_en: str
    name_zh: str
    representative: str          # e.g. "Richard Wyckoff"
    philosophy: str              # one-sentence core belief
    core_principles: List[str]
    suitable_markets: List[Market]
    typical_holding_period: str  # e.g. "days to weeks"
    risk_profile: str            # "aggressive" | "moderate" | "conservative"


class LegendTrader(ABC):
    """
    Abstract base for all legend trader schools.

    Each school encodes distilled trading logic from its representative figure(s),
    exposed as canonical StrategySchema objects for different markets.
    """

    @property
    @abstractmethod
    def profile(self) -> SchoolProfile: ...

    @abstractmethod
    def get_strategy(self, market: Market) -> StrategySchema:
        """Return the canonical strategy for this school and market."""
        ...

    @abstractmethod
    def explain_signal(self, market_context: dict) -> str:
        """
        Given current market data, explain what this school would do and why.
        Returns a natural-language explanation for the learning module.
        """
        ...

    def supports_market(self, market: Market) -> bool:
        return market in self.profile.suitable_markets
