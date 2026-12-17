# Bảo mật

Argon2id, session hash, cookie HttpOnly/SameSite, Origin validation, Redis rate limits, token một lần, factory proof, per-device credentials, MQTT TLS/ACL, application authorization, composite constraints và PostgreSQL FORCE RLS đã có.

Secrets môi trường phát triển sinh ngẫu nhiên, `.env`, cert private keys và simulator DB bị gitignore. MQTT password được mã hóa trong database để auth renderer đọc, CREDENTIAL_KEY phải được bảo vệ riêng. Export và serialize loại credential fields.

Authorization tests gồm hai tenant, viewer/operator, invitation email binding, callback Telegram không có membership, cross-tenant WS và emergency stop. PostgreSQL RLS và MQTT cross-topic ACL có kiểm tra trực tiếp qua Docker.

Chưa pentest độc lập, chưa load test 500 thiết bị, chưa kiểm tra secure boot/flash encryption, chưa có support grants theo thời hạn hoặc ownership transfer. API runtime còn giữ platform database credential để xử lý admin routes, cần tách service/secret khi harden production. Không coi kiểm thử hiện tại là chứng nhận bảo mật thương mại.

Trang /flash dùng Web Serial trên máy người dùng, không có API server mở USB. Mặc định chặn layout khác. Lựa chọn cài mới cần xác nhận riêng và có thể thay dữ liệu của firmware cũ. USB updater chỉ dành cho firmware development, chặn Secure Boot/Flash Encryption.

Quyền USB flash do platform admin cấp riêng theo user ID. Không suy ra quyền từ tenant role. Mọi asset firmware qua require_flash, API role không có quyền ghi grant trực tiếp. Audit ghi grant/revoke và authorize, không giả định authorize là thiết bị đã nạp xong. Nội dung đã được tải xuống hợp lệ trước thu hồi không thể thu hồi từ xa.
