# H2T V5 — Implementation status

Cập nhật 2026-12-17. Phase 0–1 và vertical slice đã có mã chạy thực tế. Phase 2–9 và 11–12 có phần đã kiểm chứng và phần còn backlog. Chưa hoàn tất toàn bộ master prompt V5.

## Kết quả dùng được

Website phát triển đang chạy tại http://localhost:3300. API docs tại http://localhost:8000/docs. Đăng ký tài khoản mới để dùng không gian riêng, không có dữ liệu mẫu. Các tài khoản smoke/E2E là tài khoản kiểm thử độc lập.

Vertical slice đã chạy qua PostgreSQL và Mosquitto TLS thật gồm đăng ký, tenant cá nhân, đăng nhập, nhà, khu vực, cây, simulated ESP32 claim, assignment, telemetry, approval, outbox, MQTT command, ACK và irrigation result. Tenant isolation được kiểm tra bằng hai tài khoản, PostgreSQL RLS role không BYPASSRLS và MQTT cross-device ACL.

## Đã triển khai

- Argon2id, session cookie HttpOnly, refresh/logout/logout-all, password change/reset, profile, verification outbox và export.
- Tenant membership, invitation email binding, OWNER/ADMIN/OPERATOR/VIEWER authorization, owner transfer.
- Plan/quota/subscription cấp thủ công, platform dashboard/API, expiry không sửa chế độ tưới cục bộ.
- House/zone/plant, composite constraints, claim atomic, factory registry proof, assignment/location history.
- MQTT TLS, device credentials/ACL, credential watcher, telemetry schema, event dedup, transactional command outbox và ACK.
- Approval/skip/reject/snooze, task/manual watering verification, reminders/overdue và in-app notifications.
- Manual watering/stop, emergency stop chờ ACK, local C++ irrigation/safety engine.
- Next.js customer dashboard, tài khoản và platform admin, PWA manifest, mobile nav, light/dark, WebSocket invalidate + polling.
- Firmware ESP32-C3 với safe boot, NVS lock/budget/replay ledger, TLS network task riêng, ADC calibration reference, LittleFS bounded journal và application ACK.
- Optional aiogram bot source với account linking và guarded approval callback, SMTP delivery worker source.
- Compose, Alembic, Caddy production overlay, encrypted backup/restore tools và CI definition.
- Tài liệu người dùng/kỹ thuật tại docs, yêu cầu gốc được bảo toàn.

## Kiểm chứng đã chạy

- Ruff lint thành công.
- Pytest 40 tests trong lần chạy cuối, kiểm tra lại kết quả nếu tiếp tục thay đổi.
- 14 native safety scenarios đã chạy, PlatformIO native build thành công.
- Next.js production build và TypeScript check thành công.
- Playwright 2 E2E tests đã chạy thành công, đã gồm cập nhật hồ sơ và chặn tài khoản thường ở platform admin.
- PostgreSQL migrations, non-owner RLS, claim race, SaaS quota/expiry và MQTT TLS/ACL đã chạy trực tiếp.
- Backup mã hóa đã restore vào database mới h2t_restore_verified_20261217, giữ nguyên database chính.
- Firmware build ESP32-C3 cuối thành công, RAM 41.748 bytes và flash application 955.976 bytes theo target build. Chưa flash.
- Production Compose overlay validate thành công, chưa chạy public deployment.

## Chưa hoàn tất

- Device transfer giữa tenant, replacement workflow và ownership epochs giữ lịch sử tenant cũ.
- Desired/reported calibration config xuyên thiết bị, calibration wizard, schedules theo lịch tuần và BLE (portal Wi-Fi đã có).
- Signed OTA, staged fleet rollout và rollback.
- HOUSE_MANAGER theo house/zone scopes, TOTP 2FA, quy trình xóa/ẩn danh tài khoản cuối cùng.
- Web Push, notifications delivery/retry/quiet hours/escalation đầy đủ, toàn bộ bot commands.
- Telemetry aggregation/retention jobs, upload ảnh và file authorization, pagination/CRUD đầy đủ.
- Billing provider thực, support grants, feature flags, monitoring metrics và automated backup scheduling.
- Load test mục tiêu 500 thiết bị, độc lập pentest và production hardening.

## Blockers và giả định

Chưa có phần cứng hoặc model cảm biến/van/MOSFET/nguồn. Người dùng chưa cung cấp thông số cụ thể, các mục điện/nước giữ trạng thái chờ xác nhận. Không tự suy đoán ADC voltage range, coil current, áp lực hoặc linh kiện bảo vệ.

Đã có domain đích sg.h2t.dev; chưa có cấu hình DNS/VPS và production certificates, Telegram token hoặc SMTP credentials. Không gửi thông báo thật hoặc triển khai ra Internet. Board build DevKitM-1 chỉ dùng target toolchain cho ESP32-C3, cần xác nhận Super Mini thực tế.

MQTT auth watcher dùng root/PID namespace. API có platform database credential cho admin routes. Đây là các trade-off cần harden trước production. RLS được kiểm chứng cho đường API thông thường, không có tuyên bố hệ thống đã pentest.

## Continuity

Repository Git cục bộ nhánh main, chưa commit/push. Không xóa database, không flash và không mở van thật. Đọc AGENTS.md, TASKS.md, status và git status trước phiên tiếp theo. Công việc tiếp theo ưu tiên ownership epochs/transfer, config-reported calibration và schedule hoàn chỉnh, sau đó signed OTA và hardware commissioning khi có linh kiện.

## Lần kiểm tra tích hợp cuối

Sau khi sửa simulator reconnect, chuỗi smoke dừng khi có lỗi đã chạy thành công toàn bộ. PostgreSQL RLS, MQTT TLS roundtrip, cross-device ACL, claim race, platform authorization, quota và expiry đều qua. Website E2E 2 tests gồm account/profile/platform authorization đã qua. npm audit có 0 vulnerabilities. Container bot đã build, không chạy gửi tin.

## Trang nạp USB riêng

Đã thêm http://localhost:3300/flash, yêu cầu đăng nhập và quyền flash do admin cấp. Trang dùng Web Serial với esptool-js 0.7.1, chọn cổng, kiểm tra ESP32-C3/flash 4MB/security flags, kiểm tra SHA-256, bảo vệ layout/NVS mặc định và tùy chọn cài mới có xác nhận riêng, ghi bốn ảnh đúng offset, đối chiếu MD5 thiết bị, nhật ký và khởi động lại theo thao tác người dùng. Có hướng dẫn Chrome/Edge khi trình duyệt thiếu API.

PlatformIO export_web.py xuất binaries và manifest từ FLASH_EXTRA_IMAGES thật. Gói hiện tại release 41409ae769047f23. Không erase all và không gửi dữ liệu USB lên server. Đã qua 23 kiểm thử frontend mô phỏng, 4 kiểm thử package Python và 4 browser E2E riêng cho trang nạp. Firmware build/package và Next.js production build đã chạy thành công. Chưa mở cổng USB thật hoặc flash board, chưa HARDWARE_VERIFIED. Xem docs/web-flasher.md.

Kiểm tra hồi quy website đã phát hiện assertion đăng nhập đang chờ chưa đủ thời gian khi API chậm. Kiểm thử được sửa để chờ HTTP response thực trước khi kiểm tra thông báo. Không thay đổi auth hoặc rate limit.

Lượt nghiệm thu cuối của thay đổi Web Serial đạt 23/23 Vitest, 6/6 Playwright toàn website, 4/4 package tests (tổng backend 32), build firmware/package và web đều thành công. Container web chạy trên cổng 3300. Chưa nạp thiết bị vật lý.

## Phân quyền flash theo tài khoản

Đã thay đổi theo yêu cầu người dùng. Trang /flash yêu cầu session, chỉ SUPER_ADMIN/PLATFORM_ADMIN hoặc tài khoản có FlashAccessGrant enabled được sử dụng. /platform có tìm kiếm tài khoản và cấp/thu hồi quyền, ghi FlashAccessAudit. Tenant OWNER/ADMIN không tự có quyền flash. Không cấp quyền cho tài khoản thật trong phiên triển khai, chỉ dùng tài khoản kiểm thử riêng.

Firmware đã chuyển khỏi public sang firmware/releases và đóng gói trong API container. Manifest/binary và authorize kiểm tra quyền ở từng request, private/no-store. Trang kiểm tra quyền trước kết nối, khi chờ và ngay trước ghi. Thu hồi chặn lần nạp/tải tiếp theo, không cắt ngang ghi đang chạy.

Đã chạy 40 Pytest tests, 25 Vitest tests, Next.js build, migration 0004 và smoke PostgreSQL cho grant/revoke/private assets. Lượt E2E cuối đạt 8/8, gồm admin cấp/thu hồi, blocked/authorized accounts và hồi quy website. Gói firmware vẫn build/xuất kho riêng thành công. Chưa thao tác USB thật.


## Studio profile và onboarding ESP32 (2026-12-17)

Đã chạy /firmware (quyền flash do admin cấp) và /setup (cấu hình Wi-Fi/ghép tenant) trên localhost:3300. Studio thiết kế profile lúc chạy gồm tên, Wi-Fi và chu kỳ gửi dữ liệu, không có server biên dịch source tùy ý. Tách luồng nạp tại /flash, thêm liên kết sau nạp và từ dashboard chính.

Firmware có USB RPC có ID/timeout, scan Wi-Fi bất đồng bộ, AP WPA2 mật khẩu riêng từng thiết bị, DNS captive redirect và dashboard cục bộ 192.168.4.1. AP mở 10 phút cho thiết bị chưa ghép, mở lại bằng nút tham chiếu GPIO4 giữ 3 giây. HTTP cục bộ kiểm tra AP interface, Host, Origin và secret. Main loop dừng/chặn tưới khi setup; commissioning/calibration qua USB vật lý là bước riêng. Wi-Fi credentials không gửi API, không in log thông thường.

HTTPS bootstrap về sg.h2t.dev xác minh CA và hostname, ràng buộc factory proof + ticket theo hardware/tenant, quota/subscription và quyền tại thời điểm đổi mã. Retry cùng receipt mã hóa trong 10 phút; ticket khác không đổi ownership. Tạo Device mặc định DISABLED, cấp MQTT riêng, gửi telemetry ngay sau MQTT connect và theo chu kỳ. NVS lưu nguyên khối profile/receipt, tự chuyển cấu hình USB legacy. LittleFS chỉ format tự động khi toàn partition erased, báo lỗi nếu không mount được filesystem có dữ liệu.

Đã chạy 44 Pytest, 28 Vitest, TypeScript, Ruff, Next production Docker build, 16 native safety scenarios (thêm chặn tưới/giữ emergency lock khi setup) và PlatformIO firmware/package. Lượt browser nghiệm thu cuối đạt 11/11 tests toàn website, gồm flash/setup/portal và garden. PostgreSQL migration 0005 đã áp dụng; smoke trực tiếp kiểm tra bootstrap/retry/ownership, RLS tickets, tự tạo MQTT credential/ACL, telemetry TLS/application ACK và dữ liệu hiện đúng dashboard tenant. Thiết bị trong smoke và USB trong browser đều mô phỏng, không mở cổng thật. Gói build mới ceb1521283d62656; RAM 42.756 bytes, code 1.047.448 bytes, application partition 1.310.720 bytes.

Chưa HARDWARE_VERIFIED; chưa Wi-Fi radio/USB flash/NVS power-cut trên ESP32 thật. Domain mới là cấu hình đích: chưa thay DNS, chưa public port, chưa triển khai HTTPS/MQTT production. CA development không xác minh được broker sg.h2t.dev cho board thật; cần chứng chỉ broker/SAN/CA và DNS phù hợp. Xem docs/device-provisioning.md và docs/deployment.md.

## Firmware nhiều dòng và sơ đồ trực quan /flash (2026-12-17)

Đã có bốn lựa chọn trên /flash: ESP32-C3 Super Mini4MB (DevKitM1 tham chiếu), ESP32 DevKit/WROOM32 4MB, ESP32-S2 Saola1 4MB, ESP32-S3 DevKitC1 N8 8MB/noPSRAM. Source an toàn/onboarding dùng chung; catalog firmware/boards.json sinh header pin map khi build và cấp hướng dẫn qua API. C3 ADC0/valve3/setup4; ESP32 ADC34/valve26/setup27; S2/S3 ADC1/valve16/setup17. Hardware prefix, nút vật lý commissioning, AP suffix và USB status theo đúng profile. C3 giữUSBnativeCDC; các profile mới SerialUSB–UART.

Mỗi board có package/manifest riêng. Chip ID và flash size được kiểm tra ở kết nối và trước ghi, ESP32 classic đọc eFuse thay GET_SECURITY_INFO không hỗ trợ. Không cho đổi board khi đang nối/ghi. SHA-256, MD5, partition/NVS guard và quyền admin/grant không đổi. Catalog/manifest/binary đều protected/no-store, authorize audit thêm board_id. Endpoint C3 cũ còn hoạt động.

Ngay trên trang nạp có sơ đồ thay theo board, làm nổi đường cảm biến/van/nút, bảng nối nhanh, hướng dẫn BOOT/reset và USB, tảiSVG đầy đủ và in riêng phần hướng dẫn. Đây là sơ đồ chức năng N-MOSFET low-side, không mô tả vị trí chân vật lý; model linh kiện/rating/terminal vẫn cần xác minh.

Đã build/package thành công cả4target: C3 release8aa4a1f79ccd717d, ESP32 release60a4eb680e2e026d, S2 releasebec860ba4e70ea1d, S3 release21e5a05e5aa58c29. API/web Docker production build thành công và chạy local3300. Kiểm thử đã đạt54Pytest,40Vitest,13Playwright toàn website, Ruff và TypeScript. Gồm private assets bốn board, chặn chip/flash/security, không dùng nhầm response khi đổi lựa chọn, bootstrapping cả4prefix, tảiSVG, desktop/mobile và hồi quy quyền flash/setup.

Chưa flash hoặc kiểm chứng USB/radio/ADC/van thực trên bất kỳ dòng mới nào; không HARDWARE_VERIFIED. sg.h2t.dev vẫn chưa public deployment. Chi tiết docs/multiboard-firmware.md; ảnh docs/verification/flash-multiboard-desktop.png và flash-multiboard-mobile.png.

## Chuẩn bị GitHub và Coolify (2026-12-17)

Người dùng đã yêu cầu xuất bản mã nguồn lên https://github.com/haileevn/h2tsmartgaden.git (main), thay thế ràng buộc không commit/push trước đây trong phạm vi này. Không triển khai VPS hoặc thay DNS. README có đường dẫn hướng dẫn Coolify, docker-compose.coolify.yml standalone, .env.coolify.example không có secret, scriptcoolify_env.py tạo secret0600 không ghi đè.

Compose nhận secrets từ Coolify, Secure cookies/đúng Origin HTTPS, simulatorfalse, DB/Redis/API nội bộ, web3000 qua proxyCoolify. MQTT TLS init tạo CA persistent + leafSANmosquitto/sg.h2t.dev, giữ CA qua redeploy và gia hạn leaf khi tác vụ chạy lại trong30ngày trước hết hạn; chưa tự lên lịch. Tài khoản production tạo riêng rồi bootstrap_admin qua migration role.

Đã chạy60Pytest và Ruff, testTLS generation/preservation/renewal/invalidhost. Fresh stack Coolify trong projectDocker riêng đã build và migrate database mới, tạo cert/auth, web/API/MQTT/worker hoạt động cục bộ; không thay database hiện tại, không publish MQTT ra ngoài. Bản deploy chưa được chạy trên máy Coolify của người dùng. .env, keys, SQLite, dependencies, firmware build caches và báo cáo runtime bị loại khỏi Git; quét tệp xuất bản không khớp secrets phát triển/tài khoản kiểm thử hoặc private-key payload/token.


## Sửa lỗi chọn Compose trên Coolify (2026-12-17)

Log người dùng cung cấp có warning thiếu MIGRATION_DATABASE_URL/WORKER_DATABASE_URL, network_internal và thiếu mqtt-tls-init: đang chạy nội dung stack phát triển. Chưa có traceback của migrate để kết luận thêm lỗi SQL/Python. Cập nhật docs/coolify.md hướng dẫn đổi/reload ComposeLocation sang /docker-compose.coolify.yml, giữ nguyên secrets/volumes. Stack phát triển đổi biến databaseURL thành required để báo lỗi cấu hình ngay, không truyền chuỗi rỗng vào migrate/worker. Không thay database, không truy cập VPS.

## Sửa bind mount Mosquitto trên Coolify (2026-12-17)

Log mới xác nhận migrate, TLS init và API đã chạy qua; broker lỗi OCI mount not-a-directory cho mosquitto.production.conf trên host Coolify. Đã bỏ bind mount file ở Compose Coolify, thêm Dockerfile Mosquitto COPY cấu hình vào image và .dockerignore loại certs/keys. Named volumes auth/certs/data giữ nguyên, không đổi database/secrets. Đã build và chạy lại stack Coolify thử riêng, Mosquitto healthy; không truy cập VPS hay xóa dữ liệu người dùng.


## Chẩn đoán 503 trên sg.h2t.dev (2026-12-17)

Kiểm tra HTTP công khai hiện root/API đều503 từ proxy Caddy/Coolify, DNS A14.161.29.98, không có AAAA trong lần kiểm tra. Chưa có quyền truy cập cấu hình/status Coolify VPS để xác nhận upstream hoặc IPVPS chính xác. Đối chiếu tài liệu chính thức Coolify: Domains của DockerCompose phải nhập https://sg.h2t.dev:3000 cho web; publicURL vẫn https://sg.h2t.dev. Hướng dẫn trước chưa ghi rõ port suffix ngay trong ô Domains. Đã sửa README/docs/coolify/Composecomment và bổ sung quy trình kiểm tra web health, DNS và chế độ managed/raw. Không đổi secrets, tắt healthcheck hoặc tự publish port3000; chưa khẳng định503 được sửa trênVPS.


## OAuth Google/Apple và xác nhận mật khẩu (2026-12-17)

Đã thêm migration0006 cho OAuthIdentity/OAuthState; backend có OIDC Google và Apple với state một lần, expiry10phút, callback redirect allowlist từ env, Google email_verified, Apple ID token verify JWKS/issuer/audience, Secure session cookie và liên kết subject provider. Provider mặc định tắt. Đăng ký local bắt buộc confirm_password ở Pydantic và giao diện. OAuth user nhận tenant riêng, mật khẩu ngẫu nhiên không dùng để đăng nhập local.

Coolify env example/docs có callback URL Google/Apple và hướng dẫn console/key/secret. Không đưa client secret, Apple .p8 hoặc CREDENTIAL_KEY vào GitHub. Đã chạy63 Pytest, Ruff và TypeScript; cần build/deploy migration0006 trước khi bật provider.

Apple server-to-server notification endpoint: `/api/v1/auth/oauth/apple/notifications`, verify signedPayload via Apple JWKS and mark affected Apple identity DELETION_PENDING for consent/account deletion events. Callback login remains `/apple/callback`.

Apple form_post callback từng bị middleware Origin/CSRF chặn. Đã miễn browser-Origin check riêng namespace /api/v1/auth/oauth/, nơi callback/webhook dùng state hoặc signedPayload; giữ Origin check cho API khác. Đã qua32test OAuth/tenancy.

## Apple callback: lỗi at_hash từ log production (2026-12-17)

Log người dùng xác nhận `JWTClaimsError: No access_token provided to compare against at_hash claim.` Callback truyền access_token từ token response trực tiếp vào bước xác minh ID token; giữ kiểm tra at_hash, chữ ký, issuer và audience. Không lưu hoặc log access token. Kiểm thử dùng khóa sinh riêng, token có at_hash hợp lệ tạo session; thiếu/sai access token trả502 và không tạo user/session; token không có claim tùy chọn at_hash vẫn hợp lệ.

Bản sửa đi kèm tenant scope trước khi tạo FREE subscription, chọn JWKS theo kid và chẩn đoán cấu hình .p8/ES256 không lộ secrets. Lượt trước đạt75Pytest, Ruff và TypeScript. Lượt kiểm tra riêng sau sửa at_hash đạt18test OAuth; chưa xác minh đăng nhập Apple thật trên sg.h2t.dev, người dùng tự redeploy Coolify.

## OLED SSD1306 I²C 0.96 inch 128×64

Thêm OLED tùy chọn vào source firmware dùng chung cả bốn board. Catalog cấp SDA/SCL: C3 GPIO5/6, ESP32 GPIO21/22, S2/S3 GPIO8/9. Build kiểm tra GPIO trùng; C3 không còn dùng GPIO5/6 cho flow/leak sensor tùy chọn. Adafruit BusIO1.17.2/GFX1.12.1/SSD1306 2.5.13 được ghim trong PlatformIO.

Task ưu tiên thấp sở hữu OLED/Wire; safety và network gửi snapshot POD qua queue một phần tử, không chờ I²C. Tự dò0x3C/0x3D, timeout giao dịch50ms, retry30giây; không có màn hình vẫn vận hành. Hiển thị chỉ số ẩm đã hiệu chuẩn, Wi-Fi/MQTT, IP, mode, lệnh van và khóa/lỗi. Setup hiện SSID/IP, không hiện mật khẩu. Snapshot quá cũ không hiển thị trạng thái giả mới. Không có lệnh điều khiển van từ OLED.

Trang /flash có tab OLED, sơ đồ và bảng nối theo board, tải SVG/in bao gồm OLED. Dashboard USB /setup và /firmware báo địa chỉ/chân/trạng thái OLED; firmware cũ có nhãn chưa báo trạng thái. Hướng dẫn: docs/oled-ssd1306.md.

BUILD_VERIFIED: cả bốn PlatformIO target/package và Next.js production build. TEST_VERIFIED:78Pytest,44Vitest, TypeScript, Ruff,16native safety scenarios; formatter invalid/stale/setup/lock/rollover; driver absent/disconnect/retry/hai địa chỉ/lỗi cấp phát/bus qua bus giả. Sau lần rebuild cuối,19test package/quyền flash/bốn board được chạy lại thành công. Sơ đồ component đã render và xem ảnh desktop/mobile bằng headless Chromium, không phải E2E của production. Chưa HARDWARE_VERIFIED: không mở USB, không nạp board thật hoặc cấp nguồn van; chưa đo jitter/timing khi bus kẹt trên ESP32 thật. Người dùng tự redeploy Coolify và nạp firmware mới.

Release OLED cuối: C3 `210d09840bd99476`, ESP32 `49cf8858a7ba0d59`, S2 `0441d0b1800cf38e`, S3 `bdb093b6f6b715ad`. Manifest/binary vẫn giữ partition và NVS guards, `hardware_verified=false`.

## Firmware Studio quản trị và đổi Wi-Fi box

`/firmware` là Studio chỉ cho SUPER_ADMIN/PLATFORM_ADMIN, middleware và API từ chối cả tài khoản tenant lẫn FlashAccessGrant. Migration0007 tạo bảng mẫu firmware toàn nền tảng với optimistic revision; không chứa Wi-Fi/password/factory proof/MQTT secret. Có trình thiết kế và JSON validate/import/export, preview OLED vận hành/Setup/lock; chỉnh label, telemetry10–3600s, ASCII title/footer21ký tự, OLED enabled/showIP/brightness16–255/refresh1–5s. Template trên server và lưu box là hai thao tác riêng.

USB Studio cần firmware mới, cửa sổ Setup và giữ nút. Cloud audit `studio.prepare` là ý định; `saved=true` từ box mới là ACK lưu thành công. USB là service console vật lý; không mở studio_configure qua AP. Profile lưu NVS document riêng, không đổi Wi-Fi/cloud identity/tenant/calibration/budget/emergency lock. Source C++ vẫn build trong repository, không có server biên dịch source tùy ý.

Khách đổi Wi-Fi bằng giữ Setup3giây, nối AP riêng, mở192.168.4.1 và chọn mạng2.4GHz. Box đã ghép ẩn pairing ticket. Candidate lưu wifi_pending, tách station cũ trước khi thử mạng mới, dùng monotonic30giây, chỉ commit profile sau kết nối đúng SSID. Thất bại giữ profile cũ và báo FAILED; boot giữa trial thử lại candidate có giới hạn. Password không gửi cloud.

Đã đạt81Pytest,53Vitest,TypeScript,Ruff, web production build; native safety/OLED/Wi-Fi policy và bốn PlatformIO targets. Migration0007 chạy trên database PostgreSQL riêng: h2t_app không có quyền bảng Studio, h2t_worker có quyền quản trị. 8Playwright với PostgreSQL thật/USB và AP mô phỏng đã qua: quyền Studio thường/granted/admin, server save/JSON guard/USB ACK, đổi Wi-Fi paired không ticket và thất bại giữ mạng cũ, setup và bốn board flash regression. Ảnh desktop/mobile tại docs/verification/admin-firmware-studio-*.png và box-wifi-reconnect-mobile.png. Chưa HARDWARE_VERIFIED; không mở USB, nạp board hoặc mở van thật. Chưa radio chuyển kênh/NVS power-cut/timing thật.

Release cuối sau kiểm tra ngắt station cũ: h2t-smart-pot-c3 `45d3bb48d60ef81d`, h2t-smart-pot-esp32 `df2af1eb9f482020`, h2t-smart-pot-s2 `c31f34ce118f0977`, h2t-smart-pot-s3 `3229bd0eb727c4b9`. Manifest giữ hardware_verified=false.

## Nút tưới / Wi-Fi, LED và OLED — 2026-12-19

Nút 4 chân có debounce 40 ms: nhấn ngắn chỉ approval khi đang SEMI_AUTO/WAITING_APPROVAL, giữ 3 giây mở cấu hình Wi-Fi 10 phút. Nút đang tưới vẫn emergency stop và giữ khóa an toàn hiện có. Yêu cầu Setup chặn engine ngay cả khi network task đang bận. Đổi Wi-Fi giữ nguyên tenant, cloud credentials, hiệu chuẩn, budget và emergency lock. Sau Setup, SEMI_AUTO có thể chờ approval mới khi đủ cooldown, không tự mở van.

Hai chân tiếp điểm nối setup_button ↔ GND; hai chân LED tách riêng. LED 12–24V qua MOSFET/transistor driver riêng, IN logic 3.3V active HIGH và mass chung. Catalog: C3 GPIO10, ESP32 GPIO25, S2/S3 GPIO18. Chưa chốt model/dòng/rating driver hoặc đo board thật.

LED và OLED dùng cùng phân loại: nhanh 4 Hz khi chờ cấu hình, chậm 1 Hz khi thử/kết nối, sáng liên tục khi Wi-Fi kết nối. AP vẫn có thể mở sau thành công để nhận kết quả; không làm LED tiếp tục chớp nhanh. OLED giữ độ ẩm hợp lệ/mới và ưu tiên khóa/lỗi. /flash có tab LED, bảng/SVG driver; /setup và Studio báo LED.

Đã chạy thành công 81 Pytest, 53 Vitest, TypeScript, Ruff; native safety 17 scenario và button/LED/display/OLED/wifi tests. Next production build và bốn target PlatformIO thành công. Chưa HARDWARE_VERIFIED: cần đo module LED/driver, OLED, GPIO, radio và NVS power-cut; chưa nạp USB hay mở van thật.

SIMULATION_VERIFIED bổ sung: 8 Playwright trên web/API localhost với SQLite tạm, gồm bốn board, download binary/SVG, admin-only Studio, USB ACK và đổi Wi-Fi/retry. USB và AP radio mô phỏng; chưa dùng Postgres/RLS trong lượt browser này. 14 test package/quyền/Studio được chạy lại trên gói cuối.

## Bảng đấu nối trên /flash — 2026-12-20

Bảng `Bảng kết nối chân linh kiện` được đưa lên ngay trước sơ đồ, theo board đang chọn, gồm cảm biến, van/MOSFET, nút 4 chân, driver LED riêng, nguồn LED 12–24V, OLED SSD1306 và nguồn USB ESP32. Bổ sung kiểm thử Vitest cho thứ tự hiển thị và các chân GND/Source; hai Playwright browser test chạy với API source mới, kiểm tra bốn board, SVG, bản in, mobile và quyền flash.

Đã chạy: 81 Pytest, 53 Vitest, TypeScript, Next production build và 2 Playwright browser test. API container đang chạy trong workspace vẫn là image catalog cũ nên không dùng để kết luận lượt browser; stack triển khai mới sẽ build API/web đồng thời từ `main`. Chưa HARDWARE_VERIFIED.

## Hiệu chuẩn cảm biến và chẩn đoán MQTT — 2026-12-20

Đã thêm wizard `/setup#calibration` qua Web Serial cho Capacitive Soil Moisture v2: đọc ADC thô, lấy mốc khô/ướt từ mẫu mới, kiểm tra dải/span, lưu trực tiếp vào NVS và giữ `DISABLED`/chưa commissioning. Firmware OLED hiển thị ADC khi chưa hiệu chuẩn; telemetry báo `raw_adc`, `sample_age_ms`, `calibrated`, `commissioned`, `mode`, `emergency_locked`. API giữ thiết bị online khi mẫu lỗi nhưng không tạo `moisture` giả hoặc approval; reported calibration không tự xóa emergency lock.

Trang setup hiển thị chẩn đoán MQTT host/port, mã trạng thái, đồng bộ giờ và lý do mất kết nối. `sg.h2t.dev:443` đã reachable trong lần kiểm tra; TCP `8883` timeout từ môi trường kiểm tra, nên thiết bị có thể có Wi-Fi/IP nhưng vẫn Offline nếu firewall/DNS/broker Coolify chưa thông.

Kiểm chứng: 84 Pytest, 56 Vitest, TypeScript, Ruff, native display/sensor tests, bốn PlatformIO target và 7 Playwright setup/studio/calibration tests. Chưa `HARDWARE_VERIFIED`, chưa flash board thật và chưa đo ADC/radio/MQTT trên thiết bị người dùng.

Sau khi người dùng thử nạp C3, log cho thấy esptool stub chạy được, SHA-256 tải đủ, nhưng `readFlash(0x8000)` timeout 100 giây trước khi ghi. Web Serial hiện dùng `flashMd5sum(0x8000, size)` để kiểm tra layout bằng lệnh checksum của stub, tránh bulk `ESP_READ_FLASH`; layout khớp hoặc toàn `0xff` thì mới bắt đầu ghi. Lựa chọn **Cài mới nếu bảng phân vùng khác** bỏ qua guard layout và ghi gói H2T có xác nhận; cập nhật bình thường vẫn dừng khi checksum khác. UI phân biệt bước kiểm tra với bước ghi, ghi log nguyên nhân lỗi và cảnh báo nếu có thể đã ghi một phần. Chưa coi lần nạp đó là thành công trên phần cứng.

Sửa lỗi USB dùng bộ nhớ đệm sensor được cập nhật sau `onboarding.tick()`: khi DNS/TLS/MQTT chậm, OLED vẫn đọc ADC nhưng USB có thể báo mẫu cũ. Dispatcher status/calibration hiện đọc snapshot mới nhất bằng `xQueuePeek` ngay khi xử lý yêu cầu, không lấy ADC/Engine từ task mạng. Giữ nguyên giới hạn mẫu 3 giây và dải 1–4094; status trả thêm `sample_age_ms`, giao diện hiển thị tuổi mẫu và phân biệt lỗi mẫu cũ với ADC ngoài dải. Chưa xác minh bản sửa trên phần cứng.

Kiểm chứng bản sửa snapshot: 84 Pytest (gồm package bốn board/quyền/tenant), 63 Vitest, TypeScript, Next production build, native sensor/display và 17 safety scenarios; bốn PlatformIO target build/export thành công. C3 release `3e58495c53c266f9`. Chưa chạy lại browser E2E trong lượt này; cần người dùng nạp firmware mới để kiểm chứng ADC qua USB trên board thật.

## Cấu hình tưới và đo lại — 2026-12-20

Trang `/setup#watering` hiện có cấu hình trực tiếp qua USB sau khi hiệu chuẩn: `DISABLED`, `MANUAL`, `SEMI_AUTO`, `AUTO`; ngưỡng bắt đầu, mục tiêu, delta/cách dừng, pulse, soak, số pulse, tổng thời gian mở van, ngân sách ngày, cooldown và cải thiện tối thiểu. Firmware đọc ADC mỗi giây; sau pulse đóng van, chờ soak rồi kiểm tra lại số đo trước pulse tiếp theo. `DISABLED` không mở van; `SEMI_AUTO` chờ duyệt; `AUTO` chỉ chạy khi commissioning, sensor hợp lệ, cooldown/ngân sách và safety gate đều đạt.

Commissioning yêu cầu USB, cửa sổ Setup, giữ nút vật lý và xác nhận đã ngắt nguồn van. Cấu hình được ghi vào một document NVS, trả `reboot_required=true`; UI yêu cầu khởi động lại trước khi áp dụng và không gửi dry/wet ADC lên cloud. Telemetry báo `irrigation_config`; API lưu reported config theo tenant, dùng ngưỡng/mục tiêu đã báo thay vì giá trị cố định 30/60 và từ chối replay, mode mismatch hoặc cấu hình ngoài giới hạn. Van thật chưa được cấp nguồn trong kiểm thử.

Đã chạy: 86 Pytest, 66 Vitest, Ruff, TypeScript, Next build, native watering-config/20 safety scenarios và bốn PlatformIO target. Hai Playwright (hiệu chuẩn hồi quy và cấu hình tưới bằng Web Serial mô phỏng) đã qua trên web/API localhost, gồm mobile 390px và kiểm tra cấu hình không gửi lên API. Migration head 0008 đã chạy trên SQLite mới riêng. C3 release `643f075e206ee531`. Chưa HARDWARE_VERIFIED; chưa đo van/driver/nguồn thực tế và chưa chạy lại PostgreSQL RLS trong lượt này.

Theo phản hồi không lưu được khi reset, web phân biệt rõ RESET/EN, BOOT và nút Setup GPIO theo board; không tự reset thiết bị. Precheck có tối đa 5 lần đọc status cách nhau 500ms khi mẫu chưa cập nhật, nhưng chỉ gửi lệnh ghi một lần. Sau ACK lưu hợp lệ, không gửi thêm status trong cùng thao tác để tránh coi một USB disconnect tiếp theo là lỗi ghi NVS. Chưa có nguyên văn lỗi hoặc xác nhận nút người dùng đang giữ, nên chưa kết luận nguyên nhân trên phần cứng. Hai test hồi quy mới kiểm tra chờ mẫu và ngắt USB sau ACK; tổng 68 Vitest.

## Web Serial reset sau khi nạp và hiển thị cấu hình tưới — 2026-12-20

Trang `/flash` tự gửi reset chỉ sau khi `writeFlash` đã đối chiếu MD5 thành công. Helper thả DTR/BOOT trước khi tạo xung RTS/EN 200 ms và thả RTS, theo HardReset của esptool Python; không dùng chuỗi vào download mode. Nếu reset lỗi, UI giữ trạng thái ghi đã xác minh và cho thử nút reset lại, không ghi lại gói. Không coi xung reset là bằng chứng firmware đã chạy; chưa HARDWARE_VERIFIED.

Trang `/setup` luôn hiển thị khu vực cấu hình tưới và nút **Lưu cấu hình vận hành** để nêu rõ lý do đang khóa. Firmware cũ sẽ báo cần nạp gói mới thay vì ẩn toàn bộ khu vực. Nút chỉ mở khi firmware báo `watering_supported`, cửa sổ Setup đang mở, đã hiệu chuẩn, đã xác nhận ngắt nguồn van 12V và (khi bật mode) xác nhận an toàn vật lý. Không giữ RESET/EN hoặc BOOT; giữ nút Setup GPIO theo board trong lúc gửi lệnh. Đã chạy 77 Vitest, TypeScript, Ruff và build C3; chưa HARDWARE_VERIFIED.

## Mật khẩu AP trên OLED khi Setup — 2026-12-20

Trong cửa sổ Setup 10 phút, OLED hiển thị SSID `H2T-Setup-XXXXXX`, mật khẩu `MK:` 16 ký tự và hướng dẫn mở `192.168.4.1`. Mật khẩu chỉ nằm trong snapshot OLED cục bộ khi Setup còn hiệu lực và mạng snapshot còn mới; không đưa vào telemetry, MQTT, API cloud hoặc Studio. Khi hết hạn Setup, Setup đóng hoặc snapshot cũ, mật khẩu không được render. Trong Setup có khóa/lỗi, SSID và MK vẫn hiện ở dòng 1/5, giữ đầy đủ cảnh báo ở hai dòng cuối. Đã chạy native display tests với hết hạn, rollover, snapshot cũ và khóa; bốn target PlatformIO build/export thành công. Chưa HARDWARE_VERIFIED.

Kiểm chứng gói OLED Setup: 14 Pytest package/board/Studio, 77 Vitest, TypeScript và native display đã qua. Bốn release mới: C3 `5cb6e4113f0b0b50`, ESP32 `fc876b7c3c057c18`, S2 `9a65a7ce2199bcda`, S3 `7fcdf0bcad1b850c`. Không nạp board hoặc mở van thật.

## Phục hồi khóa khẩn cấp qua USB — 2026-12-20

`LOCKED: BOOT_SAFE` được sửa thành `PERSISTED_LOCK` khi khóa được nạp từ NVS, tránh nhầm đây là nguyên nhân mới. Phục hồi là quy trình fail-closed: OWNER/ADMIN tạo phiếu 5 phút trên server; worker chỉ xóa retained lock bằng payload rỗng, không gửi lệnh mở khóa. Người dùng phải ngắt nguồn van, rà soát nguyên nhân, mở Setup/giữ nút vật lý, có hiệu chuẩn và ADC mới, đồng bộ giờ; firmware safety loop mới ghi `DISABLED + commissioned=false`, lưu recovery ID, kiểm tra `valve OFF`, rồi gọi `clearLock`. Server chỉ xóa `Device.locked` khi telemetry mới có recovery ID đúng phiếu, `emergency_locked=false`, `mode=DISABLED`, `commissioned=false`, cảm biến hợp lệ và mẫu ≤3 giây. Phiếu hết hạn, replay, sai tenant, ACK giả, dữ liệu cũ hoặc emergency-stop mới đều không gỡ khóa.

Sau phục hồi, thiết bị vẫn DISABLED; người dùng phải lưu cấu hình tưới riêng. Worker gửi xác nhận không retain, firmware lưu ACK vào NVS và gửi telemetry mới; chỉ khi đó phiếu mới COMPLETED. Mất MQTT giữ chờ và chặn bật mode. Đã chạy 100 Pytest (gồm 14 lock recovery), 80 Vitest, TypeScript, Next production build, Ruff, 23 native safety scenarios và bốn PlatformIO target. Chưa HARDWARE_VERIFIED.

Gói cuối: C3 `46541162f3d38cd1`, ESP32 `ce80a63615f48a97`, S2 `b2e780be504830c6`, S3 `01d24aa665c5db1f`. Manifest giữ `hardware_verified=false`; không nạp USB hay mở van thật.

## Giao diện phân quyền và responsive — 2026-12-20

Dashboard đã gom chức năng thành card có icon; menu mobile có lớp nền, nút đóng, đóng bằng Escape và bố cục một cột. `/setup` chỉ render công cụ sau khi phiên đăng nhập có quyền OWNER/ADMIN tenant hoặc quản trị nền tảng; tài khoản khác nhận card hướng dẫn quyền. Link flash tiếp tục tuân thủ FlashAccessGrant và Firmware Studio chỉ platform admin. Toast dùng portal, có icon đóng, aria-live, tự đóng có thể dừng khi hover/focus và dùng chung cho tài khoản, quyền flash, dashboard.

Đã chạy 105 Pytest, 80 Vitest, TypeScript, Next production build, Ruff, `git diff --check` và 5 Playwright E2E UI với API mô phỏng; chưa HARDWARE_VERIFIED.

## USB timeout và polling — 2026-12-20

Trang `/setup` dừng polling status sau một timeout hoặc mất USB, đóng phiên Serial lỗi, xóa status/ADC cũ và chỉ hiện một toast. Nút **Chọn cổng USB** tạo phiên mới và reset cờ lỗi; lỗi không còn lặp mỗi 3 giây khi ESP32 đã rút hoặc không trả lời.

## USB ổn định khi MQTT/TLS chậm — 2026-12-20

Web Serial giữ phiên tối đa 30 giây cho một RPC để vượt qua reconnect ngắn; polling status không chồng lệnh với thao tác unlock/config và không dùng status cũ. Khi lỗi thật, phiên vẫn fail-closed và xóa status. Firmware tách onboarding/USB task khỏi task MQTT; TLS handshake MQTT và HTTPS bootstrap giới hạn 5 giây để broker hoặc port 8883 chậm không chặn status, calibration hay recovery RPC. Phiếu phục hồi vẫn yêu cầu giữ nút Setup, van OFF, ADC mới và khóa bền; thời gian xử lý cục bộ vẫn giới hạn 5 giây; lấy monotonic time mới sau khi nhận mailbox để tránh phép trừ unsigned bị underflow khi task chuyển ngữ cảnh. Đã build bốn board, 88 Vitest (gồm USB chậm 15s, OS write bị treo, polling đơn luồng khi unlock, timeout thật và recovery FAILED), 30 Pytest (hai tenant, quyền, replay/expiry, firmware package), 23 native safety scenarios, sensor native, TypeScript, Next production build và Ruff. Chưa HARDWARE_VERIFIED; không nạp board hoặc mở van thật. Dashboard firmware mới có nhãn USB2; chỉ redeploy web không thay firmware trên box.


## Recovery ticket rebind sau local unlock — 2026-12-20

Nếu USB đã gỡ khóa cục bộ nhưng telemetry đầu tiên bị mất hoặc phiếu 5 phút hết hạn, server vẫn giữ khóa và nút lưu vẫn đúng là bị khóa. Firmware REC2 báo `lock_recovery_resume_supported`, giữ `DISABLED`/chưa commissioning và chỉ nhận phiếu mới khi Setup GPIO đang giữ, van OFF, ADC mới và NTP đã đồng bộ. Web không tự unlock hoặc tự bỏ qua server: trạng thái chờ là thông tin, phiếu hết hạn có nút tạo phiếu mới qua USB. Sau phiếu mới, worker phải thấy telemetry hợp lệ rồi gửi `lock_recovery_confirmed`; chỉ khi `lock_recovery_ack` hoàn tất, web mới cho lưu cấu hình.

Dashboard hiện xác nhận thiết bị `ESP32C3-A012ADBA2010` đã ghép nhưng `Offline`, dù USB báo MQTT connected; cần kiểm tra service worker đang chạy và subscribe topic telemetry. Không có log exception không chứng minh worker đã nhận message.
