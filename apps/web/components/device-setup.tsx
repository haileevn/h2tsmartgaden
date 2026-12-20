"use client";
import {FormEvent, useEffect, useRef, useState} from "react";
import Link from "next/link";
import {ArrowLeft, Cpu, Wifi, Usb, ShieldCheck, RefreshCw, Settings2} from "lucide-react";
import {SetupDevice, type DeviceStatus} from "../lib/setup-device";
import {Toast, type ToastTone} from "./ui/toast";
import "../app/setup/setup.css";
import SensorCalibration from "./sensor-calibration";

type Tenant={id:string;name:string};
async function api(path:string,body?:unknown,tenant?:string){
 const response=await fetch('/api/v1'+path,{method:body===undefined?'GET':'POST',cache:'no-store',headers:{'Content-Type':'application/json',...(tenant?{'X-Tenant-ID':tenant}:{})},...(body===undefined?{}:{body:JSON.stringify(body)})});
 const data=await response.json();if(!response.ok)throw new Error(typeof data.detail==='string'?data.detail:'Không xử lý được yêu cầu');return data;
}
export default function DeviceSetup({studio=false}:{studio?:boolean}){
 const connection=useRef<SetupDevice|null>(null),busyRef=useRef(false),pollErrorShown=useRef(false),pollPending=useRef<Promise<void>|null>(null);
 const [studioAllowed,setStudioAllowed]=useState(false),[deviceAdmin,setDeviceAdmin]=useState(false),[accessChecked,setAccessChecked]=useState(false),[openNetwork,setOpenNetwork]=useState(false),[keepPassword,setKeepPassword]=useState(false);
 const lastWifi=useRef('');
 const [status,setStatus]=useState<DeviceStatus|null>(null),[tenants,setTenants]=useState<Tenant[]>([]),[tenant,setTenant]=useState(''),[allowed,setAllowed]=useState(false),[auth,setAuth]=useState(false),[supported,setSupported]=useState(false),[busy,setBusy]=useState(false),[networks,setNetworks]=useState<{ssid:string;rssi:number}[]>([]),[ticket,setTicket]=useState(''),[expires,setExpires]=useState(0),[seconds,setSeconds]=useState(Date.now()),[toast,setToast]=useState<{message:string;tone:ToastTone}|null>(null);
 const [manualHardware,setManualHardware]=useState(''),[ssid,setSsid]=useState(''),[password,setPassword]=useState(''),[label,setLabel]=useState('H2T Smart Pot'),[interval,setIntervalValue]=useState(60),[showKey,setShowKey]=useState(false);
 useEffect(()=>{
  setSupported(Boolean(window.isSecureContext&&navigator.serial));
  api('/tenants').then((data:Tenant[])=>{setTenants(data);setTenant(data[0]?.id||'');setAuth(true);}).catch(e=>setToast({message:e.message,tone:"error"}));
  api('/auth/me').then((data:{can_configure_devices?:boolean})=>setDeviceAdmin(Boolean(data.can_configure_devices))).catch(()=>setDeviceAdmin(false)).finally(()=>setAccessChecked(true));
  api('/firmware/access').then((data:{can_manage?:boolean})=>{setAllowed(true);setStudioAllowed(Boolean(data.can_manage));}).catch(()=>{});
  const timer=setInterval(()=>setSeconds(Date.now()),1000);
  const poll=setInterval(()=>{
   const active=connection.current;
   if(!active||busyRef.current||pollErrorShown.current||pollPending.current)return;
   const pending=active.request<DeviceStatus>('status').then(data=>{if(connection.current===active)setStatus(data);}).catch(async e=>{
    if(connection.current!==active||pollErrorShown.current)return;
    pollErrorShown.current=true;connection.current=null;setStatus(null);
    await active.close().catch(()=>{});
    setToast({message:(e as Error).message,tone:"error"});
   });
   pollPending.current=pending;
   void pending.then(()=>{if(pollPending.current===pending)pollPending.current=null;},()=>{if(pollPending.current===pending)pollPending.current=null;});
  },3000);
  return()=>{clearInterval(timer);clearInterval(poll);void connection.current?.close().catch(()=>{});};
 },[]);
 useEffect(()=>{if(!status?.wifi_change||status.wifi_change===lastWifi.current)return;lastWifi.current=status.wifi_change;if(status.wifi_change==='CONNECTED'||status.wifi_change==='FAILED')setToast({message:status.wifi_message||'Đã cập nhật kết nối',tone:status.wifi_change==='CONNECTED'?'success':'error'});},[status]);
 async function work(fn:()=>Promise<void>){busyRef.current=true;setBusy(true);setToast(null);try{await pollPending.current;await fn();}catch(e){const error=e as Error;setToast({message:error.message,tone:"error"});if(/ESP32 chưa trả lời|Mất kết nối USB|Thiết bị đã ngắt USB|Không gửi được dữ liệu/.test(error.message)){const active=connection.current;connection.current=null;setStatus(null);pollErrorShown.current=true;await active?.close().catch(()=>{});}}finally{busyRef.current=false;setBusy(false);}}
 async function choose(){
  // Invoke the chooser synchronously within the click gesture.
  const chooser=navigator.serial.requestPort();
  await work(async()=>{const port=await chooser;await connection.current?.close();connection.current=null;setStatus(null);pollErrorShown.current=false;const device=new SetupDevice(port);await device.open();connection.current=device;const data=await device.request<DeviceStatus>('status');setStatus(data);setSsid(data.ssid||'');setLabel(data.label);setIntervalValue(data.telemetry_seconds);setTicket('');setExpires(0);setToast({message:'Đã kết nối firmware. Wi-Fi và mật khẩu chỉ được gửi trực tiếp đến ESP32.',tone:"success"});});
 }
 async function register(){await work(async()=>{const proof=await connection.current!.request('factory_identity');await api('/firmware/factory-register',{hardware_id:proof.hardware_id,factory_secret:proof.factory_secret});setToast({message:'Đã đăng ký định danh. Có thể tạo mã ghép vào khu vườn.',tone:"success"});});}
 async function pairing(){await work(async()=>{const data=await api('/provisioning/tickets',{hardware_id:status?.hardware_id||manualHardware},tenant);setTicket(data.pairing_token);setExpires(Date.now()+data.expires_in*1000);setToast({message:'Mã ghép đã ràng buộc thiết bị và không gian đang chọn. Lưu cấu hình trước khi mã hết hạn.',tone:"success"});});}
 async function prepareRecovery(){
  if(!status?.device_id)throw Error('Cần ghép thiết bị và đăng nhập đúng không gian trước khi phục hồi.');
  const receipt=await api(`/devices/${status.device_id}/lock-recovery`,{hardware_id:status.hardware_id,confirm_valve_power_off:true,confirm_fault_reviewed:true},tenant) as {recovery_id:string;expires:number};
  for(let attempt=0;attempt<20;attempt++){
   const command=await api(`/commands/${receipt.recovery_id}`,undefined,tenant);
   if(command.status==='READY_USB')return receipt;
   if(['EXPIRED','FAILED','REJECTED'].includes(command.status))throw Error('Phiếu phục hồi đã hết hạn hoặc bị hủy; đọc lại trạng thái.');
   await new Promise(resolve=>setTimeout(resolve,500));
  }
  throw Error('Worker/MQTT chưa xác nhận chuẩn bị phục hồi. Kiểm tra broker và worker; khóa vẫn được giữ.');
 }
 async function confirmRecovery(id:string){
  for(let attempt=0;attempt<20;attempt++){
   const command=await api(`/commands/${id}`,undefined,tenant);
   if(command.status==='COMPLETED')return true;
   if(['EXPIRED','FAILED','REJECTED'].includes(command.status))throw Error('Phiếu phục hồi bị hủy hoặc hết hạn. Khóa server vẫn cần kiểm tra.');
   await new Promise(resolve=>setTimeout(resolve,500));
  }
  return false;
 }

 async function scan(){await work(async()=>{const data=await connection.current!.request<{pending?:boolean;networks?:{ssid:string;rssi:number}[]}>('scan');if(data.pending)setToast({message:'Đang quét Wi-Fi. Nhấn Tìm Wi-Fi lại sau vài giây.',tone:"info"});else {setNetworks(data.networks||[]);setToast({message:'Chọn mạng Wi-Fi 2.4 GHz trong danh sách.',tone:"info"});}});}
 async function save(event:FormEvent){event.preventDefault();await work(async()=>{
  if(!status?.paired&&(!ticket||Date.now()>=expires))throw new Error('Tạo mã ghép còn hiệu lực trước khi lưu.');
  const result=await connection.current!.request<{saved?:boolean}>(status?.studio_supported?'wifi_configure':'configure',status?.studio_supported?{ssid,wifi_pass:password,open_network:openNetwork,keep_password:keepPassword,pairing_token:status?.paired?'':ticket}:{ssid,wifi_pass:password,label,telemetry_seconds:interval,pairing_token:status?.paired?'':ticket});
  if(result.saved!==true)throw Error('Box chưa xác nhận cấu hình.');
  setPassword('');setTicket('');setExpires(0);setToast({message:status?.studio_supported?'Box đang thử Wi-Fi mới trong 30 giây. Chờ xác nhận kết nối; cấu hình cũ vẫn được giữ.':'Đã gửi cấu hình cho firmware cũ. Theo dõi trạng thái kết nối.',tone:'info'});setStatus(await connection.current!.request<DeviceStatus>('status'));
 });}
 if(!accessChecked)return <main className="loading"><ShieldCheck size={30}/>Đang kiểm tra quyền cấu hình…</main>;
 if(!auth)return <main className="setup-shell"><section className="setup-access-card"><ShieldCheck size={34}/><h1>Cấu hình thiết bị</h1><p>Cần đăng nhập để mở các công cụ Wi-Fi, hiệu chuẩn và cấu hình tưới.</p><Toast message={toast?.message} tone={toast?.tone} onClose={()=>setToast(null)}/><Link className="setup-button" href={'/?next='+encodeURIComponent(studio?'/firmware':'/setup')}>Đăng nhập</Link></section></main>;
 if(!deviceAdmin)return <main className="setup-shell"><section className="setup-access-card"><ShieldCheck size={34}/><h1>Cấu hình thiết bị dành cho quản trị viên</h1><p>Chủ sở hữu, quản trị viên không gian hoặc quản trị viên nền tảng mới được cấu hình thiết bị qua USB.</p><Link className="setup-button" href="/">Về khu vườn</Link></section></main>;
 return <main className="setup-shell"><header className="setup-top"><Link className="setup-back" href="/"><ArrowLeft size={17}/> Khu vườn</Link><div className="setup-brand">H2T <span>SMART GARDEN</span></div>{studioAllowed&&<nav className="setup-nav" aria-label="Công cụ thiết bị"><Link className={!studio?"active":""} href="/setup"><Wifi size={15}/> Cài Wi-Fi</Link><Link href="/firmware"><Settings2 size={15}/> Firmware Studio</Link><Link href="/flash"><Usb size={15}/> Nạp firmware</Link></nav>}</header>
 <div className="setup-heading"><p className="setup-eyebrow">{studio?'FIRMWARE STUDIO':'KẾT NỐI THIẾT BỊ'}</p><h1>{studio?'Cấu hình riêng cho từng chậu.':'Từ USB đến khu vườn.'}</h1><p>{studio?'Thiết kế profile vận hành, lưu trực tiếp vào bộ nhớ ESP32 và giữ nguyên qua các lần cập nhật firmware.':'Cắm ESP32, chọn Wi-Fi, ghép tài khoản. Thiết bị tự gửi dữ liệu về sg.h2t.dev.'}</p></div>
 <Toast message={toast?.message} tone={toast?.tone} onClose={()=>setToast(null)}/>{!auth&&<p className="setup-message error">Cần <Link href={'/?next='+encodeURIComponent(studio?'/firmware':'/setup')}>đăng nhập</Link> để ghép thiết bị.</p>}

 <section className="wifi-reconnect"><div><p className="setup-eyebrow">ĐỔI MẠNG CHO BOX · KHÔNG CẦN NẠP LẠI</p><h2>Đổi Wi-Fi bằng điện thoại.</h2><p>Mang box sang nhà mới hoặc đổi modem? Giữ nguyên box, tài khoản và lịch sử cây.</p></div><ol><li><b>1</b><div><strong>Giữ nút Setup 3 giây</strong><p>Box mở Wi-Fi H2T-Setup-XXXXXX trong 10 phút. Van được dừng trong lúc cài đặt.</p></div></li><li><b>2</b><div><strong>Kết nối Wi-Fi của box</strong><p>Dùng mật khẩu cài đặt trên nhãn/thẻ bàn giao. Chọn giữ kết nối nếu điện thoại báo không có Internet.</p></div></li><li><b>3</b><div><strong>Chọn mạng mới và kết nối</strong><p>Mở <a href="http://192.168.4.1">192.168.4.1</a>, nhập mã cài đặt, chọn Wi-Fi 2.4 GHz và mật khẩu mới. Không cần mã ghép với box đã có chủ.</p></div></li></ol><details><summary>Nút Setup ở đâu? Không còn thẻ mật khẩu?</summary><p>C3 Super Mini: nút rời GPIO4 · ESP32 WROOM: GPIO27 · S2/S3: GPIO17. Nút BOOT dùng nạp firmware có thể là nút khác. Nếu chưa có nút rời đúng chân, dùng USB và nhờ người lắp đặt hoàn thiện nút trên box.</p><p>Mất thẻ mật khẩu: kết nối USB ở phần dưới, giữ Setup để mở cửa sổ rồi xem mật khẩu cài đặt. Không cần reset hay xóa thiết bị.</p></details><p className="wifi-reassurance">Firmware mới thử mạng 30 giây trước khi lưu. Sai mật khẩu? Box giữ cấu hình cũ để bạn thử lại.</p></section>
 <div className="setup-grid"><div>
 <section className="setup-card"><h2><Usb size={22}/> 1. Kết nối ESP32</h2><p>Dùng Chrome hoặc Edge trên máy tính. Board cần firmware H2T có dashboard Wi-Fi.</p><button onClick={choose} disabled={!supported||!auth||busy}>Chọn cổng USB</button>{status&&<button className="secondary" disabled={busy} onClick={()=>work(async()=>{await connection.current?.close();connection.current=null;setStatus(null);pollErrorShown.current=false;setTicket('');setExpires(0);})}>Đóng cổng</button>}
 {!supported&&<p>Trình duyệt chưa hỗ trợ Web Serial. Dùng Chrome/Edge hoặc Wi-Fi cục bộ của ESP32.</p>}
 <small>Thiết bị chưa ghép mở cài đặt 10 phút khi bật nguồn. Để mở lại, giữ nút cài đặt trên GPIO theo profile trên trang nạp (thiết bị đang nối: {status?.setup_pin??"chưa xác định"}) trong 3 giây. Nút BOOT có thể khác chân này.</small></section>
 {status?.emergency_locked&&<section className="setup-card"><h2>Không gian phục hồi khóa</h2><label>Không gian sở hữu thiết bị<select value={tenant} disabled={busy} onChange={e=>setTenant(e.target.value)}>{tenants.map(t=><option value={t.id} key={t.id}>{t.name}</option>)}</select></label><p>Phục hồi cần quyền chủ sở hữu hoặc quản trị của đúng không gian.</p></section>}
 <SensorCalibration status={status} busy={busy||!auth} prepareRecovery={prepareRecovery} confirmRecovery={confirmRecovery} request={(method,body)=>{if(!connection.current)throw Error("Chưa kết nối USB");return connection.current.request(method,body);}} run={work} onStatus={setStatus}/>
 {!status?.paired&&<section className="setup-card"><h2><ShieldCheck size={22}/> 2. Ghép vào tài khoản</h2><label>Không gian quản lý<select value={tenant} disabled={busy} onChange={e=>{setTenant(e.target.value);setTicket('');setExpires(0);}}>{tenants.map(t=><option value={t.id} key={t.id}>{t.name}</option>)}</select></label>
 {allowed&&<><button className="secondary" disabled={!status||busy||!status.setup_active||status.paired} onClick={register}>Đăng ký định danh lần đầu</button><small>Chỉ admin hoặc tài khoản được cấp quyền flash thực hiện bước chuẩn bị này.</small></>}
 {!status&&<label>Mã phần cứng (từ nhãn hoặc dashboard ESP32)<input placeholder="ESP32C3-AABBCCDDEEFF / ESP32-…" value={manualHardware} maxLength={20} onChange={e=>{setManualHardware(e.target.value.toUpperCase());setTicket('');setExpires(0);}}/></label>}
 <button disabled={(!status&&!/^ESP32(?:C3|S2|S3)?-[0-9A-F]{12}$/.test(manualHardware))||!tenant||busy||status?.paired} onClick={pairing}>{status?.paired?'Thiết bị đã ghép':'Tạo mã ghép thiết bị'}</button>
 {ticket&&<label>Mã ghép · còn {Math.max(0,Math.ceil((expires-seconds)/1000))} giây<input readOnly value={ticket} aria-label="Mã ghép thiết bị"/><small>Dùng mã này trên dashboard ESP32 nếu cấu hình bằng Wi-Fi.</small></label>}
 <small>Chỉ chủ sở hữu hoặc quản lý không gian được ghép. Đổi Wi-Fi không đổi chủ sở hữu thiết bị.</small></section>}
 <section className="setup-card"><h2><Wifi size={22}/> {status?.paired?'Đổi Wi-Fi cho box':'Chọn Wi-Fi cho box'}</h2>{status?.paired&&<p>Box đã ghép tài khoản. Chỉ cần chọn mạng mới; không cần tạo lại mã ghép.</p>}<form onSubmit={save}><div className="setup-inline"><label>Wi-Fi 2.4 GHz<input value={ssid} onChange={e=>{setSsid(e.target.value);setKeepPassword(false);}} list="wifi-networks" required maxLength={32}/><datalist id="wifi-networks">{networks.map((n,i)=><option value={n.ssid} key={i}>{n.rssi} dBm</option>)}</datalist></label><button type="button" className="secondary" onClick={scan} disabled={!status||busy||status.wifi_change==='CONNECTING'}>Tìm Wi-Fi</button></div>
 <label>Mật khẩu Wi-Fi<input value={password} onChange={e=>setPassword(e.target.value)} type="password" autoComplete="new-password" maxLength={63} minLength={8} required={!openNetwork&&!keepPassword} disabled={openNetwork||keepPassword}/></label><label className="wifi-checkbox"><input type="checkbox" checked={openNetwork} onChange={e=>{setOpenNetwork(e.target.checked);setKeepPassword(false);setPassword('');}}/> Mạng không có mật khẩu</label>{status?.ssid===ssid&&!!ssid&&<label className="wifi-checkbox"><input type="checkbox" checked={keepPassword} onChange={e=>{setKeepPassword(e.target.checked);setOpenNetwork(false);setPassword('');}}/> Giữ mật khẩu Wi-Fi hiện tại</label>}
 <button disabled={!status||busy||!status.setup_active||status.wifi_change==='CONNECTING'||(!status.paired&&!ticket)}>{status?.wifi_change==='CONNECTING'?'Đang thử kết nối…':'Lưu Wi-Fi vào box'}</button></form>{status?.wifi_message&&<p className={'wifi-trial '+(status.wifi_change==='FAILED'?'failed':'')}>{status.wifi_message}</p>}<small>Mật khẩu đi trực tiếp đến ESP32 qua USB. Đổi Wi-Fi giữ nguyên tài khoản, cấu hình OLED và hiệu chuẩn.</small></section>
 </div><aside>
 <section className="setup-card setup-live"><h2><Cpu size={22}/> Dashboard firmware</h2><div className={'setup-badge '+(status?.mqtt?'online':'')}>{status?.mqtt?'MQTT đã kết nối':status?'Đã kết nối USB':'Chưa kết nối USB'}</div><dl>{[['Phần cứng',status?.hardware_id],['Firmware',status?.firmware],['OLED SSD1306',status?.oled_connected===undefined?'Firmware chưa báo':status.oled_connected?`Đã kết nối · 0x${status.oled_address?.toString(16).toUpperCase()}`:'Không phát hiện / đang chờ'],['Chân OLED',status?.oled_sda!==undefined?`SDA GPIO${status.oled_sda} · SCL GPIO${status.oled_scl}`:'—'],['Wi-Fi',status?.wifi],['MQTT',status?.mqtt_diagnostic|| (status?.mqtt?'Đã kết nối':'Chưa kết nối / firmware chưa báo')],['Broker',status?.mqtt_host?`${status.mqtt_host}:${status.mqtt_port}`:'—'],['Đồng bộ giờ',status?.clock_synced===undefined?'Firmware chưa báo':status.clock_synced?'Đã đồng bộ':'Đang chờ NTP'],['Mã MQTT',status?.mqtt_state?.toString()],['LED nút',status?.led_pattern||'—'],['Đổi mạng',status?.wifi_message||'—'],['Đăng ký server',status?.cloud],['Mã quản lý',status?.code||'Chưa ghép'],['Lưu sự kiện offline',status?(status.journal_ready?'Sẵn sàng':'Chưa mount được filesystem'):'—'],['Cửa sổ cài đặt',status?(status.setup_active?'Đang mở':'Đã đóng'):'—']].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v||'—'}</dd></div>)}</dl>
 <button className="secondary" disabled={!status||busy} onClick={()=>work(async()=>setStatus(await connection.current!.request<DeviceStatus>('status')))}><RefreshCw size={15}/> Cập nhật trạng thái</button><p>Dữ liệu xuất hiện trong khu vườn sau khi server và MQTT kết nối. Van mặc định DISABLED với thiết bị mới.</p><Link href="/">Mở dashboard quản lý</Link></section>
 <section className="setup-card"><h2><Wifi size={22}/> Cấu hình trên ESP32</h2><p>Trên điện thoại, kết nối Wi-Fi của thiết bị rồi mở <a href="http://192.168.4.1" target="_blank" rel="noreferrer">192.168.4.1</a>. Giữ nút tưới 3 giây đến khi LED chớp nhanh để mở cấu hình. LED chớp chậm khi thử Wi-Fi và sáng liên tục khi đã kết nối. Mật khẩu lấy qua USB lần đầu hoặc nhãn riêng do người cài đặt bàn giao.</p>{status?.setup_ssid&&<><strong>{status.setup_ssid}</strong><button className="secondary" onClick={()=>setShowKey(!showKey)}>{showKey?'Ẩn mật khẩu cài đặt':'Hiện mật khẩu cài đặt'}</button>{showKey&&<code className="setup-secret">{status.setup_password}</code>}</>}
 <small>Mật khẩu cài đặt riêng từng board. Dashboard cục bộ chỉ nghe từ mạng Wi-Fi cài đặt.</small></section>
 {studioAllowed&&<section className="setup-card"><h2><Usb size={22}/> Gói firmware</h2><p>Nạp binary đã build và kiểm tra checksum ở trang riêng.</p><Link href="/flash">Mở trang nạp firmware</Link></section>}
 </aside></div><footer className="setup-footer">H2T · sg.h2t.dev · ESP32 · Wi-Fi 2.4 GHz</footer></main>;
}
