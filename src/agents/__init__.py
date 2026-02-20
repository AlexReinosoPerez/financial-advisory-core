"""
Agent implementations for Jarvis Financial Advisor

Each agent answers ONE specific question
"""

from .regime_agent import RegimeAgent
from .volatility_agent import VolatilityAgent
from .risk_agent import RiskAgent

__all__ = [
    "RegimeAgent",
    "VolatilityAgent",
    "RiskAgent"
]
