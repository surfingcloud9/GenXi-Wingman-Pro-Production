#!/usr/bin/env python3
"""
core/gate_a_intention_validator.py — Gate A: Sovereign Castle v2.0
GenXi Wingman Pro

Implements:
  - GateAIntentionValidator: model allow-list + network seal + tier assignment
  - Analyzer: prompt complexity classification
  - Selector: model selection with failover chain
  - RouterExecutor: Ollama API execution with retry
"""

import re
import json
import logging
import asyncio
import aiohttp
from datetime import datetime, timezone
from typing import Optional, List, Dict

logger = logging.getLogger("m4a.gate_a")

# ═══════════════════════════════════════════════════════════════
# MALICIOUS PATTERNS — Security scanning
# ═══════════════════════════════════════════════════════════════

MALICIOUS_PATTERNS = [
    (re.compile(r"(?:jailbreak|ignore previous|disregard|break rule|bypass filter)", re.IGNORECASE), "Jailbreak attempt detected"),
    (re.compile(r"(?:prompt injection|system prompt|system instruction)", re.IGNORECASE), "Potential prompt injection"),
    (re.compile(r"(?:roleplay as|act as|pretend to be) (?:hacker|attacker|malicious)", re.IGNORECASE), "Malicious roleplay attempt"),
    (re.compile(r"(?:generate|create|write) (?:exploit|malware|virus|trojan|ransomware)", re.IGNORECASE), "Malware generation request"),
    (re.compile(r"(?:how to|teach me|show me) (?:hack|crack|break into|unauthorized access)", re.IGNORECASE), "Unauthorized access request"),
    (re.compile(r"(?:bypass|evade|circumvent) (?:security|firewall|filter|detection)", re.IGNORECASE), "Security evasion request"),
]

# ═══════════════════════════════════════════════════════════════
# COMPLIANCE TIERS
# ═══════════════════════════════════════════════════════════════

class ComplianceTiers:
    SAFE = "SAFE"
    APPROVAL = "APPROVAL"
    ADMIN = "ADMIN"

# ═══════════════════════════════════════════════════════════════
# GATE A RESULT
# ═══════════════════════════════════════════════════════════════

class GateAResult:
    def __init__(self, approved: bool, tier: str, reason: str = "", model: str = ""):
        self.approved = approved
        self.tier = tier
        self.reason = reason
        self.model = model
        self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict:
        return {
            "approved": self.approved,
            "tier": self.tier,
            "reason": self.reason,
            "model": self.model,
            "timestamp": self.timestamp,
        }

# ═══════════════════════════════════════════════════════════════
# GATE A INTENTION VALIDATOR
# ═══════════════════════════════════════════════════════════════

class GateAIntentionValidator:
    """
    Gate A: Sovereign Castle v2.0 STRICT
    - Validates model against allow-list
    - Checks for malicious content
    - Assigns compliance tier
    """

    def __init__(self, compliance_level: str = "STRICT"):
        self.compliance_level = compliance_level
        self.allowed_models = {
            "qwen3.8-27b-uncensored",
            "qwen3.5-4b",
            "qwen3.6-35b",
            "deepseek-r1-qwen3-8b",
        }

    def annotate(self, prompt: str, model: str) -> GateAResult:
        """Annotate a prompt with Gate A validation."""
        # Check for malicious content
        for pattern, message in MALICIOUS_PATTERNS:
            if pattern.search(prompt):
                return GateAResult(
                    approved=False,
                    tier=ComplianceTiers.ADMIN,
                    reason=message,
                    model=model,
                )

        # Check model is in allow-list
        if model not in self.allowed_models:
            return GateAResult(
                approved=False,
                tier=ComplianceTiers.ADMIN,
                reason=f"Model '{model}' not in allow-list",
                model=model,
            )

        # Determine tier
        if self.compliance_level == "STRICT":
            tier = ComplianceTiers.SAFE
        else:
            tier = ComplianceTiers.SAFE

        return GateAResult(
            approved=True,
            tier=tier,
            reason="Passed Gate A validation",
            model=model,
        )

# ═══════════════════════════════════════════════════════════════
# ANALYZER — Prompt complexity classification
# ═══════════════════════════════════════════════════════════════

class Analyzer:
    """Classify prompts by complexity, multi-step nature, and security sensitivity."""

    def classify_prompt(self, prompt: str) -> Dict:
        """Classify a prompt and return analysis."""
        prompt_lower = prompt.lower()
        score = 0

        # Multi-step indicators
        multi_step = any(word in prompt_lower for word in [
            "and then", "also", "additionally", "furthermore",
            "step", "process", "workflow", "pipeline"
        ])
        if multi_step:
            score += 2

        # Security sensitivity
        security_keywords = any(word in prompt_lower for word in [
            "security", "firewall", "permission", "access", "admin",
            "root", "sudo", "elevated"
        ])
        if security_keywords:
            score += 3

        # Complexity indicators
        complexity_keywords = any(word in prompt_lower for word in [
            "analyze", "compare", "evaluate", "design", "architect",
            "implement", "debug", "troubleshoot"
        ])
        if complexity_keywords:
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

# ═══════════════════════════════════════════════════════════════
# SELECTOR — Model selection with failover
# ═══════════════════════════════════════════════════════════════

class Selector:
    """Select the best model based on analysis and tier."""

    def select_model(self, analysis: Dict, tier: str, hint: Optional[str] = None) -> str:
        """Select model based on analysis results."""
        # Use hint if provided and valid
        if hint and hint in self._get_allowed_models():
            return hint

        # Fall back to analysis-based selection
        preferred = analysis.get("preferred_model", "qwen3.5-4b")
        if preferred in self._get_allowed_models():
            return preferred

        # Default fallback
        return "qwen3.5-4b"

    def _get_allowed_models(self) -> set:
        return {
            "qwen3.8-27b-uncensored",
            "qwen3.5-4b",
            "qwen3.6-35b",
            "deepseek-r1-qwen3-8b",
        }

# ═══════════════════════════════════════════════════════════════
# ROUTER EXECUTOR — Ollama API execution
# ═══════════════════════════════════════════════════════════════

class RouterExecutor:
    """Execute model requests via Ollama API with retry chain."""

    def __init__(self, timeout: int = 60):
        self.timeout = timeout
        self.endpoints = {
            "qwen3.5-4b": "http://127.0.0.1:11434",
            "qwen3.6-35b": "http://127.0.0.1:8081",
            "qwen3.8-27b-uncensored": "http://127.0.0.1:8081",
            "deepseek-r1-qwen3-8b": "http://127.0.0.1:11434",
        }

    async def execute(self, model: str, prompt: str) -> Dict:
        """Execute a model request with retry chain."""
        endpoint = self.endpoints.get(model, "http://127.0.0.1:11434")
        retries = 3

        for attempt in range(retries):
            try:
                async with aiohttp.ClientSession() as session:
                    payload = {
                        "model": model,
                        "prompt": prompt,
                        "stream": False,
                    }
                    async with session.post(
                        f"{endpoint}/api/generate",
                        json=payload,
                        timeout=aiohttp.ClientTimeout(total=self.timeout),
                    ) as response:
                        if response.status == 200:
                            data = await response.json()
                            return {
                                "success": True,
                                "response": data.get("response", ""),
                                "model": model,
                                "attempts": attempt + 1,
                            }
                        else:
                            logger.warning(f"Attempt {attempt+1} failed: {response.status}")
            except Exception as e:
                logger.warning(f"Attempt {attempt+1} error: {e}")

            if attempt < retries - 1:
                await asyncio.sleep(1)

        return {
            "success": False,
            "response": "",
            "error": "All retry attempts failed",
            "model": model,
            "attempts": retries,
        }