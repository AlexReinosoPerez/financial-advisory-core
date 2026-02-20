"""
Macro Regime Detection

Uses bond and credit market signals to detect macro regimes.

Key Ratios:
- Yield Ratio: TLT/SHY (long-term vs short-term treasuries)
- Credit Ratio: HYG/IEF (high yield vs investment grade)

High positive regime_score → Risk on / Growth
Low negative regime_score → Risk off / Defensive
"""

import pandas as pd
import numpy as np


class MacroRegimeDetector:
    """
    Detects macro regime using bond and credit market signals.
    
    Analyzes relative strength of:
    - Long-term vs short-term treasuries (yield curve shape)
    - High yield vs investment grade credit (credit spread)
    """
    
    def __init__(self, momentum_window: int = 60, norm_window: int = 252):
        """
        Initialize macro regime detector.
        
        Args:
            momentum_window: Window for rate of change calculation (default: 60)
            norm_window: Window for z-score normalization (default: 252)
        """
        self.momentum_window = momentum_window
        self.norm_window = norm_window
    
    def compute_regime_score(
        self,
        tlt: pd.Series,
        shy: pd.Series,
        hyg: pd.Series,
        ief: pd.Series
    ) -> pd.Series:
        """
        Compute macro regime score from bond and credit market data.
        
        Process:
        1. Calculate yield ratio (TLT/SHY) and credit ratio (HYG/IEF)
        2. Compute 60-day momentum for both ratios
        3. Normalize using rolling 252-day z-score
        4. Combine: regime_score = 0.5 * yield_z + 0.5 * credit_z
        5. Clip to [-1, 1]
        6. Shift by 1 to avoid lookahead bias
        
        Args:
            tlt: Long-term Treasury ETF prices
            shy: Short-term Treasury ETF prices
            hyg: High Yield Corporate Bond ETF prices
            ief: Investment Grade Corporate Bond ETF prices
            
        Returns:
            pandas Series of regime scores between -1 and 1
            - Positive: Risk on / Growth regime
            - Negative: Risk off / Defensive regime
            - Zero: Neutral
        """
        # Calculate ratios
        yield_ratio = tlt / shy
        credit_ratio = hyg / ief
        
        # Compute momentum (60-day rate of change)
        yield_momentum = yield_ratio.pct_change(self.momentum_window)
        credit_momentum = credit_ratio.pct_change(self.momentum_window)
        
        # Normalize using rolling z-score
        yield_z = self._normalize_zscore(yield_momentum, window=self.norm_window)
        credit_z = self._normalize_zscore(credit_momentum, window=self.norm_window)
        
        # Combine with equal weights
        regime_score = 0.5 * yield_z + 0.5 * credit_z
        
        # Clip to [-1, 1]
        regime_score = regime_score.clip(-1.0, 1.0)
        
        # Shift by 1 to avoid lookahead bias
        regime_score = regime_score.shift(1)
        
        # Fill initial NaN with 0 (neutral)
        regime_score = regime_score.fillna(0.0)
        
        return regime_score
    
    def _normalize_zscore(self, series: pd.Series, window: int) -> pd.Series:
        """
        Z-score normalization over rolling window.
        
        Args:
            series: pandas Series to normalize
            window: Rolling window for mean/std calculation
            
        Returns:
            Normalized series (z-scores)
        """
        rolling_mean = series.rolling(window=window, min_periods=20).mean()
        rolling_std = series.rolling(window=window, min_periods=20).std()
        
        # Avoid division by zero
        rolling_std = rolling_std.replace(0, 1)
        
        normalized = (series - rolling_mean) / rolling_std
        
        # Clip extreme values to [-3, 3]
        normalized = normalized.clip(-3, 3)
        
        return normalized
    
    def get_regime_label(self, regime_score: float) -> str:
        """
        Get human-readable regime label from score.
        
        Args:
            regime_score: Regime score between -1 and 1
            
        Returns:
            Regime label string
        """
        if regime_score > 0.5:
            return "Strong Risk On"
        elif regime_score > 0:
            return "Risk On"
        elif regime_score > -0.5:
            return "Risk Off"
        else:
            return "Strong Risk Off"
