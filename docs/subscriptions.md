# Gói dịch vụ

Plan có quota thiết bị, nhà, thành viên, số ngày retention, giá VND tùy chọn và feature metadata. FREE được seed với 30 thiết bị, 5 nhà, 5 thành viên. Không có giá bán được hardcode. `/platform` cho người có platform role tạo/cập nhật plan và cấp subscription thủ công với lý do.

Thêm nhà và claim thiết bị giữ khóa tenant row trong transaction để quota không bị vượt khi cạnh tranh. Nhận lời mời kiểm tra quota thành viên. Subscription hết hạn chặn thêm tài nguyên cloud, giữ dữ liệu, chế độ và cơ chế tưới cục bộ. Remote emergency stop vẫn có thể được tạo.

Retention metadata hiện chưa có job xóa/aggregation theo plan. Billing provider, hóa đơn, coupon và thanh toán thật chưa triển khai. Giá trong plan chỉ là thông tin do quản trị nhập.
