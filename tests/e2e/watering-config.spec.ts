import {test,expect} from '../../apps/web/node_modules/@playwright/test';
import {readFileSync} from 'node:fs';
const accounts=JSON.parse(readFileSync(process.env.H2T_FLASH_E2E_FILE||'/private/tmp/h2t-flash-e2e.json','utf8'));

test('USB cấu hình tưới từ hiệu chuẩn đã lưu, chờ reboot và không gửi lệnh mở van',async({page,context})=>{
 const a=accounts.blocked;expect((await context.request.post('/api/v1/auth/login',{data:{email:a.email,password:a.password}})).status()).toBe(200);
 await page.addInitScript(()=>{
  let controller:ReadableStreamDefaultController<Uint8Array>;
  const writes:Record<string,unknown>[]=[];(window as unknown as {wateringWrites:Record<string,unknown>[]}).wateringWrites=writes;
  const state={hardware_id:'ESP32C3-A012ADBA2010',soil_pin:0,setup_pin:4,watering_supported:true,sensor_supported:true,calibrated:true,commissioned:false,sample_fresh:true,sample_age_ms:400,raw_adc:2900,moisture_percent:4,dry_adc:3000,wet_adc:1200,setup_active:true,mode:'DISABLED',paired:true,label:'Cây Lộc Vừng',telemetry_seconds:60,wifi:'Đã kết nối',mqtt:false};
  const port={open:async()=>{},setSignals:async()=>{},close:async()=>{},readable:new ReadableStream({start(c){controller=c;}}),writable:new WritableStream({write(chunk){
   const r=JSON.parse(new TextDecoder().decode(chunk));let reply:Record<string,unknown>={};
   if(r.method==='status')reply=state;
   else {writes.push(r);if(r.method==='configure_watering')reply={saved:true,reboot_required:true,commissioned:true,mode:r.config.irrigation_mode};}
   controller.enqueue(new TextEncoder().encode(JSON.stringify({...reply,id:r.id,protocol:'h2t-setup-v1'})+'\n'));
  }})};Object.defineProperty(navigator,'serial',{value:{requestPort:async()=>port},configurable:true});
 });
 const apiBodies:string[]=[];page.on('request',r=>{if(r.url().includes('/api/'))apiBodies.push(r.postData()||'');});
 await page.goto('/setup#watering');await page.getByRole('button',{name:'Chọn cổng USB',exact:true}).click();
 const section=page.locator('#watering');await expect(section).toContainText('Cấu hình tưới và đo lại');
 await section.getByLabel('Chế độ',{exact:true}).selectOption('SEMI_AUTO');
 await section.getByLabel('Ngưỡng bắt đầu (%)',{exact:true}).fill('40');
 await section.getByLabel('Mục tiêu dừng (%)',{exact:true}).fill('70');
 await section.getByLabel('Pulse mở van (giây)',{exact:true}).fill('5');
 await expect(section.getByRole('button',{name:'Lưu cấu hình vận hành'})).toBeDisabled();
 await page.getByRole('checkbox',{name:'Tôi đã ngắt nguồn van và xác nhận hiệu chuẩn từ số đo thực tế.'}).check();
 await section.getByRole('checkbox',{name:/Tôi đã kiểm tra an toàn vật lý/}).check();
 await section.getByRole('button',{name:'Lưu cấu hình vận hành'}).click();
 await expect(section.getByRole('status')).toContainText('chờ áp dụng');
 await expect(page.locator('#calibration')).toContainText('Chế độ DISABLED');
 const writes=await page.evaluate(()=>(window as unknown as {wateringWrites:Record<string,unknown>[]}).wateringWrites);
 expect(writes).toHaveLength(1);expect(writes[0]).toMatchObject({method:'configure_watering',config:{irrigation_mode:'SEMI_AUTO',start_threshold:40,target_moisture:70,pulse_seconds:5,offline_auto_enabled:false}});
 expect(apiBodies.join(' ')).not.toContain('pulse_seconds');
 await page.setViewportSize({width:390,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 await section.screenshot({path:'../../docs/verification/watering-config-mobile.png',animations:'disabled'});
});
