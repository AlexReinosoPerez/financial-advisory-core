"""
Tests for StateManager (Phase 3 - Persistence Layer)

Verifies:
- State files created correctly
- History files created with timestamps
- Handles proposal=None (silent maintain)
- Handles proposal with recommendation
- Creates missing directories
- Graceful error handling (no crashes)
"""

import json
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from src.core.models import (
    Benchmark,
    StrategyAssessment,
    AssessmentType,
    TradingProposal,
    ActionRecommendation
)
from src.persistence import StateManager


@pytest.fixture
def temp_data_dir():
    """Create temporary directory for test data."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def benchmark():
    """Create test benchmark."""
    return Benchmark(
        name="60/40 Portfolio",
        description="Test benchmark",
        default_exposure=1.0
    )


@pytest.fixture
def neutral_assessment():
    """Create neutral assessment."""
    return StrategyAssessment(
        assessment_type=AssessmentType.NEUTRAL,
        confidence=0.60,
        dominant_themes=["Neutral conditions"],
        benchmark_alignment="aligned",
        risk_warnings=[],
        conflicts_detected=[],
        timestamp=datetime.utcnow()
    )


@pytest.fixture
def risk_assessment():
    """Create risk-dominant assessment."""
    return StrategyAssessment(
        assessment_type=AssessmentType.RISK_DOMINANT,
        confidence=0.70,
        dominant_themes=["Risk conditions detected"],
        benchmark_alignment="deviating",
        risk_warnings=["Elevated volatility"],
        conflicts_detected=[],
        timestamp=datetime.utcnow()
    )


@pytest.fixture
def risk_proposal():
    """Create risk reduction proposal."""
    return TradingProposal(
        recommendation=ActionRecommendation.REDUCE_EXPOSURE_GRADUALLY,
        confidence=0.70,
        primary_rationale="Risk conditions warrant caution",
        supporting_evidence=["Elevated volatility", "Market stress indicators"],
        constraints="Do not abandon positions entirely",
        validity_conditions="Risk factors normalize",
        timestamp=datetime.utcnow()
    )


def test_state_file_created(temp_data_dir, benchmark, neutral_assessment):
    """Test that last_run.json is created."""
    manager = StateManager(base_path=temp_data_dir)
    manager.save_run(benchmark, neutral_assessment, proposal=None)
    
    state_file = Path(temp_data_dir) / "state" / "last_run.json"
    assert state_file.exists()
    
    with open(state_file) as f:
        state = json.load(f)
    
    assert "timestamp" in state
    assert state["benchmark"]["name"] == "60/40 Portfolio"
    assert state["assessment_type"] == "neutral"
    assert state["confidence"] == 0.60
    assert state["proposal_issued"] is False
    assert state["proposal_type"] is None


def test_history_file_created(temp_data_dir, benchmark, neutral_assessment):
    """Test that timestamped history file is created."""
    manager = StateManager(base_path=temp_data_dir)
    manager.save_run(benchmark, neutral_assessment, proposal=None)
    
    history_dir = Path(temp_data_dir) / "history"
    assert history_dir.exists()
    
    # Should have at least one file
    history_files = list(history_dir.glob("*.json"))
    assert len(history_files) == 1
    
    # Verify filename format: YYYY-MM-DD_HH-MM-SS.json
    filename = history_files[0].name
    assert filename.endswith(".json")
    # Length is 24 for 4-digit years: "2026-02-20_11-18-14.json"
    assert len(filename) == 24


def test_proposal_none_case(temp_data_dir, benchmark, neutral_assessment):
    """Test silent maintain case (proposal=None)."""
    manager = StateManager(base_path=temp_data_dir)
    manager.save_run(benchmark, neutral_assessment, proposal=None)
    
    state_file = Path(temp_data_dir) / "state" / "last_run.json"
    with open(state_file) as f:
        state = json.load(f)
    
    assert state["proposal_issued"] is False
    assert state["proposal_type"] is None
    assert state["benchmark_alignment"] == "aligned"


def test_proposal_issued_case(temp_data_dir, benchmark, risk_assessment, risk_proposal):
    """Test risk reduction case (proposal issued)."""
    manager = StateManager(base_path=temp_data_dir)
    manager.save_run(benchmark, risk_assessment, proposal=risk_proposal)
    
    state_file = Path(temp_data_dir) / "state" / "last_run.json"
    with open(state_file) as f:
        state = json.load(f)
    
    assert state["proposal_issued"] is True
    assert state["proposal_type"] == "reduce_exposure_gradually"
    assert state["benchmark_alignment"] == "deviating"
    assert state["assessment_type"] == "risk_dominant"


def test_creates_missing_directories(temp_data_dir, benchmark, neutral_assessment):
    """Test that missing directories are created automatically."""
    # Use subdirectory that doesn't exist yet
    data_path = Path(temp_data_dir) / "nested" / "data"
    manager = StateManager(base_path=str(data_path))
    
    # Should create directories without error
    manager.save_run(benchmark, neutral_assessment, proposal=None)
    
    assert (data_path / "state").exists()
    assert (data_path / "history").exists()
    assert (data_path / "state" / "last_run.json").exists()


def test_benchmark_data_persisted(temp_data_dir, benchmark, neutral_assessment):
    """Test that benchmark data is correctly persisted."""
    manager = StateManager(base_path=temp_data_dir)
    manager.save_run(benchmark, neutral_assessment, proposal=None)
    
    state_file = Path(temp_data_dir) / "state" / "last_run.json"
    with open(state_file) as f:
        state = json.load(f)
    
    assert state["benchmark"]["name"] == "60/40 Portfolio"
    assert state["benchmark"]["description"] == "Test benchmark"
    assert state["benchmark"]["default_exposure"] == 1.0


def test_assessment_data_persisted(temp_data_dir, benchmark, risk_assessment, risk_proposal):
    """Test that assessment data is correctly persisted."""
    manager = StateManager(base_path=temp_data_dir)
    manager.save_run(benchmark, risk_assessment, proposal=risk_proposal)
    
    state_file = Path(temp_data_dir) / "state" / "last_run.json"
    with open(state_file) as f:
        state = json.load(f)
    
    assert "assessment_type" in state
    assert state["assessment_type"] == "risk_dominant"


def test_multiple_runs_create_multiple_history_files(
    temp_data_dir, benchmark, neutral_assessment
):
    """Test that multiple runs create separate history files."""
    import time
    manager = StateManager(base_path=temp_data_dir)
    
    # Run twice with a small delay to ensure different timestamps
    manager.save_run(benchmark, neutral_assessment, proposal=None)
    time.sleep(1.1)  # Sleep slightly over 1 second to ensure different timestamp
    manager.save_run(benchmark, neutral_assessment, proposal=None)
    
    history_dir = Path(temp_data_dir) / "history"
    history_files = list(history_dir.glob("*.json"))
    
    # Should have 2 history files
    assert len(history_files) == 2


def test_last_run_overwrites(temp_data_dir, benchmark, neutral_assessment, risk_assessment):
    """Test that last_run.json is overwritten on subsequent runs."""
    manager = StateManager(base_path=temp_data_dir)
    
    # First run: neutral
    manager.save_run(benchmark, neutral_assessment, proposal=None)
    
    state_file = Path(temp_data_dir) / "state" / "last_run.json"
    with open(state_file) as f:
        state1 = json.load(f)
    
    assert state1["assessment_type"] == "neutral"
    
    # Second run: risk_dominant
    manager.save_run(benchmark, risk_assessment, proposal=None)
    
    with open(state_file) as f:
        state2 = json.load(f)
    
    assert state2["assessment_type"] == "risk_dominant"
    # Should be different timestamp
    assert state2["timestamp"] != state1["timestamp"]


def test_no_trading_language_in_state(temp_data_dir, benchmark, risk_assessment, risk_proposal):
    """Test that no trading language appears in persisted state."""
    manager = StateManager(base_path=temp_data_dir)
    manager.save_run(benchmark, risk_assessment, proposal=risk_proposal)
    
    state_file = Path(temp_data_dir) / "state" / "last_run.json"
    with open(state_file) as f:
        content = f.read().lower()
    
    # Forbidden terms should NOT appear
    forbidden = ["buy", "sell", "long", "short", "entry", "exit", "leverage"]
    for term in forbidden:
        assert term not in content, f"Trading language '{term}' found in state file"


def test_no_price_data_in_state(temp_data_dir, benchmark, neutral_assessment):
    """Test that no price data is persisted."""
    manager = StateManager(base_path=temp_data_dir)
    manager.save_run(benchmark, neutral_assessment, proposal=None)
    
    state_file = Path(temp_data_dir) / "state" / "last_run.json"
    with open(state_file) as f:
        state = json.load(f)
    
    # Should NOT have price-related fields
    assert "price" not in str(state).lower()
    assert "target" not in state
    assert "level" not in state


def test_timestamp_format_utc(temp_data_dir, benchmark, neutral_assessment):
    """Test that timestamps are in UTC ISO format."""
    manager = StateManager(base_path=temp_data_dir)
    manager.save_run(benchmark, neutral_assessment, proposal=None)
    
    state_file = Path(temp_data_dir) / "state" / "last_run.json"
    with open(state_file) as f:
        state = json.load(f)
    
    # Should end with 'Z' (UTC indicator)
    assert state["timestamp"].endswith("Z")
    
    # Should be parseable as ISO format
    timestamp_str = state["timestamp"].rstrip("Z")
    datetime.fromisoformat(timestamp_str)  # Should not raise


def test_graceful_error_handling():
    """Test that errors don't crash the program."""
    # Use invalid path that will cause write errors
    manager = StateManager(base_path="/invalid/nonexistent/path")
    
    benchmark = Benchmark("Test", "Test benchmark", 1.0)
    assessment = StrategyAssessment(
        assessment_type=AssessmentType.NEUTRAL,
        confidence=0.60,
        dominant_themes=["Test"],
        benchmark_alignment="aligned",
        risk_warnings=[],
        conflicts_detected=[],
        timestamp=datetime.utcnow()
    )
    
    # Should NOT raise exception
    try:
        manager.save_run(benchmark, assessment, proposal=None)
        # If we get here, error was handled gracefully
        assert True
    except Exception as e:
        pytest.fail(f"StateManager should handle errors gracefully, but raised: {e}")
