# Checklist ảnh cần chụp trước khi nộp

Không chụp hoặc crop bỏ sidebar có email tài khoản, secret key và phần `resourceAttributes` có Langfuse public key. Giữ nguyên trace ID, session ID, correlation ID, timestamp và metadata cần chấm.

## Ảnh bắt buộc

### 1. Danh sách tối thiểu 10 traces

- Mở Langfuse → Tracing.
- Chọn time range chứa lần chạy gần nhất; có thể lọc tag `lab`.
- Đảm bảo ảnh nhìn thấy ít nhất 10 dòng hoặc count ≥ 10.
- Lưu: `submission/evidence/trace-list-10-plus.png`.
- Đối chiếu danh sách text: `submission/evidence/trace-list-final.txt`.

### 2. Challenge trace waterfall

- Mở trace ID `5d8f2f0f8f67da6c8cb7cf31467d2bb9`.
- Expand toàn bộ waterfall để nhìn thấy `agent.run`, `rag.retrieve`, `llm.generate` và duration.
- Mở metadata để nhìn thấy session `k3-challenge-s01` và correlation ID `req-d1d6dd31`.
- Lưu: `submission/evidence/challenge-trace-waterfall.png`.

### 3. Hai prompt versions

- Mở Langfuse → Prompts → `day13-chat`.
- Ảnh phải nhìn thấy version 1 có label `baseline` và version 2 có label `candidate`.
- Lưu: `submission/evidence/prompt-label-before-rollback-v2.png` (ảnh này đồng thời chứng minh trạng thái production/version 2 trước rollback).

### 4. Rollback production

- Ảnh trước rollback: `prompt-label-before-rollback-v2.png` và trace `trace-production-v2.png` (production/version 2).
- Trong Langfuse, chuyển label `production` từ version 2 về version 1.
- Restart API hoặc chờ prompt cache 60 giây, rồi gửi một request mới với `LANGFUSE_PROMPT_LABEL=production`.
- Chụp trace mới có `prompt_name=day13-chat`, `prompt_label=production`, `prompt_version=1`.
- Lưu: `submission/evidence/prompt-rollback-production-v1.png`.
- Ghi trace ID mới vào `submission/REPORT.md`.

### 5. Dashboard runtime và challenge metric

- Chạy API: `uvicorn app.main:app --reload --env-file .env`.
- Nếu dữ liệu đã quá 60 phút, chạy lại baseline/challenge rồi disable incident sau khi chạy.
- Mở `http://127.0.0.1:8000/dashboard`.
- Ảnh phải nhìn thấy đủ 6 panel, `Last 60 minutes`, refresh 30 seconds, đơn vị và threshold/SLO.
- Ưu tiên chụp khi panel Latency thể hiện P95 vượt threshold để cùng ảnh chứng minh metric symptom của challenge.
- Lưu: `submission/evidence/dashboard-runtime.png`.

## Ảnh nên có

### 6. Health và môi trường

- Mở `http://127.0.0.1:8000/health`.
- Ảnh nhìn thấy `ok: true` và `tracing_enabled: true`; không chụp file `.env`.
- Lưu: `submission/evidence/health.png`.

## Kiểm tra ba ảnh đang có

- `trace-baseline-v1.png`: giữ metadata baseline/version 1, crop email và public key.
- `trace-candidate-v2.png`: giữ metadata candidate/version 2, crop email và public key.
- `trace-production-v2.png`: giữ metadata production/version 2, crop email và public key.

Sau khi chụp đủ ảnh, cập nhật `Commit SHA cuối` và trace ID rollback trong `submission/REPORT.md`, rồi commit toàn bộ evidence.
