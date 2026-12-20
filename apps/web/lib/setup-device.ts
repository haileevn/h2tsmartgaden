export type DeviceStatus = {
  board_id?:string;setup_pin?:number;soil_pin?:number;valve_pin?:number;
  oled_connected?:boolean;oled_address?:number;oled_sda?:number;oled_scl?:number;led_pin?:number;led_pattern?:string;
  studio_supported?:boolean;studio_config?:import('./studio-config').StudioConfig;
  wifi_change?:'IDLE'|'CONNECTING'|'CONNECTED'|'FAILED';wifi_message?:string;
  sensor_supported?:boolean;raw_adc?:number;sample_fresh?:boolean;sample_age_ms?:number;moisture_percent?:number|null;
  calibrated?:boolean;commissioned?:boolean;dry_adc?:number;wet_adc?:number;mode?:string;emergency_locked?:boolean;lock_reason?:string;lock_recovery_supported?:boolean;lock_recovery_resume_supported?:boolean;lock_recovery_state?:string;lock_recovery_id?:string;lock_recovery_pending?:boolean;
  watering_supported?:boolean;start_threshold?:number;target_moisture?:number;target_delta?:number;stop_mode?:string;minimum_moisture_improvement?:number;
  pulse_seconds?:number;soak_seconds?:number;max_cycles?:number;max_valve_on_seconds?:number;max_session_seconds?:number;max_daily_valve_on_seconds?:number;cooldown_seconds?:number;sensor_stale_timeout?:number;offline_auto_enabled?:boolean;
  clock_synced?:boolean;mqtt_state?:number;mqtt_host?:string;mqtt_port?:number;mqtt_diagnostic?:string;
  hardware_id: string; server_url: string; wifi: string; ssid: string; cloud: string;
  code: string; device_id: string; paired: boolean; setup_active: boolean;
  setup_ssid?: string; setup_password?: string; telemetry_seconds: number;
  mqtt: boolean; journal_ready: boolean; label: string; firmware: string;
};

type Reply = Record<string, unknown> & {id:number; protocol:string; error?:string};
export class SetupDevice {
  private reader: ReadableStreamDefaultReader<Uint8Array> | null = null;
  private writer: WritableStreamDefaultWriter<Uint8Array> | null = null;
  private nextId = 0;
  private pending = new Map<number, {resolve:(value:Reply)=>void;reject:(error:Error)=>void;timer:ReturnType<typeof setTimeout>}>();
  private stopped = false;
  constructor(private port: SerialPort) {}
  async open() {
    await this.port.open({baudRate:115200});
    try {
      // Native USB CDC firmware needs DTR asserted; leave RTS deasserted.
      await this.port.setSignals({dataTerminalReady:true,requestToSend:false});
      if(!this.port.readable || !this.port.writable)throw new Error("Cổng USB không có luồng dữ liệu");
      this.reader=this.port.readable.getReader();this.writer=this.port.writable.getWriter();
      void this.readLoop();
    }catch(error){await this.port.close();throw error;}
  }
  private fail(error:Error) {for(const item of this.pending.values()){clearTimeout(item.timer);item.reject(error);}this.pending.clear();}
  private async readLoop() {
    const decoder=new TextDecoder();let line="",overflow=false;
    try {
      while(!this.stopped && this.reader){const {done,value}=await this.reader.read();if(done)break;
        for(const c of decoder.decode(value,{stream:true})){
          if(c!=="\n"){if(line.length<16384&&!overflow)line+=c;else overflow=true;continue;}
          if(!overflow){try {const reply=JSON.parse(line) as Reply;if(reply.protocol==="h2t-setup-v1"&&Number.isInteger(reply.id)){
            const item=this.pending.get(reply.id);if(item){clearTimeout(item.timer);this.pending.delete(reply.id);if(reply.error)item.reject(new Error(reply.error));else item.resolve(reply);}
          }}catch{/* Ignore boot logs, never render serial HTML. */}}
          line="";overflow=false;
        }
      }
      this.fail(new Error("Thiết bị đã ngắt USB"));
    } catch {this.fail(new Error("Mất kết nối USB. Kết nối lại thiết bị."));}
  }
  async request<T=Record<string,unknown>>(method:string,body:Record<string,unknown>={}):Promise<T> {
    if(!this.writer||this.stopped)throw new Error("Chưa kết nối USB");
    const id=++this.nextId;
    const result=new Promise<Reply>((resolve,reject)=>{const timer=setTimeout(()=>{this.pending.delete(id);reject(new Error("ESP32 chưa trả lời sau 30 giây. Kiểm tra firmware H2T, cửa sổ cài đặt và kết nối USB."));},30000);this.pending.set(id,{resolve,reject,timer});});
    // Do not await a blocked OS write before observing the reply timeout.
    void this.writer.write(new TextEncoder().encode(JSON.stringify({...body,method,id})+"\n"))
      .catch(()=>this.fail(new Error("Không gửi được dữ liệu qua USB")));
    return await result as T;
  }
  async close(){
    this.stopped=true;this.fail(new Error("Đã đóng USB"));
    try {await this.reader?.cancel();}finally{this.reader?.releaseLock();this.writer?.releaseLock();this.reader=null;this.writer=null;await this.port.close();}
  }
}
