"""
RegimeAgent - Analyzes market regime

Answers: "What is the current market regime?"
"""

from datetime import datetime
from typing import Protocol
from src.core.models import AgentInput, AgentInsight


class Agent(Protocol):
    """Agent interface - all agents must implement analyze()"""
    def analyze(self, input_data: AgentInput) -> AgentInsight:
        ...


class RegimeAgent:
    """
    Identifies current market regime
    
    Question: "What is the current market regime?"
    
    Not responsible for:
    - Predicting future moves
    - Generating signals
    - Recommending actions
    """
    
    QUESTION = "What is the current market regime?"
    
    def __init__(self):
        self.agent_name = "RegimeAgent"
    
    def analyze(self, input_data: AgentInput) -> AgentInsight:
        """
        Analyze market regime
        
        Args:
            input_data: AgentInput with regime_data
            
        Returns:
            AgentInsight with regime classification
        """
        regime_data = input_data.regime_data
        
        # Extract regime indicators
        trend_strength = regime_data.get("trend_strength", 0.5)
        volatility_percentile = regime_data.get("volatility_percentile", 50)
        volume_trend = regime_data.get("volume_trend", "stable")
        
        # Simple regime classification logic
        if trend_strength > 0.7 and volume_trend == "increasing":
            answer = "Strong trending regime with confirmation"
            confidence = 0.75
            rationale = (
                f"Trend strength at {trend_strength:.2f} (>0.7) with "
                f"increasing volume suggests established trend. "
                f"Volatility at {volatility_percentile}th percentile."
            )
            invalidated_if = "Trend strength drops below 0.5 or volume reverses"
            risk_if_wrong = "Assuming trend continuation when regime is actually transitioning"
            
        elif trend_strength < 0.3 and volatility_percentile > 70:
            answer = "High volatility range-bound regime"
            confidence = 0.65
            rationale = (
                f"Weak trend strength ({trend_strength:.2f}) combined with "
                f"elevated volatility ({volatility_percentile}th percentile) "
                f"indicates choppy, range-bound conditions."
            )
            invalidated_if = "Clear directional breakout occurs"
            risk_if_wrong = "Treating as range when breakout is forming"
            
        else:
            answer = "Transitional or neutral regime"
            confidence = 0.60
            rationale = (
                f"Mixed signals: trend strength {trend_strength:.2f}, "
                f"volatility {volatility_percentile}th percentile, "
                f"volume {volume_trend}. Regime not clearly defined."
            )
            invalidated_if = "Clear trend or volatility pattern emerges"
            risk_if_wrong = "Low - neutral stance is typically safe in unclear regimes"
        
        return AgentInsight(
            agent_name=self.agent_name,
            question=self.QUESTION,
            answer=answer,
            confidence=confidence,
            rationale=rationale,
            invalidated_if=invalidated_if,
            risk_if_wrong=risk_if_wrong,
            timestamp=datetime.utcnow()
        )
