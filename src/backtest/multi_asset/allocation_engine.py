"""
Allocation Engine

Converts asset scores into portfolio weights using softmax.

Ensures:
- Weights sum to 1
- No leverage (max total = 1.0)
- No shorting (all weights >= 0)
"""

import pandas as pd
import numpy as np


class AllocationEngine:
    """
    Computes portfolio weights from asset scores using softmax.
    
    Softmax ensures non-negative weights that sum to 1.0,
    naturally implementing long-only, no-leverage constraints.
    """
    
    def __init__(self, temperature: float = 0.5):
        """
        Initialize allocation engine.
        
        Args:
            temperature: Softmax temperature parameter
                - Lower (< 1.0): More concentrated allocation
                - Higher (> 1.0): More diversified allocation
                - Default (0.5): Concentrated allocation
        """
        self.temperature = temperature
    
    def compute_weights(self, scores: pd.Series) -> pd.Series:
        """
        Compute portfolio weights from asset scores using softmax.
        
        Formula:
            weight_i = exp(score_i / T) / sum(exp(score_j / T))
        
        where T is temperature parameter.
        
        Args:
            scores: pandas Series of asset scores (index = asset names)
            
        Returns:
            pandas Series of weights (index = asset names)
            Sum of weights = 1.0
        """
        # Handle NaN scores (set to minimum score)
        scores = scores.fillna(scores.min() if not scores.isna().all() else 0)
        
        # Compute softmax
        # Subtract max for numerical stability
        scores_norm = scores / self.temperature
        exp_scores = np.exp(scores_norm - scores_norm.max())
        weights = exp_scores / exp_scores.sum()
        
        # Ensure weights sum to exactly 1.0
        weights = weights / weights.sum()
        
        return weights
    
    def compute_multi_period_weights(self, scores_df: pd.DataFrame) -> pd.DataFrame:
        """
        Compute weights for multiple time periods.
        
        Args:
            scores_df: DataFrame with scores (rows = dates, cols = assets)
            
        Returns:
            DataFrame with weights (rows = dates, cols = assets)
        """
        weights_df = scores_df.apply(
            lambda row: self.compute_weights(row),
            axis=1
        )
        
        return weights_df
    
    def get_allocation_summary(self, weights: pd.Series) -> dict:
        """
        Get allocation summary statistics.
        
        Args:
            weights: pandas Series of weights
            
        Returns:
            Dictionary with allocation stats
        """
        return {
            'total_weight': float(weights.sum()),
            'max_weight': float(weights.max()),
            'min_weight': float(weights.min()),
            'num_positions': int((weights > 0.01).sum()),  # Count positions > 1%
            'concentration': float(weights.max()),  # Largest position
            'weights': weights.to_dict()
        }
