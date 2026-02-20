"""
Continuous Exposure Model

Maps composite score to continuous exposure level.

Exposure range: [0.4, 1.15]
- 0.4 = maximum defensive (score = 0.0)
- 1.0 = neutral (score ≈ 0.6)
- 1.15 = maximum bullish (score = 1.0)
"""


class ContinuousExposureModel:
    """
    Maps composite score [0, 1] to exposure [0.4, 1.15].
    
    Linear mapping with adjustable parameters.
    """
    
    def __init__(self):
        self.min_exposure = 0.4   # Maximum defensive
        self.max_exposure = 1.15  # Maximum bullish
        self.neutral_score = 0.6  # Score for 1.0 exposure
    
    def calculate_exposure(self, composite_score: float) -> float:
        """
        Calculate continuous exposure from composite score.
        
        Uses piecewise linear mapping:
        - score [0.0, 0.6]: exposure [0.4, 1.0]
        - score [0.6, 1.0]: exposure [1.0, 1.15]
        
        Args:
            composite_score: Score between 0 and 1
            
        Returns:
            Exposure between 0.4 and 1.15
        """
        # Clamp score to [0, 1]
        score = max(0.0, min(1.0, composite_score))
        
        if score <= self.neutral_score:
            # Defensive to neutral: [0.4, 1.0]
            # Linear interpolation
            exposure = self.min_exposure + (1.0 - self.min_exposure) * (score / self.neutral_score)
        else:
            # Neutral to bullish: [1.0, 1.15]
            # Linear interpolation
            remaining_score = score - self.neutral_score
            remaining_range = 1.0 - self.neutral_score
            exposure = 1.0 + (self.max_exposure - 1.0) * (remaining_score / remaining_range)
        
        # Clamp to valid range for safety
        exposure = max(self.min_exposure, min(self.max_exposure, exposure))
        
        return exposure
    
    def get_exposure_stats(self, exposures: list) -> dict:
        """
        Calculate exposure statistics.
        
        Args:
            exposures: List of exposure values
            
        Returns:
            Dictionary with stats
        """
        import numpy as np
        
        exposures_array = np.array(exposures)
        
        return {
            'mean': float(np.mean(exposures_array)),
            'std': float(np.std(exposures_array)),
            'min': float(np.min(exposures_array)),
            'max': float(np.max(exposures_array)),
            'median': float(np.median(exposures_array))
        }
