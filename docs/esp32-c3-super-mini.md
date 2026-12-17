# ESP32-C3 Super Mini

Build firmware dùng PlatformIO target esp32-c3-devkitm-1 với SoC ESP32-C3. Target này hỗ trợ kiểm tra toolchain, không xác nhận pinout/flash của mọi Super Mini trên thị trường.

HardwareProfile chứa mapping tham khảo từ yêu cầu gốc, ADC GPIO0, valve GPIO3, button GPIO4. Trước wiring phải đối chiếu sơ đồ board thật, boot straps, ADC input voltage, USB/serial, regulator và flash partition. Không đưa 5V/12V vào GPIO.

Kết quả build và memory size nằm trong docs/testing.md. Thiết bị thật chưa được kết nối hoặc flash.
