# Xử lý sự cố

- API 401 cần đăng nhập lại. 403 kiểm tra tenant membership/role và Origin. 404 tài nguyên có thể nằm ngoài tenant hiện tại.
- Claim 409 kiểm tra pairing expiry/used, quota và hardware đã có chủ. Không factory reset để giải phóng ownership.
- Không có telemetry cần kiểm tra MQTT TLS CA, host SAN, credentials, auth watcher và ACL. `docker compose logs worker mosquitto mqtt-auth-sync` không cần in secrets.
- Approval 409 kiểm tra last seen dưới 90 giây, mode SEMI_AUTO, commissioning, calibration và lock.
- Command QUEUED/PUBLISHED không có nghĩa đã mở van. Xem ACK và firmware diagnostics, không gửi lệnh mở liên tục.
- Task PENDING_VERIFICATION chờ ít nhất 120 giây và số đo mới sau thời gian thấm. Offline không được đánh dấu hoàn tất.
- Cổng 3000 đang có dịch vụ khác nên H2T dùng 3300. Không dừng ứng dụng khác để chiếm cổng.
- Không xóa volume để sửa migration. Đọc log và chạy migration có phiên bản, giữ backup trước thay đổi phá hủy.
