"""
RegimeConditioner - Adjusts agent confidence based on regime context

Applies regime-specific attenuation to agent insights
"""

from typing import List
from dataclasses import replace
from src.core.models import AgentInsight


class RegimeConditioner:
    """
    Conditions agent insights based on market regime
    
    Rules:
    - High volatility regimes: reduce confidence across all agents
    - Transitional regimes: apply moderate uncertainty penalty
    - Stable regimes: minimal adjustment
    
    NEVER increases confidence, only reduces it
    """
    
    def __init__(self):
        self.name = "RegimeConditioner"
    
    def condition(self, insights: List[AgentInsight], regime_insight: AgentInsight) -> List[AgentInsight]:
        """
        Apply regime-based conditioning to insights
        
        Args:
            insights: List of AgentInsight from all agents
            regime_insight: The RegimeAgent's insight
            
        Returns:
            List of conditioned AgentInsight objects with adjusted confidence
        """
        # Extract regime from RegimeAgent's answer
        regime_answer = regime_insight.answer.lower()
        
        # Determine attenuation factor based on regime
        if "high volatility" in regime_answer or "unstable" in regime_answer:
            attenuation = 0.85  # Reduce confidence by 15%
            reason = "High volatility regime increases uncertainty"
        elif "transitional" in regime_answer or "neutral" in regime_answer:
            attenuation = 0.92  # Reduce confidence by 8%
            reason = "Transitional regime adds uncertainty"
        elif "strong trending" in regime_answer:
            attenuation = 0.97  # Minimal reduction (3%)
            reason = "Stable trending regime"
        else:
            attenuation = 0.95  # Default modest reduction
            reason = "Default regime conditioning"
        
        # Apply conditioning to all insights
        conditioned = []
        for insight in insights:
            # Skip the regime insight itself
            if insight.agent_name == "RegimeAgent":
                conditioned.append(insight)
                continue
            
            # Apply attenuation
            new_confidence = insight.confidence * attenuation
            
            # Update rationale
            updated_rationale = (
                f"{insight.rationale}\n"
                f"[Conditioned: confidence adjusted by {attenuation:.2%} due to {reason}]"
            )
            
            # Create updated insight
            conditioned_insight = replace(
                insight,
                confidence=new_confidence,
                rationale=updated_rationale
            )
            conditioned.append(conditioned_insight)
        
        return conditioned
