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

Không có phần cứng hoặc model linh kiện trong phiên triển khai. Firmware build không thay thế checklist này.
