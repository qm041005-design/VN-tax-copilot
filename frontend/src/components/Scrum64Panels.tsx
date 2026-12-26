"use client";

import { useEffect, useState, type FormEvent } from "react";
import { api, type AdminUser, type AuditEntry, type AuthUser, type ReviewQueueItem, type Role, type HistoryItem } from "@/services/api";

const roleLabels: Record<Role, string> = {
  researcher: "Chuyên viên nghiên cứu",
  reviewer: "Chuyên gia thẩm định",
  admin: "Quản trị viên",
  auditor: "Kiểm toán",
};
function ErrorText({ children }: { children: string }) {
  return children ? <p role="alert" className="panel-error">{children}</p> : null;
}

export function LoginScreen({ onLogin }: { onLogin: (user: AuthUser) => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    setBusy(true); setError("");
    try {
      const result = await api.login(username.trim(), password);
      onLogin(result.user);
    } catch (e) { setError(e instanceof Error ? e.message : "Không thể đăng nhập."); }
    finally { setBusy(false); }
  }
  return <main className="auth-screen">
    <section className="auth-card">
      <div className="brand-mark auth-mark">V</div>
      <p className="eyebrow">SECURE WORKSPACE</p>
      <h1>Đăng nhập</h1>
      <p className="auth-description">Đăng nhập bằng tài khoản do quản trị viên cấp.</p>
      <form onSubmit={submit} className="auth-form">
        <label htmlFor="login-username">Tên đăng nhập</label>
        <input id="login-username" autoComplete="username" required maxLength={64} value={username} onChange={e => setUsername(e.target.value)} />
        <label htmlFor="login-password">Mật khẩu</label>
        <input id="login-password" type="password" autoComplete="current-password" required maxLength={256} value={password} onChange={e => setPassword(e.target.value)} />
        <ErrorText>{error}</ErrorText>
        <button className="primary-button" disabled={busy || !username.trim() || !password}>{busy ? "Đang xác thực..." : "Đăng nhập vào hệ thống"}</button>
      </form>
      <p className="auth-footnote">Phiên đăng nhập được xác thực bởi máy chủ.</p>
      <p className="auth-footnote">Đăng nhập công ty qua Keycloak / MFA chưa được bật trong cấu hình máy chủ.</p>
    </section>
  </main>;
}

export function AdminPanel({ currentUser }: { currentUser: AuthUser }) {
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [matters, setMatters] = useState<{ id: string; title: string; client_name: string }[]>([]);
  const [selectedMatter, setSelectedMatter] = useState("");
  const [accessUsers, setAccessUsers] = useState<{ matter_id: string; user_id: string; granted_by: string; created_at: string }[]>([]);
  const [selectedAssignee, setSelectedAssignee] = useState("");
  const [accessBusy, setAccessBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<Role>("researcher");
  const [busyId, setBusyId] = useState("");
  const [query, setQuery] = useState("");
  const [roleFilter, setRoleFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [page, setPage] = useState(1);
  const [showCreate, setShowCreate] = useState(false);
  const [openMenu, setOpenMenu] = useState("");
  const pageSize = 5;

  async function refresh() {
    setLoading(true); setError("");
    try { setUsers(await api.listUsers()); }
    catch (e) { setError(e instanceof Error ? e.message : "Không tải được tài khoản."); }
    finally { setLoading(false); }
  }
  useEffect(() => {
    let active = true;
    const timer = window.setTimeout(() => {
      void api.listUsers().then(data => { if (active) setUsers(data); })
        .catch(e => { if (active) setError(e instanceof Error ? e.message : "Không tải được tài khoản."); })
        .finally(() => { if (active) setLoading(false); });
      void api.getMatters().then(result => {
        if (!active) return;
        const all = result.items.map(m => ({ id: m.id, title: m.title, client_name: m.client_name }));
        setMatters(all); setSelectedMatter(all[0]?.id ?? "");
      }).catch(e => { if (active) setError(e instanceof Error ? e.message : "Không tải được danh sách hồ sơ."); });
    }, 0);
    return () => { active = false; window.clearTimeout(timer); };
  }, []);
  useEffect(() => {
    let active = true;
    if (!selectedMatter) {
      const timer = window.setTimeout(() => { if (active) setAccessUsers([]); }, 0);
      return () => { active = false; window.clearTimeout(timer); };
    }
    void api.listMatterAccess(selectedMatter).then(data => { if (active) setAccessUsers(data); })
      .catch(e => { if (active) setError(e instanceof Error ? e.message : "Không tải được phân quyền hồ sơ."); });
    return () => { active = false; };
  }, [selectedMatter]);

  const filteredUsers = users.filter(user => {
    const text = `${user.user_id} ${user.display_name}`.toLocaleLowerCase("vi");
    const matchesText = text.includes(query.trim().toLocaleLowerCase("vi"));
    const matchesRole = roleFilter === "all" || user.roles.includes(roleFilter as Role);
    const matchesStatus = statusFilter === "all" || (statusFilter === "active" ? user.is_active : !user.is_active);
    return matchesText && matchesRole && matchesStatus;
  });
  const pageCount = Math.max(1, Math.ceil(filteredUsers.length / pageSize));
  const visibleUsers = filteredUsers.slice((page - 1) * pageSize, page * pageSize);
  const activeCount = users.filter(u => u.is_active).length;
  const lockedCount = users.length - activeCount;

  async function create(event: FormEvent) {
    event.preventDefault(); setError(""); setNotice("");
    try {
      await api.createUser({ user_id: username.trim(), display_name: displayName.trim(), roles: [role], password });
      setUsername(""); setDisplayName(""); setPassword(""); setRole("researcher"); setShowCreate(false);
      setNotice("Đã tạo tài khoản nhân viên."); await refresh();
    } catch (e) { setError(e instanceof Error ? e.message : "Không tạo được tài khoản."); }
  }
  async function update(user: AdminUser, changes: Partial<{ is_active: boolean; roles: Role[] }>) {
    setBusyId(user.user_id); setError(""); setNotice(""); setOpenMenu("");
    try {
      const updated = await api.updateUser(user.user_id, changes);
      setUsers(old => old.map(u => u.user_id === updated.user_id ? updated : u));
      setNotice(`Đã cập nhật ${user.display_name || user.user_id}.`);
    } catch (e) { setError(e instanceof Error ? e.message : "Cập nhật thất bại."); }
    finally { setBusyId(""); }
  }
  const roleLabel = (roles: Role[]) => roles.map(r => roleLabels[r]).join(", ");

  return <section className="management-page admin-reference-page">
    <aside className="admin-reference-sidebar">
      <div className="admin-reference-brand"><span className="admin-brand-icon">▢</span><strong>THTax</strong></div>
      <div className="admin-side-item selected">♙ <span>Quản lý nhân viên</span></div>
      <div className="admin-side-item">▱ <span>Kho pháp luật</span></div>
      <div className="admin-side-item">◷ <span>Nhật ký hoạt động</span></div>
      <div className="admin-side-item">⚙ <span>Cài đặt</span></div>
      <div className="admin-side-user"><span className="admin-avatar">{(currentUser.user_id[0] || "A").toUpperCase()}</span><span><strong>{currentUser.user_id}</strong><small>Quản trị</small></span></div>
    </aside>
    <div className="admin-reference-main">
      <div className="admin-reference-topbar"><span>☰</span><span>Quản trị&nbsp; / &nbsp;<strong>Nhân viên</strong></span><span className="admin-topbar-spacer"/><span>◷ &nbsp;Lịch sử</span><span>•••</span></div>
      <div className="admin-reference-content">
        <div className="admin-reference-heading">
          <div><span className="admin-heading-icon">♙</span><div><h1>Quản lý nhân viên</h1><p>Quản lý tài khoản và vai trò trong tổ chức {currentUser.tenant_id}.</p></div></div>
          <button className="admin-add-button" onClick={() => setShowCreate(v => !v)}>＋ Thêm nhân viên</button>
        </div>
        <ErrorText>{error}</ErrorText>{notice && <p className="panel-notice" role="status">{notice}</p>}
        <div className="admin-stat-grid">
          <div className="admin-stat-card"><span className="admin-stat-icon green">♙</span><span><small>Tổng nhân viên</small><strong>{users.length}</strong></span></div>
          <div className="admin-stat-card"><span className="admin-stat-icon green">✓</span><span><small>Đang hoạt động</small><strong>{activeCount}</strong></span></div>
          <div className="admin-stat-card"><span className="admin-stat-icon red">♙</span><span><small>Đã khóa</small><strong>{lockedCount}</strong></span></div>
        </div>
        {showCreate && <form className="create-user-form admin-create-card" onSubmit={create}>
          <div className="admin-form-title"><h2>Thêm nhân viên mới</h2><button type="button" className="outline-button small" onClick={() => setShowCreate(false)}>Đóng</button></div>
          <div className="form-grid">
            <label>Tên đăng nhập<input required minLength={3} maxLength={64} pattern="[a-z0-9._-]+" value={username} onChange={e => setUsername(e.target.value)} placeholder="nguyenvana" /></label>
            <label>Họ và tên<input maxLength={128} value={displayName} onChange={e => setDisplayName(e.target.value)} placeholder="Nguyễn Văn A" /></label>
            <label>Mật khẩu tạm<input type="password" required minLength={8} maxLength={256} value={password} onChange={e => setPassword(e.target.value)} /></label>
            <label>Vai trò<select value={role} onChange={e => setRole(e.target.value as Role)}>{Object.entries(roleLabels).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label>
          </div>
          <button className="admin-add-button" type="submit">Tạo tài khoản</button>
        </form>}
        <div className="admin-table-card">
          <div className="admin-filter-row">
            <label className="admin-search">⌕ <input aria-label="Tìm nhân viên" placeholder="Tìm theo tên hoặc email / tài khoản" value={query} onChange={e => { setQuery(e.target.value); setPage(1); }}/></label>
            <select aria-label="Lọc vai trò" value={roleFilter} onChange={e => { setRoleFilter(e.target.value); setPage(1); }}><option value="all">Tất cả vai trò</option>{Object.entries(roleLabels).map(([key,label]) => <option key={key} value={key}>{label}</option>)}</select>
            <select aria-label="Lọc trạng thái" value={statusFilter} onChange={e => { setStatusFilter(e.target.value); setPage(1); }}><option value="all">Trạng thái</option><option value="active">Đang hoạt động</option><option value="locked">Đã khóa</option></select>
          </div>
          {loading ? <p className="admin-empty">Đang tải danh sách nhân viên...</p> : filteredUsers.length === 0 ? <p className="admin-empty">Không tìm thấy nhân viên phù hợp.</p> : <div className="admin-table-scroll"><table className="admin-employee-table"><thead><tr><th>Nhân viên</th><th>Vai trò</th><th>Trạng thái</th><th>Thao tác</th></tr></thead><tbody>
            {visibleUsers.map(user => <tr key={user.user_id}>
              <td><div className="admin-person"><span className="admin-person-avatar">{(user.display_name || user.user_id).slice(0,2).toUpperCase()}</span><span><strong>{user.display_name || user.user_id}</strong><small>{user.user_id}{user.user_id === currentUser.user_id ? " · Bạn" : ""}</small></span></div></td>
              <td>{roleLabel(user.roles)}</td>
              <td><span className={`admin-status ${user.is_active ? "active" : "locked"}`}>{user.is_active ? "✓ Đang hoạt động" : "♙ Đã khóa"}</span></td>
              <td className="admin-actions-cell"><button className="admin-more-button" aria-label={`Thao tác ${user.user_id}`} aria-expanded={openMenu === user.user_id} onClick={() => setOpenMenu(openMenu === user.user_id ? "" : user.user_id)}>•••</button>
                {openMenu === user.user_id && <div className="admin-action-menu"><button onClick={() => { setOpenMenu(""); window.alert(`Tài khoản: ${user.user_id}\nHọ tên: ${user.display_name || "—"}\nVai trò: ${roleLabel(user.roles)}\nTrạng thái: ${user.is_active ? "Đang hoạt động" : "Đã khóa"}`); }}>◉ &nbsp;Xem thông tin</button>
                  <label>♧ &nbsp;Đổi vai trò<select disabled={busyId === user.user_id || user.user_id === currentUser.user_id} value={user.roles[0]} onChange={e => void update(user, { roles: [e.target.value as Role] })}>{Object.entries(roleLabels).map(([key,label]) => <option key={key} value={key}>{label}</option>)}</select></label>
                  <button disabled={busyId === user.user_id || user.user_id === currentUser.user_id} onClick={() => void update(user, { is_active: !user.is_active })}>{user.is_active ? "♙  Khóa tài khoản" : "✓  Mở khóa tài khoản"}</button>
                  <button disabled={busyId === user.user_id} onClick={async () => { setOpenMenu(""); const temporaryPassword = window.prompt(`Nhập mật khẩu mới cho ${user.user_id} (ít nhất 8 ký tự):`); if (!temporaryPassword) return; if (temporaryPassword.length < 8) { setError("Mật khẩu phải có ít nhất 8 ký tự."); return; } setBusyId(user.user_id); try { await api.updateUser(user.user_id, { password: temporaryPassword }); setNotice(`Đã đặt lại mật khẩu cho ${user.user_id}.`); } catch(e) { setError(e instanceof Error ? e.message : "Không đặt lại được mật khẩu."); } finally { setBusyId(""); } }}>Đặt lại mật khẩu</button>
                </div>}
              </td>
            </tr>)}
          </tbody></table></div>}
          <div className="admin-pagination"><span>{filteredUsers.length ? `${(page - 1) * pageSize + 1} – ${Math.min(page * pageSize, filteredUsers.length)} trên ${filteredUsers.length}` : "0 nhân viên"}</span><div><button disabled={page <= 1} onClick={() => setPage(p => Math.max(1,p-1))}>‹</button>{Array.from({length: pageCount}, (_,i) => i+1).slice(Math.max(0,page-3), Math.max(0,page-3)+5).map(n => <button key={n} className={page === n ? "current" : ""} onClick={() => setPage(n)}>{n}</button>)}<button disabled={page >= pageCount} onClick={() => setPage(p => Math.min(pageCount,p+1))}>›</button></div></div>
        </div>
        <div className="admin-table-card admin-access-card"><h2>Phân công hồ sơ và cấp quyền truy cập</h2><p className="admin-muted">Lưu ý: API hiện tại chỉ hỗ trợ cấp/thu hồi quyền truy cập hồ sơ tổng quát; quyền đọc, xuất báo cáo và xuất JSON riêng biệt cần được bổ sung ở backend theo Q15.</p>
          <div className="form-grid access-grid"><label>Hồ sơ<select value={selectedMatter} onChange={e => setSelectedMatter(e.target.value)}><option value="">Chọn hồ sơ</option>{matters.map(m => <option key={m.id} value={m.id}>{m.title} — {m.client_name}</option>)}</select></label><label>Nhân viên<select value={selectedAssignee} onChange={e => setSelectedAssignee(e.target.value)}><option value="">Chọn nhân viên</option>{users.filter(u => u.is_active && u.user_id !== currentUser.user_id && u.roles.some(r => r === "researcher" || r === "reviewer" || r === "auditor")).map(u => <option key={u.user_id} value={u.user_id}>{u.display_name || u.user_id} ({u.user_id})</option>)}</select></label><div className="access-submit"><button className="admin-add-button" disabled={!selectedMatter || !selectedAssignee || accessBusy} onClick={async () => { setAccessBusy(true); setError(""); try { await api.grantMatterAccess(selectedMatter, selectedAssignee); setAccessUsers(await api.listMatterAccess(selectedMatter)); setNotice("Đã cấp quyền truy cập hồ sơ."); } catch(e) { setError(e instanceof Error ? e.message : "Không cấp được quyền."); } finally { setAccessBusy(false); } }}>Phân công / cấp quyền đọc</button></div></div>
          {selectedMatter && <div className="access-list">{accessUsers.length === 0 ? <p>Chưa có nhân viên được cấp quyền.</p> : accessUsers.map(access => <div key={access.user_id}><span><strong>{access.user_id}</strong><small> Cấp bởi {access.granted_by}</small></span><button className="outline-button small" disabled={accessBusy} onClick={async () => { setAccessBusy(true); try { await api.revokeMatterAccess(selectedMatter, access.user_id); setAccessUsers(await api.listMatterAccess(selectedMatter)); setNotice("Đã thu hồi quyền hồ sơ."); } catch(e) { setError(e instanceof Error ? e.message : "Không thu hồi được quyền."); } finally { setAccessBusy(false); } }}>Thu hồi</button></div>)}</div>}
        </div>
      </div>
    </div>
  </section>;
}

export function ReviewPanel() {
  const [items, setItems] = useState<ReviewQueueItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [notice, setNotice] = useState("");
  const [detail, setDetail] = useState<{ item: ReviewQueueItem; history: HistoryItem | null; loading: boolean } | null>(null);
  async function refresh() {
    setLoading(true); setError("");
    try { setItems(await api.pendingReviews()); } catch (e) { setError(e instanceof Error ? e.message : "Không tải được hàng chờ."); }
    finally { setLoading(false); }
  }
  useEffect(() => {
    const timer = window.setTimeout(() => { void refresh(); }, 0);
    return () => window.clearTimeout(timer);
  }, []);
  async function openDetail(item: ReviewQueueItem) {
    setDetail({ item, history: null, loading: true });
    try {
      const rows = await api.getHistory(item.matter_id);
      setDetail({ item, history: rows.find(row => row.id === item.id) ?? null, loading: false });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Không tải được nội dung bản thẩm định.");
      setDetail(null);
    }
  }
  async function decide(item: ReviewQueueItem, decision: "approved" | "rejected") {
    const note = decision === "rejected" ? window.prompt("Nhập lý do từ chối (bắt buộc):") : window.prompt("Ghi chú thẩm định (không bắt buộc):") ?? "";
    if (note === null || (decision === "rejected" && !note.trim())) return;
    setBusy(item.id); setError(""); setNotice("");
    try { await api.reviewHistory(item.matter_id, item.id, decision, note.trim() || undefined); setNotice(decision === "approved" ? "Đã phê duyệt bản thẩm định." : "Đã từ chối và ghi nhận lý do."); await refresh(); }
    catch (e) { setError(e instanceof Error ? e.message : "Không xử lý được yêu cầu."); }
    finally { setBusy(""); }
  }
  return <section className="management-page">
    <div className="management-heading"><div><span className="eyebrow">REVIEW WORKFLOW</span><h1>Hồ sơ chờ thẩm định</h1><p>Các bản gửi thẩm định trong hồ sơ được phân công cho bạn.</p></div><button className="outline-button" onClick={() => void refresh()}>Làm mới</button></div>
    <ErrorText>{error}</ErrorText>{notice && <p className="panel-notice" role="status">{notice}</p>}
    <div className="review-queue">{loading ? <p>Đang tải hàng chờ...</p> : items.length === 0 ? <div className="empty-state">Hiện không có bản nào chờ thẩm định.</div> : items.map(item => <article className="queue-item" key={item.id}>
      <div><span className="eyebrow">{item.matter_title} · {item.client_name}</span><h2>{item.question}</h2><p>Người gửi: {item.submitted_by ?? item.actor} · Phiên bản {item.answer_version} · {item.submitted_at ? new Date(item.submitted_at).toLocaleString("vi-VN") : "Chưa rõ thời điểm"}</p><small>Mã hồ sơ: {item.matter_id}</small></div>
      <div className="queue-actions"><button className="outline-button" onClick={() => void openDetail(item)}>Xem nội dung</button><button className="approve-button" disabled={busy === item.id} onClick={() => void decide(item, "approved")}>Phê duyệt</button><button className="reject-button" disabled={busy === item.id} onClick={() => void decide(item, "rejected")}>Từ chối</button></div>
    </article>)}</div>
    {detail && <div className="review-detail-card">
      <div className="management-heading"><div><span className="eyebrow">REVIEW DETAIL</span><h2>{detail.item.matter_title}</h2></div><button className="outline-button" onClick={() => setDetail(null)}>Đóng</button></div>
      {detail.loading ? <p>Đang tải nội dung...</p> : detail.history ? <>
        <h3>{detail.history.question}</h3>
        <p className="detail-meta">Người soạn: {detail.history.actor} · Phiên bản {detail.history.answer_version}</p>
        {detail.history.research_result?.sections ? Object.entries(detail.history.research_result.sections).map(([key, blocks]) => <section className="review-detail-section" key={key}><h4>{key}</h4>{blocks.map((block, index) => <p key={index}>{block.text}</p>)}</section>) : <p>{detail.history.answer || "Không có nội dung trả lời."}</p>}
        {detail.history.citations?.length > 0 && <div><h4>Căn cứ pháp lý</h4><ul>{detail.history.citations.map((citation, index) => <li key={index}>{citation.title || citation.legal_identifier || citation.source_id}</li>)}</ul></div>}
        <p className="detail-meta">Trạng thái: {detail.history.review_status}</p>
      </> : <p>Không tìm thấy nội dung bản thẩm định.</p>}
    </div>}
  </section>;
}

export function AuditPanel({ currentUser }: { currentUser: AuthUser }) {
  const [matters, setMatters] = useState<{ id: string; title: string; client_name: string }[]>([]);
  const [selectedMatter, setSelectedMatter] = useState("");
  const [items, setItems] = useState<AuditEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [verification, setVerification] = useState<{ ok: boolean; checked: number; broken_at: string | null; reason: string | null } | null>(null);
  async function refresh() {
    setLoading(true); setError("");
    try { setItems(await api.listAudit(currentUser.is_admin && !currentUser.roles.includes("auditor") ? {} : { matter_id: selectedMatter })); } catch (e) { setError(e instanceof Error ? e.message : "Không tải được nhật ký."); }
    finally { setLoading(false); }
  }
  useEffect(() => {
    let active = true;
    if (currentUser.is_admin && !currentUser.roles.includes("auditor")) {
      const timer = window.setTimeout(() => {
        void api.listAudit({}).then(data => { if (active) setItems(data); })
          .catch(e => { if (active) setError(e instanceof Error ? e.message : "Không tải được nhật ký."); })
          .finally(() => { if (active) setLoading(false); });
      }, 0);
      return () => { active = false; window.clearTimeout(timer); };
    }
    void api.getMatters().then(result => {
      if (!active) return;
      const available = result.items.map(m => ({ id: m.id, title: m.title, client_name: m.client_name }));
      setMatters(available); setSelectedMatter(available[0]?.id ?? "");
    }).catch(e => { if (active) setError(e instanceof Error ? e.message : "Không tải được hồ sơ được cấp quyền."); });
    return () => { active = false; };
  }, [currentUser.is_admin, currentUser.roles]);
  useEffect(() => {
    if (!selectedMatter || (currentUser.is_admin && !currentUser.roles.includes("auditor"))) return;
    let active = true;
    const timer = window.setTimeout(() => {
      if (!active) return;
      setLoading(true);
      void api.listAudit({ matter_id: selectedMatter }).then(data => { if (active) setItems(data); })
        .catch(e => { if (active) setError(e instanceof Error ? e.message : "Không tải được nhật ký."); })
        .finally(() => { if (active) setLoading(false); });
    }, 0);
    return () => { active = false; window.clearTimeout(timer); };
  }, [selectedMatter, currentUser.is_admin, currentUser.roles]);
  async function verify() {
    setError(""); try { setVerification(await api.verifyAudit()); } catch (e) { setError(e instanceof Error ? e.message : "Không kiểm tra được nhật ký."); }
  }
  return <section className="management-page">
    <div className="management-heading"><div><span className="eyebrow">AUDIT TRAIL</span><h1>Nhật ký kiểm toán</h1><p>Lịch sử đăng nhập, thay đổi tài khoản và cấp hoặc thu hồi quyền.</p>{(!currentUser.is_admin || currentUser.roles.includes("auditor")) && <label className="audit-matter-select">Hồ sơ được phân quyền<select value={selectedMatter} onChange={e => setSelectedMatter(e.target.value)}><option value="">Chọn hồ sơ</option>{matters.map(m => <option key={m.id} value={m.id}>{m.title} — {m.client_name}</option>)}</select></label>}</div><div className="heading-actions"><button className="outline-button" onClick={() => void refresh()}>Làm mới</button><button className="primary-button" onClick={() => void verify()}>Kiểm tra tính toàn vẹn</button></div></div>
    <ErrorText>{error}</ErrorText>
    {verification && <div className={verification.ok ? "verification-ok" : "verification-failed"} role="status"><strong>{verification.ok ? "Chuỗi nhật ký hợp lệ" : "Phát hiện bất thường trong nhật ký"}</strong><p>Đã kiểm tra {verification.checked} bản ghi. {verification.reason ?? ""} {verification.broken_at ?? ""}</p></div>}
    <div className="table-card"><h2>Sự kiện gần đây</h2>{loading ? <p>Đang tải nhật ký...</p> : items.length === 0 ? <p>Chưa có sự kiện phù hợp.</p> :
      <div className="table-scroll"><table><thead><tr><th>Thời điểm</th><th>Người thực hiện</th><th>Hành động</th><th>Đối tượng</th><th>Chi tiết</th></tr></thead><tbody>
      {items.map(item => <tr key={item.id}><td>{new Date(item.created_at).toLocaleString("vi-VN")}</td><td>{item.actor}</td><td><code>{item.action}</code></td><td>{item.resource_type} · {item.resource_id}</td><td><pre>{JSON.stringify(item.detail, null, 2)}</pre></td></tr>)}
      </tbody></table></div>}</div>
  </section>;
}

export function RoleLabel({ user }: { user: AuthUser }) {
  return <>{user.roles.map(role => roleLabels[role]).join(" · ")}</>;
}
