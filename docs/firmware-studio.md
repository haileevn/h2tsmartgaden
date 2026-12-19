# Firmware Studio và đổi Wi-Fi

## Studio dành cho quản trị viên

Mở [sg.h2t.dev/firmware](https://sg.h2t.dev/firmware). Chỉ `SUPER_ADMIN` và `PLATFORM_ADMIN` được mở trang/API. Tenant OWNER/ADMIN và tài khoản chỉ được cấp FlashAccessGrant không có quyền Studio. Link được hiển thị theo vai trò; middleware/API vẫn kiểm tra khi truy cập trực tiếp.

1. Chọn đúng board. Mỗi board có mẫu trên server và revision riêng để tránh ghi đè từ phiên khác.
2. Chỉnh tên box, chu kỳ gửi dữ liệu10–3600giây, tiêu đề/chân trang OLED, độ sáng16–255, làm mới1–5giây, hiện IP và bật/tắt OLED khi vận hành thường.
3. Xem trước trạng thái vận hành, Setup và khóa an toàn. Dữ liệu preview chỉ để xem bố cục. Tiêu đề/chân trang dùng ASCII, tối đa21ký tự. Cảnh báo và hướng dẫn Setup không bị nội dung tùy chỉnh che đi; OLED đã tắt vẫn được bật khi Setup/khóa/lỗi.
4. **Lưu mẫu trên server** lưu thư viện cấu hình. Nhập/xuất JSON hoặc chỉnh JSON rồi nhấn **Kiểm tra và dùng JSON** để đưa vào bản nháp. Mẫu không chứa mật khẩu Wi-Fi, factory proof, MQTT secret hoặc điều khiển van.
5. Kết nối USB bằng Chrome/Edge. Firmware phải báo hỗ trợ Studio; nếu chưa có, nạp bản mới đúng board qua `/flash` một lần.
6. **Đọc cấu hình box** tải profile hiện có vào bản nháp. **Lưu vào box** yêu cầu cửa sổ Setup và giữ nút vật lý Setup khi nhấn. Web kiểm tra lại quyền admin và schema trước khi gửi USB; chỉ báo thành công khi box trả `saved=true`.

Lưu vào box commit một document NVS riêng, không đổi Wi-Fi, cloud identity, calibration, budget hoặc emergency lock. OLED và chu kỳ gửi cập nhật lúc chạy. Server chỉ ghi audit `studio.prepare` là ý định; ACK USB mới là xác nhận box đã lưu. Không có tuyên bố tự phân phối mẫu lên toàn bộ fleet.

Studio chỉnh **profile runtime**. Source C++ và binary vẫn được build trong repository bằng PlatformIO; không thực thi source tùy ý từ browser/server. USB là service console vật lý tương tự commissioning, không dùng tài khoản cloud trên ESP32: người có quyền truy cập USB và nút vật lý có thể gửi RPC trực tiếp. Không mở `studio_configure` qua AP. Quyền admin bảo vệ trang web và các API cloud, không được mô tả như cơ chế ngăn người có quyền truy cập phần cứng.

## Khách đổi sang Wi-Fi mới

Đã có box thì không cần flash, reset, xóa thiết bị hoặc ghép tenant lại.

1. Giữ nút **Setup3giây**, box mở AP trong10phút. Trong lúc Setup, vòng an toàn dừng/chặn tưới. Nút Setup là nút rời theo profile, khác BOOT trên nhiều board: C3GPIO4, ESP32GPIO27, S2/S3GPIO17.
2. Trên điện thoại, kết nối `H2T-Setup-XXXXXX` bằng mật khẩu cài đặt riêng trên nhãn/thẻ bàn giao. Giữ kết nối dù hệ điều hành báo không có Internet.
3. Mở **http://192.168.4.1**, nhập mã cài đặt (cùng mật khẩu AP), tìm/chọn Wi-Fi2.4GHz và nhập mật khẩu mới. Box đã ghép sẽ ẩn trường mã ghép. Có tùy chọn rõ ràng cho mạng không mật khẩu.
4. Nhấn **Lưu và kết nối**. Đây là xác nhận box nhận cấu hình thử, chưa khẳng định kết nối thành công. Theo dõi trạng thái: CONNECTING, CONNECTED hoặc FAILED. AP có thể đổi kênh khi kết nối router; nếu trang mất kết nối, nối lại AP và mở lại trang để xem kết quả.

Firmware giữ profile cũ trong NVS và ghi candidate vào `wifi_pending`. Chỉ khi station đã kết nối đúng SSID trong30giây mới thay document `profile`. Nếu sai mật khẩu, không tìm được mạng hoặc ghi NVS thất bại, giữ mạng cũ và hiển thị kết quả thử lại. Nếu mất nguồn giữa lúc thử, firmware đọc candidate và thử lại khi bật; profile cũ vẫn còn. Đây là xác nhận kết nối Wi-Fi, không phải xác nhận Internet/MQTT đã hoạt động; dashboard hiển thị trạng thái server riêng.

Mật khẩu router chỉ đi browser→USB/AP→ESP32, không gửi API H2T. Cloud credentials/ownership ở NVS riêng, không thay khi đổi Wi-Fi. Mất thẻ AP thì đọc lại qua USB trong cửa sổ Setup, không reset thiết bị. Người lắp đặt cần bàn giao nút Setup và nhãn mật khẩu riêng cho mỗi box.

## Triển khai và kiểm chứng

Coolify redeploy nhánh main để chạy migration0007 và cập nhật web/API/private firmware packages. Không thêm env mới. Giữ database/secrets/volumes hiện có. Sau redeploy, nạp firmware mới đúng board để có RPC Studio và Wi-Fi trial; không xóa NVS.

Kiểm thử frontend/backend, native policy, bốn target firmware và browser với USB/AP mô phỏng được ghi trong IMPLEMENTATION_STATUS.md. Chưa HARDWARE_VERIFIED: chưa kiểm tra radio đổi kênh, NVS power-cut và timing thật trên box. Không mở van thật trong phiên phát triển.

## Nút tưới và đèn trên nút

Nút 4 chân có **hai chân tiếp điểm thường hở** và **hai chân nguồn LED riêng**. Nhấn ngắn duyệt tưới khi SEMI_AUTO đang chờ approval; firmware vẫn kiểm tra hiệu chuẩn, commissioning, cảm biến, khóa và ngân sách. Giữ khoảng 3 giây đến khi đèn chớp nhanh để cấu hình Wi-Fi; giữ nguyên tài khoản và dữ liệu. Nhấn khi đang tưới vẫn là dừng khẩn, không tự xóa khóa an toàn.

LED 12–24V cần **driver MOSFET/transistor riêng, nhận logic 3.3V active HIGH**. GPIO chỉ nối IN driver; LED+ về nguồn DC riêng 12V tham chiếu, LED− về Drain/OUT−; Source/GND về GND chung ESP32 và âm nguồn LED. Không nối 12–24V trực tiếp GPIO, không lấy nguồn LED từ board hoặc OUT van. Model/dòng LED chưa xác minh nên cần chọn driver/pull-down theo datasheet, không dùng relay cơ để chớp nhanh.

| Profile | Hai tiếp điểm nút | IN driver LED |
|---|---|---|
| C3 Super Mini | GPIO4 ↔ GND | GPIO10 |
| ESP32 WROOM-32 | GPIO27 ↔ GND | GPIO25 |
| S2 Saola-1 | GPIO17 ↔ GND | GPIO18 |
| S3 DevKitC-1 N8 | GPIO17 ↔ GND | GPIO18 |

GPIO là tên tín hiệu, không phải số thứ tự chân. Sơ đồ chức năng theo catalog tại /flash; chưa kiểm chứng điện trên board thật.

| Đèn | Ý nghĩa | OLED |
|---|---|---|
| Chớp nhanh, 4 lần/giây | Chờ cấu hình Wi-Fi | WiFi:SETUP LED:NHANH |
| Chớp chậm, 1 lần/giây | Đang thử/kết nối Wi-Fi | WiFi:CHO LED:CHAM |
| Sáng liên tục | Wi-Fi đã kết nối | WiFi:OK LED:SANG |

Sau khi lưu thành công, AP vẫn mở trong thời gian còn lại để nhận kết quả; LED đã sáng liên tục. Nếu thử thất bại, LED trở lại chớp nhanh để nhập lại; cấu hình cũ vẫn được giữ. Wi-Fi kết nối không khẳng định MQTT/server đã kết nối: MQTT được báo riêng. OLED vẫn hiện chỉ số độ ẩm sau hiệu chuẩn nếu mẫu hợp lệ/mới; lỗi hoặc dữ liệu cũ được báo rõ.

Redeploy web từ GitHub rồi nạp gói đúng board tại /flash, giữ NVS. Ngắt nguồn van/LED trước thao tác đấu hoặc nạp. Tính năng này không cần thêm biến môi trường hoặc migration.
