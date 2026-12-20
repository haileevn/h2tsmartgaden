"use client";
import {useRef,useState} from 'react';
import {Cable,Download,Printer,Info} from 'lucide-react';
import type {BoardProfile} from '../lib/board-profiles';

type Focus='all'|'sensor'|'valve'|'button'|'oled'|'led';
export default function WiringGuide({board}:{board:BoardProfile}){
 const [focus,setFocus]=useState<Focus>('all');const svg=useRef<SVGSVGElement>(null);const p=board.pins;
 function download(){if(!svg.current)return;const clone=svg.current.cloneNode(true) as SVGSVGElement;clone.querySelectorAll('[opacity]').forEach(el=>el.setAttribute('opacity','1'));const blob=new Blob([new XMLSerializer().serializeToString(clone)],{type:'image/svg+xml;charset=utf-8'});const url=URL.createObjectURL(blob);const link=document.createElement('a');link.href=url;link.download=`h2t-wiring-${board.id}.svg`;link.click();URL.revokeObjectURL(url);}
 const opacity=(part:Focus)=>focus==='all'||focus===part?1:0.16;
 const rows=[
  ['Cảm biến · VCC','3V3','Chỉ dùng cảm biến tương thích nguồn 3.3V.'],
  ['Cảm biến · GND','GND','Chung mass với ESP32.'],
  ['Cảm biến · AO',`GPIO${p.soil_adc}`,'Ngõ analog; kiểm tra điện áp AO nằm trong dải ADC cho phép. Không dùng chân DO.'],
  ['MOSFET · IN / Gate',`GPIO${p.valve}`,'Driver nhận logic 3.3V, active HIGH. Điện trở gate/pull-down theo linh kiện thực.'],
  ['MOSFET · GND / Source','GND + âm nguồn 12V','Mass chung; kiểm tra đúng terminal của module thực tế.'],
  ['Van DC · cực +','Dương nguồn 12V','Theo van 12V DC tham chiếu; không lấy nguồn van từ board.'],
  ['Van DC · cực −','OUT− / Drain MOSFET','Mạch N-MOSFET low-side tham chiếu, không đấu van trực tiếp GPIO.'],
  ['Nút 4 chân · hai chân tiếp điểm',`GPIO${p.setup_button} ↔ GND`,'Dùng cặp tiếp điểm thường hở; tách hoàn toàn khỏi hai chân nguồn đèn. Nhấn ngắn duyệt tưới SEMI_AUTO, giữ 3 giây mở cấu hình.'],
  ['LED nút · IN driver riêng',`GPIO${p.status_led}`,'Điều khiển MOSFET/transistor active HIGH logic 3.3V. Đèn 12–24V không nối trực tiếp vào GPIO.'],
  ['Driver LED · GND / Source','GND + âm nguồn LED','Mass chung; kiểm tra đúng terminal của driver LED riêng.'],
  ['LED nút · cực +','Dương nguồn 12V DC','12V nằm trong dải 12–24V đã xác nhận. Không lấy nguồn đèn từ ESP32 hoặc đầu ra van.'],
  ['LED nút · cực −','Drain / OUT− của driver LED','Source về GND chung. Chọn driver/pull-down theo dòng LED thực; không dùng chung MOSFET van.'],
  ['OLED SSD1306 · VCC','3V3','Module I²C 4 chân, 128×64, tương thích nguồn/logic 3.3V. Không cấp 5V khi pull-up SDA/SCL lên VCC.'],
  ['OLED SSD1306 · GND','GND','Chung mass với ESP32; kiểm tra nhãn vì thứ tự chân khác nhau giữa các module.'],
  ['OLED SSD1306 · SDA',`GPIO${p.oled_sda}`,'Dữ liệu I²C; không dùng chung chân cảm biến/van/nút.'],
  ['OLED SSD1306 · SCL',`GPIO${p.oled_scl}`,'Clock I²C 100 kHz. Firmware tự dò 0x3C rồi 0x3D; không cần màn hình để vận hành.'],
  ['ESP32 · cấp nguồn','Cổng USB','Không nối nguồn tải 12–24V vào GPIO, 3V3 hoặc 5V của ESP32.'],
 ];
 return <section className="wiring-guide" aria-labelledby="wiring-title"><div className="wiring-heading"><div><p className="flash-eyebrow">ĐẤU NỐI NGAY TẠI ĐÂY</p><h2 id="wiring-title"><Cable size={23}/> Sơ đồ kết nối · {board.chip}</h2><p>Đúng chân theo gói <strong>{board.name}</strong>. Ký hiệu là số GPIO, không phải thứ tự chân trên hàng header.</p></div><div className="wiring-actions"><button onClick={download}><Download size={15}/> Tải sơ đồ SVG</button><button onClick={()=>window.print()}><Printer size={15}/> In hướng dẫn</button></div></div>
 <div className="wiring-tabs" aria-label="Làm nổi đường nối">{([['all','Toàn bộ'],['sensor','Cảm biến'],['valve','Van & nguồn'],['button','Nút tưới / Wi-Fi'],['oled','OLED SSD1306'],['led','LED nút 12–24V']] as [Focus,string][]).map(([key,label])=><button key={key} aria-pressed={focus===key} onClick={()=>setFocus(key)}>{label}</button>)}</div>
 <div className="wiring-table-wrap wiring-quick-table"><table><caption>Bảng kết nối chân linh kiện · {board.name}</caption><thead><tr><th scope="col">Đầu linh kiện</th><th scope="col">Nối đến</th><th scope="col">Ghi nhớ</th></tr></thead><tbody>{rows.map(([part,pin,hint])=><tr key={part}><th scope="row">{part}</th><td><code>{pin}</code></td><td>{hint}</td></tr>)}</tbody></table></div>
 <div className="wiring-diagram"><svg ref={svg} xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1120" role="img" aria-label={`Sơ đồ ${board.chip}: cảm biến GPIO${p.soil_adc}, MOSFET GPIO${p.valve}, nút cài đặt GPIO${p.setup_button}, OLED SDA GPIO${p.oled_sda}, SCL GPIO${p.oled_scl}, LED driver GPIO${p.status_led}`}><title>{`H2T · ${board.name}`}</title><desc>Sơ đồ chức năng, không mô tả vị trí chân vật lý. Driver N-MOSFET low-side cho van DC tham chiếu. OLED SSD1306 I²C 128×64 tùy chọn. Ngắt nguồn van khi nạp.</desc>
 <rect width="1000" height="1120" rx="18" fill="#f5f7f2"/>
 <g fontFamily="Arial,sans-serif" fontSize="16" fill="#294735">
 <text x="26" y="30" fontSize="13" letterSpacing="1">H2T · {board.name} · sg.h2t.dev</text>
 <rect x="345" y="75" width="280" height="315" rx="22" fill="#244c39"/>
 <rect x="425" y="88" width="120" height="19" rx="5" fill="#bed0b4"/><text x="485" y="132" textAnchor="middle" fill="#e4eedb">USB · nạp &amp; cấp nguồn</text>
 <text x="485" y="171" textAnchor="middle" fill="white" fontSize="24">{board.chip}</text>
 <text x="365" y="207" fill="#e4eedb">3V3</text><text x="365" y="252" fill="#e4eedb">GND</text><text x="365" y="297" fill="#e4eedb">GPIO{p.soil_adc}</text><text x="605" y="220" textAnchor="end" fill="#e4eedb">GPIO{p.valve}</text><text x="605" y="265" textAnchor="end" fill="#e4eedb">GND</text><text x="485" y="361" textAnchor="middle" fill="#e4eedb">GPIO{p.setup_button} · GND</text>
 <g opacity={opacity('sensor')}><rect x="25" y="150" width="225" height="170" rx="16" fill="white" stroke="#cbd8c4"/><text x="45" y="179" fontSize="18">Cảm biến độ ẩm</text><text x="45" y="207">VCC · 3.3V phù hợp</text><text x="45" y="252">GND</text><text x="45" y="297">AO · analog</text><path d="M250 202 H345" fill="none" stroke="#b36e34" strokeWidth="4"/><path d="M250 247 H345" fill="none" stroke="#66706a" strokeWidth="4"/><path d="M250 292 H345" fill="none" stroke="#477da0" strokeWidth="4"/><text x="265" y="282" fill="#477da0" fontSize="13">ADC</text></g>
 <g opacity={opacity('valve')}><rect x="735" y="160" width="240" height="150" rx="16" fill="white" stroke="#cbd8c4"/><text x="755" y="191" fontSize="18">MOSFET driver</text><text x="755" y="220">IN · logic 3.3V</text><text x="755" y="265">GND / Source</text><text x="755" y="293" fontSize="13">Active HIGH · pull-down</text><path d="M625 215 H735" fill="none" stroke="#4b824d" strokeWidth="4"/><path d="M625 260 H735" fill="none" stroke="#66706a" strokeWidth="4"/>
 <path d="M790 310 V330 H655 V486 H760" fill="none" stroke="#4b824d" strokeWidth="3"/><text x="790" y="325" fontSize="12">D / OUT−</text><path d="M695 260 V557 H916 M906 562 H926 M909 567 H923 M913 572 H919" fill="none" stroke="#66706a" strokeWidth="2"/><text x="929" y="562" fontSize="12">12V−</text><rect x="680" y="347" width="295" height="205" rx="16" fill="#fffaf0" stroke="#dfcba5"/><text x="699" y="376" fontSize="17">Mạch tải · nguồn riêng 12V</text><text x="699" y="412">+12V</text><path d="M755 407 H835 V425" stroke="#b36e34" strokeWidth="3" fill="none"/><rect x="793" y="425" width="88" height="40" rx="8" fill="white" stroke="#b36e34"/><text x="837" y="451" textAnchor="middle">Van DC</text><path d="M837 465 V486 H760" stroke="#4b824d" strokeWidth="3" fill="none"/><text x="699" y="509" fontSize="14">Van − về Drain / OUT−</text><text x="699" y="532" fontSize="14">Source về GND / âm nguồn 12V</text><path d="M835 407 H928 V435 M918 435 H938 M928 435 V440 M928 462 V486 H837" fill="none" stroke="#9c7a43" strokeWidth="2"/><path d="M918 462 H938 L928 440 Z" fill="white" stroke="#9c7a43" strokeWidth="2"/><text x="940" y="435" fontSize="11">K</text><text x="940" y="477" fontSize="11">A</text></g>
 <g opacity={opacity('button')}><rect x="353" y="450" width="264" height="100" rx="16" fill="white" stroke="#cbd8c4"/><text x="485" y="479" textAnchor="middle" fontSize="18">Nút tưới / Wi-Fi</text><text x="485" y="507" textAnchor="middle">GPIO{p.setup_button} ↔ GND</text><text x="485" y="532" textAnchor="middle" fontSize="13">Nhấn ngắn tưới · giữ 3s cài Wi-Fi</text><path d="M460 390 V450" stroke="#8a6ba5" strokeWidth="4"/><path d="M510 390 V450" stroke="#66706a" strokeWidth="4"/></g>
 <text x="27" y="370" fontSize="14">BOOT: GPIO{p.boot}</text><text x="27" y="395" fontSize="14">Nút BOOT khác nút cài đặt.</text><text x="27" y="455" fontSize="14">Diode bảo vệ song song cuộn van:</text><text x="27" y="479" fontSize="14">cathode (vạch) về +12V,</text><text x="27" y="503" fontSize="14">anode về đầu van − / Drain.</text><text x="27" y="574" fontSize="13" fill="#8b6a3c">Sơ đồ tham chiếu; xác minh model cảm biến, driver, van và nguồn trước khi cấp điện.</text>
 <g opacity={opacity('oled')}><rect x="25" y="605" width="950" height="200" rx="16" fill="#eef3fa" stroke="#ccd8e7"/><text x="45" y="635" fontSize="18">OLED 0.96″ · SSD1306 · I²C · 128×64 (tùy chọn)</text>
 <rect x="45" y="652" width="245" height="134" rx="10" fill="#183246"/><text x="65" y="678" fill="white">VCC</text><text x="65" y="707" fill="white">GND</text><text x="65" y="736" fill="white">SDA</text><text x="65" y="765" fill="white">SCL</text><text x="145" y="700" fill="#9fd3f2" fontSize="13">H2T SMART</text><text x="145" y="724" fill="#9fd3f2" fontSize="13">GARDEN</text>
 <path d="M290 673 H680" stroke="#b36e34" strokeWidth="3"/><path d="M290 702 H680" stroke="#66706a" strokeWidth="3"/><path d="M290 731 H680" stroke="#477da0" strokeWidth="3"/><path d="M290 760 H680" stroke="#8a6ba5" strokeWidth="3"/>
 <rect x="680" y="652" width="270" height="134" rx="10" fill="#244c39"/><text x="700" y="678" fill="white">3V3 · cùng ESP32</text><text x="700" y="707" fill="white">GND</text><text x="700" y="736" fill="white">GPIO{p.oled_sda} · SDA</text><text x="700" y="765" fill="white">GPIO{p.oled_scl} · SCL</text>
 <text x="340" y="663" fontSize="12">100 kHz · 0x3C / 0x3D · logic 3.3V</text></g>
 <g opacity={opacity('led')}><rect x="25" y="830" width="950" height="265" rx="16" fill="#fff7e9" stroke="#dfcba5"/>
 <text x="45" y="861" fontSize="18">Đèn nút 12–24V · hai chân nguồn riêng với hai tiếp điểm nút</text>
 <rect x="45" y="890" width="225" height="115" rx="12" fill="#244c39"/><text x="65" y="922" fill="white">ESP32 · GPIO{p.status_led}</text><text x="65" y="963" fill="white">GND chung</text>
 <path d="M270 917 H370" stroke="#b36e34" strokeWidth="3"/><path d="M270 958 H370" stroke="#66706a" strokeWidth="3"/>
 <rect x="370" y="890" width="280" height="115" rx="12" fill="white" stroke="#dfcba5"/><text x="390" y="922">IN · logic 3.3V</text><text x="390" y="963">GND / Source · âm nguồn</text><text x="390" y="991" fontSize="13">Driver LED riêng · active HIGH</text>
 <path d="M650 917 H710 V990 H780" stroke="#b36e34" strokeWidth="3" fill="none"/><text x="660" y="907" fontSize="12">Drain / OUT−</text>
 <rect x="780" y="945" width="170" height="62" rx="10" fill="white" stroke="#dfcba5"/><text x="795" y="971">LED nút · LED+</text><text x="795" y="995">LED−</text>
 <path d="M950 967 H965 V910 H950" stroke="#b36e34" strokeWidth="3" fill="none"/><text x="790" y="893" fontSize="13">+12V DC nguồn riêng</text>
 <text x="45" y="1035" fontSize="14">Chớp nhanh: cài Wi-Fi · Chớp chậm: kết nối · Sáng liên tục: Wi-Fi đã kết nối</text>
 <text x="45" y="1062" fontSize="13">Không nối đèn 12–24V trực tiếp GPIO. Driver/pull-down chọn theo dòng đèn thực tế.</text>
 <text x="45" y="1083" fontSize="13">Sơ đồ chức năng; kiểm tra LED+/LED−, tiếp điểm NO và terminal driver trước khi đấu.</text></g>
 </g></svg></div>
 <div className="wiring-bottom">
 <aside className="wiring-checklist"><h3>Thứ tự thực hiện</h3><ol><li>Ngắt nguồn van 12V. Chọn đúng board và kiểm tra GPIO trên mạch.</li><li>Nạp chỉ bằng USB. Nếu chưa nhận: giữ BOOT, nhấn/thả RESET (EN), thả BOOT rồi chọn lại cổng.</li><li>Khởi động lại, đóng cổng nạp và mở trang cấu hình Wi-Fi.</li><li>Đấu cảm biến, OLED, nút rời, MOSFET và mass chung theo bảng khi đã ngắt nguồn.</li><li>Đo kiểm nguồn, tín hiệu ADC, diode/pull-down; hiệu chuẩn và commissioning trước khi cấp nguồn van.</li></ol><p><strong>BOOT GPIO{p.boot} · Cài đặt GPIO{p.setup_button}</strong></p><p>OLED hiển thị chỉ số ẩm, Wi-Fi/MQTT, IP và lệnh van. Khi cài đặt, màn hình hiện SSID và IP cục bộ; mật khẩu lấy qua USB. Nhấn ngắn duyệt tưới khi đang chờ trong SEMI_AUTO; nhấn khi đang tưới là dừng khẩn và giữ khóa an toàn. Giữ 3 giây mở cấu hình, giữ nguyên dữ liệu. LED chớp nhanh khi chờ cấu hình, chớp chậm khi kết nối, sáng liên tục khi Wi-Fi đã kết nối; MQTT được báo riêng. C3 dành GPIO5/6 cho OLED, không gắn thêm flow/leak sensor vào hai chân này.</p><p>{board.usb_hint}</p><a href={board.reference_url} target="_blank" rel="noreferrer">Pinout chính thức của board tham chiếu</a></aside></div>
 <div className="wiring-note"><Info size={20}/><div><strong>Phần cứng tham chiếu, chưa đo trên board thật</strong><p>{board.note} Sơ đồ mạch tải áp dụng N-MOSFET low-side với van DC. Chưa có model linh kiện để chốt giá trị điện trở, diode, dòng nguồn hoặc terminal module. Đèn nút đã xác nhận nhận 12–24V, phải dùng driver riêng. Không nối 12–24V vào GPIO/3V3/5V của ESP32. Nếu module đã có diode/pull-down, đối chiếu sơ đồ nhà sản xuất.</p></div></div>
 </section>;
}
