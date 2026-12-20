import React from 'react';
import {afterEach,expect,it} from 'vitest';
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import SensorCalibration,{validCalibration} from '../components/sensor-calibration';
import type {DeviceStatus} from '../lib/setup-device';

afterEach(cleanup);
const base={hardware_id:'ESP32C3-A012ADBA2010',soil_pin:0,sensor_supported:true,setup_active:true,sample_fresh:true,raw_adc:3000,calibrated:false,commissioned:false,mode:'DISABLED'} as DeviceStatus;
it('validates both ADC directions, rejects rails and insufficient span',()=>{
 expect(validCalibration(3000,1200)).toBe(true);expect(validCalibration(1000,3000)).toBe(true);
 for(const pair of [[0,2000],[4095,2000],[2000,2050],[null,2000],[1.5,2000]] as [number|null,number|null][])expect(validCalibration(...pair)).toBe(false);
});
it('saves measured references only after source checks and explicit valve power confirmation',async()=>{
 let value={...base};const writes:unknown[]=[];
 const request=async<T,>(method:string,body?:Record<string,unknown>):Promise<T>=>{
  if(method==='status')return {...value} as T;
  writes.push({method,body});return {saved:true,mode:'DISABLED',commissioned:false} as T;
 };
 render(<SensorCalibration status={base} busy={false} request={request} run={fn=>fn()} onStatus={()=>{}}/>);
 const save=screen.getByRole('button',{name:'Lưu hiệu chuẩn vào ESP32'}) as HTMLButtonElement;
 expect(save.disabled).toBe(true);
 fireEvent.click(screen.getByRole('button',{name:'Lấy mốc khô'}));
 await waitFor(()=>expect(screen.getByText('Mốc khô:').textContent).toContain('3000'));
 value={...base,raw_adc:1200};fireEvent.click(screen.getByRole('button',{name:'Lấy mốc ướt'}));
 await waitFor(()=>expect(screen.getByText('Mốc ướt:').textContent).toContain('1200'));
 expect(save.disabled).toBe(true);fireEvent.click(screen.getByRole('checkbox',{name:/Tôi đã ngắt nguồn van và xác nhận hiệu chuẩn/}));expect(save.disabled).toBe(false);
 fireEvent.click(save);await screen.findByRole('status');
 expect(writes).toEqual([{method:'calibrate_sensor',body:{dry_adc:3000,wet_adc:1200}}]);
});
it('rejects stale ADC capture and clears references after switching USB devices',async()=>{
 const errors:string[]=[];
 const run=async(fn:()=>Promise<void>)=>{try{await fn();}catch(e){errors.push((e as Error).message);}};
 const request=<T,>(_method:string,_body?:Record<string,unknown>)=>Promise.resolve({...base,sample_fresh:false} as T);
 const props={status:base,busy:false,request,run,onStatus:()=>{}};
 const {rerender}=render(<SensorCalibration {...props}/>);
 fireEvent.click(screen.getByRole('button',{name:'Lấy mốc khô'}));await waitFor(()=>expect(errors).toHaveLength(1));
 expect(errors[0]).toContain('ADC chưa hợp lệ');
 rerender(<SensorCalibration {...props} status={{...base,hardware_id:'ESP32C3-BBCCDDEEFF00'}}/>);
 expect((screen.getByRole('button',{name:'Lưu hiệu chuẩn vào ESP32'}) as HTMLButtonElement).disabled).toBe(true);
 expect(screen.queryByRole('status')).toBeNull();
});
it('captures the new USB reply rather than the displayed sample and reports sample age',async()=>{
 const stale={...base,sample_fresh:false,raw_adc:-1,sample_age_ms:12000};
 const request=async<T,>()=>({...base,raw_adc:2850,sample_age_ms:450} as T);
 render(<SensorCalibration status={stale} busy={false} request={request} run={fn=>fn()} onStatus={()=>{}}/>);
 expect(screen.getByText('12s trước')).toBeTruthy();
 fireEvent.click(screen.getByRole('button',{name:'Lấy mốc khô'}));
 await waitFor(()=>expect(screen.getByText('Mốc khô:').textContent).toContain('2850'));
});
it.each([0,4095])('rejects rail ADC %s even when USB sample is fresh',async(raw_adc)=>{
 const errors:string[]=[];
 const request=async<T,>()=>({...base,raw_adc,sample_age_ms:0} as T);
 render(<SensorCalibration status={base} busy={false} request={request} run={async fn=>{try{await fn();}catch(e){errors.push((e as Error).message);}}} onStatus={()=>{}}/>);
 fireEvent.click(screen.getByRole('button',{name:'Lấy mốc khô'}));
 await waitFor(()=>expect(errors).toHaveLength(1));
 expect(errors[0]).toContain(`ADC ${raw_adc} ngoài dải`);
 expect(errors[0]).not.toContain('đã cũ');
 expect(screen.getByText('Mốc khô:').textContent).toContain('chưa đo');
});
it('reports stale sample age without suggesting that USB proves sensor validity',async()=>{
 const errors:string[]=[];
 const request=async<T,>()=>({...base,sample_fresh:false,raw_adc:-1,sample_age_ms:12000} as T);
 render(<SensorCalibration status={base} busy={false} request={request} run={async fn=>{try{await fn();}catch(e){errors.push((e as Error).message);}}} onStatus={()=>{}}/>);
 fireEvent.click(screen.getByRole('button',{name:'Lấy mốc ướt'}));
 await waitFor(()=>expect(errors).toHaveLength(1));
 expect(errors[0]).toContain('12000 ms');
 expect(errors[0]).not.toContain('AOUT');
});

it('keeps watering controls visible even when old firmware omits sensor support',()=>{
 render(<SensorCalibration status={{...base,sensor_supported:false}} busy={false} request={async<T,>()=>({} as T)} run={fn=>fn()} onStatus={()=>{}}/>);
 expect(screen.getByRole('button',{name:'Lưu cấu hình vận hành'})).toBeTruthy();
 expect(screen.getByText(/Firmware đang kết nối chưa báo hỗ trợ cấu hình tưới/)).toBeTruthy();
});
