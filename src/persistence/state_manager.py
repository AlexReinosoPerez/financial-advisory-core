"""
State Manager for Jarvis Financial Advisor.

Persists minimal run state to disk without impacting business logic.
Handles errors gracefully - never crashes the main program.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.core.models import Benchmark, StrategyAssessment, TradingProposal

logger = logging.getLogger(__name__)


class StateManager:
    """
    Manages persistent state storage for Jarvis runs.
    
    Responsibilities:
    - Save minimal state after each run
    - Create state and history files
    - Handle errors without crashing
    
    Constraints:
    - No trading language
    - No price storage
    - No execution logic
    - Simple deterministic structure
    """
    
    def __init__(self, base_path: str = "data"):
        """
        Initialize StateManager.
        
        Args:
            base_path: Base directory for data storage (default: "data")
        """
        self.base_path = Path(base_path)
        self.state_dir = self.base_path / "state"
        self.history_dir = self.base_path / "history"
    
    def save_run(
        self,
        benchmark: Benchmark,
        assessment: StrategyAssessment,
        proposal: Optional[TradingProposal]
    ) -> None:
        """
        Save run state to disk.
        
        Creates:
        - data/state/last_run.json (latest run)
        - data/history/YYYY-MM-DD_HH-MM-SS.json (timestamped history)
        
        Args:
            benchmark: The benchmark reference used
            assessment: The strategic assessment
            proposal: The trading proposal (or None if silent maintain)
        
        Note:
            Logs errors but never raises exceptions.
            Business logic continues even if persistence fails.
        """
        try:
            # Ensure directories exist
            self._create_directories()
            
            # Build state structure
            state = self._build_state(benchmark, assessment, proposal)
            
            # Save to last_run.json
            self._save_last_run(state)
            
            # Save to history
            self._save_history(state)
            
            logger.info(f"State saved successfully: {state['timestamp']}")
            
        except Exception as e:
            # Log error but DO NOT crash
            logger.error(f"Failed to save state: {e}", exc_info=True)
    
    def _create_directories(self) -> None:
        """Create state and history directories if they don't exist."""
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.history_dir.mkdir(parents=True, exist_ok=True)
    
    def _build_state(
        self,
        benchmark: Benchmark,
        assessment: StrategyAssessment,
        proposal: Optional[TradingProposal]
    ) -> dict:
        """
        Build state structure from run data.
        
        Returns:
            Dictionary with minimal structured state
        """
        timestamp = datetime.utcnow().isoformat() + "Z"
        
        return {
            "timestamp": timestamp,
            "benchmark": {
                "name": benchmark.name,
                "description": benchmark.description,
                "default_exposure": benchmark.default_exposure
            },
            "assessment_type": assessment.assessment_type.value,
            "confidence": assessment.confidence,
            "benchmark_alignment": assessment.benchmark_alignment,
            "proposal_issued": proposal is not None,
            "proposal_type": proposal.recommendation.value if proposal else None
        }
    
    def _save_last_run(self, state: dict) -> None:
        """Save state to last_run.json."""
        last_run_path = self.state_dir / "last_run.json"
        with open(last_run_path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
    
    def _save_history(self, state: dict) -> None:
        """Save state to timestamped history file."""
        timestamp = datetime.utcnow().strftime("%Y-%m-%d_%H-%M-%S")
        history_path = self.history_dir / f"{timestamp}.json"
        with open(history_path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
