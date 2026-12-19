export const DEFAULT_BOARD = "esp32-c3-super-mini";
// Flash constraints are reviewed here; tests compare them with the build catalog.
export const BOARD_TARGETS = {
  "esp32-c3-super-mini": {chip:"ESP32-C3",chip_id:5,flash_bytes:4194304,bootloader_offset:0,app_size:0x140000},
  "esp32-devkit-v1": {chip:"ESP32",chip_id:0,flash_bytes:4194304,bootloader_offset:0x1000,app_size:0x140000},
  "esp32-s2-saola": {chip:"ESP32-S2",chip_id:2,flash_bytes:4194304,bootloader_offset:0x1000,app_size:0x140000},
  "esp32-s3-devkitc-n8": {chip:"ESP32-S3",chip_id:9,flash_bytes:8388608,bootloader_offset:0,app_size:0x330000},
} as const;
export type BoardId = keyof typeof BOARD_TARGETS;
export type BoardProfile = {
  id:BoardId;name:string;chip:string;chip_id:number;flash_bytes:number;build_profile:string;
  pins:{soil_adc:number;valve:number;setup_button:number;status_led:number;boot:number;oled_sda:number;oled_scl:number};
  serial:string;usb_hint:string;note:string;reference_url:string;available:boolean;
};
export async function loadBoards():Promise<BoardProfile[]> {
  const response=await fetch('/api/v1/firmware/boards',{credentials:'include',cache:'no-store'});
  if(!response.ok)throw Error('Chưa tải được danh sách firmware theo board.');
  const data=await response.json();
  if(!Array.isArray(data)||data.length!==Object.keys(BOARD_TARGETS).length)throw Error('Danh sách board không hợp lệ.');
  const seen=new Set<string>();
  for(const board of data){
    const target=Object.hasOwn(BOARD_TARGETS,board.id)?BOARD_TARGETS[board.id as BoardId]:undefined;
    if(!target||seen.has(board.id)||target.chip!==board.chip||target.chip_id!==board.chip_id||target.flash_bytes!==board.flash_bytes||typeof board.available!=='boolean'||!board.pins||!['soil_adc','valve','setup_button','status_led','boot','oled_sda','oled_scl'].every(key=>Number.isInteger(board.pins[key])))throw Error('Profile board không hợp lệ.');
    seen.add(board.id);
  }
  return data;
}
