# Claim thiết bị

Người dùng đã đăng nhập tạo pairing session thuộc tenant đã xác minh. Token entropy 256 bit, expiry 5 phút, database lưu SHA-256. Claim yêu cầu pairing token và factory proof. `SIM-*` dùng factory secret môi trường phát triển và chỉ bật khi ALLOW_SIMULATOR_CLAIM=true.

```mermaid
sequenceDiagram
 participant U as Website đã đăng nhập
 participant API as FastAPI
 participant DB as PostgreSQL
 U->>API: Tạo pairing session trong tenant
 API->>DB: Lưu token hash và expiry
 API-->>U: Token dùng một lần
 U->>API: Claim với factory proof
 API->>DB: Lock tenant, quota check, consume pairing, INSERT device
 DB-->>API: Commit hoặc unique conflict
 API-->>U: UUID, device code, MQTT credentials một lần
```

Claim gắn trực tiếp tenant, thiết bị ban đầu chưa có plant_id. Hai tenant cùng claim một hardware ID chỉ một bên được commit. Quy trình đã có test token dùng lại, hết hạn và hardware ID trùng. Race PostgreSQL được kiểm chứng riêng trong saas_smoke.py.

Real hardware registry proof đã có API nhưng provisioning USB và claim thiết bị thật cần kiểm thử với ESP32. UI claim hiện dành cho simulator.
