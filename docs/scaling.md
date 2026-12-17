# Mở rộng hệ thống

Mục tiêu master prompt là 500 thiết bị gửi mỗi 60 giây, khoảng 720.000 readings/ngày. Chưa có load test chứng minh đạt mục tiêu này.

Hiện có unique event dedup, tenant/device indexes, bounded query responses, transactional outbox, Redis rate limiter và worker retry. Dashboard hiện poll 5 giây và WS invalidate, cần tối ưu event fanout khi tăng số người dùng. Ingestion ghi từng event, chưa batch insert hoặc partition telemetry.

Cần load test thực, quan sát ingestion/command latency, DB connection pool, queue depth và retention. Sau đó cân nhắc partition theo thời gian, hourly/daily aggregates, nhiều worker với broker distribution và metrics Prometheus. Không tăng số thiết bị trước khi kiểm tra CPU, disk và backup duration.
