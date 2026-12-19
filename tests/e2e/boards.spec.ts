import {test,expect} from '../../apps/web/node_modules/@playwright/test';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const accounts=JSON.parse(readFileSync(process.env.H2T_FLASH_E2E_FILE||'/private/tmp/h2t-flash-e2e.json','utf8'));
const boards=JSON.parse(readFileSync('../../firmware/boards.json','utf8')) as {id:string;name:string;chip:string;chip_id:number;flash_bytes:number;pins:{soil_adc:number;valve:number;setup_button:number;oled_sda:number;oled_scl:number;status_led:number}}[];
test.beforeEach(async({context})=>{const a=accounts.granted;expect((await context.request.post('/api/v1/auth/login',{data:{email:a.email,password:a.password}})).status()).toBe(200)});

test('Chọn cả bốn board, firmware thật và sơ đồ đúng GPIO',async({page,context})=>{
 const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));await page.goto('/flash');const select=page.getByLabel('Chọn dòng ESP32');await expect(select).toBeEnabled();await expect(select.locator('option')).toHaveCount(4);
 for(const board of boards){
  await select.selectOption(board.id);await expect(page.getByRole('heading',{name:`Sơ đồ kết nối · ${board.chip}`,exact:true})).toBeVisible();await expect(page.getByText('Đang tải thông tin gói…')).toHaveCount(0);
  const image=page.getByRole('img',{name:`Sơ đồ ${board.chip}: cảm biến GPIO${board.pins.soil_adc}, MOSFET GPIO${board.pins.valve}, nút cài đặt GPIO${board.pins.setup_button}, OLED SDA GPIO${board.pins.oled_sda}, SCL GPIO${board.pins.oled_scl}, LED driver GPIO${board.pins.status_led}`});await expect(image).toBeVisible();
  const response=await context.request.get(`/api/v1/firmware/manifest?board_id=${board.id}`);expect(response.status()).toBe(200);const manifest=await response.json();expect(manifest.chip_id).toBe(board.chip_id);expect(manifest.flash_bytes).toBe(board.flash_bytes);expect(manifest.pins).toMatchObject(board.pins);
  for(const file of manifest.files){const result=await context.request.get(file.url);expect(result.status()).toBe(200);expect(result.headers()['cache-control']).toContain('private');const bytes=await result.body();expect(createHash('sha256').update(bytes).digest('hex')).toBe(file.sha256);if(file.name==='firmware.bin'||file.name==='bootloader.bin')expect(bytes.readUInt16LE(12)).toBe(board.chip_id);}
 }
 await page.getByRole('button',{name:'Cảm biến',exact:true}).click();await expect(page.getByRole('button',{name:'Cảm biến',exact:true})).toHaveAttribute('aria-pressed','true');
 const download=page.waitForEvent('download');await page.getByRole('button',{name:'Tải sơ đồ SVG'}).click();const saved=await download;expect(saved.suggestedFilename()).toBe('h2t-wiring-esp32-s3-devkitc-n8.svg');const svg=readFileSync((await saved.path())!,'utf8');expect(svg).toContain('ESP32-S3');expect(svg).toContain('GPIO16');expect(svg).not.toContain('opacity="0.16"');
 await page.getByRole('button',{name:'Toàn bộ',exact:true}).click();
 await page.emulateMedia({media:'print'});await expect(page.locator('.flash-layout')).toBeHidden();await expect(page.getByRole('heading',{name:'Sơ đồ kết nối · ESP32-S3',exact:true})).toBeVisible();await page.emulateMedia({media:'screen'});
 await page.screenshot({path:'../../docs/verification/flash-multiboard-desktop.png',fullPage:true,animations:'disabled'});
 await page.setViewportSize({width:390,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();await page.screenshot({path:'../../docs/verification/flash-multiboard-mobile.png',fullPage:true,animations:'disabled'});expect(errors).toEqual([]);
});

test('Đổi board khi đang tải không dùng gói cũ; tài khoản chưa cấp quyền vẫn bị chặn',async({page,context,browser})=>{
 await page.goto('/flash');await page.getByLabel('Chọn dòng ESP32').selectOption('esp32-devkit-v1');await page.getByLabel('Chọn dòng ESP32').selectOption('esp32-s3-devkitc-n8');
 await expect(page.getByRole('heading',{name:'Sơ đồ kết nối · ESP32-S3',exact:true})).toBeVisible();await expect(page.getByText('Đang tải thông tin gói…')).toHaveCount(0);await expect(page.getByText('8 MB',{exact:true})).toBeVisible();
 const blocked=await browser.newContext();const a=accounts.blocked;expect((await blocked.request.post('/api/v1/auth/login',{data:{email:a.email,password:a.password}})).status()).toBe(200);
 expect((await blocked.request.get('/api/v1/firmware/boards')).status()).toBe(403);
 for(const board of boards){const r=await context.request.get(`/api/v1/firmware/manifest?board_id=${board.id}`);const m=await r.json();expect((await blocked.request.get(m.files[0].url)).status()).toBe(403);}
 await blocked.close();
});
