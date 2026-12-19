"use client";
import { useEffect, useState, FormEvent } from "react";
import { Leaf, ShieldCheck, House } from "lucide-react";
import { FlashPermissions } from "../../components/flash-permissions";
import { Button } from "../../components/ui/button";
import { Toast, type ToastTone } from "../../components/ui/toast";
type Row = Record<string, string | number | null>;
async function request(path: string, body?: unknown) {
  const r = await fetch("/api/v1/platform" + path, {
    method: body ? "POST" : "GET",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    ...(body ? { body: JSON.stringify(body) } : {}),
  });
  const d = await r.json();
  if (!r.ok) throw Error(d.detail || "Không tải được dữ liệu");
  return d;
}
export default function Platform() {
  const [health, setHealth] = useState<Row>({}),
    [tenants, setTenants] = useState<Row[]>([]),
    [plans, setPlans] = useState<Row[]>([]),
    [audit, setAudit] = useState<Row[]>([]),
    [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [busy, setBusy] = useState(false),
    [toast, setToast] = useState<{message:string;tone:ToastTone}|null>(null);
  async function load() {
    try {
      const [h, t, p, a] = await Promise.all([
        request("/health"),
        request("/tenants"),
        request("/plans"),
        request("/audit-logs"),
      ]);
      setHealth(h);
      setTenants(t);
      setPlans(p);
      setAudit(a);
      setError("");
    } catch (e) {
      setToast({message:(e as Error).message,tone:"error"});
    }
  }
  useEffect(() => {
    load();
  }, []);
  async function save(e: FormEvent<HTMLFormElement>, kind: string) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    try {
      await request(
        "/" + kind,
        kind === "plans"
          ? {
              name: f.get("name"),
              device_quota: Number(f.get("devices")),
              house_quota: Number(f.get("houses")),
              member_quota: Number(f.get("members")),
              retention_days: Number(f.get("retention")),
              price_vnd: f.get("price") ? Number(f.get("price")) : null,
            }
          : {
              tenant_id: f.get("tenant"),
              plan_id: f.get("plan"),
              status: "ACTIVE",
              reason: f.get("reason"),
              expires: f.get("expires")
                ? new Date(String(f.get("expires"))).getTime() / 1000
                : null,
            },
      );
      setToast({message:"Đã lưu thay đổi",tone:"success"});
      await load();
    } catch (e) {
      setToast({message:(e as Error).message,tone:"error"});
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="workspace" style={{ maxWidth: 1200, paddingBottom: 40 }}>
      <header style={{ padding: 0, background: "transparent" }}>
        <a className="brand" href="/">
          <span className="brand-mark">
            <Leaf />
          </span>
          H2T <span>Platform Admin</span>
        </a>
        <a href="/" className="muted">
          Về khu vườn
        </a>
      </header>
      <div className="heading" style={{ marginTop: 35 }}>
        <div>
          <p className="eyebrow">H2T SMART GARDEN</p>
          <h1>Toàn cảnh nền tảng</h1>
          <p className="muted">Quản lý tenant, gói dịch vụ và audit log.</p>
        </div>
        <ShieldCheck size={36} />
      </div>
      <Toast message={toast?.message} tone={toast?.tone} onClose={()=>setToast(null)}/>
      <section className="stats">
        {Object.entries(health).map(([key, value]) => (
          <article className="stat" key={key}>
            <div>
              {
                (
                  {
                    users: "Tài khoản",
                    tenants: "Tenant",
                    devices: "Thiết bị",
                    houses: "Nhà",
                    plants: "Cây trồng",
                  } as Record<string, string>
                )[key]
              }
            </div>
            <strong>{value}</strong>
          </article>
        ))}
      </section>
      {Object.keys(health).length > 0 && (
        <>
          <div className="two-columns">
            <section className="card">
              <h2>Cấu hình gói dịch vụ</h2>
              <p className="muted">
                Tên gói đã có sẽ được cập nhật. Giá trống nghĩa là chưa công bố.
              </p>
              <form onSubmit={(e) => save(e, "plans")}>
                <label>
                  Tên gói
                  <input name="name" required />
                </label>
                <div className="two-columns">
                  <label>
                    Quota thiết bị
                    <input
                      name="devices"
                      type="number"
                      min={1}
                      max={100000}
                      required
                      defaultValue={30}
                    />
                  </label>
                  <label>
                    Quota nhà
                    <input
                      name="houses"
                      type="number"
                      min={1}
                      max={10000}
                      required
                      defaultValue={5}
                    />
                  </label>
                  <label>
                    Quota thành viên
                    <input
                      name="members"
                      type="number"
                      min={1}
                      max={10000}
                      required
                      defaultValue={5}
                    />
                  </label>
                  <label>
                    Retention (ngày)
                    <input
                      name="retention"
                      type="number"
                      min={1}
                      max={3650}
                      required
                      defaultValue={30}
                    />
                  </label>
                </div>
                <label>
                  Giá VND
                  <input name="price" type="number" min={0} />
                </label>
                <Button disabled={busy}>Lưu gói</Button>
              </form>
            </section>
            <section className="card">
              <h2>Cấp gói thủ công</h2>
              <p className="muted">Cập nhật quota cloud và ghi audit log.</p>
              <form onSubmit={(e) => save(e, "subscriptions")}>
                <label>
                  Tenant
                  <select name="tenant" required>
                    {tenants.map((t) => (
                      <option key={String(t.id)} value={String(t.id)}>
                        {t.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Gói
                  <select name="plan" required>
                    {plans.map((p) => (
                      <option key={String(p.id)} value={String(p.id)}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Hết hạn (tùy chọn)
                  <input name="expires" type="datetime-local" />
                </label>
                <label>
                  Lý do
                  <input name="reason" minLength={5} maxLength={500} required />
                </label>
                <Button disabled={busy}>Cấp gói</Button>
              </form>
            </section>
          </div>
          <section className="card" style={{marginTop:22}}><h2>Firmware Studio</h2><p className="muted">Thiết kế profile firmware, xem trước OLED và lưu vào box qua USB.</p><a href="/firmware">Mở Firmware Studio quản trị</a></section>
          <FlashPermissions />
          <section className="card" style={{ marginTop: 22 }}>
            <h2>Tenant và quota</h2>
            {tenants.map((t) => (
              <div className="task-row" key={String(t.id)}>
                <House size={17} />
                <div>
                  <strong>{t.name}</strong>
                  <small>{t.id}</small>
                </div>
                <span className="pill green">{t.plan}</span>
                <span className="muted">
                  {t.device_quota} thiết bị · {t.house_quota} nhà
                </span>
              </div>
            ))}
          </section>
          <section className="card" style={{ marginTop: 22 }}>
            <h2>Audit log</h2>
            {audit.map((a) => (
              <div className="task-row" key={String(a.id)}>
                <ShieldCheck size={17} />
                <div>
                  <strong>{a.action}</strong>
                  <small>
                    {a.tenant_id} ·{" "}
                    {new Date(Number(a.created) * 1000).toLocaleString("vi-VN")}
                  </small>
                </div>
              </div>
            ))}
          </section>
        </>
      )}
    </main>
  );
}
