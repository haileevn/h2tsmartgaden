import {readFileSync} from "node:fs";
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { webcrypto } from "node:crypto";
import {
  validateManifest,
  verifiedImages,
  type FirmwareManifest,
} from "../lib/firmware";
import FlashPage from "../app/flash/page";

const deviceMock = vi.hoisted(() => ({
  connect: vi.fn(),
  write: vi.fn(),
  disconnect: vi.fn(),
  reset: vi.fn(),
}));
vi.mock("../lib/flash-device", () => ({
  connectDevice: deviceMock.connect,
  writeFirmware: deviceMock.write,
  disconnectDevice: deviceMock.disconnect,
  resetDevice: deviceMock.reset,
}));
vi.mock("next/link", () => ({
  default: ({ children, href, ...props }: React.ComponentProps<"a">) => (
    <a href={href} {...props}>
      {children}
    </a>
  ),
}));

const bytes = new Uint8Array(24);
bytes[0] = 0xe9;
bytes[12] = 5;
const buffer = bytes.buffer;
let manifest: FirmwareManifest;
let requestPort: ReturnType<typeof vi.fn>;
let serial: EventTarget;
let connected: {
  loader: { after: ReturnType<typeof vi.fn> };
  transport: object;
  port: EventTarget;
  chip: string;
  mac: string;
  flashSize: string;
};

beforeEach(async () => {
  const hash = Array.from(
    new Uint8Array(await webcrypto.subtle.digest("SHA-256", buffer)),
  )
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
  manifest = {
    schema_version: 1,
    name: "H2T Smart Pot Firmware",
    architecture_version: "V5",
    release_id: "1234567890abcdef",
    chip: "ESP32-C3",
    chip_id: 5,
    flash_bytes: 4194304,
    build_profile: "esp32-c3-devkitm-1",
    hardware_verified: false,
    erase_all: false,
    nvs: { offset: 0x9000, size: 0x5000 },
    files: [
      { name: "bootloader.bin", address: 0 },
      { name: "partitions.bin", address: 0x8000 },
      { name: "boot_app0.bin", address: 0xe000 },
      { name: "firmware.bin", address: 0x10000 },
    ].map((f) => ({
      ...f,
      size: bytes.length,
      sha256: hash,
      url: `/api/v1/firmware/files/1234567890abcdef/${f.name}`,
    })),
  };
  Object.defineProperty(globalThis, "crypto", {
    value: webcrypto,
    configurable: true,
  });
  Object.defineProperty(window, "isSecureContext", {
    value: true,
    configurable: true,
  });
  const port = new EventTarget();
  requestPort = vi.fn().mockResolvedValue(port);
  serial = new EventTarget();
  Object.assign(serial, { requestPort });
  Object.defineProperty(navigator, "serial", {
    value: serial,
    configurable: true,
  });
  connected = {
    loader: { after: deviceMock.reset.mockResolvedValue(undefined) },
    transport: {},
    port,
    chip: "ESP32-C3",
    mac: "11:22:33:44:55:66",
    flashSize: "4MB",
  };
  deviceMock.connect.mockResolvedValue(connected);
  deviceMock.disconnect.mockResolvedValue(undefined);
  deviceMock.write.mockImplementation(async (_d, _m, _i, onProgress) => {
    onProgress(50, "firmware.bin");
    onProgress(100, "verified");
  });
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) =>
      url.endsWith("/boards")?{ok:true,json:async()=>JSON.parse(readFileSync("../../firmware/boards.json","utf8")).map((b:object)=>({...b,available:true}))}:url.endsWith("/access")||url.endsWith("/authorize")?{ok:true,json:async()=>({allowed:true,can_manage:false})}:url.endsWith("/manifest")
        ? { ok: true, json: async () => structuredClone(manifest) }
        : { ok: true, arrayBuffer: async () => buffer.slice(0) },
    ),
  );
});
afterEach(() => {
  cleanup();
  vi.clearAllMocks();
  vi.unstubAllGlobals();
});

async function select() {
  render(<FlashPage />);
  const button = screen.getByRole("button", { name: "Chọn cổng USB" });
  await waitFor(() =>
    expect((button as HTMLButtonElement).disabled).toBe(false),
  );
  fireEvent.click(button);
  await screen.findByText(/MAC 11:22:33:44:55:66/);
}
function confirm() {
  for (const checkbox of screen.getAllByRole("checkbox").slice(0, 2))
    fireEvent.click(checkbox);
}

describe("Gói firmware", () => {
  it("chặn URL bên ngoài, offset sai và erase-all", () => {
    expect(() => validateManifest({ ...manifest, erase_all: true })).toThrow();
    expect(() =>
      validateManifest({
        ...manifest,
        files: manifest.files.map((f, i) =>
          i ? f : { ...f, url: "https://evil.example/boot.bin" },
        ),
      }),
    ).toThrow();
    expect(() =>
      validateManifest({
        ...manifest,
        files: manifest.files.map((f, i) =>
          i ? f : { ...f, address: 0x1000 },
        ),
      }),
    ).toThrow();
  });
  it("kiểm tra SHA-256 tất cả tệp trước khi trả gói ghi", async () => {
    expect(await verifiedImages(manifest)).toHaveLength(4);
  });
  it("checksum sai chặn nạp", async () => {
    manifest.files[0].sha256 = "0".repeat(64);
    await expect(verifiedImages(manifest)).rejects.toThrow("SHA-256");
  });
});

describe("Trang nạp USB", () => {
  it("trình duyệt không hỗ trợ có hướng dẫn Chrome/Edge và khóa chọn cổng", async () => {
    Object.defineProperty(navigator, "serial", {
      value: undefined,
      configurable: true,
    });
    delete (navigator as unknown as { serial?: unknown }).serial;
    render(<FlashPage />);
    await screen.findByText("Trình duyệt này chưa hỗ trợ Web Serial");
    expect(
      (
        screen.getByRole("button", {
          name: "Chọn cổng USB",
        }) as HTMLButtonElement
      ).disabled,
    ).toBe(true);
  });
  it("HTTPS/localhost bắt buộc", async () => {
    Object.defineProperty(window, "isSecureContext", {
      value: false,
      configurable: true,
    });
    render(<FlashPage />);
    await screen.findByText("Cần kết nối an toàn");
    expect(
      (
        screen.getByRole("button", {
          name: "Chọn cổng USB",
        }) as HTMLButtonElement
      ).disabled,
    ).toBe(true);
  });
  it("chọn cổng, kiểm tra, xác nhận rồi ghi và reset", async () => {
    await select();
    const write = screen.getByRole("button", { name: /Nạp H2T Firmware/ });
    expect((write as HTMLButtonElement).disabled).toBe(true);
    expect(deviceMock.write).not.toHaveBeenCalled();
    confirm();
    fireEvent.click(write);
    await screen.findByText("Firmware đã được nạp và xác minh");
    expect(deviceMock.write).toHaveBeenCalledTimes(1);
    await waitFor(() => expect(deviceMock.reset).toHaveBeenCalledWith(connected));
    expect(deviceMock.write.mock.invocationCallOrder[0]).toBeLessThan(deviceMock.reset.mock.invocationCallOrder[0]);
    await waitFor(() => expect(deviceMock.disconnect).toHaveBeenCalled());
  });
  it("hủy hộp chọn cổng không ghi thiết bị", async () => {
    requestPort.mockRejectedValue(new DOMException("cancel", "NotFoundError"));
    render(<FlashPage />);
    const button = screen.getByRole("button", { name: "Chọn cổng USB" });
    await waitFor(() =>
      expect((button as HTMLButtonElement).disabled).toBe(false),
    );
    fireEvent.click(button);
    await screen.findByText(/Bạn chưa chọn cổng USB/);
    expect(deviceMock.write).not.toHaveBeenCalled();
  });
  it("lỗi sai chip không cho nạp", async () => {
    deviceMock.connect.mockRejectedValue(
      Error("Đã nhận ESP32-S3. Gói này chỉ nạp cho ESP32-C3."),
    );
    render(<FlashPage />);
    const button = screen.getByRole("button", { name: "Chọn cổng USB" });
    await waitFor(() =>
      expect((button as HTMLButtonElement).disabled).toBe(false),
    );
    fireEvent.click(button);
    await screen.findByText(/Đã nhận ESP32-S3/);
    expect(
      (
        screen.getByRole("button", {
          name: /Nạp H2T Firmware/,
        }) as HTMLButtonElement
      ).disabled,
    ).toBe(true);
  });
  it("checksum sai không gọi ghi flash", async () => {
    manifest.files[0].sha256 = "0".repeat(64);
    await select();
    confirm();
    fireEvent.click(screen.getByRole("button", { name: /Nạp H2T Firmware/ }));
    const checksumMessages = await screen.findAllByText(/Checksum SHA-256/);
    expect(checksumMessages.length).toBeGreaterThan(0);
    expect(deviceMock.write).not.toHaveBeenCalled();
    expect(deviceMock.reset).not.toHaveBeenCalled();
  });
  it("lỗi ghi không báo thành công và đóng cổng", async () => {
    await select();
    deviceMock.write.mockRejectedValueOnce(Error("USB disconnected"));
    confirm();
    fireEvent.click(screen.getByRole("button", { name: /Nạp H2T Firmware/ }));
    await screen.findByText("USB disconnected");
    expect(screen.queryByText("Firmware đã được nạp và xác minh")).toBeNull();
    expect(deviceMock.disconnect).toHaveBeenCalled();
    expect(deviceMock.reset).not.toHaveBeenCalled();
  });
  it("reset lỗi giữ kết quả ghi và cho thử lại mà không ghi firmware lần nữa", async () => {
    await select();
    deviceMock.reset.mockRejectedValueOnce(Error("signal failed"));
    confirm();
    fireEvent.click(screen.getByRole("button", {name:/Nạp H2T Firmware/}));
    await screen.findAllByText(/Không gửi trọn tín hiệu khởi động lại:/);
    expect(screen.getByText("Firmware đã được nạp và xác minh")).toBeTruthy();
    expect(deviceMock.disconnect).not.toHaveBeenCalled();
    expect(screen.queryByRole("button", {name:"Đã gửi tín hiệu khởi động lại"})).toBeNull();
    fireEvent.click(screen.getByRole("button", {name:"Khởi động lại ESP32"}));
    await waitFor(()=>expect(deviceMock.reset).toHaveBeenCalledTimes(2));
    await waitFor(()=>expect(deviceMock.disconnect).toHaveBeenCalledTimes(1));
    expect(deviceMock.write).toHaveBeenCalledTimes(1);
    expect((screen.getByRole("button", {name:"Đã gửi tín hiệu khởi động lại"}) as HTMLButtonElement).disabled).toBe(true);
  });
  it("giữ khóa thao tác khi reset và USB ngắt không làm mất kết quả xác minh", async () => {
    let finish!:()=>void;
    deviceMock.reset.mockImplementationOnce(()=>new Promise<void>(resolve=>{finish=resolve}));
    await select();confirm();
    fireEvent.click(screen.getByRole("button",{name:/Nạp H2T Firmware/}));
    await screen.findByRole("button",{name:"Đang khởi động lại…"});
    expect((screen.getByRole("button",{name:"Đang khởi động lại…"}) as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByRole("button",{name:"Chọn cổng khác"}) as HTMLButtonElement).disabled).toBe(true);
    const event=new Event("disconnect");
    Object.defineProperty(event,"target",{value:connected.port});
    serial.dispatchEvent(event);
    finish();
    await waitFor(()=>expect(deviceMock.disconnect).toHaveBeenCalled());
    expect(screen.getByText("Firmware đã được nạp và xác minh")).toBeTruthy();
    expect(screen.queryByText(/Thiết bị đã rút USB/)).toBeNull();
  });
  it("rút USB cập nhật lỗi và khóa nạp", async () => {
    await select();
    const event = new Event("disconnect");
    Object.defineProperty(event, "target", { value: connected.port });
    serial.dispatchEvent(event);
    await screen.findByText(/Thiết bị đã rút USB/);
    expect(
      (
        screen.getByRole("button", {
          name: /Nạp H2T Firmware/,
        }) as HTMLButtonElement
      ).disabled,
    ).toBe(true);
    expect(deviceMock.write).not.toHaveBeenCalled();
  });
  it("không mở hộp chọn cổng hai lần khi nhấn liên tiếp", async () => {
    requestPort.mockImplementationOnce(() => new Promise(() => {}));
    render(<FlashPage />);
    const choose = screen.getByRole("button", { name: "Chọn cổng USB" });
    await waitFor(() =>
      expect((choose as HTMLButtonElement).disabled).toBe(false),
    );
    fireEvent.click(choose);
    fireEvent.click(choose);
    expect(requestPort).toHaveBeenCalledTimes(1);
  });
  it("đang ghi thì khóa các nút, chưa báo thành công trước xác minh", async () => {
    let finish!: () => void;
    deviceMock.write.mockImplementationOnce(
      () =>
        new Promise<void>((resolve) => {
          finish = resolve;
        }),
    );
    await select();
    confirm();
    fireEvent.click(screen.getByRole("button", { name: /Nạp H2T Firmware/ }));
    await waitFor(() => expect(deviceMock.write).toHaveBeenCalledTimes(1));
    expect(
      (screen.getByRole("button", { name: /Đang nạp…/ }) as HTMLButtonElement)
        .disabled,
    ).toBe(true);
    expect(
      (
        screen.getByRole("button", {
          name: "Ngắt kết nối",
        }) as HTMLButtonElement
      ).disabled,
    ).toBe(true);
    expect(screen.queryByText("Firmware đã được nạp và xác minh")).toBeNull();
    expect(deviceMock.reset).not.toHaveBeenCalled();
    finish();
    await screen.findByText("Firmware đã được nạp và xác minh");
  });
  it("chưa được cấp quyền thì không tải gói hoặc mở USB",async()=>{
    vi.stubGlobal("fetch",vi.fn(async()=>({ok:false,status:403,json:async()=>({detail:"Tài khoản chưa được admin cấp quyền nạp firmware"})})));
    render(<FlashPage/>);await screen.findByText("Tài khoản chưa được admin cấp quyền nạp firmware");
    expect((screen.getByRole("button",{name:"Chọn cổng USB"}) as HTMLButtonElement).disabled).toBe(true);
    expect(requestPort).not.toHaveBeenCalled();expect(deviceMock.write).not.toHaveBeenCalled();
  });
  it("quyền bị thu hồi sau khi đã tải gói vẫn không ghi flash",async()=>{
    await select();const original=globalThis.fetch;
    vi.stubGlobal("fetch",vi.fn(async (url:string,options?:RequestInit)=>url.endsWith("/authorize")?{ok:false,status:403,json:async()=>({detail:"Admin đã thu hồi quyền flash"})}:original(url,options)));
    confirm();fireEvent.click(screen.getByRole("button",{name:/Nạp H2T Firmware/}));
    await screen.findByText("Admin đã thu hồi quyền flash");expect(deviceMock.write).not.toHaveBeenCalled();expect(deviceMock.disconnect).toHaveBeenCalled();
  });

});
