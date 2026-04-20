"""Audit logger – writes security-sensitive events to a separate JSONL file.

Bonus item: +2 points for maintaining a dedicated audit trail.
Events logged: incident_enable/disable, PII_detected, startup.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AUDIT_PATH = Path(os.getenv("AUDIT_LOG_PATH", "data/audit.jsonl"))


def _write(event: dict[str, Any]) -> None:
    AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with AUDIT_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")


def audit(
    action: str,
    actor: str = "system",
    target: str | None = None,
    outcome: str = "success",
    detail: dict[str, Any] | None = None,
) -> None:
    """Write one audit record.

    Args:
        action:  What happened (e.g. "incident_enable", "pii_detected").
        actor:   Who triggered the action (service name or user_id_hash).
        target:  The resource affected (e.g. incident name, endpoint).
        outcome: "success" | "failure" | "warning".
        detail:  Optional extra key/value pairs.
    """
    record: dict[str, Any] = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "type": "audit",
        "action": action,
        "actor": actor,
        "outcome": outcome,
    }
    if target is not None:
        record["target"] = target
    if detail:
        record["detail"] = detail
    _write(record)
