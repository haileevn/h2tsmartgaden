# Nguồn điện

Nguồn van là DC 12V, ESP32 nhận nguồn qua buck tới ngõ vào board đã xác minh. Sensor dùng nguồn theo datasheet tương thích ADC. Không dùng chân 3.3V để cấp van.

Tính adapter và buck sau khi có dòng coil, peak Wi-Fi, tổn hao MOSFET, chiều dài dây và nhiệt môi trường. Chưa có các số liệu này nên chưa chốt công suất adapter, fuse, dây hoặc heatsink. Kiểm tra sụt áp khi van đóng/mở và khi Wi-Fi reconnect, reverse polarity và khả năng bảo vệ nguồn.
