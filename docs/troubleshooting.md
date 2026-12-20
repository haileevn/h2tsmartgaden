# Xử lý sự cố

- API 401 cần đăng nhập lại. 403 kiểm tra tenant membership/role và Origin. 404 tài nguyên có thể nằm ngoài tenant hiện tại.
- Claim 409 kiểm tra pairing expiry/used, quota và hardware đã có chủ. Không factory reset để giải phóng ownership.
- Không có telemetry: mở `/setup`, cắm USB và xem `MQTT`, `Broker`, `Đồng bộ giờ`, `Mã MQTT` cùng `ADC thô`. `Wi-Fi đã kết nối` chỉ chứng minh association; cần `MQTT đã kết nối`. Kiểm tra DNS `sg.h2t.dev`, firewall TCP8883, CA/host SAN, credential và `mqtt-auth-sync`. Trên Coolify xem `docker compose logs worker mosquitto mqtt-auth-sync` nhưng không in secrets. Nếu 8883 timeout từ Internet, thiết bị sẽ hiện IP/Wi-Fi nhưng dashboard vẫn Offline.
- OLED `CẦN HIỆU CHỈNH`: kiểm tra `ADC thô`; nếu có giá trị, dùng wizard `/setup` lấy mốc khô/ướt. Nếu `ADC thô` là 0/4095 hoặc không đổi, ngắt nguồn và đo lại VCC 3V3, GND chung, AOUT → GPIO0; không lưu giá trị đó.
- Approval 409 kiểm tra last seen dưới 90 giây, mode SEMI_AUTO, commissioning, calibration và lock.
- Command QUEUED/PUBLISHED không có nghĩa đã mở van. Xem ACK và firmware diagnostics, không gửi lệnh mở liên tục.
- Task PENDING_VERIFICATION chờ ít nhất 120 giây và số đo mới sau thời gian thấm. Offline không được đánh dấu hoàn tất.
- Cổng 3000 đang có dịch vụ khác nên H2T dùng 3300. Không dừng ứng dụng khác để chiếm cổng.
- Không xóa volume để sửa migration. Đọc log và chạy migration có phiên bản, giữ backup trước thay đổi phá hủy.
