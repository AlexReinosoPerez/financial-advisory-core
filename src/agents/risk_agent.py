"""
RiskAgent - Identifies risk factors

Answers: "Are there elevated risk factors that should constrain actions?"
"""

from datetime import datetime
from src.core.models import AgentInput, AgentInsight


class RiskAgent:
    """
    Monitors risk environment
    
    Question: "Are there elevated risk factors that should constrain actions?"
    
    This agent has VETO power in the decision layer.
    
    Not responsible for:
    - Calculating position sizes
    - Setting stop losses
    - Timing exits
    """
    
    QUESTION = "Are there elevated risk factors that should constrain actions?"
    
    def __init__(self):
        self.agent_name = "RiskAgent"
    
    def analyze(self, input_data: AgentInput) -> AgentInsight:
        """
        Analyze risk environment
        
        Args:
            input_data: AgentInput with risk_data
            
        Returns:
            AgentInsight about risk factors
        """
        risk_data = input_data.risk_data
        
        # Extract risk indicators
        correlation_risk = risk_data.get("correlation_risk", "low")  # low/medium/high
        liquidity_score = risk_data.get("liquidity_score", 80)  # 0-100
        tail_risk_indicator = risk_data.get("tail_risk", 0.2)  # 0-1
        structural_concerns = risk_data.get("structural_concerns", [])
        vix_level = risk_data.get("vix_level")  # Phase 4: Real VIX data
        
        # Count elevated risk factors
        elevated_risks = []
        
        # Phase 4: VIX-based risk assessment (highest priority)
        if vix_level is not None:
            if vix_level > 35:
                elevated_risks.append(f"VIX at {vix_level:.2f} indicates systemic stress")
            elif vix_level > 25:
                elevated_risks.append(f"VIX at {vix_level:.2f} indicates elevated risk")
        
        if correlation_risk == "high":
            elevated_risks.append("High cross-asset correlation detected")
        
        if liquidity_score < 50:
            elevated_risks.append(f"Low liquidity (score: {liquidity_score}/100)")
        
        if tail_risk_indicator > 0.5:
            elevated_risks.append(f"Elevated tail risk (indicator: {tail_risk_indicator:.2f})")
        
        if structural_concerns:
            elevated_risks.extend(structural_concerns)
        
        # Assess overall risk
        if len(elevated_risks) >= 3:
            answer = "Yes, multiple elevated risk factors present - constrain actions"
            confidence = 0.80
            rationale = (
                f"Detected {len(elevated_risks)} elevated risk factors: "
                f"{', '.join(elevated_risks[:3])}. "
                f"Risk environment is unfavorable."
            )
            invalidated_if = "At least 2 risk factors normalize"
            risk_if_wrong = "HIGH - ignoring risk signals can lead to significant losses"
            
        elif len(elevated_risks) == 2:
            answer = "Caution advised, some risk factors elevated"
            confidence = 0.70
            rationale = (
                f"Detected {len(elevated_risks)} risk factors: "
                f"{', '.join(elevated_risks)}. "
                f"Not critical but warrants caution."
            )
            invalidated_if = "Risk factors either increase to 3+ or decrease to 0"
            risk_if_wrong = "Medium - could miss early warning of deteriorating conditions"
            
        elif len(elevated_risks) == 1:
            answer = "Minor risk factor present, monitor"
            confidence = 0.60
            rationale = (
                f"Single risk factor: {elevated_risks[0]}. "
                f"Overall risk environment appears acceptable. "
                f"Liquidity: {liquidity_score}/100, Correlation: {correlation_risk}."
            )
            invalidated_if = "Additional risk factors emerge or single factor worsens"
            risk_if_wrong = "Low - single factor unlikely to cause major issues"
            
        else:
            answer = "No, risk environment appears favorable"
            confidence = 0.65
            vix_msg = f"VIX: {vix_level:.2f}, " if vix_level is not None else ""
            rationale = (
                f"No significant risk factors detected. "
                f"{vix_msg}"
                f"Liquidity score: {liquidity_score}/100, "
                f"Correlation: {correlation_risk}, "
                f"Tail risk: {tail_risk_indicator:.2f}."
            )
            invalidated_if = "Any risk indicator deteriorates significantly"
            risk_if_wrong = "Low-Medium - risk factors can emerge quickly"
        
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
