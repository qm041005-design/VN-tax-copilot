import { useState, type ReactNode } from "react";
import { ChevronDown } from "lucide-react";
import { api, type Citation, type HistoryItem, type SourceDetail } from "@/services/api";

function group<T extends Citation>(items: T[]) {
  const groups = new Map<string, T[]>();
  for (const item of items) {
    const name = [
      item.legal_identifier || item.title || "Văn bản",
      item.dieu && "Điều " + item.dieu,
      item.khoan && "khoản " + item.khoan,
    ].filter(Boolean).join(" · ");
    const list = groups.get(name) ?? [];
    list.push(item);
    groups.set(name, list);
  }
  return Array.from(groups);
}

export default function SourcePanel({ history, current, openSource, detail }: {
  history: HistoryItem;
  current: SourceDetail | null;
  openSource: (id: string) => void;
  detail: (source: SourceDetail) => ReactNode;
}) {
  const [others, setOthers] = useState<SourceDetail[]>([]);
  const [loading, setLoading] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const status = history.research_result?.status;
  const draft = status === "draft";
  const cited = draft ? history.citations : [];
  const extra = new Map<string, string | undefined>();
  for (const item of history.provenance?.source_snapshot ?? []) {
    const [id, version] = item.split("@");
    if (id) extra.set(id, version);
  }
  for (const item of history.citations) {
    if (draft) extra.delete(item.source_id);
    else if (!extra.has(item.source_id)) extra.set(item.source_id, undefined);
  }

  async function loadOthers() {
    if (loading) return;
    setLoading(true);
    const results = await Promise.allSettled(Array.from(extra, async ([id, version]) => {
      const source = await api.getSource(id);
      if (version && source.version !== version) return null;
      return source;
    }));
    setOthers(results.flatMap(r => r.status === "fulfilled" && r.value ? [r.value] : []));
    setLoading(false);
    setLoaded(true);
  }

  return (
    <div className="evidence">
      {cited.length > 0 ? (
        <>
          <strong className="citeHeading">Căn cứ được trích dẫn ({cited.length})</strong>
          {cited.length > 1 && group(cited).map(([name, items]) => (
            <div className="citeGroup" key={name}>
              <strong>{name}</strong>
              {items.map(item => (
                <button key={item.source_id} aria-pressed={current?.source_id === item.source_id}
                  onClick={() => openSource(item.source_id)}>
                  [{cited.indexOf(item) + 1}] {item.diem && "Điểm " + item.diem}
                </button>
              ))}
            </div>
          ))}
          {current ? detail(current) : <button className="outline" onClick={() => openSource(cited[0].source_id)}>Xem căn cứ [1]</button>}
        </>
      ) : (
        <div className="citeNotice">
          {status === "clarify" ? "Chưa đủ dữ kiện để kết luận. Vui lòng bổ sung thông tin theo câu hỏi làm rõ."
          : status === "abstain" ? "Chưa đủ căn cứ để kết luận." : "Lượt tra cứu này chưa có trích dẫn."}
        </div>
      )}
      {extra.size > 0 && (
        <details className="related" onToggle={event => {
          if (event.currentTarget.open && !loaded) void loadOthers();
        }}>
          <summary>{draft ? "Nguồn liên quan khác" : "Nguồn tham khảo ban đầu"} ({extra.size})<ChevronDown /></summary>
          <small>Các đoạn này chỉ dùng để tham khảo, chưa được trích dẫn trong câu trả lời.</small>
          {loading ? <p role="status">Đang tải nguồn…</p> : <>
            {group(others).map(([name, items]) => (
              <div className="citeGroup" key={name}>
                <strong>{name}</strong>
                {items.map(item => (
                  <details key={item.source_id}>
                    <summary>
                      {item.diem ? "Điểm " + item.diem : item.article_title || "Xem đoạn luật"}
                      {item.source_page && " · Trang PDF " + item.source_page}
                      <ChevronDown />
                    </summary>
                    {detail(item)}
                  </details>
                ))}
              </div>
            ))}
            {loaded && others.length < extra.size && <p role="status">
              Có {extra.size - others.length} đoạn chưa tải được hoặc đã thay đổi phiên bản.{" "}
              <button className="outline" onClick={loadOthers}>Thử lại</button>
            </p>}
          </>}
        </details>
      )}
    </div>
  );
}
