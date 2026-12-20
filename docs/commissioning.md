# Checklist commissioning

Các mục dưới đây đều chưa HARDWARE_VERIFIED.

1. Xác minh model board, sensor, valve, MOSFET, flyback, buck, adapter và fuse.
2. Review datasheet, pinout, boot straps, ADC input voltage, coil current và thermal margin.
3. Chưa nối nước, kiểm tra OFF khi boot/reset/OTA path, pull-down, watchdog và emergency button.
4. Provision USB có thao tác vật lý, claim bằng factory proof, xác nhận UUID không đổi khi reboot/Wi-Fi.
5. Đo và lưu calibration, xác minh sensor disconnect/stale/invalid.
6. Test nguồn nước kiểm soát được, áp lực, rò rỉ, valve fault và biện pháp cắt nước độc lập.
7. Test offline AUTO, SEMI_AUTO không tự tưới, daily budget qua power loss, cooldown và journal replay.
8. Theo dõi một chậu thật, chỉnh pulse/soak/ngưỡng theo cây.
9. Chỉ bật tưới không người giám sát sau khi các kiểm tra thực tế và bảo vệ điện/nước được xác nhận.

## Cấu hình H2T qua USB

Sau khi hiệu chuẩn, mở `/setup#watering`, giữ nút Setup và giữ nguồn van 12VDC ngắt. Chọn `DISABLED` để chỉ đo, `MANUAL` để dùng lệnh Tưới ngay, `SEMI_AUTO` để chờ duyệt hoặc `AUTO` để chạy tự động sau commissioning. Giá trị thử nghiệm mặc định là bắt đầu dưới 30%, mục tiêu 60%, pulse 30 giây, soak 120 giây; chỉnh theo cây và lưu lượng thực tế. Firmware đóng van trong soak, đo lại ADC rồi mới quyết định pulse tiếp theo.

Với van thường đóng 12VDC và driver MOSFET ZX-517, chưa nối nguồn van khi commissioning. Xác minh chân IN/GND/OUT theo datasheet module, diode cuộn van, pull-down và mass chung trước khi cấp tải. Trạng thái `Van được ra lệnh` không chứng minh van cơ học đã đóng.

Không có phần cứng hoặc model linh kiện trong phiên triển khai. Firmware build không thay thế checklist này.
