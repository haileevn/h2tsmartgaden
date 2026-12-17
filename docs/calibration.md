# Hiệu chuẩn độ ẩm

Chỉ số phần trăm là chỉ số tương đối theo hai mốc ADC, không phải độ ẩm thể tích đã được chứng nhận. Ghi dry_adc và wet_adc từ sensor thật ở cùng nguồn và môi trường sử dụng. Xác nhận chiều biến thiên trước khi tính `100 * (raw-dry)/(wet-dry)`.

Đo nhiều mẫu, chờ ổn định, xem noise, warm-up, lỗi dây và dải điện áp. Firmware kiểm tra mốc khác nhau, dữ liệu hữu hạn và dải 0–100. Điều kiện stuck/noise nâng cao chưa được nghiệm thu.

Serial provisioning yêu cầu giữ nút vật lý. Không tự đặt calibrated=true cho hardware bằng endpoint mô phỏng. Wizard calibration website và reported calibration version vẫn nằm trong backlog.
