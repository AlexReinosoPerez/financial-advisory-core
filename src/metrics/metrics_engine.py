"""
Metrics Engine for Jarvis Financial Advisor.

Computes lightweight system metrics from persisted history files.
No external dependencies - pure Python only.
"""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class SystemMetrics:
    """
    System-level metrics computed from run history.
    
    Attributes:
        total_runs: Total number of recorded runs
        proposal_rate: Percentage of runs that issued proposals (0.0 to 1.0)
        stress_rate: Percentage of runs with risk_dominant assessment (0.0 to 1.0)
        mean_confidence: Average confidence across all runs (0.0 to 1.0)
        assessment_distribution: Count of each assessment type
        max_consecutive_stress: Maximum consecutive risk_dominant runs
    """
    total_runs: int
    proposal_rate: float
    stress_rate: float
    mean_confidence: float
    assessment_distribution: dict[str, int]
    max_consecutive_stress: int


class MetricsEngine:
    """
    Computes system metrics from persisted history files.
    
    Responsibilities:
    - Read JSON files from data/history/
    - Ignore corrupted files
    - Handle empty history gracefully
    - Compute simple statistics
    - No file writing
    - No pandas/numpy
    """
    
    def __init__(self, history_path: str = "data/history"):
        """
        Initialize MetricsEngine.
        
        Args:
            history_path: Path to history directory (default: "data/history")
        """
        self.history_path = Path(history_path)
    
    def compute_metrics(self) -> SystemMetrics:
        """
        Compute system metrics from all history files.
        
        Returns:
            SystemMetrics with computed statistics
            
        Raises:
            ValueError: If history directory doesn't exist
        """
        if not self.history_path.exists():
            raise ValueError(f"History directory not found: {self.history_path}")
        
        # Load all valid history entries
        entries = self._load_history_entries()
        
        # Handle empty history
        if not entries:
            return SystemMetrics(
                total_runs=0,
                proposal_rate=0.0,
                stress_rate=0.0,
                mean_confidence=0.0,
                assessment_distribution={},
                max_consecutive_stress=0
            )
        
        # Compute metrics
        total_runs = len(entries)
        proposal_rate = self._compute_proposal_rate(entries)
        stress_rate = self._compute_stress_rate(entries)
        mean_confidence = self._compute_mean_confidence(entries)
        assessment_distribution = self._compute_assessment_distribution(entries)
        max_consecutive_stress = self._compute_max_consecutive_stress(entries)
        
        return SystemMetrics(
            total_runs=total_runs,
            proposal_rate=proposal_rate,
            stress_rate=stress_rate,
            mean_confidence=mean_confidence,
            assessment_distribution=assessment_distribution,
            max_consecutive_stress=max_consecutive_stress
        )
    
    def _load_history_entries(self) -> list[dict]:
        """
        Load all valid history entries from JSON files.
        
        Returns:
            List of valid history entry dictionaries
            
        Note:
            Corrupted files are logged and skipped.
        """
        entries = []
        
        # Get all JSON files in history directory
        json_files = sorted(self.history_path.glob("*.json"))
        
        for json_file in json_files:
            try:
                with open(json_file, "r", encoding="utf-8") as f:
                    entry = json.load(f)
                    
                    # Validate required fields
                    if self._is_valid_entry(entry):
                        entries.append(entry)
                    else:
                        logger.warning(f"Skipping invalid entry: {json_file.name}")
                        
            except (json.JSONDecodeError, IOError) as e:
                # Skip corrupted files
                logger.warning(f"Skipping corrupted file {json_file.name}: {e}")
                continue
        
        return entries
    
    def _is_valid_entry(self, entry: dict) -> bool:
        """
        Validate that entry has required fields.
        
        Args:
            entry: History entry dictionary
            
        Returns:
            True if entry is valid, False otherwise
        """
        required_fields = [
            "timestamp",
            "assessment_type",
            "confidence",
            "proposal_issued"
        ]
        
        return all(field in entry for field in required_fields)
    
    def _compute_proposal_rate(self, entries: list[dict]) -> float:
        """
        Compute percentage of runs that issued proposals.
        
        Args:
            entries: List of history entries
            
        Returns:
            Proposal rate as float (0.0 to 1.0)
        """
        if not entries:
            return 0.0
        
        proposals_issued = sum(1 for entry in entries if entry.get("proposal_issued", False))
        return proposals_issued / len(entries)
    
    def _compute_stress_rate(self, entries: list[dict]) -> float:
        """
        Compute percentage of runs with risk_dominant assessment.
        
        Args:
            entries: List of history entries
            
        Returns:
            Stress rate as float (0.0 to 1.0)
        """
        if not entries:
            return 0.0
        
        stress_count = sum(
            1 for entry in entries 
            if entry.get("assessment_type") == "risk_dominant"
        )
        return stress_count / len(entries)
    
    def _compute_mean_confidence(self, entries: list[dict]) -> float:
        """
        Compute average confidence across all runs.
        
        Args:
            entries: List of history entries
            
        Returns:
            Mean confidence as float (0.0 to 1.0)
        """
        if not entries:
            return 0.0
        
        confidences = [entry.get("confidence", 0.0) for entry in entries]
        return sum(confidences) / len(confidences)
    
    def _compute_assessment_distribution(self, entries: list[dict]) -> dict[str, int]:
        """
        Compute count of each assessment type.
        
        Args:
            entries: List of history entries
            
        Returns:
            Dictionary mapping assessment type to count
        """
        distribution: dict[str, int] = {}
        
        for entry in entries:
            assessment_type = entry.get("assessment_type")
            if assessment_type:
                distribution[assessment_type] = distribution.get(assessment_type, 0) + 1
        
        return distribution
    
    def _compute_max_consecutive_stress(self, entries: list[dict]) -> int:
        """
        Compute maximum consecutive risk_dominant runs.
        
        Args:
            entries: List of history entries (should be sorted by timestamp)
            
        Returns:
            Maximum consecutive stress count
        """
        if not entries:
            return 0
        
        max_consecutive = 0
        current_consecutive = 0
        
        for entry in entries:
            if entry.get("assessment_type") == "risk_dominant":
                current_consecutive += 1
                max_consecutive = max(max_consecutive, current_consecutive)
            else:
                current_consecutive = 0
        
        return max_consecutive
