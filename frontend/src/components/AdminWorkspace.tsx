"use client";

import { useEffect, useState, type FormEvent } from "react";
import { api, type AdminUser, type AuthUser, type Role } from "@/services/api";
import "./review-workspace.css";

const ROLE_LABEL: Record<Role, string> = {
  researcher: "Chuyên viên", reviewer: "Thẩm định", admin: "Quản trị", auditor: "Kiểm toán",
};
const PAGE_SIZE = 5;
const initials = (user: AdminUser) => (user.display_name || user.user_id).trim().slice(0, 2).toUpperCase();

export function AdminWorkspace({ currentUser, onOpenAudit, onBack, onOpenLibrary }: {
  currentUser: AuthUser; onOpenAudit: () => void; onBack: () => void; onOpenLibrary: () => void;
}) {
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [query, setQuery] = useState("");
  const [roleFilter, setRoleFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [page, setPage] = useState(1);
  const [openMenu, setOpenMenu] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [busyId, setBusyId] = useState("");
  const [form, setForm] = useState({ username: "", displayName: "", password: "", role: "researcher" as Role });

  const flash = (msg: string) => { setNotice(msg); window.setTimeout(() => setNotice(""), 4000); };
  const message = (e: unknown) => (e instanceof Error ? e.message : "Không xử lý được yêu cầu.");

  async function refresh() {
    setLoading(true);
    try { setUsers(await api.listUsers()); } catch (e) { setError(message(e)); }
    finally { setLoading(false); }
  }

  useEffect(() => {
    let active = true;
    const timer = window.setTimeout(() => {
      api.listUsers().then((data) => { if (active) setUsers(data); })
        .catch((e) => { if (active) setError(message(e)); })
        .finally(() => { if (active) setLoading(false); });
    }, 0);
    return () => { active = false; window.clearTimeout(timer); };
  }, []);

  const filtered = users.filter((user) => {
    const text = `${user.user_id} ${user.display_name}`.toLowerCase();
    return text.includes(query.trim().toLowerCase())
      && (roleFilter === "all" || user.roles.includes(roleFilter as Role))
      && (statusFilter === "all" || (statusFilter === "active" ? user.is_active : !user.is_active));
  });
  const pageCount = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const visible = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  const activeCount = users.filter((u) => u.is_active).length;

  async function create(event: FormEvent) {
    event.preventDefault(); setError("");
    try {
      await api.createUser({ user_id: form.username.trim(), display_name: form.displayName.trim(), roles: [form.role], password: form.password });
      setForm({ username: "", displayName: "", password: "", role: "researcher" });
      setShowCreate(false); flash("Đã tạo tài khoản nhân viên."); await refresh();
    } catch (e) { setError(message(e)); }
  }

  async function update(user: AdminUser, changes: Partial<{ is_active: boolean; roles: Role[] }>) {
    setBusyId(user.user_id); setError(""); setOpenMenu("");
    try {
      const updated = await api.updateUser(user.user_id, changes);
      setUsers((old) => old.map((u) => u.user_id === updated.user_id ? updated : u));
      flash(`Đã cập nhật ${user.display_name || user.user_id}.`);
    } catch (e) { setError(message(e)); }
    finally { setBusyId(""); }
  }

  async function resetPassword(user: AdminUser) {
    setOpenMenu("");
    const password = window.prompt(`Nhập mật khẩu mới cho ${user.user_id} (ít nhất 8 ký tự):`);
    if (!password) return;
    if (password.length < 8) { setError("Mật khẩu phải có ít nhất 8 ký tự."); return; }
    setBusyId(user.user_id);
    try { await api.updateUser(user.user_id, { password }); flash(`Đã đặt lại mật khẩu cho ${user.user_id}.`); }
    catch (e) { setError(message(e)); }
    finally { setBusyId(""); }
  }

  return (
    <main className="rv">
      <aside className="rv-side">
        <div className="rv-brand">THTax</div>
        <button type="button" className="rv-nav active" aria-current="page">Quản lý nhân viên</button>
        <button type="button" className="rv-nav" onClick={onOpenLibrary}>Kho pháp luật</button>
        <button type="button" className="rv-nav" onClick={onOpenAudit}>Nhật ký hoạt động</button>
        <button type="button" className="rv-nav" disabled title="Chức năng đang phát triển">Cài đặt (sắp có)</button>
        <details className="rv-user">
          <summary><span className="rv-avatar">{currentUser.user_id.slice(0, 2).toUpperCase()}</span><span>{currentUser.user_id}<small>Quản trị</small></span></summary>
          <button type="button" className="rv-nav" onClick={onBack}>Về trang làm việc</button>
        </details>
      </aside>

      <div className="rv-main">
        <header className="rv-top">
          <h1>Quản trị / Nhân viên</h1>
          <div>
            <button type="button" onClick={onOpenAudit}>Lịch sử</button>
          </div>
        </header>

        <div className="aw-content">
          <div className="aw-heading">
            <h2>Quản lý nhân viên</h2>
            <button type="button" className="aw-primary" onClick={() => setShowCreate((v) => !v)}>+ Thêm nhân viên</button>
          </div>
          {error && <p className="rv-error" role="alert">{error}</p>}
          {notice && <p className="rv-notice" role="status">{notice}</p>}

          <div className="aw-stats">
            <div className="aw-stat"><b>{users.length}</b><span>Tổng nhân viên</span></div>
            <div className="aw-stat ok"><b>{activeCount}</b><span>Đang hoạt động</span></div>
            <div className="aw-stat bad"><b>{users.length - activeCount}</b><span>Đã khóa</span></div>
          </div>

          {showCreate && (
            <form className="aw-card aw-form" onSubmit={create}>
              <h3>Thêm nhân viên mới</h3>
              <div className="aw-grid">
                <label>Tên đăng nhập<input required minLength={3} maxLength={64} pattern="[a-z0-9._-]+" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} placeholder="nguyenvana" /></label>
                <label>Họ và tên<input maxLength={128} value={form.displayName} onChange={(e) => setForm({ ...form, displayName: e.target.value })} placeholder="Nguyễn Văn A" /></label>
                <label>Mật khẩu tạm<input type="password" required minLength={8} maxLength={256} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></label>
                <label>Vai trò<select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value as Role })}>{Object.entries(ROLE_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
              </div>
              <div className="aw-form-actions">
                <button type="button" className="aw-ghost" onClick={() => setShowCreate(false)}>Hủy</button>
                <button type="submit" className="aw-primary">Tạo tài khoản</button>
              </div>
            </form>
          )}

          <div className="aw-card">
            <div className="aw-filters">
              <input aria-label="Tìm nhân viên" placeholder="Tìm theo tên hoặc tài khoản" value={query} onChange={(e) => { setQuery(e.target.value); setPage(1); }} />
              <select aria-label="Lọc vai trò" value={roleFilter} onChange={(e) => { setRoleFilter(e.target.value); setPage(1); }}>
                <option value="all">Tất cả vai trò</option>
                {Object.entries(ROLE_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
              <select aria-label="Lọc trạng thái" value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}>
                <option value="all">Trạng thái</option>
                <option value="active">Đang hoạt động</option>
                <option value="locked">Đã khóa</option>
              </select>
            </div>

            {loading ? <p className="aw-empty">Đang tải danh sách nhân viên...</p> : filtered.length === 0 ? <p className="aw-empty">Không tìm thấy nhân viên phù hợp.</p> : (
              <div className="aw-scroll">
                <table className="aw-table">
                  <thead><tr><th>Nhân viên</th><th>Vai trò</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
                  <tbody>
                    {visible.map((user) => (
                      <tr key={user.user_id}>
                        <td><div className="aw-person"><span className="aw-avatar">{initials(user)}</span><span><strong>{user.display_name || user.user_id}</strong><small>{user.user_id}</small></span></div></td>
                        <td>{user.roles.map((r) => ROLE_LABEL[r]).join(" · ")}</td>
                        <td><span className={`aw-status ${user.is_active ? "ok" : "locked"}`}>{user.is_active ? "Đang hoạt động" : "Đã khóa"}</span></td>
                        <td className="aw-cell-actions">
                          <button type="button" className="aw-more" aria-label={`Thao tác ${user.user_id}`} aria-expanded={openMenu === user.user_id} onClick={() => setOpenMenu(openMenu === user.user_id ? "" : user.user_id)}>•••</button>
                          {openMenu === user.user_id && (
                            <div className="aw-menu">
                              <button type="button" onClick={() => { setOpenMenu(""); window.alert(`Tài khoản: ${user.user_id}\nHọ tên: ${user.display_name || "—"}\nVai trò: ${user.roles.map((r) => ROLE_LABEL[r]).join(", ")}\nTrạng thái: ${user.is_active ? "Đang hoạt động" : "Đã khóa"}`); }}>Xem thông tin</button>
                              <label>Đổi vai trò
                                <select disabled={busyId === user.user_id || user.user_id === currentUser.user_id} value={user.roles[0]} onChange={(e) => void update(user, { roles: [e.target.value as Role] })}>
                                  {Object.entries(ROLE_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                                </select>
                              </label>
                              <button type="button" disabled={busyId === user.user_id || user.user_id === currentUser.user_id} onClick={() => { setOpenMenu(""); void update(user, { is_active: !user.is_active }); }}>
                                {user.is_active ? "Khóa tài khoản" : "Mở khóa tài khoản"}
                              </button>
                              <button type="button" disabled={busyId === user.user_id} onClick={() => void resetPassword(user)}>Đặt lại mật khẩu</button>
                            </div>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <div className="aw-pagination">
              <span>{filtered.length ? `${(page - 1) * PAGE_SIZE + 1} – ${Math.min(page * PAGE_SIZE, filtered.length)} trên ${filtered.length}` : "0 nhân viên"}</span>
              <div>
                <button type="button" disabled={page <= 1} onClick={() => setPage((p) => Math.max(1, p - 1))}>‹</button>
                {Array.from({ length: pageCount }, (_, i) => i + 1).filter((n) => Math.abs(n - page) <= 2).map((n) => (
                  <button type="button" key={n} className={n === page ? "current" : ""} aria-current={n === page ? "page" : undefined} onClick={() => setPage(n)}>{n}</button>
                ))}
                <button type="button" disabled={page >= pageCount} onClick={() => setPage((p) => Math.min(pageCount, p + 1))}>›</button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
