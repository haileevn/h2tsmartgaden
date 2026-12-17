import {describe,it,expect,vi,afterEach} from 'vitest';
import {readFileSync} from 'node:fs';
import {webcrypto} from 'node:crypto';
import {BOARD_TARGETS,type BoardId} from '../lib/board-profiles';
import {validateManifest,verifiedImages,loadManifest,type FirmwareManifest} from '../lib/firmware';
const catalog=JSON.parse(readFileSync('../../firmware/boards.json','utf8')) as {id:BoardId;chip:string;chip_id:number;flash_bytes:number;bootloader_offset:number;app_size:number;release_directory:string;pins:Record<string,number>}[];
afterEach(()=>{vi.unstubAllGlobals()});
describe('Các gói firmware từ build thật',()=>{
 for(const board of catalog){it(board.id+' khớp catalog và xác minh đầy đủ ảnh chip',async()=>{
  const target=BOARD_TARGETS[board.id];expect(target).toMatchObject({chip:board.chip,chip_id:board.chip_id,flash_bytes:board.flash_bytes,bootloader_offset:board.bootloader_offset,app_size:board.app_size});
  const root='../../firmware/releases/'+board.release_directory;const manifest=JSON.parse(readFileSync(root+'/manifest.json','utf8')) as FirmwareManifest;
  expect(validateManifest(manifest).board_id).toBe(board.id);
  Object.defineProperty(globalThis,'crypto',{value:webcrypto,configurable:true});
  vi.stubGlobal('fetch',vi.fn(async(url:string)=>{const file=manifest.files.find(f=>f.url===url)!;const bytes=readFileSync(`${root}/${manifest.release_id}/${file.name}`);return {ok:true,arrayBuffer:async()=>bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength)};}));
  expect(await verifiedImages(manifest)).toHaveLength(4);
  expect(()=>validateManifest({...manifest,chip_id:255})).toThrow();expect(()=>validateManifest({...manifest,flash_bytes:1234})).toThrow();
  if(board.id!=='esp32-c3-super-mini')expect(()=>validateManifest({...manifest,files:manifest.files.map(f=>({...f,url:f.url.replace(board.id,'esp32-c3-super-mini')}))})).toThrow();
 });}
 it('từ chối manifest của board khác khi đổi lựa chọn',async()=>{
  const root='../../firmware/releases/h2t-smart-pot-c3/manifest.json';const manifest=JSON.parse(readFileSync(root,'utf8'));
  vi.stubGlobal('fetch',vi.fn(async()=>({ok:true,json:async()=>manifest})));
  await expect(loadManifest('esp32-s3-devkitc-n8')).rejects.toThrow('không khớp');
 });
});
