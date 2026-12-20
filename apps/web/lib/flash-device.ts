import type { ESPLoader, Transport } from "esptool-js";
import { md5 } from "@noble/hashes/legacy.js";
import { bytesToHex } from "@noble/hashes/utils.js";
import type { FirmwareManifest, FlashImage } from "./firmware";

export interface ConnectedDevice {
  loader: ESPLoader;
  transport: Transport;
  port: SerialPort;
  chip: string;
  mac: string;
  flashSize: string;
}
export async function connectDevice(
  port: SerialPort,
  log: (message: string) => void,
  target: Pick<FirmwareManifest,"chip"|"chip_id"|"flash_bytes"> = {chip:"ESP32-C3",chip_id:5,flash_bytes:4194304},
): Promise<ConnectedDevice> {
  const { ESPLoader, Transport } = await import("esptool-js");
  const transport = new Transport(port, false);
  const loader = new ESPLoader({
    transport,
    baudrate: 115200,
    romBaudrate: 115200,
    debugLogging: false,
    terminal: {
      clean: () => {},
      writeLine: log,
      write: (s: string) => {
        if (s.trim()) log(s);
      },
    },
  });
  try {
    await loader.detectChip("default_reset");
    if (loader.chip.CHIP_NAME !== target.chip || loader.chip.IMAGE_CHIP_ID !== target.chip_id)
      throw Error(
        `Đã nhận ${loader.chip.CHIP_NAME}. Gói này chỉ nạp cho ${target.chip}.`,
      );
    // ESP32 classic has no GET_SECURITY_INFO command. Read only the documented eFuses.
    // Addresses/masks match esptool 4.5.1 targets/esp32.py; never write an eFuse.
    let protectedDevice: boolean;
    if(target.chip_id===0){
      const crypt=await loader.readReg(0x3ff5a000);
      const boot=await loader.readReg(0x3ff5a018);
      if(!Number.isInteger(crypt)||!Number.isInteger(boot))throw Error("Không đọc được eFuse bảo vệ ESP32.");
      const count=(crypt>>>20)&0x7f;
      protectedDevice=Boolean(boot&0x30)||(count.toString(2).split("1").length-1)%2===1;
    }else{
      const security=await loader.getSecurityInfo();
      if(!security.parsedFlags||typeof security.parsedFlags.SECURE_BOOT_EN!=="boolean"||typeof security.parsedFlags.SECURE_DOWNLOAD_ENABLE!=="boolean"||!Number.isInteger(security.flashCryptCnt))throw Error("Không đọc được trạng thái bảo vệ thiết bị.");
      protectedDevice=security.parsedFlags.SECURE_BOOT_EN||security.parsedFlags.SECURE_DOWNLOAD_ENABLE||(security.flashCryptCnt.toString(2).split("1").length-1)%2===1;
    }
    if(protectedDevice)throw Error("Thiết bị đang bật Secure Boot, Secure Download hoặc Flash Encryption. Trang này chỉ nạp bản development không mã hóa.");
    const mac = await loader.chip.readMac(loader);
    await loader.runStub();
    const size = await loader.detectFlashSize();
    const expectedSize=`${target.flash_bytes/1048576}MB`;
    if (size !== expectedSize)
      throw Error(
        `Flash nhận được ${size || "không xác định"}. Profile hiện tại yêu cầu đúng flash ${expectedSize}.`,
      );
    return {
      loader,
      transport,
      port,
      chip: loader.chip.CHIP_NAME,
      mac,
      flashSize: size,
    };
  } catch (error) {
    await transport.disconnect().catch(() => {});
    throw error;
  }
}
export async function writeFirmware(
  device: ConnectedDevice,
  manifest: FirmwareManifest,
  images: FlashImage[],
  progress: (percent: number, file: string) => void,
  replaceLayout = false,
  phase: (value: "layout" | "write") => void = () => {},
): Promise<void> {
  if(device.chip!==manifest.chip||device.loader.chip.IMAGE_CHIP_ID!==manifest.chip_id||device.flashSize!==`${manifest.flash_bytes/1048576}MB`)throw Error("Thiết bị không khớp gói firmware đang chọn. Kết nối lại đúng board trước khi ghi.");
  const table = images.find((f) => f.address === 0x8000);
  if (!table) throw Error("Thiếu bảng phân vùng trong gói nạp.");
  phase("layout");
  if (!replaceLayout) {
    // Compare exactly the same partition bytes without ESP_READ_FLASH's bulk
    // receive/ACK protocol, which timed out on a user's native-USB C3.
    // MD5 here is an integrity/layout comparison, not package authorization.
    const existing = await device.loader.flashMd5sum(0x8000, table.data.length);
    if (typeof existing !== "string" || !/^[a-f0-9]{32}$/i.test(existing))
      throw Error("Không nhận được checksum bảng phân vùng hợp lệ. Chưa ghi flash; kết nối lại USB.");
    const expected = bytesToHex(md5(table.data));
    const blank = bytesToHex(md5(new Uint8Array(table.data.length).fill(0xff)));
    if (existing.toLowerCase() !== expected && existing.toLowerCase() !== blank)
      throw Error(
        "Bảng phân vùng hiện tại khác profile H2T. Đã dừng trước khi ghi để bảo vệ cấu hình. Nếu muốn cài mới, hãy chọn xác nhận thay bảng phân vùng trên trang rồi kết nối lại.",
      );
  }
  const total = images.reduce((sum, file) => sum + file.data.length, 0);
  const amounts = images.map(() => 0);
  phase("write");
  await device.loader.writeFlash({
    fileArray: images,
    flashSize: "keep",
    flashMode: "keep",
    flashFreq: "keep",
    eraseAll: false,
    compress: true,
    calculateMD5Hash: (data: Uint8Array) => bytesToHex(md5(data)),
    reportProgress: (index, written, size) => {
      amounts[index] = Math.min(1, written / size) * images[index].data.length;
      progress(
        Math.min(
          99,
          Math.floor((amounts.reduce((a, b) => a + b, 0) * 100) / total),
        ),
        manifest.files.find((f) => f.address === images[index].address)?.name ||
          "firmware",
      );
    },
  });
  // esptool-js writeFlash compares each padded image MD5 with the device MD5.
  progress(100, "Đã xác minh dữ liệu trong flash");
}
export async function disconnectDevice(device: ConnectedDevice) {
  await device.transport.disconnect();
}

export async function resetDevice(device: ConnectedDevice): Promise<void> {
  // Match esptool HardReset: release BOOT, pulse EN, then release it.
  // The pinned esptool-js HardReset only deasserts RTS. The USB download-mode
  // reset sequence is for entering the bootloader and must not be used here.
  const { transport } = device;
  try {
    await transport.setDTR(false);
    await transport.setRTS(true);
    // Covers esptool's longer USB-OTG hold as well as USB-Serial/JTAG/UART.
    await new Promise((resolve) => setTimeout(resolve, 200));
    await transport.setRTS(false);
    await new Promise((resolve) => setTimeout(resolve, 200));
  } catch (error) {
    await transport.setDTR(false).catch(() => {});
    await transport.setRTS(false).catch(() => {});
    throw error;
  }
}
