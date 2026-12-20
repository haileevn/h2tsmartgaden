# Công việc chăm sóc

Task được tạo khi SEMI_AUTO phát hiện thiếu ẩm. Task không được tự đóng vì command publish hoặc ACK. Fresh moisture phục hồi tới `target_moisture` đã báo (mặc định 60 khi firmware chưa hỗ trợ reported config) mới là bằng chứng đóng task.

```mermaid
stateDiagram-v2
 [*] --> OPEN
 OPEN --> OVERDUE: quá hạn một giờ
 OPEN --> PENDING_VERIFICATION: báo tưới tay
 OVERDUE --> PENDING_VERIFICATION: báo tưới tay
 PENDING_VERIFICATION --> RESOLVED: chờ thấm + số đo mới đạt mục tiêu
 PENDING_VERIFICATION --> OPEN: số đo mới vẫn khô
 PENDING_VERIFICATION --> PENDING_VERIFICATION: offline / số đo cũ
 OPEN --> RESOLVED: fresh recovery evidence
```

Báo tưới tay tạo TaskEvidence, chờ 120 giây rồi yêu cầu số đo mới. Worker tạo thông báo overdue và reminder, không mở van vì quá hạn. Phân công theo nhà/cây, escalation đến người dự phòng và quiet hours chưa triển khai đầy đủ.
