#!/usr/bin/env python3
"""
core/analyzer.py — Prompt complexity analyzer
GenXi Wingman Pro

Classifies prompts by:
  - Complexity (low/medium/high)
  - Multi-step nature
  - Security sensitivity
  - Token budget
"""

import re
from typing import Dict


class Analyzer:
    """Classify prompts by complexity and security sensitivity."""

    def __init__(self):
        self.multi_step_keywords = [
            "and then", "also", "additionally", "furthermore",
            "step", "process", "workflow", "pipeline"
        ]
        self.security_keywords = [
            "security", "firewall", "permission", "access", "admin",
            "root", "sudo", "elevated"
        ]
        self.complexity_keywords = [
            "analyze", "compare", "evaluate", "design", "architect",
            "implement", "debug", "troubleshoot"
        ]

    def classify_prompt(self, prompt: str) -> Dict:
        """Classify a prompt and return analysis."""
        prompt_lower = prompt.lower()
        score = 0

        # Multi-step indicators
        if any(word in prompt_lower for word in self.multi_step_keywords):
            score += 2

        # Security sensitivity
        if any(word in prompt_lower for word in self.security_keywords):
            score += 3

        # Complexity indicators
        if any(word in prompt_lower for word in self.complexity_keywords):
            score += 1

        # Determine complexity
        if score >= 5:
            complexity = "high"
            max_tokens = 4096
            preferred_model = "qwen3.6-35b"
        elif score >= 2:
            complexity = "medium"
            max_tokens = 2048
            preferred_model = "qwen3.5-4b"
        else:
            complexity = "low"
            max_tokens = 1024
            preferred_model = "qwen3.5-4b"

        return {
            "complexity": complexity,
            "score": score,
            "preferred_model": preferred_model,
            "max_tokens": max_tokens,
        }