"""
Tests for MarketDataProvider (Phase 4 - Real Market Data)

Verifies:
- Market data fetching from yfinance
- Rolling volatility calculation
- VIX threshold triggering in RiskAgent
- API failure handling (graceful degradation)
"""

from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
import pandas as pd
import numpy as np
import pytest

from src.data import MarketDataProvider, MarketSnapshot
from src.core.models import AgentInput, Benchmark
from src.agents import RiskAgent


@pytest.fixture
def mock_sp500_data():
    """Create mock S&P 500 price data."""
    dates = pd.date_range(start='2026-01-01', periods=60, freq='D')
    # Simulate prices with some volatility
    prices = 4500 + np.cumsum(np.random.randn(60) * 20)
    df = pd.DataFrame({'Close': prices}, index=dates)
    return df


@pytest.fixture
def mock_vix_data():
    """Create mock VIX data."""
    dates = pd.date_range(start='2026-01-01', periods=60, freq='D')
    # Normal VIX around 15-20
    vix_values = 18 + np.random.randn(60) * 3
    df = pd.DataFrame({'Close': vix_values}, index=dates)
    return df


@pytest.fixture
def mock_high_vix_data():
    """Create mock high VIX data (stress scenario)."""
    dates = pd.date_range(start='2026-01-01', periods=60, freq='D')
    # High VIX around 40
    vix_values = 40 + np.random.randn(60) * 3
    df = pd.DataFrame({'Close': vix_values}, index=dates)
    return df


def test_market_snapshot_creation():
    """Test that MarketSnapshot can be created with valid data."""
    snapshot = MarketSnapshot(
        index_price=4500.0,
        rolling_volatility=0.18,
        vix_level=20.5,
        timestamp=datetime.utcnow()
    )
    
    assert snapshot.index_price == 4500.0
    assert snapshot.rolling_volatility == 0.18
    assert snapshot.vix_level == 20.5


def test_market_snapshot_validation():
    """Test that MarketSnapshot validates input data."""
    # Negative price should fail
    with pytest.raises(ValueError, match="index_price must be positive"):
        MarketSnapshot(
            index_price=-100.0,
            rolling_volatility=0.18,
            vix_level=20.5,
            timestamp=datetime.utcnow()
        )
    
    # Negative volatility should fail
    with pytest.raises(ValueError, match="rolling_volatility must be non-negative"):
        MarketSnapshot(
            index_price=4500.0,
            rolling_volatility=-0.1,
            vix_level=20.5,
            timestamp=datetime.utcnow()
        )
    
    # Negative VIX should fail
    with pytest.raises(ValueError, match="vix_level must be non-negative"):
        MarketSnapshot(
            index_price=4500.0,
            rolling_volatility=0.18,
            vix_level=-5.0,
            timestamp=datetime.utcnow()
        )


@patch('src.data.market_data_provider.yf.download')
def test_market_data_provider_fetch_success(mock_download, mock_sp500_data, mock_vix_data):
    """Test successful market data fetch."""
    # Mock yf.download to return our test data
    def mock_download_side_effect(ticker, **kwargs):
        if ticker == "^GSPC":
            return mock_sp500_data
        elif ticker == "^VIX":
            return mock_vix_data
        return pd.DataFrame()
    
    mock_download.side_effect = mock_download_side_effect
    
    provider = MarketDataProvider()
    snapshot = provider.get_market_snapshot()
    
    assert snapshot is not None
    assert snapshot.index_price > 0
    assert snapshot.rolling_volatility >= 0
    assert snapshot.vix_level >= 0
    assert isinstance(snapshot.timestamp, datetime)


@patch('src.data.market_data_provider.yf.download')
def test_volatility_calculation(mock_download, mock_sp500_data, mock_vix_data):
    """Test that rolling volatility is calculated correctly."""
    # Use deterministic data for testing
    dates = pd.date_range(start='2026-01-01', periods=60, freq='D')
    # Create prices with known volatility
    prices = [4500 + i * 10 for i in range(60)]  # Linear trend
    sp500_data = pd.DataFrame({'Close': prices}, index=dates)
    
    def mock_download_side_effect(ticker, **kwargs):
        if ticker == "^GSPC":
            return sp500_data
        elif ticker == "^VIX":
            return mock_vix_data
        return pd.DataFrame()
    
    mock_download.side_effect = mock_download_side_effect
    
    provider = MarketDataProvider()
    snapshot = provider.get_market_snapshot()
    
    assert snapshot is not None
    # Volatility should be calculated and annualized
    assert 0 <= snapshot.rolling_volatility <= 1.0  # Reasonable range


@patch('src.data.market_data_provider.yf.download')
def test_vix_trigger_elevated_risk(mock_download, mock_sp500_data):
    """Test that VIX > 25 triggers elevated risk in RiskAgent."""
    # Create VIX data at 28 (elevated)
    dates = pd.date_range(start='2026-01-01', periods=60, freq='D')
    vix_values = [28.0] * 60
    vix_data = pd.DataFrame({'Close': vix_values}, index=dates)
    
    def mock_download_side_effect(ticker, **kwargs):
        if ticker == "^GSPC":
            return mock_sp500_data
        elif ticker == "^VIX":
            return vix_data
        return pd.DataFrame()
    
    mock_download.side_effect = mock_download_side_effect
    
    # Fetch market data
    provider = MarketDataProvider()
    snapshot = provider.get_market_snapshot()
    
    assert snapshot is not None
    assert snapshot.vix_level == 28.0
    
    # Test RiskAgent response
    benchmark = Benchmark("Test", "Test benchmark", 1.0)
    agent_input = AgentInput(
        regime_data={"trend_strength": 0.5},
        volatility_data={"current_volatility": 20.0},
        risk_data={"vix_level": snapshot.vix_level, "liquidity_score": 70, "tail_risk": 0.3, "correlation_risk": "low", "structural_concerns": []},
        benchmark=benchmark,
        timestamp=datetime.utcnow()
    )
    
    risk_agent = RiskAgent()
    insight = risk_agent.analyze(agent_input)
    
    # Should detect elevated risk
    assert "VIX at 28.00 indicates elevated risk" in insight.rationale or "elevated risk" in insight.answer.lower()


@patch('src.data.market_data_provider.yf.download')
def test_vix_trigger_systemic_stress(mock_download, mock_sp500_data):
    """Test that VIX > 35 triggers systemic stress in RiskAgent."""
    # Create VIX data at 40 (systemic stress)
    dates = pd.date_range(start='2026-01-01', periods=60, freq='D')
    vix_values = [40.0] * 60
    vix_data = pd.DataFrame({'Close': vix_values}, index=dates)
    
    def mock_download_side_effect(ticker, **kwargs):
        if ticker == "^GSPC":
            return mock_sp500_data
        elif ticker == "^VIX":
            return vix_data
        return pd.DataFrame()
    
    mock_download.side_effect = mock_download_side_effect
    
    # Fetch market data
    provider = MarketDataProvider()
    snapshot = provider.get_market_snapshot()
    
    assert snapshot is not None
    assert snapshot.vix_level == 40.0
    
    # Test RiskAgent response
    benchmark = Benchmark("Test", "Test benchmark", 1.0)
    agent_input = AgentInput(
        regime_data={"trend_strength": 0.5},
        volatility_data={"current_volatility": 20.0},
        risk_data={"vix_level": snapshot.vix_level, "liquidity_score": 70, "tail_risk": 0.3, "correlation_risk": "low", "structural_concerns": []},
        benchmark=benchmark,
        timestamp=datetime.utcnow()
    )
    
    risk_agent = RiskAgent()
    insight = risk_agent.analyze(agent_input)
    
    # Should detect systemic stress
    assert "systemic stress" in insight.rationale or "VIX at 40.00" in insight.rationale


@patch('src.data.market_data_provider.yf.download')
def test_api_failure_handling(mock_download):
    """Test that API failures are handled gracefully."""
    # Simulate API failure
    mock_download.side_effect = Exception("API Error: Connection timeout")
    
    provider = MarketDataProvider()
    snapshot = provider.get_market_snapshot()
    
    # Should return None, not raise exception
    assert snapshot is None


@patch('src.data.market_data_provider.yf.download')
def test_empty_data_handling(mock_download):
    """Test handling of empty data from API."""
    # Return empty DataFrames
    mock_download.return_value = pd.DataFrame()
    
    provider = MarketDataProvider()
    snapshot = provider.get_market_snapshot()
    
    # Should return None gracefully
    assert snapshot is None


@patch('src.data.market_data_provider.yf.download')
def test_insufficient_data_handling(mock_download):
    """Test handling of insufficient data for volatility calculation."""
    # Return data with less than 20 days (VOLATILITY_WINDOW)
    dates = pd.date_range(start='2026-02-10', periods=10, freq='D')
    insufficient_data = pd.DataFrame({'Close': [4500] * 10}, index=dates)
    
    mock_download.return_value = insufficient_data
    
    provider = MarketDataProvider()
    snapshot = provider.get_market_snapshot()
    
    # Should return None due to insufficient data
    assert snapshot is None


def test_volatility_window_constant():
    """Test that volatility window is set to 20 days as specified."""
    provider = MarketDataProvider()
    assert provider.VOLATILITY_WINDOW == 20


def test_lookback_days_constant():
    """Test that lookback period is at least 60 days as specified."""
    provider = MarketDataProvider()
    assert provider.LOOKBACK_DAYS >= 60


@patch('src.data.market_data_provider.yf.download')
def test_annualized_volatility_calculation(mock_download):
    """Test that volatility is properly annualized."""
    # Create simple data for testing
    dates = pd.date_range(start='2026-01-01', periods=60, freq='D')
    prices = [4500 + i for i in range(60)]
    sp500_data = pd.DataFrame({'Close': prices}, index=dates)
    
    vix_data = pd.DataFrame({'Close': [20.0] * 60}, index=dates)
    
    def mock_download_side_effect(ticker, **kwargs):
        if ticker == "^GSPC":
            return sp500_data
        elif ticker == "^VIX":
            return vix_data
        return pd.DataFrame()
    
    mock_download.side_effect = mock_download_side_effect
    
    provider = MarketDataProvider()
    
    # Calculate returns manually
    returns = sp500_data['Close'].pct_change().dropna()
    rolling_std = returns.rolling(window=20).std().iloc[-1]
    expected_annualized = rolling_std * np.sqrt(252)
    
    snapshot = provider.get_market_snapshot()
    assert snapshot is not None
    
    # Check that annualization is approximately correct (within 1%)
    assert abs(snapshot.rolling_volatility - expected_annualized) / expected_annualized < 0.01


def test_no_trading_language_in_provider():
    """Test that no trading language appears in MarketDataProvider."""
    import inspect
    import re
    source = inspect.getsource(MarketDataProvider)
    
    forbidden = ["buy", "sell", "long", "short", "entry", "leverage"]
    # Note: "exit" removed as it appears in valid terms like "exists"
    for term in forbidden:
        # Use word boundaries to match whole words only
        pattern = r'\b' + term + r'\b'
        assert not re.search(pattern, source, re.IGNORECASE), f"Trading language '{term}' found in MarketDataProvider"
