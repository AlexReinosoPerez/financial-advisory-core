"""
Test suite for agent implementations
"""

import pytest
from datetime import datetime
from src.core.models import AgentInput
from src.agents import RegimeAgent, VolatilityAgent, RiskAgent


def test_regime_agent_trending():
    """Test RegimeAgent with trending regime"""
    agent = RegimeAgent()
    
    input_data = AgentInput(
        regime_data={
            "trend_strength": 0.8,
            "volatility_percentile": 45,
            "volume_trend": "increasing"
        },
        volatility_data={},
        risk_data={},
        timestamp=datetime.utcnow()
    )
    
    insight = agent.analyze(input_data)
    
    assert insight.agent_name == "RegimeAgent"
    assert "trending" in insight.answer.lower()
    assert insight.confidence > 0.6
    assert len(insight.rationale) > 10


def test_regime_agent_rangebound():
    """Test RegimeAgent with range-bound regime"""
    agent = RegimeAgent()
    
    input_data = AgentInput(
        regime_data={
            "trend_strength": 0.2,
            "volatility_percentile": 75,
            "volume_trend": "stable"
        },
        volatility_data={},
        risk_data={},
        timestamp=datetime.utcnow()
    )
    
    insight = agent.analyze(input_data)
    
    assert "range" in insight.answer.lower() or "volatility" in insight.answer.lower()
    assert insight.confidence > 0.5


def test_volatility_agent_low_vol():
    """Test VolatilityAgent with low volatility"""
    agent = VolatilityAgent()
    
    input_data = AgentInput(
        regime_data={},
        volatility_data={
            "current_volatility": 10,
            "historical_average": 15,
            "volatility_of_volatility": 3,
            "volatility_trend": "stable"
        },
        risk_data={},
        timestamp=datetime.utcnow()
    )
    
    insight = agent.analyze(input_data)
    
    assert insight.agent_name == "VolatilityAgent"
    assert "yes" in insight.answer.lower() or "favorable" in insight.answer.lower()
    assert insight.confidence > 0.6


def test_volatility_agent_high_vol():
    """Test VolatilityAgent with high volatility"""
    agent = VolatilityAgent()
    
    input_data = AgentInput(
        regime_data={},
        volatility_data={
            "current_volatility": 30,
            "historical_average": 15,
            "volatility_of_volatility": 12,
            "volatility_trend": "increasing"
        },
        risk_data={},
        timestamp=datetime.utcnow()
    )
    
    insight = agent.analyze(input_data)
    
    assert "no" in insight.answer.lower() or "elevated" in insight.answer.lower()
    assert insight.confidence > 0.5


def test_risk_agent_no_risk():
    """Test RiskAgent with no elevated risks"""
    agent = RiskAgent()
    
    input_data = AgentInput(
        regime_data={},
        volatility_data={},
        risk_data={
            "correlation_risk": "low",
            "liquidity_score": 85,
            "tail_risk": 0.1,
            "structural_concerns": []
        },
        timestamp=datetime.utcnow()
    )
    
    insight = agent.analyze(input_data)
    
    assert insight.agent_name == "RiskAgent"
    assert "no" in insight.answer.lower() or "favorable" in insight.answer.lower()


def test_risk_agent_multiple_risks():
    """Test RiskAgent with multiple risk factors"""
    agent = RiskAgent()
    
    input_data = AgentInput(
        regime_data={},
        volatility_data={},
        risk_data={
            "correlation_risk": "high",
            "liquidity_score": 35,
            "tail_risk": 0.7,
            "structural_concerns": ["Market stress", "Credit concerns"]
        },
        timestamp=datetime.utcnow()
    )
    
    insight = agent.analyze(input_data)
    
    assert "yes" in insight.answer.lower() or "elevated" in insight.answer.lower()
    assert "constrain" in insight.answer.lower() or "multiple" in insight.answer.lower()
    assert insight.confidence > 0.6


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
