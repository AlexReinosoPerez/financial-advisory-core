"""
StrategySynthesizer - Combines agent insights into strategic assessment

Handles conflict detection and confidence aggregation
"""

from typing import List, Dict
from datetime import datetime
from src.core.models import AgentInsight, StrategyAssessment, AssessmentType


class StrategySynthesizer:
    """
    Synthesizes multiple agent insights into unified strategic assessment
    
    Rules:
    - Detects conflicts between agents
    - NEVER increases confidence (uses minimum or weighted average)
    - Maps to AssessmentType based on agent consensus
    - Explains reasoning transparently
    """
    
    def __init__(self):
        self.name = "StrategySynthesizer"
    
    def synthesize(self, conditioned_insights: List[AgentInsight]) -> StrategyAssessment:
        """
        Synthesize conditioned insights into strategic assessment
        
        Args:
            conditioned_insights: List of conditioned AgentInsight
            
        Returns:
            StrategyAssessment with aggregated view
        """
        # Extract insights by agent
        insights_by_agent = {ins.agent_name: ins for ins in conditioned_insights}
        
        regime_insight = insights_by_agent.get("RegimeAgent")
        volatility_insight = insights_by_agent.get("VolatilityAgent")
        risk_insight = insights_by_agent.get("RiskAgent")
        
        # Detect conflicts
        conflicts = self._detect_conflicts(regime_insight, volatility_insight, risk_insight)
        
        # Determine assessment type
        assessment_type = self._determine_assessment_type(
            regime_insight, volatility_insight, risk_insight, conflicts
        )
        
        # Aggregate confidence (conservative approach)
        aggregated_confidence = self._aggregate_confidence(conditioned_insights, conflicts)
        
        # Build dominant themes
        dominant_themes = self._extract_dominant_themes(
            regime_insight, volatility_insight, risk_insight
        )
        
        # Extract risk warnings
        risk_warnings = self._extract_risk_warnings(risk_insight)
        
        # Determine benchmark alignment
        # Only deviate from benchmark during systemic stress (risk_dominant)
        if assessment_type == AssessmentType.RISK_DOMINANT:
            benchmark_alignment = "deviating"
        else:
            # Default: aligned with benchmark
            benchmark_alignment = "aligned"
        
        return StrategyAssessment(
            assessment_type=assessment_type,
            confidence=aggregated_confidence,
            dominant_themes=dominant_themes,
            conflicts_detected=conflicts,
            risk_warnings=risk_warnings,
            benchmark_alignment=benchmark_alignment,
            timestamp=datetime.utcnow()
        )
    
    def _detect_conflicts(
        self,
        regime: AgentInsight,
        volatility: AgentInsight,
        risk: AgentInsight
    ) -> List[str]:
        """Detect logical conflicts between agents"""
        conflicts = []
        
        # Example: Regime says "strong trend" but volatility says "unstable"
        if regime and volatility:
            regime_answer = regime.answer.lower()
            vol_answer = volatility.answer.lower()
            
            if "strong trending" in regime_answer and "elevated" in vol_answer:
                conflicts.append(
                    "Regime suggests trend but volatility is elevated - conflicting signals"
                )
            elif "range-bound" in regime_answer and "low" in vol_answer and "stable" in vol_answer:
                # This is actually consistent, not a conflict
                pass
        
        # Example: Positive regime/volatility but high risk
        if regime and risk:
            regime_answer = regime.answer.lower()
            risk_answer = risk.answer.lower()
            
            if "favorable" in regime_answer and "multiple elevated risk" in risk_answer:
                conflicts.append(
                    "Regime appears favorable but risk factors are elevated"
                )
        
        # Confidence disagreement (large spread indicates uncertainty)
        confidences = [
            ins.confidence for ins in [regime, volatility, risk] if ins
        ]
        if confidences:
            conf_range = max(confidences) - min(confidences)
            if conf_range > 0.25:
                conflicts.append(
                    f"Large confidence spread ({conf_range:.2f}) across agents indicates disagreement"
                )
        
        return conflicts
    
    def _determine_assessment_type(
        self,
        regime: AgentInsight,
        volatility: AgentInsight,
        risk: AgentInsight,
        conflicts: List[str]
    ) -> AssessmentType:
        """Map agent insights to AssessmentType"""
        
        # HIGH_UNCERTAINTY if significant conflicts
        if len(conflicts) >= 2:
            return AssessmentType.HIGH_UNCERTAINTY
        
        # RISK_DOMINANT if risk agent flags concerns
        if risk:
            risk_answer = risk.answer.lower()
            if "multiple elevated risk" in risk_answer or "constrain actions" in risk_answer:
                return AssessmentType.RISK_DOMINANT
        
        # CONFLICTED if 1 conflict exists
        if len(conflicts) == 1:
           return AssessmentType.CONFLICTED
        
        # FAVORABLE if regime positive, volatility acceptable, risk minimal
        if regime and volatility:
            regime_answer = regime.answer.lower()
            vol_answer = volatility.answer.lower()
            
            regime_positive = "strong trending" in regime_answer
            vol_favorable = "low and stable" in vol_answer or "favorable" in vol_answer
            risk_low = risk and "no" in risk.answer.lower() and "favorable" in risk.answer.lower()
            
            if regime_positive and vol_favorable and risk_low:
                return AssessmentType.FAVORABLE
        
        # Default to NEUTRAL
        return AssessmentType.NEUTRAL
    
    def _aggregate_confidence(self, insights: List[AgentInsight], conflicts: List[str]) -> float:
        """
        Aggregate confidence from multiple agents
        
        NEVER increases confidence - uses conservative approach
        """
        if not insights:
            return 0.0
        
        confidences = [ins.confidence for ins in insights]
        
        # Base aggregation: weighted average (slightly conservative)
        base_confidence = sum(confidences) / len(confidences) * 0.95
        
        # Apply conflict penalty
        conflict_penalty = len(conflicts) * 0.08  # 8% per conflict
        
        aggregated = max(0.0, base_confidence - conflict_penalty)
        
        return min(aggregated, min(confidences))  # Cannot exceed lowest agent confidence
    
    def _extract_dominant_themes(
        self,
        regime: AgentInsight,
        volatility: AgentInsight,
        risk: AgentInsight
    ) -> List[str]:
        """Extract key themes from agent insights"""
        themes = []
        
        if regime:
            themes.append(f"Regime: {regime.answer}")
        
        if volatility:
            themes.append(f"Volatility: {volatility.answer}")
        
        if risk:
            themes.append(f"Risk: {risk.answer}")
        
        return themes
    
    def _extract_risk_warnings(self, risk_insight: AgentInsight) -> List[str]:
        """Extract risk warnings from risk agent"""
        warnings = []
        
        if not risk_insight:
            return warnings
        
        risk_answer = risk_insight.answer.lower()
        
        if "multiple elevated risk" in risk_answer or "constrain actions" in risk_answer:
            warnings.append("Multiple elevated risk factors detected")
        elif "caution" in risk_answer:
            warnings.append("Some risk factors warrant caution")
        
        return warnings
