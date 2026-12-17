# Đối chiếu 60 tiêu chí nghiệm thu V5

Mức nghiệm thu dưới đây chỉ áp dụng phần được mô tả trong cột giới hạn. Chưa đạt tiêu chí toàn phần nếu còn giới hạn.

| # | Tiêu chí | Trạng thái hiện tại | Giới hạn hoặc bằng chứng |
|---|---|---|---|
| 1 | Docker Compose | BUILD_VERIFIED | Services phát triển chạy cục bộ |
| 2 | Migrations | TEST_VERIFIED | Alembic 0001–0003 trên PostgreSQL |
| 3 | Đăng ký | TEST_VERIFIED | HTTP smoke và Chromium |
| 4 | Đăng nhập | TEST_VERIFIED | Session, sai password và logout tests |
| 5 | Tenant cá nhân | TEST_VERIFIED | Tạo cùng transaction registration |
| 6 | Tenant isolation | TEST_VERIFIED | Hai tài khoản, composite FK, RLS, WebSocket |
| 7 | Super Admin | TEST_VERIFIED một phần | Plan/quota/admin routes, thiếu full platform modules |
| 8 | Plan/quota | TEST_VERIFIED | PostgreSQL SaaS smoke |
| 9 | Nhiều nhà | TEST_VERIFIED | Tenant-scoped create/list và quota |
| 10 | Nhiều khu vực | TEST_VERIFIED | Đúng house/tenant |
| 11 | Cây trồng | TEST_VERIFIED | Create và location constraints |
| 12 | Đăng ký ESP32 | SIMULATION_VERIFIED | Factory proof API có, ESP32 thật chưa chạy |
| 13 | Device UUID | TEST_VERIFIED | UUID và primary key |
| 14 | Device Code | TEST_VERIFIED | Unique constraint toàn nền tảng |
| 15 | Claim đúng tài khoản | TEST_VERIFIED | Membership + pairing scope |
| 16 | Chặn claim thiết bị có chủ | TEST_VERIFIED | Global unique hardware ID, race 201/409 |
| 17 | Chưa gán vị trí | SIMULATION_VERIFIED | plant_id null và unassigned API |
| 18 | Gán vị trí | TEST_VERIFIED một phần | Plant/house/zone, thiếu vị trí chi tiết và ảnh |
| 19 | Wi-Fi không đổi ID | IMPLEMENTED | NVS và registry, chưa hardware test |
| 20 | Chuyển nhà không đổi ID | IMPLEMENTED | Assign giữ device UUID, chưa HIL |
| 21 | Chuyển ownership | PLANNED | Cần ownership epochs và lock/rotation workflow |
| 22 | Realtime dashboard | TEST_VERIFIED | WS invalidate và polling fallback |
| 23 | Đo độ ẩm | BUILD_VERIFIED | ADC firmware, chỉ simulation/native chưa sensor thật |
| 24 | Hiệu chuẩn | IMPLEMENTED một phần | USB two-point reference, thiếu web wizard/version sync |
| 25 | AUTO | TEST_VERIFIED engine | Native offline start, chưa HIL |
| 26 | SEMI_AUTO | SIMULATION_VERIFIED | Approval đến MQTT result |
| 27 | MANUAL | TEST_VERIFIED domain | Water/stop API và engine, chưa full UI/MQTT E2E riêng |
| 28 | SCHEDULED | PLANNED một phần | Engine guard có, chưa weekly scheduler |
| 29 | DISABLED | TEST_VERIFIED engine | Mặc định không tưới |
| 30 | EMERGENCY_LOCKED | TEST_VERIFIED engine | Persistent NVS lock, MQTT desired state chưa HIL |
| 31 | Pulse & Soak | TEST_VERIFIED engine | Native safety scenarios |
| 32 | Absolute target | TEST_VERIFIED engine | Native target stop |
| 33 | Relative delta | IMPLEMENTED engine | Cần test riêng từng mode mở rộng |
| 34 | Duration stop | TEST_VERIFIED engine | Pulse/on/session caps |
| 35 | Approval | SIMULATION_VERIFIED | Ownership, expiry, idempotency và ACK |
| 36 | Required tasks | TEST_VERIFIED | Dedup và không đóng do publish |
| 37 | Reminders | IMPLEMENTED một phần | Maintenance notifications, thiếu escalation đầy đủ |
| 38 | Xác minh tưới tay | TEST_VERIFIED | Soak 120s và fresh sensor evidence |
| 39 | Telegram approval | IMPLEMENTED một phần | Callback authorization tested, chưa live token |
| 40 | Website approval | IMPLEMENTED | API wired, chưa E2E riêng với approval |
| 41 | Offline irrigation | TEST_VERIFIED engine | Native, chưa hardware network-loss |
| 42 | Offline sync | BUILD_VERIFIED | Journal + application ACK, chưa power-cut HIL |
| 43 | Local safety | TEST_VERIFIED engine | 14 native scenarios |
| 44 | Emergency stop | TEST_VERIFIED | Cloud pending ACK và native local stop |
| 45 | Persistent lockout | TEST_VERIFIED engine | NVS adapter build, chưa actual flash reboot |
| 46 | MQTT authentication | SIMULATION_VERIFIED | Broker không anonymous, device password |
| 47 | Per-device ACL | SIMULATION_VERIFIED | Cross-topic publish bị chặn qua TLS |
| 48 | Device credentials | SIMULATION_VERIFIED | Random secret một lần, encrypted registry |
| 49 | PWA | IMPLEMENTED một phần | Manifest/SW, chưa phone install/Web Push |
| 50 | Firmware build | BUILD_VERIFIED | ESP32-C3 PlatformIO, có gói Web Serial /flash, chưa nạp board thật |
| 51 | Simulator | SIMULATION_VERIFIED | SQLite replay ledger, telemetry/command/ACK |
| 52 | OTA | PLANNED | Signed image/rollback chưa có |
| 53 | Automated tests | TEST_VERIFIED | Pytest, Chromium, native, Docker smoke |
| 54 | BOM | IMPLEMENTED tham khảo | Model linh kiện chờ người dùng |
| 55 | Wiring | IMPLEMENTED tham khảo | Chưa electrical review |
| 56 | Calibration docs | IMPLEMENTED | Quy trình two-point và giới hạn |
| 57 | Deployment docs | IMPLEMENTED | Local Compose + production overlay chưa public |
| 58 | Backup/restore | TEST_VERIFIED | Encrypted dump restore vào database mới |
| 59 | Không commit secrets | TEST_VERIFIED giới hạn | Chưa commit, ignore + source pattern scan |
| 60 | Không còn core placeholder | CHƯA ĐẠT | Các workflow còn lại ghi trong TASKS.md |

Không có tiêu chí nào được đánh dấu HARDWARE_VERIFIED hoặc PRODUCTION_READY.
