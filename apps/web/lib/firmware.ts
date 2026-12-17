import {BOARD_TARGETS, DEFAULT_BOARD, type BoardId} from "./board-profiles";
export type FirmwareFile = {
  name: string;
  address: number;
  size: number;
  sha256: string;
  url: string;
};
export type FirmwareManifest = {
  schema_version: 1;
  name: string;
  architecture_version: string;
  release_id: string;
  board_id?: BoardId;
  chip: "ESP32" | "ESP32-C3" | "ESP32-S2" | "ESP32-S3";
  chip_id: 0 | 2 | 5 | 9;
  flash_bytes: number;
  build_profile: string;
  hardware_verified: boolean;
  erase_all: false;
  nvs: { offset: number; size: number };
  files: FirmwareFile[];
};
export type FlashImage = { data: Uint8Array; address: number };
const layout: Record<string, number> = {
  "bootloader.bin": 0,
  "partitions.bin": 0x8000,
  "boot_app0.bin": 0xe000,
  "firmware.bin": 0x10000,
};
export function validateManifest(value: unknown): FirmwareManifest {
  const m = value as FirmwareManifest;
  const selected = m?.board_id ?? DEFAULT_BOARD;
  const target = Object.hasOwn(BOARD_TARGETS,selected) ? BOARD_TARGETS[selected] : undefined;
  if (
    !m ||
    m.schema_version !== 1 ||
    !target || m.chip !== target.chip ||
    m.chip_id !== target.chip_id ||
    m.flash_bytes !== target.flash_bytes ||
    m.erase_all !== false ||
    !/^[a-f0-9]{16}$/.test(m.release_id) ||
    !Array.isArray(m.files) ||
    m.files.length !== 4 ||
    m.nvs?.offset !== 0x9000 ||
    m.nvs?.size !== 0x5000
  )
    throw Error("Gói firmware không đúng profile board H2T.");
  const names = new Set<string>();
  let end = 0;
  if(m.files.some(f=>!f||!Object.hasOwn(layout,f.name)))throw Error("Gói firmware có tệp không hợp lệ.");
  for (const f of [...m.files].sort((a, b) => a.address - b.address)) {
    if (
      !f ||
      names.has(f.name) ||
      (f.name === "bootloader.bin" ? target.bootloader_offset : layout[f.name]) !== f.address ||
      !Number.isInteger(f.size) ||
      f.size <= 0 ||
      f.address < end ||
      f.address + f.size > m.flash_bytes ||
      !/^[a-f0-9]{64}$/.test(f.sha256) ||
      f.url !== (m.board_id && m.board_id !== DEFAULT_BOARD ? `/api/v1/firmware/boards/${m.board_id}/files/${m.release_id}/${f.name}` : `/api/v1/firmware/files/${m.release_id}/${f.name}`)
    )
      throw Error("Gói firmware có địa chỉ hoặc tệp không hợp lệ.");
    if (
      f.address < m.nvs.offset + m.nvs.size &&
      f.address + f.size > m.nvs.offset
    )
      throw Error("Gói firmware ghi đè vùng cấu hình NVS.");
    if (f.name === "firmware.bin" && f.size > target.app_size)
      throw Error("Firmware vượt kích thước phân vùng ứng dụng.");
    names.add(f.name);
    end = f.address + f.size;
  }
  return m;
}
export async function loadManifest(boardId: BoardId = DEFAULT_BOARD): Promise<FirmwareManifest> {
  const response = await fetch("/api/v1/firmware/manifest" + (boardId === DEFAULT_BOARD ? "" : `?board_id=${boardId}`), {
    cache: "no-store",
    credentials: "include",
  });
  if (!response.ok)
    throw Error(
      "Chưa tải được gói firmware. Hãy kiểm tra máy chủ hoặc thử lại.",
    );
  const manifest=validateManifest(await response.json());
  if((manifest.board_id ?? DEFAULT_BOARD)!==boardId)throw Error("Gói trả về không khớp board đã chọn.");
  return manifest;
}
export async function verifiedImages(
  m: FirmwareManifest,
  onFile?: (name: string) => void,
): Promise<FlashImage[]> {
  validateManifest(m);
  const result: FlashImage[] = [];
  for (const f of [...m.files].sort((a, b) => a.address - b.address)) {
    onFile?.(f.name);
    const response = await fetch(f.url, { cache: "no-store" });
    if (!response.ok)
      throw Error(`Không tải được ${f.name}. Chưa ghi thiết bị.`);
    const buffer = await response.arrayBuffer();
    const data = new Uint8Array(buffer);
    const digest = Array.from(
      new Uint8Array(await crypto.subtle.digest("SHA-256", buffer)),
    )
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("");
    if (data.length !== f.size || digest !== f.sha256)
      throw Error(
        `Checksum SHA-256 của ${f.name} không khớp. Đã dừng trước khi ghi.`,
      );
    if (f.name === "bootloader.bin" || f.name === "firmware.bin") {
      if (data[0] !== 0xe9 || data[12] !== m.chip_id || data[13] !== 0)
        throw Error(`${f.name} không dành cho ${m.chip}.`);
    }
    result.push({ data, address: f.address });
  }
  return result;
}
export function serialError(error: unknown): string {
  const e = error as Error;
  if (e?.name === "NotFoundError")
    return "Bạn chưa chọn cổng USB. Nhấn Chọn cổng USB để thử lại.";
  if (e?.name === "SecurityError" || e?.name === "NotAllowedError")
    return "Trình duyệt chưa cho phép truy cập USB. Mở trang bằng Chrome hoặc Edge trên localhost hoặc HTTPS rồi cho phép chọn cổng.";
  if (e?.name === "NetworkError" || e?.name === "InvalidStateError")
    return "Không mở được cổng USB. Đóng Serial Monitor, Arduino IDE hoặc ứng dụng khác đang dùng cổng, rồi kết nối lại.";
  return e?.message || "Mất kết nối với thiết bị. Kiểm tra cáp USB và thử lại.";
}
