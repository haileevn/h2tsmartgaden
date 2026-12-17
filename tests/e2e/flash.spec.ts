import { test, expect } from "../../apps/web/node_modules/@playwright/test";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import type { BrowserContext } from "../../apps/web/node_modules/@playwright/test";
const accounts=JSON.parse(readFileSync(process.env.H2T_FLASH_E2E_FILE||"/private/tmp/h2t-flash-e2e.json","utf8")) as Record<string,{email:string;password:string;user_id:string}>;
async function login(context:BrowserContext,kind:string){const account=accounts[kind];const response=await context.request.post("/api/v1/auth/login",{data:{email:account.email,password:account.password}});expect(response.status()).toBe(200)}

test.describe("Tài khoản được admin cấp quyền",()=>{
 test.beforeEach(async({context})=>login(context,"granted"));

// Browser automation substitutes only the USB chooser. No test opens physical USB.
test("Trang nạp riêng có firmware thật và bảo toàn vùng NVS",async({page,context})=>{
 const errors:string[]=[];page.on("pageerror",error=>errors.push(error.message));
 const response=await page.goto("/flash");expect(response?.status()).toBe(200);
 expect(response?.headers()["permissions-policy"]).toContain("serial=(self)");
 await expect(page.getByRole("heading",{name:"Kết nối thiết bị",exact:true})).toBeVisible();
 await expect(page.getByText("Đang tải thông tin gói…")).toHaveCount(0);
 await expect(page.getByRole("button",{name:/Nạp H2T Firmware/})).toBeDisabled();
 await expect(page.getByRole("checkbox")).toHaveCount(3);
 await page.getByText("Xem bốn tệp trong gói").click();
 const manifestResponse=await context.request.get("/api/v1/firmware/manifest");expect(manifestResponse.status()).toBe(200);expect(manifestResponse.headers()["cache-control"]).toContain("no-store");
 const manifest=await manifestResponse.json();expect(manifest.chip).toBe("ESP32-C3");expect(manifest.erase_all).toBe(false);expect(manifest.files).toHaveLength(4);
 for(const file of manifest.files){const binary=await context.request.get(file.url);expect(binary.ok()).toBeTruthy();const data=await binary.body();expect(data.length).toBe(file.size);expect(createHash("sha256").update(data).digest("hex")).toBe(file.sha256);expect(file.address>=0xe000||file.address+file.size<=0x9000).toBeTruthy();}
 await page.screenshot({path:"../../docs/verification/flash-desktop.png",fullPage:true,animations:"disabled"});
 await page.setViewportSize({width:390,height:844});expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();
 await page.screenshot({path:"../../docs/verification/flash-mobile.png",fullPage:true,animations:"disabled"});
 expect(errors).toEqual([]);
});

test("Hủy chọn USB có thông báo và không bắt đầu nạp",async({page})=>{
 await page.addInitScript(()=>{const serial=new EventTarget();Object.assign(serial,{requestPort:async()=>{throw new DOMException("Cancelled by test","NotFoundError")}});Object.defineProperty(navigator,"serial",{value:serial,configurable:true})});
 await page.goto("/flash");const select=page.getByRole("button",{name:"Chọn cổng USB",exact:true});await expect(select).toBeEnabled();await select.click();
 await expect(page.getByText(/Bạn chưa chọn cổng USB/)).toBeVisible();await expect(page.getByRole("button",{name:/Nạp H2T Firmware/})).toBeDisabled();await expect(page.getByText("Firmware đã được nạp và xác minh")).toHaveCount(0);
});

test("Thư viện esptool tải trong trình duyệt và xử lý cổng đang bận",async({page})=>{
 const errors:string[]=[];page.on("pageerror",error=>errors.push(error.message));
 await page.addInitScript(()=>{const serial=new EventTarget();const port={getInfo:()=>({usbVendorId:0x303a,usbProductId:0x1001}),open:async()=>{throw new DOMException("Test port is busy","NetworkError")},close:async()=>{},readable:null,writable:null};Object.assign(serial,{requestPort:async()=>port});Object.defineProperty(navigator,"serial",{value:serial,configurable:true})});
 await page.goto("/flash");const select=page.getByRole("button",{name:"Chọn cổng USB",exact:true});await expect(select).toBeEnabled();await select.click();
 await expect(page.getByText(/Không mở được cổng USB/)).toBeVisible({timeout:15000});await expect(page.getByRole("button",{name:/Nạp H2T Firmware/})).toBeDisabled();expect(errors).toEqual([]);
});

test("Trình duyệt thiếu Web Serial được hướng dẫn rõ",async({page})=>{
 await page.addInitScript(()=>{Object.defineProperty(navigator,"serial",{value:undefined,configurable:true})});
 await page.goto("/flash");await expect(page.getByText("Trình duyệt này chưa hỗ trợ Web Serial")).toBeVisible();await expect(page.getByRole("button",{name:"Chọn cổng USB",exact:true})).toBeDisabled();
});

});

test("Khách và tài khoản chưa được cấp quyền không truy cập được",async({page,context,request})=>{
 const manifest=await request.get("/api/v1/firmware/manifest");expect(manifest.status()).toBe(401);
 await page.goto("/flash");await expect(page).toHaveURL(/\/\?next=%2Fflash/);
 await login(context,"blocked");const response=await page.goto("/flash");expect(response?.status()).toBe(403);await expect(page.getByRole("heading",{name:"Chưa được cấp quyền flash"})).toBeVisible();
 expect((await context.request.get("/api/v1/firmware/manifest")).status()).toBe(403);
 expect([403,404]).toContain((await context.request.get("/firmware/h2t-smart-pot-c3/manifest.json")).status());
 expect((await context.request.put(`/api/v1/platform/users/${accounts.blocked.user_id}/flash-access`,{data:{enabled:true}})).status()).toBe(403);
});

test("Admin cấp rồi thu hồi quyền qua giao diện",async({page,context,browser})=>{
 await login(context,"blocked");
 const adminContext=await browser.newContext();await login(adminContext,"admin");const admin=await adminContext.newPage();
 await admin.goto("/platform");await expect(admin.getByRole("heading",{name:/Quyền nạp firmware theo tài khoản/})).toBeVisible();
 await admin.getByLabel("Tìm tài khoản flash").fill(accounts.blocked.email);await admin.getByRole("button",{name:"Tìm",exact:true}).click();
 const grant=admin.getByRole("button",{name:`Cấp quyền flash cho ${accounts.blocked.email}`,exact:true});await expect(grant).toBeVisible();await grant.click();
 await expect(admin.getByRole("status").filter({hasText:"Đã cấp quyền flash"})).toBeVisible();
 let response=await page.goto("/flash");expect(response?.status()).toBe(200);await expect(page.getByRole("heading",{name:"Kết nối thiết bị",exact:true})).toBeVisible();
 const manifest=await context.request.get("/api/v1/firmware/manifest");expect(manifest.status()).toBe(200);const data=await manifest.json();
 await admin.getByRole("button",{name:`Thu hồi quyền flash cho ${accounts.blocked.email}`,exact:true}).click();await expect(admin.getByRole("status").filter({hasText:"Đã thu hồi"})).toBeVisible();
 expect((await context.request.get(data.files[0].url)).status()).toBe(403);
 expect((await context.request.post("/api/v1/firmware/authorize",{data:{release_id:data.release_id}})).status()).toBe(403);
 response=await page.reload();expect(response?.status()).toBe(403);await expect(page.getByRole("heading",{name:"Chưa được cấp quyền flash"})).toBeVisible();
 await adminContext.close();
});
