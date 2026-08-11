# Template Alert và Runbook

Mỗi alert phải dựa trên triệu chứng người dùng hoặc SLO, không dựa trực tiếp vào tên implementation nội bộ.

## Alert 1

- Tên: User-facing latency SLO breach
- Severity: High
- SLI/SLO liên quan: `latency_p95_ms`; P95 ≤ 3000 ms trong 99.5% cửa sổ đo.
- Điều kiện và thời gian duy trì: P95 của `response_sent.latency_ms` > 3000 ms liên tục 5 phút.
- Ảnh hưởng tới người dùng: Người dùng phải chờ quá lâu để nhận câu trả lời.
- Ba bước kiểm tra đầu tiên:
  1. Mở panel Latency, xác nhận P95/P99 tăng và xác định time range bị ảnh hưởng.
  2. Lọc các trace chậm trong cùng time range, so sánh duration của `rag.retrieve` và `llm.generate`.
  3. Tìm log `rag_retrieval_completed` bằng correlation ID của trace và kiểm tra `latency_ms`, feature, session.
- Mitigation tạm thời: Tắt incident nếu đang bật; chuyển sang context cache/fallback và giới hạn thời gian retrieval.
- Owner: AI Platform on-call

## Alert 2

- Tên: Elevated chat error rate
- Severity: Critical
- SLI/SLO liên quan: `error_rate_pct`; error rate ≤ 2% trong 99% cửa sổ đo.
- Điều kiện và thời gian duy trì: `request_failed / request_received * 100 > 2%` liên tục 5 phút.
- Ảnh hưởng tới người dùng: Nhiều người dùng không nhận được câu trả lời từ API chat.
- Ba bước kiểm tra đầu tiên:
  1. Mở panel Errors để xác định error type và feature chịu ảnh hưởng nhiều nhất.
  2. Mở một trace lỗi trong cùng time range, tìm span đầu tiên có trạng thái lỗi.
  3. Tra log `request_failed` theo correlation ID và kiểm tra `error_type` cùng payload đã redact.
- Mitigation tạm thời: Tắt dependency/incident gây lỗi, kích hoạt fallback và giảm concurrency nếu upstream quá tải.
- Owner: AI Platform on-call

## Alert 3

- Tên: Answer quality degradation
- Severity: Medium
- SLI/SLO liên quan: `quality_score_avg`; quality proxy trung bình ≥ 0.75 trong 95% cửa sổ đo.
- Điều kiện và thời gian duy trì: Trung bình `response_sent.quality_score` < 0.75 liên tục 15 phút.
- Ảnh hưởng tới người dùng: Câu trả lời có khả năng thiếu context hoặc không đáp ứng câu hỏi.
- Ba bước kiểm tra đầu tiên:
  1. Mở panel Quality và phân đoạn theo feature để xác định phạm vi ảnh hưởng.
  2. So sánh trace của prompt `production` với `baseline`, kiểm tra prompt version và số document retrieval.
  3. Tra log cùng correlation ID để kiểm tra feature, latency và `payload.doc_count` của retrieval.
- Mitigation tạm thời: Rollback label `production` về prompt version ổn định gần nhất và xác nhận bằng một trace mới.
- Owner: AI Quality on-call
