import {test,expect} from '../../apps/web/node_modules/@playwright/test';
import {readFileSync} from 'node:fs';
const accounts=JSON.parse(readFileSync(process.env.H2T_FLASH_E2E_FILE||'/private/tmp/h2t-flash-e2e.json','utf8')) as Record<string,{email:string;password:string;tenant_id:string}>;
async function login(context:import('../../apps/web/node_modules/@playwright/test').BrowserContext,kind:string){const a=accounts[kind];expect((await context.request.post('/api/v1/auth/login',{data:{email:a.email,password:a.password}})).status()).toBe(200);}

test('Cấu hình USB, đăng ký định danh và mã ghép thật; Wi-Fi không gửi lên API',async({page,context})=>{
 await login(context,'granted');
 const hardware='ESP32C3-'+Date.now().toString(16).toUpperCase().padStart(12,'0');
 await page.addInitScript(({hardware})=>{
  let controller:ReadableStreamDefaultController<Uint8Array>;
  const status={hardware_id:hardware,server_url:'https://sg.h2t.dev',wifi:'Chưa kết nối',ssid:'',cloud:'Chờ Wi-Fi',code:'',device_id:'',paired:false,setup_active:true,setup_ssid:'H2T-Setup-Test',setup_password:'unique-setup-code',telemetry_seconds:60,mqtt:false,journal_ready:true,label:'H2T Smart Pot',firmware:'H2T V5 · Wi-Fi setup'};
  (window as unknown as {usbWrites:Record<string,unknown>[]}).usbWrites=[];
  const port={open:async()=>{},setSignals:async()=>{},close:async()=>{},
   readable:new ReadableStream({start(c){controller=c;}}),
   writable:new WritableStream({write(chunk){const request=JSON.parse(new TextDecoder().decode(chunk));(window as unknown as {usbWrites:Record<string,unknown>[]}).usbWrites.push(request);
    let body:Record<string,unknown>={};if(request.method==='status')body=status;
    else if(request.method==='factory_identity')body={hardware_id:hardware,factory_secret:'ab'.repeat(32)};
    else if(request.method==='configure'){status.ssid=request.ssid;status.wifi='Đang kết nối';body={saved:true};}
    else if(request.method==='scan')body={networks:[{ssid:'Garden WiFi',rssi:-40}]};
    controller.enqueue(new TextEncoder().encode(JSON.stringify({...body,id:request.id,protocol:'h2t-setup-v1'})+'\n'));
   }})};
  Object.defineProperty(navigator,'serial',{value:{requestPort:async()=>port},configurable:true});
 },{hardware});
 const apiBodies:string[]=[];page.on('request',request=>{if(request.url().includes('/api/'))apiBodies.push(request.postData()||'');});
 const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));
 await page.goto('/setup');await expect(page.getByRole('heading',{name:'Từ USB đến khu vườn.'})).toBeVisible();
 await page.getByRole('button',{name:'Chọn cổng USB',exact:true}).click();await expect(page.getByText(hardware,{exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Đăng ký định danh lần đầu'}).click();await expect(page.getByRole('status')).toContainText('Đã đăng ký định danh');
 await page.getByRole('button',{name:'Tạo mã ghép thiết bị'}).click();await expect(page.getByLabel('Mã ghép thiết bị',{exact:true})).toBeVisible();
 await page.getByLabel('Wi-Fi 2.4 GHz',{exact:true}).fill('Garden WiFi');await page.getByLabel(/^Mật khẩu Wi-Fi/).fill('wifi-private-2026');
 await page.getByRole('button',{name:'Lưu Wi-Fi vào box'}).click();await expect(page.getByRole('status')).toContainText('Đã gửi cấu hình');
 const writes=await page.evaluate(()=>(window as unknown as {usbWrites:Record<string,unknown>[]}).usbWrites);
 const configure=writes.find(r=>r.method==='configure');expect(configure?.wifi_pass).toBe('wifi-private-2026');expect(configure?.pairing_token).toBeTruthy();
 expect(apiBodies.join(' ')).not.toContain('wifi-private-2026');expect(apiBodies.join(' ')).not.toContain('Garden WiFi');
 await page.getByRole('button',{name:'Hiện mật khẩu cài đặt'}).click();await expect(page.getByText('unique-setup-code',{exact:true})).toBeVisible();
 await page.screenshot({path:'../../docs/verification/firmware-studio-desktop.png',fullPage:true,animations:'disabled'});
 await page.setViewportSize({width:390,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();
 await page.screenshot({path:'../../docs/verification/firmware-studio-mobile.png',fullPage:true,animations:'disabled'});
 expect(errors).toEqual([]);
});

test('Tài khoản thường cấu hình Wi-Fi nhưng không mở studio hoặc đăng ký định danh',async({page,context})=>{
 await login(context,'blocked');await page.goto('/setup');await expect(page.getByRole('heading',{name:'Từ USB đến khu vườn.'})).toBeVisible();
 await expect(page.getByRole('button',{name:'Đăng ký định danh lần đầu'})).toHaveCount(0);
 const response=await page.goto('/firmware');expect(response?.status()).toBe(403);
 expect((await context.request.post('/api/v1/firmware/factory-register',{data:{hardware_id:'ESP32C3-123456789ABC',factory_secret:'ab'.repeat(32)}})).status()).toBe(403);
});

test('Dashboard nằm trong firmware hiển thị trạng thái và lưu Wi-Fi',async({page})=>{
 const source=readFileSync('../../firmware/h2t-smart-pot-c3/src/portal_page.h','utf8');const html=source.split('R"HTML(')[1].split(')HTML";')[0];
 const calls:{method:string;data:Record<string,unknown>;key:string|undefined}[]=[];
 await page.route('http://192.168.4.1/**',async route=>{
  const request=route.request(),path=new URL(request.url()).pathname;
  if(path==='/'){await route.fulfill({contentType:'text/html',body:html});return;}
  const method=path.split('/').pop()!;const data=request.postDataJSON();calls.push({method,data,key:request.headers()['x-h2t-key']});
  if(request.headers()['x-h2t-key']!=='local-unique-key'){await route.fulfill({status:403,json:{error:'Mã cài đặt không hợp lệ'}});return;}
  if(method==='status')await route.fulfill({json:{hardware_id:'ESP32C3-AABBCCDDEEFF',wifi:'Đã kết nối',server_url:'https://sg.h2t.dev',cloud:'Đã đăng ký',code:'H2T-SP-TEST',mqtt:true}});
  else if(method==='scan')await route.fulfill({json:{networks:[{ssid:'Garden WiFi',rssi:-50}]}});
  else if(method==='wifi_configure')await route.fulfill({json:{saved:true}});
 });
 await page.goto('http://192.168.4.1/');await page.getByLabel('Mã cài đặt (mật khẩu Wi-Fi H2T-Setup)').fill('wrong');await page.getByRole('button',{name:'Kết nối dashboard'}).click();await expect(page.getByRole('status')).toContainText('Mã cài đặt không hợp lệ');
 await page.getByLabel('Mã cài đặt (mật khẩu Wi-Fi H2T-Setup)').fill('local-unique-key');await page.getByRole('button',{name:'Kết nối dashboard'}).click();await expect(page.getByText('MQTT: Đã kết nối',{exact:false})).toBeVisible();
 await page.getByLabel('Tên Wi-Fi',{exact:true}).fill('Garden WiFi');await page.getByLabel('Mật khẩu Wi-Fi',{exact:true}).fill('private-wifi');await page.getByRole('button',{name:'Lưu và kết nối'}).click();await expect(page.getByRole('status')).toContainText('Đã nhận cấu hình');
 expect(calls.find(c=>c.method==='wifi_configure')?.data.wifi_pass).toBe('private-wifi');
 await page.setViewportSize({width:390,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();await page.screenshot({path:'../../docs/verification/esp32-local-dashboard.png',fullPage:true,animations:'disabled'});
});
