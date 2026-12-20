import {test,expect} from '../../apps/web/node_modules/@playwright/test';
import {readFileSync} from 'node:fs';
const accounts=JSON.parse(readFileSync(process.env.H2T_FLASH_E2E_FILE||'/private/tmp/h2t-flash-e2e.json','utf8'));

test('Hiệu chuẩn qua USB khi MQTT offline, giữ DISABLED và không gửi mốc lên cloud',async({page,context})=>{
 const a=accounts.blocked;expect((await context.request.post('/api/v1/auth/login',{data:{email:a.email,password:a.password}})).status()).toBe(200);
 await page.addInitScript(()=>{
  let controller:ReadableStreamDefaultController<Uint8Array>;
  const state:Record<string,unknown>={hardware_id:'ESP32C3-A012ADBA2010',soil_pin:0,board_id:'esp32-c3-super-mini',setup_pin:4,label:'Cây Lộc Vừng',telemetry_seconds:60,setup_active:true,paired:true,ssid:'LocalWiFi',wifi:'Đã kết nối',mqtt:false,mqtt_state:-2,mqtt_host:'sg.h2t.dev',mqtt_port:8883,mqtt_diagnostic:'Chưa kết nối MQTT; kiểm tra TCP 8883, DNS, TLS và broker',clock_synced:true,sensor_supported:true,sample_fresh:true,raw_adc:3000,calibrated:false,commissioned:false,mode:'DISABLED',moisture_percent:null};
  (window as unknown as {sensorState:Record<string,unknown>;sensorWrites:Record<string,unknown>[]}).sensorState=state;
  (window as unknown as {sensorWrites:Record<string,unknown>[]}).sensorWrites=[];
  const port={open:async()=>{},setSignals:async()=>{},close:async()=>{},readable:new ReadableStream({start(c){controller=c;}}),writable:new WritableStream({write(chunk){
   const r=JSON.parse(new TextDecoder().decode(chunk));let body:Record<string,unknown>={};
   if(r.method==='status')body=state;
   if(r.method==='calibrate_sensor'){
    (window as unknown as {sensorWrites:Record<string,unknown>[]}).sensorWrites.push(r);
    state.calibrated=true;state.dry_adc=r.dry_adc;state.wet_adc=r.wet_adc;state.moisture_percent=100;
    body={saved:true,mode:'DISABLED',commissioned:false};
   }
   controller.enqueue(new TextEncoder().encode(JSON.stringify({...body,id:r.id,protocol:'h2t-setup-v1'})+'\n'));
  }})};Object.defineProperty(navigator,'serial',{value:{requestPort:async()=>port},configurable:true});
 });
 const bodies:string[]=[];page.on('request',r=>{if(r.url().includes('/api/'))bodies.push(r.postData()||'');});
 await page.goto('/setup#calibration');await page.getByRole('button',{name:'Chọn cổng USB',exact:true}).click();
 const panel=page.locator('#calibration');await expect(panel).toContainText('3000');await expect(panel).toContainText('Chưa hiệu chuẩn');
 await panel.getByRole('button',{name:'Lấy mốc khô'}).click();await expect(panel).toContainText('Mốc khô: 3000');
 await page.evaluate(()=>{(window as unknown as {sensorState:Record<string,unknown>}).sensorState.raw_adc=1200;});
 await panel.getByRole('button',{name:'Lấy mốc ướt'}).click();await expect(panel).toContainText('Mốc ướt: 1200');
 const save=panel.getByRole('button',{name:'Lưu hiệu chuẩn vào ESP32'});await expect(save).toBeDisabled();await panel.getByRole('checkbox').check();await save.click();
 await expect(panel.getByRole('status')).toContainText('ESP32 đã xác nhận lưu');await expect(panel).toContainText('100%');await expect(panel).toContainText('Chế độ DISABLED');
 const writes=await page.evaluate(()=>(window as unknown as {sensorWrites:Record<string,unknown>[]}).sensorWrites);expect(writes).toHaveLength(1);expect(writes[0]).toMatchObject({method:'calibrate_sensor',dry_adc:3000,wet_adc:1200});expect(writes[0]).not.toHaveProperty('mode');expect(bodies.join(' ')).not.toContain('dry_adc');
 await panel.screenshot({path:'../../docs/verification/sensor-calibration-desktop.png',animations:'disabled'});
 await page.setViewportSize({width:390,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);await panel.screenshot({path:'../../docs/verification/sensor-calibration-mobile.png',animations:'disabled'});
 await page.evaluate(()=>{(window as unknown as {sensorState:Record<string,unknown>}).sensorState.setup_active=false;});
 await page.getByRole('button',{name:'Cập nhật trạng thái',exact:true}).click();await expect(save).toBeDisabled();
});
