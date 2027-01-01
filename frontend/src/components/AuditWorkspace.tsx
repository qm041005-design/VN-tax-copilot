"use client";

import { useEffect, useState } from "react";
import { api, type AuditEntry, type AuthUser } from "@/services/api";
import "./review-workspace.css";

const ACTION_LABEL: Record<string, string> = {
  login: "Đăng nhập", logout: "Đăng xuất", export: "Xuất Word", export_word: "Xuất Word",
  submit: "Gửi duyệt", review: "Phê duyệt", approve: "Phê duyệt", reject: "Từ chối",
  withdraw: "Thu hồi", revise: "Chỉnh sửa", revise_history: "Chỉnh sửa",
  create_user: "Tạo tài khoản", update_user: "Cập nhật tài khoản", grant_access: "Cấp quyền",
  revoke_access: "Thu hồi quyền", login_success: "Đăng nhập", login_failed: "Đăng nhập thất bại",
  create_matter: "Tạo hồ sơ", research: "Tra cứu", view_source: "Xem nguồn luật",
};
const label = (a: string) => ACTION_LABEL[a] ?? a.replace(/[_.]/g, " ");

export function AuditWorkspace({ currentUser, onBack, onOpenAdmin, onOpenLibrary, onLogout }: {
  currentUser: AuthUser; onBack: () => void; onOpenAdmin: () => void; onOpenLibrary: () => void; onLogout: () => void;
}) {
  const [matters, setMatters] = useState<{ id: string; title: string; client_name: string }[]>([]);
  const [mattersError, setMattersError] = useState("");
  const [matter, setMatter] = useState("");
  const [items, setItems] = useState<AuditEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [actionFilter, setActionFilter] = useState("all");
  const [selected, setSelected] = useState<string>("");
  const [verification, setVerification] = useState<{ ok: boolean; checked: number; broken_at: string | null; reason: string | null } | null>(null);
  const [verifying, setVerifying] = useState(false);

  const isGlobal = currentUser.is_admin && !currentUser.roles.includes("auditor");

  useEffect(() => {
    let active = true;
    if (!isGlobal) {
      const timer = window.setTimeout(() => {
        api.getMatters().then((result) => {
          if (!active) return;
          const list = result.items.map((m) => ({ id: m.id, title: m.title, client_name: m.client_name }));
          setMatters(list); setMatter(list[0]?.id ?? "");
        }).catch((e) => { if (active) setMattersError(e instanceof Error ? e.message : "Không tải được danh sách hồ sơ."); });
      }, 0);
      return () => { active = false; window.clearTimeout(timer); };
    }
    return;
  }, [isGlobal]);

  useEffect(() => {
    let active = true;
    const timer = window.setTimeout(() => {
      if (!isGlobal && !matter) { setItems([]); setLoading(false); return; }
      setLoading(true);
      api.listAudit(isGlobal ? {} : { matter_id: matter })
        .then((data) => { if (active) setItems(data); })
        .catch((e) => { if (active) setError(e instanceof Error ? e.message : "Không tải được nhật ký."); })
        .finally(() => { if (active) setLoading(false); });
    }, 0);
    return () => { active = false; window.clearTimeout(timer); };
  }, [isGlobal, matter]);

  const filtered = items.filter((item) => {
    const text = `${item.actor} ${item.resource_id} ${item.action}`.toLowerCase();
    return text.includes(query.trim().toLowerCase()) && (actionFilter === "all" || item.action === actionFilter);
  });
  const actions = Array.from(new Set(items.map((item) => item.action))).sort();
  const current = items.find((item) => item.id === selected) ?? filtered[0] ?? null;
  const detail = current?.detail ?? {};
  const record = detail as Record<string, unknown>;
  const fileLabel = (() => {
    const kind = String(record.export_type ?? record.format ?? record.file_type ?? "").toLowerCase();
    if (kind.includes("word") || kind.includes("docx")) return "Bản Word";
    if (kind.includes("pdf")) return "Bản PDF";
    if (kind.includes("json")) return "Bản JSON";
    return null;
  })();

  async function verify() {
    if (verifying) return;
    setVerifying(true); setError("");
    try { setVerification(await api.verifyAudit()); }
    catch (e) { setError(e instanceof Error ? e.message : "Không kiểm tra được nhật ký."); }
    finally { setVerifying(false); }
  }

  return (
    <main className="rv">
      <aside className="rv-side">
        <div className="rv-brand">THTax</div>
        {currentUser.is_admin && <button type="button" className="rv-nav" onClick={onOpenAdmin}>Quản lý nhân viên</button>}
        <button type="button" className="rv-nav" onClick={onOpenLibrary}>Kho pháp luật</button>
        <button type="button" className="rv-nav active" aria-current="page">Nhật ký hoạt động</button>
        <details className="rv-user">
          <summary><span className="rv-avatar">{currentUser.user_id.slice(0, 2).toUpperCase()}</span><span>{currentUser.user_id}<small>{isGlobal ? "Quản trị" : "Kiểm toán"}</small></span></summary>
          <button type="button" className="rv-nav" onClick={onBack}>Về trang làm việc</button>
          <button type="button" className="rv-nav" onClick={onLogout}>Đăng xuất</button>
        </details>
      </aside>

      <div className="rv-main">
        <header className="rv-top">
          <h1>Kiểm toán / Nhật ký hoạt động {!isGlobal && <span className="au-readonly">Chỉ xem</span>}</h1>
          <div>
            <button type="button" onClick={() => { void verify(); }} disabled={verifying} title="Kiểm tra tính toàn vẹn chuỗi nhật ký">
              {verifying ? "Đang kiểm tra..." : "Kiểm tra toàn vẹn"}
            </button>
          </div>
        </header>

        {error && <p className="rv-error" role="alert">{error}</p>}
        {mattersError && <p className="rv-error" role="alert">{mattersError}</p>}
        {verification && (
          <p className={verification.ok ? "au-verify ok" : "au-verify bad"} role="status">
            <strong>{verification.ok ? "Chuỗi nhật ký hợp lệ" : "Phát hiện bất thường trong nhật ký"}</strong>
            – đã kiểm tra {verification.checked} bản ghi{verification.reason ? `; ${verification.reason}` : ""}{verification.broken_at ? ` tại ${verification.broken_at}` : ""}
          </p>
        )}

        <div className="au-filters">
          {!isGlobal && (
            <label className="au-matter">Hồ sơ được phân quyền
              <select value={matter} onChange={(e) => setMatter(e.target.value)}>
                <option value="">Chọn hồ sơ</option>
                {matters.map((m) => <option key={m.id} value={m.id}>{m.title} — {m.client_name}</option>)}
              </select>
            </label>
          )}
          <input aria-label="Tìm theo người dùng hoặc mã hồ sơ" placeholder="Tìm theo người dùng, mã hồ sơ" value={query} onChange={(e) => setQuery(e.target.value)} />
          <select aria-label="Lọc hành động" value={actionFilter} onChange={(e) => setActionFilter(e.target.value)}>
            <option value="all">Hành động</option>
            {actions.map((action) => <option key={action} value={action}>{label(action)}</option>)}
          </select>
        </div>

        {loading ? <p className="rv-empty">Đang tải nhật ký...</p> : filtered.length === 0 ? <p className="rv-empty">Chưa có sự kiện phù hợp.</p> : (
          <div className="au-grid">
            <div className="au-card">
              <div className="au-scroll">
                <table className="au-table">
                  <thead><tr><th>Thời gian</th><th>Người dùng</th><th>Hành động</th><th>Hồ sơ</th></tr></thead>
                  <tbody>
                    {filtered.map((item) => (
                      <tr key={item.id} className={current?.id === item.id ? "au-row active" : "au-row"} onClick={() => setSelected(item.id)}>
                        <td>{new Date(item.created_at).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" })}</td>
                        <td><span className="au-avatar">{item.actor.slice(0, 2).toUpperCase()}</span> <strong>{item.actor}</strong></td>
                        <td>{label(item.action)}</td>
                        <td>{item.resource_id}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="au-count">{filtered.length} bản ghi</p>
            </div>

            {current && (
              <div className="au-card au-detail">
                <h2>{label(current.action)}</h2>
                <dl>
                  <dt>Thời gian</dt><dd>{new Date(current.created_at).toLocaleString("vi-VN")}</dd>
                  <dt>Người thực hiện</dt><dd>{current.actor}</dd>
                  <dt>Hồ sơ</dt><dd>{current.resource_id}</dd>
                  <dt>Loại đối tượng</dt><dd>{current.resource_type}</dd>
                  {fileLabel && <><dt>Loại tệp</dt><dd>{fileLabel}</dd></>}
                  {current.hash && <><dt>Mã bảo toàn</dt><dd className="au-hash">{current.hash}</dd></>}
                </dl>
                {Object.keys(record).length > 0 && (
                  <details className="au-raw"><summary>Chi tiết kỹ thuật</summary><pre>{JSON.stringify(record, null, 2)}</pre></details>
                )}
                {!isGlobal && <p className="au-readonly-note">Tài khoản kiểm toán chỉ được xem, không sửa được nhật ký.</p>}
              </div>
            )}
          </div>
        )}
      </div>
    </main>
  );
}
