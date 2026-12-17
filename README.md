# H2T Smart Garden IoT V5

Nền tảng chăm sóc cây multi-tenant với mỗi chậu một ESP32. Giao diện tiếng Việt, nhiều nhà và khu vực, MQTT theo thiết bị, engine an toàn cục bộ.

Bản hiện tại chạy vertical slice bằng simulator qua PostgreSQL và Mosquitto thật. Firmware đã build cho ESP32, C3, S2 và S3 theo từng profile board. Chưa nghiệm thu phần cứng hoặc production. Trạng thái chi tiết nằm trong [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md).

## Deploy bằng Coolify

Chọn repository này, nhánh `main`, Build Pack **Docker Compose**, file **/docker-compose.coolify.yml**. Trong ô Domains của service `web`, nhập `https://sg.h2t.dev:3000` để proxy vào cổng container3000; truy cập website bằng `https://sg.h2t.dev`. Secrets nhập riêng trong Coolify; không có mật khẩu admin mặc định.

Xem [hướng dẫn Coolify](docs/coolify.md) để tạo secrets, cấu hình MQTT TLS/8883, gia hạn certificate và cấp admin sau đăng ký.

## Chạy phát triển

Cần Python 3.12, Node.js 22+, Docker Compose v2 và uv hoặc pip.

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r apps/api/requirements.lock.txt
.venv/bin/python scripts/init_env.py
.venv/bin/python scripts/generate_tls.py
docker compose up -d --build
```

Website tại http://localhost:3300. Trang nạp ESP32 qua USB riêng tại http://localhost:3300/flash, dùng Chrome/Edge desktop và yêu cầu quyền flash do admin cấp. Xem [hướng dẫn nạp USB](docs/web-flasher.md). API docs tại http://localhost:8000/docs. PostgreSQL và Redis chỉ nằm trong Docker network. MQTT TLS cổng 8883 chỉ bind loopback. CA phát triển được tạo cục bộ, không commit private keys.

Đăng ký tài khoản trên website, tạo nhà, khu vực và cây. Tab Thiết bị hỗ trợ claim simulator bằng hardware ID bắt đầu `SIM-` và factory secret trong `.env`. Credentials tải xuống một lần. Gán thiết bị vào cây, bật mô phỏng bán tự động và chạy simulator với credentials tương ứng. Tài khoản mới không có dữ liệu mẫu.

## Kiểm chứng toàn bộ luồng mô phỏng

Các lệnh này tạo tài khoản và thiết bị kiểm thử riêng trong database phát triển.

```sh
docker compose exec -T api python scripts/smoke.py prepare
docker compose exec -d api python scripts/run_simulator.py
docker compose exec -T api python scripts/smoke.py verify
docker compose exec -T api python scripts/mqtt_acl_check.py
```

Luồng kiểm chứng gồm đăng ký, tenant cá nhân, đăng nhập, nhà, khu vực, cây, claim, gán vị trí, MQTT TLS telemetry, approval, outbox, command, device ACK và kết quả tưới. Simulator không truy cập GPIO.

## Kiểm thử

```sh
PYTHONPATH=apps/api .venv/bin/pytest -q
.venv/bin/ruff check apps/api apps/worker apps/telegram-bot scripts tools tests
clang++ -std=c++17 -Wall -Wextra -Werror firmware/native-tests/safety.cpp -o /tmp/h2t-safety
/tmp/h2t-safety
cd apps/web
npm ci
npm run build
npm exec playwright test
```

Build firmware bằng PlatformIO 6.1.18 với `pio run -d firmware/h2t-smart-pot-c3`. Không chạy upload tự động. Board build sử dụng profile ESP32-C3 DevKitM-1 làm target tương thích, cần xác minh flash, GPIO và phần cứng Super Mini thực tế trước khi flash.

## Quản trị

Đăng ký tài khoản trước. Cấp SUPER_ADMIN bằng migration role với [scripts/bootstrap_admin.py](scripts/bootstrap_admin.py), không có tài khoản hay mật khẩu mặc định. Trang `/platform` quản lý tenant, plan, subscription, audit và cấp/thu hồi quyền nạp firmware theo tài khoản. Quyền nền tảng không tự cấp quyền điều khiển van của tenant khác.

SMTP và Telegram là tích hợp tùy chọn cần credentials do người vận hành cung cấp. Chưa gửi email hoặc tin Telegram thật trong nghiệm thu cục bộ. Xem [docs/telegram-bot.md](docs/telegram-bot.md) và [docs/account-management.md](docs/account-management.md).

## Tài liệu

- [Kiến trúc](docs/architecture.md), [tenant isolation](docs/saas-tenancy.md), [database](docs/database.md), [API](docs/api.md).
- [MQTT](docs/mqtt-protocol.md), [firmware](docs/firmware.md), [offline](docs/offline-operation.md), [safety](docs/safety.md).
- [BOM](docs/hardware-bom.md), [đấu dây](docs/wiring.md), [đường nước](docs/plumbing.md), [commissioning](docs/commissioning.md).
- [Đối chiếu 60 tiêu chí](docs/acceptance-matrix.md).
- [Triển khai](docs/deployment.md), [backup/restore](docs/backup-restore.md), [kiểm thử](docs/testing.md), [việc còn lại](TASKS.md).

Yêu cầu gốc được lưu nguyên văn tại [docs/MASTER_PROMPT_V5.md](docs/MASTER_PROMPT_V5.md). Mã nguồn được xuất bản lên GitHub theo yêu cầu; chưa triển khai Internet hoặc thao tác mở van thật.
