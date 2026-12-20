"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  ArrowUpRight,
  Check,
  CheckCircle2,
  ChevronDown,
  Circle,
  Cpu,
  Download,
  FileCheck2,
  Leaf,
  LoaderCircle,
  PlugZap,
  RefreshCw,
  ShieldCheck,
  Terminal,
  Unplug,
  Usb,
  AlertTriangle,
} from "lucide-react";
import {
  loadManifest,
  serialError,
  verifiedImages,
  type FirmwareManifest,
} from "../../lib/firmware";
import {
  connectDevice,
  disconnectDevice,
  resetDevice,
  writeFirmware,
  type ConnectedDevice,
} from "../../lib/flash-device";
import { checkFlashAccess } from "../../lib/flash-access";
import {DEFAULT_BOARD, loadBoards, type BoardId, type BoardProfile} from "../../lib/board-profiles";
import WiringGuide from "../../components/wiring-guide";
import {Toast, type ToastTone} from "../../components/ui/toast";
import "./flash.css";

type Stage =
  | "idle"
  | "selecting"
  | "connecting"
  | "connected"
  | "checking"
  | "writing"
  | "resetting"
  | "done"
  | "error";
export default function FlashPage() {
  const [studioAllowed,setStudioAllowed]=useState(false);
  const [boards,setBoards]=useState<BoardProfile[]>([]),[boardId,setBoardId]=useState<BoardId>(DEFAULT_BOARD);
  const board=boards.find(b=>b.id===boardId);
  const packageRequest=useRef(0);
  const [manifest, setManifest] = useState<FirmwareManifest | null>(null),
    [packageError, setPackageError] = useState(""),
    [permission, setPermission] = useState(false),
    [error, setError] = useState(""),
    [stage, setStage] = useState<Stage>("idle"),
    [supported, setSupported] = useState<boolean | null>(null),
    [secure, setSecure] = useState(true),
    [deviceInfo, setDeviceInfo] = useState<{
      chip: string;
      mac: string;
      flashSize: string;
    } | null>(null),
    [safe, setSafe] = useState(false),
    [confirmed, setConfirmed] = useState(false),
    [replaceLayout, setReplaceLayout] = useState(false),
    [progress, setProgress] = useState(0),
    [currentFile, setCurrentFile] = useState(""),
    [logs, setLogs] = useState<string[]>([]),
    [resetSent, setResetSent] = useState(false),
    [portLost, setPortLost] = useState(false),
    [toast, setToast] = useState<{message:string;tone:ToastTone}|null>(null);
  const device = useRef<ConnectedDevice | null>(null),
    port = useRef<SerialPort | null>(null),
    active = useRef(false),
    mounted = useRef(true),
    finished = useRef(false),
    logEnd = useRef<HTMLDivElement>(null);
  const append = useCallback((message: string) => {
    if (mounted.current)
      setLogs((previous) =>
        [
          ...previous,
          `${new Date().toLocaleTimeString("vi-VN")}  ${message.replace(/\x1b\[[0-9;]*m/g, "")}`,
        ].slice(-250),
      );
  }, []);
  const busy = ["selecting", "connecting", "checking", "writing", "resetting"].includes(
    stage,
  );
  const verified = stage === "done" || stage === "resetting";
  const writing = stage === "checking" || stage === "writing";
  useEffect(()=>{if(error)setToast({message:error,tone:"error"})},[error]);
  async function reloadPackage(selected:BoardId=boardId) {
    const request=++packageRequest.current;
    setPackageError("");
    setManifest(null);
    try {
      const access=await checkFlashAccess();
      setStudioAllowed(Boolean(access.can_manage));
      setPermission(true);
      const loaded=await loadManifest(selected);
      if(mounted.current&&request===packageRequest.current)setManifest(loaded);
    } catch (e) {
      if(!mounted.current||request!==packageRequest.current)return;
      setPermission(false);
      setPackageError((e as Error).message);
    }
  }
  useEffect(() => {
    mounted.current = true;
    setSupported(Boolean(navigator.serial?.requestPort));
    setSecure(window.isSecureContext);
    reloadPackage();
    loadBoards().then(data=>{if(mounted.current)setBoards(data)}).catch(e=>{if(mounted.current)setPackageError((e as Error).message)});
    const recheck = async () => {
      if (active.current) return;
      try {
        await checkFlashAccess();
        if (mounted.current) setPermission(true);
      } catch (e) {
        if (!mounted.current) return;
        setPermission(false);
        setError((e as Error).message);
        await release();
        setStage("error");
      }
    };
    const timer = window.setInterval(recheck, 15000);
    window.addEventListener("focus", recheck);
    const unload = (e: BeforeUnloadEvent) => {
      if (active.current) {
        e.preventDefault();
        e.returnValue = "";
      }
    };
    const removed = (e: Event) => {
      if (e.target === port.current) {
        setPortLost(true);
        setDeviceInfo(null);
        if (!finished.current) {
          setStage("error");
          setError(
            "Thiết bị đã rút USB. Nếu đang nạp, cắm lại và nạp lại toàn bộ gói.",
          );
        }
        append("Thiết bị đã ngắt USB.");
      }
    };
    window.addEventListener("beforeunload", unload);
    navigator.serial?.addEventListener("disconnect", removed);
    return () => {
      mounted.current = false;
      window.clearInterval(timer);
      window.removeEventListener("focus", recheck);
      window.removeEventListener("beforeunload", unload);
      navigator.serial?.removeEventListener("disconnect", removed);
      if (device.current) void disconnectDevice(device.current).catch(() => {});
    };
  }, [append]);
  useEffect(() => {
    if (logEnd.current?.parentElement)
      logEnd.current.parentElement.scrollTop =
        logEnd.current.parentElement.scrollHeight;
  }, [logs]);
  async function release() {
    const connected = device.current;
    device.current = null;
    port.current = null;
    if (connected) await disconnectDevice(connected).catch(() => {});
    setDeviceInfo(null);
  }
  async function choosePort() {
    if (
      active.current ||
      busy ||
      !supported ||
      !secure ||
      !manifest ||
      !permission
    )
      return;
    active.current = true;
    setError("");
    setStage("selecting");
    setPortLost(false);
    finished.current = false;
    setSafe(false);
    setConfirmed(false);
    setReplaceLayout(false);
    setResetSent(false);
    try {
      // requestPort must execute directly from the user's click, before async module loading.
      const selected = await navigator.serial.requestPort();
      await checkFlashAccess();
      await release();
      port.current = selected;
      active.current = true;
      setStage("connecting");
      append("Đang đồng bộ bootloader qua USB ở 115200 baud…");
      const connected = await connectDevice(selected, append, manifest);
      if (!mounted.current) {
        await disconnectDevice(connected);
        return;
      }
      device.current = connected;
      setDeviceInfo({
        chip: connected.chip,
        mac: connected.mac,
        flashSize: connected.flashSize,
      });
      setStage("connected");
      append(`Đã xác minh ${connected.chip}, flash ${connected.flashSize}. Chưa ghi firmware.`);
    } catch (e) {
      setError(serialError(e));
      setStage(device.current ? "connected" : "error");
      port.current = device.current?.port || null;
    } finally {
      active.current = false;
    }
  }
  async function flash() {
    const connected = device.current;
    if (
      active.current ||
      !permission ||
      !connected ||
      !manifest ||
      !safe ||
      !confirmed ||
      busy
    )
      return;
    active.current = true;
    finished.current = false;
    setProgress(0);
    setCurrentFile("");
    setError("");
    setStage("checking");
    append("Đang tải và kiểm tra SHA-256 của toàn bộ gói trước khi ghi…");
    let flashStarted = false;
    try {
      const images = await verifiedImages(manifest, (name) => {
        setCurrentFile(name);
        append(`Kiểm tra ${name}`);
      });
      if (!mounted.current) return;
      await checkFlashAccess(manifest.release_id, boardId);
      setCurrentFile("");
      append(
        replaceLayout ? "Đã kiểm tra SHA-256. Đã chọn thay layout có xác nhận." : "Đã kiểm tra SHA-256. Đang kiểm tra checksum bảng phân vùng 0x8000 trước khi ghi.",
      );
      await writeFirmware(
        connected,
        manifest,
        images,
        (value, file) => {
          if (mounted.current) {
            setProgress(value);
            setCurrentFile(file);
          }
        },
        replaceLayout,
        (phase) => {
          if (phase === "write") {
            flashStarted = true;
            setStage("writing");
            append("Kiểm tra layout hoàn tất. Bắt đầu ghi flash qua USB.");
          }
        },
      );
      finished.current = true;
      append("Hoàn tất. Tất cả tệp đã được đối chiếu MD5 với dữ liệu trong flash.");
      await restartVerifiedDevice();
    } catch (e) {
      setError(serialError(e));
      setStage("error");
      append(`Lỗi: ${serialError(e)}`);
      append(flashStarted ? "Đã dừng trong lúc ghi/xác minh. Chưa xác nhận nạp thành công; có thể đã ghi một phần." : "Đã dừng ở bước kiểm tra trước khi ghi. Chưa gửi lệnh ghi flash.");
      await release();
      setSafe(false);
      setConfirmed(false);
    } finally {
      active.current = false;
    }
  }
  async function restartVerifiedDevice() {
    const connected = device.current;
    if (!connected) return;
    setStage("resetting");
    setError("");
    append("Đang gửi tín hiệu khởi động lại ESP32… Thả nút BOOT và RESET/EN.");
    try {
      await resetDevice(connected);
      setResetSent(true);
      append("Đã gửi tín hiệu khởi động lại. Kiểm tra OLED/thiết bị; chưa xác nhận firmware đã chạy.");
      await release();
    } catch (e) {
      const message = `Firmware đã được ghi và xác minh. Không gửi trọn tín hiệu khởi động lại: ${serialError(e)} Thả BOOT và RESET/EN rồi thử lại. Nếu USB đã ngắt hoặc board chưa chạy, nhấn rồi thả RESET/EN một lần hoặc rút/cắm lại USB.`;
      setError(message);
      append(message);
    } finally {
      setStage("done");
    }
  }
  async function reboot() {
    if (active.current || !device.current || busy || !finished.current) return;
    active.current = true;
    try {
      await restartVerifiedDevice();
    } finally {
      active.current = false;
    }
  }
  async function disconnect() {
    if (active.current || busy) return;
    await release();
    setStage("idle");
    setSafe(false);
    setConfirmed(false);
    append("Đã đóng cổng USB.");
  }
  function downloadLog() {
    const url = URL.createObjectURL(
      new Blob([logs.join("\n")], { type: "text/plain;charset=utf-8" }),
    );
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "h2t-flash-log.txt";
    anchor.click();
    URL.revokeObjectURL(url);
  }
  const status =
    verified
      ? "Đã nạp và xác minh"
      : writing
        ? "Đang nạp firmware"
        : stage === "connecting"
          ? "Đang nhận diện thiết bị"
          : deviceInfo
            ? "Đã kết nối USB"
            : "Chưa kết nối thiết bị";
  return (
    <div className="flasher"><Toast message={toast?.message} tone={toast?.tone} onClose={()=>setToast(null)}/>
      <header className="flash-header">
        <Link
          href="/"
          className="flash-brand"
          aria-disabled={busy}
          onClick={(e) => {
            if (busy) e.preventDefault();
          }}
        >
          <span>
            <Leaf size={23} />
          </span>
          <strong>H2T</strong>
          <i />
          Smart Garden <em>DEVICE TOOLS</em>
        </Link>
        <Link
          href="/"
          aria-disabled={busy}
          onClick={(e) => {
            if (busy) e.preventDefault();
          }}
          className="flash-back"
        >
          <ArrowLeft size={15} />
          Về khu vườn
        </Link>
      </header>
      <main className="flash-main">
        <div className="flash-intro">
          <div>
            <p className="flash-eyebrow">
              <span /> H2T SMART POT · {board?.chip||"ESP32"}
            </p>
            <h1>
              Một kết nối nhỏ.
              <br />
              <span>Sẵn sàng cho khu vườn.</span>
            </h1>
            <p>
              Nạp H2T Smart Pot Firmware trực tiếp qua cổng USB.
              <br className="desktop-break" /> Không cần cài Arduino IDE hay
              nhập lệnh.
            </p>
          </div>
          <div className="board-art" aria-hidden="true">
            <div className="board-pins left" />
            <div className="board-pins right" />
            <div className="board-usb" />
            <div className="board-chip">
              <Cpu size={42} strokeWidth={1} />
              <span>{board?.chip||"ESP32"}</span>
            </div>
            <span className="board-dot" />
            <small>H2T SMART POT</small>
          </div>
        </div>
        <section className="flash-board-select" aria-label="Chọn firmware theo board"><label>Dòng ESP32 / board tham chiếu<select aria-label="Chọn dòng ESP32" value={boardId} disabled={busy||Boolean(deviceInfo)||!boards.length} onChange={e=>{const id=e.target.value as BoardId;setBoardId(id);setSafe(false);setConfirmed(false);setReplaceLayout(false);setError("");setStage("idle");setProgress(0);setResetSent(false);void reloadPackage(id);}}>{boards.map(b=><option key={b.id} value={b.id} disabled={!b.available}>{b.name}{b.available?"":" · Chưa có gói build"}</option>)}</select></label><p>{deviceInfo?"Đóng cổng USB để đổi board. ":"Chọn đúng model trước khi kết nối. "}Trang tự kiểm tra chip và dung lượng flash, chặn nạp nhầm. <a href="#wiring-title">Xem sơ đồ đấu dây bên dưới</a>.</p></section>
        <div className="flash-layout">
          <div className="flash-workflow">
            <div className="flash-status-bar">
              <span className={`flash-dot ${deviceInfo ? "on" : ""}`} />
              <strong>{status}</strong>
              <span className="flash-local">
                <ShieldCheck size={14} />
                USB trực tiếp trên máy bạn
              </span>
            </div>
            {supported === false && (
              <div className="flash-notice" role="alert">
                <AlertTriangle size={20} />
                <div>
                  <strong>Trình duyệt này chưa hỗ trợ Web Serial</strong>
                  <p>
                    Mở{" "}
                    <code>
                      {typeof location !== "undefined"
                        ? `${location.origin}/flash`
                        : "http://localhost:3300/flash"}
                    </code>{" "}
                    bằng Chrome hoặc Edge trên máy tính để chọn cổng USB.
                    Safari, Firefox và trình duyệt nhúng có thể không hỗ trợ.
                  </p>
                </div>
              </div>
            )}
            {!secure && (
              <div className="flash-notice error" role="alert">
                <AlertTriangle size={19} />
                <div>
                  <strong>Cần kết nối an toàn</strong>
                  <p>
                    Mở trang qua localhost hoặc HTTPS để trình duyệt cho phép
                    chọn cổng USB.
                  </p>
                </div>
              </div>
            )}
            {error && (
              <div className="flash-notice error" role="alert">
                <AlertTriangle size={19} />
                <div>
                  <strong>Chưa thể hoàn tất thao tác</strong>
                  <p>{error}</p>
                </div>
              </div>
            )}
            <section className="flash-step">
              <div
                className={`step-number ${deviceInfo || verified ? "complete" : ""}`}
              >
                {deviceInfo || verified ? <Check size={18} /> : "01"}
              </div>
              <div className="step-content">
                <div className="step-title">
                  <h2>Kết nối thiết bị</h2>
                  <span className="step-chip">USB SERIAL</span>
                </div>
                <p>
                  Cắm {board?.chip||"ESP32"} bằng cáp USB có truyền dữ liệu, rồi chọn đúng
                  cổng của thiết bị.
                </p>
                {deviceInfo && (
                  <div className="detected-device">
                    <span className="detected-icon">
                      <Cpu size={24} />
                    </span>
                    <div>
                      <strong>
                        {deviceInfo.chip}
                        <span>Đã nhận diện</span>
                      </strong>
                      <p>
                        MAC {deviceInfo.mac} · Flash {deviceInfo.flashSize}
                      </p>
                    </div>
                  </div>
                )}
                <div className="flash-actions">
                  <button
                    className="flash-button primary"
                    onClick={choosePort}
                    disabled={
                      busy || !supported || !secure || !manifest || !permission
                    }
                  >
                    {stage === "selecting" || stage === "connecting" ? (
                      <LoaderCircle size={17} className="spin" />
                    ) : (
                      <Usb size={17} />
                    )}{" "}
                    {deviceInfo ? "Chọn cổng khác" : "Chọn cổng USB"}
                  </button>
                  {deviceInfo && (
                    <button
                      className="flash-button secondary"
                      onClick={disconnect}
                      disabled={busy}
                    >
                      <Unplug size={16} />
                      Ngắt kết nối
                    </button>
                  )}
                </div>
                <small className="step-hint">
                  Đóng Serial Monitor hoặc ứng dụng khác đang sử dụng cổng trước
                  khi kết nối.
                </small>
              </div>
            </section>
            <section
              className={`flash-step ${!deviceInfo && !verified ? "inactive" : ""}`}
            >
              <div
                className={`step-number ${verified ? "complete" : ""}`}
              >
                {verified ? <Check size={18} /> : "02"}
              </div>
              <div className="step-content">
                <div className="step-title">
                  <h2>Kiểm tra trước khi nạp</h2>
                  <ShieldCheck size={18} />
                </div>
                <p>
                  Gói hiện tại dành cho {board?.chip||manifest?.chip}, flash {(manifest?.flash_bytes||0)/1048576}MB. Việc nạp sẽ ghi lại
                  bootloader, bảng phân vùng, OTA data và ứng dụng.
                </p>
                <label className="flash-check">
                  <input
                    type="checkbox"
                    checked={safe}
                    disabled={!deviceInfo || busy || verified}
                    onChange={(e) => setSafe(e.target.checked)}
                  />
                  <span>
                    Tôi đã ngắt nguồn 12V của van và chỉ cấp nguồn board qua
                    USB.
                  </span>
                </label>
                <label className="flash-check">
                  <input
                    type="checkbox"
                    checked={confirmed}
                    disabled={!deviceInfo || busy || verified}
                    onChange={(e) => setConfirmed(e.target.checked)}
                  />
                  <span>
                    Tôi đã kiểm tra board phù hợp profile {board?.name||manifest?.chip} và đồng ý
                    ghi đè firmware hiện tại.
                  </span>
                </label>
                <label className="flash-check">
                  <input
                    type="checkbox"
                    checked={replaceLayout}
                    disabled={!deviceInfo || busy || verified}
                    onChange={(e) => setReplaceLayout(e.target.checked)}
                  />
                  <span>
                    Cài mới nếu bảng phân vùng khác. Tôi hiểu cấu hình và dữ
                    liệu của firmware cũ có thể không còn dùng được hoặc bị ghi
                    đè.
                  </span>
                </label>
                <div className="preserve-note">
                  <ShieldCheck size={16} />
                  <span>
                    {replaceLayout
                      ? "Đang chọn cài mới cho layout khác. Sao lưu dữ liệu cần giữ trước khi nạp. Trang sẽ thay các vùng thuộc gói H2T."
                      : "Với layout H2T tương thích, NVS và LittleFS không nằm trong gói ghi. Cấu hình cũ, gồm AUTO nếu có, vẫn được giữ. Kiểm tra trước khi cấp nguồn van."}
                  </span>
                </div>
              </div>
            </section>
            <section
              className={`flash-step last ${!deviceInfo && !verified ? "inactive" : ""}`}
            >
              <div
                className={`step-number ${verified ? "complete" : ""}`}
              >
                {verified ? <Check size={18} /> : "03"}
              </div>
              <div className="step-content">
                <div className="step-title">
                  <h2>Nạp firmware</h2>
                  <span className="step-chip">SHA-256 + FLASH CHECK</span>
                </div>
                <p>
                  Trang kiểm tra đủ bốn tệp trước khi ghi và đối chiếu checksum
                  trong flash sau từng tệp. Giữ nguyên cáp USB trong quá trình
                  nạp. Sau khi xác minh thành công, trang tự gửi tín hiệu khởi động lại và đóng cổng USB.
                </p>
                {verified ? (
                  <div className="flash-success" role="status">
                    <CheckCircle2 size={25} />
                    <div>
                      <strong>Firmware đã được nạp và xác minh</strong>
                      <p>
                        {stage === "resetting"
                          ? "Đang tự khởi động lại ESP32. Giữ USB kết nối và thả nút BOOT, RESET/EN."
                          : resetSent
                            ? "Đã gửi tín hiệu khởi động lại và đóng cổng USB. Kiểm tra OLED, rồi mở Cài đặt Wi-Fi để kết nối lại."
                            : "Firmware đã được xác minh. Thả BOOT và RESET/EN rồi nhấn Khởi động lại ESP32; nếu board chưa chạy, nhấn rồi thả RESET/EN một lần."}
                      </p>
                    </div>
                  </div>
                ) : (
                  <>
                    <button
                      className="flash-button primary flash-start"
                      onClick={flash}
                      disabled={
                        !deviceInfo ||
                        !manifest ||
                        !safe ||
                        !confirmed ||
                        busy ||
                        !permission
                      }
                    >
                      {writing ? (
                        <LoaderCircle size={18} className="spin" />
                      ) : (
                        <Download size={18} />
                      )}{" "}
                      {writing ? "Đang nạp…" : "Nạp H2T Firmware"}
                      <ArrowUpRight size={17} />
                    </button>
                    <div
                      className="flash-progress"
                      aria-label="Tiến trình nạp firmware"
                      role="progressbar"
                      aria-valuemin={0}
                      aria-valuemax={100}
                      aria-valuenow={progress}
                    >
                      <div style={{ width: `${progress}%` }} />
                    </div>
                    <div className="flash-progress-caption">
                      <span>
                        {stage === "checking"
                          ? `Đang kiểm tra ${currentFile}`
                          : stage === "writing"
                            ? `Đang ghi ${currentFile}`
                            : "Sẵn sàng khi thiết bị đã kết nối và xác nhận an toàn."}
                      </span>
                      <strong>{progress}%</strong>
                    </div>
                  </>
                )}
                {verified && (
                  <div className="flash-actions">
                    <button
                      className="flash-button primary"
                      onClick={reboot}
                      disabled={busy || !deviceInfo || portLost || resetSent}
                    >
                      <RefreshCw size={16} />
                      {stage === "resetting" ? "Đang khởi động lại…" : resetSent ? "Đã gửi tín hiệu khởi động lại" : "Khởi động lại ESP32"}
                    </button>
                    <button
                      className="flash-button secondary"
                      onClick={disconnect}
                      disabled={busy}
                    >
                      Đóng cổng USB
                    </button>
                  </div>
                )}
              </div>
            </section>
          </div>
          <aside className="flash-aside">
            <section className="firmware-card">
              <div className="firmware-card-top">
                <span className="firmware-icon">
                  <FileCheck2 size={24} />
                </span>
                <span className="build-badge">BUILD VERIFIED</span>
              </div>
              <p className="flash-eyebrow">GÓI NẠP HIỆN TẠI</p>
              <h2>
                H2T Smart Pot
                <br />
                Firmware <span>V5</span>
              </h2>
              <p className="firmware-description">
                {board?.name||manifest?.chip}
                <br />
                Arduino · PlatformIO
              </p>
              {packageError ? (
                <div role="alert" className="package-error">
                  <p>{packageError}</p>
                  <button
                    className="flash-button secondary"
                    onClick={()=>reloadPackage()}
                  >
                    Tải lại gói firmware
                  </button>
                </div>
              ) : manifest ? (
                <>
                  <dl className="firmware-details">
                    <div>
                      <dt>Chip đích</dt>
                      <dd>{manifest.chip}</dd>
                    </div>
                    <div>
                      <dt>Flash yêu cầu</dt>
                      <dd>{manifest.flash_bytes/1048576} MB</dd>
                    </div>
                    <div>
                      <dt>Dung lượng gói</dt>
                      <dd>
                        {(
                          manifest.files.reduce((n, f) => n + f.size, 0) / 1024
                        ).toLocaleString("vi-VN", {
                          maximumFractionDigits: 0,
                        })}{" "}
                        KB
                      </dd>
                    </div>
                    <div>
                      <dt>Build</dt>
                      <dd>
                        <code>{manifest.release_id.slice(0, 8)}</code>
                      </dd>
                    </div>
                  </dl>
                  <details className="firmware-files">
                    <summary>
                      Xem bốn tệp trong gói
                      <ChevronDown size={14} />
                    </summary>
                    {manifest.files.map((f) => (
                      <div key={f.name}>
                        <a href={f.url} download>
                          {f.name}
                          <Download size={12} />
                        </a>
                        <small>
                          0x{f.address.toString(16).padStart(5, "0")} ·{" "}
                          {(f.size / 1024).toFixed(1)} KB
                        </small>
                      </div>
                    ))}
                  </details>
                </>
              ) : (
                <p className="muted">Đang tải thông tin gói…</p>
              )}
              <div className="profile-note">
                <Circle size={10} />
                <p>
                  {board?.note||"Đối chiếu pinout board trước khi đấu nối."} Chưa được kiểm chứng phần cứng.
                </p>
              </div>
            </section>
            <section className="flash-help">
              <h3>
                <PlugZap size={18} />
                Chưa thấy cổng USB?
              </h3>
              <ol>
                <li>Dùng cáp có truyền dữ liệu và thử cổng USB khác.</li>
                <li>
                  Giữ BOOT, nhấn rồi thả RESET, thả BOOT để vào chế độ nạp.
                </li>
                <li>Nhấn Chọn cổng USB và chọn lại thiết bị.</li>
              </ol>
              <p>
                Không có nút BOOT? Kiểm tra hướng dẫn đúng model board, tránh
                nối tắt GPIO khi chưa xác minh pinout.
              </p>
            </section>
          </aside>
        </div>
        {board&&<WiringGuide board={board}/>}
        <section className="flash-terminal">
          <div>
            <h2>
              <Terminal size={16} />
              Nhật ký nạp
            </h2>
            <button onClick={downloadLog} disabled={!logs.length}>
              <Download size={14} />
              Tải nhật ký
            </button>
          </div>
          <div
            className="terminal-body"
            role="log"
            aria-label="Nhật ký nạp firmware"
          >
            {logs.length ? (
              logs.map((line, i) => <div key={i}>{line}</div>)
            ) : (
              <span>
                Chưa có thao tác USB. Nhật ký sẽ xuất hiện sau khi bạn chọn
                cổng.
              </span>
            )}
            <div ref={logEnd} />
          </div>
        </section>
        <p><Link href="/setup">Tiếp tục: cấu hình Wi-Fi và ghép tài khoản</Link>{studioAllowed&&<> · <Link href="/firmware">Thiết kế profile firmware</Link></>}</p><footer className="flash-footer">
          <span>
            <Leaf size={14} />
            H2T Smart Garden · Công cụ nạp USB
          </span>
          <p>Chỉ admin và tài khoản được cấp quyền mới có thể nạp firmware.</p>
        </footer>
      </main>
    </div>
  );
}
