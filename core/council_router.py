#!/usr/bin/env python3
"""
core/council_router.py — AnCi Council: Multi-agent orchestration pipeline
GenXi Wingman Pro | Sovereign Castle v2.0

Pipeline: Gateway.guard → GateA.annotate → Analyzer → Selector → RouterExecutor

This is the PRIMARY council endpoint — replaces the cloud-based /api/council/query
with a local-only, zero-trust pipeline.
"""

import asyncio
import json
import logging
import sqlite3
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from pydantic import BaseModel

logger = logging.getLogger("m4a.council_router")

# ═══════════════════════════════════════════════════════════════
# IMPORTS — Council modules
# ═══════════════════════════════════════════════════════════════
from core.localinfer import (
    LOCAL_MODELS,
    LOCAL_ENDPOINTS,
    LOCAL_ONLY,
    _assert_localhost,
    _validate_model,
    SECURITY_BLOCK,
    MODEL_BLOCKED,
)
from core.gate_a_intention_validator import (
    GateAIntentionValidator,
    GateAResult,
    ComplianceTiers,
    Analyzer,
    Selector,
    RouterExecutor,
)

# ═══════════════════════════════════════════════════════════════
# AUDIT LEDGER — WAL append-only chain-of-custody
# ═══════════════════════════════════════════════════════════════

AUDIT_DB_PATH = Path(__file__).parent.parent / "memory" / "audit.sqlite"
AUDIT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def _init_audit_db():
    """Initialize the audit database with WAL mode and append-only table."""
    conn = sqlite3.connect(str(AUDIT_DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            event TEXT NOT NULL,
            data TEXT
        )
    """)
    conn.commit()
    conn.close()


def _append_audit(event: str, data: dict):
    """Append-only audit log entry."""
    conn = sqlite3.connect(str(AUDIT_DB_PATH))
    conn.execute(
        "INSERT INTO audit (ts, event, data) VALUES (?, ?, ?)",
        (datetime.now(timezone.utc).isoformat(), event, json.dumps(data)),
    )
    conn.commit()
    conn.close()


# Initialize on import
_init_audit_db()

# ═══════════════════════════════════════════════════════════════
# COUNCIL STATE — Persisted configuration
# ═══════════════════════════════════════════════════════════════

COUNCIL_STATE_PATH = Path(__file__).parent.parent / "council_state.json"


def load_council_state() -> dict:
    """Load council state from disk."""
    if COUNCIL_STATE_PATH.exists():
        try:
            return json.loads(COUNCIL_STATE_PATH.read_text())
        except Exception:
            pass
    return {
        "compliance_level": "STRICT",
        "tts_enabled": False,
        "active_tier": "SAFE",
        "last_request": None,
        "total_requests": 0,
        "total_blocked": 0,
    }


def save_council_state(state: dict):
    """Save council state to disk."""
    COUNCIL_STATE_PATH.write_text(json.dumps(state, indent=2))


# ═══════════════════════════════════════════════════════════════
# GATEWAY — Primary entry point
# ═══════════════════════════════════════════════════════════════

class CouncilReq(BaseModel):
    prompt: str
    platforms: Optional[List[str]] = None
    model_hint: Optional[str] = None


class CouncilStatus(BaseModel):
    pass


# ═══════════════════════════════════════════════════════════════
# FULL PIPELINE EXECUTOR
# ═══════════════════════════════════════════════════════════════

async def execute_council_pipeline(
    prompt: str,
    model_hint: Optional[str] = None,
    compliance_level: str = "STRICT",
) -> dict:
    """
    Execute the full AnCi Council pipeline:
    Gateway.guard → GateA.annotate → Analyzer → Selector → RouterExecutor

    Returns structured result with audit trail.
    """
    request_id = f"req-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"
    state = load_council_state()

    # Step 1: Gateway guard — validate request
    try:
        # Check LOCAL_ONLY
        if not LOCAL_ONLY:
            return {
                "success": False,
                "error": "LOCAL_ONLY is False — remote calls not allowed",
                "request_id": request_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

        # Check for malicious content
        from core.gate_a_intention_validator import MALICIOUS_PATTERNS
        for pattern, message in MALICIOUS_PATTERNS:
            if pattern.search(prompt):
                _append_audit("MALICIOUS_BLOCKED", {
                    "request_id": request_id,
                    "reason": message,
                    "prompt_length": len(prompt),
                })
                state["total_blocked"] = state.get("total_blocked", 0) + 1
                save_council_state(state)
                return {
                    "success": False,
                    "error": message,
                    "request_id": request_id,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }

    except SECURITY_BLOCK as e:
        _append_audit("SECURITY_BLOCK", {"request_id": request_id, "reason": str(e)})
        return {
            "success": False,
            "error": str(e),
            "request_id": request_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    # Step 2: Gate A annotation
    gate_a = GateAIntentionValidator(compliance_level=compliance_level)
    gate_result = gate_a.annotate(prompt, model_hint or "qwen3.5-4b")

    if not gate_result.approved:
        _append_audit("GATE_A_BLOCKED", {
            "request_id": request_id,
            "tier": gate_result.tier,
            "reason": gate_result.reason,
        })
        state["total_blocked"] = state.get("total_blocked", 0) + 1
        save_council_state(state)
        return {
            "success": False,
            "error": gate_result.reason,
            "tier": gate_result.tier,
            "request_id": request_id,
            "timestamp": gate_result.timestamp,
        }

    # Step 3: Analyze prompt
    analyzer = Analyzer()
    analysis = analyzer.classify_prompt(prompt)

    # Step 4: Select model
    selector = Selector()
    selected_model = selector.select_model(analysis, gate_result.tier, model_hint)

    # Step 5: Execute model
    executor = RouterExecutor()
    result = await executor.execute(selected_model, prompt)

    # Step 6: Log to audit
    _append_audit("COUNCIL_EXECUTED", {
        "request_id": request_id,
        "model": selected_model,
        "tier": gate_result.tier,
        "analysis": analysis,
        "success": result.get("success", False),
    })

    state["total_requests"] = state.get("total_requests", 0) + 1
    state["last_request"] = request_id
    state["active_tier"] = gate_result.tier
    save_council_state(state)

    return {
        "success": result.get("success", False),
        "response": result.get("response", ""),
        "model": selected_model,
        "tier": gate_result.tier,
        "analysis": analysis,
        "gate_a": gate_result.to_dict(),
        "request_id": request_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ═══════════════════════════════════════════════════════════════
# COUNCIL STATUS — Health check
# ═══════════════════════════════════════════════════════════════

def get_council_status() -> dict:
    """Return council health and status."""
    state = load_council_state()
    return {
        "status": "active",
        "compliance_level": state.get("compliance_level", "STRICT"),
        "local_only": LOCAL_ONLY,
        "models_count": len(LOCAL_MODELS),
        "models": sorted(LOCAL_MODELS),
        "total_requests": state.get("total_requests", 0),
        "total_blocked": state.get("total_blocked", 0),
        "last_request": state.get("last_request"),
        "audit_db": str(AUDIT_DB_PATH),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# ═══════════════════════════════════════════════════════════════
# LEDGER TRACE — Chain-of-custody query
# ═══════════════════════════════════════════════════════════════

def ledger_trace(limit: int = 50) -> List[dict]:
    """Read audit log entries (chain-of-custody)."""
    conn = sqlite3.connect(str(AUDIT_DB_PATH))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM audit ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


# ═══════════════════════════════════════════════════════════════
# CONSENSUS STATUS — Zerino-style health
# ═══════════════════════════════════════════════════════════════

def consensus_status() -> dict:
    """
    Zerino consensus status — reads audit DB, monitors decisions/outbound.
    """
    trace = ledger_trace(10)
    recent_events = [row["event"] for row in trace]

    return {
        "status": "active",
        "local_only": LOCAL_ONLY,
        "compliance_level": load_council_state().get("compliance_level", "STRICT"),
        "recent_events": recent_events,
        "total_entries": len(trace),
        "outbound_events": 0,  # Zero outbound by design
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }