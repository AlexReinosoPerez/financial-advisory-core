"""
Probabilistic Multi-Agent Engine

Experimental backtest-only module using continuous exposure
based on probabilistic agent signals.

NOT used in live trading.
"""

from .probabilistic_simulator import ProbabilisticSimulator, ProbabilisticBacktestResult

__all__ = ['ProbabilisticSimulator', 'ProbabilisticBacktestResult']
