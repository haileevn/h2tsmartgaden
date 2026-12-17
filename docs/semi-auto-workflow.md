# Tưới bán tự động

Telemetry mới, SYNCED, sensor VALID và moisture dưới 30 tạo một approval active và một task. Threshold hiện tại của vertical slice là 30/60, rule tùy cây đã có API metadata nhưng chưa đồng bộ xuyên thiết bị. Không bật AUTO ngầm.

```mermaid
stateDiagram-v2
 [*] --> PENDING
 PENDING --> SNOOZED: nhắc sau
 SNOOZED --> PENDING: worker reminder
 PENDING --> SKIPPED: bỏ qua, giữ task
 PENDING --> REJECTED: từ chối, giữ task
 PENDING --> EXPIRED: hết hạn
 PENDING --> CANCELLED: độ ẩm phục hồi
 PENDING --> DISPATCHED: xác minh và phê duyệt
 DISPATCHED --> ACKNOWLEDGED: device ACK
 ACKNOWLEDGED --> EXECUTING
 EXECUTING --> COMPLETED: irrigation result
 EXECUTING --> FAILED
```

Approve kiểm tra ownership, role, expiry, mode, commissioning, calibration, freshness và lock. Cùng approval ID luôn trả lại cùng command ID. Thiết bị offline không được báo đã tưới. Command expire 30 giây. Bỏ qua approval không giải quyết task.
