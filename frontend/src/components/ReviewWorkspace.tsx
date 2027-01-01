"use client";

import { useEffect, useRef, useState } from "react";
import { api, type AuthUser, type Citation, type HistoryItem, type ReviewQueueItem, type SourceDetail } from "@/services/api";
import "./review-workspace.css";

const SECTIONS: [string, string][] = [
  ["issue", "Vấn đề pháp lý"], ["facts", "Thông tin và tình tiết"], ["authority", "Căn cứ pháp lý"],
  ["analysis", "Phân tích pháp lý"], ["limitations", "Hạn chế và lưu ý"], ["next_steps", "Hướng xử lý tiếp theo"],
];
const TAX: Record<string, string> = { VAT: "GTGT", CIT: "TNDN", PIT: "TNCN" };
const STATUS: Record<string, string> = {
  draft: "Bản nháp", under_review: "Chờ duyệt", approved: "Đã duyệt", rejected: "Bị từ chối", superseded: "Đã thay thế",
};
const message = (e: unknown) => (e instanceof Error ? e.message : "Không xử lý được yêu cầu.");
const position = (c: Citation) =>
  [c.diem && `Điểm ${c.diem}`, c.khoan && `Khoản ${c.khoan}`, c.dieu && `Điều ${c.dieu}`].filter(Boolean).join(" · ");
const webUrl = (url?: string | null) => (url && /^https?:\/\//i.test(url) ? url : null);

export function ReviewWorkspace({ user, onBack, onOpenLibrary, onLogout }: {
  user: AuthUser; onBack: () => void; onOpenLibrary: () => void; onLogout: () => void;
}) {
  const [items, setItems] = useState<ReviewQueueItem[]>([]);
  const [selected, setSelected] = useState<ReviewQueueItem | null>(null);
  const [rows, setRows] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(true);
  const [citationIndex, setCitationIndex] = useState(0);
  const [source, setSource] = useState<SourceDetail | null>(null);
  const [sourceError, setSourceError] = useState("");
  const [page, setPage] = useState(1);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [showVersions, setShowVersions] = useState(false);
  const [showSource, setShowSource] = useState(true);
  const lock = useRef(false);

  const history = rows.find((row) => row.id === selected?.id) ?? null;
  const citations = history?.citations ?? [];
  const citation = citations[citationIndex] ?? null;

  function select(item: ReviewQueueItem | null) {
    setSelected(item); setRows([]); setDetailLoading(Boolean(item)); setCitationIndex(0); setNote(""); setError(""); setShowVersions(false); setSource(null); setSourceError(""); setPage(1);
  }

  async function refresh() {
    setLoading(true);
    try {
      const list = await api.pendingReviews();
      setItems(list);
      select(list[0] ?? null);
    } catch (e) { setError(message(e)); }
    finally { setLoading(false); }
  }

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void (async () => {
        setLoading(true);
        try {
          const list = await api.pendingReviews();
          setItems(list);
          select(list[0] ?? null);
        } catch (e) {
          setError(message(e));
        } finally {
          setLoading(false);
        }
      })();
    }, 0);
    return () => window.clearTimeout(timer);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!selected) return;
    let active = true;
    api.getHistory(selected.matter_id)
      .then((data) => { if (active) { setRows(data); setDetailLoading(false); } })
      .catch((e) => { if (active) { setError(message(e)); setDetailLoading(false); } });
    return () => { active = false; };
  }, [selected]);

  const sourceId = citation?.source_id;
  useEffect(() => {
    let active = true;
    const run = async () => {
      if (sourceId === undefined) return;
      try {
        const data = await api.getSource(sourceId);
        if (active) { setSource(data); setPage(data.source_page ?? 1); }
      } catch (e) {
        if (active) setSourceError(message(e));
      }
    };
    void run();
    return () => { active = false; };
  }, [sourceId]);

  async function decide(decision: "approved" | "rejected") {
    if (!selected || !history || lock.current) return;
    if (decision === "rejected" && !note.trim()) { setError("Vui lòng nhập lý do từ chối."); return; }
    lock.current = true; setBusy(true); setError(""); setNotice("");
    try {
      await api.reviewHistory(selected.matter_id, selected.id, decision, note.trim() || undefined);
      setNotice(decision === "approved" ? "Đã phê duyệt." : "Đã từ chối và ghi nhận lý do.");
      await refresh();
    } catch (e) { setError(message(e)); }
    finally { lock.current = false; setBusy(false); }
  }

  const url = webUrl(source?.url ?? citation?.url);
  const isPdf = !!url && /\.pdf($|[?#])/i.test(url);
  const sections = history?.research_result?.sections;
  const versions = history ? rows.filter((row) => row.question === history.question)
    .sort((a, b) => b.answer_version - a.answer_version) : [];
  let order = 0;

  return (
    <main className="rv">
      <aside className="rv-side">
        <div className="rv-brand">THTax</div>
        <button type="button" className="rv-nav active" aria-current="page">Hàng chờ duyệt <b>{items.length}</b></button>
        <button type="button" className="rv-nav" disabled title="Chưa có API danh sách đã thẩm định">Đã thẩm định (sắp có)</button>
        <button type="button" className="rv-nav" onClick={onOpenLibrary}>Kho pháp luật</button>
        <details className="rv-user">
          <summary><span className="rv-avatar">{user.user_id.slice(0, 2).toUpperCase()}</span><span>{user.user_id}<small>Thẩm định</small></span></summary>
          <button type="button" className="rv-nav" onClick={onBack}>Về trang làm việc</button>
          <button type="button" className="rv-nav" onClick={onLogout}>Đăng xuất</button>
        </details>
      </aside>

      <div className="rv-main">
        <header className="rv-top">
          <h1>Hàng chờ duyệt{selected && ` / ${selected.matter_id}`}</h1>
          <div>
            <button type="button" onClick={() => void refresh()} disabled={loading || busy}>Làm mới</button>
            <button type="button" onClick={() => setShowVersions((v) => !v)} disabled={!history} aria-expanded={showVersions}>Lịch sử phiên bản</button>
          </div>
        </header>
        {error && <p className="rv-error" role="alert">{error}</p>}
        {notice && <p className="rv-notice" role="status">{notice}</p>}
        {showVersions && <ul className="rv-versions">{versions.map((row) => (
          <li key={row.id}>Phiên bản {row.answer_version} · {STATUS[row.review_status] ?? row.review_status} · {new Date(row.created_at).toLocaleString("vi-VN")}{row.review_note && ` · ${row.review_note}`}</li>
        ))}</ul>}

        {items.length > 1 && (
          <label className="rv-picker">Hồ sơ đang xem
            <select value={selected?.id ?? ""} disabled={busy} onChange={(e) => select(items.find((i) => i.id === e.target.value) ?? null)}>
              {items.map((i) => <option key={i.id} value={i.id}>{i.matter_title} — {i.question}</option>)}
            </select>
          </label>
        )}

        {!selected ? <p className="rv-empty">{loading ? "Đang tải hàng chờ..." : "Không có bản nào chờ thẩm định."}</p> : (
          <div className={`rv-grid${showSource ? "" : " wide"}`}>
            <section className="rv-card">
              <h2>{selected.matter_title} <span className="rv-badge">Chờ duyệt</span></h2>
              <p className="rv-meta">{selected.submitted_by ?? selected.actor} · Phiên bản {selected.answer_version}{history?.tax_type && ` · ${TAX[history.tax_type]}`}</p>
              <h3>Câu hỏi</h3>
              <p className="rv-question">{selected.question}</p>
              <h3>Nội dung cần thẩm định</h3>
              {detailLoading ? <p>Đang tải nội dung...</p> : !history ? <p>Không tìm thấy nội dung.</p> : sections ? SECTIONS.map(([key, title]) => !sections[key]?.length ? null : (
                <div key={key}>
                  <h4>{title}</h4>
                  {sections[key].map((block, i) => (
                    <div className="rv-item" key={i}>
                      <b>{++order}</b>
                      <p>{block.text} {(block.citation_ids ?? []).map((id) => {
                        const index = citations.findIndex((c) => String(c.source_id) === String(id));
                        return index < 0 ? <small key={id}>[chưa đối chiếu được nguồn]</small> : (
                          <button type="button" className="rv-ref" key={id} onClick={() => { setCitationIndex(index); setShowSource(true); }}>[{index + 1}]</button>
                        );
                      })}</p>
                    </div>
                  ))}
                </div>
              )) : <p className="rv-answer">{history.answer || "Không có nội dung trả lời."}</p>}

              <div className="rv-note">
                <label htmlFor="rv-note">Nhận xét thẩm định</label>
                <textarea id="rv-note" rows={4} value={note} disabled={busy} placeholder="Nhập lý do nếu từ chối..." onChange={(e) => setNote(e.target.value)} />
              </div>
              <div className="rv-actions">
                <button type="button" className="rv-reject" disabled={busy || !history} onClick={() => void decide("rejected")}>Từ chối</button>
                <button type="button" className="rv-approve" disabled={busy || !history} onClick={() => void decide("approved")}>Phê duyệt</button>
              </div>
            </section>

            <aside className="rv-card">
              <div className="rv-source-head">
                <h2>Căn cứ pháp lý</h2>
                <button type="button" aria-label={showSource ? "Thu gọn căn cứ" : "Mở rộng căn cứ"} onClick={() => setShowSource((v) => !v)}>{showSource ? "−" : "+"}</button>
              </div>
              {showSource && (!citation ? <p>Chưa có căn cứ được trích dẫn.</p> : (
                <>
                  {citations.length > 1 && <div>{citations.map((_, i) => (
                    <button type="button" className="rv-ref" aria-pressed={i === citationIndex} key={i} onClick={() => setCitationIndex(i)}>[{i + 1}]</button>
                  ))}</div>}
                  <h3>{citation.legal_identifier ?? citation.title ?? citation.source_id}</h3>
                  <p className="rv-meta">{citation.title}</p>
                  <h4>{position(citation)}</h4>
                  {sourceError ? <p className="rv-error" role="alert">{sourceError}</p> : <blockquote>{source?.content ?? "Đang tải nguyên văn..."}</blockquote>}
                  {isPdf && (
                    <>
                      <div className="rv-pager">
                        <span>PDF</span>
                        <button type="button" aria-label="Trang trước" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>‹</button>
                        <span>Trang {page}</span>
                        <button type="button" aria-label="Trang sau" onClick={() => setPage((p) => p + 1)}>›</button>
                      </div>
                      <iframe key={page} className="rv-pdf" title="Văn bản PDF" src={`${url!.split("#")[0]}#page=${page}`} />
                    </>
                  )}
                  {url && <a href={url} target="_blank" rel="noopener noreferrer">Mở văn bản gốc ↗</a>}
                </>
              ))}
            </aside>
          </div>
        )}
      </div>
    </main>
  );
}
