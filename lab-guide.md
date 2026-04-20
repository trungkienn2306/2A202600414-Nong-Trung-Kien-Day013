# Lab Guide – Day 13: Observability

> Tài liệu này mô tả những gì đã được triển khai, cách chạy hệ thống, cách nộp bài, và cách lấy điểm extra.

---

## 1. Bài tập là gì?

**Day 13 Observability Lab** yêu cầu sinh viên hoàn thiện một ứng dụng FastAPI đóng vai trò "AI agent" và bổ sung đầy đủ lớp quan sát (observability):

| Thành phần | Yêu cầu |
|-----------|---------|
| **Structured logging** | JSON log có schema chuẩn (ts, level, event, service, correlation_id) |
| **Correlation ID** | Mỗi request có ID dạng `req-<8 hex>`, truyền xuyên suốt log và response header |
| **Log enrichment** | Mỗi log API chứa `user_id_hash`, `session_id`, `feature`, `model`, `env` |
| **PII scrubbing** | Email, SĐT, CCCD, thẻ tín dụng, hộ chiếu bị redact hoàn toàn trước khi ghi log |
| **Tracing (Langfuse)** | ≥ 10 traces có metadata đầy đủ (user_id_hash, session_id, tags, token usage) |
| **Dashboard 6 panels** | Latency, Traffic, Errors, Cost, Tokens, Quality – có SLO threshold line |
| **Alert rules** | ≥ 3 rules với runbook links |
| **Incident response** | Chạy `inject_incident.py`, phân tích root cause qua traces + logs |
| **Blueprint report** | Điền `docs/blueprint-template.md` đầy đủ |

**Thang điểm**: 60 điểm nhóm + 40 điểm cá nhân + 10 điểm bonus = **tối đa 110 điểm**.

---

## 2. Những gì đã được triển khai

### 2.1 Core TODOs (bắt buộc)

#### `app/middleware.py` – CorrelationIdMiddleware ✅
- `clear_contextvars()` – xóa context trước mỗi request để tránh leak
- Extract `x-request-id` từ header hoặc tạo mới format `req-<8-char-hex>`
- `bind_contextvars(correlation_id=...)` – gắn vào mọi log trong request
- Thêm `x-request-id` và `x-response-time-ms` vào response headers

#### `app/main.py` – `/chat` endpoint ✅
- `bind_contextvars(user_id_hash, session_id, feature, model, env)` trong mỗi request
- `user_id` được hash bằng SHA-256 (12 ký tự) trước khi log

#### `app/logging_config.py` – configure_logging() ✅
- Kích hoạt `scrub_event` processor (PII scrub TRƯỚC khi ghi disk)
- Thứ tự: `merge_contextvars → add_log_level → TimeStamper → scrub_event → file → console`

#### `app/pii.py` – PII patterns ✅
Đã thêm vào bên cạnh các patterns gốc:
- `passport`: `[A-Z]{1,2}\d{6,9}` – số hộ chiếu quốc tế
- `cmnd`: `\d{9}` (không kề số khác) – CMND 9 số cũ
- `vn_address`: từ khóa địa chỉ VN (đường, phường, quận, tỉnh...)

---

### 2.2 Bonus Items (điểm extra)

#### `app/audit_logger.py` – Audit logs tách riêng (+2đ) ✅
- Ghi vào `data/audit.jsonl` (file riêng, không lẫn với `data/logs.jsonl`)
- Mỗi sự kiện có: `ts`, `type=audit`, `action`, `actor`, `outcome`, `target`, `detail`
- Kích hoạt tự động khi: enable/disable incident qua API

#### `app/dashboard.py` – HTML Dashboard đẹp (+3đ) ✅
- Endpoint: `GET http://localhost:8000/dashboard`
- 6 panels đầy đủ theo `docs/dashboard-spec.md`:
  1. Latency P50/P95/P99 (bar chart + SLO line đỏ tại 3000ms)
  2. Traffic – tổng số requests
  3. Error breakdown (pie chart)
  4. Cost USD – bar so sánh với SLO budget
  5. Tokens In / Out
  6. Quality Score – so sánh với ngưỡng 0.75
- **Auto-refresh 15 giây**, SLO threshold lines màu đỏ, dark theme chuyên nghiệp
- Dùng Chart.js CDN – không cần cài thêm

#### `scripts/smoke_test.py` – Tự động hóa (+2đ) ✅
6 checks tự động:
1. Health check
2. Correlation ID format và header
3. PII scrubbing (gửi email + SĐT, kiểm tra không leak)
4. Metrics endpoint đủ fields
5. Log file quality (không PII leak, có correlation_id hợp lệ)
6. Incident flow (enable → request → disable)

#### `scripts/cost_report.py` – Cost optimization (+3đ) ✅
- `--baseline`: lưu metrics hiện tại làm baseline
- `--compare`: so sánh trước/sau (% tiết kiệm cost, token reduction)
- Hiển thị bảng delta chi tiết với arrows ▲/▼

---

## 3. Cách chạy hệ thống

### Bước 1 – Cài đặt
```bash
cd E:\LabAIThucChien\Lab13-Observability

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/Mac

pip install -r requirements.txt
cp .env.example .env
```

### Bước 2 – Khởi động server
```bash
uvicorn app.main:app --reload
# Server chạy tại http://127.0.0.1:8000
```

### Bước 3 – Gửi requests (Terminal 2)
```bash
# Gửi 10 request mẫu (đủ để validate + traces)
python scripts/load_test.py

# Hoặc gửi song song (concurrency 5)
python scripts/load_test.py --concurrency 5
```

### Bước 4 – Kiểm tra validate_logs
```bash
python scripts/validate_logs.py
# Kết quả mục tiêu: 100/100
```

### Bước 5 – Smoke test đầy đủ
```bash
python scripts/smoke_test.py --full
# Tất cả 6 checks phải pass ✅
```

### Bước 6 – Demo incident
```bash
# Enable slow RAG
python scripts/inject_incident.py --scenario rag_slow

# Gửi requests – thấy latency >2500ms
python scripts/load_test.py --concurrency 3

# Restore
python scripts/inject_incident.py --scenario rag_slow --disable
```

### Bước 7 – Cost report (bonus)
```bash
# Lưu baseline
python scripts/cost_report.py --baseline

# Chạy thêm requests...
python scripts/load_test.py

# So sánh
python scripts/cost_report.py --compare
```

### Bước 8 – Mở Dashboard (bonus)
```
http://localhost:8000/dashboard
```
Auto-refresh 15s. SLO breach hiển thị màu đỏ.

---

## 4. Kiểm tra Langfuse Traces

Nếu **có Langfuse account**:
1. Đăng ký tại https://cloud.langfuse.com (free tier đủ dùng)
2. Tạo project → lấy `Public Key` và `Secret Key`
3. Điền vào `.env`:
   ```
   LANGFUSE_PUBLIC_KEY=pk-lf-...
   LANGFUSE_SECRET_KEY=sk-lf-...
   LANGFUSE_HOST=https://cloud.langfuse.com
   ```
4. Restart server, gửi ≥ 10 requests
5. Vào Langfuse dashboard → Traces → xác nhận ≥ 10 traces có metadata

Nếu **không có Langfuse**: Hệ thống fallback hoạt động tự động (mock `observe()` trong `tracing.py`). Traces sẽ không hiện nhưng app vẫn chạy bình thường.

---

## 5. Cách nộp bài

### 5.1 Commit tất cả thay đổi
```bash
git add app/middleware.py app/main.py app/logging_config.py app/pii.py
git add app/audit_logger.py app/dashboard.py
git add scripts/smoke_test.py scripts/cost_report.py
git add config/slo.yaml config/alert_rules.yaml docs/alerts.md
git add docs/blueprint-template.md plan.md lab-guide.md
git commit -m "feat: complete observability lab with all TODOs and bonus items"
git push
```

### 5.2 Điền blueprint-template.md
- Mở `docs/blueprint-template.md`
- Điền tên thật, repo URL, link commit của từng thành viên
- Chụp screenshot theo yêu cầu (xem `docs/grading-evidence.md`)

### 5.3 Chụp ảnh bằng chứng
| Screenshot cần có | Cách lấy |
|------------------|---------|
| Correlation ID trong log | Xem `data/logs.jsonl`, tìm `"correlation_id":"req-..."` |
| PII redaction | Gửi message có email/SĐT, xem log hiện `[REDACTED_EMAIL]` |
| Langfuse traces | Chụp màn hình Langfuse dashboard với ≥ 10 traces |
| Dashboard 6 panels | Chụp http://localhost:8000/dashboard |
| Alert rules | Chụp `config/alert_rules.yaml` |
| Cost before/after | `python scripts/cost_report.py --compare` |
| Audit log | Xem `data/audit.jsonl` sau khi enable/disable incident |

### 5.4 Nộp cho giảng viên
- Push code lên GitHub
- Submit link repo + link `docs/blueprint-template.md`
- Chuẩn bị demo live (5-10 phút): chạy server, gửi requests, show dashboard, inject incident

---

## 6. Điểm extra – Cách lấy 10/10 bonus

| Bonus | Điểm | Cách chứng minh |
|-------|-----:|----------------|
| Cost optimization | +3đ | Chạy `scripts/cost_report.py --baseline` → load test → `--compare`. Screenshot bảng delta. Giải thích trong blueprint section 6. |
| Dashboard đẹp | +3đ | Mở http://localhost:8000/dashboard, chụp screenshot 6 panels với SLO lines. Giải thích Chart.js + auto-refresh trong demo. |
| Script tự động hóa | +2đ | Chạy `python scripts/smoke_test.py --full`, chụp output "All checks passed". Giải thích 6 checks tự động. |
| Audit logs tách riêng | +2đ | Chạy incident enable/disable, show `data/audit.jsonl` với các records riêng biệt. Giải thích `app/audit_logger.py`. |

**Tổng bonus: 10/10 điểm** – toàn bộ đã được implement trong codebase này.

---

## 7. Kiến trúc tổng quan

```
Request → CorrelationIdMiddleware
            ├── clear_contextvars()
            ├── generate/extract correlation_id (req-<8hex>)
            └── bind_contextvars(correlation_id=...)
                      ↓
          /chat endpoint
            ├── bind_contextvars(user_id_hash, session_id, feature, model, env)
            ├── log.info("request_received") → scrub_event → data/logs.jsonl
            ├── agent.run() → @observe() → Langfuse trace
            │     ├── mock_rag.retrieve() [may sleep if rag_slow]
            │     └── mock_llm.generate() [may spike tokens if cost_spike]
            ├── metrics.record_request(latency, cost, tokens, quality)
            └── log.info("response_sent") → scrub_event → data/logs.jsonl

/incidents/{name}/enable → audit_logger.audit("incident_enable") → data/audit.jsonl
/dashboard              → Chart.js 6-panel HTML, polls /metrics every 15s
/metrics                → snapshot() dict (latency P50/P95/P99, cost, tokens, quality)
```

---

## 8. Files đã tạo/sửa

| File | Loại | Mô tả |
|------|------|-------|
| `app/middleware.py` | **SỬA** | Implement correlation ID đầy đủ |
| `app/main.py` | **SỬA** | bind_contextvars + audit + dashboard route |
| `app/logging_config.py` | **SỬA** | Kích hoạt scrub_event processor |
| `app/pii.py` | **SỬA** | Thêm passport, CMND, VN address patterns |
| `app/audit_logger.py` | **TẠO** | BONUS: audit trail → data/audit.jsonl |
| `app/dashboard.py` | **TẠO** | BONUS: Chart.js HTML dashboard |
| `scripts/smoke_test.py` | **TẠO** | BONUS: 6-check automation script |
| `scripts/cost_report.py` | **TẠO** | BONUS: before/after cost comparison |
| `config/slo.yaml` | **CẬP NHẬT** | Thêm quality SLI, units rõ ràng |
| `config/alert_rules.yaml` | **CẬP NHẬT** | Thêm alert #4 low_quality_score |
| `docs/alerts.md` | **CẬP NHẬT** | Thêm runbook #4 |
| `docs/blueprint-template.md` | **ĐIỀN** | Báo cáo nhóm đầy đủ |
| `plan.md` | **TẠO** | Kế hoạch thực hiện |
| `lab-guide.md` | **TẠO** | File này |

---

*Tài liệu này được tạo tự động sau khi hoàn thành toàn bộ bài lab Day 13 Observability.*
