import { beforeEach, describe, expect, it, vi } from "vitest";
import type { FlashOptions } from "esptool-js";
import { md5 } from "@noble/hashes/legacy.js";
import { bytesToHex } from "@noble/hashes/utils.js";
import {
  connectDevice,
  writeFirmware,
  resetDevice,
  type ConnectedDevice,
} from "../lib/flash-device";
import type { FirmwareManifest } from "../lib/firmware";
const mocks = vi.hoisted(() => ({
  loader: {
    chip: { CHIP_NAME: "ESP32-C3", IMAGE_CHIP_ID: 5, readMac: vi.fn() },
    detectChip: vi.fn(),
    getSecurityInfo: vi.fn(),
    readReg: vi.fn(),
    runStub: vi.fn(),
    detectFlashSize: vi.fn(),
    readFlash: vi.fn(),
    flashMd5sum: vi.fn(),
    writeFlash: vi.fn(),
  },
  transport: { disconnect: vi.fn(), setDTR: vi.fn(), setRTS: vi.fn() },
}));
vi.mock("esptool-js", () => ({
  Transport: class {
    constructor() {
      return mocks.transport;
    }
  },
  ESPLoader: class {
    constructor() {
      return mocks.loader;
    }
  },
}));
const images = [
  { data: new Uint8Array([1, 2, 3, 4]), address: 0 },
  { data: new Uint8Array([5, 6, 7, 8]), address: 0x8000 },
];
const manifest = {
  chip:"ESP32-C3",chip_id:5,flash_bytes:4194304,
  files: [
    { name: "bootloader.bin", address: 0 },
    { name: "partitions.bin", address: 0x8000 },
  ],
} as FirmwareManifest;
const device = {
  chip:"ESP32-C3",flashSize:"4MB",
  loader: mocks.loader,
  transport: mocks.transport,
} as unknown as ConnectedDevice;
beforeEach(() => {
  vi.clearAllMocks();
  mocks.loader.chip.CHIP_NAME = "ESP32-C3";
  mocks.loader.chip.IMAGE_CHIP_ID = 5;
  mocks.loader.chip.readMac.mockResolvedValue("11:22:33:44:55:66");
  mocks.loader.detectChip.mockResolvedValue(undefined);
  mocks.loader.getSecurityInfo.mockResolvedValue({
    parsedFlags: { SECURE_BOOT_EN: false, SECURE_DOWNLOAD_ENABLE: false },
    flashCryptCnt: 0,
  });
  mocks.loader.runStub.mockResolvedValue(undefined);
  mocks.loader.detectFlashSize.mockResolvedValue("4MB");
  mocks.loader.readFlash.mockResolvedValue(
    new Uint8Array([255, 255, 255, 255]),
  );
  mocks.loader.flashMd5sum.mockResolvedValue(bytesToHex(md5(new Uint8Array([255,255,255,255]))));
  mocks.transport.disconnect.mockResolvedValue(undefined);
  mocks.loader.writeFlash.mockResolvedValue(undefined);
});

describe("Kiểm tra thiết bị trước khi ghi", () => {
  it("chỉ chấp nhận ESP32-C3 và flash 4MB", async () => {
    expect((await connectDevice({} as SerialPort, () => {})).chip).toBe(
      "ESP32-C3",
    );
    expect(mocks.loader.writeFlash).not.toHaveBeenCalled();
  });
  it("chặn chip khác trước khi chạy stub hoặc ghi flash", async () => {
    mocks.loader.chip.CHIP_NAME = "ESP32-S3";
    await expect(connectDevice({} as SerialPort, () => {})).rejects.toThrow(
      "ESP32-S3",
    );
    expect(mocks.loader.runStub).not.toHaveBeenCalled();
    expect(mocks.transport.disconnect).toHaveBeenCalled();
  });
  it("chặn dung lượng flash khác profile", async () => {
    mocks.loader.detectFlashSize.mockResolvedValue("2MB");
    await expect(connectDevice({} as SerialPort, () => {})).rejects.toThrow(
      "4MB",
    );
    expect(mocks.loader.writeFlash).not.toHaveBeenCalled();
  });
  it("chặn Secure Boot", async () => {
    mocks.loader.getSecurityInfo.mockResolvedValue({
      parsedFlags: { SECURE_BOOT_EN: true, SECURE_DOWNLOAD_ENABLE:false },
      flashCryptCnt: 0,
    });
    await expect(connectDevice({} as SerialPort, () => {})).rejects.toThrow(
      "Secure Boot",
    );
    expect(mocks.loader.runStub).not.toHaveBeenCalled();
  });
  it("chặn encryption counter có số bit bật lẻ", async () => {
    mocks.loader.getSecurityInfo.mockResolvedValue({
      parsedFlags: { SECURE_BOOT_EN:false,SECURE_DOWNLOAD_ENABLE:false },
      flashCryptCnt: 7,
    });
    await expect(connectDevice({} as SerialPort, () => {})).rejects.toThrow(
      "Flash Encryption",
    );
  });
  it("không thay đổi bảo vệ nếu đọc security info thất bại", async () => {
    mocks.loader.getSecurityInfo.mockRejectedValueOnce(Error("unsupported"));
    await expect(connectDevice({} as SerialPort, () => {})).rejects.toThrow(
      "unsupported",
    );
    expect(mocks.loader.writeFlash).not.toHaveBeenCalled();
  });
});

describe("Ghi và xác minh", () => {
  it("dừng trước khi ghi nếu bảng phân vùng đang dùng khác", async () => {
    mocks.loader.flashMd5sum.mockResolvedValue(bytesToHex(md5(new Uint8Array([0,1,2,3]))));
    await expect(
      writeFirmware(device, manifest, images, () => {}),
    ).rejects.toThrow("Bảng phân vùng");
    expect(mocks.loader.writeFlash).not.toHaveBeenCalled();
  });
  it("ghi đúng offsets, không erase all và có đối chiếu MD5", async () => {
    const progress = vi.fn();
    await writeFirmware(device, manifest, images, progress);
    const options = mocks.loader.writeFlash.mock.calls[0][0] as FlashOptions;
    expect(options.fileArray.map((f) => f.address)).toEqual([0, 0x8000]);
    expect(options.eraseAll).toBe(false);
    expect(options.flashMode).toBe("keep");
    expect(options.flashSize).toBe("keep");
    expect(mocks.loader.flashMd5sum).toHaveBeenCalledWith(0x8000,images[1].data.length);
    expect(mocks.loader.readFlash).not.toHaveBeenCalled();
    expect(options.calculateMD5Hash?.(new Uint8Array([97, 98, 99]))).toBe(
      "900150983cd24fb0d6963f7d28e17f72",
    );
    expect(progress).toHaveBeenLastCalledWith(
      100,
      "Đã xác minh dữ liệu trong flash",
    );
  });
  it("checksum thiết bị sai không báo hoàn tất", async () => {
    mocks.loader.writeFlash.mockRejectedValueOnce(
      Error("MD5 of file does not match data in flash!"),
    );
    const progress = vi.fn();
    await expect(
      writeFirmware(device, manifest, images, progress),
    ).rejects.toThrow("MD5");
    expect(progress).not.toHaveBeenCalledWith(100, expect.anything());
  });
  it("chỉ thay layout khác khi người dùng đã chọn cài mới", async () => {
    mocks.loader.readFlash.mockResolvedValue(new Uint8Array([0, 1, 2, 3]));
    await writeFirmware(device, manifest, images, () => {}, true);
    expect(mocks.loader.readFlash).not.toHaveBeenCalled();
    expect(mocks.loader.flashMd5sum).not.toHaveBeenCalled();
    expect(mocks.loader.writeFlash).toHaveBeenCalledTimes(1);
    expect(mocks.loader.writeFlash.mock.calls[0][0].eraseAll).toBe(false);
  });
  it("layout khớp được cập nhật, không cần đọc bulk hoặc xác nhận cài mới",async()=>{
    mocks.loader.flashMd5sum.mockResolvedValue(bytesToHex(md5(images[1].data)).toUpperCase());
    const phase=vi.fn();
    await writeFirmware(device,manifest,images,()=>{},false,phase);
    expect(phase.mock.calls).toEqual([["layout"],["write"]]);
    expect(mocks.loader.readFlash).not.toHaveBeenCalled();
  });
  it.each(["timeout","invalid checksum"])("%s ở kiểm tra layout không được bắt đầu ghi",async(reason)=>{
    if(reason==="timeout")mocks.loader.flashMd5sum.mockRejectedValueOnce(Error("Timeout waiting for checksum"));
    else mocks.loader.flashMd5sum.mockResolvedValue("bad");
    const phase=vi.fn();
    await expect(writeFirmware(device,manifest,images,()=>{},false,phase)).rejects.toThrow();
    expect(phase.mock.calls).toEqual([["layout"]]);
    expect(mocks.loader.writeFlash).not.toHaveBeenCalled();
  });
});

describe('Nhiều dòng ESP32',()=>{
 it.each([['ESP32',0,'4MB',4194304],['ESP32-S2',2,'4MB',4194304],['ESP32-S3',9,'8MB',8388608]] as const)('nhận %s với flash đúng profile',async(chip,chip_id,size,flash_bytes)=>{
  mocks.loader.chip.CHIP_NAME=chip;mocks.loader.chip.IMAGE_CHIP_ID=chip_id;mocks.loader.readReg.mockResolvedValue(0);mocks.loader.detectFlashSize.mockResolvedValue(size);
  const result=await connectDevice({} as SerialPort,()=>{},{chip,chip_id,flash_bytes});expect(result.chip).toBe(chip);
  if(chip_id===0){expect(mocks.loader.getSecurityInfo).not.toHaveBeenCalled();expect(mocks.loader.readReg).toHaveBeenCalledWith(0x3ff5a018);}
 });
 it('ESP32 classic chặn secure boot và encryption bằng eFuse trước stub',async()=>{
  mocks.loader.chip.CHIP_NAME='ESP32';mocks.loader.chip.IMAGE_CHIP_ID=0;
  for(const [crypt,boot] of [[1<<20,0],[0,1<<4],[0,1<<5]]){
   mocks.loader.readReg.mockImplementation(async(address:number)=>address===0x3ff5a000?crypt:boot);
   await expect(connectDevice({} as SerialPort,()=>{},{chip:'ESP32',chip_id:0,flash_bytes:4194304})).rejects.toThrow(/Secure Boot/);
  }
  expect(mocks.loader.runStub).not.toHaveBeenCalled();
 });
 it('ESP32 classic không bỏ qua lỗi đọc eFuse',async()=>{
  mocks.loader.chip.CHIP_NAME='ESP32';mocks.loader.chip.IMAGE_CHIP_ID=0;mocks.loader.readReg.mockRejectedValueOnce(Error('read failed'));
  await expect(connectDevice({} as SerialPort,()=>{},{chip:'ESP32',chip_id:0,flash_bytes:4194304})).rejects.toThrow('read failed');expect(mocks.loader.runStub).not.toHaveBeenCalled();
 });
 it('S3 8MB chặn flash 4MB và chặn đổi gói sau kết nối',async()=>{
  mocks.loader.chip.CHIP_NAME='ESP32-S3';mocks.loader.chip.IMAGE_CHIP_ID=9;
  await expect(connectDevice({} as SerialPort,()=>{},{chip:'ESP32-S3',chip_id:9,flash_bytes:8388608})).rejects.toThrow('8MB');
  await expect(writeFirmware(device,{...manifest,chip:'ESP32-S3',chip_id:9,flash_bytes:8388608},images,()=>{})).rejects.toThrow('không khớp');expect(mocks.loader.writeFlash).not.toHaveBeenCalled();
 });
});

it('không chạy stub nếu security response thiếu flags',async()=>{
 mocks.loader.getSecurityInfo.mockResolvedValue({parsedFlags:{},flashCryptCnt:0});
 await expect(connectDevice({} as SerialPort,()=>{})).rejects.toThrow('Không đọc được');expect(mocks.loader.runStub).not.toHaveBeenCalled();
});


describe("Khởi động từ flash", () => {
  it.each(["ESP32-C3", "ESP32", "ESP32-S2", "ESP32-S3"])("%s thả BOOT trước xung reset rồi thả EN", async (chip) => {
    vi.useFakeTimers();
    try {
      const signals: string[] = [];
      mocks.transport.setDTR.mockImplementation(async (state:boolean)=>{signals.push(`D${Number(state)}`)});
      mocks.transport.setRTS.mockImplementation(async (state:boolean)=>{signals.push(`R${Number(state)}`)});
      const pending=resetDevice({...device,chip});
      await vi.advanceTimersByTimeAsync(199);
      expect(signals).toEqual(["D0", "R1"]);
      await vi.advanceTimersByTimeAsync(201);
      await pending;
      expect(signals).toEqual(["D0", "R1", "R0"]);
      expect(mocks.loader.writeFlash).not.toHaveBeenCalled();
    } finally {vi.useRealTimers();}
  });
  it("lỗi tín hiệu được báo và vẫn cố thả EN/BOOT", async () => {
    mocks.transport.setRTS.mockRejectedValueOnce(Error("USB lost"));
    await expect(resetDevice(device)).rejects.toThrow("USB lost");
    expect(mocks.transport.setDTR).toHaveBeenLastCalledWith(false);
    expect(mocks.transport.setRTS).toHaveBeenLastCalledWith(false);
  });
});
