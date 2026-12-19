# Firmware nhiều dòng ESP32 và sơ đồ trên trang nạp

Mở `/flash`, chọn **Dòng ESP32 / board tham chiếu** trước khi kết nối USB. Một chip family không đồng nghĩa mọi board trong family có pinout/cổng USB/dung lượng flash giống nhau. Danh sách chỉ hỗ trợ các profile dưới đây; chưa hỗ trợ mọi ESP32, ESP8266, C6, H2 hoặc biến thể PSRAM.

| Profile | Chip / flash | Cảm biến AO | Driver van IN | Nút setup rời | BOOT | Cổng Serial sau nạp |
|---|---|---|---|---|---|---|
| Super Mini, build tham chiếu DevKitM-1 | ESP32-C3 / 4 MB | GPIO0 | GPIO3 | GPIO4 | GPIO9 | USB native CDC |
| DevKit / WROOM-32 | ESP32 / 4 MB | GPIO34 (ADC1 input only) | GPIO26 | GPIO27 | GPIO0 | USB–UART |
| Saola-1 | ESP32-S2 / 4 MB | GPIO1 | GPIO16 | GPIO17 | GPIO0 | USB–UART |
| DevKitC-1 N8, không dùng PSRAM | ESP32-S3 / 8 MB | GPIO1 | GPIO16 | GPIO17 | GPIO0 | USB–UART, không native OTG |

Catalog `firmware/boards.json` là nguồn chung cho build và hướng dẫn API. `configure_board.py` tạo header có pin/chip/prefix cho từng environment; cùng một source safety/onboarding build thành bốn binary thật. Web kiểm tra lại chip ID, flash size và offset theo allowlist được test đối chiếu catalog.

## Sơ đồ trực quan

Ngay trên trang `/flash`: sơ đồ khối thay theo board; nhấn Cảm biến / Van & nguồn / Nút cài đặt để làm nổi dây tương ứng. Bảng đầu dây và thứ tự lắp đặt nằm cạnh sơ đồ. **Tải sơ đồ SVG** xuất bản đầy đủ không phụ thuộc nhóm đang chọn. **In hướng dẫn** chỉ in sơ đồ/bảng/hướng dẫn của board hiện tại. Dùng số GPIO in trên board, không đếm vị trí chân trong hình (hình không phải physical pinout).

Sơ đồ nguồn tải là tham chiếu cho N-MOSFET low-side, active HIGH, logic3.3V và van12V DC. Cảm biến phải tương thích3.3V; AO phải nằm trong dải ADC theo chip/attenuation thực. Driver Source/GND nối mass chung với ESP32 và âm nguồn12V; van+ nối +12V, van− về Drain/OUT−. Diode song song van: cathode/vạch về +12V, anode về van−/Drain. Pull-down giữ vanOFF lúc boot; giá trị linh kiện theo model thực.

Chưa có model cảm biến, driver, van, diode, nguồn hoặc board thật để xác nhận dòng/áp/terminal. Không suy ra sơ đồ terminal module từ nhãn generic; kiểm tra datasheet trước cấp điện. Không cấp12V vào ESP32; khi nạp chỉ cấp USB và ngắt nguồn van. Nút setup thường hở nối GPIO setup về GND, giữ3giây; khác BOOT dùng vào download mode.

## Chặn nạp nhầm và giữ quyền

Mỗi board có manifest/binaries riêng trong kho không public. API `/api/v1/firmware/boards`, `/manifest?board_id=…`, `/boards/{board_id}/files/…` đều yêu cầu quyền flash. Đường cũ C3 giữ tương thích. Authorize kiểm tra cả board_id và release_id, audit cùng board_id. Không đổi board khi đang nối USB hoặc ghi; đóng cổng trước khi chọn profile khác. Request manifest đến muộn không thay thế gói của lựa chọn mới.

ESP32 classic không có GET_SECURITY_INFO; chỉ đọc eFuse theo esptool4.5.1 (0x3ff5a000 counter bits20..26, 0x3ff5a018 ABS_DONE bits4/5) để từ chối Secure Boot hoặc encryption đang bật. Các chip còn lại dùng GET_SECURITY_INFO. Đọc security lỗi thì dừng, không bỏ qua, không ghi eFuse. Kiểm tra chip/flash khi kết nối và ngay trước ghi; SHA-256 trước ghi và MD5 qua thiết bị sau ghi. Không eraseAll. Giữ chặn thay partition/NVS cũ như trước; S3 có layout8MB riêng.

## Build

```
PLATFORMIO_CORE_DIR=/private/tmp/h2t-platformio .venv/bin/pio run -d firmware/h2t-smart-pot-c3 -e esp32-c3-super-mini -e esp32-devkit-v1 -e esp32-s2-saola -e esp32-s3-devkitc-n8
```

Source directory cũ được giữ để tương thích công cụ; bốn environment chia sẻ source, không nhân bản logic an toàn. PlatformIO lấy đúng offsets upload: ESP32/S2 bootloader0x1000, C3/S3 bootloader0. Các gói đều có partitions0x8000, boot_app0xe000 và firmware0x10000. Xuất manifest kiểm tra image chip ID và partition thật.

Onboarding nhận các prefix ESP32-, ESP32C3-, ESP32S2-, ESP32S3- với proof riêng. Dashboard USB báo board_id/pins để trang cấu hình không gợi ý nhầm GPIO4 cho mọi board. Domain và quyền sở hữu vẫn theo sg.h2t.dev, ticket hardware-bound, không đổi ownership khi reset.

## OLED tùy chọn

SSD1306 I²C 0.96inch128×64 dùng chung source cho cả bốn profile. SDA/SCL: C3GPIO5/6, ESP32GPIO21/22, S2/S3GPIO8/9; VCC3V3 và GND chung. Sơ đồ `/flash` có tab OLED, dashboard USB báo trạng thái. Xem [hướng dẫn OLED](oled-ssd1306.md) trước khi đấu. Chưa HARDWARE_VERIFIED.

Chỉ BUILD_VERIFIED/TEST_VERIFIED/SIMULATION_VERIFIED. Chưa flash board, chưa đo ADC/driver, chưa thử radio/USB/reset thực trên bốn dòng; không có HARDWARE_VERIFIED.

## Nút tưới có LED 12–24V

Catalog có thêm `status_led`: C3 GPIO10, ESP32 GPIO25, S2/S3 GPIO18. Đây là chân IN driver bán dẫn logic 3.3V riêng; không cấp đèn trực tiếp bằng GPIO. Hai tiếp điểm nút vẫn nối setup GPIO về GND. Sơ đồ /flash có tab **LED nút 12–24V**; xem [hướng dẫn nút/driver](firmware-studio.md#nút-tưới-và-đèn-trên-nút). Chưa HARDWARE_VERIFIED.
