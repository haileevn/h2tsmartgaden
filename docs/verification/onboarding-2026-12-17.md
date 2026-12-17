# Nghiệm thu onboarding và firmware studio — 2026-12-17

- BUILD_VERIFIED: PlatformIO ESP32-C3 / DevKitM-1 tham chiếu, firmware release ceb1521283d62656, bốn images/checksum/offset được export từ toolchain. RAM42.756, application code1.047.448 bytes, partition1.310.720 bytes. RF khởi tạo trước sinh secret bằng esp_random.
- TEST_VERIFIED: 44 Pytest; 28 Vitest; Ruff; TypeScript; Next.js production Docker build.
- TEST_VERIFIED: 16 native safety scenarios, gồm tắt van/chặn start khi setup và không xóa emergency lock.
- SIMULATION_VERIFIED: 11/11 Playwright, gồm quyền flash, cấp/thu hồi, Web Serial RPC giả, factory registration + ticket API thật, mật khẩu Wi-Fi không gửi API, trang firmware portal thật với HTTP/radio mô phỏng, desktop/mobile không tràn ngang.
- SIMULATION_VERIFIED: scripts/provisioning_smoke.py trong Docker, PostgreSQL thật migration0005/RLS, hardware-bound ticket và retry receipt, ownership conflict, automatic credential watcher, MQTT TLS và telemetry/application ACK, Device hiện trong đúng tenant dashboard ở DISABLED/INVALID/uncommissioned.
- Cấu hình production Compose validate thành công, các dịch vụ vẫn bind loopback.

Không HARDWARE_VERIFIED: không mở cổng USB thật, không nạp board, không mở van, chưa thử AP/radio, NVS power cut hoặc captive portal trên điện thoại thật. Không thay DNS hoặc public deployment. sg.h2t.dev là endpoint cấu hình đích; cần VPS/routing, DNS và certificate HTTPS/MQTT thực trước cloud bootstrap trên thiết bị.

Screenshots từ kiểm thử: firmware-studio-desktop.png, firmware-studio-mobile.png, esp32-local-dashboard.png. Secrets hiển thị trong ảnh là giá trị giả của USB/AP mock, không dùng cho hardware.
