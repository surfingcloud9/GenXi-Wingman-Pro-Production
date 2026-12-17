#!/usr/bin/env python3
"""
core/selector.py — Model selector with failover chain
GenXi Wingman Pro

Selects the best model based on:
  - User hint (if valid)
  - Prompt complexity analysis
  - Compliance tier
"""

from typing import Optional, Dict


class Selector:
    """Select model based on analysis and tier."""

    def __init__(self):
        self.allowed_models = {
            "qwen3.8-27b-uncensored",
            "qwen3.5-4b",
            "qwen3.6-35b",
            "deepseek-r1-qwen3-8b",
        }

    def select_model(self, analysis: Dict, tier: str, hint: Optional[str] = None) -> str:
        """Select model based on analysis results."""
        # Use hint if provided and valid
        if hint and hint in self.allowed_models:
            return hint

        # Fall back to analysis-based selection
        preferred = analysis.get("preferred_model", "qwen3.5-4b")
        if preferred in self.allowed_models:
            return preferred

        # Default fallback
        return "qwen3.5-4b"