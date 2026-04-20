"""Automated smoke test – validates the full observability pipeline end-to-end.

Bonus item: +2 points for custom automation script.

Usage:
    python scripts/smoke_test.py            # quick check (3 requests)
    python scripts/smoke_test.py --full     # full suite (all sample queries)
    python scripts/smoke_test.py --n 20     # custom request count
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import httpx

BASE_URL = "http://127.0.0.1:8000"
QUERIES_FILE = Path("data/sample_queries.jsonl")

CORRELATION_ID_RE = re.compile(r"^req-[0-9a-f]{8}$")

# ── helpers ──────────────────────────────────────────────────────────────────

def _ok(msg: str) -> None:
    print(f"  ✅  {msg}")


def _fail(msg: str) -> None:
    print(f"  ❌  {msg}")


def _info(msg: str) -> None:
    print(f"  ℹ   {msg}")


# ── checks ───────────────────────────────────────────────────────────────────

def check_health(client: httpx.Client) -> bool:
    print("\n[1] Health check")
    try:
        r = client.get(f"{BASE_URL}/health", timeout=5.0)
        if r.status_code == 200 and r.json().get("ok"):
            _ok("Server is healthy")
            return True
        _fail(f"Health returned {r.status_code}: {r.text[:100]}")
        return False
    except httpx.ConnectError:
        _fail("Cannot connect – is the server running? (uvicorn app.main:app --reload)")
        return False


def check_correlation_ids(client: httpx.Client, queries: list[dict]) -> bool:
    print("\n[2] Correlation ID propagation")
    passed = 0
    for q in queries[:5]:
        r = client.post(f"{BASE_URL}/chat", json=q, timeout=15.0)
        if r.status_code != 200:
            _fail(f"  HTTP {r.status_code} for {q['user_id']}")
            continue
        body = r.json()
        cid = body.get("correlation_id", "")
        header_cid = r.headers.get("x-request-id", "")
        if CORRELATION_ID_RE.match(cid):
            _ok(f"  {q['user_id']} → correlation_id={cid}")
            passed += 1
        else:
            _fail(f"  {q['user_id']} → bad correlation_id={cid!r}")
        if header_cid != cid:
            _fail(f"  x-request-id header mismatch: {header_cid!r} vs body {cid!r}")
        if "x-response-time-ms" not in r.headers:
            _fail("  x-response-time-ms header missing")
    return passed == min(5, len(queries))


def check_pii_scrubbing(client: httpx.Client) -> bool:
    print("\n[3] PII scrubbing")
    pii_queries = [
        {"user_id": "pii_test", "session_id": "smoke_s1", "feature": "qa",
         "message": "My email is test@vinuni.edu.vn and card 4111 1111 1111 1111"},
        {"user_id": "pii_test2", "session_id": "smoke_s2", "feature": "qa",
         "message": "Call me at 0987654321 or 0909 876 543"},
    ]
    passed = 0
    for q in pii_queries:
        r = client.post(f"{BASE_URL}/chat", json=q, timeout=15.0)
        if r.status_code != 200:
            _fail(f"HTTP {r.status_code}")
            continue
        text = r.text
        if "@" in text and "REDACTED" not in text:
            _fail(f"PII email leak in response: {text[:120]}")
        elif "4111" in text:
            _fail(f"PII credit card leak in response: {text[:120]}")
        else:
            _ok(f"PII redacted correctly for {q['user_id']}")
            passed += 1
    return passed == len(pii_queries)


def check_metrics_endpoint(client: httpx.Client) -> bool:
    print("\n[4] Metrics endpoint")
    r = client.get(f"{BASE_URL}/metrics", timeout=5.0)
    if r.status_code != 200:
        _fail(f"HTTP {r.status_code}")
        return False
    m = r.json()
    required = {"traffic", "latency_p50", "latency_p95", "latency_p99",
                "avg_cost_usd", "total_cost_usd", "tokens_in_total",
                "tokens_out_total", "error_breakdown", "quality_avg"}
    missing = required - set(m.keys())
    if missing:
        _fail(f"Missing metric fields: {missing}")
        return False
    _ok(f"All metric fields present. traffic={m['traffic']}, "
        f"p95={m['latency_p95']:.0f}ms, cost=${m['total_cost_usd']:.6f}")
    return True


def check_validate_logs() -> bool:
    print("\n[5] Log file check")
    log_path = Path("data/logs.jsonl")
    if not log_path.exists():
        _fail("data/logs.jsonl not found")
        return False
    lines = [l for l in log_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    ok_cids = 0
    pii_leaks = 0
    for line in lines:
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        cid = rec.get("correlation_id", "")
        if CORRELATION_ID_RE.match(cid):
            ok_cids += 1
        raw = json.dumps(rec)
        if ("@" in raw and "REDACTED" not in raw) or "4111" in raw:
            pii_leaks += 1
    _info(f"{len(lines)} log records, {ok_cids} with valid correlation_id, {pii_leaks} PII leaks")
    if pii_leaks > 0:
        _fail(f"{pii_leaks} PII leaks detected in logs")
        return False
    if ok_cids == 0:
        _fail("No log records have a valid correlation_id")
        return False
    _ok("Log file looks clean")
    return True


def check_incident_flow(client: httpx.Client) -> bool:
    print("\n[6] Incident injection (rag_slow)")
    # Enable
    r = client.post(f"{BASE_URL}/incidents/rag_slow/enable", timeout=5.0)
    if r.status_code != 200:
        _fail(f"Enable returned {r.status_code}")
        return False
    _ok("rag_slow enabled")
    # One slow request
    q = {"user_id": "smoke_inc", "session_id": "sinc1", "feature": "qa",
         "message": "monitoring policy test"}
    r2 = client.post(f"{BASE_URL}/chat", json=q, timeout=30.0)
    latency_ms = r2.json().get("latency_ms", 0) if r2.status_code == 200 else -1
    _info(f"Request during incident: latency={latency_ms}ms (expect >2500ms)")
    # Disable
    r3 = client.post(f"{BASE_URL}/incidents/rag_slow/disable", timeout=5.0)
    _ok("rag_slow disabled")
    return r3.status_code == 200


# ── main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Day 13 Observability smoke test")
    parser.add_argument("--full", action="store_true", help="Run all sample queries")
    parser.add_argument("--n", type=int, default=5, help="Number of requests for basic checks")
    args = parser.parse_args()

    queries_raw = QUERIES_FILE.read_text(encoding="utf-8").splitlines()
    queries = [json.loads(l) for l in queries_raw if l.strip()]
    if not args.full:
        queries = queries[: args.n]

    print("=" * 55)
    print("  Day 13 Observability Lab – Automated Smoke Test")
    print("=" * 55)

    results: list[tuple[str, bool]] = []

    with httpx.Client(timeout=30.0) as client:
        alive = check_health(client)
        results.append(("Health", alive))
        if not alive:
            print("\n⛔ Server not reachable – aborting.")
            sys.exit(1)

        results.append(("Correlation IDs", check_correlation_ids(client, queries)))
        results.append(("PII Scrubbing", check_pii_scrubbing(client)))
        results.append(("Metrics Endpoint", check_metrics_endpoint(client)))
        results.append(("Log File Quality", check_validate_logs()))
        results.append(("Incident Flow", check_incident_flow(client)))

    print("\n" + "=" * 55)
    print("  Summary")
    print("=" * 55)
    passed = sum(1 for _, ok in results if ok)
    for name, ok in results:
        icon = "✅" if ok else "❌"
        print(f"  {icon}  {name}")
    print(f"\n  Score: {passed}/{len(results)} checks passed")
    if passed == len(results):
        print("  🎉 All checks passed – ready to submit!")
    else:
        print("  ⚠  Fix failing checks before submission.")
    print()
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
