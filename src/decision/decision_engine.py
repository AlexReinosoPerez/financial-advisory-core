"""
DecisionEngine - Converts strategic assessment into trading proposal

PHASE 2 - BENCHMARK ANCHORED DECISION LOGIC
"""

from typing import Optional
from datetime import datetime
from src.core.models import (
    StrategyAssessment,
    TradingProposal,
    ActionRecommendation,
    AssessmentType
)


class DecisionEngine:
    """
    Converts StrategyAssessment into TradingProposal
    
    PHASE 2 - BENCHMARK ANCHORED:
    - Default state: Silent maintain (return None)
    - Proposal ONLY during systemic stress (RISK_DOMINANT)
    - Confidence threshold: 0.55
    - Never suggest increase above benchmark
    - Never suggest full exit unless extreme conditions
    
    Conservative by design. Benchmark-anchored by mandate.
    """
    
    CONFIDENCE_THRESHOLD = 0.55
    
    def __init__(self):
        self.name = "DecisionEngine"
    
    def decide(self, assessment: StrategyAssessment) -> Optional[TradingProposal]:
        """
        Generate trading proposal from strategic assessment
        
        PHASE 2 LOGIC:
        - Return None (silent maintain) unless systemic stress detected
        - Only RISK_DOMINANT assessment triggers proposal
        - All other states = silent benchmark tracking
        
        Args:
            assessment: StrategyAssessment from synthesis layer
            
        Returns:
            TradingProposal or None (None = silent maintain benchmark)
        """
        # Check confidence threshold
        if assessment.confidence < self.CONFIDENCE_THRESHOLD:
            # Too uncertain - silent maintain
            return None
        
        # ONLY issue proposal during systemic stress (RISK_DOMINANT)
        if assessment.assessment_type == AssessmentType.RISK_DOMINANT:
            # Systemic stress detected - recommend risk reduction
            return self._generate_risk_reduction_proposal(assessment)
        
        # All other cases: silent maintain (return None)
        # This includes: FAVORABLE, NEUTRAL, HIGH_UNCERTAINTY, CONFLICTED
        # Default behavior = maintain benchmark exposure
        return None
    
    def _generate_risk_reduction_proposal(
        self,
        assessment: StrategyAssessment
    ) -> TradingProposal:
        """
        Generate risk reduction proposal during systemic stress
        
        Only called when assessment_type == RISK_DOMINANT
        Uses abstract language - no specific levels or timing
        """
        # Primary rationale
        primary_rationale = (
            "Systemic stress conditions detected. "
            "Recommend reducing exposure relative to benchmark allocation. "
            "This is a defensive posture adjustment, not a trading signal."
        )
        
        # Supporting evidence from assessment
        supporting_evidence = []
        supporting_evidence.extend(assessment.dominant_themes)
        
        if assessment.risk_warnings:
            supporting_evidence.append(
                f"Risk factors: {', '.join(assessment.risk_warnings)}"
            )
        
        # Constraints - what NOT to do
        constraints = [
            "Do not increase exposure above benchmark allocation",
            "Do not abandon positions entirely unless risk escalates further",
            "Maintain core portfolio structure",
            "Adjust exposure gradually if implementing changes",
            "Monitor risk conditions continuously"
        ]
        
        # Validity conditions
        validity_conditions = (
            "Valid while risk-dominant conditions persist. "
            "Reassess when risk factors normalize or if conflicts emerge among agents."
        )
        
        return TradingProposal(
            recommendation=ActionRecommendation.REDUCE_EXPOSURE_GRADUALLY,
            confidence=assessment.confidence,
            primary_rationale=primary_rationale,
            supporting_evidence=supporting_evidence,
            constraints=constraints,
            validity_conditions=validity_conditions,
            timestamp=datetime.utcnow()
        )
