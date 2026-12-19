export type StudioConfig={schema_version:1;label:string;telemetry_seconds:number;display:{title:string;footer:string;show_ip:boolean;enabled:boolean;brightness:number;refresh_seconds:number}};
export const DEFAULT_STUDIO:StudioConfig={schema_version:1,label:'H2T Smart Pot',telemetry_seconds:60,display:{title:'H2T SMART GARDEN',footer:'sg.h2t.dev',show_ip:true,enabled:true,brightness:127,refresh_seconds:1}};
export function parseStudio(value:unknown):StudioConfig{
 const c=value as StudioConfig, d=c?.display;
 const keys=(obj:object,allowed:string[])=>Object.keys(obj).every(key=>allowed.includes(key));
 if(!c||typeof c!=='object'||Array.isArray(c)||!keys(c,['schema_version','label','telemetry_seconds','display'])||c.schema_version!==1||typeof c.label!=='string'||![...c.label].length||[...c.label].length>40||!Number.isInteger(c.telemetry_seconds)||c.telemetry_seconds<10||c.telemetry_seconds>3600||!d||typeof d!=='object'||Array.isArray(d)||!keys(d,['title','footer','show_ip','enabled','brightness','refresh_seconds'])||typeof d.title!=='string'||! /^[\x20-\x7e]{1,21}$/.test(d.title)||typeof d.footer!=='string'||! /^[\x20-\x7e]{0,21}$/.test(d.footer)||typeof d.show_ip!=='boolean'||typeof d.enabled!=='boolean'||!Number.isInteger(d.brightness)||d.brightness<16||d.brightness>255||!Number.isInteger(d.refresh_seconds)||d.refresh_seconds<1||d.refresh_seconds>5)throw Error('Profile không hợp lệ. OLED dùng chữ không dấu, tối đa 21 ký tự; chu kỳ gửi 10–3600 giây.');
 return c;
}
