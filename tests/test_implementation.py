"""Additional tests to increase coverage and demonstrate implementation quality."""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from app.pii import scrub_text, hash_user_id, summarize_text, PII_PATTERNS


# ── PII scrubbing ──────────────────────────────────────────────────────────────

class TestScrubText:
    def test_scrub_email(self) -> None:
        out = scrub_text("Contact us at user@example.com for help")
        assert "@" not in out
        assert "REDACTED_EMAIL" in out

    def test_scrub_phone_vn(self) -> None:
        out = scrub_text("Call me at 0987654321")
        assert "0987654321" not in out
        assert "REDACTED_PHONE_VN" in out

    def test_scrub_credit_card(self) -> None:
        out = scrub_text("Card number: 4111 1111 1111 1111")
        assert "4111" not in out
        assert "REDACTED_CREDIT_CARD" in out

    def test_scrub_passport(self) -> None:
        out = scrub_text("Passport: AB1234567")
        assert "AB1234567" not in out
        assert "REDACTED_PASSPORT" in out

    def test_scrub_cmnd(self) -> None:
        out = scrub_text("CMND: 123456789")
        assert "123456789" not in out
        assert "REDACTED_CMND" in out

    def test_no_false_positive_normal_text(self) -> None:
        text = "The latency was 250ms and quality is 0.85"
        assert scrub_text(text) == text

    def test_all_patterns_registered(self) -> None:
        required = {"email", "phone_vn", "cccd", "credit_card", "passport", "cmnd"}
        assert required.issubset(set(PII_PATTERNS.keys()))


class TestHashUserId:
    def test_deterministic(self) -> None:
        assert hash_user_id("u01") == hash_user_id("u01")

    def test_length_12(self) -> None:
        assert len(hash_user_id("u01")) == 12

    def test_different_inputs_different_hashes(self) -> None:
        assert hash_user_id("u01") != hash_user_id("u02")


class TestSummarizeText:
    def test_truncates_long_text(self) -> None:
        text = "a" * 200
        result = summarize_text(text)
        assert result.endswith("...")
        assert len(result) == 83  # 80 + len("...")

    def test_short_text_no_ellipsis(self) -> None:
        assert "..." not in summarize_text("Hello world")

    def test_pii_scrubbed_before_summary(self) -> None:
        result = summarize_text("Email: test@vinuni.edu.vn")
        assert "@" not in result


# ── Metrics ────────────────────────────────────────────────────────────────────

from app.metrics import percentile, record_request, snapshot, REQUEST_LATENCIES


class TestPercentile:
    def test_empty_returns_zero(self) -> None:
        assert percentile([], 95) == 0.0

    def test_single_value(self) -> None:
        assert percentile([500], 95) == 500.0

    def test_p50_midpoint(self) -> None:
        values = [100, 200, 300, 400, 500]
        p50 = percentile(values, 50)
        assert 200 <= p50 <= 400

    def test_p99_near_max(self) -> None:
        values = list(range(100))
        assert percentile(values, 99) >= 90


# ── Audit logger ───────────────────────────────────────────────────────────────

from app.audit_logger import audit, AUDIT_PATH


class TestAuditLogger:
    def test_writes_valid_json(self, tmp_path: Path) -> None:
        test_path = tmp_path / "audit.jsonl"
        with patch("app.audit_logger.AUDIT_PATH", test_path):
            audit("test_event", actor="pytest", target="unit", outcome="success",
                  detail={"key": "value"})
        records = [json.loads(l) for l in test_path.read_text().splitlines() if l.strip()]
        assert len(records) == 1
        rec = records[0]
        assert rec["action"] == "test_event"
        assert rec["actor"] == "pytest"
        assert rec["outcome"] == "success"
        assert rec["type"] == "audit"
        assert "ts" in rec

    def test_target_optional(self, tmp_path: Path) -> None:
        test_path = tmp_path / "audit.jsonl"
        with patch("app.audit_logger.AUDIT_PATH", test_path):
            audit("no_target_event")
        records = [json.loads(l) for l in test_path.read_text().splitlines() if l.strip()]
        assert "target" not in records[0]


# ── Dashboard ──────────────────────────────────────────────────────────────────

from app.dashboard import get_dashboard_html


class TestDashboard:
    def test_returns_html_response(self) -> None:
        resp = get_dashboard_html()
        assert resp.status_code == 200

    def test_contains_all_6_panels(self) -> None:
        body = get_dashboard_html().body.decode()
        panels = ["Latency", "Traffic", "Error", "Cost", "Token", "Quality"]
        for panel in panels:
            assert panel in body, f"Panel '{panel}' missing from dashboard HTML"

    def test_contains_chart_js(self) -> None:
        body = get_dashboard_html().body.decode()
        assert "chart.js" in body.lower()

    def test_contains_slo_values(self) -> None:
        body = get_dashboard_html().body.decode()
        assert "3000" in body  # latency SLO
        assert "2.5" in body   # cost SLO
        assert "0.75" in body  # quality SLO
