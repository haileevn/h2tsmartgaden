# Tài khoản và phiên đăng nhập

Đăng ký tạo user, tenant cá nhân, OWNER, account settings và subscription FREE nếu plan đã được seed bởi migration. Mật khẩu dùng Argon2id. Cookie session HttpOnly, SameSite Strict, secure khi triển khai HTTPS. Database chỉ lưu hash của token phiên.

```mermaid
sequenceDiagram
 participant U as Người dùng
 participant API as FastAPI
 participant DB as PostgreSQL
 U->>API: Đăng ký
 API->>DB: User + Tenant + OWNER + Settings + Subscription
 DB-->>API: Commit atomic
 API-->>U: Tenant cá nhân
 U->>API: Đăng nhập
 API->>DB: Session token hash + expiry
 API-->>U: Cookie HttpOnly
```

Trang `/account` hỗ trợ hồ sơ, timezone, đổi mật khẩu, xem phiên, đăng xuất tất cả, yêu cầu xác minh email, nhập mã xác minh và xuất dữ liệu. Đổi hoặc đặt lại mật khẩu thu hồi tất cả session. Token reset/verify có thời hạn, dùng một lần, được lưu hash. Thông điệp reset không tiết lộ email có tồn tại.

Email được đưa vào mail_outbox với payload mã hóa. `scripts/mail_worker.py` gửi qua SMTP STARTTLS khi người vận hành cấu hình SMTP_HOST, SMTP_PORT, SMTP_FROM, SMTP_USER và SMTP_PASSWORD. Chưa nghiệm thu gửi email thật. Không trả token reset cho API client.

Quy trình yêu cầu xóa chỉ cho user đã chuyển toàn bộ quyền OWNER. Trạng thái DELETION_PENDING thu hồi phiên. Xóa/ẩn danh dữ liệu cuối cùng và TOTP 2FA còn trong backlog.
