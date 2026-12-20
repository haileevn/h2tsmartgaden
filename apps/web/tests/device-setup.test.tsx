import React from 'react';
import {act,cleanup,fireEvent,render,screen} from '@testing-library/react';
import {afterEach,beforeEach,expect,it,vi} from 'vitest';
import type {DeviceStatus} from '../lib/setup-device';
const usb=vi.hoisted(()=>({request:vi.fn(),open:vi.fn(async()=>{}),close:vi.fn(async()=>{})}));
vi.mock('../lib/setup-device',()=>({SetupDevice:class {
 open=usb.open;close=usb.close;request=usb.request;
}}));
import DeviceSetup from '../components/device-setup';
const id='b58732f8-1dcd-4a92-859f-a533b0dacb6e';
const state={hardware_id:'ESP32C3-A012ADBA2010',device_id:'device-a',paired:true,sensor_supported:true,watering_supported:true,lock_recovery_supported:true,emergency_locked:true,lock_reason:'PERSISTED_LOCK',clock_synced:true,setup_active:true,setup_pin:4,calibrated:true,sample_fresh:true,raw_adc:2400,mode:'DISABLED',commissioned:false,label:'Cây',telemetry_seconds:60,mqtt:true} as DeviceStatus;
let submitted=false;
beforeEach(()=>{
 vi.useFakeTimers();vi.clearAllMocks();submitted=false;
 vi.stubGlobal('isSecureContext',true);
 Object.defineProperty(navigator,'serial',{configurable:true,value:{requestPort:vi.fn(async()=>({}))}});
 vi.stubGlobal('fetch',vi.fn(async(path:string)=>({ok:true,json:async()=>{
  if(path.endsWith('/tenants'))return [{id:'tenant-a',name:'Khu vườn'}];
  if(path.endsWith('/auth/me'))return {can_configure_devices:true};
  if(path.endsWith('/firmware/access'))return {can_manage:false};
  if(path.endsWith('/lock-recovery'))return {recovery_id:id,expires:Date.now()/1000+120};
  if(path.includes('/commands/'))return {status:submitted?'COMPLETED':'READY_USB'};
  throw Error('Unexpected API '+path);
 }})));
 usb.request.mockImplementation(async(method:string)=>{
  if(method==='clear_emergency_lock'){submitted=true;return {pending:true,recovery_id:id};}
  return submitted?{...state,emergency_locked:false,lock_recovery_id:id}:state;
 });
});
afterEach(()=>{cleanup();vi.useRealTimers();vi.unstubAllGlobals();delete (navigator as {serial?:unknown}).serial;});
async function connect(){
 await act(async()=>{render(<DeviceSetup/>);});
 await act(async()=>{fireEvent.click(screen.getByRole('button',{name:'Chọn cổng USB'}));});
 expect(screen.getByText('MQTT đã kết nối')).toBeTruthy();
}
it('keeps one poll in flight and waits for it before unlocking without closing USB',async()=>{
 await connect();
 let reply!:(s:DeviceStatus)=>void;
 usb.request.mockImplementationOnce(()=>new Promise<DeviceStatus>(resolve=>{reply=resolve;}));
 await act(async()=>{await vi.advanceTimersByTimeAsync(12000);});
 // Initial handshake plus one slow poll, rather than a request every 3s.
 expect(usb.request).toHaveBeenCalledTimes(2);
 fireEvent.click(screen.getByRole('checkbox',{name:'Tôi đã ngắt nguồn 12V của van.'}));
 fireEvent.click(screen.getByRole('checkbox',{name:/Tôi đã kiểm tra nguyên nhân khóa/}));
 await act(async()=>{fireEvent.click(screen.getByRole('button',{name:'Gỡ khóa an toàn qua USB'}));});
 expect(usb.request).toHaveBeenCalledTimes(2);
 await act(async()=>{reply(state);});
 expect(usb.request.mock.calls.filter(([method])=>method==='clear_emergency_lock')).toHaveLength(1);
 await act(async()=>{await vi.advanceTimersByTimeAsync(350);});
 expect(screen.getByText(/Đã xác nhận phục hồi USB và server/)).toBeTruthy();
 expect(usb.close).not.toHaveBeenCalled();
});
it('stops polling and clears old ADC after a real timeout, with one notification',async()=>{
 await connect();
 usb.request.mockRejectedValueOnce(Error('ESP32 chưa trả lời sau 30 giây.'));
 await act(async()=>{await vi.advanceTimersByTimeAsync(3000);});
 expect(usb.close).toHaveBeenCalledTimes(1);
 expect(screen.getByText('ESP32 chưa trả lời sau 30 giây.')).toBeTruthy();
 await act(async()=>{await vi.advanceTimersByTimeAsync(15000);});
 expect(usb.request).toHaveBeenCalledTimes(2);
 expect(screen.queryByText('2400')).toBeNull();
});
