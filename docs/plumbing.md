# Đường nước

Nước máy đi qua van khóa tay, chống chảy ngược, lọc cặn, giảm áp, van tổng độc lập nếu trang bị, đường chính, van NC từng chậu rồi đầu nhỏ giọt. Chọn van theo áp lực và lưu lượng thực tế, kể cả minimum differential pressure nếu datasheet yêu cầu.

Mỗi chậu có ESP32 và van riêng, không cần gateway hoặc dây tín hiệu giữa chậu. Cloud concurrency limit không bảo đảm tổng lưu lượng khi mọi thiết bị offline. Nếu cần giới hạn bất kể mạng, dùng giải pháp vật lý hoặc coordinator cục bộ đã thiết kế.

Commissioning nước chỉ với nguồn có thể khóa ngay, có người giám sát và biện pháp ngắt độc lập. Không tuyên bố firmware thay thế bảo vệ thủy lực.
