# Triển khai

Compose mặc định là phát triển, bind web 3300, API 8000 và MQTT 1883/8883 vào 127.0.0.1. PostgreSQL và Redis không publish port. API/web non-root. MQTT credential sync chạy root trong PID namespace broker để cập nhật ACL và gửi SIGHUP, đây là trade-off cần xem xét khi harden production.

Khởi tạo `.env` bằng scripts/init_env.py và development TLS bằng scripts/generate_tls.py rồi `docker compose up -d --build`. Migration là one-shot service trước API. Không dùng `down -v` khi có dữ liệu cần giữ.

Production overlay tại docker-compose.production.yml thêm Caddy, secure cookie, tắt simulator claim và chỉ MQTT TLS. Cần H2T_DOMAIN, domain/cert thực tế, firewall, secrets rotation, health monitoring và backup schedule trước public deployment. Overlay vẫn bind loopback để chưa tự public dịch vụ.

Chưa triển khai Internet. CA localhost chỉ dùng development, không tuyên bố HTTPS production đã được nghiệm thu. Không mua dịch vụ bắt buộc.


## sg.h2t.dev và onboarding

H2T_DOMAIN mặc định `sg.h2t.dev`. Caddy chỉ dùng Let’s Encrypt; firmware tin ISRG Root X1 và kiểm tra hostname HTTPS. NTP phải thành công trước HTTPS/MQTT. Đổi CA HTTPS sang nhà cung cấp khác cần cập nhật trust anchor trong firmware.

Các biến `DEVICE_MQTT_HOST=sg.h2t.dev`, `DEVICE_MQTT_PORT=8883`, `DEVICE_MQTT_CA=/certs/ca.crt` là endpoint dành cho ESP32; độc lập `MQTT_HOST=mosquitto` của worker nội bộ. CA trả cho ESP32 phải xác minh được chứng chỉ broker thực có SAN sg.h2t.dev; CA phát triển hiện chỉ dùng mô phỏng trong Docker. Chưa có chứng chỉ broker production hoặc quy trình renewal tự động.

Trước sử dụng board thật qua Internet cần DNS trỏ sg.h2t.dev về máy triển khai, HTTPS443/API/Web, MQTT TLS8883 có certificate phù hợp, firewall/routing và secrets production. Overlay vẫn bind loopback; chưa thay DNS, chưa public port và chưa triển khai Internet trong phiên này.

Kiểm thử bootstrap/MQTT cục bộ: chạy `python /app/scripts/provisioning_smoke.py` trong container API sau khi có tệp `/tmp/h2t-flash-e2e.json` fixture riêng. Chỉ tạo thiết bị giả và tài khoản thử, không flash.

## Coolify

Dùng [docker-compose.coolify.yml](../docker-compose.coolify.yml) standalone và [hướng dẫn Coolify](coolify.md). Coolify cấp HTTPS cho web:3000, API qua cùng domain. Stack tạo MQTT private CA riêng bền qua redeploy; không dùng cert localhost hoặc Caddy overlay phát triển. Chuẩn bị biến theo .env.coolify.example và lịch gia hạn broker certificate.
