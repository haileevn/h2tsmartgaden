# Quản trị nền tảng

Trang `/platform` có số tài khoản, tenant, thiết bị, nhà, cây, quản lý plan, cấp gói và audit log. API kiểm tra PlatformRole cho từng request. Tài khoản thường nhận 403.

Không có tài khoản quản trị mặc định. Đăng ký một tài khoản, sau đó người vận hành chạy `scripts/bootstrap_admin.py` bằng migration database role và nhập email đã đăng ký. Khi chạy trong Compose có thể truyền DATABASE_URL của migration bằng wrapper đọc biến môi trường, tránh đưa password vào shell history.

Platform admin không tự có membership hoặc quyền điều khiển van tenant khác. Thử nghiệm SaaS kiểm tra quyền nền tảng, quota, cấp gói và expiry. Support grants có thời hạn, ticketing, feature flags và fleet diagnostics nâng cao còn trong backlog.

Trang /platform có mục Quyền nạp firmware theo tài khoản. Tìm email/tên, nhấn Cấp quyền hoặc Thu hồi. Chỉ SUPER_ADMIN/PLATFORM_ADMIN quản lý mục này. Tài khoản thường mặc định bị chặn, nhận grant không làm thay đổi vai trò hoặc quyền tenant khác.
