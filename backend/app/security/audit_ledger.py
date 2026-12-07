"""Immutable Hash-Chained Audit Ledger (Rule #10 + Deliverable 5.3)."""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from app.db.database import DatabaseManager, get_db
from app.schemas.entities import AuditEvent

GENESIS_HASH = "0" * 64


def _compute_hash(
    prev_hash: str,
    timestamp: str,
    actor: str,
    event_type: str,
    payload_summary: str,
    payload_json: dict[str, Any],
) -> str:
    canonical = json.dumps(
        {
            "prev_hash": prev_hash,
            "timestamp": timestamp,
            "actor": actor,
            "event_type": event_type,
            "payload_summary": payload_summary,
            "payload_json": payload_json,
        },
        sort_keys=True,
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def append_audit_event(
    actor: str,
    event_type: str,
    payload_summary: str,
    payload_json: Optional[dict[str, Any]] = None,
    db: Optional[DatabaseManager] = None,
) -> AuditEvent:
    database = db or get_db()
    payload = payload_json or {}
    now = datetime.now(timezone.utc)
    ts_str = now.isoformat()
    event_id = f"aud_{uuid.uuid4().hex[:12]}"

    with database._lock, database._connect() as conn:
        last = conn.execute(
            "SELECT seq, event_hash FROM audit_events ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        prev_hash = last["event_hash"] if last else GENESIS_HASH
        event_hash = _compute_hash(
            prev_hash=prev_hash,
            timestamp=ts_str,
            actor=actor,
            event_type=event_type,
            payload_summary=payload_summary,
            payload_json=payload,
        )
        cur = conn.execute(
            """
            INSERT INTO audit_events (id, timestamp, actor, event_type, payload_summary, payload_json, prev_hash, event_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_id,
                ts_str,
                actor,
                event_type,
                payload_summary,
                json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str),
                prev_hash,
                event_hash,
            ),
        )
        seq = cur.lastrowid
        conn.commit()

    return AuditEvent(
        id=event_id,
        seq=int(seq or 1),
        timestamp=now,
        actor=actor,
        event_type=event_type,
        payload_summary=payload_summary,
        payload_json=payload,
        prev_hash=prev_hash,
        event_hash=event_hash,
    )


def list_audit_events(limit: int = 100, db: Optional[DatabaseManager] = None) -> list[AuditEvent]:
    database = db or get_db()
    rows = database.fetch_all(
        "SELECT * FROM audit_events ORDER BY seq DESC LIMIT ?", (limit,)
    )
    out: list[AuditEvent] = []
    for row in rows:
        out.append(
            AuditEvent(
                id=row["id"],
                seq=row["seq"],
                timestamp=datetime.fromisoformat(row["timestamp"]),
                actor=row["actor"],
                event_type=row["event_type"],
                payload_summary=row["payload_summary"],
                payload_json=json.loads(row["payload_json"]),
                prev_hash=row["prev_hash"],
                event_hash=row["event_hash"],
            )
        )
    return out


def verify_ledger_chain(db: Optional[DatabaseManager] = None) -> dict[str, Any]:
    database = db or get_db()
    rows = database.fetch_all("SELECT * FROM audit_events ORDER BY seq ASC")
    expected_prev = GENESIS_HASH
    for idx, row in enumerate(rows):
        if row["prev_hash"] != expected_prev:
            return {
                "valid": False,
                "checked_events": idx,
                "broken_seq": row["seq"],
                "reason": "prev_hash mismatch",
            }
        recomputed = _compute_hash(
            prev_hash=row["prev_hash"],
            timestamp=row["timestamp"],
            actor=row["actor"],
            event_type=row["event_type"],
            payload_summary=row["payload_summary"],
            payload_json=json.loads(row["payload_json"]),
        )
        if recomputed != row["event_hash"]:
            return {
                "valid": False,
                "checked_events": idx,
                "broken_seq": row["seq"],
                "reason": "event_hash tampered",
            }
        expected_prev = row["event_hash"]
    return {
        "valid": True,
        "checked_events": len(rows),
        "head_hash": expected_prev,
        "broken_seq": None,
    }
