"""
Probabilistic Agents

Each agent returns a score between 0 and 1:
- 0.0 = maximum bearish
- 0.5 = neutral
- 1.0 = maximum bullish

All agents use sigmoid for smooth transitions.
"""

import numpy as np
from typing import Dict, List


def sigmoid(x: float, center: float = 0.0, steepness: float = 1.0) -> float:
    """
    Sigmoid function for smooth transitions.
    
    Args:
        x: Input value
        center: Center point (inflection point)
        steepness: Controls slope (higher = steeper)
        
    Returns:
        Value between 0 and 1
    """
    return 1.0 / (1.0 + np.exp(-steepness * (x - center)))


class TrendAgent:
    """
    Evaluates trend based on price relative to SMA200.
    
    Signal:
    - Price >> SMA200: bullish (score → 1.0)
    - Price ≈ SMA200: neutral (score ≈ 0.5)
    - Price << SMA200: bearish (score → 0.0)
    """
    
    def __init__(self):
        self.name = "TrendAgent"
        # Sigmoid parameters: when price is 10% above SMA, score ≈ 0.88
        self.steepness = 10.0
    
    def evaluate(self, price: float, sma200: float) -> float:
        """
        Score based on price deviation from SMA200.
        
        Args:
            price: Current price
            sma200: 200-day moving average
            
        Returns:
            Score between 0 and 1
        """
        if sma200 == 0:
            return 0.5
        
        # Calculate percentage deviation
        deviation = (price - sma200) / sma200
        
        # Apply sigmoid: 0% deviation → 0.5, +10% → ~0.88, -10% → ~0.12
        score = sigmoid(deviation, center=0.0, steepness=self.steepness)
        
        return score


class MomentumAgent:
    """
    Evaluates momentum using 20-day and 126-day returns.
    
    Signal:
    - Strong positive momentum: bullish (score → 1.0)
    - Weak/no momentum: neutral (score ≈ 0.5)
    - Strong negative momentum: bearish (score → 0.0)
    """
    
    def __init__(self):
        self.name = "MomentumAgent"
        # Sigmoid parameters
        self.steepness_short = 20.0  # More sensitive to short-term
        self.steepness_long = 10.0   # Less sensitive to long-term
        self.weight_short = 0.6      # Weight for 20-day
        self.weight_long = 0.4       # Weight for 126-day
    
    def evaluate(self, momentum_20: float, momentum_126: float) -> float:
        """
        Score based on multi-scale momentum.
        
        Args:
            momentum_20: 20-day return
            momentum_126: 126-day return
            
        Returns:
            Score between 0 and 1
        """
        # Short-term momentum score: 5% gain → ~0.73, -5% → ~0.27
        score_short = sigmoid(momentum_20, center=0.0, steepness=self.steepness_short)
        
        # Long-term momentum score: 10% gain → ~0.73, -10% → ~0.27
        score_long = sigmoid(momentum_126, center=0.0, steepness=self.steepness_long)
        
        # Weighted combination
        combined_score = (self.weight_short * score_short + 
                         self.weight_long * score_long)
        
        return combined_score


class VolatilityAgent:
    """
    Evaluates market stress based on VIX.
    
    Signal:
    - VIX low (< 20): calm, bullish (score → 1.0)
    - VIX normal (≈ 20): neutral (score ≈ 0.5)
    - VIX high (> 35): stress, bearish (score → 0.0)
    """
    
    def __init__(self):
        self.name = "VolatilityAgent"
        self.vix_neutral = 20.0     # VIX level for neutral score
        self.steepness = 0.15       # Controls sensitivity
    
    def evaluate(self, vix: float) -> float:
        """
        Score based on VIX level.
        
        Args:
            vix: VIX value
            
        Returns:
            Score between 0 and 1 (inverted: high VIX → low score)
        """
        # Invert sigmoid: high VIX → low score
        # VIX=15 → ~0.73, VIX=20 → 0.5, VIX=35 → ~0.02
        score = 1.0 - sigmoid(vix, center=self.vix_neutral, steepness=self.steepness)
        
        return score


def evaluate_all_agents(
    price: float,
    sma200: float,
    momentum_20: float,
    momentum_126: float,
    vix: float
) -> Dict[str, float]:
    """
    Evaluate all agents and return their scores.
    
    Args:
        price: Current price
        sma200: 200-day moving average
        momentum_20: 20-day return
        momentum_126: 126-day return
        vix: VIX value
        
    Returns:
        Dictionary with agent scores
    """
    trend_agent = TrendAgent()
    momentum_agent = MomentumAgent()
    volatility_agent = VolatilityAgent()
    
    return {
        'trend': trend_agent.evaluate(price, sma200),
        'momentum': momentum_agent.evaluate(momentum_20, momentum_126),
        'volatility': volatility_agent.evaluate(vix)
    }
