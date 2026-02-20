"""
Test suite for synthesis and decision layers
"""

import pytest
from datetime import datetime
from src.core.models import AgentInsight, AssessmentType, ActionRecommendation
from src.synthesis import StrategySynthesizer
from src.decision import DecisionEngine


def create_mock_insight(agent_name: str, answer: str, confidence: float) -> AgentInsight:
    """Helper to create mock insights"""
    return AgentInsight(
        agent_name=agent_name,
        question=f"Question from {agent_name}",
        answer=answer,
        confidence=confidence,
        rationale="Test rationale",
        invalidated_if="Test condition",
        risk_if_wrong="Test risk",
        timestamp=datetime.utcnow()
    )


def test_synthesis_favorable_conditions():
    """Test synthesis with favorable conditions"""
    synthesizer = StrategySynthesizer()
    
    insights = [
        create_mock_insight("RegimeAgent", "Strong trending regime", 0.75),
        create_mock_insight("VolatilityAgent", "Yes, low and stable - favorable", 0.70),
        create_mock_insight("RiskAgent", "No, risk environment appears favorable", 0.65)
    ]
    
    assessment = synthesizer.synthesize(insights)
    
    assert assessment.assessment_type == AssessmentType.FAVORABLE
    assert assessment.aggregated_confidence > 0.5
    assert assessment.risk_veto is False


def test_synthesis_with_conflicts():
    """Test synthesis detects conflicts"""
    synthesizer = StrategySynthesizer()
    
    insights = [
        create_mock_insight("RegimeAgent", "Strong trending regime", 0.80),
        create_mock_insight("VolatilityAgent", "No, volatility is elevated", 0.40),
        create_mock_insight("RiskAgent", "Yes, multiple elevated risk factors", 0.75)
    ]
    
    assessment = synthesizer.synthesize(insights)
    
    # Should detect conflicts
    assert len(assessment.conflicting_views) > 0
    # Confidence should be penalized
    assert assessment.aggregated_confidence < 0.75


def test_synthesis_risk_veto():
    """Test synthesis activates risk veto"""
    synthesizer = StrategySynthesizer()
    
    insights = [
        create_mock_insight("RegimeAgent", "Neutral regime", 0.60),
        create_mock_insight("VolatilityAgent", "Neutral volatility", 0.60),
        create_mock_insight("RiskAgent", "Yes, multiple elevated risk factors present - constrain actions", 0.80)
    ]
    
    assessment = synthesizer.synthesize(insights)
    
    assert assessment.risk_veto is True
    assert assessment.assessment_type == AssessmentType.RISK_DOMINANT


def test_synthesis_confidence_never_increases():
    """Test that synthesis never increases confidence"""
    synthesizer = StrategySynthesizer()
    
    insights = [
        create_mock_insight("RegimeAgent", "Test", 0.60),
        create_mock_insight("VolatilityAgent", "Test", 0.65),
        create_mock_insight("RiskAgent", "Test", 0.70)
    ]
    
    assessment = synthesizer.synthesize(insights)
    
    # Aggregated confidence should not exceed minimum agent confidence
    assert assessment.aggregated_confidence <= 0.60


def test_decision_engine_threshold():
    """Test decision engine enforces confidence threshold"""
    from src.core.models import StrategyAssessment
    
    engine = DecisionEngine()
    
    # Below threshold
    low_confidence_assessment = StrategyAssessment(
        assessment_type=AssessmentType.NEUTRAL,
        aggregated_confidence=0.50,  # Below 0.55 threshold
        synthesis_reasoning="Low confidence",
        conflicting_views=[],
        risk_veto=False,
        timestamp=datetime.utcnow()
    )
    
    proposal = engine.decide(low_confidence_assessment)
    assert proposal is None  # Should reject
    
    # Above threshold
    high_confidence_assessment = StrategyAssessment(
        assessment_type=AssessmentType.FAVORABLE,
        aggregated_confidence=0.70,  # Above 0.55 threshold
        synthesis_reasoning="High confidence",
        conflicting_views=[],
        risk_veto=False,
        timestamp=datetime.utcnow()
    )
    
    proposal = engine.decide(high_confidence_assessment)
    assert proposal is not None
    assert proposal.action == ActionRecommendation.MAINTAIN_EXPOSURE


def test_decision_engine_risk_veto():
    """Test decision engine respects risk veto"""
    from src.core.models import StrategyAssessment
    
    engine = DecisionEngine()
    
    assessment_with_veto = StrategyAssessment(
        assessment_type=AssessmentType.FAVORABLE,
        aggregated_confidence=0.70,
        synthesis_reasoning="Otherwise favorable",
        conflicting_views=[],
        risk_veto=True,  # Risk veto active
        timestamp=datetime.utcnow()
    )
    
    proposal = engine.decide(assessment_with_veto)
    
    assert proposal is not None
    assert proposal.action == ActionRecommendation.AVOID_INCREASING_RISK


def test_decision_engine_high_uncertainty():
    """Test decision engine handles high uncertainty"""
    from src.core.models import StrategyAssessment
    
    engine = DecisionEngine()
    
    uncertain_assessment = StrategyAssessment(
        assessment_type=AssessmentType.HIGH_UNCERTAINTY,
        aggregated_confidence=0.60,
        synthesis_reasoning="High conflicts",
        conflicting_views=["Conflict 1", "Conflict 2"],
        risk_veto=False,
        timestamp=datetime.utcnow()
    )
    
    proposal = engine.decide(uncertain_assessment)
    
    assert proposal is not None
    assert proposal.action == ActionRecommendation.NO_ACTION_RECOMMENDED


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
