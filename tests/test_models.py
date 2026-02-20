"""
Test suite for Jarvis Financial Advisor core models
"""

import pytest
from datetime import datetime
from src.core.models import (
    AgentInput,
    AgentInsight,
    StrategyAssessment,
    TradingProposal,
    AdvisoryMessage,
    AssessmentType,
    ActionRecommendation
)


def test_agent_input_creation():
    """Test AgentInput instantiation"""
    input_data = AgentInput(
        regime_data={"trend": "up"},
        volatility_data={"vol": 15},
        risk_data={"risk": "low"},
        timestamp=datetime.utcnow()
    )
    assert input_data.regime_data == {"trend": "up"}
    assert input_data.volatility_data == {"vol": 15}
    assert input_data.risk_data == {"risk": "low"}


def test_agent_insight_confidence_validation():
    """Test AgentInsight validates confidence range"""
    # Valid confidence
    insight = AgentInsight(
        agent_name="TestAgent",
        question="Test question",
        answer="Test answer",
        confidence=0.75,
        rationale="Test rationale",
        invalidated_if="Never",
        risk_if_wrong="None",
        timestamp=datetime.utcnow()
    )
    assert insight.confidence == 0.75
    
    # Invalid confidence (too high)
    with pytest.raises(ValueError, match="Confidence must be between 0 and 1"):
        AgentInsight(
            agent_name="TestAgent",
            question="Test",
            answer="Test",
            confidence=1.5,
            rationale="Test",
            invalidated_if="Never",
            risk_if_wrong="None",
            timestamp=datetime.utcnow()
        )


def test_language_safety_validation():
    """Test that forbidden trading language is blocked"""
    
    # Should FAIL with forbidden term "buy"
    with pytest.raises(ValueError, match="Forbidden trading language detected"):
        TradingProposal(
            action=ActionRecommendation.MAINTAIN_EXPOSURE,
            decision_rationale="You should buy this asset now",  # FORBIDDEN
            final_confidence=0.70,
            constraints_applied=["test"],
            timestamp=datetime.utcnow()
        )
    
    # Should FAIL with forbidden term "sell"
    with pytest.raises(ValueError, match="Forbidden trading language detected"):
        TradingProposal(
            action=ActionRecommendation.REDUCE_EXPOSURE_GRADUALLY,
            decision_rationale="Time to sell and exit",  # FORBIDDEN
            final_confidence=0.60,
            constraints_applied=["test"],
            timestamp=datetime.utcnow()
        )
    
    # Should FAIL with forbidden term "target price"
    with pytest.raises(ValueError, match="Forbidden trading language detected"):
        AdvisoryMessage(
            summary="Market update",
            recommendation="Set target price at $50k",  # FORBIDDEN
            confidence_level=0.65,
            rationale="Analysis complete",
            constraints="None",
            timestamp=datetime.utcnow()
        )


def test_valid_trading_proposal():
    """Test that valid (non-trading language) proposal works"""
    proposal = TradingProposal(
        action=ActionRecommendation.MAINTAIN_EXPOSURE,
        decision_rationale="Assessment suggests maintaining current benchmark exposure",
        final_confidence=0.70,
        constraints_applied=["Confidence threshold", "Risk veto"],
        timestamp=datetime.utcnow()
    )
    assert proposal.action == ActionRecommendation.MAINTAIN_EXPOSURE
    assert proposal.final_confidence == 0.70


def test_strategy_assessment_types():
    """Test StrategyAssessment with different types"""
    assessment = StrategyAssessment(
        assessment_type=AssessmentType.FAVORABLE,
        aggregated_confidence=0.68,
        synthesis_reasoning="All agents agree",
        conflicting_views=[],
        risk_veto=False,
        timestamp=datetime.utcnow()
    )
    assert assessment.assessment_type == AssessmentType.FAVORABLE
    assert assessment.risk_veto is False


def test_advisory_message_formatting():
    """Test AdvisoryMessage Telegram formatting"""
    message = AdvisoryMessage(
        summary="Market conditions neutral",
        recommendation="Maintain benchmark exposure",
        confidence_level=0.62,
        rationale="No significant changes detected",
        constraints="Confidence threshold applied",
        timestamp=datetime.utcnow()
    )
    
    formatted = message.format_telegram()
    
    assert "Market conditions neutral" in formatted
    assert "Maintain benchmark exposure" in formatted
    assert "0.62" in formatted or "62%" in formatted


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
