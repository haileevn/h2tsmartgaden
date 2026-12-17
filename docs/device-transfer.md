# Chuyển và thay thiết bị

Gán thiết bị vào cây trong cùng tenant bằng `/devices/{id}/assign`, backend xác minh plant ownership, ghi DeviceLocation và audit. Không cho đổi vị trí khi có lệnh đang hoạt động hoặc commanded valve open. Device UUID không đổi.

Chuyển quyền sở hữu giữa tenant và thay thiết bị giữ lịch sử cây chưa được bật. Cần ownership epoch và snapshot để lịch sử cũ vẫn nằm ở tenant cũ, lock ACK hoặc thao tác vật lý, rotate/revoke credentials, cách ly journal cũ và commissioning lại. Không dùng factory reset làm bằng chứng chuyển quyền.

API hiện trả 404 cho tài nguyên tenant khác. Không có thao tác chuyển ngầm hoặc auto-claim thiết bị đã có chủ.
