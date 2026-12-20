# H2T V5 — Architecture decisions

## ADR-001 — Monorepo tại workspace hiện tại
Workspace ban đầu trống. Repository đặt trực tiếp ở /Volumes/Data/tuoitudong để giữ một project root. Đã khởi tạo Git repository cục bộ trên nhánh main. Chưa có remote, commit hoặc push.

## ADR-002 — Vertical slice qua simulator trước phần cứng
Simulator có hardware_id bắt đầu SIM-, factory secret riêng và không có GPIO. Cấu hình commissioning mô phỏng chỉ áp dụng SIM-*. Real-device claim cần factory identity/proof trước khi bật. Không dùng MAC làm bí mật.

## ADR-003 — SQLAlchemy và PostgreSQL RLS
Application authorization kiểm tra membership trước scope, explicit tenant filters và composite foreign keys. Production API phải dùng non-owner role. Worker có quyền registry toàn cục để suy ra tenant từ topic đã qua device ACL. Không tin tenant_id trong payload.

## ADR-004 — Transactional command outbox
API tạo command cùng transaction với approval. Worker publish QoS 1 không retain và có retry. Command ID được deduplicate tại thiết bị. ACK và irrigation result tách khỏi publish success.

## ADR-005 — An toàn và evidence
Emergency stop đặt cloud lock tức thì nhưng phản hồi vẫn chờ device ACK. Task chỉ resolved theo số đo độ ẩm mới và hợp lệ. Không có flow sensor nên không tuyên bố xác minh trạng thái cơ học.

## ADR-006 — Trạng thái triển khai trung thực
Chỉ đánh dấu trạng thái sau lệnh build/test thực tế. Hardware và production verification được giữ riêng. Tài liệu triển khai development không phải công bố sẵn sàng thương mại.

## ADR-007 — MQTT TLS và auth watcher
CA development được sinh cục bộ với SAN mosquitto/localhost. Worker và simulator dùng TLS 8883. Password/ACL được tạo atomic từ registry, watcher gửi SIGHUP trong PID namespace broker. Trade-off gồm quyền root của sidecar và revocation session đang kết nối cần hardening thêm.

## ADR-008 — Phạm vi nghiệm thu
Vertical slice đã được kiểm thử bằng broker và PostgreSQL thật. Native safety tests và firmware build tách khỏi hardware verification. Chưa có model linh kiện, token Telegram, SMTP, domain hoặc production deployment authorization. Các workflow nâng cao còn backlog được ghi rõ, không tuyên bố hoàn tất toàn bộ master prompt.

## ADR-009 — Cổng phát triển
Cổng 3000 đang có dịch vụ khác nên website H2T dùng 3300 trên loopback. API dùng 8000. Không thay đổi hoặc dừng dịch vụ đang chiếm cổng.

## ADR-010 — Giảm số ứng dụng web trong giai đoạn đầu
Platform admin là route /platform trong cùng Next.js app, guard quyền riêng ở API. UI component dùng tại apps/web/components/ui, chưa tách packages/ui vì chưa có ứng dụng thứ hai dùng chung. API, worker, bot và firmware vẫn tách source/process. Điều này giảm build/deployment duplication trong vertical slice.

## ADR-011 — Trang nạp USB độc lập trong cùng web app
Trang /flash yêu cầu session và quyền flash được admin cấp, dùng Web Serial và esptool-js đóng gói từ npm, không tải thư viện từ CDN. Firmware được xuất bằng PlatformIO extra script với offset thật và checksum, theo release content hash. Trang từ chối chip/flash/layout không phù hợp, không erase all, và không tự khởi động lại sau khi ghi. Không dùng helper server có quyền truy cập toàn bộ USB trên máy. Trình duyệt không hỗ trợ API được hướng dẫn dùng Chrome/Edge desktop.

## ADR-012 — Quyền flash chỉ do platform admin cấp
Theo yêu cầu người dùng, mọi tài khoản mới mặc định bị từ chối flash. SUPER_ADMIN và PLATFORM_ADMIN được quản lý cấp/thu hồi, người dùng chỉ có FlashAccessGrant không được cấp tiếp cho người khác. Firmware được chuyển khỏi public sang API container. Middleware chặn trang, backend kiểm tra từng manifest/binary và authorize trước khi ghi. API role chỉ có SELECT trên grants, mutation dùng guarded platform connection. Không tự cấp quyền cho tài khoản hiện có. Các tài khoản nghiệm thu được tạo riêng.

## ADR — USB setup + AP dashboard + hardware-bound bootstrap (2026-12-17)

Domain cloud cố định https://sg.h2t.dev, TLS xác minh ISRG Root X1 và hostname. Nhanh nhất qua Web Serial /setup; dự phòng AP WPA2 riêng từng board và dashboard 192.168.4.1. Cửa sổ setup 10 phút, mở lại bằng GPIO4 giữ 3 giây, main loop chặn tưới trong cửa sổ; network task không chặn safety loop.

/firmware là studio profile lúc chạy (name/Wi-Fi/telemetry), dùng quyền flash hiện có. /setup cho khách đã đăng nhập, tạo ticket yêu cầu tenant OWNER/ADMIN. Factory registry chỉ ghi qua tài khoản require_flash, không dùng MAC như secret. Bootstrap dùng proof riêng và ticket hardware-bound, tenant do server quyết định. Transaction khóa factory/ticket/tenant; receipt credentials mã hóa cho retry trong thời hạn, không claim lại qua ticket khác hoặc reset. API role có RLS trên tickets, trusted bootstrap lookup dùng worker role được giới hạn bởi hàm kiểm tra proof/ticket, chưa thay toàn bộ kiến trúc admin DB role sẵn có.

Wi-Fi password chỉ browser → USB/AP → NVS, không API. Profile và receipt cloud mỗi loại commit một document NVS, chuyển legacy config khi cần. LittleFS chỉ format tự động khi toàn partition erased 0xFF; corruption không tự xóa. Production còn cần DNS/TLS HTTPS/MQTT và kiểm chứng board/radio/power-cut. Không public deployment hoặc thao tác hardware trong phiên này.

## ADR — Một source, bốn profile và sơ đồ trên trang nạp (2026-12-17)

Mở rộng C3 sang ESP32 DevKit/WROOM32 4MB, S2 Saola1 4MB, S3 DevKitC1 N8 8MB. Giữ thư mục source cũ để không phá tooling, dùng bốn PlatformIO environments. firmware/boards.json sinh header phần cứng trước build và cấp metadata cho sơ đồ/API; các kiểm thử so sánh allowlist frontend với catalog. Giữ chân C3 cũ, dùng ADC1GPIO34 cho ESP32 thường để hoạt động cùng Wi-Fi. S2/S3 dùng Serial qua USB–UART của board tham chiếu; C3 giữ nativeCDC.

Mỗi profile có kho binary/manifest riêng và URLs bảo vệ, authorize/audit gắn cả board_id và release_id; API C3 cũ còn tương thích. Kiểm tra chip/flash khi nối và trước ghi, checksum và bảo vệ partition/NVS giữ nguyên; không cho đổi board trong khi nối/ghi. ESP32 classic không hỗ trợ GET_SECURITY_INFO, dùng read-only eFuse masks theo esptool4.5.1, không ghi fuse và dừng nếu không đọc được security.

Sơ đồ trên /flash là chức năng (không là vị trí chân vật lý), có highlight nhóm, bảng dây, tảiSVG và in. Mạch tải N-MOSFET low-side/van12VDC chỉ là tham chiếu vì chưa có model linh kiện; giữ cảnh báo kiểm tra điện áp ADC, driver logic3.3V, diode, pull-down, nguồn/mass và ngắt12V lúc nạp. Không bịa rating hoặc số terminal module.

## ADR — Xuất bản GitHub và Compose cho Coolify (2026-12-17)

Người dùng yêu cầu push repository haileevn/h2tsmartgaden và tự deploy bằng Coolify. Cho phép commit/push phạm vi source hiện tại; không tự deploy VPS hoặc sửa DNS. Standalone docker-compose.coolify.yml không cần file.env, Coolify proxy HTTPS tới web3000 rồi Next proxy API nội bộ. Secrets tạo riêng bằng coolify_env.py và nhập environment editor; .env/.env.* thực, keys, database, node_modules, .pio và báo cáo runtime không vào Git.

MQTT TLS dùng CA private bền trong volume, leaf SAN mosquitto + sg.h2t.dev. Public CA truyền qua HTTPS bootstrap đã xác thực tới ESP32. Init script giữ CA/key cũ và gia hạn leaf gần hết hạn khi chạy lại; lịch chạy và reload broker do người vận hành cấu hình, chưa có scheduler. Cần giữ CREDENTIAL_KEY, database và CA volume khi redeploy. Mặc định MQTT bind loopback, Coolify env bật0.0.0.0 khi muốn thiết bị truy cập; không public database/API/Redis. Fresh stack được kiểm tra cục bộ riêng, không chuyển tài khoản/dữ liệu local sang production.

## ADR — Cấu hình broker nằm trong image khi chạy Coolify (2026-12-17)

Log deploy thực tế cho thấy bind mount mosquitto.production.conf từ source path trên host thất bại vì đường dẫn thành directory/không tồn tại đúng kiểu. Compose Coolify đổi service mosquitto sang build infrastructure/mosquitto/Dockerfile, COPY cấu hình vào image nền eclipse-mosquitto2.0.21. Chỉ auth/certs/data còn là named volumes, không đổi tên volume hoặc secrets. Build context broker loại certs/private keys bằng .dockerignore riêng. Không dùng SSH tạo/xóa source paths trên VPS để chữa triệu chứng.


## ADR — OAuth Google/Apple (2026-12-17)

OAuth provider mặc định tắt, bật bằng env trên Coolify. Mỗi start tạo state hash trong DB, one-use/10 phút, next path nội bộ; callback không tin redirect nhập từ browser. Google đổi code lấy userinfo và yêu cầu email_verified. Apple dùng Services ID, form_post callback, client secret JWT ký ES256 từ private key env, kiểm tra ID token bằng Apple JWKS/issuer/audience. Identity khóa theo provider+subject; không tự gộp tài khoản khác email nếu subject chưa có. Local registration yêu cầu confirm_password backend/frontend.

## ADR — Xác minh Apple at_hash (2026-12-17)

Apple ID token có thể chứa at_hash. Truyền access_token từ cùng token response vào jose.jwt.decode để xác minh ràng buộc này; không tắt verify_at_hash để né lỗi. Thiếu/sai token khi có at_hash bị từ chối trước khi tạo session. Access token chỉ dùng trong callback, không lưu/log. Private key hỗ trợ PEM nhiều dòng hoặc escaped newline; lỗi cấu hình trả thông báo503 không chứa key.

## ADR — OLED tùy chọn, không chặn safety loop

SSD1306 I²C128×64 chạy trong task riêng ưu tiên0 với Wire timeout50ms và queue snapshot POD một phần tử; main loop không thực hiện I²C. Không chia sẻ Engine, Preferences hoặc String giữa task OLED và task sở hữu chúng. Thiếu OLED/không ACK không đổi mode, không mở van, không xóa khóa. Phần hiển thị dùng Adafruit phiên bản ghim và formatter thuần C++ kiểm thử native.

Chân SDA/SCL từ catalog: C3 5/6 tránh strapping8/9 và USB18/19; ESP32 21/22; S2/S3 8/9. Không tái sử dụng chân valve/ADC/setup/BOOT. GPIO5/6 của C3 vì vậy không gắn flow/leak sensor tham chiếu tùy chọn cùng lúc. OLED hiện dữ liệu vận hành và SSID/IP AP, không hiện password/proof/token. Chỉ số ẩm tương đối và commanded valve state được ghi rõ; trạng thái stale không biến thành trạng thái hiện tại. Kiểm thử bus giả không thay nghiệm thu phần cứng.

## ADR — Studio quản trị, USB service console và Wi-Fi trial

Studio `/firmware` dùng platform role, độc lập quyền flash. Template toàn nền tảng ở bảng firmware_studio_profiles (migration0007), app role không có quyền trực tiếp. Optimistic revision ngăn ghi đè phiên khác. Schema chỉ cho label/telemetry/display; backend và firmware loại field thừa và các giá trị ngoài giới hạn. Wi-Fi và credentials không vào template.

Web kiểm tra lại quyền admin/schema/board tại prepare rồi gửi studio_configure qua USB; firmware yêu cầu cửa sổ Setup+nút vật lý. ACK saved=true là bằng chứng ghi NVS; audit prepare chỉ là ý định. Không tự phân phối template lên fleet, không điều khiển van/commissioning hoặc chuyển ownership. Người có USB+nút vật lý có thể dùng service console trực tiếp; quyền admin bảo vệ web/API, không được mô tả là cơ chế ngăn truy cập phần cứng. Tắt OLED chỉ áp dụng vận hành thường; Setup/khóa/lỗi vẫn bật hiển thị.

Wi-Fi candidate có document wifi_pending riêng, đợi station cũ mất kết nối rồi bắt đầu network mới để không nhầm trạng thái WL_CONNECTED cũ là thành công. Chỉ commit khi đúng SSID trước timeout30s, thất bại kết nối lại profile cũ. Mất nguồn giữa trial không xóa profile cũ. Cloud identity/tenant/calibration ở NVS riêng. Đây là association Wi-Fi, không khẳng định Internet/MQTT; UI phân biệt nhận cấu hình, đang thử, thành công và thất bại. AP local vẫn cần mã riêng, Host/Origin local và cửa sổ10phút.

## ADR — Nút tưới kiêm cấu hình Wi-Fi và LED 12–24V (2026-12-19)

Cặp tiếp điểm thường hở dùng GPIO setup INPUT_PULLUP về GND. Gesture debounce 40 ms, short phát khi nhả và hold một lần sau 3 giây, không phát short sau hold. Giữ lúc boot bị disarm đến khi nhả ổn định. Approval đi qua mọi Engine safety gate; hold chỉ mở Setup, giữ định danh/hiệu chuẩn/khóa. Nhấn trong pulse vẫn emergency lock như trước.

LED nút nhận 12–24V nên status_led chỉ là tín hiệu logic 3.3V active HIGH cho driver bán dẫn riêng; không dùng GPIO cấp LED, không dùng chung driver van. Dòng LED/model driver chưa được xác minh nên không ghi giá trị điện trở hay rating giả định. Tài liệu dùng nguồn 12V DC tham chiếu trong dải đã xác nhận, source/GND driver về mass chung; phải đo và đối chiếu terminal thực.

Network task xuất SetupConnectionPhase dạng atomic, không chia sẻ String wifiPhase với safety task. LED và OLED dùng cùng ConnectionIndicator: setup chờ nhập nhanh, trial chậm, accepted kết nối sáng. AP mở không đồng nghĩa đang chờ nhập, vì AP tiếp tục phục vụ kết quả trong cửa sổ 10 phút. LED timing dùng monotonic, không delay và không chờ I²C. Quyền /firmware admin và /flash admin/grant giữ nguyên.

## ADR — Bảng đấu nối đứng trước sơ đồ (2026-12-20)

Bảng nối chân trên /flash nằm trước SVG, dùng cùng BoardProfile lấy từ API/catalog, có header hàng/cột cho công cụ hỗ trợ đọc. Mobile cuộn ngang trong bảng riêng để giữ đủ nội dung ba cột và không làm tràn trang. Driver LED có dòng GND/Source riêng; nguồn ESP32 qua USB được ghi tách khỏi nguồn tải. Giữ tham chiếu LED 12V trong dải 12–24V đã xác nhận, không suy đoán terminal hay rating driver. Browser kiểm tra trên API source hiện tại và database SQLite tạm do container local còn catalog cũ; lượt này không thay nghiệm thu PostgreSQL/RLS hoặc phần cứng.

## ADR — Hiệu chuẩn đo lường qua USB và reported telemetry (2026-12-20)

USB wizard đo mốc ADC trực tiếp, không đặt mốc mặc định từ model cảm biến. RPC `calibrate_sensor` chỉ chạy khi cửa sổ Setup mở, đang giữ nút và mẫu mới hợp lệ; không có route ghi hiệu chuẩn qua AP. NVS lưu một JSON document phiên bản 1 chứa mốc và trạng thái measurement-only: DISABLED, commissioned=false, offline_auto=false. Main loop tải lại config sau atomic notification; ADC/Engine chỉ được main loop truy cập, network nhận POD snapshot qua queue không chờ. Emergency lock, budget, cloud identity và Wi-Fi không bị thay đổi. Lưu hiệu chuẩn không phải nghiệm thu van hay phần cứng.

Telemetry mới báo config thực tế và tuổi mẫu; sample invalid có moisture=null. Worker/API vẫn dùng timestamp/sequence/dedup để phân biệt lịch sử với trạng thái mới; báo online dựa telemetry mới ngay cả khi cảm biến chưa hiệu chuẩn. Mode/calibration được cập nhật từ reported telemetry; false từ firmware không được xóa platform emergency lock. Network ưu tiên publish sự kiện mới bên cạnh retry journal, không biến lịch sử offline thành bằng chứng mới. Chẩn đoán local không đưa MQTT password/CA/private credentials ra UI.

## ADR — Flash layout checksum và cài mới có xác nhận

Web Serial kiểm tra bảng phân vùng tại `0x8000` trước cập nhật để bảo vệ NVS/layout. Một board C3 thực tế trả lời chip/stub/flash size nhưng bước `ESP_READ_FLASH` chờ timeout 100 giây trước khi ghi. Guard hiện dùng `flashMd5sum` của stub trên đúng số byte của image bảng phân vùng và so với checksum image H2T hoặc vùng toàn `0xff`, tránh bulk readback; checksum không hợp lệ hoặc khác thì dừng trước khi ghi. MD5 chỉ dùng để so layout; SHA-256 của toàn gói vẫn được kiểm tra trước bước này.

Checkbox cài mới là xác nhận rõ ràng rằng layout/config cũ có thể bị ghi đè; khi chọn nó, bỏ qua guard và ghi bốn image đúng offset H2T, vẫn không dùng `eraseAll`. Không tự động fallback. UI chỉ hiển thị đang ghi sau guard, báo nguyên nhân và phân biệt lỗi trước ghi với lỗi có thể đã ghi một phần. Chưa xác minh cách này trên board thật.

## ADR — Tuổi mẫu ADC qua USB

Main loop lấy mẫu ADC mỗi giây và ghi vào queue một phần tử bằng `xQueueOverwrite`. Dispatcher status/calibration lấy snapshot mới nhất bằng callback `xQueuePeek` không chờ ngay khi xử lý yêu cầu; không tiêu thụ queue và không giữ cache cập nhật sau USB tick. Nhờ đó một lần MQTT/TLS chậm không khiến USB trả snapshot cũ trong khi ADC vẫn chạy. ADC vẫn chỉ thuộc main loop, task mạng chỉ nhận POD. Giữ giới hạn 3 giây, reject ADC ngoài 1–4094; lấy mốc raw không yêu cầu đã hiệu chuẩn. Status trả `sample_age_ms`; web phân biệt stale với ngoài dải.

## ADR — Cấu hình tưới qua USB và reported configuration

Ngưỡng và giới hạn vận hành được lưu trực tiếp trên ESP32 qua RPC `configure_watering`, trong cửa sổ Setup và khi giữ nút vật lý. Web gửi một object cấu hình đã validate, firmware validate lại hard caps, ghi atomically cùng mốc hiệu chuẩn và trả `reboot_required`; không mở van trong phiên Setup. `DISABLED` là mặc định; commissioning không xóa emergency lock. Firmware lấy ADC mỗi giây, kết thúc pulse để đóng van, chờ soak và đo lại; local monotonic safety engine giữ stale sensor, cooldown, budget, max session/cycles và reboot safe.

Telemetry gửi `irrigation_config` cùng mode/calibration/commissioning. API chỉ lưu reported config sau schema/range/mode check, giữ tenant scope, sequence/boot replay guard và dùng threshold/target đã báo cho approval/task evidence. Cloud không gửi remote config xuống hardware trong thay đổi này; cấu hình thật chỉ được ghi qua USB vật lý. Van thường đóng 12VDC và module ZX-517 vẫn cần đối chiếu terminal, diode, mass chung và kiểm tra không tải trước khi cấp nguồn.

USB save tách bằng chứng ACK lưu NVS khỏi thao tác đọc trạng thái sau đó: ACK hợp lệ chỉ xác nhận đã lưu/chờ reboot, không khẳng định cấu hình đã chạy. Có thể đọc lại status tối đa 5 lần trước khi ghi để chờ mẫu mới; không tự retry lệnh ghi, không tự reset hay mở van. RESET/EN giữ MCU không chạy, BOOT dùng cho nạp; cửa sổ cấu hình chỉ mở bằng nút Setup theo catalog.

## ADR — Reset sau khi Web Serial ghi xong (2026-12-20)

Chỉ phát xung reset sau khi `writeFlash` trả thành công và esptool-js đã đối chiếu MD5. Thả DTR/BOOT, giữ RTS/EN reset 200 ms rồi thả RTS và chờ 200 ms trước đóng cổng; theo HardReset esptool Python, tránh chuỗi vào bootloader. Lỗi reset không làm mất trạng thái ghi đã xác minh và cho phép retry reset, nhưng không tự ghi lại firmware. Reset không phải commissioning hoặc bằng chứng thiết bị đã boot.

## ADR — Điều kiện hiển thị lưu cấu hình tưới (2026-12-20)

Web luôn hiển thị khu vực và nút lưu để nêu từng blocker. Chỉ cho gửi `configure_watering` khi firmware báo hỗ trợ, Setup window mở, calibration và ADC mới hợp lệ, nguồn van đã ngắt, cùng xác nhận vật lý nếu mode khác DISABLED. RESET/EN hoặc BOOT không được giữ trong lúc USB RPC; nút Setup GPIO riêng phải được giữ khi gửi. Firmware cũ không nhận RPC nên web dẫn thẳng về `/flash` thay vì giả vờ lưu.

## ADR — Mật khẩu AP cục bộ trên OLED trong cửa sổ Setup (2026-12-20)

Người lắp đặt cần lấy mật khẩu AP khi không còn nhãn hoặc USB. Firmware bổ sung `setupPassword` vào `DisplayNetwork` chỉ từ network task, cùng `setupExpiresAt`; `displayFrame` chỉ render `MK:` nếu Setup còn hiệu lực, snapshot mạng mới và mật khẩu đủ 16 ký tự. Khi Setup đóng/hết hạn, snapshot mạng cũ hoặc safety cũ, mật khẩu không xuất hiện. Lock/fault vẫn giữ hai dòng nguyên nhân đầy đủ; SSID/MK dùng dòng 1/5 nên không che cảnh báo. Trường không nằm trong telemetry, MQTT, API cloud hoặc Studio template. Đây là credential hiển thị vật lý trong 10 phút Setup; người lắp đặt phải đóng cửa sổ sau khi cấu hình.

## ADR — Phục hồi emergency lock bằng phiếu và USB vật lý (2026-12-20)

Emergency lock không được xóa bằng cấu hình tưới, reboot hoặc reported `emergency_locked=false`. OWNER/ADMIN tạo `LOCK_RECOVERY` command hết hạn 5 phút theo tenant/hardware ID. Worker chỉ xóa retained MQTT lock bằng payload rỗng và đặt ticket `READY_USB`; payload này không chứa lệnh unlock. USB RPC yêu cầu ticket, giờ NTP, Setup window, giữ nút Setup, xác nhận ngắt nguồn van/đã rà soát lỗi, calibration và ADC mới. Main safety loop kiểm tra ticket còn hạn, Setup GPIO, mẫu ≤3 giây, van không chạy và lock hiện có; sau đó ghi NVS `DISABLED`, `commissioned=false`, recovery ID và gọi `Engine.clearLock`. `clearLock` chỉ chấp nhận config DISABLED/decommissioned/calibrated/fresh và persistence thành công.

Worker/API chỉ bỏ `Device.locked` khi telemetry mới chứng minh đúng recovery ID, `emergency_locked=false`, `mode=DISABLED`, `commissioned=false`, sensor valid, sample ≤3 giây và valve commanded OFF; server phải đánh dấu ticket USB confirmed trước. Replay, ticket sai tenant/hardware, stale/invalid sensor, generic ACK, expiry hoặc emergency-stop mới giữ khóa. Sau phục hồi phải commissioning/configure lại riêng.

Hoàn tất được tách khỏi publish: sau `USB_CONFIRMED`, worker xóa retained lock và gửi `lock_recovery_confirmed` không retain. Firmware chỉ lưu `recovery_ack` khi đang DISABLED/decommissioned/unlocked và recovery ID khớp NVS. Telemetry mới mang ACK đúng ID mới đưa phiếu sang `COMPLETED`; publish đơn thuần không đủ. Non-DISABLED USB config bị chặn khi chưa có ACK lưu trên box.

## ADR — Hiển thị công cụ theo quyền và phản hồi giao diện (2026-12-20)

Dashboard không hiển thị link USB/firmware cho phiên chưa xác thực. `/setup` đọc `can_configure_devices` từ `/auth/me`: OWNER/ADMIN tenant hoặc SUPER_ADMIN/PLATFORM_ADMIN mới render công cụ; người khác chỉ thấy card yêu cầu quyền. `/flash` vẫn dùng `require_flash` vì FlashAccessGrant là quyền được cấp riêng; `/firmware` vẫn platform-admin-only. Các thao tác dùng card/icon và Toast portal có nút đóng, aria-live, tự đóng có thể dừng khi người dùng hover/focus. Menu mobile có backdrop, nút đóng và Escape.

## ADR — USB timeout phải fail closed và dừng polling (2026-12-20)

Status polling trên Web Serial không được giữ `connection.current` sau timeout. Khi RPC status, calibration hoặc config báo timeout/mất cổng, UI đóng reader/writer, xóa status/ADC cũ, dừng timer polling và chỉ hiển thị một toast. Người dùng phải chọn lại cổng để tạo phiên mới; dữ liệu từ lần đọc trước không được dùng làm bằng chứng cho thao tác tiếp theo.

## ADR — USB service console không phụ thuộc MQTT TLS (2026-12-20)

Onboarding/Web Serial chạy task riêng với queue snapshot cấu hình broker; task MQTT là consumer duy nhất của TLS, PubSubClient và offline journal. Vì vậy DNS/TCP/TLS reconnect không khóa serial parser, status hoặc recovery. Handshake MQTT và HTTPS bootstrap có giới hạn 5 giây. Web Serial chờ 30 giây cho từng RPC, serialize polling với thao tác người dùng và vẫn xóa phiên khi timeout thật. Emergency lock không bị bypass: recovery vẫn cần ticket server, Setup GPIO đang giữ, ADC mới, van OFF, DISABLED và bằng chứng MQTT sau đó.


## ADR — Không mất khóa khi telemetry trễ sau USB recovery (2026-12-20)

Phiếu `LOCK_RECOVERY` hết hạn sau 5 phút và server không nhận false emergency report để xóa khóa. Khi local firmware đã clear lock nhưng telemetry đầu tiên mất, firmware REC2 chỉ cho gắn ticket owner-issued mới vào trạng thái `DISABLED`/decommissioned hiện hữu; không reset calibration, identity, budget hay mở van. Web yêu cầu xác nhận vật lý lần nữa và chỉ mở lưu cấu hình sau MQTT evidence `lock_recovery_ack`.
