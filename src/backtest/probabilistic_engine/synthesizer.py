"""
Signal Synthesizer

Combines multiple agent scores into a single composite score.
"""

from typing import Dict


class SignalSynthesizer:
    """
    Combines agent scores using weighted average.
    
    Weights are fixed (no optimization):
    - Trend: 40% (most important for regime)
    - Momentum: 35% (validates trend)
    - Volatility: 25% (risk adjustment)
    """
    
    def __init__(self):
        self.weights = {
            'trend': 0.40,
            'momentum': 0.35,
            'volatility': 0.25
        }
    
    def synthesize(self, agent_scores: Dict[str, float]) -> float:
        """
        Combine agent scores into single composite score.
        
        Args:
            agent_scores: Dictionary with keys 'trend', 'momentum', 'volatility'
            
        Returns:
            Composite score between 0 and 1
        """
        composite = 0.0
        
        for agent, weight in self.weights.items():
            if agent in agent_scores:
                composite += weight * agent_scores[agent]
        
        # Clamp to [0, 1] for safety
        composite = max(0.0, min(1.0, composite))
        
        return composite
