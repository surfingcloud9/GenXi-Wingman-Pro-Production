#!/usr/bin/env python3
"""
core/zerino_orchestrator.py — Zerino consensus/arbitration orchestrator
GenXi Wingman Pro

Provides:
  - Consensus status monitoring
  - Audit log tracing
  - Consistency verification
"""

import json
import sqlite3
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

logger = logging.getLogger("m4a.zerino")

AUDIT_DB_PATH = Path(__file__).parent.parent / "memory" / "audit.sqlite"


def consensus_status() -> Dict:
    """
    Zerino consensus status — reads audit DB, monitors decisions/outbound.
    """
    trace = ledger_trace(10)
    recent_events = [row["event"] for row in trace]

    return {
        "status": "active",
        "local_only": True,
        "compliance_level": "STRICT",
        "recent_events": recent_events,
        "total_entries": len(trace),
        "outbound_events": 0,  # Zero outbound by design
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def ledger_trace(limit: int = 50) -> List[Dict]:
    """Read audit log entries."""
    conn = sqlite3.connect(str(AUDIT_DB_PATH))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM audit ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def consistency_check() -> Dict:
    """Verify consistency between council state and audit log."""
    state = load_council_state()
    trace = ledger_trace(100)

    council_events = [r for r in trace if r["event"] in ("COUNCIL_EXECUTED", "GATE_A_BLOCKED", "MALICIOUS_BLOCKED", "SECURITY_BLOCK")]

    return {
        "state_total_requests": state.get("total_requests", 0),
        "audit_events_count": len(council_events),
        "consistency": "OK" if state.get("total_requests", 0) <= len(council_events) else "MISMATCH",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def load_council_state() -> dict:
    """Load council state from disk."""
    state_path = Path(__file__).parent.parent / "council_state.json"
    if state_path.exists():
        try:
            return json.loads(state_path.read_text())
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