# Báo cáo Day 13 Observability

## 1. Thông tin nhóm

- Tên nhóm:
- Repository URL:
- Commit SHA cuối:
- Thành viên và vai trò:

## 2. Kết quả kỹ thuật

- Baseline `validate_logs.py`: 30/100 trước khi triển khai correlation ID và enrichment.
- Điểm `validate_logs.py`: 100/100 (`evidence/validate-logs-final.txt`).
- Tổng số traces: Chưa thực hiện; cần cấu hình Langfuse ở checkpoint tiếp theo.
- Số PII leak còn lại: 0 trong bộ 10 sample requests.
- Link/đường dẫn dashboard:

## 3. Logging và tracing

- Evidence correlation ID: `evidence/logging-redaction-samples.jsonl`.
- Evidence PII redaction: `evidence/logging-redaction-samples.jsonl` và `evidence/validate-logs-final.txt`.
- Evidence trace waterfall:
- Giải thích một span đáng chú ý:

## 4. Prompt versioning

- Prompt name:
- Version/label baseline:
- Version/label candidate:
- Trace ID của mỗi version:
- Bằng chứng đổi label hoặc rollback:

## 5. Dashboard, SLO và alerts

- Kết quả `validate_dashboard.py`:
- Evidence dashboard:
- SLO đã chọn và lý do:
- Alert rules và runbook:

## 6. Điều tra challenge

- Challenge ID:
- Triệu chứng từ metrics:
- Trace ID liên quan:
- Log line/correlation ID liên quan:
- Root cause:
- Fix action:
- Preventive measure:

## 7. Đóng góp cá nhân

Với mỗi thành viên, ghi rõ nhiệm vụ và link commit/PR tương ứng.

| Thành viên | Phần việc | Commit/PR | Điều đã học |
|---|---|---|---|
| | | | |
