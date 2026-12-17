# Kiến trúc H2T V5

Mỗi chậu sử dụng ESP32-C3 độc lập. API quản lý tài khoản, tenant, nhà, cây, ownership và approval. MQTT worker nhận telemetry qua ACL của broker, suy ra tenant từ device registry rồi ghi transaction. Outbox command được tạo trong cùng transaction với approval.

```mermaid
flowchart LR
 User[Website Next.js / PWA] --> API[FastAPI]
 API --> DB[(PostgreSQL + RLS)]
 API --> Redis[(Redis rate limits)]
 Worker[MQTT worker] <--> DB
 Worker <--> MQTT[Mosquitto TLS + device ACL]
 MQTT <--> ESP[ESP32-C3 từng chậu]
 MQTT <--> SIM[Simulator không GPIO]
 ESP --> Local[Local safety engine]
 Local --> Valve[Commanded valve output]
 Bot[Telegram tùy chọn] --> Domain[Shared authorization / workflows]
 Domain --> DB
```

API dùng `h2t_app` không có BYPASSRLS. Worker dùng trusted role `h2t_worker` có BYPASSRLS để đọc registry xuyên tenant. Migration dùng role sở hữu schema riêng. Platform admin có route guard, truy cập database được cấp riêng. Không có route platform mở van khách hàng.

Trạng thái hiện tại tập trung vertical slice đã kiểm chứng. Dịch vụ Telegram, SMTP và production reverse proxy cần cấu hình vận hành. Chi tiết giới hạn tại IMPLEMENTATION_STATUS.md.
