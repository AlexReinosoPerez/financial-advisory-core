"""
Core data models for Jarvis Financial Advisor

These models define the contract between all components.
All fields are immutable and strictly typed.
"""

from dataclasses import dataclass
from typing import Optional, List
from enum import Enum
from datetime import datetime


class AssessmentType(Enum):
    """Strategy assessment classification"""
    FAVORABLE = "favorable"
    NEUTRAL = "neutral"
    RISK_DOMINANT = "risk_dominant"
    HIGH_UNCERTAINTY = "high_uncertainty"
    CONFLICTED = "conflicted"


class ActionRecommendation(Enum):
    """Abstract action recommendations (NO trading language)"""
    MAINTAIN_EXPOSURE = "maintain_exposure"
    AVOID_INCREASING_RISK = "avoid_increasing_risk"
    NO_ACTION_RECOMMENDED = "no_action_recommended"
    REDUCE_EXPOSURE_GRADUALLY = "reduce_exposure_gradually"


@dataclass(frozen=True)
class Benchmark:
    """
    Benchmark reference for portfolio management
    
    Represents the default exposure level and reference point
    for all recommendations.
    """
    name: str  # e.g., "60/40 Portfolio", "S&P 500"
    description: str
    default_exposure: float  # Typically 1.0 (100% benchmark exposure)
    
    def __post_init__(self):
        """Validate benchmark"""
        if not 0.0 <= self.default_exposure <= 1.0:
            raise ValueError(
                f"default_exposure must be between 0 and 1, got {self.default_exposure}"
            )
        if not self.name or not self.description:
            raise ValueError("name and description are required")


@dataclass(frozen=True)
class AgentInput:
    """
    Input data for agents
    
    Contains market context without trading signals
    """
    timestamp: datetime
    regime_data: dict  # Market regime indicators
    volatility_data: dict  # Volatility metrics
    risk_data: dict  # Risk indicators
    benchmark: Benchmark  # Reference benchmark for advisory context
    metadata: Optional[dict] = None
    
    def __post_init__(self):
        """Validate input data"""
        if not isinstance(self.timestamp, datetime):
            raise TypeError("timestamp must be datetime")
        if not isinstance(self.regime_data, dict):
            raise TypeError("regime_data must be dict")
        if not isinstance(self.volatility_data, dict):
            raise TypeError("volatility_data must be dict")
        if not isinstance(self.risk_data, dict):
            raise TypeError("risk_data must be dict")
        if not isinstance(self.benchmark, Benchmark):
            raise TypeError("benchmark must be Benchmark instance")


@dataclass(frozen=True)
class AgentInsight:
    """
    Single agent's analysis output
    
    Each agent answers ONE question and provides evidence
    """
    agent_name: str
    question: str  # The specific question this agent answers
    answer: str  # The agent's answer to that question
    confidence: float  # 0.0 to 1.0
    rationale: str  # Why this answer
    invalidated_if: str  # Conditions that would invalidate this insight
    risk_if_wrong: str  # What happens if this insight is incorrect
    timestamp: datetime
    
    def __post_init__(self):
        """Validate insight"""
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0-1, got {self.confidence}")
        if not self.agent_name:
            raise ValueError("agent_name cannot be empty")
        if not self.question or not self.answer:
            raise ValueError("question and answer are required")
        if not self.rationale:
            raise ValueError("rationale is required")


@dataclass(frozen=True)
class StrategyAssessment:
    """
    Synthesized view from multiple agents
    
    Represents the combined intelligence with conflict detection
    """
    assessment_type: AssessmentType
    confidence: float  # Aggregated confidence (never increases)
    dominant_themes: List[str]  # Key insights from agents
    conflicts_detected: List[str]  # Conflicting signals
    risk_warnings: List[str]  # Aggregated risk warnings
    benchmark_alignment: str  # "aligned" | "deviating" | "unknown"
    timestamp: datetime
    
    def __post_init__(self):
        """Validate assessment"""
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0-1, got {self.confidence}")
        if not isinstance(self.dominant_themes, list):
            raise TypeError("dominant_themes must be list")
        if not isinstance(self.conflicts_detected, list):
            raise TypeError("conflicts_detected must be list")
        if not isinstance(self.risk_warnings, list):
            raise TypeError("risk_warnings must be list")
        if self.benchmark_alignment not in ["aligned", "deviating", "unknown"]:
            raise ValueError(
                f"benchmark_alignment must be 'aligned', 'deviating', or 'unknown', "
                f"got '{self.benchmark_alignment}'"
            )


@dataclass(frozen=True)
class TradingProposal:
    """
    Decision layer output (NO execution details)
    
    Abstract recommendation without prices, sizes, or timing
    """
    recommendation: ActionRecommendation
    confidence: float
    primary_rationale: str
    supporting_evidence: List[str]
    constraints: List[str]  # What NOT to do
    validity_conditions: str  # When this proposal is no longer valid
    timestamp: datetime
    
    def __post_init__(self):
        """Validate proposal"""
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0-1, got {self.confidence}")
        if not isinstance(self.recommendation, ActionRecommendation):
            raise TypeError("recommendation must be ActionRecommendation")
        if not self.primary_rationale:
            raise ValueError("primary_rationale is required")
        
        # CRITICAL: Language safety check
        forbidden_terms = [
            "buy", "sell", "long", "short", "entry", "exit",
            "stop loss", "take profit", "leverage", "position size",
            "target price", "price level", "$", "USD", "BTC", "execute"
        ]
        text_to_check = (
            f"{self.primary_rationale} "
            f"{' '.join(self.supporting_evidence)} "
            f"{' '.join(self.constraints)} "
            f"{self.validity_conditions}"
        ).lower()
        
        for term in forbidden_terms:
            if term.lower() in text_to_check:
                raise ValueError(
                    f"Forbidden trading language detected: '{term}'. "
                    f"Use abstract recommendations only."
                )


@dataclass(frozen=True)
class AdvisoryMessage:
    """
    Final output for Telegram
    
    Human-readable, informational only, no action required
    """
    title: str
    summary: str  # One-sentence summary
    assessment_type: str  # Human-readable assessment
    confidence_level: str  # "High", "Medium", "Low"
    key_insights: List[str]  # Bullet points
    recommendation: str  # Abstract action or "No action recommended"
    benchmark_name: str  # Reference benchmark
    benchmark_stance: str  # "Aligned with benchmark" | "Reducing relative to benchmark"
    risk_note: Optional[str]  # Risk warning if applicable
    timestamp: datetime
    
    def __post_init__(self):
        """Validate message"""
        if not self.title or not self.summary:
            raise ValueError("title and summary are required")
        if not isinstance(self.key_insights, list):
            raise TypeError("key_insights must be list")
        
        # CRITICAL: Language safety check
        forbidden_terms = [
            "buy", "sell", "long", "short", "entry", "exit",
            "stop loss", "take profit", "leverage", "position size",
            "target price", "price level", "$", "BTC", "execute"
        ]
        text_to_check = (
            f"{self.title} {self.summary} "
            f"{' '.join(self.key_insights)} "
            f"{self.recommendation} "
            f"{self.benchmark_name} {self.benchmark_stance} "
            f"{self.risk_note or ''}"
        ).lower()
        
        for term in forbidden_terms:
            if term.lower() in text_to_check:
                raise ValueError(
                    f"Forbidden trading language in message: '{term}'. "
                    f"Messages must be informational only."
                )
    
    def format_telegram(self) -> str:
        """Format message for Telegram"""
        lines = [
            f"🤖 <b>{self.title}</b>",
            "",
            f"📊 {self.summary}",
            "",
            f"<b>Benchmark:</b> {self.benchmark_name}",
            f"<b>Current Stance:</b> {self.benchmark_stance}",
            "",
            f"<b>Assessment:</b> {self.assessment_type}",
            f"<b>Confidence:</b> {self.confidence_level}",
            "",
            "<b>Key Insights:</b>"
        ]
        
        for insight in self.key_insights:
            lines.append(f"  • {insight}")
        
        lines.append("")
        lines.append(f"<b>Recommendation:</b> {self.recommendation}")
        
        if self.risk_note:
            lines.append("")
            lines.append(f"⚠️ <b>Risk Note:</b> {self.risk_note}")
        
        lines.append("")
        lines.append(f"<i>Default reference: {self.benchmark_name} exposure</i>")
        lines.append(f"<i>Generated: {self.timestamp.strftime('%Y-%m-%d %H:%M:%S UTC')}</i>")
        
        return "\n".join(lines)
