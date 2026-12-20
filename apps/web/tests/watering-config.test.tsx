import React from "react";
import {afterEach,expect,it,vi} from "vitest";
import {cleanup,fireEvent,render,screen,waitFor} from "@testing-library/react";
import WateringConfig from "../components/watering-config";
import type {DeviceStatus} from "../lib/setup-device";

afterEach(cleanup);
const status={hardware_id:"ESP32C3-A012ADBA2010",watering_supported:true,setup_active:true,calibrated:true,sample_fresh:true,mode:"DISABLED",dry_adc:3000,wet_adc:1200} as DeviceStatus;
it("requires updated firmware and physical commissioning confirmation before enabling",()=>{
 const props={status:{...status,watering_supported:false},safe:true,busy:false,request:vi.fn(),run:async(fn:()=>Promise<void>)=>fn(),onStatus:vi.fn()};
 const {rerender}=render(<WateringConfig {...props}/>);
 expect(screen.queryByRole("button",{name:"Lưu cấu hình vận hành"})).toBeNull();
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
 render(<WateringConfig status={status} safe={true} busy={false} request={request} run={async fn=>fn()} onStatus={()=>{}}/>);
 fireEvent.change(screen.getByLabelText("Chế độ"),{target:{value:"SEMI_AUTO"}});
 fireEvent.change(screen.getByLabelText("Pulse mở van (giây)"),{target:{value:"5"}});
 fireEvent.click(screen.getByRole("checkbox",{name:/Tôi đã kiểm tra/}));
 fireEvent.click(screen.getByRole("button",{name:"Lưu cấu hình vận hành"}));
 await screen.findByText(/Đã lưu cấu hình SEMI_AUTO, chờ áp dụng/);
 expect(writes).toHaveLength(1);expect(writes[0].method).toBe("configure_watering");
 expect(writes[0].config).toMatchObject({irrigation_mode:"SEMI_AUTO",pulse_seconds:5,offline_auto_enabled:false});
 expect(writes[0]).not.toHaveProperty("dry_adc");expect(writes[0]).not.toHaveProperty("wet_adc");
});
it("does not write to a different USB device or accept an unconfirmed ACK",async()=>{
 const writes=vi.fn();const errors:string[]=[];
 const request=async<T,>(method:string)=>method==="status"?({...status,hardware_id:"ESP32C3-OTHER"} as T):(writes(),{saved:true} as T);
 render(<WateringConfig status={status} safe={true} busy={false} request={request} run={async fn=>{try{await fn();}catch(e){errors.push((e as Error).message);}}} onStatus={()=>{}}/>);
 fireEvent.click(screen.getByRole("button",{name:"Lưu cấu hình vận hành"}));
 await waitFor(()=>expect(errors).toHaveLength(1));expect(writes).not.toHaveBeenCalled();
});
