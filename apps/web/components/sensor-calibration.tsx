"use client";
import {useEffect,useState} from 'react';
import type {DeviceStatus} from '../lib/setup-device';
import WateringConfig from './watering-config';

export function validCalibration(dry:number|null,wet:number|null){
 return dry!==null&&wet!==null&&Number.isInteger(dry)&&Number.isInteger(wet)&&dry>0&&wet>0&&dry<4095&&wet<4095&&Math.abs(dry-wet)>=100;
}
type Props={status:DeviceStatus|null;busy:boolean;prepareRecovery?:()=>Promise<{recovery_id:string;expires:number}>;confirmRecovery?:(id:string)=>Promise<boolean>;request:<T>(method:string,body?:Record<string,unknown>)=>Promise<T>;run:(fn:()=>Promise<void>)=>Promise<void>;onStatus:(s:DeviceStatus)=>void};
export default function SensorCalibration({status,busy,prepareRecovery,confirmRecovery,request,run,onStatus}:Props){
 const [dry,setDry]=useState<number|null>(null),[wet,setWet]=useState<number|null>(null),[safe,setSafe]=useState(false),[saved,setSaved]=useState(false);
 useEffect(()=>{setDry(null);setWet(null);setSafe(false);setSaved(false);},[status?.hardware_id]);
 async function capture(kind:'dry'|'wet'){await run(async()=>{
  const s=await request<DeviceStatus>('status');onStatus(s);
  if(s.hardware_id!==status?.hardware_id)throw Error('Thiết bị đã thay đổi. Kết nối lại USB.');
  if(!s.setup_active)throw Error('Giữ nút Setup 3 giây để mở cửa sổ cấu hình trước khi đo.');
  if(!s.sample_fresh)throw Error(s.sample_age_ms!==undefined?`Mẫu ADC đã cũ (${s.sample_age_ms} ms). Chờ cập nhật trạng thái rồi lấy mốc lại.`:'ADC chưa hợp lệ hoặc đã cũ. Chờ cập nhật trạng thái rồi lấy mốc lại.');
  if(!Number.isInteger(s.raw_adc)||s.raw_adc!<=0||s.raw_adc!>=4095)throw Error(`ADC ${s.raw_adc??'không xác định'} ngoài dải 1–4094. Kiểm tra VCC 3V3, GND và AOUT.`);
  if(kind==='dry')setDry(s.raw_adc!);else setWet(s.raw_adc!);setSaved(false);
 });}
 async function save(){await run(async()=>{
  if(!safe||!validCalibration(dry,wet))throw Error('Ngắt nguồn van và đo đủ hai mốc cách nhau ít nhất 100 ADC.');
  const s=await request<DeviceStatus>('status');onStatus(s);
  if(s.hardware_id!==status?.hardware_id||!s.sensor_supported||!s.setup_active)throw Error('Kết nối đúng thiết bị và mở cửa sổ Setup trước khi lưu.');
  const result=await request<{saved?:boolean;mode?:string;commissioned?:boolean}>('calibrate_sensor',{dry_adc:dry,wet_adc:wet});
  if(result.saved!==true||result.mode!=='DISABLED'||result.commissioned!==false)throw Error('Box chưa xác nhận lưu hiệu chuẩn an toàn.');
  setSaved(true);onStatus(await request<DeviceStatus>('status'));
 });}
 return <section id="calibration" className="setup-card sensor-calibration"><h2>Hiệu chuẩn cảm biến độ ẩm</h2>
 <p>Capacitive Soil Moisture v2: VCC → 3V3, GND → GND, AOUT → GPIO{status?.soil_pin??' theo board'}. Kiểm tra nhãn linh kiện trước khi cấp nguồn.</p>
 <p>Thiết bị: <strong>{status?.hardware_id?'Mã '+status.hardware_id:'Chưa kết nối USB'}</strong></p>
 {!status?.sensor_supported?<p>Nạp firmware mới có hiệu chuẩn cảm biến, rồi kết nối USB tại đây.</p>:<>
 <div className="sensor-reading" aria-live="polite"><div><span>ADC thô</span><strong>{status.sample_fresh&&status.raw_adc!==undefined&&status.raw_adc>=0?status.raw_adc:'—'}</strong></div><div><span>Độ ẩm tương đối</span><strong>{status.sample_fresh&&status.moisture_percent!=null?`${Math.round(status.moisture_percent)}%`:'Chưa có số đo hợp lệ'}</strong></div><div><span>Mẫu đo</span><strong>{status.sample_age_ms!==undefined?`${Math.round(status.sample_age_ms/100)/10}s trước`:'chưa báo'}</strong></div></div>
 <p>{status.calibrated?'Đã hiệu chuẩn': 'Chưa hiệu chuẩn'} · {status.commissioned?'Đã commissioning':'Chưa commissioning'} · Chế độ {status.mode||'chưa báo'}</p>
 {status.raw_adc===0||status.raw_adc===4095?<p role="alert">ADC ở giới hạn đo. Kiểm tra nguồn 3V3, GND và chân AOUT; không lưu mốc này.</p>:null}
 <ol><li>Ngắt nguồn van. Giữ Setup 3 giây để mở cấu hình.</li><li>Để phần đầu dò trong môi trường khô tham chiếu, chờ ADC ổn định rồi lấy mốc khô.</li><li>Đặt phần đầu dò trong đất ướt tham chiếu, chờ ADC ổn định rồi lấy mốc ướt. Giữ phần mạch điện và đầu nối khô.</li><li>Giữ nút Setup trong lúc nhấn Lưu hiệu chuẩn.</li></ol>
 <div className="sensor-captures"><div><button className="secondary" disabled={busy||!status.setup_active} onClick={()=>capture('dry')}>Lấy mốc khô</button><p>Mốc khô: <strong>{dry??'chưa đo'}</strong></p></div><div><button className="secondary" disabled={busy||!status.setup_active} onClick={()=>capture('wet')}>Lấy mốc ướt</button><p>Mốc ướt: <strong>{wet??'chưa đo'}</strong></p></div></div>
 {dry!==null&&wet!==null&&!validCalibration(dry,wet)&&<p role="alert">Hai mốc quá gần nhau hoặc ngoài dải. Kiểm tra cảm biến và đo lại; không dùng giá trị phỏng đoán.</p>}
 <label className="wifi-checkbox"><input type="checkbox" checked={safe} onChange={e=>setSafe(e.target.checked)}/> Tôi đã ngắt nguồn van và xác nhận hiệu chuẩn từ số đo thực tế.</label>
 <button disabled={busy||!status.setup_active||!safe||!validCalibration(dry,wet)} onClick={save}>Lưu hiệu chuẩn vào ESP32</button>
 {saved&&<p role="status">ESP32 đã xác nhận lưu. Số đo cập nhật trong vài giây, giữ DISABLED và chưa commissioning.</p>}
 </>}
 {status&&<WateringConfig status={status} busy={busy} prepareRecovery={prepareRecovery} confirmRecovery={confirmRecovery} request={request} run={run} onStatus={onStatus}/>}
 <small>Hiệu chuẩn qua USB hoạt động khi MQTT mất kết nối. Chỉ số 0–100% là tương đối theo hai mốc, không phải hàm lượng nước tuyệt đối. Lưu hiệu chuẩn giữ khóa an toàn và ngân sách tưới; không mở van.</small></section>;
}
