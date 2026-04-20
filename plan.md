# Plan – Day 13 Observability Lab (Hướng lấy điểm Extra)

> **Mục tiêu**: Hoàn thành 100% bài lab + tất cả 10 điểm bonus  
> **Tổng điểm tối đa**: 100 + 10 bonus = 110  
> **Ngày**: 2026-04-20  

---

## 1. Phân tích bài tập

### 1.1 Cấu trúc điểm (Rubric)

| Hạng mục | Điểm | Ghi chú |
|----------|-----:|---------|
| **GROUP (60%)** | | |
| A1 – Logging & Tracing (JSON schema, correlation ID, ≥10 traces) | 10 | |
| A1 – Dashboard 6 panels + SLO | 10 | |
| A1 – Alerts 3+ rules + PII redaction | 10 | |
| A2 – Incident response & root cause | 10 | |
| A3 – Live demo | 20 | |
| **INDIVIDUAL (40%)** | | |
| B1 – Individual report | 20 | |
| B2 – Git evidence | 20 | |
| **BONUS** | | |
| +3đ – Cost optimization (before/after metrics) | 3 | |
| +3đ – Dashboard đẹp vượt mong đợi | 3 | |
| +2đ – Tự động hóa (script custom) | 2 | |
| +2đ – Audit logs tách riêng | 2 | |
| **TỔNG** | **110** | |

### 1.2 Điều kiện bắt buộc (Passing Criteria)

- `validate_logs.py` phải đạt **≥ 80/100**
- Có **≥ 10 traces** trên Langfuse
- Dashboard đủ **6 panels**
- `docs/blueprint-template.md` điền đầy đủ

---

## 2. Phân tích TODOs cần hoàn thành

### 2.1 `app/middleware.py` – CorrelationIdMiddleware

**TODO list**:
```python
# TODO 1: clear_contextvars() – xóa context để tránh leak giữa requests
# TODO 2: Extract x-request-id từ header hoặc tạo mới (format: req-<8-char-hex>)
# TODO 3: bind_contextvars(correlation_id=...) – gắn vào structlog
# TODO 4: response.headers["x-request-id"] và "x-response-time-ms"
```

### 2.2 `app/main.py` – `/chat` endpoint

**TODO list**:
```python
# TODO: bind_contextvars(user_id_hash, session_id, feature, model, env)
```

### 2.3 `app/logging_config.py` – configure_logging()

**TODO list**:
```python
# TODO: Uncomment scrub_event processor để kích hoạt PII scrubbing
```

### 2.4 `app/pii.py` – PII_PATTERNS

**TODO list**:
```python
# TODO: Thêm pattern Passport, Vietnamese address keywords
```

---

## 3. Kế hoạch thực hiện (Phân theo ưu tiên)

### Phase 1: Core TODOs (BẮT BUỘC – ảnh hưởng validate_logs score)

#### Task 1.1 – Fix `app/middleware.py`
- Implement correlation ID (format `req-<8 hex chars>`)
- Clear contextvars trước mỗi request
- Bind `correlation_id` vào structlog
- Thêm `x-request-id` và `x-response-time-ms` vào response headers

#### Task 1.2 – Fix `app/main.py`
- Bind context vars trong `/chat`: `user_id_hash`, `session_id`, `feature`, `model`, `env`
- Gọi `hash_user_id()` cho `user_id`
- Lấy `model` từ `agent.model` hoặc env var

#### Task 1.3 – Fix `app/logging_config.py`
- Uncomment `scrub_event` processor
- Đảm bảo thứ tự processor đúng (PII scrub TRƯỚC khi ghi file)

#### Task 1.4 – Mở rộng `app/pii.py`
- Thêm pattern `passport`: `r"[A-Z]{1,2}\d{6,9}"`
- Thêm pattern `ssn_vn` (CMND 9 số): `r"\b\d{9}\b"`
- Thêm pattern `vn_address_keyword` (tùy chọn)

---

### Phase 2: Bonus Items (LẤY ĐIỂM EXTRA)

#### Task 2.1 – Audit Logs tách riêng (+2đ)
- Tạo `app/audit_logger.py`: Logger riêng ghi vào `data/audit.jsonl`
- Log các sự kiện security-sensitive: login attempt, PII detected, incident enable/disable
- Gọi audit logger trong `/incidents/{name}/enable` và `/incidents/{name}/disable`

#### Task 2.2 – Cost Optimization Metrics (+3đ)
- Thêm field `model_tier` vào metrics (cheap/standard/premium)
- Thêm endpoint `/metrics/cost-breakdown` trả về cost by feature
- Tạo script `scripts/cost_report.py`: so sánh cost trước/sau khi optimize
- Document số liệu before/after trong blueprint

#### Task 2.3 – Script Tự Động Hóa Custom (+2đ)
- Tạo `scripts/smoke_test.py`: chạy 10 requests tự động, kiểm tra correlation_id, PII, validate output
- Tích hợp vào một lệnh: `python scripts/smoke_test.py --full`

#### Task 2.4 – Dashboard Đẹp (+3đ)
- Tạo `app/dashboard.py`: endpoint `/dashboard` trả về HTML dashboard tích hợp sẵn
- Dùng Chart.js để render 6 panels trực tiếp từ `/metrics` endpoint
- Auto-refresh mỗi 15 giây
- Hiển thị SLO threshold lines rõ ràng

---

### Phase 3: Config & Documentation

#### Task 3.1 – Hoàn thiện `config/slo.yaml`
- Cập nhật target values thực tế từ metrics đã chạy
- Thêm SLI `quality_score_avg`

#### Task 3.2 – Hoàn thiện `config/alert_rules.yaml`
- Đảm bảo đủ 3 alert rules với runbook links
- Thêm alert thứ 4: `low_quality_score` (bonus)

#### Task 3.3 – Điền `docs/blueprint-template.md`
- Điền đầy đủ team metadata, evidence, incident response
- Thêm section bonus items
- Thêm screenshots paths

#### Task 3.4 – Viết `lab-guide.md`
- Mô tả bài tập, những gì đã làm
- Hướng dẫn nộp bài
- Giải thích cách lấy điểm extra

---

### Phase 4: Testing & Verification

#### Task 4.1 – Chạy validate_logs.py
```bash
# Khởi động app
uvicorn app.main:app --reload

# Gửi requests
python scripts/load_test.py --concurrency 5

# Validate
python scripts/validate_logs.py
# Mục tiêu: 100/100
```

#### Task 4.2 – Kiểm tra Langfuse traces
- Gửi ≥ 10 requests
- Xác nhận traces hiển thị trên Langfuse dashboard

#### Task 4.3 – Chạy tests
```bash
pytest tests/ -v
```

#### Task 4.4 – Test incident scenarios
```bash
python scripts/inject_incident.py --scenario rag_slow
python scripts/load_test.py
python scripts/inject_incident.py --scenario rag_slow --disable
```

---

## 4. Thứ tự thực hiện (Build Order)

```
1. middleware.py    → correlation ID (ảnh hưởng TẤT CẢ score)
2. main.py         → log enrichment (user_id_hash, session, feature, model)
3. logging_config.py → PII scrub processor ON
4. pii.py          → thêm patterns
5. [BONUS] audit_logger.py → audit logs riêng
6. [BONUS] dashboard.py   → HTML dashboard với Chart.js
7. [BONUS] cost_report.py → metrics before/after
8. [BONUS] smoke_test.py  → auto-test script
9. config/slo.yaml        → cập nhật values
10. config/alert_rules.yaml → thêm alert thứ 4
11. docs/blueprint-template.md → điền đầy đủ
12. validate_logs.py run → verify 100/100
13. lab-guide.md          → tài liệu hướng dẫn
```

---

## 5. Danh sách files cần tạo/sửa

| File | Hành động | Ghi chú |
|------|-----------|---------|
| `app/middleware.py` | **SỬA** | Implement 4 TODOs |
| `app/main.py` | **SỬA** | Implement bind_contextvars TODO |
| `app/logging_config.py` | **SỬA** | Uncomment scrub_event |
| `app/pii.py` | **SỬA** | Thêm passport + CMND patterns |
| `app/audit_logger.py` | **TẠO MỚI** | BONUS: audit logs |
| `app/dashboard.py` | **TẠO MỚI** | BONUS: HTML dashboard |
| `scripts/smoke_test.py` | **TẠO MỚI** | BONUS: auto test script |
| `scripts/cost_report.py` | **TẠO MỚI** | BONUS: cost analysis |
| `config/slo.yaml` | **CẬP NHẬT** | Thêm quality SLI |
| `config/alert_rules.yaml` | **CẬP NHẬT** | Thêm alert thứ 4 |
| `docs/blueprint-template.md` | **ĐIỀN** | Team report |
| `plan.md` | **TẠO** | File này |
| `lab-guide.md` | **TẠO** | Hướng dẫn tổng kết |

---

## 6. Rủi ro và cách xử lý

| Rủi ro | Mức độ | Xử lý |
|--------|--------|-------|
| Langfuse API key không có → traces không lên | CAO | Dùng mock `observe()` đã có sẵn trong `tracing.py`, hoặc đăng ký Langfuse free |
| `validate_logs.py` fail do path | TRUNG | Chạy từ root dir của project |
| PII regex false positive | THẤP | Test kỹ với `test_pii.py` |
| `data/logs.jsonl` bị stale | THẤP | Xóa file trước khi test lại |
| Dashboard port conflict | THẤP | Kiểm tra port 8000 free trước |

---

## 7. Checklist hoàn thành

### Bắt buộc (Passing Criteria)
- [ ] `validate_logs.py` ≥ 80/100 (mục tiêu 100/100)
- [ ] Correlation ID không còn "MISSING" trong logs
- [ ] Tất cả API logs có `user_id_hash`, `session_id`, `feature`, `model`
- [ ] PII bị redact (email, phone, credit card)
- [ ] ≥ 10 traces trong Langfuse (hoặc mock traces)
- [ ] Dashboard 6 panels
- [ ] ≥ 3 alert rules với runbook links
- [ ] `blueprint-template.md` điền đầy đủ

### Extra (Bonus Points)
- [ ] Audit logs tách riêng vào `data/audit.jsonl` (+2đ)
- [ ] Cost report script với số liệu before/after (+3đ)
- [ ] HTML dashboard với Chart.js auto-refresh (+3đ)
- [ ] Smoke test script tự động (+2đ)

---

## 8. Lệnh chạy nhanh

```bash
# Cài dependencies
pip install -r requirements.txt

# Copy env
cp .env.example .env

# Khởi động server
uvicorn app.main:app --reload

# Terminal 2: Load test
python scripts/load_test.py --concurrency 5

# Terminal 2: Inject incident để demo
python scripts/inject_incident.py --scenario rag_slow
python scripts/load_test.py --concurrency 3
python scripts/inject_incident.py --scenario rag_slow --disable

# Verify
python scripts/validate_logs.py

# Tests
pytest tests/ -v

# Bonus: Smoke test
python scripts/smoke_test.py --full

# Bonus: Cost report  
python scripts/cost_report.py
```

---

*Plan được tạo tự động bởi Claude Code sau khi phân tích toàn bộ repo Lab13-Observability*
