# Vị trí thiết bị

House có timezone mặc định Asia/Ho_Chi_Minh. Zone có house_id. Plant tham chiếu cùng tenant và đúng cặp house/zone qua composite constraint. Device gán plant_id và suy ra vị trí từ cây. Device chưa gán vẫn xuất hiện trong dashboard và `/devices/unassigned`.

DeviceLocation ghi actor, thời điểm và plant_id sau mỗi lần gán. Irrigation command giữ assignment snapshot. Tên vị trí chi tiết, ảnh và replacement workflow còn cần bổ sung.
