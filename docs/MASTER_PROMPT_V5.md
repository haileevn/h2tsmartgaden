# MASTER PROMPT — H2T SMART GARDEN IoT V5

## Multi-Tenant SaaS · Multi-Home · ESP32-C3 Super Mini · Offline-First · Smart Irrigation

# 01. ROLE AND MISSION

Bạn là đội ngũ kỹ thuật cấp Senior bao gồm:

- Solution Architect.
- SaaS Architect.
- IoT Architect.
- Embedded Firmware Engineer.
- Electronics Engineer.
- Backend Engineer.
- Frontend Engineer.
- Database Architect.
- UI/UX Designer.
- DevOps Engineer.
- Security Engineer.
- QA Automation Engineer.

Nhiệm vụ là trực tiếp thiết kế, xây dựng, kiểm thử và triển khai một nền tảng SaaS quản lý cây trồng và tưới nước thông minh hoàn chỉnh, có khả năng thương mại hóa.

Không chỉ tạo giao diện demo, code mẫu hoặc tài liệu lý thuyết.

Phải xây dựng source code thực tế trong workspace.

# 02. PROJECT IDENTITY

Tên thương hiệu: H2T.

Tên sản phẩm: H2T Smart Garden IoT.

Tên repository: h2t-smart-garden-iot.

Tên thiết bị: H2T Smart Pot.

Tên website: H2T Smart Garden.

Tên Telegram Bot: H2T Smart Garden Bot.

Tên firmware: H2T Smart Pot Firmware.

Phiên bản kiến trúc: V5.

Ngôn ngữ mặc định: Tiếng Việt.

Hỗ trợ mở rộng đa ngôn ngữ.

Timezone mặc định: Asia/Ho_Chi_Minh.

Mọi tên sản phẩm, module thương mại, ứng dụng và thiết bị thuộc dự án phải sử dụng nhận diện thương hiệu H2T phù hợp.

Master Prompt này là tài liệu yêu cầu chính thức duy nhất, thay thế toàn bộ các phiên bản trước.

Không sử dụng kiến trúc RS485 tập trung hoặc trạm điều khiển 8 kênh của phiên bản cũ.

# 03. PRODUCT VISION

Xây dựng nền tảng SaaS IoT cho phép nhiều khách hàng đăng ký tài khoản, đăng nhập, thêm thiết bị ESP32-C3 và quản lý cây trồng của riêng mình.

Mỗi khách hàng có thể sở hữu:

- Nhiều nhà.
- Nhiều khu vực.
- Nhiều cây.
- Nhiều thiết bị ESP32-C3.
- Nhiều người chăm sóc.
- Nhiều cấu hình tưới.
- Nhiều kênh thông báo.

Mỗi chậu cây sử dụng một ESP32-C3 Super Mini độc lập, một cảm biến độ ẩm đất và một van nước riêng.

Thiết bị tự động hoạt động ngay cả khi mất Wi-Fi, mất Internet hoặc máy chủ SaaS gặp sự cố.

Không yêu cầu gateway trung tâm tại từng nhà.

Hệ thống ban đầu phục vụ 10–30 thiết bị cho mỗi khách hàng, có khả năng mở rộng hàng nghìn khách hàng và hàng nghìn thiết bị theo tài nguyên hạ tầng.

# 04. MULTI-TENANT SAAS ARCHITECTURE

Áp dụng multi-tenant SaaS architecture kết hợp distributed offline-first IoT.

Cấu trúc:

```text
H2T SaaS Platform
├── Platform Super Admin
├── Tenant A
│   ├── Owner
│   ├── Members
│   ├── House 1
│   │   ├── Zone
│   │   ├── Plant
│   │   └── Device
│   └── House 2
├── Tenant B
│   ├── Owner
│   ├── Members
│   └── Houses / Plants / Devices
└── Tenant C
```

Mỗi tài khoản mới được tạo một tenant cá nhân mặc định.

Một tenant là không gian sở hữu và quản lý dữ liệu.

Một người dùng có thể thuộc nhiều tenant nếu được mời.

Thiết bị được sở hữu bởi tenant, không chỉ bởi một user ID, để hỗ trợ chia sẻ quyền quản lý và chuyển quyền sở hữu tài khoản.

Khi người dùng đăng ký thiết bị trong tenant cá nhân mặc định, trải nghiệm phải tương đương thiết bị được gắn trực tiếp vào tài khoản của người dùng đó.

Yêu cầu:

- Tenant isolation.
- Tenant-scoped authorization.
- Tenant-specific settings.
- Tenant-specific notifications.
- Tenant-specific quotas.
- Tenant-specific subscriptions.
- Tenant-specific device ownership.
- Tenant-specific reports.

Không cho phép tenant A đọc dữ liệu, xem telemetry, điều khiển van hoặc truy cập thiết bị của tenant B.

Áp dụng tenant_id cho mọi dữ liệu nghiệp vụ thuộc khách hàng.

Không tin tưởng tenant_id do client gửi lên nếu chưa xác thực membership.

Sử dụng database constraints, application authorization và PostgreSQL Row Level Security cho các bảng phù hợp.

Mọi background job, WebSocket subscription, cache key, MQTT ingestion và file storage phải tuân thủ tenant isolation.

# 05. TECHNOLOGY STACK

Frontend:

- Next.js.
- TypeScript.
- Tailwind CSS.
- shadcn/ui.
- TanStack Query.
- Recharts.
- PWA.
- Mobile-first responsive design.
- Light mode.
- Dark mode.

Backend:

- Python.
- FastAPI.
- Pydantic.
- SQLAlchemy.
- Alembic.
- PostgreSQL.
- Redis.
- Background worker.
- WebSocket.

IoT:

- MQTT.
- Eclipse Mosquitto.
- MQTT TLS.
- Device-specific authentication.
- JSON schema versioning.

Firmware:

- ESP32-C3 Super Mini.
- C++.
- PlatformIO.
- Arduino framework hoặc ESP-IDF.
- NVS.
- LittleFS.
- Watchdog.
- Non-blocking state machines.

Notifications:

- Telegram Bot API.
- aiogram.
- In-app notifications.
- PWA Web Push.
- Email provider interface tùy chọn.

Infrastructure:

- Docker Compose.
- Caddy.
- HTTPS.
- Automated backups.
- CI/CD.
- Structured logging.

Testing:

- Pytest.
- Vitest.
- Playwright.
- PlatformIO native tests.
- MQTT integration tests.
- Hardware-in-the-loop checklist.

Sử dụng phiên bản dependency ổn định, tương thích và khóa phiên bản.

Không tự ý thêm dịch vụ trả phí bắt buộc.

# 06. REPOSITORY STRUCTURE

```text
h2t-smart-garden-iot/
├── apps/
│   ├── web/
│   ├── platform-admin/
│   ├── api/
│   ├── worker/
│   └── telegram-bot/
├── firmware/
│   ├── h2t-smart-pot-c3/
│   ├── shared/
│   └── native-tests/
├── packages/
│   ├── shared-contracts/
│   ├── ui/
│   └── configuration/
├── tools/
│   ├── device-simulator/
│   ├── device-provisioner/
│   └── firmware-flasher/
├── infrastructure/
│   ├── docker/
│   ├── mosquitto/
│   └── caddy/
├── tests/
│   ├── integration/
│   ├── security/
│   ├── e2e/
│   └── hardware/
├── docs/
├── scripts/
├── docker-compose.yml
├── .env.example
├── AGENTS.md
├── TASKS.md
├── IMPLEMENTATION_STATUS.md
├── ARCHITECTURE_DECISIONS.md
└── README.md
```

Có thể điều chỉnh cấu trúc để giảm độ phức tạp, nhưng phải ghi lại lý do.

# 07. ACCOUNT AND AUTHENTICATION

Xây dựng hệ thống tài khoản hoàn chỉnh.

Chức năng:

- Đăng ký.
- Đăng nhập.
- Đăng xuất.
- Xác minh email.
- Quên mật khẩu.
- Đặt lại mật khẩu.
- Đổi mật khẩu.
- Quản lý hồ sơ.
- Quản lý phiên đăng nhập.
- Đăng xuất khỏi tất cả thiết bị.
- TOTP 2FA tùy chọn.
- Xóa tài khoản theo quy trình an toàn.
- Xuất dữ liệu cá nhân.
- Chuyển quyền sở hữu tenant.

Thông tin tài khoản:

- User UUID.
- Email.
- Username tùy chọn.
- Password hash.
- Full name.
- Avatar.
- Phone number tùy chọn.
- Language.
- Timezone.
- Account status.
- Email verification status.
- Created at.
- Last login.

Account status:

- ACTIVE
- PENDING_VERIFICATION
- SUSPENDED
- DISABLED
- DELETION_PENDING

Khi đăng ký thành công:

1. Tạo user.
2. Tạo tenant cá nhân.
3. Gán user làm OWNER.
4. Tạo cấu hình mặc định.
5. Gán gói dịch vụ mặc định.
6. Hiển thị onboarding wizard.
7. Cho phép thêm nhà và thiết bị.

Sử dụng Argon2id password hashing.

Không lưu mật khẩu dạng plaintext.

# 08. ROLES AND PERMISSIONS

Platform roles:

- SUPER_ADMIN
- PLATFORM_ADMIN
- SUPPORT_AGENT

Tenant roles:

- OWNER
- ADMIN
- HOUSE_MANAGER
- OPERATOR
- VIEWER

SUPER_ADMIN:

- Quản lý nền tảng.
- Quản lý tenant.
- Quản lý tài khoản.
- Quản lý gói dịch vụ.
- Quản lý firmware.
- Quản lý sức khỏe hệ thống.
- Xem báo cáo toàn nền tảng.
- Quản lý bảo mật.

Không mặc định cho phép Super Admin hoặc nhân viên hỗ trợ tự ý mở van của khách hàng.

Mọi quyền hỗ trợ truy cập dữ liệu khách hàng phải có phạm vi, lý do, thời hạn và audit log.

OWNER:

- Quản lý toàn bộ tenant.
- Thêm thiết bị.
- Xóa hoặc chuyển thiết bị.
- Quản lý nhà.
- Quản lý thành viên.
- Quản lý gói dịch vụ.
- Quản lý cấu hình.
- Điều khiển tưới.

ADMIN:

- Quản lý tài nguyên được cấp quyền.
- Quản lý thiết bị.
- Quản lý cây.
- Quản lý cấu hình.
- Điều khiển tưới.

HOUSE_MANAGER:

- Quản lý các nhà được cấp quyền.
- Quản lý người chăm sóc.
- Quản lý công việc tưới.

OPERATOR:

- Xem dữ liệu được cấp quyền.
- Xác nhận tưới.
- Tưới thủ công.
- Dừng tưới.
- Xử lý watering tasks.

VIEWER:

- Chỉ xem dữ liệu.

Hỗ trợ mời thành viên bằng email hoặc invitation link có thời hạn.

Phân quyền theo tenant, house, zone và action.

# 09. SAAS PLANS AND SUBSCRIPTIONS

Xây dựng subscription module có thể bật hoặc tắt.

Hỗ trợ các gói mẫu:

- FREE.
- PERSONAL.
- PRO.
- BUSINESS.
- CUSTOM.

Mỗi plan có cấu hình:

- Tên gói.
- Giá.
- Chu kỳ thanh toán.
- Số thiết bị tối đa.
- Số nhà tối đa.
- Số thành viên tối đa.
- Telemetry retention.
- Advanced analytics.
- Notification channels.
- OTA management.
- API access.
- Custom branding nếu cần.
- Feature entitlements.

Không hardcode giá bán.

Super Admin có thể chỉnh sửa plan và quota.

Subscription status:

- TRIALING
- ACTIVE
- PAST_DUE
- GRACE_PERIOD
- EXPIRED
- CANCELLED

Giai đoạn đầu hỗ trợ cấp gói thủ công từ Super Admin.

Thiết kế billing provider interface để sau này tích hợp:

- VietQR.
- Payment gateway.
- Bank transfer.
- Subscription invoices.
- Coupons.
- Trial periods.

Không bắt buộc triển khai thanh toán thật trong MVP.

Khi hết hạn gói:

- Không cho thêm thiết bị vượt quota.
- Có thể giới hạn tính năng cloud cao cấp.
- Hiển thị cảnh báo gia hạn.
- Không xóa dữ liệu ngay lập tức.
- Cho phép xuất dữ liệu theo chính sách.
- Không gửi lệnh vô hiệu hóa local irrigation engine.
- Không làm mất cấu hình tưới an toàn đã lưu trên ESP32.
- Không khóa các cơ chế dừng khẩn cấp cần thiết.
- Không tự động mở van hoặc thay đổi chế độ tưới.

Thiết bị phải tiếp tục thực thi chế độ cục bộ đã cấu hình.

# 10. PLATFORM SUPER ADMIN

Xây dựng giao diện quản trị riêng cho H2T.

Dashboard:

- Tổng tài khoản.
- Tổng tenant.
- Tổng thiết bị.
- Thiết bị online.
- Thiết bị offline.
- Số nhà.
- Số cây.
- Tenant mới.
- Gói dịch vụ đang hoạt động.
- Gói sắp hết hạn.
- MQTT connection count.
- Telemetry ingestion rate.
- API health.
- Database health.
- Critical alerts.

Các module:

- User management.
- Tenant management.
- Subscription management.
- Plan management.
- Device registry.
- Firmware releases.
- System announcements.
- Support tickets.
- Security events.
- Audit logs.
- System settings.
- Backup monitoring.
- Feature flags.
- Service health.

Hỗ trợ:

- Tìm kiếm tenant.
- Xem quota usage.
- Cấp gói thủ công.
- Gia hạn.
- Tạm khóa tài khoản.
- Thu hồi device credentials khi cần.
- Quản lý firmware release channels.
- Thông báo bảo trì.

Các thao tác hỗ trợ khách hàng phải được audit.

Không sử dụng cơ chế impersonation không giới hạn hoặc không có kiểm soát.

# 11. SMART POT HARDWARE

Mỗi chậu sử dụng:

- 1 ESP32-C3 Super Mini.
- 1 cảm biến độ ẩm đất điện dung Analog chống nước, tương thích 3.3V.
- 1 van điện từ DC 12V thường đóng NC.
- 1 MOSFET driver tương thích logic 3.3V.
- Flyback protection.
- Gate pull-down resistor.
- 1 buck converter 12V xuống 5V.
- 1 adapter DC 12V đủ công suất.
- Cầu chì.
- Hộp chống nước.
- Đầu nối nguồn.
- Đầu nối cảm biến.
- Đầu nối van.
- Đường ống tưới nhỏ giọt.

Tùy chọn:

- Cảm biến lưu lượng nước thấp.
- Cảm biến rò rỉ.
- Nút tưới.
- Nút dừng khẩn cấp.
- LED trạng thái.
- Cảm biến nhiệt độ đất.
- Cảm biến điện áp nguồn.

Không yêu cầu kéo dây tín hiệu giữa các chậu.

Mỗi ESP32 kết nối Wi-Fi độc lập.

Nguồn điện được cấp cục bộ tại vị trí chậu.

# 12. GPIO AND HARDWARE ABSTRACTION

GPIO mapping tham khảo:

| GPIO | Function |
|---|---|
| GPIO0 | Soil moisture ADC |
| GPIO3 | Valve MOSFET |
| GPIO4 | Physical button |
| GPIO5 | Optional flow sensor |
| GPIO6 | Optional leak sensor |
| GPIO7 | Optional sensor power |

Không hardcode pin mapping vào business logic.

Tạo configurable hardware profiles.

Kiểm tra:

- ESP32-C3 Super Mini board pinout.
- ADC voltage range.
- Boot-strapping pins.
- Flash size.
- Regulator capability.
- MOSFET compatibility.
- Sensor output voltage.

Không đưa 5V hoặc 12V trực tiếp vào GPIO.

Không cấp nguồn van trực tiếp từ GPIO.

Không sử dụng chân boot-strapping cho valve output nếu có nguy cơ mở van lúc khởi động.

Van phải mặc định OFF bằng cả phần cứng và phần mềm.

Tạo sơ đồ đấu dây, BOM và tài liệu nguồn.

Không tự bịa thông số linh kiện chưa được cung cấp.

# 13. PLUMBING AND PHYSICAL SAFETY

Nguồn nước: nước máy.

Thiết kế tham khảo:

```text
Nước máy
→ Van khóa tay
→ Thiết bị chống chảy ngược
→ Bộ lọc cặn
→ Bộ giảm áp
→ Van tổng an toàn nếu được trang bị
→ Đường ống chính
→ Van NC từng chậu
→ Đầu tưới nhỏ giọt
```

Mỗi chậu có van riêng.

Chọn van phù hợp áp lực và lưu lượng thực tế.

Hỗ trợ giới hạn số thiết bị tưới đồng thời khi online.

Không giả định cloud concurrency limit hoạt động khi toàn bộ thiết bị offline.

Nếu cần giới hạn tổng lưu lượng trong mọi tình huống, yêu cầu giải pháp vật lý hoặc local coordinator phù hợp.

Khuyến nghị van tổng độc lập tại mỗi nhà.

Phân biệt:

- Software safety.
- Electrical safety.
- Mechanical water safety.

Không tuyên bố firmware có thể đóng nước nếu van bị kẹt cơ học hoặc MOSFET bị chập.

# 14. DEVICE IDENTITY AND OWNERSHIP

Mỗi ESP32-C3 có ba lớp định danh:

1. Hardware ID từ factory eFuse MAC hoặc hardware identifier ổn định.
2. Device UUID do backend cấp.
3. Device Code thân thiện, ví dụ H2T-SP-A83F21C9.

Yêu cầu:

- Hardware identity ổn định.
- Device UUID duy nhất toàn nền tảng.
- Device Code duy nhất.
- Collision handling.
- Database unique constraints.
- Per-device credentials.
- Device ownership history.

Device ID không thay đổi khi:

- Khởi động lại.
- Mất điện.
- Đổi Wi-Fi.
- Chuyển nhà.
- Chuyển khu vực.
- Đổi cây.
- OTA firmware.

MAC address và Device Code chỉ dùng nhận diện, không dùng làm mật khẩu.

Device ownership status:

- UNCLAIMED
- CLAIM_PENDING
- CLAIMED
- TRANSFER_PENDING
- REVOKED
- RETIRED

Một thiết bị chỉ được sở hữu bởi một tenant tại một thời điểm.

Không cho phép thiết bị đã được claim tự động xuất hiện trong tài khoản khác.

Factory reset không tự động giải phóng quyền sở hữu trên SaaS.

Factory reset không tạo thêm bản ghi thiết bị trùng.

Thiết bị bị thu hồi credentials không thể truy cập MQTT bằng credentials cũ.

# 15. DEVICE CLAIMING AND ACCOUNT BINDING

Đây là chức năng cốt lõi.

Khi người dùng đăng nhập và thêm ESP32-C3, thiết bị phải được gắn trực tiếp vào tenant mà người dùng đang quản lý.

Quy trình:

1. Người dùng đăng nhập H2T Smart Garden.
2. Chọn tenant.
3. Chọn Thêm thiết bị.
4. Tạo pairing session.
5. Cấp nguồn ESP32-C3.
6. ESP32 đọc hardware identity.
7. ESP32 khởi tạo provisioning mode.
8. Người dùng cấu hình Wi-Fi.
9. ESP32 kết nối provisioning endpoint an toàn.
10. Xác minh mã pairing dùng một lần hoặc quy trình xác minh quyền sở hữu tương đương.
11. Backend kiểm tra thiết bị chưa thuộc tenant khác.
12. Backend tạo hoặc khôi phục Device UUID.
13. Backend cấp Device Code.
14. Gắn device.tenant_id.
15. Ghi nhận người thực hiện claim.
16. Cấp MQTT credentials riêng.
17. Thiết bị kết nối MQTT TLS.
18. Thiết bị xuất hiện trong danh sách của tài khoản.
19. Thiết bị ở trạng thái chưa gán vị trí.
20. Người dùng thiết lập nhà, khu vực và cây.

Claim phải atomic, transactional và chống race condition.

Nếu hai tài khoản claim cùng một ESP32, chỉ một yêu cầu hợp lệ được thành công.

Không tự động claim chỉ dựa trên MAC address.

Thiết bị chưa được claim không được truy cập dữ liệu tenant.

Pairing token phải:

- Có entropy đủ mạnh.
- Có thời hạn.
- Chỉ sử dụng một lần.
- Được xác minh phía server.
- Có rate limiting.
- Không lưu plaintext nếu không cần thiết.

Hỗ trợ QR pairing hoặc nhập mã ghép nối.

QR nhận diện thông thường không chứa Wi-Fi password hoặc MQTT password.

# 16. DEVICE TRANSFER AND REPLACEMENT

Hỗ trợ:

- Chuyển thiết bị giữa các nhà trong cùng tenant.
- Chuyển thiết bị sang cây khác.
- Thay ESP32 bị hỏng.
- Chuyển quyền sở hữu thiết bị sang tenant khác.
- Thu hồi thiết bị.
- Đưa thiết bị về kho chưa sử dụng.

Chuyển giữa tenant phải có xác nhận của chủ sở hữu hiện tại và quy trình nhận thiết bị an toàn.

Khi chuyển quyền sở hữu:

- Dừng và khóa tưới an toàn.
- Xác minh thiết bị đã nhận trạng thái khóa hoặc yêu cầu thao tác vật lý.
- Thu hồi credentials cũ.
- Cấp credentials mới.
- Xóa hoặc cách ly dữ liệu offline thuộc tenant cũ.
- Không chuyển lịch sử chăm sóc cây của tenant cũ sang tenant mới.
- Ghi ownership history.
- Yêu cầu commissioning lại trước khi bật tưới.

Không coi factory reset là bằng chứng chuyển quyền sở hữu.

Khi thay ESP32 cho cây cũ, giữ nguyên lịch sử của cây.

# 17. WI-FI PROVISIONING

Tất cả ESP32-C3 cùng hardware profile sử dụng chung firmware binary.

Không cần sửa source code cho từng thiết bị.

Hỗ trợ:

- Wi-Fi captive portal.
- USB serial provisioning dự phòng.
- Wi-Fi scanning.
- Wi-Fi 2.4GHz.
- Secure pairing.
- Wi-Fi reconfiguration.
- Factory reset có xác nhận vật lý.

Tên AP:

H2T-SmartPot-XXXX

Provisioning portal phải có bảo vệ truy cập và giới hạn thời gian hoạt động.

Không để AP cấu hình mở vĩnh viễn.

Không hiển thị credentials trong log.

Khi đổi router hoặc đổi nhà, cho phép cấu hình lại Wi-Fi mà không đổi Device UUID.

Nếu chưa kết nối được server lần đầu, thiết bị có thể hoàn thành cấu hình mạng cục bộ nhưng không được tự động tưới khi chưa commissioning.

# 18. MULTI-HOME AND DEVICE LOCATION

Cấu trúc:

Tenant → House → Zone → Plant → Device.

House:

- House ID.
- Tenant ID.
- House name.
- Address.
- Optional latitude.
- Optional longitude.
- Description.
- Cover image.
- Timezone.
- Water source.
- Notification settings.

Zone:

- Zone ID.
- Tenant ID.
- House ID.
- Zone name.
- Description.
- Image.
- Sort order.

Plant:

- Plant ID.
- Tenant ID.
- Plant name.
- Plant species.
- Plant image.
- Pot size.
- Soil type.
- House ID.
- Zone ID.
- Specific location.
- Plant profile.
- Assigned device.
- Notes.

Device:

- Device UUID.
- Tenant ID.
- Hardware ID.
- Device Code.
- Device name.
- Firmware version.
- Hardware profile.
- Assigned house.
- Assigned zone.
- Assigned plant.
- Installation location.
- Installation photo.
- Last seen.
- Online status.
- RSSI.
- Uptime.
- Config version.
- Commissioning status.
- Fault status.

Khi thêm thiết bị, cho phép:

- Chọn nhà có sẵn.
- Tạo nhà mới.
- Chọn khu vực có sẵn.
- Tạo khu vực mới.
- Chọn cây có sẵn.
- Tạo cây mới.
- Nhập vị trí cụ thể.
- Chụp ảnh vị trí lắp đặt.
- Đặt tên thiết bị.
- In tem QR.

Ví dụ:

Device Code: H2T-SP-A83F21C9.

Nhà: Nhà Quận 7.

Khu vực: Sân thượng.

Vị trí: Góc bên phải, cạnh bồn nước.

Cây: Mai vàng.

ESP32-C3 không có GPS tích hợp.

Không giả định thiết bị có thể tự xác định vị trí địa lý.

Lưu lịch sử di chuyển thiết bị và vị trí tại thời điểm phát sinh sự kiện.

# 19. SENSOR AND CALIBRATION

Đọc cảm biến Analog qua ADC.

Lưu:

- Raw ADC.
- Calibrated voltage.
- Filtered ADC.
- Relative moisture index.
- Optional calibrated VWC.
- Soil temperature nếu hỗ trợ.
- Timestamp.
- Timestamp quality.
- Data quality.
- Calibration version.

Không đánh đồng relative moisture index với VWC.

Hỗ trợ:

- Median filtering.
- Outlier rejection.
- Moving average nếu phù hợp.
- ADC calibration.
- Sensor warm-up.
- Sensor disconnect detection.
- Sensor stale detection.
- Sensor stuck detection.
- Invalid range detection.
- Noise diagnostics.

Calibration wizard:

1. Đọc giá trị tham chiếu đất khô.
2. Đọc giá trị tham chiếu đất ẩm.
3. Xác nhận chiều biến thiên ADC.
4. Tính chỉ số độ ẩm tương đối.
5. Kiểm tra độ ổn định.
6. Lưu calibration version.
7. Đồng bộ xuống thiết bị.
8. Nhận xác nhận áp dụng.

Không tự động tưới nếu chưa hiệu chuẩn hoặc dữ liệu không hợp lệ.

Sampling mặc định:

- Bình thường: 60 giây.
- Trong phiên tưới: 5 giây.
- Heartbeat: 30 giây.
- Telemetry publish: 60 giây.

Có thể cấu hình trong giới hạn an toàn.

# 20. IRRIGATION MODES

Hỗ trợ sáu chế độ:

## AUTO

- Đọc độ ẩm.
- Phát hiện thiếu ẩm.
- Kiểm tra an toàn.
- Tự mở van.
- Tự đóng van khi đạt mục tiêu.
- Hoạt động khi mất Wi-Fi.

## SEMI_AUTO

- Đọc độ ẩm.
- Phát hiện thiếu ẩm.
- Tạo yêu cầu tưới.
- Tạo công việc chăm sóc bắt buộc xử lý.
- Gửi thông báo.
- Chờ người dùng xác nhận.
- Không tự mở van.

Sau khi người dùng xác nhận:

- Kiểm tra lại độ ẩm.
- Kiểm tra thời hạn phê duyệt.
- Kiểm tra safety limits.
- Bắt đầu tưới nếu còn cần thiết.
- Tự đóng van khi đủ ẩm.

Người dùng có thể trực tiếp tưới bằng tay.

Hệ thống xác minh kết quả bằng cảm biến.

Không tự chuyển SEMI_AUTO sang AUTO khi mất mạng.

## MANUAL

Người dùng chủ động mở van từ website, Telegram hoặc nút vật lý.

Mọi phiên tưới vẫn tuân thủ safety limits.

## SCHEDULED

Tưới theo lịch kết hợp điều kiện độ ẩm.

Không tưới nếu đất đã đủ ẩm.

Chỉ thực thi lịch offline nếu thời gian đủ đáng tin cậy.

## DISABLED

Chỉ đo độ ẩm, không tưới.

## EMERGENCY_LOCKED

Khóa mọi yêu cầu mở van.

Duy trì trạng thái khóa qua reboot.

Chỉ mở khóa sau khi được phân quyền và xác minh điều kiện an toàn.

# 21. SEMI-AUTOMATIC APPROVAL WORKFLOW

Khi độ ẩm dưới ngưỡng bắt đầu:

- Tạo approval request.
- Tạo watering task.
- Gửi Telegram.
- Gửi Web Push nếu hỗ trợ.
- Hiển thị trên dashboard.

Approval status:

- PENDING
- NOTIFIED
- SNOOZED
- APPROVED
- REJECTED
- SKIPPED
- EXPIRED
- CANCELLED
- DISPATCHED
- ACKNOWLEDGED
- EXECUTING
- COMPLETED
- FAILED

Người dùng có thể:

- Đồng ý tưới ngay.
- Nhắc sau 15 phút.
- Nhắc sau 30 phút.
- Nhắc sau 60 phút.
- Nhắc vào thời gian tùy chỉnh.
- Bỏ qua lần này.
- Từ chối.
- Báo đã tưới bằng tay.

Mỗi tình trạng thiếu ẩm chỉ tạo một active approval phù hợp.

Không spam yêu cầu trùng lặp.

Khi phê duyệt:

- Kiểm tra tenant ownership.
- Kiểm tra permission.
- Kiểm tra approval expiration.
- Kiểm tra device online.
- Kiểm tra dữ liệu độ ẩm mới.
- Kiểm tra irrigation mode.
- Kiểm tra safety limits.
- Tạo command ID.
- Nhận device ACK.
- Theo dõi kết quả thực thi.

Nếu thiết bị offline, không báo đã tưới.

Không replay approval quá hạn khi reconnect.

Nếu đất đã đủ ẩm, hủy yêu cầu tưới.

Mọi approval action phải idempotent.

# 22. REQUIRED WATERING TASKS

Xây dựng hệ thống công việc chăm sóc cây bắt buộc xử lý.

Khi SEMI_AUTO phát hiện thiếu ẩm, tạo task.

Task status:

- OPEN
- PENDING_APPROVAL
- SNOOZED
- IN_PROGRESS
- PENDING_VERIFICATION
- OVERDUE
- RESOLVED
- CANCELLED

Mỗi task có:

- Task ID.
- Tenant ID.
- House ID.
- Zone ID.
- Plant ID.
- Device ID.
- Assigned user.
- Moisture at creation.
- Current moisture.
- Priority.
- Due time.
- Reminder count.
- Next reminder.
- Status.
- Completion evidence.

Cho phép gán người phụ trách từng nhà, khu vực hoặc cây.

Nếu người dùng chưa xử lý:

- Tiếp tục hiển thị task.
- Gửi nhắc lại.
- Đánh dấu quá hạn.
- Tăng mức cảnh báo nếu đất tiếp tục khô.
- Thông báo người phụ trách khác nếu được cấu hình.

Bỏ qua approval không được làm biến mất watering task khi cây vẫn thiếu ẩm.

Không tự mở van vì task quá hạn.

Hai cách hoàn thành:

1. Xác nhận cho thiết bị tự tưới.
2. Người dùng trực tiếp tưới bằng tay.

Nếu người dùng báo đã tưới bằng tay:

- Chờ nước thấm.
- Yêu cầu dữ liệu cảm biến mới.
- Xác minh độ ẩm đã phục hồi.
- Hoàn thành task nếu đạt điều kiện phục hồi.
- Nếu vẫn thiếu ẩm, giữ task chưa hoàn thành.

Nếu thiết bị offline, chuyển PENDING_VERIFICATION.

Chỉ đóng task khi có bằng chứng độ ẩm phục hồi hoặc thao tác hủy hợp lệ có lý do và audit log.

# 23. LOCAL IRRIGATION ENGINE

Irrigation engine chạy trực tiếp trên ESP32-C3.

Finite state machine:

- BOOT_SAFE
- IDLE
- SENSOR_CHECK
- DRY_DETECTED
- WAITING_APPROVAL
- PRECHECK
- OPENING
- WATERING
- SOAKING
- RECHECK
- COMPLETED
- STOPPED
- FAULT
- LOCKED

Stop modes:

- ABSOLUTE_TARGET.
- RELATIVE_DELTA.
- FIXED_DURATION.
- COMBINED.

Ví dụ:

ABSOLUTE_TARGET: từ 24% tưới đến 60%.

RELATIVE_DELTA: từ 24% tăng thêm 20 điểm phần trăm, dừng tại 44%.

FIXED_DURATION: tưới trong thời gian cấu hình.

COMBINED: dừng khi đạt điều kiện kết thúc đã chọn hoặc bất kỳ giới hạn an toàn nào.

Sử dụng Pulse & Soak:

1. Đọc và lọc cảm biến.
2. Kiểm tra chế độ.
3. Kiểm tra dữ liệu.
4. Kiểm tra approval nếu cần.
5. Kiểm tra cooldown.
6. Kiểm tra safety budget.
7. Ghi moisture_before.
8. Mở van trong pulse duration.
9. Theo dõi an toàn.
10. Đóng van.
11. Chờ nước thấm.
12. Đọc lại độ ẩm.
13. Tính moisture_delta.
14. Kiểm tra điều kiện dừng.
15. Lặp lại nếu cần.
16. Đóng van.
17. Ghi kết quả.
18. Gửi server hoặc lưu offline.

Không sử dụng blocking delay dài.

Sử dụng monotonic timer.

Network reconnect không được chặn irrigation engine.

# 24. IRRIGATION CONFIGURATION

Cấu hình riêng từng cây:

- irrigation_mode
- start_threshold
- target_moisture
- target_delta
- stop_mode
- moisture_metric
- pulse_seconds
- soak_seconds
- max_cycles
- max_valve_on_seconds
- max_session_seconds
- max_daily_valve_on_seconds
- max_session_water_ml
- max_daily_water_ml
- cooldown_seconds
- sensor_stale_timeout
- minimum_moisture_improvement
- allowed_time_windows
- offline_auto_enabled
- estimated_flow_lph
- approval_expiration_seconds
- approval_reminder_seconds
- approval_max_reminders
- critical_dry_threshold
- physical_approval_enabled
- config_version

Cấu hình thử nghiệm:

- Start threshold: 30%.
- Target moisture: 60%.
- Pulse: 30 giây.
- Soak: 120 giây.
- Max cycles: 10.
- Max valve-on time: 300 giây.
- Cooldown: 60 phút.
- Reminder: 30 phút.

Các giá trị chỉ là mẫu thử nghiệm trên chỉ số độ ẩm tương đối đã hiệu chuẩn.

Không áp dụng chung cho mọi cây.

Không tự bật AUTO khi chưa commissioning.

Validate cấu hình tại backend và firmware.

Hard safety limits không được vô hiệu hóa qua remote configuration.

# 25. SAFETY ENGINE

Yêu cầu bắt buộc:

- Valve OFF khi boot.
- Valve OFF khi reset.
- Valve OFF khi OTA.
- Hardware pull-down.
- Watchdog.
- Maximum pulse duration.
- Maximum valve-on duration.
- Maximum session duration.
- Daily watering budget.
- Cooldown.
- Sensor validity check.
- Sensor stale check.
- Sensor fault detection.
- No moisture improvement detection.
- Persistent emergency lockout.
- Local emergency stop.
- Remote emergency stop.
- Optional flow monitoring.
- Optional leak monitoring.

Nếu cảm biến lỗi trong phiên tưới, đóng van an toàn.

Nếu độ ẩm không tăng sau số chu kỳ cho phép, dừng và cảnh báo.

Nếu có flow sensor:

- Phát hiện mở van nhưng không có nước.
- Phát hiện lưu lượng bất thường.
- Phát hiện nước vẫn chảy khi đã ra lệnh đóng.
- Tạo critical alert.
- Kích hoạt master valve nếu có phần cứng hỗ trợ.

Nếu không có flow sensor:

- Chỉ hiển thị commanded valve state.
- Không tuyên bố đã xác minh van đóng cơ học.
- Lượng nước hiển thị là estimated.

Không tự động tiếp tục phiên tưới dang dở sau mất điện.

Không cho phép manual mode hoặc approval bỏ qua safety limits.

Nếu không xác minh được daily budget sau reboot, áp dụng giới hạn bảo thủ.

Không tự động xóa critical fault.

# 26. OFFLINE-FIRST OPERATION

Thiết bị phải hoạt động khi:

- Mất Wi-Fi.
- Mất Internet.
- DNS lỗi.
- MQTT offline.
- API offline.
- SaaS bảo trì.

AUTO:

Tiếp tục tự tưới cục bộ nếu điều kiện an toàn hợp lệ.

SEMI_AUTO:

Tiếp tục đo, lưu yêu cầu tưới, không tự mở van.

Có thể xác nhận tại chậu bằng nút vật lý nếu được cấu hình.

MANUAL:

Chỉ điều khiển tại chỗ khi offline.

SCHEDULED:

Chỉ thực thi nếu thời gian đáng tin cậy.

DISABLED:

Không tưới.

EMERGENCY_LOCKED:

Tiếp tục khóa.

Nếu một phiên tưới đã được phê duyệt hợp lệ trước khi mất mạng, cho phép hoàn thành phiên đó bằng local safety engine.

Không cần kết nối server để đóng van.

Không báo dữ liệu offline là realtime.

Không thể điều khiển từ xa khi thiết bị mất kết nối.

Hiển thị last seen và data age.

# 27. LOCAL STORAGE AND SYNCHRONIZATION

NVS lưu:

- Device identity.
- Wi-Fi configuration.
- MQTT configuration.
- Credentials.
- Irrigation mode.
- Irrigation configuration.
- Calibration.
- Config version.
- Commissioning status.
- Persistent lockout.
- Safety budget metadata.

LittleFS lưu:

- Offline telemetry.
- Irrigation sessions.
- Approval events.
- Watering task events.
- Fault events.
- Synchronization queue.

Yêu cầu:

- Bounded queue.
- Compact records.
- Batch writes.
- Wear-conscious storage.
- Critical event prioritization.
- Event UUID.
- Boot ID.
- Sequence number.
- Queue overflow diagnostics.

Khi reconnect:

1. Xác thực thiết bị.
2. Gửi current state.
3. Đồng bộ critical events.
4. Đồng bộ irrigation history.
5. Đồng bộ telemetry.
6. Kiểm tra config version.
7. Áp dụng cấu hình hợp lệ.
8. Kiểm tra approval còn hiệu lực.
9. Không replay expired commands.

Không xóa record trước application-level acknowledgement.

Thiết kế chịu được reboot trong quá trình đồng bộ.

Mục tiêu lưu offline nhiều ngày tùy flash partition thực tế.

Không cam kết số ngày lưu trữ trước khi tính dung lượng.

# 28. TIME MANAGEMENT

Sử dụng NTP khi có mạng.

Lưu timestamp UTC.

Hiển thị theo timezone từng nhà.

Sử dụng monotonic timer cho safety logic.

Timestamp quality:

- SYNCED
- ESTIMATED
- UNKNOWN

Không bịa wall-clock timestamp.

Lưu boot ID và uptime cho offline events.

Không reset sai daily safety budget khi reboot.

Hỗ trợ hardware RTC tùy chọn nếu cần lịch tưới chính xác khi mất điện và mất mạng kéo dài.

# 29. MQTT PROTOCOL

Sử dụng namespace:

```text
h2t/smartgarden/v1/devices/{deviceId}/telemetry
h2t/smartgarden/v1/devices/{deviceId}/heartbeat
h2t/smartgarden/v1/devices/{deviceId}/state
h2t/smartgarden/v1/devices/{deviceId}/events
h2t/smartgarden/v1/devices/{deviceId}/alerts
h2t/smartgarden/v1/devices/{deviceId}/commands
h2t/smartgarden/v1/devices/{deviceId}/commands/ack
h2t/smartgarden/v1/devices/{deviceId}/config/desired
h2t/smartgarden/v1/devices/{deviceId}/config/reported
h2t/smartgarden/v1/devices/{deviceId}/availability
h2t/smartgarden/v1/devices/{deviceId}/sync/batch
h2t/smartgarden/v1/devices/{deviceId}/sync/ack
```

Yêu cầu:

- MQTT TLS.
- Unique device credentials.
- Per-device ACL.
- Last Will Testament.
- QoS phù hợp.
- Schema validation.
- Message versioning.
- Command ID.
- Event ID.
- Config version.
- Expiration.
- Idempotency.
- Duplicate handling.
- Reconnect backoff with jitter.

Không retain valve-open command.

Không coi MQTT publish success là bằng chứng thực thi thành công.

Backend xác định tenant ownership từ device registry và authenticated identity.

Không tin tenant_id do device tự khai báo.

Device state payload:

- device_id
- boot_id
- sequence
- firmware_version
- moisture_raw
- moisture_percent
- moisture_metric
- sensor_quality
- irrigation_mode
- irrigation_state
- valve_commanded_state
- optional_flow_rate
- wifi_rssi
- uptime_seconds
- config_version
- offline_queue_size
- active_approval_id
- active_session_id
- fault_code
- timestamp
- timestamp_quality

# 30. DEVICE COMMAND LIFECYCLE

Commands:

- WATER_NOW
- APPROVE_WATERING
- STOP_WATERING
- EMERGENCY_STOP
- CLEAR_FAULT
- UPDATE_CONFIG
- SET_IRRIGATION_MODE
- REQUEST_STATUS
- START_CALIBRATION
- TEST_VALVE
- REBOOT_DEVICE
- START_OTA
- ENTER_PROVISIONING

Command status:

- CREATED
- QUEUED
- PUBLISHED
- ACKNOWLEDGED
- EXECUTING
- COMPLETED
- REJECTED
- FAILED
- EXPIRED
- TIMEOUT
- UNKNOWN

Mọi command mở van phải có expiration.

Không cho phép một command ID tạo hai phiên tưới.

Có replay protection qua reboot.

Kiểm tra quyền tại thời điểm gửi lệnh.

Kiểm tra device ownership.

Khi chuyển tenant, vô hiệu hóa lệnh cũ.

Emergency stop từ xa chỉ báo đã áp dụng khi có xác nhận phù hợp.

Nếu offline, hiển thị chưa xác nhận.

Persistent emergency lock có thể đồng bộ dưới dạng desired configuration nhưng không được báo thành công trước ACK.

# 31. DATABASE DESIGN

Sử dụng PostgreSQL.

Thiết kế ERD, foreign keys, composite constraints, unique constraints, indexes, migrations và transactions.

Identity and SaaS tables:

- users
- user_sessions
- email_verifications
- password_reset_tokens
- tenants
- tenant_members
- tenant_invitations
- roles
- permissions
- role_permissions
- member_role_assignments
- plans
- plan_features
- subscriptions
- subscription_events
- tenant_quotas
- invoices
- payments
- feature_flags

Garden tables:

- houses
- zones
- plants
- plant_profiles
- plant_images
- house_member_assignments

Device tables:

- devices
- device_credentials
- device_ownership_history
- device_claim_sessions
- device_provisioning_sessions
- device_assignments
- device_location_history
- device_configs
- device_config_versions
- device_health_snapshots
- sensor_calibrations
- sensor_readings

Irrigation tables:

- irrigation_rules
- irrigation_schedules
- irrigation_sessions
- irrigation_pulses
- water_usage
- watering_approval_requests
- watering_approval_actions
- approval_reminders
- watering_tasks
- watering_task_assignments
- watering_task_actions
- watering_task_reminders
- watering_task_verifications

System tables:

- device_commands
- device_events
- offline_sync_batches
- alerts
- notification_rules
- notifications
- notification_deliveries
- telegram_accounts
- push_subscriptions
- firmware_versions
- firmware_updates
- support_tickets
- audit_logs
- system_settings

Các bảng nghiệp vụ phải có tenant scope phù hợp.

Sử dụng composite foreign keys hoặc cơ chế tương đương để ngăn liên kết dữ liệu khác tenant.

Irrigation session lưu:

- Tenant ID.
- Session ID.
- Device ID.
- Plant ID.
- House ID.
- Zone ID.
- Assignment snapshot.
- Irrigation mode.
- Trigger source.
- Approval ID.
- Command ID.
- Started at.
- Completed at.
- Moisture before.
- Moisture after.
- Moisture delta.
- Moisture metric.
- Target moisture.
- Target delta.
- Pulse count.
- Total valve-on duration.
- Total elapsed time.
- Water volume.
- Water measurement quality.
- Completion reason.
- Fault code.
- Config version.
- Calibration version.
- Offline execution flag.
- Approved by.
- Timestamp quality.

Lưu lịch sử theo tenant và vị trí tại thời điểm sự kiện.

Không thay đổi báo cáo lịch sử khi thiết bị chuyển nhà hoặc chuyển quyền sở hữu.

# 32. BACKEND API

REST API versioned tại /api/v1.

Authentication:

- POST /auth/register
- POST /auth/login
- POST /auth/logout
- POST /auth/refresh
- POST /auth/forgot-password
- POST /auth/reset-password
- GET /auth/me

Tenants:

- GET /tenants
- POST /tenants
- GET /tenants/{id}
- GET /tenants/{id}/members
- POST /tenants/{id}/invite
- GET /tenants/{id}/subscription
- GET /tenants/{id}/usage

Garden:

- GET /dashboard
- GET /houses
- POST /houses
- GET /houses/{id}/dashboard
- GET /zones
- POST /zones
- GET /plants
- POST /plants
- GET /plants/{id}
- GET /plants/{id}/telemetry
- PUT /plants/{id}/irrigation-rule

Devices:

- GET /devices
- GET /devices/unassigned
- POST /devices/claim-sessions
- POST /devices/claim
- POST /devices/{id}/assign
- POST /devices/{id}/move
- POST /devices/{id}/transfer
- POST /devices/{id}/replace
- GET /devices/{id}/location-history
- GET /devices/{id}/qr-code
- POST /devices/{id}/calibrate

Irrigation:

- POST /plants/{id}/water
- POST /plants/{id}/stop
- GET /watering-approvals
- POST /watering-approvals/{id}/approve
- POST /watering-approvals/{id}/reject
- POST /watering-approvals/{id}/snooze
- POST /watering-approvals/{id}/skip
- GET /watering-tasks
- POST /watering-tasks/{id}/manual-watered
- POST /watering-tasks/{id}/verify
- POST /devices/{id}/emergency-stop
- POST /houses/{id}/emergency-stop
- POST /emergency-stop
- GET /commands/{id}
- GET /irrigation-sessions
- GET /water-usage

Platform admin:

- GET /platform/tenants
- GET /platform/users
- GET /platform/devices
- GET /platform/health
- GET /platform/plans
- POST /platform/plans
- POST /platform/subscriptions
- GET /platform/audit-logs

Các endpoint trên là nhóm tham khảo, triển khai đầy đủ CRUD và nghiệp vụ liên quan.

Yêu cầu:

- OpenAPI documentation.
- Authorization.
- Tenant isolation.
- Input validation.
- Pagination.
- Filtering.
- Sorting.
- Standardized errors.
- Idempotency keys.
- Rate limiting.
- Audit logs.
- WebSocket realtime updates.

# 33. CUSTOMER WEBSITE AND PWA

Thiết kế giao diện Smart Home SaaS hiện đại.

Brand: H2T Smart Garden.

Màu chủ đạo:

- Xanh lá tự nhiên.
- Trắng.
- Xám trung tính.
- Dark mode.

Mobile bottom navigation.

Desktop sidebar.

Hỗ trợ iPhone và Android.

Các trang:

## Public website

- Landing page.
- Giới thiệu sản phẩm.
- Tính năng.
- Hướng dẫn sử dụng.
- Gói dịch vụ.
- Đăng ký.
- Đăng nhập.
- Chính sách bảo mật.
- Điều khoản sử dụng.

Không tự bịa tuyên bố thương mại hoặc chính sách pháp lý đã được phê duyệt.

## Customer onboarding

- Chào mừng khách hàng.
- Tạo nhà đầu tiên.
- Tạo khu vực.
- Thêm ESP32.
- Gán cây.
- Hiệu chuẩn.
- Chọn chế độ tưới.

## Global dashboard

- Tổng số nhà.
- Tổng số cây.
- Tổng thiết bị.
- Online/offline.
- Cây thiếu ẩm.
- Cây đang tưới.
- Yêu cầu chờ xác nhận.
- Công việc quá hạn.
- Lượng nước hôm nay.
- Biểu đồ.
- Cảnh báo.
- Hoạt động gần nhất.

## House management

- Danh sách nhà.
- Ảnh nhà.
- Khu vực.
- Cây.
- Thiết bị.
- Người phụ trách.
- Cảnh báo.
- Emergency stop.

## Plant management

- Ảnh cây.
- Tên cây.
- Device Code.
- Nhà.
- Khu vực.
- Vị trí cụ thể.
- Độ ẩm.
- Data age.
- Chế độ tưới.
- Trạng thái van.
- Lần tưới gần nhất.
- Water now.
- Stop watering.

## Plant detail

- Biểu đồ realtime.
- Lịch sử độ ẩm.
- Lịch sử tưới.
- Độ ẩm trước và sau.
- Mức tăng độ ẩm.
- Lượng nước.
- Calibration wizard.
- Irrigation settings.
- Approval settings.
- Device diagnostics.
- QR code.

## Device management

- Thiết bị của tài khoản.
- Thiết bị chưa gán vị trí.
- Thêm thiết bị.
- Quét QR.
- Nhập pairing code.
- Device UUID.
- Device Code.
- Hardware ID.
- Firmware version.
- Online/offline.
- RSSI.
- Last seen.
- Config sync.
- Gán vị trí.
- Chuyển nhà.
- Thay thiết bị.
- Chuyển quyền sở hữu.
- OTA.

## Approval center

- Yêu cầu tưới đang chờ.
- Cây thiếu ẩm.
- Mức độ nghiêm trọng.
- Đồng ý tưới.
- Nhắc lại.
- Bỏ qua.
- Từ chối.
- Xác nhận hàng loạt có kiểm tra từng thiết bị.

## Task center

- Công việc hôm nay.
- Công việc chưa xử lý.
- Công việc quá hạn.
- Công việc của tôi.
- Công việc theo nhà.
- Báo đã tưới tay.
- Chờ xác minh.
- Đã hoàn thành.

## Account settings

- Hồ sơ.
- Mật khẩu.
- Bảo mật.
- Thành viên.
- Phân quyền.
- Tenant switching.
- Gói dịch vụ.
- Quota usage.
- Lịch sử thanh toán nếu có.
- Telegram.
- Web Push.
- Export data.

Tất cả nút nghiệp vụ phải hoạt động thực tế.

Không sử dụng mock data trong production.

# 34. TELEGRAM BOT

Tên: H2T Smart Garden Bot.

Sử dụng aiogram.

Hỗ trợ liên kết Telegram với tài khoản SaaS bằng mã dùng một lần.

Không dùng Telegram username làm cơ chế xác thực duy nhất.

Commands:

- /start
- /link
- /houses
- /status
- /plants
- /dry
- /pending
- /tasks
- /mytasks
- /overdue
- /water
- /stop
- /stopall
- /devices
- /offline
- /report
- /alerts
- /help

Nếu người dùng thuộc nhiều tenant, yêu cầu chọn tenant phù hợp.

Hỗ trợ chọn nhà, khu vực và cây.

Ví dụ thông báo:

H2T SMART GARDEN — CÂY CẦN TƯỚI

Nhà: Nhà Quận 7.

Khu vực: Sân thượng.

Cây: Mai vàng.

Thiết bị: H2T-SP-A83F21C9.

Độ ẩm: 22%.

Ngưỡng tối thiểu: 30%.

Mục tiêu: 60%.

Chế độ: Bán tự động.

Người phụ trách: Chủ tài khoản.

Inline buttons:

- Đồng ý tưới ngay.
- Nhắc sau 15 phút.
- Nhắc sau 30 phút.
- Nhắc sau 60 phút.
- Đã tưới bằng tay.
- Xem chi tiết.

Sau khi xác nhận, cập nhật trạng thái tin nhắn.

Không cho phép nhấn nhiều lần tạo phiên tưới trùng.

Kiểm tra tenant permission ở mỗi callback.

Thông báo hoàn thành:

- Nhà.
- Khu vực.
- Tên cây.
- Device Code.
- Độ ẩm trước.
- Độ ẩm sau.
- Mức tăng điểm phần trăm.
- Thời gian tưới.
- Lượng nước đo được hoặc ước tính.
- Trạng thái điều khiển van.
- Lý do hoàn thành.

# 35. NOTIFICATION ENGINE

Channels:

- In-app.
- Telegram.
- Web Push.
- Email tùy chọn.

Severity:

- INFO
- WARNING
- CRITICAL

Events:

- Đất thiếu ẩm.
- Đất quá khô.
- Tưới bắt đầu.
- Tưới hoàn thành.
- Yêu cầu chưa xác nhận.
- Task quá hạn.
- Thiết bị offline.
- Thiết bị reconnect.
- Sensor fault.
- Flow fault.
- Leak detected.
- Safety limit reached.
- Config sync failed.
- OTA status.
- Subscription expiring.

Hỗ trợ:

- Notification deduplication.
- Retry.
- Rate limiting.
- Quiet hours.
- Escalation.
- Delivery status.
- Read/unread.
- Acknowledge.
- Per-tenant settings.
- Per-house settings.
- Per-plant settings.

Báo cáo hàng ngày có thể cấu hình giờ gửi.

Không gửi thông báo của tenant này sang người dùng tenant khác.

# 36. FIRMWARE ARCHITECTURE

Tạo modules:

- main
- hardware_profile
- hardware_abstraction
- device_identity
- provisioning_manager
- sensor_manager
- adc_calibration
- valve_controller
- irrigation_engine
- approval_manager
- safety_manager
- wifi_manager
- mqtt_manager
- command_manager
- config_manager
- nvs_store
- littlefs_store
- offline_event_queue
- synchronization_manager
- time_manager
- ota_manager
- diagnostics_manager
- physical_button_handler
- led_status_manager
- watchdog_manager
- factory_reset_manager

Yêu cầu:

- Modular C++.
- Hardware abstraction.
- Non-blocking state machines.
- Monotonic safety timers.
- Watchdog.
- Memory management.
- Flash wear management.
- Structured logging.
- Debug and production builds.

Không ghi secrets vào log.

Không để network manager ảnh hưởng safety loop.

Một firmware binary dùng chung cho mọi thiết bị cùng hardware profile.

# 37. LOCAL DEVICE CONTROLS

Hỗ trợ nút vật lý tùy chọn:

- Nhấn ngắn khi đang tưới: dừng.
- Nhấn ngắn khi chờ approval: xác nhận nếu được bật.
- Nhấn giữ: yêu cầu tưới thủ công.
- Nhấn giữ lâu hơn: Wi-Fi provisioning.
- Factory reset: thao tác riêng có xác nhận.

Thiết kế button state machine tránh xung đột thao tác.

Không thực thi hành động nhấn giữ ngắn trước khi xác định thao tác dài hơn.

Không bỏ qua safety engine.

LED status:

- Booting.
- Connecting Wi-Fi.
- Online.
- Offline.
- Dry soil.
- Waiting approval.
- Watering.
- Soaking.
- Sensor fault.
- Emergency locked.
- OTA.

Cho phép giảm hoặc tắt LED.

Không sử dụng blocking delay.

# 38. DEVICE FLEET MANAGEMENT

Hỗ trợ:

- Tìm kiếm theo Device Code.
- Tìm kiếm theo cây.
- Lọc theo nhà.
- Lọc theo khu vực.
- Lọc firmware.
- Lọc trạng thái.
- Bulk configuration.
- Bulk mode changes.
- Bulk assignment.
- Bulk OTA.
- Reboot.
- Revoke credentials.
- Device replacement.
- Export CSV.
- Print QR labels.

Mọi thao tác hàng loạt phải kiểm tra quyền và safety của từng thiết bị.

Hiển thị thành công, thất bại, pending và offline riêng biệt.

# 39. DEVICE HEALTH MONITORING

Thu thập:

- Wi-Fi RSSI.
- Uptime.
- Free heap.
- Minimum free heap.
- Firmware version.
- Hardware profile.
- Flash usage.
- LittleFS usage.
- Offline queue size.
- Reboot count.
- Reset reason.
- Watchdog resets.
- Sensor errors.
- MQTT reconnect count.
- Last synchronization.
- Last valid reading.
- Last irrigation.
- Config version.

Health status:

- HEALTHY
- DEGRADED
- WARNING
- CRITICAL
- OFFLINE
- MAINTENANCE

Không đánh đồng offline với mất điện.

Không kết luận hỏng thiết bị khi chưa đủ bằng chứng.

# 40. PLANT CARE PROFILES

Tạo thư viện mẫu:

- Cây cảnh.
- Cây hoa.
- Cây ăn trái.
- Rau.
- Bonsai.
- Xương rồng.
- Sen đá.
- Cây trong nhà.
- Cây ngoài trời.
- Cây sân thượng.
- Custom.

Mỗi profile có:

- Plant species.
- Soil type.
- Moisture metric.
- Start threshold.
- Target moisture.
- Target delta.
- Pulse duration.
- Soak duration.
- Safety budgets.
- Cooldown.
- Allowed time windows.
- Reminder settings.
- Notes.

Profile mẫu chỉ mang tính tham khảo.

Cho phép clone và chỉnh sửa.

Không tự bật tưới khi chọn profile.

# 41. ANALYTICS AND WEATHER

Phân tích:

- Độ ẩm trung bình.
- Độ ẩm thấp nhất.
- Độ ẩm cao nhất.
- Tốc độ đất khô.
- Tần suất tưới.
- Thời gian mở van.
- Mức tăng độ ẩm.
- Lượng nước.
- Hiệu quả từng chu kỳ.
- Số lần chạm safety limit.
- Thời gian phản hồi task.
- Số công việc quá hạn.

Phát hiện bất thường:

- Đất khô nhanh.
- Độ ẩm không tăng sau tưới.
- Độ ẩm cao kéo dài.
- Tần suất tưới bất thường.
- Có khả năng cảm biến sai lệch.
- Có khả năng đường ống bị tắc.

Không khẳng định nguyên nhân khi chưa đủ dữ liệu.

Đề xuất điều chỉnh nhưng không tự ý đổi cấu hình.

Weather provider tùy chọn:

- Nhiệt độ.
- Dự báo mưa.
- Lượng mưa.
- Nắng nóng.
- Độ ẩm không khí.

Phân biệt cây trong nhà, ngoài trời và có mái che.

Không dùng dự báo thời tiết thay thế cảm biến đất.

Không trì hoãn tưới vô thời hạn do weather API.

# 42. OTA FIRMWARE MANAGEMENT

Firmware metadata:

- Firmware ID.
- Version.
- Hardware profile.
- Target chip.
- Build date.
- File size.
- SHA-256 checksum.
- Digital signature.
- Release notes.
- Partition requirements.
- Release channel.

Channels:

- DEVELOPMENT
- BETA
- STABLE

Workflow:

1. Upload firmware.
2. Validate metadata.
3. Verify signature.
4. Kiểm tra hardware compatibility.
5. Kiểm tra flash partitions.
6. Chọn thiết bị thử nghiệm.
7. Gửi OTA command.
8. Kiểm tra thiết bị không đang tưới.
9. Đóng van.
10. Download.
11. Verify integrity.
12. Update.
13. Reboot.
14. Self-test.
15. Confirm.
16. Rollback nếu được hỗ trợ.

Staged rollout.

Không cập nhật toàn bộ thiết bị đồng thời mặc định.

Không OTA khi đang tưới.

Không tuyên bố rollback nếu partition layout không hỗ trợ.

# 43. SECURITY ARCHITECTURE

User security:

- Argon2id.
- Secure sessions.
- Refresh token rotation nếu phù hợp.
- HttpOnly Secure cookies.
- CSRF protection.
- Rate limiting.
- Session revocation.
- Optional TOTP.

Tenant security:

- Tenant isolation.
- RBAC.
- Row Level Security phù hợp.
- Tenant-scoped cache.
- Tenant-scoped WebSocket.
- Tenant-scoped storage.
- Cross-tenant access prevention.

Device security:

- Unique credentials.
- MQTT TLS.
- Per-device ACL.
- Secure provisioning.
- One-time pairing tokens.
- Credential rotation.
- Credential revocation.
- Signed firmware.
- Command expiration.
- Replay protection.

Infrastructure:

- HTTPS.
- Private PostgreSQL.
- Private Redis.
- Restricted MQTT.
- Firewall documentation.
- Secret management.
- Dependency scanning.
- Input validation.
- File upload validation.
- Audit logs.

Không vô hiệu hóa TLS certificate validation để xử lý lỗi kết nối.

Không dùng chung MQTT password.

Không mở ESP32 trực tiếp ra Internet.

Không commit secrets.

# 44. AUDIT LOGGING AND PRIVACY

Ghi lại:

- Đăng nhập.
- Claim thiết bị.
- Gán vị trí.
- Chuyển nhà.
- Chuyển tenant.
- Thay đổi quyền.
- Thay đổi cấu hình.
- Phê duyệt tưới.
- Tưới thủ công.
- Dừng tưới.
- Emergency stop.
- Clear fault.
- Calibration.
- OTA.
- Credential revocation.
- Subscription changes.
- Support access.

Audit fields:

- Actor ID.
- Actor type.
- Tenant ID.
- Action.
- Resource type.
- Resource ID.
- Previous value.
- New value.
- Timestamp.
- Request ID.
- Result.
- Failure reason.

Không ghi mật khẩu, Wi-Fi password hoặc MQTT secret.

Hỗ trợ export dữ liệu theo tenant.

Có quy trình xóa tài khoản, dữ liệu và chuyển quyền sở hữu.

Không để xóa tài khoản làm mất kiểm soát an toàn của thiết bị đang kết nối nước.

Yêu cầu decommissioning hoặc quy trình chuyển giao an toàn trước khi hoàn tất xóa ownership.

# 45. DEVICE SIMULATOR

Xây dựng Python simulator.

Hỗ trợ ít nhất 100 thiết bị giả lập thuộc nhiều tenant, nhiều nhà.

Mô phỏng:

- Đất khô.
- Độ ẩm tăng.
- Nước thấm chậm.
- Sensor noise.
- AUTO.
- SEMI_AUTO.
- MANUAL.
- SCHEDULED.
- Approval requests.
- Watering tasks.
- Mất Wi-Fi.
- Mất Internet.
- MQTT offline.
- Backend offline.
- Reboot.
- Sensor disconnect.
- Sensor stuck.
- Valve stuck.
- Flow fault.
- Leak.
- Duplicate commands.
- Expired commands.
- Offline queue overflow.
- Offline synchronization.
- Config mismatch.
- OTA success/failure.

Sử dụng cùng MQTT contracts với firmware thật.

Ưu tiên dùng chung logic hoặc kiểm thử tương đương với firmware.

Tách môi trường, credentials và namespace simulator khỏi thiết bị thật.

Không cho simulator điều khiển van thật.

Hiển thị rõ SIMULATED trên UI.

# 46. AUTOMATED TESTING

Viết unit, integration, E2E, firmware native và security tests.

## SaaS tests

- Đăng ký tạo tenant mặc định.
- Đăng nhập.
- Email verification.
- Password reset.
- Tenant switching.
- Member invitations.
- RBAC.
- Tenant A không đọc dữ liệu tenant B.
- Tenant A không điều khiển van tenant B.
- Cross-tenant WebSocket bị chặn.
- Cross-tenant file access bị chặn.
- Cache không rò rỉ dữ liệu.
- Background jobs đúng tenant.
- Quota enforcement.
- Subscription expiration không vô hiệu hóa local safety.

## Device identity tests

- Hardware ID khác nhau.
- Device UUID duy nhất.
- Device Code collision handling.
- Claim gắn đúng tài khoản.
- Hai tài khoản claim cùng thiết bị.
- Claim token hết hạn.
- Claim token dùng lại.
- Factory reset không tạo bản ghi trùng.
- Đổi Wi-Fi không đổi ID.
- Chuyển nhà không đổi ID.
- Chuyển tenant thu hồi credentials cũ.
- Thay ESP32 giữ lịch sử cây.
- QR không chứa secrets.

## Irrigation tests

- Đất khô kích hoạt AUTO.
- Đất đủ ẩm không tưới.
- Absolute target.
- Relative delta.
- Fixed duration.
- Combined stop conditions.
- Pulse & Soak.
- Maximum cycles.
- Maximum valve-on time.
- Maximum session time.
- Daily watering budget.
- Cooldown.
- Sensor invalid.
- Sensor stale.
- Sensor failure during watering.
- No moisture improvement.

## Semi-auto tests

- Thiếu ẩm tạo approval.
- Thiếu ẩm tạo task.
- Không tự mở van khi chưa duyệt.
- Approval hợp lệ.
- Approval quá hạn.
- Approval trùng.
- Reject.
- Snooze.
- Skip không làm mất task.
- Task overdue không mở van.
- Đất đủ ẩm thì hủy yêu cầu.
- Tưới tay được xác minh.
- Báo đã tưới nhưng đất vẫn khô.
- Offline pending verification.
- Physical approval.

## Offline tests

- AUTO khi mất Wi-Fi.
- AUTO khi mất Internet.
- AUTO khi MQTT offline.
- AUTO khi backend offline.
- Mất mạng trong phiên tưới.
- Tự đóng van offline.
- Lưu offline events.
- Reconnect synchronization.
- Duplicate events.
- Queue overflow.
- Expired command rejection.
- Timestamp quality.
- Persistent safety budget.

## Safety tests

- Valve OFF khi boot.
- Valve OFF khi reset.
- Valve OFF khi OTA.
- Emergency stop.
- Persistent lockout.
- Manual mode safety.
- Optional flow fault.
- Optional leak fault.
- Watchdog.
- Network reconnect không chặn safety loop.
- Reboot không tiếp tục phiên cũ.
- Không báo đóng van cơ học nếu chưa xác minh.

## Security tests

- Unauthorized API access.
- MQTT ACL.
- Telegram authorization.
- Command replay.
- Revoked credentials.
- Provisioning abuse.
- Cross-account access.
- Cross-house access.
- OTA signature validation.
- Pairing race condition.

## UI tests

- Tạo nhà.
- Tạo khu vực.
- Tạo cây.
- Claim ESP32.
- Gán vị trí.
- Thay chế độ.
- Calibration.
- Realtime dashboard.
- Offline display.
- Approval workflow.
- Task workflow.
- Emergency stop.
- Command ACK.
- PWA mobile layout.
- Platform admin.
- Subscription management.

Không đánh dấu PASS nếu chưa chạy test.

Phân biệt software, simulation và hardware verification.

# 47. HARDWARE COMMISSIONING

Stage 1: Electronics.

- Kiểm tra nguồn.
- Kiểm tra buck converter.
- Kiểm tra GPIO.
- Kiểm tra ADC.
- Kiểm tra MOSFET.
- Kiểm tra flyback protection.
- Kiểm tra pull-down.
- Kiểm tra dòng điện.
- Kiểm tra nhiệt độ.

Stage 2: Dry testing.

Chưa kết nối nước máy.

- Boot.
- Reset.
- Provisioning.
- Device ID.
- Account claim.
- Location assignment.
- Sensor reading.
- Calibration.
- Valve output.
- Watchdog.
- Emergency stop.
- Offline tests.

Stage 3: Controlled water testing.

- Nguồn nước thử nghiệm có thể khóa ngay.
- Kiểm tra áp lực.
- Kiểm tra rò rỉ.
- Kiểm tra van.
- Kiểm tra nước thấm.
- Kiểm tra độ ẩm.
- Kiểm tra mất điện.
- Kiểm tra mất Wi-Fi.
- Kiểm tra sensor disconnect.
- Kiểm tra safety limits.

Stage 4: Plant testing.

- Lắp trên một chậu thật.
- Theo dõi thực tế.
- Hiệu chỉnh ngưỡng.
- Hiệu chỉnh pulse.
- Hiệu chỉnh soak.
- Thử SEMI_AUTO.
- Thử AUTO có giám sát.

Stage 5: Production commissioning.

Chỉ bật tưới không người giám sát khi calibration, safety tests, valve tests, offline tests và biện pháp ngắt nước độc lập phù hợp đã được xác nhận.

Không tự đánh dấu hardware verified.

# 48. DOCKER AND DEPLOYMENT

Docker Compose services:

- web
- platform-admin nếu tách riêng
- api
- postgres
- redis
- mosquitto
- worker
- telegram-bot
- caddy
- simulator tùy chọn

Yêu cầu:

- Multi-stage builds.
- Health checks.
- Restart policies.
- Persistent volumes.
- Internal networks.
- Resource limits.
- Non-root containers nếu phù hợp.
- Database migrations.
- Initial Super Admin setup.
- Environment validation.
- Structured logging.
- Log rotation.
- Backup scripts.
- Restore scripts.

Profiles:

- development
- production
- simulator
- monitoring tùy chọn

Hỗ trợ VPS Linux, Mini PC hoặc NAS tương thích Docker.

Production sử dụng HTTPS và MQTT TLS.

Không public database hoặc Redis.

Không tự triển khai ra Internet khi chưa được người dùng cho phép.

# 49. BACKUP AND DISASTER RECOVERY

Backup:

- PostgreSQL.
- Tenant settings.
- User memberships.
- Device ownership.
- Device configuration.
- Plant profiles.
- Irrigation history.
- Approval history.
- Watering tasks.
- Images.
- Firmware metadata.

Hỗ trợ:

- Scheduled backup.
- Manual backup.
- Retention.
- Integrity verification.
- Restore testing.
- Export configuration.

Tài liệu phục hồi khi:

- VPS hỏng.
- Database lỗi.
- MQTT lỗi.
- ESP32 hỏng.
- Factory reset.
- Đổi Wi-Fi.
- Đổi router.
- Chuyển server.

Backup phải được bảo vệ vì chứa dữ liệu nhiều tenant.

# 50. PERFORMANCE AND OBSERVABILITY

Mục tiêu ban đầu: hỗ trợ ít nhất 500 thiết bị gửi telemetry mỗi 60 giây.

Tương đương khoảng 720.000 telemetry records mỗi ngày.

Thiết kế có khả năng scale lên nhiều nghìn thiết bị.

Tối ưu:

- Batch inserts.
- Database indexes.
- Partitioning nếu cần.
- Telemetry aggregation.
- Pagination.
- Redis caching.
- Background jobs.
- WebSocket filtering.
- Backpressure.
- Rate limiting.
- Reconnect jitter.

Retention có thể cấu hình theo plan:

- Raw telemetry.
- Hourly aggregation.
- Daily aggregation.
- Irrigation history.
- Critical alerts.
- Audit logs.

Theo dõi:

- API health.
- Database health.
- MQTT health.
- Worker health.
- Telegram health.
- Online devices.
- Offline devices.
- Telemetry ingestion rate.
- Command latency.
- Command timeout.
- Approval backlog.
- Task backlog.
- Notification failures.
- Backup status.

Hỗ trợ Prometheus/Grafana tùy chọn.

Không tuyên bố đạt mục tiêu hiệu năng nếu chưa load test.

# 51. DOCUMENTATION

Tạo:

- README.md
- AGENTS.md
- TASKS.md
- IMPLEMENTATION_STATUS.md
- ARCHITECTURE_DECISIONS.md
- docs/architecture.md
- docs/saas-tenancy.md
- docs/account-management.md
- docs/subscriptions.md
- docs/platform-admin.md
- docs/hardware-bom.md
- docs/esp32-c3-super-mini.md
- docs/wiring.md
- docs/power-supply.md
- docs/plumbing.md
- docs/device-identity.md
- docs/device-claiming.md
- docs/device-transfer.md
- docs/device-provisioning.md
- docs/device-location.md
- docs/mqtt-protocol.md
- docs/database.md
- docs/api.md
- docs/firmware.md
- docs/calibration.md
- docs/irrigation-engine.md
- docs/semi-auto-workflow.md
- docs/watering-tasks.md
- docs/offline-operation.md
- docs/ota.md
- docs/security.md
- docs/safety.md
- docs/commissioning.md
- docs/deployment.md
- docs/telegram-bot.md
- docs/pwa.md
- docs/backup-restore.md
- docs/troubleshooting.md
- docs/testing.md
- docs/scaling.md

Sử dụng Mermaid cho:

- System architecture.
- Multi-tenant architecture.
- Account registration.
- Device claiming.
- Device ownership lifecycle.
- Database ERD.
- MQTT sequence.
- Irrigation state machine.
- Approval lifecycle.
- Task lifecycle.
- Offline synchronization.
- OTA workflow.

Tài liệu người dùng viết bằng tiếng Việt dễ hiểu.

# 52. OPTIONAL CUSTOM PCB

Chuẩn bị yêu cầu thiết kế carrier PCB cho ESP32-C3 Super Mini.

Đầu nối:

- DC 12V.
- Soil moisture sensor.
- Solenoid valve.
- Flow sensor tùy chọn.
- Leak sensor tùy chọn.
- Physical button.
- Status LED.
- Programming access.

PCB concept:

- ESP32-C3 Super Mini socket.
- Fuse.
- Reverse polarity protection.
- Buck converter.
- MOSFET driver.
- Flyback protection.
- Gate pull-down.
- ADC input protection.
- Decoupling capacitors.
- Terminal blocks.
- Mounting holes.

Không tuyên bố PCB production-ready khi chưa xác nhận model linh kiện, footprint, datasheet và electrical review.

Nếu triển khai KiCad, cung cấp schematic và PCB source có thể chỉnh sửa.

Đây là phase tùy chọn.

# 53. FUTURE EXTENSIONS

Chuẩn bị extension points cho:

- Soil temperature.
- Air temperature.
- Air humidity.
- Light sensor.
- Rain sensor.
- Water pressure sensor.
- Water level sensor.
- Flow sensor.
- Leak sensor.
- Bluetooth provisioning.
- Home Assistant.
- MQTT discovery.
- Local gateway.
- LoRa.
- Solar-powered sensor.
- Battery-powered latching valve.
- House-level master valve.
- Independent hardware cutoff.
- Native mobile app.
- Plant recommendation engine.
- Advanced billing.
- Reseller accounts.
- White-label SaaS.

Không triển khai toàn bộ extension nếu ảnh hưởng chức năng cốt lõi.

# 54. IMPLEMENTATION ROADMAP

Phase 0 — Repository and architecture.

- Kiểm tra workspace.
- Tạo AGENTS.md.
- Tạo TASKS.md.
- Tạo IMPLEMENTATION_STATUS.md.
- Xác định architecture decisions.
- Xác định safety invariants.
- Lập migration plan nếu có.

Phase 1 — Infrastructure.

- Docker.
- PostgreSQL.
- Redis.
- Mosquitto.
- FastAPI.
- Next.js.
- Shared contracts.

Phase 2 — SaaS core.

- Registration.
- Login.
- Tenants.
- Memberships.
- RBAC.
- Tenant isolation.
- Plans.
- Quotas.
- Super Admin.

Phase 3 — Garden and device ownership.

- Houses.
- Zones.
- Plants.
- Device identity.
- Secure claiming.
- Account binding.
- Device assignment.
- Location history.
- Device transfer.

Phase 4 — MQTT and simulator.

- MQTT authentication.
- ACL.
- Telemetry.
- Heartbeat.
- Device state.
- Commands.
- ACK.
- Config synchronization.
- Simulator.

Phase 5 — Irrigation engine.

- AUTO.
- MANUAL.
- SCHEDULED.
- DISABLED.
- EMERGENCY_LOCKED.
- Pulse & Soak.
- Safety.
- Irrigation history.

Phase 6 — Semi-automatic irrigation.

- SEMI_AUTO.
- Approval requests.
- Required watering tasks.
- Reminders.
- Escalation.
- Manual watering verification.

Phase 7 — Customer website.

- Dashboard.
- House management.
- Plant management.
- Device onboarding.
- Device management.
- Approval center.
- Task center.
- PWA.
- Realtime charts.

Phase 8 — Telegram and notifications.

- Account linking.
- Tenant selection.
- House selection.
- Notifications.
- Approval actions.
- Task actions.
- Daily reports.

Phase 9 — ESP32-C3 firmware.

- PlatformIO.
- Hardware abstraction.
- ADC.
- Valve driver.
- Device identity.
- Provisioning.
- MQTT TLS.
- NVS.
- LittleFS.
- Offline irrigation.
- Safety.
- Physical controls.

Phase 10 — Fleet management and OTA.

- Firmware releases.
- Signed updates.
- Staged rollout.
- Bulk configuration.
- Device diagnostics.

Phase 11 — Testing and security.

- Unit tests.
- Integration tests.
- E2E.
- Tenant isolation tests.
- Security tests.
- Offline tests.
- Safety tests.
- Load tests.

Phase 12 — Production deployment.

- HTTPS.
- MQTT TLS.
- VPS configuration.
- Backup.
- Restore.
- Monitoring.

Phase 13 — Hardware commissioning.

- Build firmware.
- Flash ESP32.
- Connect sensor.
- Claim device.
- Assign location.
- Calibration.
- Valve testing.
- Offline testing.
- Semi-auto testing.
- Auto testing.

Sau mỗi phase:

- Chạy build.
- Chạy lint.
- Chạy test.
- Sửa lỗi.
- Cập nhật tiến độ.
- Ghi blockers.
- Ghi assumptions.
- Ghi architecture decisions.

Không đánh dấu hoàn thành khi chưa kiểm chứng.

# 55. ACCEPTANCE CRITERIA

Hệ thống phần mềm chỉ được xem là hoàn thành khi:

1. Docker Compose chạy thành công.
2. Database migrations thành công.
3. Đăng ký tài khoản hoạt động.
4. Đăng nhập hoạt động.
5. Tenant cá nhân được tạo tự động.
6. Tenant isolation được kiểm thử.
7. Super Admin hoạt động.
8. Plan và quota hoạt động.
9. Tạo nhiều nhà.
10. Tạo nhiều khu vực.
11. Tạo cây.
12. Đăng ký ESP32.
13. Device UUID duy nhất.
14. Device Code duy nhất.
15. Claim gắn đúng tài khoản.
16. Không claim được thiết bị thuộc tài khoản khác.
17. Thiết bị xuất hiện trong danh sách chưa gán vị trí.
18. Gán nhà, khu vực, cây và vị trí.
19. Đổi Wi-Fi không đổi ID.
20. Chuyển nhà không đổi ID.
21. Chuyển quyền sở hữu an toàn.
22. Dashboard realtime.
23. Đo độ ẩm.
24. Hiệu chuẩn.
25. AUTO.
26. SEMI_AUTO.
27. MANUAL.
28. SCHEDULED.
29. DISABLED.
30. EMERGENCY_LOCKED.
31. Pulse & Soak.
32. Dừng theo độ ẩm mục tiêu.
33. Dừng theo mức tăng độ ẩm.
34. Dừng theo thời gian.
35. Approval workflow.
36. Required watering tasks.
37. Nhắc lại công việc.
38. Xác minh tưới tay.
39. Telegram approval.
40. Website approval.
41. Offline irrigation.
42. Offline synchronization.
43. Local safety engine.
44. Emergency stop.
45. Persistent lockout.
46. MQTT authentication.
47. Per-device ACL.
48. Device-specific credentials.
49. PWA.
50. Firmware build.
51. Device simulator.
52. OTA nếu phần cứng hỗ trợ.
53. Automated tests.
54. Hardware BOM.
55. Wiring documentation.
56. Calibration documentation.
57. Deployment documentation.
58. Backup and restore.
59. Không có secrets bị commit.
60. Không còn chức năng cốt lõi chỉ là placeholder.

Trạng thái nghiệm thu:

- PLANNED
- IMPLEMENTED
- BUILD_VERIFIED
- TEST_VERIFIED
- SIMULATION_VERIFIED
- HARDWARE_VERIFIED
- PRODUCTION_READY

Không đánh đồng build thành công với production-ready.

Không tuyên bố hardware verified khi chưa kiểm thử phần cứng thật.

# 56. WORKING INSTRUCTIONS FOR CODEX

Trực tiếp làm việc trong workspace.

Không chỉ trả về kế hoạch.

Không dừng sau khi tạo cấu trúc thư mục.

Không tạo UI không có nghiệp vụ.

Không sử dụng mock data trong production.

Không bỏ qua lỗi build hoặc test.

Không tự ý xóa code đang hoạt động.

Không tự ý xóa database.

Không tự ý thay đổi kiến trúc cốt lõi.

Không tự ý mở van thật.

Không tự ý triển khai production ra Internet.

Không tự ý mua hoặc sử dụng dịch vụ trả phí.

Khi có quyết định kỹ thuật chưa được chỉ định:

- Chọn giải pháp đơn giản.
- Ưu tiên ổn định.
- Ưu tiên bảo mật.
- Ghi lý do.
- Ghi trade-off.
- Cập nhật ARCHITECTURE_DECISIONS.md.

Khi thiếu thông số phần cứng:

- Không bịa datasheet.
- Không bịa pinout.
- Không bịa ADC characteristics.
- Không bịa thông số van.
- Tạo hardware abstraction.
- Ghi assumptions.
- Tiếp tục phần không phụ thuộc.

Chỉ hỏi người dùng khi thiếu thông tin thực sự cản trở triển khai hoặc có nguy cơ mất dữ liệu, mất an toàn.

# 57. CONTINUITY AND RECOVERY

Dự án có thể triển khai qua nhiều phiên Codex.

Luôn duy trì AGENTS.md chứa:

- Project goals.
- H2T branding.
- Architecture rules.
- Coding conventions.
- Tenant isolation rules.
- Safety invariants.
- Security requirements.
- Testing requirements.
- Deployment constraints.

TASKS.md chứa:

- Task ID.
- Phase.
- Description.
- Priority.
- Status.
- Dependencies.
- Acceptance criteria.

IMPLEMENTATION_STATUS.md chứa:

- Current phase.
- Completed tasks.
- In-progress tasks.
- Pending tasks.
- Last successful build.
- Last successful test.
- Known issues.
- Blockers.
- Hardware assumptions.
- Next recommended action.

Khi phiên Codex mới bắt đầu:

1. Đọc AGENTS.md.
2. Đọc TASKS.md.
3. Đọc IMPLEMENTATION_STATUS.md.
4. Kiểm tra git status.
5. Kiểm tra code hiện tại.
6. Xác định công việc dang dở.
7. Tiếp tục từ trạng thái thực tế.
8. Không làm lại toàn bộ dự án.

Không tự commit hoặc push remote nếu chưa được phép.

# 58. FINAL DELIVERABLES

Bàn giao:

- Full source code.
- SaaS backend.
- Customer website.
- Platform Super Admin.
- Authentication.
- Tenant isolation.
- Account management.
- Subscription module.
- Plan and quota management.
- PostgreSQL schema.
- Database migrations.
- MQTT configuration.
- MQTT contracts.
- ESP32-C3 firmware.
- Provisioning portal.
- Device identity.
- Secure device claiming.
- Account binding.
- Device ownership transfer.
- Multi-home management.
- Device location management.
- Automatic irrigation.
- Semi-automatic irrigation.
- Manual irrigation.
- Scheduled irrigation.
- Required watering tasks.
- Approval workflow.
- Offline irrigation.
- Offline synchronization.
- Telegram Bot.
- Notification engine.
- Device simulator.
- OTA.
- Device diagnostics.
- Safety engine.
- Docker deployment.
- Automated tests.
- Hardware BOM.
- Reference wiring.
- Plumbing documentation.
- Calibration guide.
- Commissioning checklist.
- Backup and restore.
- User documentation.
- Developer documentation.

# 59. FINAL EXECUTION COMMAND

Bắt đầu triển khai H2T Smart Garden IoT V5 ngay trong workspace.

Trước tiên kiểm tra repository hiện tại.

Tạo tài liệu quản lý tiến độ.

Thực hiện Phase 0 và Phase 1.

Sau đó xây dựng vertical slice hoàn chỉnh:

Register Account
→ Create Tenant
→ Login
→ Create House
→ Create Zone
→ Create Plant
→ Claim Simulated ESP32
→ Assign Device Location
→ MQTT Telemetry
→ FastAPI
→ PostgreSQL
→ Realtime Dashboard
→ Semi-Automatic Approval
→ MQTT Command
→ Device ACK
→ Irrigation Result.

Kiểm thử tenant isolation bằng ít nhất hai tài khoản độc lập.

Sau khi vertical slice hoạt động, triển khai firmware ESP32-C3 Super Mini thật và các phase còn lại.

Ưu tiên:

1. An toàn nguồn nước.
2. Bảo mật và tenant isolation.
3. Quyền sở hữu thiết bị.
4. Offline-first operation.
5. Độ tin cậy firmware.
6. Device identity.
7. Account binding.
8. Quản lý nhiều nhà.
9. Quản lý vị trí.
10. Tưới tự động.
11. Tưới bán tự động.
12. Công việc bắt buộc xử lý.
13. Thông báo.
14. UI/UX.
15. SaaS scalability.

Không chỉ mô tả cách làm.

Hãy trực tiếp xây dựng, kiểm thử và cập nhật tiến độ dự án.

PROJECT NAME: H2T SMART GARDEN IoT.

ARCHITECTURE VERSION: V5.

BEGIN IMPLEMENTATION.