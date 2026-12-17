# Kiểm thử và nghiệm thu

Kết quả đã chạy trong phiên triển khai được cập nhật tại docs/verification/results.md. Không đánh đồng unit test, simulator, build và hardware verification.

Pytest dùng database SQLite tạm tách biệt để kiểm tra domain/security nhanh. `scripts/smoke.py` chạy API HTTP thật trong Docker và kiểm tra PostgreSQL non-owner RLS bằng hai tài khoản. `scripts/saas_smoke.py` kiểm tra platform plans, quota, expiry và claim race. `scripts/mqtt_acl_check.py` kiểm tra publish chéo topic qua TLS.

Playwright chạy Chromium trên website Docker, kiểm tra tạo tài nguyên qua API thật, responsive và auth errors. Native C++ tests chạy local safety engine không GPIO. PlatformIO build firmware ESP32-C3 không flash.

CI workflow có Python lint/tests, Next build/audit và firmware build. Workflow chưa chạy trên GitHub vì chưa push remote. Hardware commissioning và mục tiêu hiệu năng cần các bước riêng.
