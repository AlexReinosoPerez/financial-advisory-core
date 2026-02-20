"""
Asset Scoring Module

Computes composite scores for assets based on:
- Momentum (20-day and 60-day)
- Trend (price vs SMA200)
- Volatility (20-day, as penalty)

Score formula:
  score = 0.4 * mom20 + 0.4 * mom60 + 0.2 * trend - 0.2 * volatility
"""

import pandas as pd
import numpy as np


class AssetScorer:
    """
    Computes composite scores for asset allocation.
    
    Uses momentum, trend, and volatility signals
    to rank assets for allocation.
    """
    
    def __init__(self):
        # Weights for scoring components
        self.mom20_weight = 0.4
        self.mom60_weight = 0.4
        self.trend_weight = 0.2
        self.vol_weight = 0.2  # Penalty, subtracted
    
    def compute_score(self, price: pd.Series) -> pd.Series:
        """
        Compute composite score for an asset.
        
        Args:
            price: pandas Series of asset prices
            
        Returns:
            pandas Series of composite scores
        """
        # Calculate indicators
        mom20 = price.pct_change(20)
        mom60 = price.pct_change(60)
        sma200 = price.rolling(window=200).mean()
        
        # Trend signal: 1 if price > SMA200, else 0
        trend = (price > sma200).astype(float)
        
        # 20-day rolling volatility (annualized)
        returns = price.pct_change()
        volatility = returns.rolling(window=20).std() * np.sqrt(252)
        
        # Normalize inputs (z-score normalization over rolling window)
        mom20_norm = self._normalize(mom20, window=252)
        mom60_norm = self._normalize(mom60, window=252)
        vol_norm = self._normalize(volatility, window=252)
        
        # Compute composite score
        score = (
            self.mom20_weight * mom20_norm +
            self.mom60_weight * mom60_norm +
            self.trend_weight * trend -
            self.vol_weight * vol_norm  # Penalty for volatility
        )
        
        # Shift by 1 to avoid lookahead bias
        score = score.shift(1)
        
        # Fill NaN with 0 (neutral score)
        score = score.fillna(0.0)
        
        return score
    
    def _normalize(self, series: pd.Series, window: int = 252) -> pd.Series:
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
        
        # Clip extreme values
        normalized = normalized.clip(-3, 3)
        
        return normalized
    
    def compute_multi_asset_scores(self, prices: dict) -> pd.DataFrame:
        """
        Compute scores for multiple assets.
        
        Args:
            prices: Dictionary of {asset_name: price_series}
            
        Returns:
            DataFrame with scores for each asset (columns = assets)
        """
        scores = {}
        
        for asset_name, price_series in prices.items():
            scores[asset_name] = self.compute_score(price_series)
        
        # Combine into DataFrame
        scores_df = pd.DataFrame(scores)
        
        return scores_df
