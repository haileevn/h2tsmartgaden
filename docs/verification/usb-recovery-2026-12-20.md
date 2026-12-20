# USB service console và phục hồi khóa — 2026-12-20

## Thay đổi

- USB/AP Setup tách khỏi task MQTT; task MQTT sở hữu TLS, PubSubClient và journal. Cấu hình broker truyền bằng queue có quyền sở hữu rõ ràng, không chia sẻ String đang bị ghi.
- MQTT TLS và bootstrap HTTPS giới hạn handshake 5 giây; kiểm tra CA/hostname giữ nguyên. Bootstrap vẫn chạy trên task onboarding; chưa đo trường hợp bootstrap/DNS chậm trên board thật.
- RPC Web Serial timeout 30 giây kể cả OS write chưa hoàn tất. Không tự gửi lại lệnh ghi/unlock.
- Poll status tối đa một lượt đang chờ. Thao tác UI chờ lượt poll trước kết thúc; poll cũ không thể đóng cổng giữa thao tác. Timeout thật vẫn đóng phiên, xóa dữ liệu cũ và dừng thông báo lặp.
- Main loop lấy millis mới sau khi nhận mailbox recovery, tránh underflow nếu request được submit sau thời điểm đầu vòng lặp. Giới hạn xử lý 5 giây và toàn bộ điều kiện safety giữ nguyên.
- Firmware trả FAILED rõ ràng khi phục hồi bị từ chối; web giữ khóa và không báo thành công/server ACK. Nhãn USB2 giúp nhận biết bản đã nạp.

## Kết quả đã chạy

- BUILD_VERIFIED: PlatformIO C3 Super Mini, ESP32 WROOM, S2 Saola, S3 N8; Next production build và TypeScript.
- TEST_VERIFIED: 85 Vitest; 30 Pytest cho lock recovery, package, board/access; 23 native safety scenarios và soil-sensor guards; Ruff; git diff --check.
- SIMULATION_VERIFIED: status USB chậm 15 giây vẫn nhận ACK, không retry mutation; write OS treo vẫn timeout; poll 12 giây chỉ có một request, unlock chờ poll rồi giữ USB; timeout thật xóa ADC và dừng poll; recovery FAILED không gọi cloud confirmation.
- Backend kiểm tra hai tenant, quyền OPERATOR, sai hardware, replay/expiry, mới emergency-stop và MQTT evidence.
- Chưa HARDWARE_VERIFIED: chưa flash board, chưa kiểm tra jitter/heap/stack khi RF/TLS trên C3 thật; chưa mở van.

## Gói cuối

| Board | Release |
|---|---|
| C3 | `3bc5adb3f87b20d9` |
| ESP32 | `09248000ab8a10fb` |
| S2 | `d3872b4a6a77c4c8` |
| S3 | `76ac5ddaacc773ab` |

User tự redeploy Coolify, rồi nạp firmware đúng profile. Giữ cấu hình/NVS, không erase toàn bộ. Khóa PERSISTED_LOCK tiếp tục bền cho đến khi người dùng thực hiện đúng quy trình phục hồi. Khi kiểm chứng, ngắt nguồn van và giữ Setup GPIO4–GND trên C3; RESET/BOOT không phải nút Setup.
