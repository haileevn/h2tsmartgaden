# H2T V5 — Tasks

| ID | Phase | Công việc | Ưu tiên | Trạng thái | Phụ thuộc | Nghiệm thu |
|---|---|---|---|---|---|---|
| P0-01 | 0 | Workspace, Git local, continuity, ADR, docs | P0 | IMPLEMENTED | — | Không commit/push, docs theo trạng thái thực |
| P1-01 | 1 | Compose, PostgreSQL, Redis, Mosquitto TLS, API, Next, Alembic | P0 | BUILD_VERIFIED | P0-01 | Compose chạy, migration thành công |
| P2-01 | 2 | Register/login, tenant, Argon2id, RLS và RBAC | P0 | TEST_VERIFIED | P1-01 | Hai tenant, Viewer/Operator, session tests |
| P2-02 | 2 | Account settings, reset/verify, invitation, export | P1 | TEST_VERIFIED một phần | P2-01 | Token dùng một lần và membership |
| P2-03 | 2 | Plans/quota/admin/subscription expiry | P0 | TEST_VERIFIED | P2-01 | PostgreSQL SaaS smoke |
| P2-04 | 2 | TOTP, house/zone scopes, deletion finalization | P1 | PLANNED | P2-02 | Security tests và UI |
| P3-01 | 3 | Nhà, khu vực, cây, claim/assignment | P0 | SIMULATION_VERIFIED | P2-01 | Full slice, claim race |
| P3-02 | 3 | Ownership epochs, transfer, replacement | P0 | PLANNED | P3-01 | Lock ACK, rotation, không lộ lịch sử tenant cũ |
| P4-01 | 4 | MQTT TLS, schema, ACL, outbox, ACK, simulator | P0 | SIMULATION_VERIFIED | P3-01 | Telemetry đến irrigation result |
| P5-01 | 5 | Local engine modes, pulse/soak, safety | P0 | TEST_VERIFIED | P4-01 | 14 native scenarios |
| P5-02 | 5 | Weekly schedules, config desired/reported, per-plant stop rule sync | P0 | PLANNED | P5-01 | Offline trusted clock và config ACK |
| P6-01 | 6 | Approval, tasks, hand-water evidence, reminder | P0 | TEST_VERIFIED | P4-01 | Expiry, idempotency, soak/freshness |
| P6-02 | 6 | Task assignment, escalation/quiet hours | P1 | PLANNED | P6-01 | Tenant và house scoped notifications |
| P7-01 | 7 | Dashboard, onboarding, account/admin, responsive | P1 | TEST_VERIFIED | P3-01 | Next build và Chromium E2E |
| P7-02 | 7 | Calibration wizard, ảnh, đầy đủ CRUD/pagination và Web Push | P1 | PLANNED | P7-01 | API/browser tests |
| P8-01 | 8 | Bot linking/callback, SMTP interface | P1 | IMPLEMENTED một phần | P6-01 | Authorization test, cần live credentials |
| P8-02 | 8 | Full bot commands, notifications retry/delivery | P1 | PLANNED | P8-01 | Provider integration tests |
| P9-01 | 9 | ESP32 build, safety, TLS, NVS/journal | P0 | BUILD_VERIFIED | P5-01 | PlatformIO, không flash |
| P9-02 | 9 | Portal, calibration/config synchronization, offline HIL | P0 | IMPLEMENTED portal; calibration/HIL còn backlog | P9-01 | Power-cut/reconnect tests trên board |
| P9-03 | 9 | Trang Web Serial /flash chọn cổng và nạp gói firmware thật | P0 | TEST_VERIFIED bằng mô phỏng | P9-01 | Build, SHA-256 package + flashMd5sum layout guard, frontend tests và browser E2E; chưa hardware flash |
| P9-04 | 9 | Phân quyền flash theo tài khoản do platform admin quản lý | P0 | TEST_VERIFIED | P9-03 | Trang + manifest/binary mặc định deny, grant/revoke và audit, backend/E2E |
| P10-01 | 10 | Signed OTA, fleet management | P1 | PLANNED | P9-02 | Signature/recovery/rollback |
| P11-01 | 11 | Domain/security/E2E/MQTT/PostgreSQL tests | P0 | TEST_VERIFIED | P2-01 | Kết quả docs/verification |
| P11-02 | 11 | Load 500 thiết bị, pentest, retention/aggregation | P1 | PLANNED | P11-01 | Báo cáo đo thực |
| P12-01 | 12 | Caddy overlay, backup/restore, CI config | P1 | TEST_VERIFIED một phần | P11-01 | Backup restore và Compose config |
| P12-02 | 12 | Production hardening, monitoring, scheduled backups | P0 | PLANNED | P12-01 | Không public khi chưa có yêu cầu |
| P13-01 | 13 | Hardware commissioning | P0 | BLOCKED | P9-02 | Cần model linh kiện và phần cứng thật |

| P9-05 | 9 | Studio profile, Web Serial Wi-Fi, AP dashboard và HTTPS bootstrap sg.h2t.dev | P0 | BUILD_VERIFIED / SIMULATION_VERIFIED | P9-04 | Factory proof, ticket hardware/tenant, retry receipt, MQTT telemetry; chưa board thật và public domain |
| P9-06 | 9 | Firmware ESP32/C3/S2/S3 + catalog riêng + hướng dẫn đấu nối trực quan /flash | P0 | BUILD_VERIFIED / TEST_VERIFIED / SIMULATION_VERIFIED | P9-05 | Bốn build thật, chip/flash/offset guards, private assets, sơ đồ GPIO/SVG/mobile; chưa board thật |
| P12-03 | 12 | GitHub export và standalone Compose/hướng dẫn Coolify | P0 | BUILD_VERIFIED / SIMULATION_VERIFIED | P9-06 | Secrets excluded, fresh DB migration, persistent MQTT TLS, web/API/telemetry local; user tự deploy VPS |

| P12-04 | 12 | Chẩn đoán Coolify dùng nhầm stack dev, báo required DB URLs và hướng dẫn reload Compose | P0 | CONFIG_VERIFIED | P12-03 | Dev thiếu URL dừng sớm, Coolify vẫn validate với secrets đúng, không đổi volumes |
| P12-05 | 12 | Bỏ host-file mount broker trên Coolify, đóng gói config trong image | P0 | BUILD_VERIFIED / SIMULATION_VERIFIED | P12-03 | Mosquitto healthy, named volumes giữ nguyên, web/API/MQTT TLS smoke local |

| P12-06 | 12 | Sửa hướng dẫn Domains Compose :3000 và chẩn đoán503 | P0 | DOC_VERIFIED | P12-03 | Đối chiếu Coolify docs; chờ xác nhận status/domain từ VPS, không tự đổi production |

| P2-05 | 2 | Google/Apple OAuth OIDC và xác nhận mật khẩu đăng ký | P1 | TEST_VERIFIED / CONFIG_READY | P2-01 | State/nonce, verified email, Apple JWKS, callback docs; provider mặc định tắt |

| P2-06 | 2 | Apple server-to-server signed notification endpoint | P1 | TEST_VERIFIED | P2-05 | JWKS verification, deletion/revocation status; requires Apple dashboard configuration |
| P2-07 | 2 | Apple form_post callback qua CSRF Origin guard | P0 | TEST_VERIFIED | P2-05 | Apple Origin không bị chặn trước OAuth state, API business vẫn kiểm tra Origin |
| P2-08 | 2 | Apple callback: access_token/at_hash, private key diagnostics và tenant scope | P0 | TEST_VERIFIED | P2-05 | Callback có at_hash hợp lệ tạo session; thiếu/sai access_token bị từ chối; chờ người dùng redeploy và thử Apple thật |
| P9-07 | 9 | OLED SSD1306 I²C 128×64 cho bốn board, dashboard và sơ đồ /flash | P1 | BUILD_VERIFIED / TEST_VERIFIED | P9-06 | Task riêng, queue không chờ, không phụ thuộc OLED; bốn firmware build, web build, test formatter/driver bus giả; chưa HARDWARE_VERIFIED |
| P9-08 | 9 | Firmware Studio admin-only: profile runtime, OLED preview/config, USB apply ACK | P0 | BUILD_VERIFIED / TEST_VERIFIED / SIMULATION_VERIFIED | P9-07 | Migration0007, role/API/middleware deny, template revisions, browser admin/blocked/granted; không biên dịch source tùy ý |
| P9-09 | 9 | Đổi Wi-Fi box đã ghép: AP/USB, trial30s, commit atomic, giữ tenant/cloud | P0 | BUILD_VERIFIED / TEST_VERIFIED / SIMULATION_VERIFIED | P9-05 | Portal mobile, trạng thái kết quả, giữ mạng cũ khi thất bại; chưa radio/NVS power-cut thật |

| P9-10 | 9 | Nút tưới 4 chân, LED 12–24V qua driver, OLED cùng trạng thái và sơ đồ đấu nối | P1 | BUILD_VERIFIED / TEST_VERIFIED / SIMULATION_VERIFIED | P9-07, P9-09 | Nhấn ngắn qua safety engine, giữ 3 giây mở cấu hình; LED nhanh/chậm/sáng; chưa HARDWARE_VERIFIED |
| P9-11 | 9 | Đưa bảng nối chân lên trước sơ đồ /flash, bổ sung GND driver LED và nguồn USB | P1 | BUILD_VERIFIED / TEST_VERIFIED / SIMULATION_VERIFIED | P9-10 | 81 Pytest, 53 Vitest, Next build/TypeScript, 2 Playwright bốn board/SVG/print/mobile/quyền; chưa HARDWARE_VERIFIED |
| P9-12 | 9 | Hiệu chuẩn cảm biến qua USB, báo ADC/MQTT/telemetry và giữ DISABLED an toàn | P0 | BUILD_VERIFIED / TEST_VERIFIED / SIMULATION_VERIFIED | P9-09, P9-10 | 4 firmware build, 84 Pytest, 56 Vitest, 7 browser setup/studio/calibration; USB đọc snapshot mới tại dispatch, freshness 3s; chưa HARDWARE_VERIFIED |
| P9-14 | 9 | Cấu hình tưới trực tiếp USB: ngưỡng, pulse/soak, commissioning và reported config | P0 | BUILD_VERIFIED / TEST_VERIFIED / SIMULATION_VERIFIED một phần | P9-12 | Web form + firmware limits, telemetry config, replay/tenant tests; chờ mẫu trước ghi, không báo lỗi ghi khi USB ngắt sau ACK; chưa HARDWARE_VERIFIED |
| P9-15 | 9 | Tự reset sau flash Web Serial và hiển thị điều kiện lưu cấu hình tưới | P0 | TEST_VERIFIED / SIMULATION_VERIFIED | P9-14 | Reset chỉ sau MD5, retry không ghi lại, nút cấu hình không bị ẩn khi firmware cũ; chưa HARDWARE_VERIFIED |
| P9-16 | 9 | Hiển thị SSID/mật khẩu AP Setup trên OLED trong 10 phút | P1 | BUILD_VERIFIED / TEST_VERIFIED / SIMULATION_VERIFIED | P9-15 | MK chỉ ở snapshot OLED local khi Setup active, không telemetry/cloud; bốn board build; chưa HARDWARE_VERIFIED |
| P9-17 | 9 | Quy trình phục hồi emergency lock có phiếu USB và bằng chứng telemetry | P0 | TEST_VERIFIED / BUILD_VERIFIED / SIMULATION_VERIFIED | P9-14 | Fail-closed, owner/admin ticket, không remote unlock, fresh ADC/valve OFF/DISABLED proof, replay/expiry/tenant tests; chưa HARDWARE_VERIFIED |
| P9-18 | 9 | Ẩn công cụ firmware/thiết bị theo quyền, card/toast/mobile responsive | P1 | TEST_VERIFIED / BUILD_VERIFIED | P9-17 | UI không lộ công cụ trước đăng nhập; setup OWNER/ADMIN; flash grant; toast đóng được; mobile không tràn ngang |
| P9-19 | 9 | Dừng polling USB sau timeout, xóa status cũ và không lặp toast | P1 | TEST_VERIFIED / BUILD_VERIFIED | P9-18 | USB timeout đóng phiên, status cũ bị xóa, kết nối lại tạo phiên mới; 80 Vitest và Next build |
| P9-20 | 9 | USB/lock recovery reliability under MQTT TLS stalls | P0 | BUILD_VERIFIED / TEST_VERIFIED / SIMULATION_VERIFIED | P9-17 | USB setup task độc lập MQTT, TLS handshake bounded, Web Serial timeout 30s, không đóng phiên do polling chồng; chưa HARDWARE_VERIFIED |

| P9-21 | 9 | Recovery ticket rebind sau local unlock trước khi telemetry đến | P0 | BUILD_VERIFIED / TEST_VERIFIED / SIMULATION_VERIFIED | P9-20 | REC2 USB gắn ticket mới vào DISABLED hiện hữu, không unlock remote, chỉ bật config sau MQTT evidence; chưa HARDWARE_VERIFIED |
