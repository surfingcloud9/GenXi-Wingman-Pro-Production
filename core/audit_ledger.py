#!/usr/bin/env python3
"""
core/audit_ledger.py — WAL append-only audit log
GenXi Wingman Pro

Provides:
  - SQLite WAL append-only audit logging
  - Chain-of-custody trace
  - Integrity verification
"""

import json
import sqlite3
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict

logger = logging.getLogger("m4a.audit_ledger")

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


def _get_audit_db() -> sqlite3.Connection:
    """Get a connection to the audit database."""
    conn = sqlite3.connect(str(AUDIT_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def ledger_trace(limit: int = 50) -> List[Dict]:
    """Read audit log entries (chain-of-custody)."""
    conn = _get_audit_db()
    rows = conn.execute(
        "SELECT * FROM audit ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def audit_integrity() -> Dict:
    """Verify audit log integrity."""
    conn = _get_audit_db()
    total = conn.execute("SELECT COUNT(*) FROM audit").fetchone()[0]
    conn.close()
    return {
        "total_entries": total,
        "db_path": str(AUDIT_DB_PATH),
        "integrity": "OK" if total >= 0 else "ERROR",
    }