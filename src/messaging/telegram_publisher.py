"""
TelegramPublisher - Sends advisory messages to Telegram

MVP Phase 1: STUB version (prints to console)
Phase 2: Benchmark-anchored messaging
"""

from typing import Optional
from src.core.models import TradingProposal, AdvisoryMessage, Benchmark


class TelegramPublisher:
    """
    Publishes advisory messages to Telegram
    
    MVP Phase 1: Console-only stub
    Phase 2: Benchmark-anchored messages
    
    Messages are:
    - Informational only
    - No interactivity (no buttons/commands)
    - One-way communication
    """
    
    def __init__(self):
        self.name = "TelegramPublisher"
        self.mode = "STUB"  # Future: "PRODUCTION"
    
    def publish(self, proposal: Optional[TradingProposal], benchmark: Benchmark) -> bool:
        """
        Publish trading proposal to Telegram
        
        Args:
            proposal: TradingProposal or None (None = silent maintain)
            benchmark: Benchmark reference
            
        Returns:
            True if published successfully, False otherwise
        """
        if proposal is None:
            # No proposal - silent maintain benchmark
            # PHASE 2: Silent maintain means no message
            from datetime import datetime
            message = AdvisoryMessage(
                title="Jarvis Advisory Update",
                summary="Maintaining benchmark exposure",
                assessment_type="Silent Maintain",
                confidence_level="N/A",
                key_insights=[
                    "No systemic stress detected",
                    "Conditions support benchmark tracking"
                ],
                recommendation="Maintain current benchmark exposure",
                benchmark_name=benchmark.name,
                benchmark_stance="Aligned with benchmark",
                risk_note=None,
                timestamp=datetime.utcnow()
            )
        else:
            # Convert proposal to advisory message
            confidence_label = (
                "High" if proposal.confidence >= 0.75 else
                "Medium" if proposal.confidence >= 0.60 else
                "Low"
            )
            
            key_insights = proposal.supporting_evidence[:5]  # Limit to 5 insights
            
            risk_note = None
            if proposal.constraints:
                risk_note = "Constraints: " + "; ".join(proposal.constraints[:2])
            
            # Determine benchmark stance based on recommendation
            if proposal.recommendation.value == "reduce_exposure_gradually":
                benchmark_stance = "Reducing relative to benchmark"
            else:
                benchmark_stance = "Aligned with benchmark"
            
            message = AdvisoryMessage(
                title="Jarvis Market Advisory",
                summary=f"Recommendation: {proposal.recommendation.value.replace('_', ' ')}",
                assessment_type="Systemic Stress Advisory",
                confidence_level=confidence_label,
                key_insights=key_insights,
                recommendation=proposal.primary_rationale,
                benchmark_name=benchmark.name,
                benchmark_stance=benchmark_stance,
                risk_note=risk_note,
                timestamp=proposal.timestamp
            )
        
        # Format for Telegram
        telegram_text = message.format_telegram()
        
        # STUB: Print to console instead of sending to Telegram
        print("\n" + "="*60)
        print("📊 JARVIS FINANCIAL ADVISOR - ADVISORY MESSAGE")
        print("="*60)
        print(telegram_text)
        print("="*60)
        print(f"[{self.mode} MODE: Message printed to console]")
        print("="*60 + "\n")
        
        return True
    
    def _send_to_telegram(self, text: str) -> bool:
        """
        Send message to Telegram (STUB - not implemented in MVP Phase 1)
        
        Future implementation will use:
        - Telegram Bot API
        - bot_token from config
        - chat_id from config
        - requests library for HTTP calls
        """
        # Placeholder for real implementation
        pass
