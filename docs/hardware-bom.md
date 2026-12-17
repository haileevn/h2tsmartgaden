# BOM tham khảo

| Hạng mục | Số lượng mỗi chậu | Điều kiện cần xác nhận |
|---|---|---|
| ESP32-C3 Super Mini | 1 | Board revision, pinout, flash, regulator |
| Cảm biến độ ẩm điện dung analog | 1 | Model chống nước, nguồn 3.3V, dải output |
| Van solenoid NC 12V DC | 1 | Áp lực, lưu lượng, dòng khởi động/giữ, duty cycle |
| MOSFET driver | 1 | Rds(on) tại 3.3V, dòng tải, nhiệt, flyback |
| Buck 12V xuống 5V | 1 | Dòng tải và transient Wi-Fi |
| Adapter 12V | 1 | Tổng dòng, margin, cách điện phù hợp |
| Fuse, gate pull-down, bảo vệ cực | Theo thiết kế | Giá trị sau electrical review |
| Hộp và đầu nối chống nước | Theo vị trí | Cấp bảo vệ thực tế, condensation, strain relief |
| Ống, lọc, giảm áp, chống chảy ngược | Theo nhà | Áp lực nguồn và yêu cầu cấp nước địa phương |

Model linh kiện chưa được cung cấp. Không có tuyên bố thông số van, sensor accuracy, ADC voltage range hoặc PCB production-ready. Carrier PCB là phase tùy chọn chưa thực hiện.
