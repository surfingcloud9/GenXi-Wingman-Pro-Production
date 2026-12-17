#!/usr/bin/env python3
"""
core/__init__.py — GenXi Wingman Pro core modules
"""

from core.localinfer import LOCAL_MODELS, LOCAL_ONLY, get_localinfer_health
from core.gate_a_intention_validator import GateAIntentionValidator, Analyzer, Selector, RouterExecutor
from core.council_router import execute_council_pipeline, get_council_status, ledger_trace, consensus_status
from core.zerino_orchestrator import consensus_status as zerino_consensus, consistency_check

__all__ = [
    "LOCAL_MODELS",
    "LOCAL_ONLY",
    "get_localinfer_health",
    "GateAIntentionValidator",
    "Analyzer",
    "Selector",
    "RouterExecutor",
    "execute_council_pipeline",
    "get_council_status",
    "ledger_trace",
    "consensus_status",
    "zerino_consensus",
    "consistency_check",
]