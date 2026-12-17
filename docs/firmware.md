# H2T Smart Pot Firmware

Source ESP32-C3 tại firmware/h2t-smart-pot-c3. Engine C++ dùng chung tại firmware/shared/irrigation_engine.h. Build pin espressif32 6.10.0, ArduinoJson 7.4.1 và PubSubClient 2.8. Profile build DevKitM-1 là giả định target tương thích, chưa xác minh board Super Mini thực tế.

Main loop đóng van trước mọi khởi tạo, lấy mẫu ADC, chạy safety engine, watchdog và physical emergency. Network task riêng xử lý Wi-Fi/MQTT TLS để reconnect không chặn safety loop. NVS giữ lockout, budget, credentials và config cục bộ. LittleFS journal giới hạn record và dung lượng, ưu tiên critical ACK, chỉ xóa sau application ACK.

USB RPC và dashboard Wi-Fi được mô tả tại [device-provisioning.md](device-provisioning.md). Không in credentials vào log thông thường. ADC khô/ướt được lưu khi chênh lệch đủ cho kiểm tra ban đầu, cần calibration thật và xác minh voltage trước commissioning.

Firmware mặc định DISABLED và commissioned=false. Mở AUTO cần thiết lập commissioning trực tiếp. `SCHEDULED` có guard trusted time trong engine nhưng chưa có lịch tuần vận hành trong main. Manual command WATER_NOW dùng precheck và safety engine như các mode khác. Ledger 32 lệnh lưu NVS trước khi mở, từ chối lệnh trùng hoặc hết hạn qua reboot.

Đã có Web Serial setup, AP có mật khẩu riêng, dashboard cục bộ và HTTPS bootstrap về sg.h2t.dev. Cloud desired/reported calibration config, signed OTA và diagnostics đầy đủ còn trong backlog.

Không flash hoặc mở van thật trong phiên này. Build thành công chỉ là BUILD_VERIFIED.

Trang Web Serial tại /flash đã có chọn cổng USB, kiểm tra chip/flash/layout, tiến trình, nhật ký, ghi bốn tệp và đối chiếu dữ liệu. Xem [web-flasher.md](web-flasher.md). Chưa nạp board thật.

LittleFS chỉ tự format khi toàn bộ partition đọc được là 0xFF (board mới). Không format khi filesystem có dữ liệu hoặc corruption; trạng thái journal được báo trên dashboard. Network task dùng HTTPS với ISRG Root X1 và MQTT với CA trả từ server; không setInsecure.
