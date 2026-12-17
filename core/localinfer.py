#!/usr/bin/env python3
"""
core/localinfer.py — Local model allow-list + network seal
GenXi Wingman Pro | Sovereign Castle v2.0

Enforces:
  - Only localhost/127.0.0.1 endpoints allowed
  - Model allow-list (only approved models can be used)
  - LOCAL_ONLY runtime gate (refuses remote calls)
"""

import os
import re
import logging
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger("m4a.localinfer")

# ═══════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════

# Local model allow-list — only these models can be used for inference
LOCAL_MODELS = {
    "qwen3.8-27b-uncensored",
    "qwen3.5-4b",
    "qwen3.6-35b",
    "deepseek-r1-qwen3-8b",
    "llama3.2:1b",
    "gemma4:12b",
    "genxi-review:4k",
    "genxi-quick:4k",
}

# Local model endpoints — must be localhost only
LOCAL_ENDPOINTS = {
    "qwen36-35b-uncensored-1m": "http://127.0.0.1:8081",
    "qwen3.5-4b": "http://127.0.0.1:11434",
    "qwen3.6-35b": "http://127.0.0.1:8081",
    "deepseek-r1-qwen3-8b": "http://127.0.0.1:11434",
    "llama3.2:1b": "http://127.0.0.1:11434",
}

# Runtime enforcement flags
LOCAL_ONLY = True
DISABLE_ELEVENLABS = True
DISABLE_TWILIO = True
DISABLE_REMOTE_APIS = True

# Security exception — these endpoints are allowed even if not localhost
# (used for internal service discovery, not external APIs)
ALLOWED_EXCEPTIONS = set()


# ═══════════════════════════════════════════════════════════════
# NETWORK SEAL — _assert_localhost()
# ═══════════════════════════════════════════════════════════════

class SECURITY_BLOCK(Exception):
    """Raised when a network call violates the local-only policy."""
    pass


def _assert_localhost(url: str) -> bool:
    """
    Only 127.0.0.1/localhost allowed; anything else raises SECURITY_BLOCK.
    This is the primary network seal — no remote base URLs reachable.
    """
    if not url:
        raise SECURITY_BLOCK("Empty URL rejected")

    # Check for localhost/127.0.0.1
    if url.startswith(("http://127.0.0.1", "http://localhost", "https://127.0.0.1", "https://localhost")):
        return True

    # Check for exceptions
    if url in ALLOWED_EXCEPTIONS:
        logger.warning(f"ALLOWED_EXCEPTION: {url}")
        return True

    # Block everything else
    raise SECURITY_BLOCK(f"Remote URL rejected: {url}")


# ═══════════════════════════════════════════════════════════════
# MODEL ALLOW-LIST — _validate_model()
# ═══════════════════════════════════════════════════════════════

class MODEL_BLOCKED(Exception):
    """Raised when a model is not in the allow-list."""
    pass


def _validate_model(model_name: str) -> bool:
    """
    Check if model is in the allow-list.
    The allow-list is keyed to the full loaded distribution name.
    Bare shorthand (e.g., 'qwen36-35b' instead of 'qwen36-35b-uncensored-1m') BLOCKs.
    """
    if not model_name:
        raise MODEL_BLOCKED("Empty model name rejected")

    # Exact match
    if model_name in LOCAL_MODELS:
        return True

    # Check if it's a partial match (should block)
    for allowed in LOCAL_MODELS:
        if model_name in allowed or allowed in model_name:
            # Partial match — block (strict, intended)
            raise MODEL_BLOCKED(
                f"Model '{model_name}' does not match any allow-list entry. "
                f"Did you mean '{allowed}'?"
            )

    raise MODEL_BLOCKED(f"Model '{model_name}' not in LOCAL_MODELS allow-list")


# ═══════════════════════════════════════════════════════════════
# LOCAL ONLY GATE — chat()
# ═══════════════════════════════════════════════════════════════

async def chat(
    prompt: str,
    model: Optional[str] = None,
    endpoint: Optional[str] = None,
) -> dict:
    """
    Local-only chat gate. Refuses if LOCAL_ONLY is False or if
    the model/endpoint violates the allow-list.
    """
    if not LOCAL_ONLY:
        raise SECURITY_BLOCK("LOCAL_ONLY is False — remote calls not allowed")

    # Validate model
    if model:
        _validate_model(model)

    # Validate endpoint
    if endpoint:
        _assert_localhost(endpoint)

    # If model is set, resolve endpoint from LOCAL_ENDPOINTS
    if model and not endpoint:
        endpoint = LOCAL_ENDPOINTS.get(model)
        if not endpoint:
            raise SECURITY_BLOCK(f"No endpoint configured for model '{model}'")
        _assert_localhost(endpoint)

    return {
        "status": "approved",
        "model": model,
        "endpoint": endpoint,
        "prompt_length": len(prompt),
    }


# ═══════════════════════════════════════════════════════════════
# CLOUD API SEALS
# ═══════════════════════════════════════════════════════════════

def is_elevenlabs_disabled() -> bool:
    """Return True if ElevenLabs is disabled."""
    return DISABLE_ELEVENLABS


def is_twilio_disabled() -> bool:
    """Return True if Twilio is disabled."""
    return DISABLE_TWILIO


def is_remote_api_disabled() -> bool:
    """Return True if remote APIs are disabled."""
    return DISABLE_REMOTE_APIS


# ═══════════════════════════════════════════════════════════════
# HEALTH CHECK
# ═══════════════════════════════════════════════════════════════

def get_localinfer_health() -> dict:
    """Return health status of the local inference layer."""
    return {
        "local_only": LOCAL_ONLY,
        "models_count": len(LOCAL_MODELS),
        "models": sorted(LOCAL_MODELS),
        "endpoints_count": len(LOCAL_ENDPOINTS),
        "elevenlabs_disabled": is_elevenlabs_disabled(),
        "twilio_disabled": is_twilio_disabled(),
        "remote_apis_disabled": is_remote_api_disabled(),
    }