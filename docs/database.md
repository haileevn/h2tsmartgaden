# Database

Alembic migrations tại apps/api/migrations. Revision 0001 tạo schema core và FORCE RLS, 0002 bổ sung SaaS/account/identity/notifications, 0003 bổ sung reminder, verification và irrigation rule. Revision 0004 thêm flash_access_grants và flash_access_audit, API role chỉ đọc grants. Migration 0001 dùng snapshot schema_v1 để model mới không thay đổi lịch sử migration.

```mermaid
erDiagram
 USERS ||--o{ TENANT_MEMBERS : belongs
 TENANTS ||--o{ TENANT_MEMBERS : includes
 TENANTS ||--o{ HOUSES : owns
 HOUSES ||--o{ ZONES : contains
 ZONES ||--o{ PLANTS : contains
 TENANTS ||--o{ DEVICES : owns
 PLANTS ||--o{ DEVICES : assigned
 DEVICES ||--o{ SENSOR_READINGS : emits
 DEVICES ||--o{ WATERING_APPROVAL_REQUESTS : requires
 WATERING_APPROVAL_REQUESTS ||--o| DEVICE_COMMANDS : dispatches
 DEVICE_COMMANDS ||--o| IRRIGATION_SESSIONS : completes
 DEVICES ||--o{ WATERING_TASKS : creates
 PLANS ||--o{ SUBSCRIPTIONS : defines
 TENANTS ||--o{ SUBSCRIPTIONS : uses
```

Mỗi event telemetry có unique `(device_id,event_id)`. Hardware ID và device code unique toàn hệ thống. Claim token consume bằng conditional UPDATE trong transaction, device insert unique constraint quyết định bên thắng cuộc đua.

Irrigation result giữ command ID duy nhất và assignment snapshot tại thời điểm gửi lệnh. Không đổi vị trí khi đang có lệnh/van active. Chuyển ownership giữa tenant cần thêm schema ownership epochs để giữ lịch sử tenant cũ, hiện chưa bật endpoint transfer.

Database phát triển đã chạy migration và RLS bằng non-owner role. SQLite chỉ dùng unit tests, không thay thế PostgreSQL verification.
