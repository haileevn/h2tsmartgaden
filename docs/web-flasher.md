# Trang nạp firmware qua USB

Mở http://localhost:3300/flash bằng Chrome hoặc Edge trên máy tính. Trang yêu cầu đăng nhập. Chỉ SUPER_ADMIN/PLATFORM_ADMIN hoặc tài khoản được admin cấp quyền flash mới truy cập được. Quyền OWNER/ADMIN của tenant không tự cho phép flash. Web Serial thao tác trực tiếp với cổng USB trên máy đang mở trình duyệt. Không gửi dữ liệu USB hoặc credentials lên server.

## Admin cấp và thu hồi

Admin nền tảng mở /platform, tìm mục Quyền nạp firmware theo tài khoản, tìm email/tên rồi nhấn Cấp quyền hoặc Thu hồi. Mặc định tài khoản mới không có quyền. Cấp/thu hồi được ghi audit, không thay platform role hoặc membership của người nhận.

Người chưa đăng nhập được đưa về trang đăng nhập, sau đăng nhập quay lại /flash. Người đã đăng nhập nhưng chưa được cấp quyền nhận HTTP 403. Link flash chỉ hiển thị trong menu của tài khoản có quyền. Manifest và binary cũng kiểm tra quyền phía server, không thể lấy qua đường public cũ.

Trang kiểm tra lại quyền trước kết nối, định kỳ khi chờ và ngay trước ghi. Thu hồi chặn lần nạp và lần tải tiếp theo. Phiên đã bắt đầu ghi được hoàn tất để tránh firmware hỏng giữa chừng. File đã được người dùng tải về máy trước khi thu hồi không thể thu hồi từ xa.

## Các bước nạp

1. Ngắt nguồn 12V của van, giữ board cấp nguồn USB bằng cáp có truyền dữ liệu.
2. Nhấn Chọn cổng USB, chọn ESP32-C3 trong hộp thoại trình duyệt.
3. Trang xác minh chip ESP32-C3, flash đúng 4MB và trạng thái Secure Boot/Flash Encryption. Thiết bị có các chế độ bảo vệ này sẽ bị chặn vì gói hiện tại là development không ký/mã hóa.
4. Kiểm tra model board phù hợp profile và xác nhận hai mục trên trang.
5. Nhấn Nạp H2T Firmware. Trang tải đủ bốn tệp, kiểm tra SHA-256 và địa chỉ trước khi ghi.
6. Trang đọc bảng phân vùng hiện tại. Mặc định chỉ tiếp tục khi bảng đang trống hoặc khớp hoàn toàn profile H2T. Với board đang chạy firmware khác, có thể chọn thêm xác nhận Cài mới nếu bảng phân vùng khác. Lựa chọn này có thể làm dữ liệu/cấu hình của layout cũ không còn dùng được hoặc bị ghi đè, cần sao lưu trước. Không có thao tác erase toàn bộ chip.
7. Giữ nguyên USB trong lúc nạp. esptool-js đối chiếu MD5 từng ảnh với dữ liệu trên flash. Chỉ khi mọi tệp hợp lệ mới hiển thị hoàn tất.
8. Trang tự gửi tín hiệu khởi động lại và đóng cổng USB sau khi xác minh. Thả BOOT và RESET/EN. Nếu gửi reset lỗi, thử nút Khởi động lại ESP32; nếu board vẫn chưa chạy, nhấn rồi thả RESET/EN một lần. Nạp firmware không tự xác nhận commissioning.

Khi cài mới, firmware mặc định DISABLED. Nếu NVS đã có cấu hình, chế độ tưới cũ vẫn được giữ. Kiểm tra cấu hình trước khi cấp lại nguồn van.

## Gói firmware

`firmware/releases/h2t-smart-pot-c3/manifest.json` mô tả gói hiện tại. Binaries nằm trong thư mục release theo hash nội dung.

| Tệp | Offset ESP32-C3 |
|---|---|
| bootloader.bin | 0x00000 |
| partitions.bin | 0x08000 |
| boot_app0.bin | 0x0e000 |
| firmware.bin | 0x10000 |

Không erase all. Các sector NVS 0x9000–0xe000 và LittleFS không nằm trong gói ghi. Dữ liệu OTA selection được khởi tạo lại bằng boot_app0.bin. Việc giữ dữ liệu chỉ được bảo đảm trong phạm vi layout đã kiểm tra tương thích.

PlatformIO extra script đọc FLASH_EXTRA_IMAGES và ESP32_APP_OFFSET thật. Sau mỗi build, script xuất gói mới. Có thể xuất lại bằng `pio run -d firmware/h2t-smart-pot-c3 -t web-package`. Không cần chạy upload để tạo gói. Manifest và tất cả tệp được đóng gói vào API container, không nằm trong public của web. API phục vụ qua /api/v1/firmware/manifest và /api/v1/firmware/files/{release_id}/{name}, kiểm tra session/quyền ở mỗi request và trả private, no-store.

SHA-256 kiểm tra tính toàn vẹn tải xuống, MD5 đối chiếu byte được ghi với thiết bị. Đây chưa phải signed OTA hoặc chứng thực nguồn phát hành bằng chữ ký.

## Trình duyệt và lỗi thường gặp

- Chrome/Edge desktop có Web Serial trên localhost hoặc HTTPS. Trình duyệt nhúng, Safari/Firefox hoặc mobile có thể không cung cấp API. Khi thiếu, trang hiển thị hướng dẫn và khóa chọn cổng.
- Cáp chỉ sạc không xuất hiện cổng. Thử cáp dữ liệu/cổng USB khác.
- Đóng Serial Monitor, Arduino IDE hoặc ứng dụng khác đang giữ cổng.
- Nếu board không tự vào bootloader, giữ BOOT, nhấn/thả RESET rồi thả BOOT. Đối chiếu đúng board, không tự nối GPIO chưa xác minh.
- Hủy chọn cổng không ghi dữ liệu. Rút USB/lỗi ghi không báo thành công. Kết nối lại và nạp lại toàn bộ gói.
- Nhật ký có thể tải về để chẩn đoán, có thể chứa MAC thiết bị. Không có password Wi-Fi/MQTT được đưa vào gói firmware.

## Phạm vi nghiệm thu

Build Next.js và firmware, unit tests package/checksum/flow và browser E2E được chạy riêng. Tests USB dùng adapter mô phỏng trong test runner, production dùng esptool-js thật. Không có board thật được mở cổng hoặc nạp trong phiên này, vì vậy chưa HARDWARE_VERIFIED.

## Nhiều dòng ESP32

Trang nạp hiện có bộ chọn bốn board C3/ESP32/S2/S3, sơ đồ SVG tương tác và bảng nối chân ngay trên trang. Xem [multiboard-firmware.md](multiboard-firmware.md) để đối chiếu flash size, pin map, cổng USB và các giới hạn phần cứng. C3 mặc định giữ API cũ; các gói khác qua endpoint bảo vệ riêng theo board. Không đổi board khi đang nối USB hoặc ghi.

## Tự khởi động lại sau khi nạp

Sau khi bốn tệp đã được SHA-256/MD5 xác minh, trang tự gửi xung reset qua USB rồi đóng cổng. Trang thả DTR/BOOT, tạo xung RTS/EN 200 ms rồi thả RTS; không dùng chuỗi reset để vào bootloader. Không giữ BOOT hoặc RESET/EN trong bước này. Nếu xung bị lỗi, kết quả ghi vẫn được giữ là đã xác minh, nút **Khởi động lại ESP32** cho phép thử lại mà không ghi firmware lần nữa. Chưa xác nhận phần cứng đã chạy cho đến khi OLED/USB báo lại.

## Khi OLED hiển thị `LOCKED: PERSISTED_LOCK`

Khóa an toàn được lưu qua reboot để van không tự chạy lại. Không đổi mode để bỏ khóa. Trên `/setup`, cập nhật trạng thái USB rồi mở Setup bằng nút GPIO theo board. OWNER/ADMIN phải ngắt nguồn van, kiểm tra nguyên nhân, tích hai xác nhận phục hồi và bấm **Gỡ khóa an toàn qua USB** trong khi giữ nút Setup. Firmware chỉ đưa box về `DISABLED`, không mở van và không tự bật lại tưới. Server chỉ xác nhận sau telemetry MQTT mới khớp phiếu phục hồi; nếu MQTT chưa tới, giao diện giữ trạng thái chờ và không cho lưu mode tưới. Sau khi xác nhận, lưu cấu hình tưới lại từ đầu.
