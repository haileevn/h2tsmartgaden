# Cách ly tenant

Membership được xác minh từ session user và `X-Tenant-ID` trước khi truy cập dữ liệu. `tenant_id` do client gửi chỉ chọn ngữ cảnh sau kiểm tra membership. `scope()` dùng PostgreSQL `set_config(..., true)` để policy chỉ có hiệu lực trong transaction, tránh scope lọt sang request sau trên connection pool.

```mermaid
flowchart TB
 U[User] --> M[Membership đã xác minh]
 M --> A[Tenant A]
 M --> B[Tenant B nếu được mời]
 A --> HA[Nhà / khu vực / cây / thiết bị A]
 B --> HB[Nhà / khu vực / cây / thiết bị B]
 API[Application filters] --> RLS[PostgreSQL RLS]
 RLS --> FK[Composite foreign keys]
```

Composite foreign keys ngăn plant nối zone/house của tenant khác và device nối plant khác tenant. RLS bật FORCE cho các bảng nghiệp vụ. Các bảng identity, membership, plan và registry cấp nền tảng có authorization riêng.

OWNER và ADMIN quản lý tài nguyên. OPERATOR được phê duyệt, dừng và xử lý công việc. VIEWER chỉ đọc. HOUSE_MANAGER và phân quyền chi tiết theo nhà/khu vực chưa được nghiệm thu. Invitation hiện chỉ cấp ADMIN, OPERATOR và VIEWER.

WebSocket kiểm tra session, membership mỗi vòng gửi invalidate. Trình duyệt dùng tenant trong query key và xóa cache dashboard khi chuyển tenant. PWA không cache API xác thực. Worker không nhận tenant_id từ payload.
