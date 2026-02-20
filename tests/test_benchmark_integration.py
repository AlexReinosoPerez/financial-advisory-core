"""
Test suite for Phase 2: Benchmark Integration

Tests the following:
- Benchmark model creation and validation
- Default benchmark alignment (silent maintain)
- Risk-dominant deviation logic
- No increase above benchmark constraint
"""

import pytest
from datetime import datetime
from src.core.models import (
    Benchmark,
    AgentInput,
    AgentInsight,
    StrategyAssessment,
    TradingProposal,
    AdvisoryMessage,
    AssessmentType,
    ActionRecommendation
)
from src.synthesis import StrategySynthesizer
from src.decision import DecisionEngine


def test_benchmark_creation():
    """Test Benchmark model creation and validation"""
    # Valid benchmark
    benchmark = Benchmark(
        name="60/40 Portfolio",
        description="60% equities, 40% bonds",
        default_exposure=1.0
    )
    assert benchmark.name == "60/40 Portfolio"
    assert benchmark.default_exposure == 1.0
    
    # Invalid exposure (too high)
    with pytest.raises(ValueError, match="default_exposure must be between 0 and 1"):
        Benchmark(
            name="Invalid",
            description="Test",
            default_exposure=1.5
        )
    
    # Invalid exposure (negative)
    with pytest.raises(ValueError, match="default_exposure must be between 0 and 1"):
        Benchmark(
            name="Invalid",
            description="Test",
            default_exposure=-0.1
        )


def test_agent_input_requires_benchmark():
    """Test AgentInput requires Benchmark"""
    benchmark = Benchmark(
        name="S&P 500",
        description="US Large Cap Equities",
        default_exposure=1.0
    )
    
    # Should work with benchmark
    input_data = AgentInput(
        timestamp=datetime.utcnow(),
        regime_data={},
        volatility_data={},
        risk_data={},
        benchmark=benchmark
    )
    assert input_data.benchmark.name == "S&P 500"
    
    # Should fail without benchmark
    with pytest.raises(TypeError):
        AgentInput(
            timestamp=datetime.utcnow(),
            regime_data={},
            volatility_data={},
            risk_data={}
        )


def test_strategy_assessment_benchmark_alignment_validation():
    """Test StrategyAssessment validates benchmark_alignment values"""
    # Valid values
    for alignment in ["aligned", "deviating", "unknown"]:
        assessment = StrategyAssessment(
            assessment_type=AssessmentType.NEUTRAL,
            confidence=0.60,
            dominant_themes=[],
            conflicts_detected=[],
            risk_warnings=[],
            benchmark_alignment=alignment,
            timestamp=datetime.utcnow()
        )
        assert assessment.benchmark_alignment == alignment
    
    # Invalid value
    with pytest.raises(ValueError, match="benchmark_alignment must be"):
        StrategyAssessment(
            assessment_type=AssessmentType.NEUTRAL,
            confidence=0.60,
            dominant_themes=[],
            conflicts_detected=[],
            risk_warnings=[],
            benchmark_alignment="invalid",
            timestamp=datetime.utcnow()
        )


def test_default_alignment():
    """Test that non-risk-dominant assessments default to aligned"""
    # Create a neutral assessment
    assessment = StrategyAssessment(
        assessment_type=AssessmentType.NEUTRAL,
        confidence=0.60,
        dominant_themes=["Theme 1"],
        conflicts_detected=[],
        risk_warnings=[],
        benchmark_alignment="aligned",
        timestamp=datetime.utcnow()
    )
    
    # Decision engine should return None (silent maintain)
    engine = DecisionEngine()
    proposal = engine.decide(assessment)
    
    assert proposal is None  # Silent maintain for non-risk-dominant


def test_risk_deviation_only():
    """Test that only RISK_DOMINANT generates proposals"""
    engine = DecisionEngine()
    
    # Test all non-risk-dominant assessment types
    for assessment_type in [AssessmentType.FAVORABLE, AssessmentType.NEUTRAL, 
                           AssessmentType.HIGH_UNCERTAINTY, AssessmentType.CONFLICTED]:
        assessment = StrategyAssessment(
            assessment_type=assessment_type,
            confidence=0.70,  # Above threshold
            dominant_themes=["Test"],
            conflicts_detected=[],
            risk_warnings=[],
            benchmark_alignment="aligned",
            timestamp=datetime.utcnow()
        )
        
        proposal = engine.decide(assessment)
        assert proposal is None, f"{assessment_type.value} should return None (silent maintain)"
    
    # Only RISK_DOMINANT should generate proposal
    risk_assessment = StrategyAssessment(
        assessment_type=AssessmentType.RISK_DOMINANT,
        confidence=0.70,
        dominant_themes=["Systemic stress detected"],
        conflicts_detected=[],
        risk_warnings=["Multiple risk factors"],
        benchmark_alignment="deviating",
        timestamp=datetime.utcnow()
    )
    
    proposal = engine.decide(risk_assessment)
    assert proposal is not None, "RISK_DOMINANT should generate proposal"
    assert proposal.recommendation == ActionRecommendation.REDUCE_EXPOSURE_GRADUALLY


def test_no_increase_above_benchmark():
    """Test that proposals never suggest increasing above benchmark"""
    engine = DecisionEngine()
    
    # Even with favorable assessment, should return None (not increase)
    favorable_assessment = StrategyAssessment(
        assessment_type=AssessmentType.FAVORABLE,
        confidence=0.80,
        dominant_themes=["Strong conditions"],
        conflicts_detected=[],
        risk_warnings=[],
        benchmark_alignment="aligned",
        timestamp=datetime.utcnow()
    )
    
    proposal = engine.decide(favorable_assessment)
    assert proposal is None, "Even favorable should return None (no increase above benchmark)"


def test_confidence_threshold_enforcement():
    """Test that confidence threshold (0.55) is enforced"""
    engine = DecisionEngine()
    
    # Below threshold - should return None even for RISK_DOMINANT
    low_confidence = StrategyAssessment(
        assessment_type=AssessmentType.RISK_DOMINANT,
        confidence=0.50,  # Below 0.55
        dominant_themes=["Risk detected"],
        conflicts_detected=[],
        risk_warnings=["High risk"],
        benchmark_alignment="deviating",
        timestamp=datetime.utcnow()
    )
    
    proposal = engine.decide(low_confidence)
    assert proposal is None, "Below confidence threshold should return None"
    
    # Above threshold - should generate proposal for RISK_DOMINANT
    high_confidence = StrategyAssessment(
        assessment_type=AssessmentType.RISK_DOMINANT,
        confidence=0.60,  # Above 0.55
        dominant_themes=["Risk detected"],
        conflicts_detected=[],
        risk_warnings=["High risk"],
        benchmark_alignment="deviating",
        timestamp=datetime.utcnow()
    )
    
    proposal = engine.decide(high_confidence)
    assert proposal is not None, "Above threshold should generate proposal for RISK_DOMINANT"


def test_advisory_message_includes_benchmark():
    """Test that AdvisoryMessage includes benchmark information"""
    message = AdvisoryMessage(
        title="Test Advisory",
        summary="Test summary",
        assessment_type="Test",
        confidence_level="Medium",
        key_insights=["Insight 1"],
        recommendation="Test recommendation",
        benchmark_name="60/40 Portfolio",
        benchmark_stance="Aligned with benchmark",
        risk_note=None,
        timestamp=datetime.utcnow()
    )
    
    assert message.benchmark_name == "60/40 Portfolio"
    assert message.benchmark_stance == "Aligned with benchmark"
    
    # Check format_telegram includes benchmark
    telegram_text = message.format_telegram()
    assert "60/40 Portfolio" in telegram_text
    assert "Aligned with benchmark" in telegram_text or "Default reference" in telegram_text


def test_language_safety_still_enforced():
    """Test that language safety validation still blocks forbidden terms"""
    # Should fail with forbidden term in benchmark_name (edge case)
    with pytest.raises(ValueError, match="Forbidden trading language"):
        AdvisoryMessage(
            title="Advisory",
            summary="Summary",
            assessment_type="Test",
            confidence_level="High",
            key_insights=["Test"],
            recommendation="Test recommendation",
            benchmark_name="Buy the dip portfolio",  # FORBIDDEN
            benchmark_stance="Aligned",
            risk_note=None,
            timestamp=datetime.utcnow()
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
