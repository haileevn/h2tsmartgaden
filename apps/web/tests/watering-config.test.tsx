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

const lockedStatus={...status,device_id:"device-a",lock_recovery_supported:true,clock_synced:true,emergency_locked:true,commissioned:true,mode:"AUTO",lock_reason:"PERSISTED_LOCK",setup_pin:4};
it("shows physical recovery confirmations, without silently unlocking or commissioning",()=>{
 const request=vi.fn();render(<WateringConfig status={lockedStatus} busy={false} request={request} run={async fn=>fn()} onStatus={()=>{}}/>);
 expect(screen.getByText(/PERSISTED_LOCK/)).toBeTruthy();
 expect((screen.getByRole("button",{name:"Gỡ khóa an toàn qua USB"}) as HTMLButtonElement).disabled).toBe(true);
 expect(request).not.toHaveBeenCalled();
});
it("requires matching physical USB receipt and cloud completion before enabling config",async()=>{
 const id="b58732f8-1dcd-4a92-859f-a533b0dacb6e";
 let submitted=false;const writes:Record<string,unknown>[]=[];
 const request=async<T,>(method:string,body?:Record<string,unknown>)=>{
  if(method==="status")return (submitted?{...lockedStatus,emergency_locked:false,mode:"DISABLED",commissioned:false,lock_recovery_id:id}:lockedStatus) as T;
  submitted=true;writes.push({method,...body});return {pending:true,recovery_id:id} as T;
 };
 const prepareRecovery=vi.fn(async()=>({recovery_id:id,expires:Date.now()/1000+120}));
 const confirmRecovery=vi.fn(async()=>true);
 render(<WateringConfig status={lockedStatus} busy={false} request={request} prepareRecovery={prepareRecovery} confirmRecovery={confirmRecovery} run={async fn=>fn()} onStatus={()=>{}}/>);
 fireEvent.click(screen.getByRole("checkbox",{name:"Tôi đã ngắt nguồn 12V của van."}));
 fireEvent.click(screen.getByRole("checkbox",{name:/Tôi đã kiểm tra nguyên nhân khóa/}));
 fireEvent.click(screen.getByRole("button",{name:"Gỡ khóa an toàn qua USB"}));
 await screen.findByText(/Đã xác nhận phục hồi USB và server/);
 expect(prepareRecovery).toHaveBeenCalledOnce();expect(confirmRecovery).toHaveBeenCalledWith(id);
 expect(writes).toHaveLength(1);expect(writes[0]).toMatchObject({method:"clear_emergency_lock",recovery_id:id,confirm_valve_power_off:true,confirm_fault_reviewed:true});
 expect((screen.getByLabelText("Chế độ") as HTMLSelectElement).value).toBe("DISABLED");
});
it("does not claim cloud recovery when USB succeeds but MQTT evidence is pending",async()=>{
 const id="b58732f8-1dcd-4a92-859f-a533b0dacb6e";let submitted=false;const errors:string[]=[];
 const request=async<T,>(method:string)=>{
  if(method==="status")return (submitted?{...lockedStatus,emergency_locked:false,mode:"DISABLED",commissioned:false,lock_recovery_id:id}:lockedStatus) as T;
  submitted=true;return {pending:true,recovery_id:id} as T;
 };
 render(<WateringConfig status={lockedStatus} busy={false} request={request} prepareRecovery={async()=>({recovery_id:id,expires:Date.now()/1000+120})} confirmRecovery={async()=>false} run={async fn=>{try{await fn()}catch(e){errors.push((e as Error).message)}}} onStatus={()=>{}}/>);
 fireEvent.click(screen.getByRole("checkbox",{name:"Tôi đã ngắt nguồn 12V của van."}));
 fireEvent.click(screen.getByRole("checkbox",{name:/Tôi đã kiểm tra nguyên nhân khóa/}));
 fireEvent.click(screen.getByRole("button",{name:"Gỡ khóa an toàn qua USB"}));
 await waitFor(()=>expect(screen.getByRole("button",{name:"Kiểm tra đồng bộ phục hồi"})).toBeTruthy());
 expect(errors).toEqual([]);
 expect((screen.getByRole("button",{name:"Lưu cấu hình vận hành"}) as HTMLButtonElement).disabled).toBe(true);
 expect(screen.queryByText(/Đã xác nhận phục hồi USB và server/)).toBeNull();
});

it("keeps the session and lock when firmware rejects a local recovery",async()=>{
 let submitted=false;const errors:string[]=[];
 const confirmRecovery=vi.fn();
 const requestMock=vi.fn(async<T,>(method:string):Promise<T>=>{
  if(method==='clear_emergency_lock'){submitted=true;return {pending:true,recovery_id:'b58732f8-1dcd-4a92-859f-a533b0dacb6e'} as T;}
  return {...lockedStatus,lock_recovery_state:submitted?'FAILED':'IDLE'} as T;
 });
 const request=requestMock as unknown as <T>(method:string,body?:Record<string,unknown>)=>Promise<T>;
 render(<WateringConfig status={lockedStatus} busy={false} request={request} prepareRecovery={async()=>({recovery_id:'b58732f8-1dcd-4a92-859f-a533b0dacb6e',expires:Date.now()/1000+120})} confirmRecovery={confirmRecovery} run={async fn=>{try{await fn();}catch(e){errors.push((e as Error).message);}}} onStatus={()=>{}}/>);
 fireEvent.click(screen.getByRole('checkbox',{name:'Tôi đã ngắt nguồn 12V của van.'}));
 fireEvent.click(screen.getByRole('checkbox',{name:/Tôi đã kiểm tra nguyên nhân khóa/}));
 fireEvent.click(screen.getByRole('button',{name:'Gỡ khóa an toàn qua USB'}));
 await waitFor(()=>expect(errors[0]).toMatch(/ESP32 từ chối phục hồi an toàn/));
 expect(confirmRecovery).not.toHaveBeenCalled();
 expect(requestMock.mock.calls.filter(([method])=>method==='clear_emergency_lock')).toHaveLength(1);
 expect(screen.getByText(/PERSISTED_LOCK/)).toBeTruthy();
});

const pendingStatus={...lockedStatus,emergency_locked:false,mode:'DISABLED',commissioned:false,lock_recovery_pending:true,lock_recovery_id:'old-ticket',lock_recovery_resume_supported:true};
it('rebinds an expired receipt only after new confirmations and keeps saving blocked until MQTT proof',async()=>{
 const id='c58732f8-1dcd-4a92-859f-a533b0dacb6e';const writes:Record<string,unknown>[]=[];let submitted=false,confirmed=false;
 const prepare=vi.fn(async()=>({recovery_id:id,expires:Date.now()/1000+120}));
 const confirm=vi.fn(async(receipt:string)=>{if(receipt!==id)throw Error('Phiếu phục hồi bị hủy hoặc hết hạn. Khóa server vẫn cần kiểm tra.');confirmed=true;return true;});
 const request=async<T,>(method:string,body?:Record<string,unknown>):Promise<T>=>{
  if(method==='status')return {...pendingStatus,lock_recovery_id:submitted?id:'old-ticket',lock_recovery_pending:!confirmed} as T;
  submitted=true;writes.push({method,...body});return {pending:true,recovery_id:id} as T;
 };
 function Harness(){const [current,setCurrent]=React.useState(pendingStatus);return <WateringConfig status={current} busy={false} request={request} prepareRecovery={prepare} confirmRecovery={confirm} run={async fn=>fn()} onStatus={next=>setCurrent(next as typeof pendingStatus)}/>;}
 render(<Harness/>);
 fireEvent.click(screen.getByRole('button',{name:'Kiểm tra đồng bộ phục hồi'}));
 await screen.findByText(/Phiếu phục hồi không còn hiệu lực/);
 const renew=screen.getByRole('button',{name:'Tạo phiếu mới qua USB'}) as HTMLButtonElement;
 expect(renew.disabled).toBe(true);expect(prepare).not.toHaveBeenCalled();
 fireEvent.click(screen.getByRole('checkbox',{name:/Tôi đã ngắt nguồn 12V của van;/}));
 fireEvent.click(screen.getByRole('checkbox',{name:/Tôi đã rà soát lỗi và đồng ý tiếp tục/}));
 expect((screen.getByRole('button',{name:'Lưu cấu hình vận hành'}) as HTMLButtonElement).disabled).toBe(true);
 fireEvent.click(renew);
 await screen.findByText(/Đã xác nhận phục hồi USB và server/);
 expect(writes).toEqual([{method:'clear_emergency_lock',confirm_valve_power_off:true,confirm_fault_reviewed:true,recovery_id:id,expires:expect.any(Number)}]);
 expect(prepare).toHaveBeenCalledOnce();expect(confirm).toHaveBeenLastCalledWith(id);
 expect((screen.getByRole('button',{name:'Lưu cấu hình vận hành'}) as HTMLButtonElement).disabled).toBe(false);
});
it('requires REC2 firmware before renewing a receipt and does not silently create a ticket',async()=>{
 const prepare=vi.fn();
 render(<WateringConfig status={{...pendingStatus,lock_recovery_resume_supported:false}} busy={false} request={vi.fn()} prepareRecovery={prepare} confirmRecovery={async()=>{throw Error('Phiếu phục hồi bị hủy hoặc hết hạn.');}} run={async fn=>fn()} onStatus={()=>{}}/>);
 fireEvent.click(screen.getByRole('button',{name:'Kiểm tra đồng bộ phục hồi'}));
 await screen.findByRole('link',{name:'Nạp firmware REC2'});
 fireEvent.click(screen.getByRole('checkbox',{name:/Tôi đã ngắt nguồn 12V của van;/}));
 fireEvent.click(screen.getByRole('checkbox',{name:/Tôi đã rà soát lỗi và đồng ý tiếp tục/}));
 expect((screen.getByRole('button',{name:'Tạo phiếu mới qua USB'}) as HTMLButtonElement).disabled).toBe(true);
 expect(prepare).not.toHaveBeenCalled();
});
it('checks USB identity before requesting a new recovery ticket',async()=>{
 const prepare=vi.fn(),errors:string[]=[];
 const request=async<T,>():Promise<T>=>({...pendingStatus,hardware_id:'OTHER-BOARD'} as T);
 render(<WateringConfig status={pendingStatus} busy={false} request={request} prepareRecovery={prepare} confirmRecovery={async()=>{throw Error('Phiếu phục hồi bị hủy hoặc hết hạn.');}} run={async fn=>{try{await fn();}catch(e){errors.push((e as Error).message);}}} onStatus={()=>{}}/>);
 fireEvent.click(screen.getByRole('button',{name:'Kiểm tra đồng bộ phục hồi'}));
 await screen.findByText(/Phiếu phục hồi không còn hiệu lực/);
 fireEvent.click(screen.getByRole('checkbox',{name:/Tôi đã ngắt nguồn 12V của van;/}));
 fireEvent.click(screen.getByRole('checkbox',{name:/Tôi đã rà soát lỗi và đồng ý tiếp tục/}));
 fireEvent.click(screen.getByRole('button',{name:'Tạo phiếu mới qua USB'}));
 await waitFor(()=>expect(errors[0]).toContain('Thiết bị USB đã thay đổi'));
 expect(prepare).not.toHaveBeenCalled();
});
