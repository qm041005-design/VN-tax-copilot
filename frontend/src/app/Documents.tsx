import { useState, useEffect } from "react";
import {
  api,
  type Matter,
  type AuthUser,
  type ClientDocument,
} from "@/services/api";

export default function Documents({
  matter,
  user,
}: {
  matter: Matter;
  user: AuthUser;
}) {
  const [items, setItems] = useState<ClientDocument[]>([]);
  const [busy, setBusy] = useState(true);
  const [message, setMessage] = useState("");
  const [hits, setHits] = useState<
    { document_id: string; text: string }[] | null
  >(null);
  const writable = user.can_write && matter.status === "active";
  const id = matter.id;
  useEffect(() => {
    let active = true;
    api
      .documents(id)
      .then((list) => {
        if (active) setItems(list);
      })
      .catch((e) => {
        if (active) setMessage(e.message);
      })
      .finally(() => {
        if (active) setBusy(false);
      });
    return () => {
      active = false;
    };
  }, [id]);
  async function run(action: () => Promise<void>) {
    setBusy(true);
    setMessage("");
    try {
      await action();
    } catch (e) {
      setMessage(
        e instanceof Error ? e.message : "Không thực hiện được thao tác.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="clientDocs">
      <strong>{matter.title}</strong>
      <small>
        Tài liệu chỉ thuộc hồ sơ này, lưu riêng với kho luật. Chỉ dùng dữ liệu
        giả lập.
      </small>
      {writable && (
        <label className="outline">
          Tải lên PDF hoặc DOCX
          <input
            type="file"
            disabled={busy}
            accept=".pdf,.docx"
            onChange={(e) => {
              const file = e.target.files?.[0];
              e.target.value = "";
              if (file)
                void run(async () => {
                  const item = await api.uploadDocument(id, file);
                  setItems([item, ...items]);
                  setHits(null);
                  setMessage("Đã tải lên " + item.filename);
                });
            }}
          />
        </label>
      )}
      {items.length > 0 && (
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault();
            const q = String(new FormData(e.currentTarget).get("q")).trim();
            void run(async () =>
              setHits(q ? await api.documentSearch(id, q) : null),
            );
          }}
        >
          <input
            name="q"
            minLength={2}
            maxLength={500}
            placeholder="Tìm nội dung trong hồ sơ"
            aria-label="Tìm nội dung tài liệu"
            onChange={() => setHits(null)}
          />
          <button className="outline" disabled={busy}>
            Tìm
          </button>
        </form>
      )}
      <small role="status">
        {busy
          ? "Đang xử lý…"
          : message ||
            (!items.length
              ? "Chưa có tài liệu."
              : hits?.length === 0
                ? "Không tìm thấy nội dung phù hợp."
                : "")}
      </small>
      {items.map((item) => {
        const hit = hits?.find((h) => h.document_id === item.id);
        if (hits && !hit) return null;
        return (
          <section className="card" key={item.id}>
            <strong>{item.filename}</strong>
            <small>
              {Math.ceil(item.size / 1024)} KB · {item.uploaded_by}
            </small>
            {hit && <p>{hit.text}</p>}
            <div className="row">
              <button
                className="outline"
                disabled={busy}
                onClick={() =>
                  run(async () => {
                    const blob = await api.downloadDocument(id, item.id);
                    const a = document.createElement("a");
                    a.href = URL.createObjectURL(blob);
                    a.download = item.filename;
                    a.click();
                    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
                  })
                }
              >
                Tải về
              </button>
              {writable &&
                [item.uploaded_by, matter.created_by].includes(
                  user.user_id,
                ) && (
                  <button
                    disabled={busy}
                    onClick={() => {
                      if (
                        confirm(
                          "Xóa vĩnh viễn " + item.filename + " khỏi hồ sơ này?",
                        )
                      )
                        void run(async () => {
                          await api.removeDocument(id, item.id);
                          setItems(items.filter((d) => d.id !== item.id));
                          setHits(null);
                        });
                    }}
                  >
                    Xóa
                  </button>
                )}
            </div>
          </section>
        );
      })}
    </div>
  );
}
