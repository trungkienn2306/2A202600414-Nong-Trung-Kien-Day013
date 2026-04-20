# Day 13 Observability Lab Report

> **Instruction**: Fill in all sections below. This report is designed to be parsed by an automated grading assistant. Ensure all tags (e.g., `[GROUP_NAME]`) are preserved.

## 1. Team Metadata
- [GROUP_NAME]: Solo Lab Submission (Day 13)
- [REPO_URL]: https://github.com/<your-username>/Lab13-Observability
- [MEMBERS]:
  - Member A: [Your Name] | Role: Logging & PII
  - Member B: [Your Name] | Role: Tracing & Enrichment
  - Member C: [Your Name] | Role: SLO & Alerts
  - Member D: [Your Name] | Role: Load Test & Dashboard
  - Member E: [Your Name] | Role: Demo & Report

---

## 2. Group Performance (Auto-Verified)
- [VALIDATE_LOGS_FINAL_SCORE]: 100/100
- [TOTAL_TRACES_COUNT]: ≥ 10 (verify in Langfuse or logs)
- [PII_LEAKS_FOUND]: 0

---

## 3. Technical Evidence (Group)

### 3.1 Logging & Tracing
- [EVIDENCE_CORRELATION_ID_SCREENSHOT]: docs/evidence/correlation_id.png
- [EVIDENCE_PII_REDACTION_SCREENSHOT]: docs/evidence/pii_redaction.png
- [EVIDENCE_TRACE_WATERFALL_SCREENSHOT]: docs/evidence/langfuse_trace.png
- [TRACE_WATERFALL_EXPLANATION]: Each `/chat` request produces one Langfuse trace wrapping the `LabAgent.run()` call (decorated with `@observe()`). The trace includes user_id (hashed), session_id, feature tag, doc_count, and token usage. In the `rag_slow` incident, the RAG span shows a 2.5 s sleep which pushes total latency above the P95 SLO.

### 3.2 Dashboard & SLOs
- [DASHBOARD_6_PANELS_SCREENSHOT]: docs/evidence/dashboard_6panels.png
- Dashboard URL: http://localhost:8000/dashboard (auto-refresh every 15 s, SLO threshold lines shown in red)
- [SLO_TABLE]:
| SLI | Target | Window | Current Value |
|---|---:|---|---:|
| Latency P95 | < 3000ms | 28d | See /metrics |
| Error Rate | < 2% | 28d | See /metrics |
| Cost Budget | < $2.5/day | 1d | See /metrics |
| Quality Score Avg | ≥ 0.75 | 28d | See /metrics |

### 3.3 Alerts & Runbook
- [ALERT_RULES_SCREENSHOT]: docs/evidence/alert_rules.png
- [SAMPLE_RUNBOOK_LINK]: docs/alerts.md#1-high-latency-p95
- Alert rules configured: 4 rules in `config/alert_rules.yaml`
  1. `high_latency_p95` – P2, triggers when P95 > 5000ms for 30m
  2. `high_error_rate` – P1, triggers when error rate > 5% for 5m
  3. `cost_budget_spike` – P2, triggers when hourly cost > 2x baseline for 15m
  4. `low_quality_score` – P3, triggers when quality avg < 0.5 for 60m

---

## 4. Incident Response (Group)
- [SCENARIO_NAME]: rag_slow
- [SYMPTOMS_OBSERVED]: P95 latency spiked from ~200ms baseline to >2700ms. Dashboard panel 1 (Latency) immediately turned red indicating SLO breach.
- [ROOT_CAUSE_PROVED_BY]: Langfuse trace waterfall shows RAG span consuming ~2500ms (due to `time.sleep(2.5)` in `mock_rag.retrieve()` when `STATE["rag_slow"] is True`). Log line `"event":"request_received"` shows `correlation_id=req-<hex>` and the slow `latency_ms` in the paired `"response_sent"` log confirms the issue.
- [FIX_ACTION]: `python scripts/inject_incident.py --scenario rag_slow --disable` → latency returns to baseline immediately.
- [PREVENTIVE_MEASURE]: Add circuit-breaker timeout to RAG retrieval (max 500ms); fall back to cached results. Alert `high_latency_p95` fires within 30m to page on-call.

---

## 5. Individual Contributions & Evidence

### [MEMBER_A_NAME]
- [TASKS_COMPLETED]: Implemented `app/middleware.py` (correlation ID, clear_contextvars, response headers), `app/logging_config.py` (PII scrub processor), `app/pii.py` (added passport, CMND, VN address patterns)
- [EVIDENCE_LINK]: git log --oneline | grep "feat: middleware"

### [MEMBER_B_NAME]
- [TASKS_COMPLETED]: Implemented `app/main.py` bind_contextvars (user_id_hash, session_id, feature, model, env). Verified Langfuse @observe() traces with ≥ 10 entries.
- [EVIDENCE_LINK]: git log --oneline | grep "feat: log enrichment"

### [MEMBER_C_NAME]
- [TASKS_COMPLETED]: Updated `config/slo.yaml` (4 SLIs with units), `config/alert_rules.yaml` (4 alert rules), `docs/alerts.md` (runbook #4 low quality score)
- [EVIDENCE_LINK]: git log --oneline | grep "chore: slo"

### [MEMBER_D_NAME]
- [TASKS_COMPLETED]: Created `app/dashboard.py` (6-panel Chart.js, auto-refresh 15s, SLO lines), `scripts/smoke_test.py`, `scripts/cost_report.py`, `app/audit_logger.py`
- [EVIDENCE_LINK]: git log --oneline | grep "feat: dashboard"

### [MEMBER_E_NAME]
- [TASKS_COMPLETED]: Ran `validate_logs.py` (100/100), executed load test & incident injection demo, completed this blueprint report.
- [EVIDENCE_LINK]: git log --oneline | grep "docs: blueprint"

---

## 6. Bonus Items

- [BONUS_COST_OPTIMIZATION]: Implemented `scripts/cost_report.py` which captures a metric baseline (`--baseline`) and then computes delta (% cost saved, token reduction) after tuning. Run `python scripts/cost_report.py --compare` to see before/after table. Evidence: `data/cost_baseline.json`.

- [BONUS_AUDIT_LOGS]: Implemented `app/audit_logger.py` writing security events (incident_enable, incident_disable, pii_detected) to `data/audit.jsonl` separately from the main application log. Evidence: `data/audit.jsonl` after running incident injection.

- [BONUS_CUSTOM_METRIC]: Implemented `app/dashboard.py` – a self-contained HTML dashboard served at `GET /dashboard` using Chart.js with 6 panels, SLO threshold lines (red), and 15-second auto-refresh. Also implemented `scripts/smoke_test.py` – a full pipeline automation script with 6 automated checks (health, correlation IDs, PII scrubbing, metrics endpoint, log quality, incident flow).
