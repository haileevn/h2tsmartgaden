import {describe,it,expect} from 'vitest';
import {DEFAULT_STUDIO,parseStudio} from '../lib/studio-config';
describe('Studio JSON profiles',()=>{
 it('accepts profile limits and optional display preferences',()=>{expect(parseStudio(structuredClone(DEFAULT_STUDIO))).toEqual(DEFAULT_STUDIO);const c=structuredClone(DEFAULT_STUDIO);c.display.enabled=false;c.display.show_ip=false;c.display.footer='';c.display.brightness=16;c.telemetry_seconds=3600;expect(parseStudio(c)).toEqual(c);});
 it.each(['wifi_pass','ssid','factory_secret','mode','valve_pin'])('rejects %s in the admin template',key=>{expect(()=>parseStudio({...DEFAULT_STUDIO,[key]:'not-allowed'})).toThrow();});
 it('rejects non-ASCII display content and unsafe intervals',()=>{const c=structuredClone(DEFAULT_STUDIO);c.display.title='Độ ẩm';expect(()=>parseStudio(c)).toThrow();c.display.title='A'.repeat(22);expect(()=>parseStudio(c)).toThrow();c.display.title='H2T';c.telemetry_seconds=1;expect(()=>parseStudio(c)).toThrow();});
});
