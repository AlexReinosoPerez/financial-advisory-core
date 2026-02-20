"""
Persistence layer for Jarvis Financial Advisor.

This module handles minimal state storage with zero impact on business logic.
"""

from .state_manager import StateManager

__all__ = ["StateManager"]
