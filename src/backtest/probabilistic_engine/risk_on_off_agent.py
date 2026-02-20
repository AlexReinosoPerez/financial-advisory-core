"""
Risk On / Risk Off Agent

Measures relative strength between equities and bonds.

Risk On (stocks > bonds) → increase exposure
Risk Off (bonds > stocks) → decrease exposure
"""

import pandas as pd
import numpy as np


class RiskOnOffAgent:
    """
    Risk regime agent based on SPY/TLT ratio momentum.
    
    Tracks relative performance of stocks vs bonds to identify
    risk appetite in the market.
    """
    
    def __init__(self, window: int = 20):
        """
        Initialize risk on/off agent.
        
        Args:
            window: Lookback period for rate of change (default: 20 days)
        """
        self.window = window
    
    def compute_signal(self, sp500: pd.Series, tlt: pd.Series) -> pd.Series:
        """
        Compute risk on/off signal from equity and bond prices.
        
        Process:
        1. Calculate ratio = SP500 / TLT
        2. Calculate rate of change over window
        3. Shift by 1 to avoid lookahead bias
        4. Fill initial NaN with 0 (neutral)
        
        Args:
            sp500: pandas Series of S&P 500 prices (indexed by date)
            tlt: pandas Series of TLT prices (indexed by date)
            
        Returns:
            pandas Series of risk signals
            - Positive = Risk On (stocks outperforming bonds)
            - Negative = Risk Off (bonds outperforming stocks)
            - Zero = Neutral
        """
        # Calculate SPY/TLT ratio
        ratio = sp500 / tlt
        
        # Calculate rate of change over window
        roc = ratio.pct_change(self.window)
        
        # Shift by 1 to avoid lookahead bias
        # (signal at time t uses data from t-window to t-1)
        roc = roc.shift(1)
        
        # Fill initial NaN with 0 (neutral risk regime)
        roc = roc.fillna(0.0)
        
        return roc
    
    def compute_exposure_adjustment(self, risk_signal: float) -> float:
        """
        Compute exposure adjustment based on risk signal.
        
        Rules:
        - risk_signal > 0 (risk on) → +0.05 exposure
        - risk_signal < 0 (risk off) → -0.05 exposure
        
        Args:
            risk_signal: Risk on/off signal (can be any value)
            
        Returns:
            Exposure adjustment (-0.05 or +0.05)
        """
        if risk_signal > 0:
            return +0.05  # Risk on → increase exposure
        elif risk_signal < 0:
            return -0.05  # Risk off → decrease exposure
        else:
            return 0.0    # Neutral → no adjustment
