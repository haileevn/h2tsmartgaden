# Định danh thiết bị

ESP32 đọc eFuse MAC làm hardware identity ổn định. Backend cấp UUID và device code H2T-SP-<UUID hex>. Unique database constraints bảo vệ hardware_id và code. Credential MQTT được tạo ngẫu nhiên riêng, hash dùng kiểm tra và bản mã dùng xuất password file cho broker.

Factory identity registry lưu hash của factory secret khác hardware ID. `scripts/factory_register.py` đăng ký factory identity và viết secret vào tệp 0600. Không dùng MAC, device code hoặc QR công khai làm mật khẩu.

```mermaid
stateDiagram-v2
 [*] --> UNCLAIMED
 UNCLAIMED --> CLAIM_PENDING: pairing + factory proof
 CLAIM_PENDING --> CLAIMED: transaction commit
 CLAIMED --> TRANSFER_PENDING: quy trình tương lai
 TRANSFER_PENDING --> CLAIMED: lock ACK + rotate credentials + recommission
 CLAIMED --> REVOKED: thu hồi vận hành
 REVOKED --> RETIRED
```

Chuyển ownership và thu hồi trực tiếp chưa có workflow nghiệm thu. Factory reset firmware không gọi giải phóng ownership hoặc tạo bản ghi mới trên SaaS.
