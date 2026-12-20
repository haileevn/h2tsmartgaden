"use client";
import {useEffect,useState} from "react";
import Link from "next/link";
import type {DeviceStatus} from "../lib/setup-device";

type Props={status:DeviceStatus;busy:boolean;prepareRecovery?:()=>Promise<{recovery_id:string;expires:number}>;confirmRecovery?:(id:string)=>Promise<boolean>;request:<T>(method:string,body?:Record<string,unknown>)=>Promise<T>;run:(fn:()=>Promise<void>)=>Promise<void>;onStatus:(s:DeviceStatus)=>void};
const num=(v:number|undefined,d:number)=>Number.isFinite(v)?Number(v):d;
export default function WateringConfig({status,busy,prepareRecovery,confirmRecovery,request,run,onStatus}:Props){
 const [mode,setMode]=useState(status.mode||"DISABLED"),[start,setStart]=useState(num(status.start_threshold,30)),[target,setTarget]=useState(num(status.target_moisture,60)),[delta,setDelta]=useState(num(status.target_delta,20)),[stopMode,setStopMode]=useState(status.stop_mode||"COMBINED"),[improvement,setImprovement]=useState(num(status.minimum_moisture_improvement,1)),[pulse,setPulse]=useState(num(status.pulse_seconds,30)),[soak,setSoak]=useState(num(status.soak_seconds,120)),[maxCycles,setMaxCycles]=useState(num(status.max_cycles,10)),[maxOn,setMaxOn]=useState(num(status.max_valve_on_seconds,300)),[maxSession,setMaxSession]=useState(num(status.max_session_seconds,1800)),[maxDaily,setMaxDaily]=useState(num(status.max_daily_valve_on_seconds,600)),[cooldown,setCooldown]=useState(num(status.cooldown_seconds,3600)),[offlineAuto,setOfflineAuto]=useState(Boolean(status.offline_auto_enabled)),[physical,setPhysical]=useState(false),[saved,setSaved]=useState(false),[valvePowerOff,setValvePowerOff]=useState(false),[unlockPowerOff,setUnlockPowerOff]=useState(false),[unlockReviewed,setUnlockReviewed]=useState(false),[recoveryReceipt,setRecoveryReceipt]=useState(""),[recoveryComplete,setRecoveryComplete]=useState(false),[recoveryExpired,setRecoveryExpired]=useState(false),[renewReviewed,setRenewReviewed]=useState(false);
 useEffect(()=>{setMode(status.mode||"DISABLED");setStart(num(status.start_threshold,30));setTarget(num(status.target_moisture,60));setDelta(num(status.target_delta,20));setStopMode(status.stop_mode||"COMBINED");setImprovement(num(status.minimum_moisture_improvement,1));setPulse(num(status.pulse_seconds,30));setSoak(num(status.soak_seconds,120));setMaxCycles(num(status.max_cycles,10));setMaxOn(num(status.max_valve_on_seconds,300));setMaxSession(num(status.max_session_seconds,1800));setMaxDaily(num(status.max_daily_valve_on_seconds,600));setCooldown(num(status.cooldown_seconds,3600));setOfflineAuto(Boolean(status.offline_auto_enabled));setSaved(false);setPhysical(false);setValvePowerOff(false);setUnlockPowerOff(false);setUnlockReviewed(false);setRecoveryReceipt("");setRecoveryComplete(false);setRecoveryExpired(false);setRenewReviewed(false);},[status.hardware_id]);
 async function rebindRecovery(){await run(async()=>{
  if(!valvePowerOff||!renewReviewed)throw Error("Xác nhận ngắt nguồn van và rà soát lỗi trước khi tạo phiếu mới.");
  const current=await request<DeviceStatus>("status");onStatus(current);
  if(current.hardware_id!==status.hardware_id||current.device_id!==status.device_id)throw Error("Thiết bị USB đã thay đổi; kết nối lại.");
  if(!current.lock_recovery_resume_supported)throw Error("Nạp firmware có REC2 để tiếp tục phục hồi phiếu cũ.");
  if(current.emergency_locked||current.mode!=="DISABLED"||current.commissioned!==false||!current.lock_recovery_pending||!current.setup_active||!current.calibrated||!current.sample_fresh||!current.clock_synced)throw Error("Cần trạng thái DISABLED chưa commissioning, Setup mở, ADC mới và giờ đã đồng bộ.");
  if(!prepareRecovery)throw Error("Cần đăng nhập đúng không gian để tạo lại phiếu phục hồi.");
  const ticket=await prepareRecovery();
  const result=await request<{pending?:boolean;recovery_id?:string}>("clear_emergency_lock",{confirm_valve_power_off:true,confirm_fault_reviewed:true,recovery_id:ticket.recovery_id,expires:Math.floor(ticket.expires)});
  if(result.pending!==true||result.recovery_id!==ticket.recovery_id)throw Error("ESP32 chưa nhận phiếu mới. Giữ nút Setup GPIO và thử lại.");
  setRecoveryReceipt(ticket.recovery_id);setRecoveryExpired(false);setRecoveryComplete(false);
  for(let attempt=0;attempt<20;attempt++){
   await new Promise(resolve=>setTimeout(resolve,300));
   const next=await request<DeviceStatus>("status");
   if(next.hardware_id!==status.hardware_id||next.device_id!==status.device_id)throw Error("Thiết bị USB đã thay đổi; dừng phục hồi.");
   onStatus(next);
   if(next.lock_recovery_state==="FAILED")throw Error("ESP32 từ chối gắn lại phiếu phục hồi; khóa cấu hình vẫn được giữ.");
   if(next.lock_recovery_id===ticket.recovery_id&&next.emergency_locked===false&&next.mode==="DISABLED"&&next.commissioned===false){
    await checkRecovery(ticket.recovery_id);return;
   }
  }
  throw Error("ESP32 chưa báo phiếu mới; giữ Setup và kiểm tra MQTT.");
 });}
 async function checkRecovery(id:string){
  if(!confirmRecovery)throw Error("Chưa có kết nối xác minh phục hồi trên server.");
  try{
   const completed=await confirmRecovery(id);setRecoveryComplete(completed);
   if(completed){
    setRecoveryExpired(false);
    const next=await request<DeviceStatus>("status");
    if(next.hardware_id!==status.hardware_id||next.device_id!==status.device_id)throw Error("Thiết bị USB đã thay đổi; kết nối lại.");
    onStatus(next);
   }
  }catch(error){
   if(/Phiếu phục hồi bị hủy hoặc hết hạn/.test((error as Error).message)){setRecoveryComplete(false);setRecoveryExpired(true);return;}
   throw error;
  }
 }
 async function unlock(){await run(async()=>{
  if(!unlockPowerOff||!unlockReviewed||!status.lock_recovery_supported)throw Error("Xác nhận ngắt nguồn van và kiểm tra nguyên nhân khóa trước.");
  const current=await request<DeviceStatus>("status");
  if(current.hardware_id!==status.hardware_id||current.device_id!==status.device_id)throw Error("Thiết bị USB đã thay đổi; kết nối lại.");
  if(!current.emergency_locked||!current.setup_active||!current.calibrated||!current.sample_fresh||!current.clock_synced)throw Error("Cần mở Setup, có hiệu chuẩn, mẫu ADC mới và đồng bộ giờ. Không giữ RESET/BOOT.");
  if(!prepareRecovery)throw Error("Cần đăng nhập đúng không gian để chuẩn bị phục hồi.");
  const ticket=await prepareRecovery();
  const result=await request<{pending?:boolean;recovery_id?:string}>("clear_emergency_lock",{confirm_valve_power_off:true,confirm_fault_reviewed:true,recovery_id:ticket.recovery_id,expires:Math.floor(ticket.expires)});
  if(result.pending!==true||result.recovery_id!==ticket.recovery_id)throw Error("ESP32 chưa xác nhận nhận phiếu phục hồi.");
  for(let attempt=0;attempt<20;attempt++){
   await new Promise(resolve=>setTimeout(resolve,300));
   const next=await request<DeviceStatus>("status");
   if(next.hardware_id!==status.hardware_id)throw Error("Thiết bị USB đã thay đổi trong lúc phục hồi.");
   onStatus(next);
   if(next.lock_recovery_state==="FAILED")throw Error("ESP32 từ chối phục hồi an toàn. Khóa vẫn được giữ; kiểm tra nút Setup, ADC mới và phiếu còn hạn rồi thử lại.");
   if(next.emergency_locked===false&&next.mode==="DISABLED"&&next.commissioned===false&&next.lock_recovery_id===ticket.recovery_id){
    setMode("DISABLED");setPhysical(false);setSaved(false);setRecoveryReceipt(ticket.recovery_id);
    await checkRecovery(ticket.recovery_id);return;
   }
  }
  throw Error("Chưa có ACK gỡ khóa. Đọc lại trạng thái, giữ Setup đúng GPIO; không gửi lặp trong lúc PENDING.");
 });}
 async function save(){await run(async()=>{
  if(!valvePowerOff||!status.calibrated)throw Error("Lưu hiệu chuẩn và xác nhận đã ngắt nguồn van trước.");
  if(mode!=="DISABLED"&&!physical)throw Error("Xác nhận đã kiểm tra an toàn vật lý; commissioning có thể cho phép mở van.");
  const limits=[[pulse,1,30],[soak,1,3600],[maxCycles,1,10],[maxOn,1,300],[maxSession,1,1800],[maxDaily,1,900],[cooldown,1,86400]];
  if(limits.some(([value,min,max])=>!Number.isInteger(value)||value<min||value>max)||!Number.isFinite(start)||start<0||!Number.isFinite(target)||target>100||!Number.isFinite(delta)||delta<=0||delta>100||!Number.isFinite(improvement)||improvement<0||improvement>100)throw Error("Cấu hình ngoài giới hạn an toàn; kiểm tra các trường số.");
  if(start>=target)throw Error("Ngưỡng bắt đầu phải thấp hơn mục tiêu độ ẩm.");
  if(pulse>maxOn||maxOn>maxDaily||pulse>maxSession)throw Error("Giới hạn pulse/ngân sách/phiên không hợp lệ.");
  let current:DeviceStatus|null=null;
  for(let attempt=0;attempt<5;attempt++){
   current=await request<DeviceStatus>("status");onStatus(current);
   if(current.hardware_id!==status.hardware_id)throw Error("Thiết bị USB đã thay đổi. Đóng cổng rồi chọn lại đúng ESP32.");
   if(!current.setup_active)throw Error("Cửa sổ Setup đã đóng. Thả nút RESET/BOOT, giữ nút Setup GPIO"+(current.setup_pin??" thiết bị")+" trong 3 giây rồi thử lại.");
   if(!current.watering_supported)throw Error("Firmware chưa hỗ trợ cấu hình tưới. Nạp lại firmware H2T mới rồi kết nối lại.");
   if(current.calibrated&&current.sample_fresh)break;
   if(attempt<4)await new Promise(resolve=>setTimeout(resolve,500));
  }
  if(!current?.calibrated)throw Error("Firmware chưa áp dụng hiệu chuẩn. Chờ 2–3 giây, bấm Cập nhật trạng thái rồi thử lại.");
  if(!current.sample_fresh)throw Error("ADC chưa có mẫu mới. Để ESP32 chạy bình thường, không giữ RESET, rồi thử lại.");
  const result=await request<{saved?:boolean;commissioned?:boolean;reboot_required?:boolean;mode?:string}>("configure_watering",{config:{irrigation_mode:mode,start_threshold:start,target_moisture:target,target_delta:delta,stop_mode:stopMode,minimum_moisture_improvement:improvement,pulse_seconds:pulse,soak_seconds:soak,max_cycles:maxCycles,max_valve_on_seconds:maxOn,max_session_seconds:maxSession,max_daily_valve_on_seconds:maxDaily,cooldown_seconds:cooldown,sensor_stale_timeout:15,offline_auto_enabled:mode==="AUTO"&&offlineAuto}});
  if(result.saved!==true||result.commissioned!==true||result.reboot_required!==true||result.mode!==mode)throw Error("Box chưa xác nhận lưu cấu hình vận hành.");setSaved(true);
 });}
 const blockers = [
  ((recoveryReceipt&&!recoveryComplete)||status.lock_recovery_pending) && "Đang chờ xác nhận phục hồi từ server; chưa bật lại tưới.",
  !status.watering_supported && "Firmware đang kết nối chưa báo hỗ trợ cấu hình tưới. Nạp firmware mới rồi đóng/mở lại cổng USB; chỉ deploy web chưa cập nhật ESP32.",
  !status.setup_active && `Cửa sổ Setup đang đóng. Giữ nút ngoài GPIO${status.setup_pin??" theo board"}–GND 3 giây, rồi thả ra và bấm Cập nhật trạng thái. Không giữ RESET/EN hoặc BOOT.`,
  !status.calibrated && "Chưa có hiệu chuẩn trên ESP32. Lưu hai mốc khô/ướt từ số đo thật trước.",
  !valvePowerOff && "Cần xác nhận đã ngắt nguồn 12V của van ở ô bên dưới.",
  status.emergency_locked && mode!=="DISABLED" && "Thiết bị đang khóa an toàn; chỉ được lưu DISABLED. Cấu hình không xóa khóa.",
  !physical && mode!=="DISABLED" && "Cần xác nhận đã kiểm tra an toàn vật lý trước khi bật chế độ tưới.",
 ].filter((reason):reason is string=>Boolean(reason));
 return <div id="watering" className="watering-config"><h3>Cấu hình tưới và đo lại</h3><p><strong>Nút Setup là nút rời nối GPIO{status.setup_pin??" theo board"} với GND.</strong> Không giữ RESET/EN hoặc BOOT khi kết nối USB hay lưu. RESET làm ESP32 ngừng chạy; BOOT dùng để nạp firmware. Giữ Setup 3 giây để mở cấu hình, thả ra để nhập và giữ Setup lại khi bấm Lưu.</p><p>Thiết bị đo ADC mỗi giây. Khi tưới, van mở theo <b>pulse</b>, đóng để chờ <b>soak</b>, rồi đo lại. Nếu chưa đạt mục tiêu, firmware chạy pulse tiếp theo trong giới hạn đã đặt. Các số hiện tại là cấu hình kỹ thuật, cần chỉnh theo đất và cây.</p><p>Dưới {start}% mới bắt đầu. {stopMode==="COMBINED"?`Dừng khi đạt ${target}%, tăng ${delta} điểm % so với trước tưới hoặc hết ${maxOn} giây mở van, tùy điều kiện nào đến trước.`:stopMode==="ABSOLUTE_TARGET"?`Mục tiêu là ${target}%; giới hạn thời gian vẫn luôn có hiệu lực.`:stopMode==="RELATIVE_DELTA"?`Dừng khi tăng ${delta} điểm % so với trước tưới.`:`Dừng khi đủ ${maxOn} giây mở van cộng dồn.`} Lệnh Tưới ngay/duyệt từ cloud hiện giới hạn thêm tối đa 10 giây mở van.</p>
 {blockers.length>0&&<div aria-live="polite"><p>Chưa thể lưu cấu hình:</p><ul>{blockers.map(reason=><li key={reason}>{reason}</li>)}</ul>{!status.watering_supported&&<Link href="/flash">Mở trang nạp firmware</Link>}</div>}
 {(recoveryReceipt||status.lock_recovery_pending)&&<div><p role="status">{recoveryComplete?"Đã xác nhận phục hồi USB và server. Thiết bị đang DISABLED; cấu hình tưới là bước riêng.":"Đã gỡ khóa cục bộ, chờ xác nhận server qua MQTT. Đây là bước đang chờ, chưa phải lỗi USB."}</p>{!recoveryComplete&&<button disabled={busy} onClick={()=>run(()=>checkRecovery(recoveryReceipt||status.lock_recovery_id||""))}>Kiểm tra đồng bộ phục hồi</button>}{recoveryExpired&&<div><p>Phiếu phục hồi không còn hiệu lực. Cần phiếu mới và bằng chứng MQTT mới trước khi bật tưới.</p>{!status.emergency_locked&&<><p>Ngắt nguồn van và giữ nút Setup GPIO{status.setup_pin??" theo board"} khi tiếp tục.</p><label className="wifi-checkbox"><input type="checkbox" checked={renewReviewed} onChange={e=>setRenewReviewed(e.target.checked)}/> Tôi đã rà soát lỗi và đồng ý tiếp tục phục hồi ở DISABLED.</label><button disabled={busy||!status.lock_recovery_resume_supported||!status.setup_active||!status.sample_fresh||!status.calibrated||!status.clock_synced||!valvePowerOff||!renewReviewed} onClick={rebindRecovery}>Tạo phiếu mới qua USB</button>{!status.lock_recovery_resume_supported&&<p>Firmware này chưa hỗ trợ tiếp tục phiếu đã hết hạn. <Link href="/flash">Nạp firmware REC2</Link> rồi kết nối lại; giữ nguyên bộ nhớ thiết bị.</p>}</>}</div>}</div>}
 {status.emergency_locked&&<div role="alert"><p>Đang khóa an toàn{status.lock_reason?` · ${status.lock_reason}`:""}. Khóa không tự xóa sau reboot.</p><label className="wifi-checkbox"><input type="checkbox" checked={unlockPowerOff} onChange={e=>setUnlockPowerOff(e.target.checked)}/> Tôi đã ngắt nguồn 12V của van.</label><label className="wifi-checkbox"><input type="checkbox" checked={unlockReviewed} onChange={e=>setUnlockReviewed(e.target.checked)}/> Tôi đã kiểm tra nguyên nhân khóa và đồng ý đưa thiết bị về DISABLED.</label><button disabled={busy||!status.lock_recovery_supported||!status.setup_active||!status.calibrated||!status.sample_fresh||!status.clock_synced||!unlockPowerOff||!unlockReviewed} onClick={unlock}>Gỡ khóa an toàn qua USB</button>{!status.lock_recovery_supported&&<p>Nạp firmware mới để có phục hồi qua USB; nạp lại vẫn giữ khóa, không xóa NVS.</p>}<small>Ngắt nguồn van và giữ nút Setup GPIO{status.setup_pin??" theo board"} suốt bước gỡ khóa. Sau khi gỡ, thiết bị vẫn DISABLED; lưu cấu hình tưới ở bước dưới.</small></div>}<fieldset disabled={busy||!status.watering_supported} style={{border:0,padding:0,margin:0}}><div className="config-grid"><label>Chế độ<select aria-label="Chế độ" value={mode} onChange={e=>setMode(e.target.value)}><option value="DISABLED">DISABLED · chỉ đo</option><option value="MANUAL">MANUAL · lệnh Tưới ngay</option><option value="SEMI_AUTO">SEMI_AUTO · chờ duyệt</option><option value="AUTO">AUTO · tự chạy khi online</option></select></label><label>Ngưỡng bắt đầu (%)<input type="number" min="0" max="99" value={start} onChange={e=>setStart(Number(e.target.value))}/></label><label>Mục tiêu dừng (%)<input type="number" min="1" max="100" value={target} onChange={e=>setTarget(Number(e.target.value))}/></label><label>Cách dừng<select aria-label="Cách dừng" value={stopMode} onChange={e=>setStopMode(e.target.value)}><option value="COMBINED">Mục tiêu, delta hoặc đủ thời gian</option><option value="ABSOLUTE_TARGET">Đạt mục tiêu độ ẩm</option><option value="RELATIVE_DELTA">Tăng theo delta</option><option value="FIXED_DURATION">Đủ thời gian mở tối đa</option></select></label><label>Delta dừng (%)<input type="number" min="1" max="100" value={delta} onChange={e=>setDelta(Number(e.target.value))}/></label><label>Pulse mở van (giây)<input type="number" min="1" max="30" value={pulse} onChange={e=>setPulse(Number(e.target.value))}/></label><label>Soak chờ thấm (giây)<input type="number" min="1" max="3600" value={soak} onChange={e=>setSoak(Number(e.target.value))}/></label><label>Số pulse tối đa<input type="number" min="1" max="10" value={maxCycles} onChange={e=>setMaxCycles(Number(e.target.value))}/></label><label>Tổng mở van tối đa (giây)<input type="number" min="1" max="300" value={maxOn} onChange={e=>setMaxOn(Number(e.target.value))}/></label><label>Phiên tối đa (giây)<input type="number" min="1" max="1800" value={maxSession} onChange={e=>setMaxSession(Number(e.target.value))}/></label><label>Ngân sách ngày (giây)<input type="number" min="1" max="900" value={maxDaily} onChange={e=>setMaxDaily(Number(e.target.value))}/></label><label>Cooldown (giây)<input type="number" min="1" max="86400" value={cooldown} onChange={e=>setCooldown(Number(e.target.value))}/></label><label>Cải thiện tối thiểu (%)<input type="number" min="0" max="100" step="0.5" value={improvement} onChange={e=>setImprovement(Number(e.target.value))}/></label></div>
 <label className="wifi-checkbox"><input type="checkbox" checked={valvePowerOff} onChange={e=>setValvePowerOff(e.target.checked)}/> Tôi đã ngắt nguồn 12V của van; ESP32 chỉ được cấp nguồn qua USB khi lưu cấu hình tưới.</label>
 <label className="wifi-checkbox"><input type="checkbox" checked={offlineAuto} disabled={mode!=="AUTO"} onChange={e=>setOfflineAuto(e.target.checked)}/> Cho phép AUTO khi MQTT mất kết nối.</label><label className="wifi-checkbox"><input type="checkbox" checked={physical} onChange={e=>setPhysical(e.target.checked)}/> Tôi đã kiểm tra an toàn vật lý và hiểu cấu hình này có thể cho phép mở van.</label><button disabled={busy||blockers.length>0} onClick={save}>Lưu cấu hình vận hành</button>{saved&&<p role="status">Đã lưu cấu hình {mode}, chờ áp dụng. Ngắt nguồn van, khởi động lại ESP32 rồi kết nối USB để kiểm tra chế độ báo về. Chỉ cấp nguồn van sau khi đã kiểm tra an toàn.</p>}<small>Đang Setup và ngay sau khi lưu không mở van; cần khởi động lại để áp dụng. DISABLED không mở van. SEMI_AUTO chờ duyệt; MANUAL nhận lệnh Tưới ngay; AUTO tự kiểm tra ngưỡng, cooldown, ngân sách và cảm biến hợp lệ. Trạng thái van là lệnh phần mềm, chưa xác minh cơ học.</small></fieldset></div>;
}
