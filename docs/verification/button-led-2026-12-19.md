# Nút tưới, LED và OLED — 2026-12-19

Người dùng xác nhận nút bốn chân: hai tiếp điểm, hai chân LED 12–24V chưa đấu GPIO. Reset Wi-Fi chỉ mở cấu hình, giữ dữ liệu; short press duyệt tưới bán tự động. GPIO LED chỉ là IN logic 3.3V tới driver riêng, chưa có model/dòng để chốt linh kiện.

| Profile | Release | firmware.bin |
|---|---|---|
| h2t-smart-pot-esp32 | 78f4a828d1ff2f68 | 1128912 bytes |
| h2t-smart-pot-c3 | 26bb8f29ce0c493b | 1145232 bytes |
| h2t-smart-pot-s2 | 8914270f21c4b293 | 1057552 bytes |
| h2t-smart-pot-s3 | 292087f4f179cfd9 | 1078656 bytes |

BUILD_VERIFIED: cả bốn PlatformIO environment, Next production build và TypeScript. Source dùng chung safety engine và catalog không trùng ADC/van/nút/BOOT/OLED/LED.

TEST_VERIFIED: 81 Pytest (hai tenant, replay/expiry/quyền), 53 Vitest; Ruff. Native: 17 safety scenario; button debounce/boot-held/hold-short exclusion/rollover; LED 125ms/500ms half-period; setup→trial→accepted khi AP còn mở; OLED valid/invalid/stale moisture và lock priority; driver OLED bus giả; Wi-Fi trial/retry. Kiểm thử approval gọi cùng adapter với firmware, không bypass hiệu chuẩn/commissioning/sensor stale/lock. Chạy lại 14 test package/quyền/Studio sau bản build cuối.

SIMULATION_VERIFIED: 8 Playwright tại localhost với database SQLite riêng và ba tài khoản admin/granted/blocked; bốn board/download binary private, sơ đồ GPIO/SVG/print/mobile; Studio admin-only, JSON/profile/USB ACK; đổi mạng box đã ghép và báo thất bại giữ mạng cũ. USB và HTTP AP/radio được mô phỏng. Lượt này không xác minh Postgres RLS bằng browser; unit/security test hai tenant vẫn đã chạy. Các ảnh flash-multiboard, admin-firmware-studio, firmware-studio, box-wifi-reconnect và esp32-local-dashboard đã cập nhật.

Chưa HARDWARE_VERIFIED: không mở cổng USB thật, không flash board, không bật van, không đo LED/driver/OLED/radio/NVS power-cut. Chưa deploy VPS/Internet. Cần ngắt nguồn tải, đối chiếu GPIO/terminal/module và đo trước cấp điện; giữ NVS khi nạp.
