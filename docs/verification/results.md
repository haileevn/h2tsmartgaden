# Kết quả kiểm chứng 2026-12-17

| Phần | Kết quả đã chạy | Mức nghiệm thu |
|---|---|---|
| Python lint | Ruff toàn bộ API, worker, bot, scripts, simulator và tests | TEST_VERIFIED |
| Backend security/domain | 28 Pytest tests, xem lần chạy cuối trong IMPLEMENTATION_STATUS | TEST_VERIFIED |
| PostgreSQL | Migrations 0001–0003, non-owner RLS, hai tài khoản độc lập | TEST_VERIFIED |
| Claim concurrency | Hai tài khoản claim cùng hardware ID, kết quả 201 và 409 | TEST_VERIFIED |
| SaaS | Platform authorization, cấp plan, quota, subscription expiry không khóa thiết bị | TEST_VERIFIED |
| MQTT | TLS handshake, telemetry, approval, command, ACK, result và cross-topic ACL | SIMULATION_VERIFIED |
| Next.js | Production build, TypeScript, các route /, /account, /platform | BUILD_VERIFIED |
| Dependency frontend | npm audit không còn vulnerability ở lần kiểm tra đã chạy | TEST_VERIFIED |
| Website E2E | Chromium đăng ký, tạo nhà/khu vực/cây, desktop/mobile, sai mật khẩu/Origin, account profile và platform authorization | TEST_VERIFIED |
| Safety C++ | 14 tình huống native chạy thành công, PlatformIO native build | TEST_VERIFIED |
| ESP32-C3 | PlatformIO build, chưa flash | BUILD_VERIFIED |
| Backup | Dump mã hóa và restore vào database kiểm thử mới | TEST_VERIFIED |
| Production overlay | Compose config validation, chưa triển khai | BUILD_VERIFIED |
| Telegram/SMTP | Bot container build thành công, chưa gửi qua dịch vụ thật | IMPLEMENTED một phần |
| Phần cứng | Chưa có board/linh kiện để kiểm thử | PLANNED |
| Performance | Chưa load test 500 thiết bị | PLANNED |

Ảnh kiểm thử nằm ở dashboard-desktop.png và dashboard-mobile.png. Playwright JSON report lưu tại playwright-results.json. Các ảnh chỉ chứa dữ liệu tài khoản kiểm thử được tạo bằng API thật.

Không có tuyên bố PRODUCTION_READY hoặc HARDWARE_VERIFIED. Cảnh báo còn thấy trong unit tests là DeprecationWarning từ Starlette TestClient/AnyIO, không phải test failure.

Simulator có reconnect backoff khi broker credentials watcher chưa áp dụng sau claim. Các lần thất bại tích hợp trước đây đã được dùng để sửa lỗi, chỉ lần kiểm tra thành công mới được ghi nghiệm thu.

Lần tích hợp cuối sau reconnect fix chạy thành công toàn bộ smoke.py prepare/verify, mqtt_acl_check.py và saas_smoke.py trong một chuỗi dừng nếu có lỗi. E2E mở rộng account/profile/platform authorization đạt 2/2, backend 28/28, native 14/14.

## Web Serial installer

Trang /flash đã có build thành công, 23 Vitest tests kiểm tra flow/guards với adapter mô phỏng và 4 Chromium E2E kiểm tra page, asset hashes, chooser cancellation, busy port và unsupported browser. Python có thêm 4 package tests, toàn bộ suite là 32 tests. PlatformIO web-package xuất thành công bốn ảnh thật theo offsets. Không test nào ghi lên thiết bị vật lý. Ảnh tại flash-desktop.png và flash-mobile.png.

Lượt hồi quy cuối cho trang nạp và website đạt 6/6 Playwright tests. Build container web cuối thành công, /flash và firmware manifest trả HTTP 200, Web Serial policy serial=(self), web healthcheck healthy.

## Quyền flash theo tài khoản

Đã chạy migration 0004 và smoke PostgreSQL với các tài khoản test riêng. Cấp/thu hồi, private asset authorization, chặn self-grant, API role read-only trên grants đều qua. Backend 40/40 Pytest, frontend 25/25 Vitest, toàn bộ E2E 8/8, Next build và PlatformIO package thành công. Firmware không còn ở public của web. Phiên chưa đăng nhập bị chuyển về login, tài khoản chưa cấp quyền nhận 403.
