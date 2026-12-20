# Hiệu chuẩn cảm biến và trạng thái MQTT — 2026-12-20

Người dùng xác nhận Capacitive Soil Moisture v2, AOUT nối GPIO0, Wi-Fi/IP có nhưng OLED còn cần hiệu chuẩn. Chưa truy cập USB hoặc đo board của người dùng trong phiên này.

## Đã chạy

- BUILD_VERIFIED: Next production build, TypeScript; cả bốn PlatformIO targets và private firmware packages.
- TEST_VERIFIED: 84 Pytest, 56 Vitest, Ruff; native safety 17 scenarios, button/LED, OLED formatter/driver bus giả, Wi-Fi trial và sensor mapping.
- SIMULATION_VERIFIED: browser calibration flow với USB mô phỏng, lấy mốc 3000/1200 chỉ là dữ liệu thử; lưu measurement-only/DISABLED, không gửi mốc tới cloud, chặn lưu khi cửa sổ Setup đóng, desktop/mobile. Hai browser board tests và bảy setup/studio/calibration tests đã qua. Lượt đầu setup/studio dùng sai WEB_ORIGIN ở stack kiểm thử và bị CSRF từ chối; sau khi đặt đúng Origin, bảy test đạt. API dùng database SQLite tạm và tài khoản riêng, không kết luận PostgreSQL RLS mới từ lượt browser này.
- Public TCP probe: sg.h2t.dev:443 reachable; :8883 timeout sau 5 giây từ môi trường kiểm tra. Chưa xác nhận nguyên nhân firewall/DNS/broker phía VPS và chưa đổi cấu hình server.

## Hành vi

USB `calibrate_sensor` yêu cầu cửa sổ Setup, giữ nút vật lý, hai mốc ADC hợp lệ và mẫu còn mới. Lưu một document NVS, mode DISABLED, chưa commissioning; main loop áp dụng rồi lấy mẫu lại. Không đổi credentials/ownership, không reset budget/lock và không có thao tác mở van. Mẫu lỗi/chưa hiệu chuẩn báo moisture=null thay vì 0% giả. Chế độ/calibration/commissioning cập nhật trên cloud chỉ từ telemetry mới. False từ firmware không xóa platform emergency lock.

OLED hiện ADC khi chưa hiệu chuẩn và phần trăm khi có số đo hợp lệ. Trên `/setup` có MQTT host/port, clock/NTP, MQTT state và hướng dẫn chẩn đoán. Lưu hiệu chuẩn hoạt động qua USB ngay cả khi MQTT offline; sau đó server vẫn cần thông MQTT TCP8883 để nhận telemetry. Không dùng endpoint mô phỏng cho board thật.

## Gói cuối

| Profile | Release |
|---|---|
| C3 Super Mini | `086136a5ccd3caf1` |
| ESP32 WROOM | `9e61711c47273171` |
| S2 Saola | `d4c3412298cc8d92` |
| S3 DevKitC N8 | `b949fc72a88e9640` |

Chưa HARDWARE_VERIFIED: chưa đo ADC/noise/stuck sensor, kiểm tra nguồn/driver, NVS power-cut, OLED, radio hoặc MQTT TLS của board thật. Không flash hoặc mở van. Người dùng cần redeploy toàn stack API/web/worker qua Coolify rồi nạp firmware phù hợp một lần, giữ NVS và ngắt nguồn van. Ảnh sensor-calibration-desktop/mobile được tạo từ browser mô phỏng, không phải ảnh số đo thực.
