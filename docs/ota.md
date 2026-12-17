# OTA

Signed OTA, staged rollout, release channels và rollback chưa hoàn thành. Không có endpoint khởi chạy OTA hoặc đường dẫn ghi firmware từ mạng trong bản hiện tại.

```mermaid
sequenceDiagram
 participant Admin as Quản trị phát hành
 participant Registry as Firmware registry tương lai
 participant Device as ESP32
 Admin->>Registry: Image + digest + chữ ký
 Registry->>Device: Manifest có expiry và hardware target
 Device->>Device: OFF + lock safety trước update
 Device->>Device: Verify signature, target, version và hash
 Device->>Device: Ghi slot OTA, reboot, self-test
 Device->>Registry: Kết quả / rollback
```

Cần xác minh flash partition, trust anchor, secure boot/flash encryption policy và recovery vật lý trước triển khai. Sơ đồ này là thiết kế backlog, không là chức năng đã nghiệm thu.
