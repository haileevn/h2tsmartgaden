# Cài đặt ESP32 và tự đăng ký về H2T

Domain quản lý: **https://sg.h2t.dev**. Bản local: http://localhost:3300. Domain public chưa được triển khai; không thể dùng ESP32 thật để kết nối cloud cho đến khi DNS, HTTPS và MQTT TLS đã sẵn sàng.

## Luồng USB nhanh nhất

1. Admin hoặc tài khoản được admin cấp quyền mở `/flash`, nạp gói H2T rồi khởi động lại và đóng cổng USB của trang nạp.
2. Mở `/firmware` (studio chỉ dành cho admin nền tảng) hoặc `/setup` (cài đặt Wi-Fi cho người dùng đã đăng nhập), nhấn **Chọn cổng USB**.
3. Tài khoản có quyền flash nhấn **Đăng ký định danh lần đầu**. ESP32 tự tạo secret ngẫu nhiên riêng, server chỉ lưu hash. Bước này có thể lặp lại với cùng proof, không thay proof của một thiết bị đã đăng ký.
4. Chủ sở hữu/quản lý chọn không gian và **Tạo mã ghép thiết bị**. Mã gắn đúng hardware ID và tenant, hết hạn sau 10 phút.
5. Chọn Wi-Fi **2.4 GHz**, nhập mật khẩu, tên và chu kỳ telemetry (10–3600 giây), nhấn **Lưu profile vào ESP32**. Mật khẩu Wi-Fi đi trực tiếp browser → USB → ESP32, không gửi API H2T.
6. ESP32 tự kết nối Wi-Fi, đồng bộ giờ NTP, xác minh HTTPS, đăng ký về `sg.h2t.dev`, lưu credentials MQTT riêng rồi kết nối MQTT TLS. Sau khi kết nối, gửi telemetry ngay và tiếp tục theo chu kỳ. Xem mã thiết bị, trạng thái Wi-Fi/cloud/MQTT trên trang.
7. Thiết bị xuất hiện trong dashboard quản lý. Gán cây tại mục Thiết bị. Cài mới vẫn **DISABLED, chưa hiệu chuẩn, chưa commissioning**; cấu hình mạng không cho phép mở van.

Studio hiện thiết kế **profile lúc chạy**, không có trình sửa source/build tùy ý trên server. Binary được build bằng PlatformIO và đóng gói riêng có checksum. Pin ADC0, valve GPIO3 và setup GPIO4 là profile tham chiếu cố định, cần xác minh phần cứng trước sử dụng.

## Dashboard trực tiếp trên ESP32

Thiết bị chưa ghép mở AP `H2T-Setup-<6 ký tự cuối hardware>` trong 10 phút khi bật nguồn. Mật khẩu 16 ký tự ngẫu nhiên riêng từng thiết bị, lưu NVS; xem qua USB trong cửa sổ cài đặt. Người chuẩn bị board có thể bàn giao mật khẩu và hardware ID trên nhãn riêng. Không nhúng mật khẩu chung vào binary.

Trên điện thoại: kết nối AP đó, giữ kết nối dù chưa có Internet, mở **http://192.168.4.1**, nhập mã cài đặt cũng là mật khẩu AP, chọn Wi-Fi và nhập mã ghép từ `/setup`. Trang `/setup` hỗ trợ nhập hardware ID từ nhãn để tạo mã khi không có USB. Thiết bị cần được tài khoản có quyền flash chuẩn bị định danh ít nhất một lần trước đó.

Dashboard cục bộ có trạng thái, tìm Wi-Fi bất đồng bộ, tên/chỉ kỳ telemetry, lưu và kết nối. Chỉ chấp nhận request từ interface AP, Host `192.168.4.1`, Origin cục bộ và header secret; không có CORS mở. Không hiển thị mật khẩu Wi-Fi đã lưu hoặc MQTT secret. AP tắt sau 10 phút. Giữ nút cài đặt **GPIO4 đã xác minh trong 3 giây** để mở lại. GPIO4 là nút riêng theo profile, không mặc định là nút BOOT của Super Mini.

Khi mở cài đặt, main loop dừng phiên tưới và chặn mở van bằng config DISABLED tạm thời. Network task xử lý HTTP/HTTPS/USB độc lập với safety loop. Đóng cửa sổ khôi phục profile vận hành đã có, không tiếp tục phiên tưới trước đó.

## Tính nhất quán và ownership

`POST /api/v1/firmware/factory-register` yêu cầu `require_flash`. `POST /api/v1/provisioning/tickets` yêu cầu tenant OWNER/ADMIN. `POST /api/v1/provisioning/bootstrap` dành cho ESP32, xác minh factory proof riêng cùng ticket. Tenant lấy từ ticket trên server, không lấy từ JSON của thiết bị. Kiểm tra lại membership và trạng thái tài khoản tại thời điểm bootstrap.

Bootstrap khóa factory, ticket và tenant trong transaction, kiểm tra quota/subscription, tạo Device và receipt mã hóa cùng lúc. Cùng proof + cùng ticket chỉ được nhận lại cùng credentials trong thời hạn ban đầu khi mất phản hồi HTTPS. Ticket khác không thể claim lại một hardware đã có chủ. Reset/xóa Wi-Fi không giải phóng ownership trên SaaS. Factory proof sai hoặc bị revoke bị từ chối trước khi trả receipt.

NVS namespace `h2t-net` chứa profile Wi-Fi nguyên khối và receipt cloud nguyên khối, khôi phục auxiliary ID sau power loss. Không tự xóa NVS khi cập nhật firmware. Giữ namespace `h2t` cũ cho safety, tự chuyển Wi-Fi/MQTT legacy sang namespace mới khi cần.

USB RPC newline JSON: `{id:1, method:"status"}`. Phản hồi có `protocol:"h2t-setup-v1"` và cùng ID; bỏ qua boot log. Các method: `status`, `scan`, `factory_identity` (USB, cửa sổ cài đặt), `configure`. Secret không in vào log thông thường. `factory_identity` trả proof chỉ cho ứng dụng cài đặt đang giữ USB vật lý.

Hiệu chuẩn tại `/setup#calibration` dùng RPC `calibrate_sensor`; cấu hình tưới tại `/setup#watering` dùng RPC `configure_watering` với object `config`, dùng lại mốc ADC đã lưu. Cả hai chỉ qua USB, trong cửa sổ Setup và phải giữ nút theo board (C3 GPIO4). Cấu hình tưới trả `reboot_required=true`; cần khởi động lại để áp dụng, giữ nguồn van ngắt tới khi kiểm tra hoàn tất. Không có RPC bật tưới trên dashboard Wi-Fi AP. Xem [commissioning.md](commissioning.md).

## Kiểm chứng

Firmware compile/package thành công; unit/security, PostgreSQL RLS + bootstrap retry/ownership + MQTT TLS telemetry/ACK và dashboard local được kiểm thử bằng mô phỏng. Không mở USB thật, không flash ESP32, không mở van; AP/radio/power-cut trên board vẫn chờ HARDWARE_VERIFIED. BLE chưa triển khai.

## Mở rộng ESP32 / S2 / S3

Ngoài C3 đã có ESP32 DevKit/WROOM32 4MB, ESP32-S2 Saola1 4MB, ESP32-S3 DevKitC1 N8 8MB. Dùng pin setup theo profile thay vì mặc định GPIO4: ESP32GPIO27, S2/S3GPIO17. Hardware prefix và USB status nhận đúng dòng; xem [multiboard-firmware.md](multiboard-firmware.md). Trên Saola1 và S3 N8 chọn cổng USB–UART; profile C3 giữ nativeCDC.

## Đổi Wi-Fi cho box đã có chủ

Giữ nút Setup theo board trong 3 giây, kết nối Wi-Fi H2T-Setup-XXXXXX bằng mật khẩu trên thẻ bàn giao, mở http://192.168.4.1. Nhập mã cài đặt, chọn Wi-Fi 2.4GHz và mật khẩu mới. Trang tự ẩn mã ghép khi box đã ghép; không reset/nạp lại/claim lại. Mạng mới được thử trong30giây; chỉ khi kết nối đúng SSID mới commit profile vào NVS. Thất bại thì kết nối lại cấu hình cũ. Mật khẩu không gửi cloud.

Xem [Firmware Studio và đổi mạng](firmware-studio.md).
