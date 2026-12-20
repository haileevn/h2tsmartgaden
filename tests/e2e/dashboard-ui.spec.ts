import {test,expect,type Page} from '../../apps/web/node_modules/@playwright/test';

// Browser-only fixtures. No USB, broker, production API or valve is accessed.
async function mockApi(page:Page,{admin=false,signedIn=true,configure=false}={}) {
 await page.route('**/api/v1/**',async route=>{
  const path=new URL(route.request().url()).pathname.replace('/api/v1','');
  if(!signedIn)return route.fulfill({status:401,json:{detail:path==='/auth/login'?'Email hoặc mật khẩu không đúng':'Cần đăng nhập'}});
  if(path==='/tenants')return route.fulfill({json:[{id:'tenant-ui-a',name:'Khu vườn kiểm thử A'}]});
  if(path==='/firmware/access')return route.fulfill(admin?{json:{allowed:true,can_manage:true}}:{status:403,json:{detail:'Chưa có quyền flash'}});
  if(path==='/auth/me')return route.fulfill({json:{id:'user-ui',name:'Người dùng kiểm thử',email:'ui@example.test',platform_role:admin?'PLATFORM_ADMIN':null,can_configure_devices:admin||configure}});
  if(path==='/auth/sessions')return route.fulfill({json:[]});
  if(path==='/auth/profile')return route.fulfill({json:{ok:true}});
  if(path==='/dashboard')return route.fulfill({json:{houses:[{id:'house-a',name:'Nhà thử nghiệm'}],zones:[{id:'zone-a',house_id:'house-a',name:'Ban công'}],plants:[{id:'plant-a',house_id:'house-a',zone_id:'zone-a',name:'Cây Lộc Vừng'}],devices:[{id:'device-a',plant_id:'plant-a',code:'H2T-SP-189352DFE6B64DEE8B7D8AA6F4DAB0D7',hardware_id:'ESP32C3-A012ADBA2010',mode:'DISABLED',moisture:4,calibrated:true,commissioned:false}],approvals:[],tasks:[],commands:[],sessions:[]}});
  return route.fulfill({json:{ok:true}});
 });
}
async function fits(page:Page) {
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();
}

test('Guest sign-in errors appear in a dismissible toast without device tools',async({page})=>{
 await mockApi(page,{signedIn:false});await page.goto('/');
 await expect(page.getByRole('link',{name:/firmware|Cấu hình thiết bị/i})).toHaveCount(0);
 await page.getByLabel('Email',{exact:true}).fill('ui@example.test');await page.getByLabel('Mật khẩu',{exact:true}).fill('incorrect-test-password');
 await page.getByRole('button',{name:'Đăng nhập',exact:true}).click();
 await expect(page.getByRole('alert').filter({hasText:'Email hoặc mật khẩu không đúng'})).toBeVisible();
 await page.getByRole('button',{name:'Đóng thông báo'}).click();await expect(page.locator('.h2t-toast')).toHaveCount(0);
});

test('Ordinary user cards and menu fit mobile without admin links',async({page})=>{
 await mockApi(page);await page.setViewportSize({width:390,height:844});await page.goto('/');
 await expect(page.getByRole('heading',{name:'Cây Lộc Vừng'})).toBeVisible();
 await expect(page.locator('a[href^="/setup"],a[href="/flash"],a[href="/firmware"]')).toHaveCount(0);
 await page.getByRole('button',{name:'Mở menu',exact:true}).click();
 await expect(page.getByRole('button',{name:'Công cụ quản trị thiết bị'})).toHaveCount(0);
 await page.getByRole('button',{name:'Đóng menu',exact:true}).click();
 await expect(page.getByRole('button',{name:'Mở menu',exact:true})).toHaveAttribute('aria-expanded','false');
 await fits(page);await page.screenshot({path:'../../docs/verification/ui-cards-garden-mobile.png',fullPage:true,animations:'disabled'});
 await page.getByRole('button',{name:'Mở chức năng Thiết bị',exact:true}).click();
 await expect(page.locator('.device-card')).toBeVisible();
 for(const width of [320,390,768,1440]){await page.setViewportSize({width,height:900});await fits(page);}
});

test('Admin has device tool cards on desktop and mobile',async({page})=>{
 await mockApi(page,{admin:true});await page.goto('/');
 await page.getByRole('button',{name:'Công cụ quản trị thiết bị'}).click();
 const tools=page.getByRole('region',{name:'Công cụ quản trị thiết bị'});
 await expect(tools.getByRole('link')).toHaveCount(4);
 await fits(page);await page.screenshot({path:'../../docs/verification/ui-cards-admin-desktop.png',fullPage:true,animations:'disabled'});
 await page.setViewportSize({width:390,height:844});await fits(page);
 await page.getByRole('button',{name:'Mở menu',exact:true}).click();await page.keyboard.press('Escape');
 await expect(page.getByRole('button',{name:'Mở menu',exact:true})).toHaveAttribute('aria-expanded','false');
 await page.screenshot({path:'../../docs/verification/ui-cards-admin-mobile.png',fullPage:true,animations:'disabled'});
});

test('Account save uses a toast above mobile navigation and a close button',async({page})=>{
 await mockApi(page);await page.setViewportSize({width:390,height:844});await page.goto('/account');
 await page.getByRole('button',{name:'Lưu hồ sơ',exact:true}).click();
 await expect(page.getByRole('status')).toContainText('Đã cập nhật hồ sơ');
 await fits(page);const toast=await page.getByRole('status').boundingBox();expect(toast!.y+toast!.height).toBeLessThan(844-65);
 await page.screenshot({path:'../../docs/verification/ui-toast-mobile.png',fullPage:true,animations:'disabled'});
 await page.getByRole('button',{name:'Đóng thông báo'}).click();await expect(page.getByRole('status')).toHaveCount(0);
});

test('Setup hides USB and configuration forms from guests and ordinary members',async({page})=>{
 await mockApi(page);await page.goto('/setup');await expect(page.getByRole('heading',{name:'Cấu hình thiết bị dành cho quản trị viên'})).toBeVisible();
 await expect(page.getByRole('button',{name:'Chọn cổng USB'})).toHaveCount(0);await expect(page.locator('form')).toHaveCount(0);await fits(page);
});
