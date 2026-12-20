# Hiệu chuẩn độ ẩm

Chỉ số phần trăm là chỉ số tương đối theo hai mốc ADC, không phải độ ẩm thể tích đã được chứng nhận. Ghi dry_adc và wet_adc từ sensor thật ở cùng nguồn và môi trường sử dụng. Xác nhận chiều biến thiên trước khi tính `100 * (raw-dry)/(wet-dry)`.

Đo nhiều mẫu, chờ ổn định, xem noise, warm-up, lỗi dây và dải điện áp. Firmware kiểm tra mốc khác nhau, dữ liệu hữu hạn và dải 0–100. Điều kiện stuck/noise nâng cao chưa được nghiệm thu.

Serial provisioning yêu cầu giữ nút vật lý. Mở `/setup`, cắm USB, giữ Setup 3 giây, xem ADC thô rồi lấy hai mốc khô/ướt bằng nút **Lấy mốc khô** và **Lấy mốc ướt**. Giữ Setup khi bấm **Lưu hiệu chuẩn vào ESP32**. Firmware kiểm tra mẫu ADC mới, dải 1–4094 và khoảng cách tối thiểu 100; lưu lỗi sẽ bị từ chối.

Wizard luôn lưu `mode=DISABLED`, `commissioned=false` và không mở van. Sau khi lưu, OLED hiển thị phần trăm tương đối khi cảm biến hợp lệ; dashboard chỉ nhận `VALID` khi MQTT chuyển telemetry thành công. Không gửi dry/wet ADC lên API hoặc cloud; chúng đi trực tiếp qua USB tới ESP32. Muốn bật tưới cần commissioning riêng sau khi đã kiểm tra số đo.
