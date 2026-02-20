"""
Tests for Metrics Engine (Phase 5).

Validates lightweight system metrics computation from history files.
"""

import json
import pytest
from pathlib import Path
from src.metrics import MetricsEngine, SystemMetrics


@pytest.fixture
def temp_history_dir(tmp_path):
    """Create temporary history directory for tests."""
    history_dir = tmp_path / "history"
    history_dir.mkdir()
    return history_dir


@pytest.fixture
def metrics_engine(temp_history_dir):
    """Create MetricsEngine with temporary history directory."""
    return MetricsEngine(history_path=str(temp_history_dir))


def create_history_entry(
    assessment_type: str = "neutral",
    confidence: float = 0.5,
    proposal_issued: bool = False,
    proposal_type: str = None
) -> dict:
    """Helper to create mock history entry."""
    return {
        "timestamp": "2026-02-20T10:00:00Z",
        "benchmark": {
            "name": "60/40 Portfolio",
            "description": "Test benchmark",
            "default_exposure": 1.0
        },
        "assessment_type": assessment_type,
        "confidence": confidence,
        "benchmark_alignment": "aligned",
        "proposal_issued": proposal_issued,
        "proposal_type": proposal_type
    }


class TestEmptyHistory:
    """Test metrics computation with empty history."""
    
    def test_empty_history(self, metrics_engine):
        """Empty history should return zero metrics."""
        metrics = metrics_engine.compute_metrics()
        
        assert metrics.total_runs == 0
        assert metrics.proposal_rate == 0.0
        assert metrics.stress_rate == 0.0
        assert metrics.mean_confidence == 0.0
        assert metrics.assessment_distribution == {}
        assert metrics.max_consecutive_stress == 0
    
    def test_nonexistent_directory(self):
        """Non-existent directory should raise ValueError."""
        engine = MetricsEngine(history_path="/nonexistent/path")
        
        with pytest.raises(ValueError, match="History directory not found"):
            engine.compute_metrics()


class TestBasicMetrics:
    """Test basic metrics computation."""
    
    def test_single_entry(self, temp_history_dir, metrics_engine):
        """Single entry should compute correct metrics."""
        entry = create_history_entry(assessment_type="neutral", confidence=0.75)
        
        history_file = temp_history_dir / "2026-02-20_10-00-00.json"
        with open(history_file, "w") as f:
            json.dump(entry, f)
        
        metrics = metrics_engine.compute_metrics()
        
        assert metrics.total_runs == 1
        assert metrics.proposal_rate == 0.0
        assert metrics.stress_rate == 0.0
        assert metrics.mean_confidence == 0.75
        assert metrics.assessment_distribution == {"neutral": 1}
        assert metrics.max_consecutive_stress == 0
    
    def test_multiple_entries(self, temp_history_dir, metrics_engine):
        """Multiple entries should compute correct totals."""
        entries = [
            create_history_entry(assessment_type="neutral", confidence=0.5),
            create_history_entry(assessment_type="favorable", confidence=0.8),
            create_history_entry(assessment_type="neutral", confidence=0.6)
        ]
        
        for i, entry in enumerate(entries):
            history_file = temp_history_dir / f"2026-02-20_10-{i:02d}-00.json"
            with open(history_file, "w") as f:
                json.dump(entry, f)
        
        metrics = metrics_engine.compute_metrics()
        
        assert metrics.total_runs == 3
        assert metrics.proposal_rate == 0.0
        assert metrics.stress_rate == 0.0
        assert metrics.mean_confidence == pytest.approx(0.6333, abs=0.01)
        assert metrics.assessment_distribution == {"neutral": 2, "favorable": 1}
        assert metrics.max_consecutive_stress == 0


class TestProposalRate:
    """Test proposal rate calculation."""
    
    def test_no_proposals(self, temp_history_dir, metrics_engine):
        """No proposals should give 0% rate."""
        entries = [
            create_history_entry(proposal_issued=False),
            create_history_entry(proposal_issued=False)
        ]
        
        for i, entry in enumerate(entries):
            history_file = temp_history_dir / f"2026-02-20_10-{i:02d}-00.json"
            with open(history_file, "w") as f:
                json.dump(entry, f)
        
        metrics = metrics_engine.compute_metrics()
        
        assert metrics.proposal_rate == 0.0
    
    def test_all_proposals(self, temp_history_dir, metrics_engine):
        """All proposals should give 100% rate."""
        entries = [
            create_history_entry(proposal_issued=True, proposal_type="avoid_increasing_risk"),
            create_history_entry(proposal_issued=True, proposal_type="reduce_exposure_gradually")
        ]
        
        for i, entry in enumerate(entries):
            history_file = temp_history_dir / f"2026-02-20_10-{i:02d}-00.json"
            with open(history_file, "w") as f:
                json.dump(entry, f)
        
        metrics = metrics_engine.compute_metrics()
        
        assert metrics.proposal_rate == 1.0
    
    def test_partial_proposals(self, temp_history_dir, metrics_engine):
        """Partial proposals should give correct rate."""
        entries = [
            create_history_entry(proposal_issued=True),
            create_history_entry(proposal_issued=False),
            create_history_entry(proposal_issued=False),
            create_history_entry(proposal_issued=True)
        ]
        
        for i, entry in enumerate(entries):
            history_file = temp_history_dir / f"2026-02-20_10-{i:02d}-00.json"
            with open(history_file, "w") as f:
                json.dump(entry, f)
        
        metrics = metrics_engine.compute_metrics()
        
        assert metrics.proposal_rate == 0.5


class TestStressRate:
    """Test stress rate calculation."""
    
    def test_no_stress(self, temp_history_dir, metrics_engine):
        """No risk_dominant assessments should give 0% stress rate."""
        entries = [
            create_history_entry(assessment_type="neutral"),
            create_history_entry(assessment_type="favorable")
        ]
        
        for i, entry in enumerate(entries):
            history_file = temp_history_dir / f"2026-02-20_10-{i:02d}-00.json"
            with open(history_file, "w") as f:
                json.dump(entry, f)
        
        metrics = metrics_engine.compute_metrics()
        
        assert metrics.stress_rate == 0.0
    
    def test_all_stress(self, temp_history_dir, metrics_engine):
        """All risk_dominant assessments should give 100% stress rate."""
        entries = [
            create_history_entry(assessment_type="risk_dominant"),
            create_history_entry(assessment_type="risk_dominant")
        ]
        
        for i, entry in enumerate(entries):
            history_file = temp_history_dir / f"2026-02-20_10-{i:02d}-00.json"
            with open(history_file, "w") as f:
                json.dump(entry, f)
        
        metrics = metrics_engine.compute_metrics()
        
        assert metrics.stress_rate == 1.0
    
    def test_partial_stress(self, temp_history_dir, metrics_engine):
        """Partial stress should give correct rate."""
        entries = [
            create_history_entry(assessment_type="risk_dominant"),
            create_history_entry(assessment_type="neutral"),
            create_history_entry(assessment_type="favorable"),
            create_history_entry(assessment_type="risk_dominant")
        ]
        
        for i, entry in enumerate(entries):
            history_file = temp_history_dir / f"2026-02-20_10-{i:02d}-00.json"
            with open(history_file, "w") as f:
                json.dump(entry, f)
        
        metrics = metrics_engine.compute_metrics()
        
        assert metrics.stress_rate == 0.5
    
    def test_max_consecutive_stress_simple(self, temp_history_dir, metrics_engine):
        """Simple consecutive stress pattern."""
        entries = [
            create_history_entry(assessment_type="risk_dominant"),
            create_history_entry(assessment_type="risk_dominant"),
            create_history_entry(assessment_type="risk_dominant"),
            create_history_entry(assessment_type="neutral")
        ]
        
        for i, entry in enumerate(entries):
            history_file = temp_history_dir / f"2026-02-20_10-{i:02d}-00.json"
            with open(history_file, "w") as f:
                json.dump(entry, f)
        
        metrics = metrics_engine.compute_metrics()
        
        assert metrics.max_consecutive_stress == 3
    
    def test_max_consecutive_stress_multiple_runs(self, temp_history_dir, metrics_engine):
        """Multiple stress runs - should track maximum."""
        entries = [
            create_history_entry(assessment_type="risk_dominant"),
            create_history_entry(assessment_type="risk_dominant"),
            create_history_entry(assessment_type="neutral"),
            create_history_entry(assessment_type="risk_dominant"),
            create_history_entry(assessment_type="risk_dominant"),
            create_history_entry(assessment_type="risk_dominant"),
            create_history_entry(assessment_type="risk_dominant"),
            create_history_entry(assessment_type="neutral")
        ]
        
        for i, entry in enumerate(entries):
            history_file = temp_history_dir / f"2026-02-20_10-{i:02d}-00.json"
            with open(history_file, "w") as f:
                json.dump(entry, f)
        
        metrics = metrics_engine.compute_metrics()
        
        assert metrics.max_consecutive_stress == 4  # Second run has 4 consecutive


class TestCorruptedFiles:
    """Test handling of corrupted history files."""
    
    def test_ignore_corrupted_json(self, temp_history_dir, metrics_engine):
        """Corrupted JSON file should be skipped."""
        # Create valid entry
        valid_entry = create_history_entry(assessment_type="neutral")
        valid_file = temp_history_dir / "2026-02-20_10-00-00.json"
        with open(valid_file, "w") as f:
            json.dump(valid_entry, f)
        
        # Create corrupted JSON file
        corrupted_file = temp_history_dir / "2026-02-20_10-01-00.json"
        with open(corrupted_file, "w") as f:
            f.write("{invalid json content")
        
        metrics = metrics_engine.compute_metrics()
        
        # Should only count valid entry
        assert metrics.total_runs == 1
        assert metrics.assessment_distribution == {"neutral": 1}
    
    def test_ignore_missing_fields(self, temp_history_dir, metrics_engine):
        """Entry with missing required fields should be skipped."""
        # Create valid entry
        valid_entry = create_history_entry(assessment_type="favorable")
        valid_file = temp_history_dir / "2026-02-20_10-00-00.json"
        with open(valid_file, "w") as f:
            json.dump(valid_entry, f)
        
        # Create invalid entry (missing required fields)
        invalid_entry = {
            "timestamp": "2026-02-20T10:01:00Z",
            "benchmark": {"name": "Test"}
            # Missing: assessment_type, confidence, proposal_issued
        }
        invalid_file = temp_history_dir / "2026-02-20_10-01-00.json"
        with open(invalid_file, "w") as f:
            json.dump(invalid_entry, f)
        
        metrics = metrics_engine.compute_metrics()
        
        # Should only count valid entry
        assert metrics.total_runs == 1
        assert metrics.assessment_distribution == {"favorable": 1}
    
    def test_ignore_non_json_files(self, temp_history_dir, metrics_engine):
        """Non-JSON files should be ignored."""
        # Create valid entry
        valid_entry = create_history_entry()
        valid_file = temp_history_dir / "2026-02-20_10-00-00.json"
        with open(valid_file, "w") as f:
            json.dump(valid_entry, f)
        
        # Create non-JSON file
        text_file = temp_history_dir / "README.txt"
        with open(text_file, "w") as f:
            f.write("This is not a JSON file")
        
        metrics = metrics_engine.compute_metrics()
        
        # Should only count valid JSON entry
        assert metrics.total_runs == 1


class TestAssessmentDistribution:
    """Test assessment type distribution."""
    
    def test_distribution_all_types(self, temp_history_dir, metrics_engine):
        """All assessment types should be counted correctly."""
        entries = [
            create_history_entry(assessment_type="favorable"),
            create_history_entry(assessment_type="neutral"),
            create_history_entry(assessment_type="neutral"),
            create_history_entry(assessment_type="risk_dominant"),
            create_history_entry(assessment_type="high_uncertainty"),
            create_history_entry(assessment_type="neutral")
        ]
        
        for i, entry in enumerate(entries):
            history_file = temp_history_dir / f"2026-02-20_10-{i:02d}-00.json"
            with open(history_file, "w") as f:
                json.dump(entry, f)
        
        metrics = metrics_engine.compute_metrics()
        
        expected_distribution = {
            "favorable": 1,
            "neutral": 3,
            "risk_dominant": 1,
            "high_uncertainty": 1
        }
        
        assert metrics.assessment_distribution == expected_distribution


class TestMeanConfidence:
    """Test mean confidence calculation."""
    
    def test_mean_confidence_calculation(self, temp_history_dir, metrics_engine):
        """Mean confidence should be computed correctly."""
        entries = [
            create_history_entry(confidence=0.5),
            create_history_entry(confidence=0.7),
            create_history_entry(confidence=0.9)
        ]
        
        for i, entry in enumerate(entries):
            history_file = temp_history_dir / f"2026-02-20_10-{i:02d}-00.json"
            with open(history_file, "w") as f:
                json.dump(entry, f)
        
        metrics = metrics_engine.compute_metrics()
        
        # Mean = (0.5 + 0.7 + 0.9) / 3 = 0.7
        assert metrics.mean_confidence == pytest.approx(0.7, abs=0.01)
