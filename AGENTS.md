# H2T Smart Garden IoT V5

## Mục tiêu
Xây dựng SaaS multi-tenant, nhiều nhà, mỗi chậu một ESP32-C3 Super Mini, hoạt động offline-first. Yêu cầu gốc tại docs/MASTER_PROMPT_V5.md. Thương hiệu H2T, giao diện tiếng Việt, timezone mặc định Asia/Ho_Chi_Minh.

## Quy tắc kiến trúc
- Next.js/TypeScript, FastAPI/Python, SQLAlchemy/Alembic/PostgreSQL, Redis, Mosquitto, PlatformIO/C++.
- Mọi dữ liệu nghiệp vụ có tenant_id. Xác thực membership trước khi chọn tenant scope. Dùng composite foreign keys và PostgreSQL RLS.
- API dùng database role không sở hữu bảng, không có BYPASSRLS. Migration và worker là dịch vụ tin cậy riêng.
- Quyền sở hữu thiết bị nằm ở tenant. Claim atomic, mã dùng một lần, có thời hạn và bằng chứng sở hữu. MAC không phải bí mật.
- MQTT credentials riêng, ACL riêng, không retain lệnh mở van. Publish không đồng nghĩa thực thi.
- Trạng thái thiết bị, ACK, kết quả tưới và bằng chứng độ ẩm phải phân biệt rõ.

## Safety invariants
- Van mặc định OFF bằng phần mềm và điện trở pull-down. Không tự mở van thật trong phiên phát triển.
- Safety engine chạy cục bộ bằng monotonic timer, không phụ thuộc mạng để đóng van.
- Không tưới khi chưa hiệu chuẩn, commissioning, sensor invalid/stale, emergency lock hoặc vượt ngân sách.
- SEMI_AUTO không tự chuyển AUTO. Reboot không tiếp tục phiên tưới cũ.
- Emergency lock bền qua reboot. Không tự xóa critical fault.
- Không khẳng định đóng cơ học khi chỉ biết commanded state. Không bịa thông số phần cứng.

## Coding và kiểm thử
- Ghim dependency và cập nhật lockfile. Không đưa mock data vào production.
- Chạy lint, build và test phù hợp. Kiểm thử ít nhất hai tenant độc lập, replay, expiry, quyền và safety.
- Không đánh dấu PASS khi chưa chạy. Phân biệt BUILD_VERIFIED, TEST_VERIFIED, SIMULATION_VERIFIED, HARDWARE_VERIFIED.
- Cập nhật TASKS.md, IMPLEMENTATION_STATUS.md và ARCHITECTURE_DECISIONS.md theo trạng thái thực tế.
- Đầu phiên đọc các tệp tiến độ, kiểm tra git status và tiếp tục mã hiện có.

## Quyền nạp firmware
Trang /flash chỉ dành cho SUPER_ADMIN/PLATFORM_ADMIN hoặc tài khoản được admin nền tảng cấp FlashAccessGrant. Tenant OWNER/ADMIN không tự có quyền flash. Mọi manifest và binary phải qua API xác thực, không đặt firmware dưới public. Kiểm tra lại quyền trước lần ghi, cấp/thu hồi có audit. Không cắt ngang một phiên đang ghi flash khi quyền bị thu hồi.

## Ràng buộc triển khai
Không xóa database, không mở van thật, không triển khai ra Internet và không mua dịch vụ khi chưa có yêu cầu. Người dùng đã yêu cầu commit/push mã nguồn lên https://github.com/haileevn/h2tsmartgaden.git để tự deploy bằng Coolify; cho phép commit/push trong phạm vi đó, không tự deploy VPS. Secrets nằm trong .env hoặc secret store, không ghi vào tài liệu hoặc log.

## Onboarding ESP32
Domain đích https://sg.h2t.dev. /firmware chỉ dành SUPER_ADMIN/PLATFORM_ADMIN (FlashAccessGrant không đủ), /setup cho cấu hình Wi-Fi và mã ghép tenant OWNER/ADMIN. Chỉ require_flash được đăng ký factory proof. Bootstrap nhận hardware-bound expiring ticket + proof, tenant lấy từ server, retry cùng receipt trong hạn, không đổi ownership qua reset. Wi-Fi không gửi API. AP mật khẩu riêng/cửa sổ 10 phút, không mở van từ portal. Firmware profile editor là config lúc chạy, không tuyên bố biên dịch source tùy ý.

## Nhiều board ESP32
Catalog firmware/boards.json dùng chung cho header compile-time, manifest, API và sơ đồ /flash. Bốn profile: C3 Super Mini 4MB (0/3/4), ESP32 WROOM32 4MB (34/26/27), S2 Saola1 4MB (1/16/17), S3 DevKitC1 N8 8MB (1/16/17); lần lượt ADC/valve/setup. Không sao chép logic safety thành các fork. Không suy ra mọi board cùng chip đều tương thích. ESP32 classic đọc eFuse bảo vệ, không bỏ qua lỗi GET_SECURITY_INFO để cho nạp. Chỉ phần cứng thật mới được đánh dấu HARDWARE_VERIFIED.

## Firmware Studio và đổi Wi-Fi
Profile runtime và nội dung OLED tại /firmware chỉ do admin nền tảng quản lý; thư viện mẫu toàn nền tảng không chứa Wi-Fi/customer secrets. API/middleware chặn cả tenant admin lẫn flash-granted users. USB là service console vật lý: studio_configure cần cửa sổ Setup và giữ nút; không mở RPC này qua AP. Wi-Fi thử 30 giây trước commit profile, thất bại giữ mạng cũ; không reset cloud identity/tenant/calibration. Không tuyên bố biên dịch source tùy ý trên server.
