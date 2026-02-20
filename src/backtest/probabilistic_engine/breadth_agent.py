"""
Market Breadth Agent

Measures market health through percentage of positive trading days.

Higher breadth (>65%) indicates broad market participation → bullish
Lower breadth (<35%) indicates narrow/weak market → bearish
"""

import pandas as pd
import numpy as np


class BreadthAgent:
    """
    Market breadth agent based on positive day percentage.
    
    Tracks market health through the ratio of positive days
    over a rolling 20-day window.
    """
    
    def __init__(self, window: int = 20):
        """
        Initialize breadth agent.
        
        Args:
            window: Rolling window for breadth calculation (default: 20 days)
        """
        self.window = window
    
    def compute_score(self, prices: pd.Series) -> pd.Series:
        """
        Compute market breadth score from price series.
        
        Process:
        1. Calculate daily returns
        2. Create boolean mask for positive days
        3. Rolling window average (% positive days)
        4. Shift by 1 to avoid lookahead bias
        5. Fill initial NaN with 0.5 (neutral)
        
        Args:
            prices: pandas Series of prices (indexed by date)
            
        Returns:
            pandas Series of breadth scores between 0 and 1
            - 1.0 = 100% positive days (strong breadth)
            - 0.5 = 50% positive days (neutral)
            - 0.0 = 0% positive days (weak breadth)
        """
        # Calculate daily returns
        returns = prices.pct_change()
        
        # Create boolean mask for positive days
        positive_days = (returns > 0).astype(float)
        
        # Calculate rolling breadth score (% positive days)
        breadth_score = positive_days.rolling(window=self.window).mean()
        
        # Shift by 1 to avoid lookahead bias
        # (score at time t uses data from t-window to t-1)
        breadth_score = breadth_score.shift(1)
        
        # Fill initial NaN with 0.5 (neutral market)
        breadth_score = breadth_score.fillna(0.5)
        
        # Ensure scores are within [0, 1]
        breadth_score = breadth_score.clip(0.0, 1.0)
        
        return breadth_score
    
    def compute_exposure_adjustment(self, breadth_score: float) -> float:
        """
        Compute exposure adjustment based on breadth score.
        
        Rules:
        - breadth > 0.65 (strong) → +0.05 exposure
        - breadth < 0.35 (weak) → -0.05 exposure
        - else (neutral) → 0.0 adjustment
        
        Args:
            breadth_score: Breadth score between 0 and 1
            
        Returns:
            Exposure adjustment (-0.05, 0.0, or +0.05)
        """
        if breadth_score > 0.65:
            return +0.05  # Strong breadth → increase exposure
        elif breadth_score < 0.35:
            return -0.05  # Weak breadth → decrease exposure
        else:
            return 0.0    # Neutral breadth → no adjustment
