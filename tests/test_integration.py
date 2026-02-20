"""
Integration test - full system flow
"""

import pytest
from datetime import datetime
from src.core.models import AgentInput
from src.agents import RegimeAgent, VolatilityAgent, RiskAgent
from src.conditioning import RegimeConditioner
from src.synthesis import StrategySynthesizer
from src.decision import DecisionEngine
from src.messaging import TelegramPublisher


def test_full_flow_favorable_scenario():
    """Test complete flow with favorable market conditions"""
    
    # Prepare input
    input_data = AgentInput(
        regime_data={
            "trend_strength": 0.75,
            "volatility_percentile": 40,
            "volume_trend": "increasing"
        },
        volatility_data={
            "current_volatility": 12,
            "historical_average": 15,
            "volatility_of_volatility": 3,
            "volatility_trend": "stable"
        },
        risk_data={
            "correlation_risk": "low",
            "liquidity_score": 85,
            "tail_risk": 0.15,
            "structural_concerns": []
        },
        timestamp=datetime.utcnow()
    )
    
    # Run agents
    regime_agent = RegimeAgent()
    vol_agent = VolatilityAgent()
    risk_agent = RiskAgent()
    
    insights = [
        regime_agent.analyze(input_data),
        vol_agent.analyze(input_data),
        risk_agent.analyze(input_data)
    ]
    
    # Apply conditioning
    conditioner = RegimeConditioner()
    regime_insight = insights[0]
    conditioned = conditioner.condition(insights, regime_insight)
    
    # Synthesize
    synthesizer = StrategySynthesizer()
    assessment = synthesizer.synthesize(conditioned)
    
    # Should be favorable
    assert assessment.assessment_type.value in ["favorable", "neutral"]
    assert assessment.risk_veto is False
    
    # Make decision
    engine = DecisionEngine()
    proposal = engine.decide(assessment)
    
    # Should produce proposal
    assert proposal is not None
    
    # Publish
    publisher = TelegramPublisher()
    success = publisher.publish(proposal)
    
    assert success is True


def test_full_flow_risky_scenario():
    """Test complete flow with elevated risk conditions"""
    
    # Prepare input with high risk
    input_data = AgentInput(
        regime_data={
            "trend_strength": 0.4,
            "volatility_percentile": 80,
            "volume_trend": "decreasing"
        },
        volatility_data={
            "current_volatility": 28,
            "historical_average": 15,
            "volatility_of_volatility": 15,
            "volatility_trend": "increasing"
        },
        risk_data={
            "correlation_risk": "high",
            "liquidity_score": 35,
            "tail_risk": 0.75,
            "structural_concerns": ["Market stress", "Credit event"]
        },
        timestamp=datetime.utcnow()
    )
    
    # Run full flow
    regime_agent = RegimeAgent()
    vol_agent = VolatilityAgent()
    risk_agent = RiskAgent()
    
    insights = [
        regime_agent.analyze(input_data),
        vol_agent.analyze(input_data),
        risk_agent.analyze(input_data)
    ]
    
    conditioner = RegimeConditioner()
    conditioned = conditioner.condition(insights, insights[0])
    
    synthesizer = StrategySynthesizer()
    assessment = synthesizer.synthesize(conditioned)
    
    # Should detect risk
    assert assessment.assessment_type.value in ["risk_dominant", "high_uncertainty"]
    
    engine = DecisionEngine()
    proposal = engine.decide(assessment)
    
    # Should still produce proposal (conservative or reject)
    if proposal:
        # If proposal exists, should be conservative
        assert proposal.action.value in ["avoid_increasing_risk", "reduce_exposure_gradually", "no_action_recommended"]


def test_full_flow_low_confidence():
    """Test flow with low confidence (below threshold)"""
    
    # Prepare input that will yield low confidence
    input_data = AgentInput(
        regime_data={
            "trend_strength": 0.45,
            "volatility_percentile": 60,
            "volume_trend": "stable"
        },
        volatility_data={
            "current_volatility": 18,
            "historical_average": 17,
            "volatility_of_volatility": 8,
            "volatility_trend": "stable"
        },
        risk_data={
            "correlation_risk": "medium",
            "liquidity_score": 60,
            "tail_risk": 0.4,
            "structural_concerns": []
        },
        timestamp=datetime.utcnow()
    )
    
    # Run flow
    regime_agent = RegimeAgent()
    vol_agent = VolatilityAgent()
    risk_agent = RiskAgent()
    
    insights = [
        regime_agent.analyze(input_data),
        vol_agent.analyze(input_data),
        risk_agent.analyze(input_data)
    ]
    
    conditioner = RegimeConditioner()
    conditioned = conditioner.condition(insights, insights[0])
    
    synthesizer = StrategySynthesizer()
    assessment = synthesizer.synthesize(conditioned)
    
    engine = DecisionEngine()
    proposal = engine.decide(assessment)
    
    # Might reject due to low confidence
    # (depends on exact values, but test should not crash)
    publisher = TelegramPublisher()
    success = publisher.publish(proposal)
    
    assert success is True  # Publishing should work even if proposal is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
