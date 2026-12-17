# API H2T

OpenAPI trực tiếp tại http://localhost:8000/docs. API version `/api/v1`. Đăng nhập dùng cookie. Các endpoint nghiệp vụ cần `X-Tenant-ID`, membership được kiểm tra lại ở server.

Các nhóm đã có gồm auth, tenants, houses/zones/plants, device claim/assignment, dashboard, approvals, tasks, rules, notifications, Telegram linking, export và platform administration. Danh sách route chính xác nằm trong OpenAPI, tránh dùng danh sách yêu cầu gốc như danh sách endpoint đã hoàn thành.

HTTP 401 yêu cầu đăng nhập, 403 thiếu quyền, 404 tài nguyên ngoài scope hoặc không tồn tại, 409 xung đột nghiệp vụ, 422 input không hợp lệ, 429 vượt rate limit. Redis dùng limiter chia sẻ giữa API workers. Authenticated mutation chặn Origin khác WEB_ORIGIN. Không đưa secrets trong lỗi database.

Dashboard trả tối đa 200 record mỗi nhóm. Cursor pagination, sorting và CRUD đầy đủ vẫn cần hoàn thiện trước production. Device/plant telemetry endpoint hiện trả 200 số đo gần nhất.
