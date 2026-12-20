# OLED SSD1306 0.96 inch

Firmware hỗ trợ module **SSD1306, I²C 4 chân, 128×64**, nguồn và logic tương thích 3.3V. Không dùng gói này cho SH1106, SPI hoặc màn hình 128×32. Màn hình 4 chân I²C 128×64 đã được chọn làm profile mục tiêu; chưa thử trên phần cứng thật.

## Đấu nối

Ngắt toàn bộ nguồn trước khi đấu. Đọc nhãn trên module, không dựa vào thứ tự chân: có bản GND/VCC và bản VCC/GND. VCC nối **3V3**, GND nối **GND** ESP32. Không cấp 5V nếu điện trở pull-up SDA/SCL của module kéo lên VCC; GPIO ESP32 dùng logic 3.3V.

| Profile trên trang nạp | SDA | SCL |
|---|---|---|
| ESP32-C3 Super Mini 4MB | GPIO5 | GPIO6 |
| ESP32 DevKit / WROOM-32 4MB | GPIO21 | GPIO22 |
| ESP32-S2 Saola-1 4MB | GPIO8 | GPIO9 |
| ESP32-S3 DevKitC-1 N8 8MB | GPIO8 | GPIO9 |

GPIO là tên tín hiệu, không phải vị trí chân trên header. Trên C3, GPIO5/6 dành cho OLED; không nối đồng thời flow sensor/leak sensor vào các chân tham chiếu tùy chọn đó. Giữ nguyên chân cảm biến, van và nút setup hiện có. Catalog `firmware/boards.json` sinh chân compile-time và sơ đồ `/flash`; build dừng nếu GPIO bị trùng.

## Nạp và sử dụng

1. Redeploy bản mới từ GitHub vào Coolify. Không cần thêm environment variable hoặc migration cho OLED.
2. Mở [sg.h2t.dev/flash](https://sg.h2t.dev/flash) bằng tài khoản admin hoặc tài khoản được cấp quyền flash. Chọn đúng board, dùng tab **OLED SSD1306** để xem sơ đồ; tải/in vẫn bao gồm toàn bộ dây.
3. Ngắt nguồn van, nạp firmware mới qua USB. Giữ tùy chọn bảo toàn NVS để giữ cấu hình Wi-Fi, định danh và dữ liệu an toàn; không xóa bộ nhớ chỉ để bật OLED.
4. Ngắt nguồn, đấu OLED, cấp USB lại. Firmware tự dò `0x3C` rồi `0x3D`, I²C 100 kHz. Không cần cài địa chỉ trên web.
5. Trong `/setup` hoặc `/firmware`, dashboard USB báo OLED đã nhận, địa chỉ và chân SDA/SCL. Không phát hiện thì kiểm tra nguồn, GND, SDA/SCL, controller và độ phân giải.

## Thông tin trên màn hình

```text
H2T SMART GARDEN
Do am: 25% (index)
WiFi:OK LED:SANG
IP:192.168.1.50
Mode:SEMI_AUTO
Van lenh:OFF
WAIT APPROVAL MQTT:OK
sg.h2t.dev
```

Chữ không dấu dùng font 5×7, tối đa 21 ký tự × 8 dòng; làm mới khoảng mỗi giây. Độ ẩm là **chỉ số tương đối sau hiệu chuẩn**, không phải VWC. Chưa hiệu chuẩn, lỗi cảm biến hoặc mẫu cũ không được hiển thị như 0% hợp lệ. `Van lenh` là lệnh điện, không xác minh đóng/mở cơ học.

Trong cửa sổ cài đặt 10 phút, màn hình hiện SSID `H2T-Setup-XXXXXX`, dòng `MK:...` chứa mật khẩu AP 16 ký tự và IP AP `192.168.4.1` (dòng hướng dẫn). Mật khẩu AP chỉ được bổ sung vào snapshot OLED cục bộ khi Setup đang mở; không đưa vào telemetry, MQTT, API cloud hoặc mẫu Studio. USB vẫn xem được mật khẩu như trước. Tên Wi-Fi ở dòng đầu, `MK:` ở dòng thứ năm; hết hạn Setup, dữ liệu mạng cũ hoặc snapshot safety cũ thì không hiển thị mật khẩu. Khóa/lỗi an toàn được ưu tiên hơn hướng dẫn setup; nguyên nhân chia hai dòng nếu dài. Dữ liệu mạng quá 10 giây hiện `?`; snapshot safety quá 2.5 giây hiện dữ liệu cũ và trạng thái lệnh van không rõ.

OLED là ngõ ra tùy chọn, không có thao tác mở van hoặc xóa khóa. Task riêng ưu tiên thấp sở hữu Wire/framebuffer; safety loop chỉ ghi snapshot vào queue một phần tử, không chờ I²C. Mỗi giao dịch I²C có timeout50ms; khi không có màn hình hoặc mất ACK, dò lại sau30giây. Địa chỉ ACK không chứng minh controller đúng là SSD1306. Hai thiết bị cùng địa chỉ hoặc bus bị chập cần sửa phần cứng.

## Build và kiểm tra

Thư viện được ghim trong `platformio.ini`: Adafruit BusIO1.17.2, GFX1.12.1 và SSD1306 2.5.13. Bốn environment dùng chung source và safety engine. Binary/manifest mới vẫn qua API kiểm tra quyền, không nằm trong web public.

BUILD_VERIFIED: bốn target PlatformIO và Next.js production build. TEST_VERIFIED: formatter cho invalid/stale/setup/lock/rollover, driver với bus giả cho absent/disconnect/retry/địa chỉ/allocation failure, kiểm thử bảng/sơ đồ bốn board và kiểm thử package/quyền hiện có. Không coi bus giả là đo timing hoặc thử USB/điện thực. Chưa HARDWARE_VERIFIED: cần kiểm tra màn hình thật, pull-up/nguồn/đường dây và tình huống SDA/SCL kẹt trong khi safety engine hoạt động trên board.

Nhãn LED/Wi-Fi dùng chung phân loại với đèn nút: `SETUP/NHANH`, `CHO/CHAM`, `OK/SANG`. OLED vẫn giữ độ ẩm trong lúc cấu hình nếu mẫu hợp lệ. Xem [nút tưới và đèn 12–24V](firmware-studio.md#nút-tưới-và-đèn-trên-nút) để đấu driver đúng GPIO.
