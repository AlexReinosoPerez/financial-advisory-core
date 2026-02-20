"""
VolatilityAgent - Analyzes volatility conditions

Answers: "Is current volatility conducive to maintaining exposure?"
"""

from datetime import datetime
from src.core.models import AgentInput, AgentInsight


class VolatilityAgent:
    """
    Assesses volatility environment
    
    Question: "Is current volatility conducive to maintaining exposure?"
    
    Not responsible for:
    - Predicting volatility direction
    - Sizing positions
    - Timing entries/exits
    """
    
    QUESTION = "Is current volatility conducive to maintaining exposure?"
    
    def __init__(self):
        self.agent_name = "VolatilityAgent"
    
    def analyze(self, input_data: AgentInput) -> AgentInsight:
        """
        Analyze volatility conditions
        
        Args:
            input_data: AgentInput with volatility_data
            
        Returns:
            AgentInsight about volatility environment
        """
        vol_data = input_data.volatility_data
        
        # Extract volatility metrics
        current_vol = vol_data.get("current_volatility", 20)  # e.g., ATR or similar
        historical_avg = vol_data.get("historical_average", 15)
        vol_of_vol = vol_data.get("volatility_of_volatility", 5)
        trend = vol_data.get("volatility_trend", "stable")
        
        # Calculate relative volatility
        vol_ratio = current_vol / historical_avg if historical_avg > 0 else 1.0
        
        # Analyze volatility environment
        if vol_ratio < 0.8 and trend in ["stable", "decreasing"]:
            answer = "Yes, volatility is low and stable - favorable for exposure"
            confidence = 0.70
            rationale = (
                f"Current volatility {current_vol:.1f} is {((vol_ratio-1)*100):.0f}% "
                f"below historical average ({historical_avg:.1f}). "
                f"Trend is {trend}. Low volatility of volatility ({vol_of_vol:.1f}) "
                f"suggests stability."
            )
            invalidated_if = "Volatility spikes above 1.2x historical average"
            risk_if_wrong = "Unexpected volatility surge could impact positions"
            
        elif vol_ratio > 1.5 or vol_of_vol > 10:
            answer = "No, volatility is elevated or unstable - caution advised"
            confidence = 0.75
            rationale = (
                f"Current volatility {current_vol:.1f} is {((vol_ratio-1)*100):.0f}% "
                f"above historical average. Volatility of volatility at {vol_of_vol:.1f} "
                f"indicates unstable environment. Trend: {trend}."
            )
            invalidated_if = "Volatility returns below 1.1x historical average and stabilizes"
            risk_if_wrong = "Maintaining exposure in unstable conditions increases drawdown risk"
            
        else:
            answer = "Neutral, volatility is moderate - monitor closely"
            confidence = 0.60
            rationale = (
                f"Current volatility {current_vol:.1f} is near historical norms "
                f"({vol_ratio:.2f}x average). Trend: {trend}. "
                f"Vol of vol: {vol_of_vol:.1f}. Environment is transitional."
            )
            invalidated_if = "Volatility moves decisively above 1.5x or below 0.8x average"
            risk_if_wrong = "Medium - could miss early signs of regime shift"
        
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
