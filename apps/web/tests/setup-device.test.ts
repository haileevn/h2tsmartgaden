import {describe,it,expect,vi} from "vitest";
import {SetupDevice} from "../lib/setup-device";

function fakePort(){
 let input:ReadableStreamDefaultController<Uint8Array>;
 const writes:Record<string,unknown>[]=[];
 const port={
  open:vi.fn(async()=>{}),setSignals:vi.fn(async()=>{}),close:vi.fn(async()=>{}),
  readable:new ReadableStream<Uint8Array>({start(controller){input=controller;}}),
  writable:new WritableStream<Uint8Array>({write(chunk){writes.push(JSON.parse(new TextDecoder().decode(chunk)));}}),
 };
 const send=(value:string)=>input.enqueue(new TextEncoder().encode(value));
 return {port:port as unknown as SerialPort,writes,send};
}

describe("USB setup protocol",()=>{
 it("ignores boot logs, matches replies by ID, handles split UTF-8 and never sends secrets to fetch",async()=>{
  const fake=fakePort(),device=new SetupDevice(fake.port),fetchSpy=vi.spyOn(globalThis,"fetch");await device.open();
  const result=device.request("status");await Promise.resolve();
  fake.send('ESP32 boot log\n{"id":999,"protocol":"h2t-setup-v1"}\n');
  fake.send('{"id":1,"protocol":"h2t-setup-v1","wifi":"Đã');fake.send(' kết nối"}\n');
  expect((await result).wifi).toBe("Đã kết nối");expect(fake.writes).toEqual([{id:1,method:"status"}]);expect(fetchSpy).not.toHaveBeenCalled();
  await device.close();expect(fake.port.close).toHaveBeenCalledOnce();fetchSpy.mockRestore();
 });
 it("rejects device errors and discards oversized records before accepting a valid reply",async()=>{
  const fake=fakePort(),device=new SetupDevice(fake.port);await device.open();
  const request=device.request("configure",{wifi_pass:"private-pass"});const rejected=expect(request).rejects.toThrow("Cửa sổ đã đóng");
  fake.send('x'.repeat(17000)+'\n');fake.send('{"id":1,"protocol":"h2t-setup-v1","error":"Cửa sổ đã đóng"}\n');
  await rejected;await device.close();
 });
 it("accepts a delayed reply after 12 seconds without resending a mutation",async()=>{
  vi.useFakeTimers();const fake=fakePort(),device=new SetupDevice(fake.port);await device.open();
  const result=device.request("clear_emergency_lock",{recovery_id:"one-use-ticket"});
  await vi.advanceTimersByTimeAsync(15000);
  expect(fake.writes).toHaveLength(1);
  fake.send('{"id":1,"protocol":"h2t-setup-v1","pending":true}\n');
  expect((await result).pending).toBe(true);await device.close();vi.useRealTimers();
 });
 it("times out even if the OS write has not completed, without retrying it",async()=>{
  vi.useFakeTimers();const fake=fakePort();let finishWrite!:()=>void;
  Object.defineProperty(fake.port,"writable",{value:new WritableStream<Uint8Array>({write(){return new Promise<void>(resolve=>{finishWrite=resolve;});}})});
  const device=new SetupDevice(fake.port);await device.open();
  const expired=expect(device.request("clear_emergency_lock")).rejects.toThrow("ESP32 chưa trả lời sau 30 giây");
  await vi.advanceTimersByTimeAsync(30001);await expired;
  finishWrite();await Promise.resolve();await device.close();vi.useRealTimers();
 });
 it("times out unsupported firmware and rejects in-flight calls on disconnect",async()=>{
  vi.useFakeTimers();const fake=fakePort(),device=new SetupDevice(fake.port);await device.open();
  const expired=expect(device.request("status")).rejects.toThrow("ESP32 chưa trả lời sau 30 giây");await vi.advanceTimersByTimeAsync(30001);await expired;
  const disconnected=expect(device.request("status")).rejects.toThrow("Đã đóng USB");await device.close();await disconnected;vi.useRealTimers();
 });
});
