# H2T Smart Garden Bot

Source aiogram tại apps/telegram-bot. Website `/account` tạo link token ngẫu nhiên, expiry 5 phút, database lưu hash. Người dùng gửi `/link <token>` để liên kết Telegram numeric ID với tài khoản H2T. Không dùng username làm danh tính.

Bot có /start, /help, /link, /houses, /status, /pending, /tasks và approval callback. Mỗi callback tìm approval trong các membership hiện tại rồi kiểm tra quyền thao tác. Gọi chung domain approve nên expiry, idempotency và ownership vẫn được kiểm tra.

Chưa chạy bot với Telegram API do chưa có token. Không gửi tin nhắn thật trong phiên này. Notification push tự động, toàn bộ commands trong master prompt, tenant picker và delivery retry cần tiếp tục triển khai. Source hiện chỉ nghiệm thu authorization helper bằng test.
