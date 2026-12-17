# An toàn tưới

An toàn phần mềm gồm valve OFF khi boot/reset, hard caps, monotonic timers, sensor validity/stale, cooldown, daily budget reserve trước pulse, persistent lockout và watchdog. Firmware không tự tiếp tục phiên sau reboot.

An toàn điện cần MOSFET logic 3.3V phù hợp, gate pull-down, flyback, fuse, buck và chung ground. Chưa có model linh kiện nên chưa chốt giá trị điện trở, dòng tải, công suất hoặc sơ đồ production.

An toàn nước cần van khóa tay, chống chảy ngược, lọc, giảm áp và biện pháp cắt nước độc lập thích hợp. Software không đóng được van kẹt cơ học hoặc MOSFET chập. Khi thiếu flow sensor, dashboard chỉ hiển thị commanded valve state và không khẳng định đóng cơ học.

Remote emergency đặt cloud lock ngay, trả PENDING_DEVICE_ACK. Thiết bị offline không được báo đã áp dụng. Expiry subscription không sửa local irrigation config. Không mở van thật trong kiểm thử phần mềm.
