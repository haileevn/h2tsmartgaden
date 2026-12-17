# Hoạt động offline

Safety engine không cần server để đóng van. AUTO có thể chạy offline nếu đã commissioned và offlineAuto bật. SEMI_AUTO giữ WaitingApproval và không tự chuyển chế độ. Lịch chỉ thực thi khi clock đủ tin cậy. Lockout giữ qua reboot.

```mermaid
sequenceDiagram
 participant E as ESP32
 participant FS as LittleFS
 participant W as Worker
 E->>FS: Lưu event_id + payload vào bounded journal
 Note over E: Mạng mất, local safety tiếp tục
 E->>W: Reconnect TLS và gửi từng event ưu tiên critical
 W->>W: Registry + schema + deduplicate
 W-->>E: sync/ack sau database commit
 E->>FS: Xóa đúng event đã ACK
```

Journal firmware giới hạn 256 record và khoảng 512 KiB theo kiểm tra usedBytes. Đây là giới hạn code, chưa xác minh flash partition hoặc số ngày lưu thực tế. Queue overflow tăng diagnostics và ưu tiên ACK, có thể mất telemetry khi đầy. Chưa có hardware power-cut test hoặc wear test.

SYNCED timestamp cũ hơn 90 giây vẫn được lưu lịch sử, không dùng làm dữ liệu live để phê duyệt. SCHEDULED clock và daily budget cần time source tin cậy. Không bịa wall-clock khi chưa sync.
