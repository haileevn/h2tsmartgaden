"use client";
import {FormEvent, useEffect, useRef, useState} from "react";
import Link from "next/link";
import {ArrowLeft, Cpu, Wifi, Usb, ShieldCheck, RefreshCw, Settings2} from "lucide-react";
import {SetupDevice, type DeviceStatus} from "../lib/setup-device";
import {Toast, type ToastTone} from "./ui/toast";
import "../app/setup/setup.css";

type Tenant={id:string;name:string};
async function api(path:string,body?:unknown,tenant?:string){
 const response=await fetch('/api/v1'+path,{method:body===undefined?'GET':'POST',cache:'no-store',headers:{'Content-Type':'application/json',...(tenant?{'X-Tenant-ID':tenant}:{})},...(body===undefined?{}:{body:JSON.stringify(body)})});
 const data=await response.json();if(!response.ok)throw new Error(typeof data.detail==='string'?data.detail:'Không xử lý được yêu cầu');return data;
}
export default function DeviceSetup({studio=false}:{studio?:boolean}){
 const connection=useRef<SetupDevice|null>(null),busyRef=useRef(false);
 const [status,setStatus]=useState<DeviceStatus|null>(null),[tenants,setTenants]=useState<Tenant[]>([]),[tenant,setTenant]=useState(''),[allowed,setAllowed]=useState(false),[auth,setAuth]=useState(false),[supported,setSupported]=useState(false),[busy,setBusy]=useState(false),[networks,setNetworks]=useState<{ssid:string;rssi:number}[]>([]),[ticket,setTicket]=useState(''),[expires,setExpires]=useState(0),[seconds,setSeconds]=useState(Date.now()),[toast,setToast]=useState<{message:string;tone:ToastTone}|null>(null);
 const [manualHardware,setManualHardware]=useState(''),[ssid,setSsid]=useState(''),[password,setPassword]=useState(''),[label,setLabel]=useState('H2T Smart Pot'),[interval,setIntervalValue]=useState(60),[showKey,setShowKey]=useState(false);
 useEffect(()=>{
  setSupported(Boolean(window.isSecureContext&&navigator.serial));
  api('/tenants').then((data:Tenant[])=>{setTenants(data);setTenant(data[0]?.id||'');setAuth(true);}).catch(e=>setToast({message:e.message,tone:"error"}));
  api('/firmware/access').then(()=>setAllowed(true)).catch(()=>{});
  const timer=setInterval(()=>setSeconds(Date.now()),1000);
  const poll=setInterval(()=>{if(connection.current&&!busyRef.current)connection.current.request<DeviceStatus>('status').then(setStatus).catch(e=>setToast({message:e.message,tone:"error"}));},3000);
  return()=>{clearInterval(timer);clearInterval(poll);void connection.current?.close().catch(()=>{});};
 },[]);
 async function work(fn:()=>Promise<void>){busyRef.current=true;setBusy(true);setToast(null);try{await fn();}catch(e){setToast({message:(e as Error).message,tone:"error"});}finally{busyRef.current=false;setBusy(false);}}
 async function choose(){
  // Invoke the chooser synchronously within the click gesture.
  const chooser=navigator.serial.requestPort();
  await work(async()=>{const port=await chooser;await connection.current?.close();connection.current=null;setStatus(null);const device=new SetupDevice(port);await device.open();connection.current=device;const data=await device.request<DeviceStatus>('status');setStatus(data);setSsid(data.ssid||'');setLabel(data.label);setIntervalValue(data.telemetry_seconds);setTicket('');setExpires(0);setToast({message:'Đã kết nối firmware. Wi-Fi và mật khẩu chỉ được gửi trực tiếp đến ESP32.',tone:"success"});});
 }
 async function register(){await work(async()=>{const proof=await connection.current!.request('factory_identity');await api('/firmware/factory-register',{hardware_id:proof.hardware_id,factory_secret:proof.factory_secret});setToast({message:'Đã đăng ký định danh. Có thể tạo mã ghép vào khu vườn.',tone:"success"});});}
 async function pairing(){await work(async()=>{const data=await api('/provisioning/tickets',{hardware_id:status?.hardware_id||manualHardware},tenant);setTicket(data.pairing_token);setExpires(Date.now()+data.expires_in*1000);setToast({message:'Mã ghép đã ràng buộc thiết bị và không gian đang chọn. Lưu cấu hình trước khi mã hết hạn.',tone:"success"});});}
 async function scan(){await work(async()=>{const data=await connection.current!.request<{pending?:boolean;networks?:{ssid:string;rssi:number}[]}>('scan');if(data.pending)setToast({message:'Đang quét Wi-Fi. Nhấn Tìm Wi-Fi lại sau vài giây.',tone:"info"});else {setNetworks(data.networks||[]);setToast({message:'Chọn mạng Wi-Fi 2.4 GHz trong danh sách.',tone:"info"});}});}
 async function save(event:FormEvent){event.preventDefault();await work(async()=>{
  if(!status?.paired&&(!ticket||Date.now()>=expires))throw new Error('Tạo mã ghép còn hiệu lực trước khi lưu.');
  await connection.current!.request('configure',{ssid,wifi_pass:password,label,telemetry_seconds:interval,pairing_token:status?.paired?'':ticket});setPassword('');setTicket('');setExpires(0);setToast({message:'Đã lưu trên ESP32. Thiết bị đang kết nối Wi-Fi và tự đăng ký server; theo dõi trạng thái bên phải.',tone:"success"});setStatus(await connection.current!.request<DeviceStatus>('status'));
 });}
 return <main className="setup-shell"><header className="setup-top"><Link className="setup-back" href="/"><ArrowLeft size={17}/> Khu vườn</Link><div className="setup-brand">H2T <span>SMART GARDEN</span></div><nav className="setup-nav" aria-label="Công cụ thiết bị"><Link className={!studio?"active":""} href="/setup"><Wifi size={15}/> Cài Wi-Fi</Link><Link className={studio?"active":""} href="/firmware"><Settings2 size={15}/> Firmware Studio</Link><Link href="/flash"><Usb size={15}/> Nạp firmware</Link></nav></header>
 <div className="setup-heading"><p className="setup-eyebrow">{studio?'FIRMWARE STUDIO':'KẾT NỐI THIẾT BỊ'}</p><h1>{studio?'Cấu hình riêng cho từng chậu.':'Từ USB đến khu vườn.'}</h1><p>{studio?'Thiết kế profile vận hành, lưu trực tiếp vào bộ nhớ ESP32 và giữ nguyên qua các lần cập nhật firmware.':'Cắm ESP32, chọn Wi-Fi, ghép tài khoản. Thiết bị tự gửi dữ liệu về sg.h2t.dev.'}</p></div>
 <Toast message={toast?.message} tone={toast?.tone} onClose={()=>setToast(null)}/>{!auth&&<p className="setup-message">Cần <Link href={'/?next='+encodeURIComponent(studio?'/firmware':'/setup')}>đăng nhập</Link> để ghép thiết bị.</p>}

 <div className="setup-grid"><div>
 <section className="setup-card"><h2><Usb size={22}/> 1. Kết nối ESP32</h2><p>Dùng Chrome hoặc Edge trên máy tính. Board cần firmware H2T có dashboard Wi-Fi.</p><button onClick={choose} disabled={!supported||!auth||busy}>Chọn cổng USB</button>{status&&<button className="secondary" disabled={busy} onClick={()=>work(async()=>{await connection.current?.close();connection.current=null;setStatus(null);setTicket('');setExpires(0);})}>Đóng cổng</button>}
 {!supported&&<p>Trình duyệt chưa hỗ trợ Web Serial. Dùng Chrome/Edge hoặc Wi-Fi cục bộ của ESP32.</p>}
 <small>Thiết bị chưa ghép mở cài đặt 10 phút khi bật nguồn. Để mở lại, giữ nút cài đặt trên GPIO theo profile trên trang nạp (thiết bị đang nối: {status?.setup_pin??"chưa xác định"}) trong 3 giây. Nút BOOT có thể khác chân này.</small></section>
 <section className="setup-card"><h2><ShieldCheck size={22}/> 2. Ghép vào tài khoản</h2><label>Không gian quản lý<select value={tenant} disabled={busy} onChange={e=>{setTenant(e.target.value);setTicket('');setExpires(0);}}>{tenants.map(t=><option value={t.id} key={t.id}>{t.name}</option>)}</select></label>
 {allowed&&<><button className="secondary" disabled={!status||busy||!status.setup_active||status.paired} onClick={register}>Đăng ký định danh lần đầu</button><small>Chỉ admin hoặc tài khoản được cấp quyền flash thực hiện bước chuẩn bị này.</small></>}
 {!status&&<label>Mã phần cứng (từ nhãn hoặc dashboard ESP32)<input placeholder="ESP32C3-AABBCCDDEEFF / ESP32-…" value={manualHardware} maxLength={20} onChange={e=>{setManualHardware(e.target.value.toUpperCase());setTicket('');setExpires(0);}}/></label>}
 <button disabled={(!status&&!/^ESP32(?:C3|S2|S3)?-[0-9A-F]{12}$/.test(manualHardware))||!tenant||busy||status?.paired} onClick={pairing}>{status?.paired?'Thiết bị đã ghép':'Tạo mã ghép thiết bị'}</button>
 {ticket&&<label>Mã ghép · còn {Math.max(0,Math.ceil((expires-seconds)/1000))} giây<input readOnly value={ticket} aria-label="Mã ghép thiết bị"/><small>Dùng mã này trên dashboard ESP32 nếu cấu hình bằng Wi-Fi.</small></label>}
 <small>Chỉ chủ sở hữu hoặc quản lý không gian được ghép. Đổi Wi-Fi không đổi chủ sở hữu thiết bị.</small></section>
 <section className="setup-card"><h2><Settings2 size={22}/> 3. Thiết kế profile & Wi-Fi</h2><form onSubmit={save}><label>Tên thiết bị<input value={label} onChange={e=>setLabel(e.target.value)} required maxLength={40}/></label><div className="setup-inline"><label>Wi-Fi 2.4 GHz<input value={ssid} onChange={e=>setSsid(e.target.value)} list="wifi-networks" required maxLength={32}/><datalist id="wifi-networks">{networks.map((n,i)=><option value={n.ssid} key={i}>{n.rssi} dBm</option>)}</datalist></label><button type="button" className="secondary" onClick={scan} disabled={!status||busy}>Tìm Wi-Fi</button></div>
 <label>Mật khẩu Wi-Fi<input value={password} onChange={e=>setPassword(e.target.value)} type="password" autoComplete="new-password" maxLength={63}/><small>Để trống cho mạng mở. Khi đổi profile, nhập lại mật khẩu mạng.</small></label><label>Chu kỳ gửi dữ liệu (giây)<input value={interval} onChange={e=>setIntervalValue(Number(e.target.value))} type="number" min={10} max={3600} required/></label><label>Server quản lý<input readOnly value="https://sg.h2t.dev"/></label>
 <button disabled={!status||busy||!status.setup_active||(!status.paired&&!ticket)}>Lưu profile vào ESP32</button></form><small>Profile cấu hình lúc chạy, không biên dịch binary mới. Chân ADC GPIO{status?.soil_pin??"—"} / van GPIO{status?.valve_pin??"—"} / nút GPIO{status?.setup_pin??"—"} theo profile thiết bị; chưa xác minh board thực. Hiệu chuẩn và commissioning là bước riêng.</small></section>
 </div><aside>
 <section className="setup-card setup-live"><h2><Cpu size={22}/> Dashboard firmware</h2><div className={'setup-badge '+(status?.mqtt?'online':'')}>{status?.mqtt?'MQTT đã kết nối':status?'Đã kết nối USB':'Chưa kết nối USB'}</div><dl>{[['Phần cứng',status?.hardware_id],['Firmware',status?.firmware],['OLED SSD1306',status?.oled_connected===undefined?'Firmware chưa báo':status.oled_connected?`Đã kết nối · 0x${status.oled_address?.toString(16).toUpperCase()}`:'Không phát hiện / đang chờ'],['Chân OLED',status?.oled_sda!==undefined?`SDA GPIO${status.oled_sda} · SCL GPIO${status.oled_scl}`:'—'],['Wi-Fi',status?.wifi],['Đăng ký server',status?.cloud],['Mã quản lý',status?.code||'Chưa ghép'],['Lưu sự kiện offline',status?(status.journal_ready?'Sẵn sàng':'Chưa mount được filesystem'):'—'],['Cửa sổ cài đặt',status?(status.setup_active?'Đang mở':'Đã đóng'):'—']].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v||'—'}</dd></div>)}</dl>
 <button className="secondary" disabled={!status||busy} onClick={()=>work(async()=>setStatus(await connection.current!.request<DeviceStatus>('status')))}><RefreshCw size={15}/> Cập nhật trạng thái</button><p>Dữ liệu xuất hiện trong khu vườn sau khi server và MQTT kết nối. Van mặc định DISABLED với thiết bị mới.</p><Link href="/">Mở dashboard quản lý</Link></section>
 <section className="setup-card"><h2><Wifi size={22}/> Cấu hình trên ESP32</h2><p>Trên điện thoại, kết nối Wi-Fi của thiết bị rồi mở <a href="http://192.168.4.1" target="_blank" rel="noreferrer">192.168.4.1</a>. Mật khẩu lấy qua USB lần đầu hoặc nhãn riêng do người cài đặt bàn giao.</p>{status?.setup_ssid&&<><strong>{status.setup_ssid}</strong><button className="secondary" onClick={()=>setShowKey(!showKey)}>{showKey?'Ẩn mật khẩu cài đặt':'Hiện mật khẩu cài đặt'}</button>{showKey&&<code className="setup-secret">{status.setup_password}</code>}</>}
 <small>Mật khẩu cài đặt riêng từng board. Dashboard cục bộ chỉ nghe từ mạng Wi-Fi cài đặt.</small></section>
 {allowed&&<section className="setup-card"><h2>Gói firmware</h2><p>Nạp binary đã build và kiểm tra checksum ở trang riêng.</p><Link href="/flash">Mở trang nạp firmware</Link></section>}
 </aside></div><footer className="setup-footer">H2T · sg.h2t.dev · ESP32 · Wi-Fi 2.4 GHz</footer></main>;
}
