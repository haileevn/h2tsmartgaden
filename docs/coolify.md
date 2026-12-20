# Deploy H2T lên Coolify

Repository: https://github.com/haileevn/h2tsmartgaden. Nhánh `main`. Build Pack **Docker Compose**, Compose Location **/docker-compose.coolify.yml**, Base Directory **/**. Đây là file standalone; không ghép docker-compose.production.yml và không chạy Caddy trong stack Coolify.

## 1. Domain và biến môi trường

DNS A/AAAA của `sg.h2t.dev` trỏ về VPS Coolify (chỉ đặt AAAA khi IPv6 hoạt động). Nếu dùng Cloudflare, đặt DNS-only cho hostname dùng MQTT; proxy HTTP của Cloudflare không chuyển tiếp MQTT TCP8883 thông thường.

Tạo bộ secrets riêng cho production trên máy tin cậy:

```sh
python3 -m venv .venv
.venv/bin/pip install -r apps/api/requirements.lock.txt
.venv/bin/python scripts/coolify_env.py --output .env.coolify
```

Tệp `.env.coolify` được tạo mới với quyền0600, không ghi đè, đã gitignore. Sao chép **nội dung tệp** vào **Environment Variables** của resource Coolify. Không dùng `.env` phát triển hoặc mật khẩu tài khoản test. Có thể tự tạo secrets theo `.env.coolify.example`; DB passwords dùng64ký tự hex để an toàn khi nội suy URL. `CREDENTIAL_KEY` là Fernet key hợp lệ. Giữ secrets ổn định khi redeploy, đặc biệt CREDENTIAL_KEY vì nó mã hóa MQTT credentials trong database. Không hiển thị secrets ở build log hoặc commit.

Các biến bắt buộc: `POSTGRES_PASSWORD`, `APP_DB_PASSWORD`, `WORKER_DB_PASSWORD`, `CREDENTIAL_KEY`, `MQTT_WORKER_PASSWORD`. Domain mặc định sg.h2t.dev. `MQTT_BIND_ADDRESS=0.0.0.0` để ESP32 truy cập broker trên VPS; file Compose mặc định loopback nếu chưa đặt biến. Không cần tạo `.env` trong checkout của Coolify; file Compose nhận biến từ Coolify.

## 2. Chọn dịch vụ public và deploy

Trong ô **Domains** của service **web**, nhập chính xác **https://sg.h2t.dev:3000**. Hậu tố :3000 là cổng container để proxy Coolify định tuyến; địa chỉ người dùng mở vẫn là **https://sg.h2t.dev** qua HTTPS443. Coolify proxy cấp HTTPS bằng Let’s Encrypt. API đi qua `/api/*` trên cùng domain nhờ Next.js; **không gán domain hoặc public port riêng cho API**, PostgreSQL hay Redis. Cổng8000/5432/6379 chỉ nội bộ.

Chỉ broker publish **TCP8883** khi MQTT_BIND_ADDRESS=0.0.0.0. Mở8883/TCP trong firewall VPS; giữ1883 đóng. Coolify xử lý80/443 cho web/ACME. Tránh dùng một VPS có broker khác đang chiếm8883. Hệ thống build nhiều image; nên có tối thiểu4GBRAM, dung lượng cho PostgreSQL/backups và khoảng trống build Docker.

Nhấn Deploy. `migrate`, `mqtt-tls-init`, `mqtt-auth` là tác vụ one-shot; Exited(0) sau hoàn tất là bình thường. PostgreSQL/Redis/api/web/broker/worker/auth-sync tiếp tục chạy. Migrations tạo database roles và RLS; không chạy bằng database đã có dữ liệu H2T không tương thích. Không xóa volumes khi sửa cấu hình.

## 3. MQTT TLS cho ESP32

Nếu ESP32 đã hiện Wi-Fi/IP nhưng web vẫn `Offline`, kiểm tra kết nối MQTT riêng:

1. Giữ `MQTT_BIND_ADDRESS=0.0.0.0` trong Environment Variables của resource, rồi rebuild/redeploy đúng Compose khi người vận hành thực hiện.
2. Firewall VPS/router phía trước VPS phải cho TCP **8883** tới broker; proxy HTTPS 443 của Coolify không thay thế đường này. Nếu dùng Cloudflare, hostname `sg.h2t.dev` phục vụ MQTT TCP thường cần DNS-only.
3. Đảm bảo `mosquitto`, `worker`, `mqtt-auth-sync` hoạt động và `mqtt-tls-init`/`mqtt-auth` hoàn tất. Không tạo lại CA, keys hoặc xóa volumes để chữa lỗi kết nối.
4. Trên `/setup` cắm USB, xem host/port broker, `Đồng bộ giờ` và `Mã MQTT`. Mã 4/5 cần kiểm tra credentials/auth-sync; -2/-4 có thể liên quan TCP/DNS/TLS. Không gửi password/token hoặc tắt xác minh TLS.

Ghép tài khoản bằng HTTPS thành công chỉ xác nhận ownership. Chỉ telemetry mới nhận qua MQTT mới cập nhật Online/độ ẩm. Hiệu chuẩn qua USB vẫn dùng được khi broker chưa kết nối.

Stack tự tạo **CA MQTT riêng** trong persistent volume `mqtt-certs`. Chứng chỉ broker có SAN **mosquitto** (worker nội bộ) và **sg.h2t.dev** (ESP32), không dùng certificate localhost phát triển. CA public trả cho ESP32 qua HTTPS bootstrap đã xác thực; thiết bị kiểm tra TLS/hostname broker bằng CA này. Không cần bỏ xác minh TLS hoặc sửa firmware.

CA private key chỉ nằm trong volume,0600; không được trả qua API hoặc đưa GitHub. Leaf certificate90ngày; tác vụ init tự gia hạn khi chạy lại và còn dưới30ngày, giữ nguyên CA để thiết bị cũ tiếp tục tin. **Cần lên lịch chạy lại ít nhất hàng tuần**: chạy service mqtt-tls-init (hoặc trong terminal của nó, quyềnroot: `python /app/scripts/init_mqtt_tls.py`) rồi restart service mosquitto và tạo lại mqtt-auth-sync để gắn PID namespace của broker mới. Trên CLI server dùng cùng project/biến của resource:

```sh
docker compose -f docker-compose.coolify.yml run --rm mqtt-tls-init
docker compose -f docker-compose.coolify.yml restart mosquitto
docker compose -f docker-compose.coolify.yml up -d --no-deps --force-recreate mqtt-auth-sync
```

Không chạy lệnh này ngoài context/variables/volumes đúng resource Coolify. Chưa có dịch vụ scheduler gia hạn tự động trong stack; đây là thao tác cần cấu hình vận hành. Đặt cảnh báo hết hạn. CA10năm; việc đổi CA cần quy trình cập nhật trust anchor thiết bị. Không xóa `mqtt-certs` khi redeploy.

## 4. Tạo admin trên database production

Mở https://sg.h2t.dev, đăng ký tài khoản của bạn. Trong terminal service **api** ở Coolify:

```sh
DATABASE_URL="$MIGRATION_DATABASE_URL" python /app/scripts/bootstrap_admin.py
```

Nhập email vừa đăng ký. Script cấpSUPER_ADMIN, không tạo mật khẩu mặc định. Đăng nhập bằng mật khẩu bạn đã đặt, vào `/platform` để cấp quyền flash cho tài khoản cần sử dụng. Tài khoản thử trên máy phát triển không được chuyển lên VPS.

Sau đó `/flash` có bốn gói ESP32/C3/S2/S3 và sơ đồ, `/firmware` thiết kế profile, `/setup` cấu hình Wi-Fi/ticket. Chỉ flash theo profile board thật đã xác minh, giữ van12V ngắt. HTTPS và MQTT8883 phải truy cập được trước khi ESP32 tự đăng ký về cloud.

Gói firmware có hỗ trợ OLED SSD1306 I²C128×64 tùy chọn: redeploy để cập nhật binary và sơ đồ `/flash`, sau đó nạp lại đúng board để bật hiển thị. Không thêm env/migration cho OLED. Xem [đấu nối và sử dụng OLED](oled-ssd1306.md).

## 5. Kiểm tra và dữ liệu bền vững

- `https://sg.h2t.dev/api/v1/tenants` trả401 khi chưa đăng nhập; đăng nhập/tạo tenant dùng HTTPS cookie Secure. API health chỉ kiểm tra từ service nội bộ `/health`.
- Kiểm tra logs migrate/api/worker/mosquitto khi thiếu telemetry; không in env hoặc mật khẩu vào log công khai.
- Sao lưu PostgreSQL, CREDENTIAL_KEY và volume mqtt-certs (gồm CA key) bằng backup mã hóa, hạn chế quyền truy cập. Xem [backup-restore.md](backup-restore.md).
- Đổi DB passwords trên Coolify không tự rotate PostgreSQL roles đã tồn tại. Muốn rotate cần cập nhật role và biến đồng bộ, có backup trước.

Đã kiểm tra Compose/build/mô phỏng cục bộ; chưa truy cập Coolify của bạn, chưa deploy VPS hoặc sửa DNS. Hệ thống còn backlog tại [IMPLEMENTATION_STATUS.md](../IMPLEMENTATION_STATUS.md), chưa có tuyên bố production/hardware đã nghiệm thu toàn bộ.


## Lỗi migrate exit1 và thiếu MIGRATION_DATABASE_URL / WORKER_DATABASE_URL

Nếu log báo hai biến này chưa được đặt, mạng có hậu tố `_internal` và không tạo service `mqtt-tls-init`, Coolify đang dùng nội dung Compose phát triển. Riêng đường dẫn `-f docker-compose.yml` trong log chưa đủ kết luận vì Coolify có thể ghi lại tên file sau xử lý; các service/network/biến ở trên mới phân biệt stack.

Trong cấu hình resource Coolify, đặt **Docker Compose Location / Compose File Location** thành **/docker-compose.coolify.yml**, Base Directory **/**, branch **main**. Save, nạp lại nội dung Compose từ Git nếu giao diện có nút Load/Reload Compose File, rồi Redeploy. Nếu resource bật chế độ sửa Compose trực tiếp, cần bỏ nội dung phát triển đã lưu hoặc thay bằng nội dung docker-compose.coolify.yml mới nhất. Trước deploy kiểm tra thấy service **mqtt-tls-init** và network **h2t**.

Giữ nguyên các mật khẩu/keys đã dùng để PostgreSQL khởi tạo; không xóa volume và không tạo lại secrets chỉ để sửa lỗi này. Các biến cần nhập vẫn là POSTGRES_PASSWORD, APP_DB_PASSWORD, WORKER_DB_PASSWORD, CREDENTIAL_KEY, MQTT_WORKER_PASSWORD cùng H2T_DOMAIN/MQTT_BIND_ADDRESS. Stack Coolify tự tạo database URLs; không cần tự thêm MIGRATION_DATABASE_URL hoặc WORKER_DATABASE_URL.

Nếu đã chọn đúng stack mà migrate vẫn lỗi, mở **Logs của service migrate** và lấy phần traceback cuối (không gửi mật khẩu, toàn bộ env hoặc database URL). Log deploy tổng chỉ cho biết exit1, chưa chứa nguyên nhân SQL/Python cụ thể. Không đổi database password khi chưa xác minh lỗi authentication trong service log.


## Lỗi mount mosquitto.production.conf: not a directory

Coolify có thể build source trong container artifacts rồi chạy dịch vụ trên Docker host, nơi đường dẫn file cấu hình không tồn tại đúng kiểu. Từ bản sửa này, service mosquitto build image bằng infrastructure/mosquitto/Dockerfile; mosquitto.production.conf đã được COPY vào image, không bind mount file từ host. Chứng chỉ, tài khoản/ACL và dữ liệu broker vẫn dùng các named volumes cũ.

Để cập nhật: lấy commit main mới nhất, Save/Reload Compose File nếu Coolify đang giữ nội dung Compose cũ, xác nhận service mosquitto có build.context ./infrastructure/mosquitto và không còn volume ./infrastructure/.../mosquitto.production.conf, rồi Redeploy có rebuild image. Giữ nguyên Environment Variables và volumes. Không cần SSH tạo/xóa file trên VPS, không xóa PostgreSQL hoặc mqtt-certs.


## Trang Coolify trả 503 Service Unavailable

1. Trong Domains của resource Compose, chọn đúng service **web** và nhập **https://sg.h2t.dev:3000**. Không gán domain này cho api, migrate hoặc mosquitto. Save rồi Redeploy để proxy labels được tạo lại. WEB_ORIGIN và H2T_DOMAIN vẫn là https://sg.h2t.dev và sg.h2t.dev, không thêm :3000 vào hai biến đó.
2. Kiểm tra web và api có trạng thái Running/Healthy. Trong terminal web có thể chạy `node -e "fetch('http://127.0.0.1:3000/').then(r=>console.log(r.status)).catch(console.error)"`; kết quả200 cho biết ứng dụng có trả lời trong container. Không tắt healthcheck để giấu lỗi.
3. Kiểm tra DNS A/AAAA trỏ đúng máy chủ Coolify đang chứa resource này; không giữ AAAA cũ nếu VPS không có IPv6 phù hợp. Nhận trang503 của Coolify chỉ xác nhận đã đến một proxy Coolify, không chứng minh DNS đã trỏ đúng VPS.
4. Nếu bật chế độ Compose deployment as-is/raw, Coolify không tự thêm đủ proxy labels/networking; dùng chế độ Compose do Coolify quản lý theo hướng dẫn này. Không cần tự public port3000 hoặc8000 để sửa lỗi proxy.
5. Nếu vẫn503, lấy trạng thái + logs riêng của service web/api và giá trị ô Domains (không gửi env/secrets). Có thể cần kiểm tra proxy/network trên máy Coolify; chưa thể kết luận từ trang503 chung.

Tài liệu chính thức: https://coolify.io/docs/knowledge-base/docker/compose (Domains, Compose networking). Trong ô Domains cú pháp :3000 chọn upstream container port; đây không phải yêu cầu mở cổng3000 trên firewall.

## Đăng nhập Google và Apple

OAuth mặc định **tắt**. Khi chưa cấu hình provider, hai nút chỉ hiển thị giao diện; callback trả lỗi an toàn. Mật khẩu local khi đăng ký yêu cầu nhập lại và backend kiểm tra hai giá trị giống nhau.

### Google

1. Mở Google Cloud Console → APIs & Services → OAuth consent screen. Chọn External, điền tên app H2T Smart Garden và email hỗ trợ.
2. Tạo OAuth Client ID loại **Web application**.
3. Thêm Authorized JavaScript origin: `https://sg.h2t.dev`.
4. Thêm Authorized redirect URI chính xác: `https://sg.h2t.dev/api/v1/auth/oauth/google/callback`.
5. Đặt trong Coolify (Buildtime + Runtime):

```dotenv
OAUTH_GOOGLE_ENABLED=true
OAUTH_GOOGLE_CLIENT_ID=...
OAUTH_GOOGLE_CLIENT_SECRET=...
OAUTH_GOOGLE_REDIRECT_URI=https://sg.h2t.dev/api/v1/auth/oauth/google/callback
```

Không đưa client secret vào GitHub. Nếu consent screen còn Testing, thêm email test users; khi production verification cần hoàn tất yêu cầu Google.

### Apple

1. Mở Apple Developer → Certificates, Identifiers & Profiles → Identifiers → tạo **Services ID** (ví dụ `dev.h2t.sg.web`).
2. Bật Sign in with Apple, Configure domain `sg.h2t.dev` và Return URL chính xác: `https://sg.h2t.dev/api/v1/auth/oauth/apple/callback`.
3. Tạo Sign in with Apple Key, tải `.p8` một lần, ghi lại Team ID, Key ID và Services ID. Không tải `.p8` vào GitHub.
4. Đặt biến Coolify (private key giữ nguyên dấu xuống dòng hoặc dùng `\\n`):

```dotenv
OAUTH_APPLE_ENABLED=true
OAUTH_APPLE_CLIENT_ID=dev.h2t.sg.web
OAUTH_APPLE_REDIRECT_URI=https://sg.h2t.dev/api/v1/auth/oauth/apple/callback
OAUTH_APPLE_TEAM_ID=...
OAUTH_APPLE_KEY_ID=...
OAUTH_APPLE_PRIVATE_KEY=-----BEGIN PRIVATE KEY-----\\n...\\n-----END PRIVATE KEY-----
```

Apple gửi callback bằng `form_post`; domain phải HTTPS và Return URL phải khớp tuyệt đối. Apple chỉ trả email/name đầy đủ lần đầu; hệ thống lưu subject Apple và dùng subject cho các lần sau. Không tự gộp tài khoản theo email nếu provider không xác thực email.

Sau khi nhập biến: Save → Redeploy → kiểm tra nút Google/Apple. Tắt provider bằng `OAUTH_*_ENABLED=false` trước khi đổi credentials. Giữ `CREDENTIAL_KEY` và database volumes.

Apple **Server-to-Server Notification Endpoint** nhập:

```text
https://sg.h2t.dev/api/v1/auth/oauth/apple/notifications
```

Endpoint nhận `signedPayload`, xác minh chữ ký bằng Apple JWKS và chỉ đánh dấu tài khoản Apple `DELETION_PENDING` khi nhận `CONSENT_REVOKED` hoặc `ACCOUNT_DELETE`. Không nhập URL callback đăng nhập ở ô này; callback đăng nhập vẫn là `/api/v1/auth/oauth/apple/callback`. TLS của `sg.h2t.dev` phải hợp lệ, tối thiểu TLS1.2.

Nếu Apple trả `Internal Server Error`, xem log service `api` ngay sau lần thử. Bản mới trả lỗi có nghĩa cho lỗi cấu hình private key/token exchange và chọn đúng `kid` trong Apple JWKS. Kiểm tra:

Nếu log có `No access_token provided to compare against at_hash claim.`, redeploy bản chứa sửa Apple at_hash (sau commit `2e26436`). Backend phải truyền access_token từ Apple token response vào bước xác minh ID token. Không cần đổi credentials vì lỗi này. Sau deploy, bắt đầu lại từ nút Apple trên trang đăng nhập; callback/code cũ không dùng lại.

- `OAUTH_APPLE_CLIENT_ID` là Services ID, khớp Return URL.
- `OAUTH_APPLE_TEAM_ID` là Team ID, không phải Key ID.
- `OAUTH_APPLE_KEY_ID` là Key ID của `.p8`.
- `OAUTH_APPLE_PRIVATE_KEY` có đầy đủ `BEGIN PRIVATE KEY`/`END PRIVATE KEY`; nếu nhập một dòng, dùng `\\n`.
- `OAUTH_APPLE_ENABLED=true`, rồi Redeploy service `api` để nhận biến mới.

Không gửi private key vào log/chat. Nếu callback trả `502` sau bản mới, gửi tên lỗi/traceback cuối đã che secrets.

## Firmware Studio quản trị và Wi-Fi box

Redeploy bản có migration `0007`. Migration tạo bảng mẫu firmware toàn nền tảng; không đổi dữ liệu tenant hoặc credentials Wi-Fi. `PLATFORM_DATABASE_URL` cần role quản trị đã cấu hình (stack Coolify dùng worker role), app role không có quyền trực tiếp bảng này. Không cần thêm biến môi trường.

Trang https://sg.h2t.dev/firmware chỉ SUPER_ADMIN/PLATFORM_ADMIN mở được; cấp quyền flash không cấp quyền Studio. Nạp gói firmware mới đúng board một lần tại /flash, rồi có thể đọc/lưu profile runtime và chỉnh OLED qua Studio mà không nạp binary lại. Lưu mẫu trên server và lưu vào box là hai thao tác riêng.

Khách đổi Wi-Fi tại /setup hoặc AP cục bộ 192.168.4.1; xem [hướng dẫn Studio/Wi-Fi](firmware-studio.md). Không cần đăng nhập cloud khi dùng AP để đổi mạng cho box đã có chủ.
