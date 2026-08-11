# Báo cáo Day 13 Observability

## 1. Thông tin nhóm

- Tên nhóm: Nhóm 1 người — Huỳnh Thị Hải Châu
- Repository URL: https://github.com/haichauht/Day13-K3-Observability
- Commit SHA cuối của phần triển khai và evidence: `c48dd59e78210c0bcb65f88fa5e584afc1d6f198`
- Thành viên và vai trò: Nhóm chỉ có 1 thành viên là Huỳnh Thị Hải Châu, phụ trách toàn bộ Logging & PII, tracing, prompt versioning, dashboard/SLO/alerts, incident investigation và report.

## 2. Kết quả kỹ thuật

- Baseline `validate_logs.py`: 30/100 trước khi triển khai correlation ID và enrichment.
- Điểm `validate_logs.py`: 100/100 (`evidence/validate-logs-final.txt`).
- Tổng số traces: tối thiểu 20 traces gần nhất được liệt kê trong `evidence/trace-list-final.txt`; ảnh giao diện có hơn 10 root traces tại `evidence/trace-list-10-plus.png`.
- Số PII leak còn lại: 0 trong 161 log records của lần kiểm tra cuối.
- Link/đường dẫn dashboard: endpoint `/dashboard` (mặc định `http://127.0.0.1:8000/dashboard`; lần chụp evidence dùng port `8014` do port mặc định không khả dụng); ảnh runtime tại `evidence/dashboard-runtime.png`.

## 3. Logging và tracing

- Evidence correlation ID: `evidence/logging-redaction-samples.jsonl`.
- Evidence PII redaction: `evidence/logging-redaction-samples.jsonl` và `evidence/validate-logs-final.txt`.
- Evidence trace waterfall của trace `5d8f2f0f8f67da6c8cb7cf31467d2bb9`: `evidence/challenge-trace-waterfall.png`.
- Giải thích một span đáng chú ý: trace trên thuộc session `k3-challenge-s01`, correlation ID `req-d1d6dd31`. Span `rag.retrieve` mất khoảng 2501 ms, trong khi toàn response mất 3855 ms. Log tương ứng nằm trong `evidence/challenge-summary.txt`; retrieval vượt threshold chính thức 2000 ms nên đây là span khoanh vùng root cause.

## 4. Prompt versioning

- Prompt name: `day13-chat`.
- Version/label baseline: version 1 / `baseline` (`evidence/trace-baseline-v1.png`).
- Version/label candidate: version 2 / `candidate` (`evidence/trace-candidate-v2.png`).
- Trace ID của mỗi version: baseline `89571681a48f3f6115d434d92f0dd2d6`; candidate `a5c0c7419ae9bbe97e6499801927b38a`.
- Bằng chứng đổi label trước/sau rollback: `evidence/prompt-label-before-rollback-v2.png` và `evidence/prompt-label-after-rollback-v1.png`. Production đã được chuyển sang version 2 trong trace `6d8f9e9616b50852b0326228ab574623` (`evidence/trace-production-v2.png`). Sau rollback, trace `8f87e656693794405be890d0616aa54a` xác nhận `prompt_label=production`, `prompt_version=1` và `prompt_source=langfuse` (`evidence/prompt-rollback-production-v1.png`).

## 5. Dashboard, SLO và alerts

- Kết quả `validate_dashboard.py`: `HỢP LỆ: 6/6 panel` (`evidence/validate-dashboard-final.txt`).
- Evidence dashboard: endpoint `/dashboard` đọc trực tiếp `data/logs.jsonl`, time range 60 phút và auto-refresh 30 giây (`evidence/dashboard-runtime.png`).
- SLO đã chọn và lý do: P95 latency ≤ 3000 ms để giới hạn thời gian chờ; error rate ≤ 2% để giữ độ tin cậy; daily cost ≤ 2.5 USD để kiểm soát ngân sách lab; quality proxy trung bình ≥ 0.75 để phát hiện suy giảm câu trả lời. Mục tiêu chi tiết nằm trong `config/slo.yaml`.
- Alert rules và runbook: ba symptom-based alerts cho latency, error rate và quality tại `config/alert_rules.yaml`; quy trình Metrics → Traces → Logs và mitigation tại `docs/alerts.md`.

## 6. Điều tra challenge

- Challenge ID: `day13-k3-observability-v1`.
- Triệu chứng từ metrics: P50/P95/P99 response latency = 2664/3624/3809 ms; P95 vượt threshold chính thức 2000 ms.
- Trace ID liên quan: `5d8f2f0f8f67da6c8cb7cf31467d2bb9`, session `k3-challenge-s01`.
- Log line/correlation ID liên quan: `req-d1d6dd31`; `rag_retrieval_completed.latency_ms=2501` và `response_sent.latency_ms=3855`, được lưu nguyên dòng đã loại PII trong `evidence/challenge-summary.txt`.
- Root cause: dependency retrieval chậm; span `rag.retrieve` vượt 2.5 giây và chiếm phần lớn latency trước khi LLM có thể sinh câu trả lời.
- Fix action: khôi phục/thay dependency retrieval chậm, đặt timeout cho retrieval và dùng fallback khi quá hạn.
- Preventive measure: alert riêng cho retrieval latency, cache tài liệu ổn định và thêm latency-budget test cho dependency.

## 7. Đóng góp cá nhân

Nhóm có một thành viên; toàn bộ phần triển khai và evidence dưới đây do Huỳnh Thị Hải Châu thực hiện.

| Thành viên | Phần việc | Commit/PR | Điều đã học |
|---|---|---|---|
| Huỳnh Thị Hải Châu | Structured JSON logging, correlation ID, PII redaction; named trace spans; runtime dashboard; SLO/alerts/runbook; challenge automation và report | `64acce5` cho logging/PII ban đầu; `c48dd59e78210c0bcb65f88fa5e584afc1d6f198` cho phần triển khai và evidence hoàn chỉnh | Liên kết symptom từ metrics với span cụ thể và log cùng correlation ID; quản lý prompt bằng version/label và rollback có kiểm chứng. |
