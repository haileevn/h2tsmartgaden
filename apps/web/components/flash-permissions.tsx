"use client";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { ShieldCheck, Search, Usb } from "lucide-react";
import { Button } from "./ui/button";
type Account = {
  id: string;
  name: string;
  email: string;
  is_platform_admin: boolean;
  flash_enabled: boolean;
};
export function FlashPermissions() {
  const [users, setUsers] = useState<Account[]>([]),
    [query, setQuery] = useState(""),
    [filter, setFilter] = useState(""),
    [offset, setOffset] = useState(0),
    [next, setNext] = useState<number | null>(null),
    [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    const response = await fetch(
      `/api/v1/platform/flash-access?q=${encodeURIComponent(filter)}&offset=${offset}`,
      { credentials: "include", cache: "no-store" },
    );
    const body = await response.json();
    if (!response.ok) throw Error(body.detail || "Không tải được quyền flash");
    setUsers(body.users);
    setNext(body.next_offset);
  }, [filter, offset]);
  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, [load]);
  function search(event: FormEvent) {
    event.preventDefault();
    setOffset(0);
    setFilter(query);
  }
  async function toggle(user: Account) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const response = await fetch(
        `/api/v1/platform/users/${user.id}/flash-access`,
        {
          method: "PUT",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ enabled: !user.flash_enabled }),
        },
      );
      const body = await response.json();
      if (!response.ok) throw Error(body.detail || "Không cập nhật được quyền");
      setNotice(
        `${user.flash_enabled ? "Đã thu hồi" : "Đã cấp"} quyền flash cho ${user.email}`,
      );
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="card" style={{ marginTop: 22 }}>
      <div className="section-heading">
        <div>
          <h2>
            <ShieldCheck
              size={19}
              style={{ verticalAlign: "middle", marginRight: 8 }}
            />
            Quyền nạp firmware theo tài khoản
          </h2>
          <p className="muted">
            Chỉ admin nền tảng được cấp hoặc thu hồi. Tài khoản mới mặc định
            không có quyền flash.
          </p>
        </div>
        <a href="/flash" className="button secondary">
          <Usb size={15} />
          Mở trang flash
        </a>
      </div>
      <form
        onSubmit={search}
        style={{ display: "flex", gap: 10, marginBottom: 16 }}
      >
        <input
          aria-label="Tìm tài khoản flash"
          placeholder="Tìm theo email hoặc tên"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <Button variant="secondary" type="submit">
          <Search size={15} />
          Tìm
        </Button>
      </form>
      {error && (
        <p role="alert" className="alert error">
          {error}
        </p>
      )}
      {notice && (
        <p role="status" className="alert success">
          {notice}
        </p>
      )}
      <div>
        {users.map((user) => (
          <div className="task-row" key={user.id}>
            <div>
              <strong>{user.name}</strong>
              <small>{user.email}</small>
            </div>
            <span
              className={`pill ${user.flash_enabled ? "green" : "neutral"}`}
            >
              {user.is_platform_admin
                ? "Admin nền tảng"
                : user.flash_enabled
                  ? "Được phép flash"
                  : "Chưa có quyền"}
            </span>
            {!user.is_platform_admin && (
              <Button
                variant="secondary"
                disabled={busy}
                onClick={() => toggle(user)}
                aria-label={`${user.flash_enabled ? "Thu hồi" : "Cấp"} quyền flash cho ${user.email}`}
              >
                {user.flash_enabled ? "Thu hồi" : "Cấp quyền"}
              </Button>
            )}
          </div>
        ))}
      </div>
      <div
        className="flash-actions"
        style={{ marginTop: 16, display: "flex", gap: 10 }}
      >
        <Button
          variant="secondary"
          disabled={offset === 0 || busy}
          onClick={() => setOffset(Math.max(0, offset - 50))}
        >
          Trang trước
        </Button>
        <Button
          variant="secondary"
          disabled={next === null || busy}
          onClick={() => next !== null && setOffset(next)}
        >
          Trang sau
        </Button>
      </div>
      <p className="muted" style={{ marginTop: 16, marginBottom: 0 }}>
        Thu hồi sẽ chặn yêu cầu tải và lần nạp tiếp theo. Phiên đang ghi flash
        sẽ được hoàn tất để tránh làm hỏng firmware.
      </p>
    </section>
  );
}
