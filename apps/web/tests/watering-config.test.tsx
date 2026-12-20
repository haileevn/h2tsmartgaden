import React from "react";
import {afterEach,expect,it,vi} from "vitest";
import {cleanup,fireEvent,render,screen,waitFor} from "@testing-library/react";
import WateringConfig from "../components/watering-config";
import type {DeviceStatus} from "../lib/setup-device";

afterEach(cleanup);
const status={hardware_id:"ESP32C3-A012ADBA2010",watering_supported:true,setup_active:true,calibrated:true,sample_fresh:true,mode:"DISABLED",dry_adc:3000,wet_adc:1200} as DeviceStatus;
it("requires updated firmware and physical commissioning confirmation before enabling",()=>{
 const props={status:{...status,watering_supported:false},busy:false,request:vi.fn(),run:async(fn:()=>Promise<void>)=>fn(),onStatus:vi.fn()};
 const {rerender}=render(<WateringConfig {...props}/>);
 expect((screen.getByRole("button",{name:"Lưu cấu hình vận hành"}) as HTMLButtonElement).disabled).toBe(true);
 expect(screen.getByText(/Firmware đang kết nối chưa báo hỗ trợ/)).toBeTruthy();
 rerender(<WateringConfig {...props} status={status}/>);
 fireEvent.change(screen.getByLabelText("Chế độ"),{target:{value:"SEMI_AUTO"}});
 expect((screen.getByRole("button",{name:"Lưu cấu hình vận hành"}) as HTMLButtonElement).disabled).toBe(true);
});
it("saves operation through USB using existing calibration and reports pending reboot, not applied",async()=>{
 const writes:Record<string,unknown>[]=[];
 const request=async<T,>(method:string,body?:Record<string,unknown>):Promise<T>=>{
  if(method==="status")return {...status} as T;
  writes.push({method,...body});return {saved:true,commissioned:true,reboot_required:true,mode:"SEMI_AUTO"} as T;
 };
 render(<WateringConfig status={status} busy={false} request={request} run={async fn=>fn()} onStatus={()=>{}}/>);
 fireEvent.change(screen.getByLabelText("Chế độ"),{target:{value:"SEMI_AUTO"}});
 fireEvent.change(screen.getByLabelText("Pulse mở van (giây)"),{target:{value:"5"}});
 fireEvent.click(screen.getByRole("checkbox",{name:/Tôi đã kiểm tra/}));
 fireEvent.click(screen.getByRole("checkbox",{name:/Tôi đã ngắt nguồn 12V/}));
 fireEvent.click(screen.getByRole("button",{name:"Lưu cấu hình vận hành"}));
 await screen.findByText(/Đã lưu cấu hình SEMI_AUTO, chờ áp dụng/);
 expect(writes).toHaveLength(1);expect(writes[0].method).toBe("configure_watering");
 expect(writes[0].config).toMatchObject({irrigation_mode:"SEMI_AUTO",pulse_seconds:5,offline_auto_enabled:false});
 expect(writes[0]).not.toHaveProperty("dry_adc");expect(writes[0]).not.toHaveProperty("wet_adc");
});
it("does not write to a different USB device or accept an unconfirmed ACK",async()=>{
 const writes=vi.fn();const errors:string[]=[];
 const request=async<T,>(method:string)=>method==="status"?({...status,hardware_id:"ESP32C3-OTHER"} as T):(writes(),{saved:true} as T);
 render(<WateringConfig status={status} busy={false} request={request} run={async fn=>{try{await fn();}catch(e){errors.push((e as Error).message);}}} onStatus={()=>{}}/>);
 fireEvent.click(screen.getByRole("checkbox",{name:/Tôi đã ngắt nguồn 12V/}));
 fireEvent.click(screen.getByRole("button",{name:"Lưu cấu hình vận hành"}));
 await waitFor(()=>expect(errors).toHaveLength(1));expect(writes).not.toHaveBeenCalled();
});
it("keeps the saved receipt even if the device disconnects after its ACK",async()=>{
 let acknowledged=false;
 const errors:string[]=[];
 const request=async<T,>(method:string):Promise<T>=>{
  if(acknowledged)throw Error("Thiết bị đã ngắt USB");
  if(method==="status")return status as T;
  acknowledged=true;return {saved:true,commissioned:true,reboot_required:true,mode:"DISABLED"} as T;
 };
 render(<WateringConfig status={status} busy={false} request={request} run={async fn=>{try{await fn();}catch(e){errors.push((e as Error).message);}}} onStatus={()=>{}}/>);
 fireEvent.click(screen.getByRole("checkbox",{name:/Tôi đã ngắt nguồn 12V/}));
 fireEvent.click(screen.getByRole("button",{name:"Lưu cấu hình vận hành"}));
 await screen.findByText(/Đã lưu cấu hình DISABLED, chờ áp dụng/);
 expect(errors).toEqual([]);
});
it("waits for a fresh sample but does not retry the write itself",async()=>{
 let reads=0,writes=0;
 const request=async<T,>(method:string):Promise<T>=>{
  if(method==="status")return {...status,sample_fresh:++reads>1} as T;
  ++writes;return {saved:true,commissioned:true,reboot_required:true,mode:"DISABLED"} as T;
 };
 render(<WateringConfig status={status} busy={false} request={request} run={async fn=>fn()} onStatus={()=>{}}/>);
 fireEvent.click(screen.getByRole("checkbox",{name:/Tôi đã ngắt nguồn 12V/}));
 fireEvent.click(screen.getByRole("button",{name:"Lưu cấu hình vận hành"}));
 await screen.findByText(/Đã lưu cấu hình DISABLED, chờ áp dụng/);
 expect(reads).toBe(2);expect(writes).toBe(1);
});

it("shows the save button and specific requirements with a closed Setup window",()=>{
 render(<WateringConfig status={{...status,setup_active:false,setup_pin:4}} busy={false} request={vi.fn()} run={async fn=>fn()} onStatus={()=>{}}/>);
 expect((screen.getByRole("button",{name:"Lưu cấu hình vận hành"}) as HTMLButtonElement).disabled).toBe(true);
 expect(screen.getByText(/Cửa sổ Setup đang đóng/).textContent).toContain("GPIO4");
 expect(screen.getByText(/Cần xác nhận đã ngắt nguồn 12V/)).toBeTruthy();
});
