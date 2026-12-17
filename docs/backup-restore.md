# Backup và khôi phục

`scripts/backup.py` chạy pg_dump custom format qua Compose, mã hóa Fernet bằng BACKUP_KEY độc lập và ghi checksum SHA-256. Backup chứa users, membership, ownership hiện tại, settings, telemetry, tasks, approvals và schema. Không đưa BACKUP_KEY vào cùng backup storage.

`scripts/restore_verify.py <file.dump.enc> h2t_restore_<unique>` xác minh checksum, giải mã và restore vào database mới. Không thay database đang chạy, không drop database tự động. Restore cần PostgreSQL roles tương ứng do dump giữ grants.

Đã chạy thử backup mã hóa và restore vào database h2t_restore_verified_20261217. Không lưu khóa backup vào source. Volume MQTT persistence, CA key và encryption keys cần backup riêng có kiểm soát. Ảnh và OTA binaries chưa có storage module nên chưa thuộc backup hiện tại.

Scheduled retention và remote encrypted storage cần người vận hành cấu hình. Trước restore production phải có cửa sổ bảo trì, bản backup xác minh được và kế hoạch rollback.
