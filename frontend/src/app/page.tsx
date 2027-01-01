"use client";
import Documents from "./Documents";
import { startSso, resumeSso, endSso } from "@/services/sso";
import SourcePanel from "./SourcePanel";
import { useState, useEffect, useRef, type FormEvent } from "react";
import {
  PanelLeft,
  Plus,
  Files,
  BookOpen,
  ClipboardCheck,
  Users,
  History,
  ChevronRight,
  Search,
  FileText,
  ArrowUp,
  ArrowUpRight,
  Check,
  Copy,
  Send,
  PenLine,
  RotateCcw,
  X,
  Download,
  ShieldCheck,
  Landmark,
  Sparkles,
  MessageSquareText,
  BookMarked,
  PanelRight,
  Inbox,
  UserRoundCheck,
  UserRoundMinus,
  Ellipsis,
  ScrollText,
  LogOut,
  RefreshCw,
  KeyRound,
  UserCog,
} from "lucide-react";
import {
  api,
  getAccessToken,
  type AuthUser,
  type AdminUser,
  type AuditEntry,
  type HistoryItem,
  type ReviewQueueItem,
  type Matter,
  type Role,
  type TaxType,
  type SourceDetail,
  type SourceHit,
} from "@/services/api";
const roles: Record<Role, string> = {
  researcher: "Chuyên viên",
  reviewer: "Thẩm định",
  admin: "Quản trị",
  auditor: "Kiểm toán",
};
const tax = { VAT: "GTGT", PIT: "TNCN", CIT: "TNDN" };
const stages: Record<string, string> = {
  draft: "Bản nháp",
  under_review: "Chờ duyệt",
  approved: "Đã duyệt",
  rejected: "Từ chối",
  superseded: "Bản cũ",
};
const labels: Record<string, string> = {
  issue: "Vấn đề pháp lý",
  facts: "Dữ kiện và giả định",
  authority: "Căn cứ pháp lý",
  analysis: "Phân tích",
  limitations: "Giới hạn và lưu ý",
  next_steps: "Hướng xử lý tiếp theo",
};
const codes = Object.values(stages);
const hs = (id: string) => "HS-" + id.slice(0, 6).toUpperCase();
const time = (t: string) =>
  new Date(t).toLocaleString("vi-VN", {
    dateStyle: "short",
    timeStyle: "short",
  });
const err = (x: unknown) =>
  x instanceof Error ? x.message : "Không thể xử lý yêu cầu.";
function download(blob: Blob, file: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = file;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

const nav = [
  "Tra cứu AI",
  "Thẩm định",
  "Nhân viên",
  "Nhật ký kiểm toán",
  "Kho pháp luật",
  "Hồ sơ của tôi",
  "Hàng chờ duyệt",
];
const icons = [
  MessageSquareText,
  ClipboardCheck,
  Users,
  History,
  BookOpen,
  Files,
  Inbox,
];

const initials = (s: string) =>
  s
    .split(" ")
    .slice(-2)
    .map((x) => x[0])
    .join("");
function Avatar({ name }: { name: string }) {
  return (
    <span className={"avatar tone" + (name.charCodeAt(0) % 4)}>
      {initials(name)}
    </span>
  );
}
function Badge({ s }: { s: number }) {
  return (
    <span className={"badge s" + s}>
      <i />
      {codes[s]}
    </span>
  );
}
function Modal({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div className="sheet">
        <div className="row spread">
          <h2>{title}</h2>
          <button aria-label="Đóng" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
function Logo() {
  return (
    <div className="logo">
      <svg viewBox="0 0 44 44" width="40" height="40" aria-hidden>
        <path fill="#6ee3bf" d="M2 10 22 1l20 9v4H2zM3 35h38v4H3z" />
        <path fill="white" d="M7 17h6v15H7zm12 0h6v15h-6zm12 0h6v15h-6z" />
      </svg>
      <div>
        THTax<small>Tax Copilot</small>
      </div>
    </div>
  );
}

export default function Home() {
  const [user, set] = useState<AuthUser | null>(null),
    [busy, B] = useState(true),
    [error, E] = useState("");
  useEffect(() => {
    let active = true;
    const reset = () => {
      set(null);
      E("Phiên đã hết hạn. Vui lòng đăng nhập lại.");
    };
    window.addEventListener("vntax:unauthorized", reset);
    resumeSso()
      .then(() => (getAccessToken() ? api.me() : null))
      .then((u) => {
        if (active) set(u);
      })
      .catch((x) => E(err(x)))
      .finally(() => B(false));
    return () => {
      active = false;
      window.removeEventListener("vntax:unauthorized", reset);
    };
  }, []);
  async function login(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    B(true);
    E("");
    try {
      set(
        (
          await api.login(
            String(f.get("username")).trim(),
            String(f.get("password")),
          )
        ).user,
      );
    } catch (x) {
      E(
        x instanceof TypeError
          ? "Không kết nối được backend. Mở lại file Mo-GPT.cmd."
          : err(x),
      );
    } finally {
      B(false);
    }
  }
  return user ? (
    <App
      user={user}
      exit={() => {
        E("");
        set(null);
      }}
    />
  ) : (
    <main className="login">
      <div className="sign">
        <Logo />
        <form className="card" onSubmit={login}>
          <h1>Đăng nhập</h1>
          <p>Không gian nghiên cứu thuế</p>
          <label>
            Tên đăng nhập
            <input
              id="login-username"
              required
              name="username"
              autoComplete="username"
              placeholder="Tên tài khoản"
            />
          </label>
          <label>
            Mật khẩu
            <input
              id="login-password"
              type="password"
              required
              name="password"
              autoComplete="current-password"
              placeholder="Nhập mật khẩu"
            />
          </label>
          {error && <p role="alert">{error}</p>}
          <button className="primary wide" disabled={busy}>
            <KeyRound />
            {busy ? "Đang kết nối…" : "Đăng nhập"}
          </button>
          <button
            type="button"
            className="outline wide"
            disabled={busy}
            onClick={() =>
              startSso().catch(() => E("Chưa kết nối được Keycloak."))
            }
          >
            Đăng nhập SSO và OTP
          </button>
          <small>
            Bản thử nghiệm cục bộ · GPT thật
            <br />
            Chỉ nhập dữ liệu giả lập. Mỗi lượt hỏi có thể phát sinh chi phí API.
          </small>
        </form>
      </div>
    </main>
  );
}
type Access = Awaited<ReturnType<typeof api.listMatterAccess>>;
function App({ user: u, exit }: { user: AuthUser; exit: () => void }) {
  const admin = u.is_admin,
    reviewer = u.can_review,
    writer = u.can_write,
    auditor = u.roles.includes("auditor");
  const [view, V] = useState(admin ? 2 : writer ? 0 : reviewer ? 6 : 3),
    [side, H] = useState(true),
    [mobile, M] = useState(false),
    [modal, O] = useState(""),
    [busy, B] = useState(""),
    [msg, T] = useState(""),
    [tick, Z] = useState(0);
  const [matters, I] = useState<Matter[]>([]),
    [id, D] = useState(""),
    [history, Y] = useState<HistoryItem[]>([]),
    [hid, U] = useState(""),
    [loading, L] = useState(true),
    [pending, P] = useState<ReviewQueueItem[]>([]);
  const [q, Q] = useState(""),
    [facts, F] = useState(""),
    [original, R] = useState(""),
    [note, N] = useState(""),
    [filter, K] = useState(""),
    [hits, A] = useState<SourceHit[]>([]),
    [source, S] = useState<SourceDetail | null>(null),
    [show, W] = useState(true);
  const [people, G] = useState<AdminUser[]>([]),
    [person, C] = useState<AdminUser | null>(null),
    [logs, J] = useState<AuditEntry[]>([]),
    [logid, selectLog] = useState(""),
    [access, AC] = useState<Access>([]),
    [aid, AD] = useState("");
  const [limit, LM] = useState(100);
  const m = matters.find((x) => x.id === id),
    h = history.find((x) => x.id === hid),
    res = h?.research_result,
    refs = res?.status === "draft" ? (h?.citations ?? []) : [],
    first = refs[0]?.source_id;
  const current =
    source && refs.some((x) => x.source_id === source.source_id)
      ? source
      : null;
  const draft = res?.status === "draft",
    review = view === 1,
    work = review || view === 0,
    menu = [
      ...(writer ? [0] : []),
      ...(reviewer ? [6] : []),
      ...(admin ? [2] : []),
      ...(admin || auditor ? [3] : []),
      5,
      4,
    ];
  const event = logs.find((x) => x.id === logid) || logs[0],
    matches = (s: string) =>
      s.toLocaleLowerCase().includes(filter.toLocaleLowerCase());
  const staff = people.filter((p) =>
    matches(
      p.user_id +
        " " +
        p.display_name +
        " " +
        p.roles.map((r) => roles[r]).join(" "),
    ),
  );
  const close = () => {
      O("");
      T("");
    },
    refresh = () => Z((x) => x + 1);
  function go(v: number, key = id, entry = "") {
    if (busy) return;
    V(v);
    D(key);
    U(entry);
    Y([]);
    S(null);
    Q("");
    F("");
    R("");
    N("");
    K("");
    A([]);
    T("");
    M(false);
    O("");
    L(true);
    J([]);
    AC([]);
    AD("");
    LM(100);
    refresh();
  }
  async function run(text: string, fn: () => Promise<void>) {
    if (busy) return;
    T("");
    B(text);
    try {
      await fn();
    } catch (x) {
      T(err(x));
    } finally {
      B("");
    }
  }
  useEffect(() => {
    let ok = true;
    async function fetchView() {
      const list = (await api.getMatters()).items;
      if (!ok) return;
      I(list);
      const key = id || list[0]?.id || "";
      if (!id && key) {
        D(key);
        return;
      }
      if (view === 6) {
        const a = await api.pendingReviews();
        if (ok) P(a);
      }
      if (work && key) {
        const a = await api.getHistory(key, limit);
        if (ok) {
          Y(a);
          U((prev) =>
            prev && a.some((x) => x.id === prev)
              ? prev
              : prev
                ? ""
                : a[0]?.id || "",
          );
          if (view === 1 && a.length === limit && limit < 100) LM(100);
        }
      }
      if (view === 2) {
        const a = await api.listUsers();
        if (ok) G(a);
        if (key) {
          const z = await api.listMatterAccess(key);
          if (ok) AC(z);
        }
      }
      if (view === 3 && (key || admin)) {
        const a = await api.listAudit(admin ? {} : { matter_id: key });
        if (ok) J(a);
      }
    }
    fetchView()
      .catch((x) => {
        if (ok) T(err(x));
      })
      .finally(() => {
        if (ok) L(false);
      });
    return () => {
      ok = false;
    };
  }, [tick, view, id, admin, work, limit]);
  useEffect(() => {
    let ok = true;
    if (first)
      api
        .getSource(first)
        .then((x) => {
          if (ok) S(x);
        })
        .catch((x) => {
          if (ok) T(err(x));
        });
    return () => {
      ok = false;
    };
  }, [first, hid]);
  function openSource(key: string) {
    run("Đang mở văn bản", async () => {
      S(await api.getSource(key));
      W(true);
      if (!work) O("source");
      else if (innerWidth < 1120) O("evidence");
      else document.querySelector(".right")?.scrollTo(0, 0);
    });
  }
  function choose(x: HistoryItem) {
    U(x.id);
    S(null);
    N("");
    Q("");
    R("");
    F("");
    close();
  }
  function update(x: HistoryItem) {
    Y((a) => [x, ...a.filter((j) => j.id !== x.id)]);
    choose(x);
    refresh();
  }
  function ask(e: FormEvent) {
    e.preventDefault();
    if (!m || !q.trim()) return;
    run("GPT đang kiểm tra căn cứ và soạn phản hồi", async () => {
      const x = await api.research({
        matter_id: id,
        question: original || q.trim(),
        tax_type: m.tax_types[0],
        tax_period: m.tax_period || undefined,
        material_facts: original
          ? [facts, q].filter(Boolean).join("\n")
          : undefined,
      });
      update(x.history);
      W(true);
    });
  }
  function act(state: string) {
    if (!h) return;
    run("Đang cập nhật", async () => {
      const x =
        state === "submit"
          ? await api.submitHistory(id, h.id)
          : state === "withdraw"
            ? await api.withdrawHistory(id, h.id)
            : await api.reviewHistory(
                id,
                h.id,
                state === "approve" ? "approved" : "rejected",
                note.trim() || undefined,
              );
      update(x);
      T("Đã cập nhật · " + stages[x.review_status]);
    });
  }
  const exportFile = (pdf: boolean) =>
    h &&
    run("Đang tạo báo cáo", async () =>
      download(
        await (pdf ? api.exportPDF : api.exportWord)(id, h.id),
        hs(id) + "-v" + h.answer_version + (pdf ? ".pdf" : ".docx"),
      ),
    );
  function saveForm(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget),
      get = (k: string) => String(f.get(k) || "").trim();
    run("Đang lưu", async () => {
      if (modal === "new") {
        const a = await api.createMatter({
          title: get("title"),
          client_name: get("client"),
          tax_types: [get("tax") as TaxType],
          tax_period: get("year"),
        });
        I([a, ...matters]);
        V(0);
        D(a.id);
        Y([]);
        U("");
        S(null);
        Q("");
        R("");
        F("");
        M(false);
      }
      if (modal === "edit" && h && res) {
        const sections = Object.fromEntries(
          Object.keys(labels).map((k) => [
            k,
            res.sections[k].map((b, i) => ({ ...b, text: get(k + i) })),
          ]),
        );
        update(await api.reviseHistory(id, h.id, sections, get("reason")));
      }
      if (modal === "user") {
        const roles = f.getAll("roles") as Role[];
        if (!roles.length) throw Error("Chọn ít nhất một vai trò.");
        if (person)
          await api.updateUser(person.user_id, {
            display_name: get("name"),
            roles,
            is_active: f.has("active"),
          });
        else
          await api.createUser({
            user_id: get("uid"),
            display_name: get("name"),
            roles,
            password: String(f.get("password")),
          });
      }
      if (modal === "grant") {
        await api.grantMatterAccess(id, get("uid"), {
          can_export: f.has("export"),
          can_export_json: f.has("json"),
        });
        AD("");
      }
      close();
      refresh();
    });
  }
  const detail = (l: SourceDetail) => (
    <section className="source">
      <div className="lawhead">
        <span className="doc">
          <ScrollText />
        </span>
        <div>
          <strong>{l.legal_identifier}</strong>
          <small>{l.title}</small>
        </div>
      </div>
      <h3>{l.citation_path}</h3>
      <blockquote tabIndex={0}>{l.content}</blockquote>
      <div className="row spread">
        <small>
          {l.source_page ? "Trang PDF " + l.source_page : "Trang chưa xác minh"}
        </small>
        {l.url && /^https?:\/\//.test(l.url) && (
          <a href={l.url} target="_blank" rel="noreferrer">
            Mở bản gốc
            <ArrowUpRight />
          </a>
        )}
      </div>
    </section>
  );
  const evidence = h ? (
    <SourcePanel
      key={h.id + ":" + h.answer_version}
      history={h}
      current={current}
      openSource={openSource}
      detail={detail}
    />
  ) : (
    <p>Chọn một lượt tra cứu để xem nguồn.</p>
  );
  const alert = msg && (
    <div className="alert row spread" role="status">
      {msg}
      <button aria-label="Đóng thông báo" onClick={() => T("")}>
        <X />
      </button>
    </div>
  );
  const pick = (
    <select
      aria-label="Chọn hồ sơ"
      value={id}
      onChange={(e) => go(view, e.target.value)}
      disabled={!!busy}
    >
      {matters.map((x) => (
        <option key={x.id} value={x.id}>
          {x.title}
        </option>
      ))}
    </select>
  );
  const noData = (
    <div className="empty">
      <Landmark />
      <h2>
        {loading ? "Đang tải…" : !m ? "Chưa có hồ sơ" : "Bắt đầu tra cứu"}
      </h2>
      <p>
        {writer
          ? "Chỉ dùng dữ liệu giả lập. Nội dung gửi đến GPT có thể phát sinh phí."
          : "Chọn hồ sơ đã được phân công."}
      </p>
      {writer &&
        (!m ? (
          <button className="primary" onClick={() => O("new")}>
            Tạo hồ sơ
          </button>
        ) : (
          <button
            className="outline"
            onClick={() =>
              Q(
                "Theo điểm a khoản 1 Điều 9 Luật 48/2024/QH15, những nhóm hàng hóa nào được nêu trong văn bản gốc?",
              )
            }
          >
            Dùng câu hỏi mẫu
          </button>
        ))}
    </div>
  );
  return (
    <div
      className={"shell " + (side ? "" : "mini ") + (mobile ? "mobile" : "")}
    >
      <a className="skip" href="#main">
        Đến nội dung
      </a>
      {mobile && (
        <button
          className="shade"
          aria-label="Đóng menu"
          onClick={() => M(false)}
        />
      )}
      <aside>
        <Logo />
        {writer && (
          <button
            className="new"
            disabled={!!busy}
            onClick={() => {
              M(false);
              O("new");
            }}
          >
            <Plus />
            Tạo hồ sơ
          </button>
        )}
        <div className="over">Không gian làm việc</div>
        <nav>
          {menu.map((v) => {
            const Icon = icons[v];
            return (
              <button
                key={v}
                aria-current={
                  v === view || (review && v === 6) ? "page" : undefined
                }
                onClick={() => go(v)}
              >
                <Icon />
                {nav[v]}
              </button>
            );
          })}
        </nav>
        {!admin && (
          <>
            <div className="over rec">Hồ sơ gần đây</div>
            <div className="recent">
              {matters.map((x) => (
                <button
                  title={x.title}
                  key={x.id}
                  aria-current={id === x.id && work ? "page" : undefined}
                  onClick={() => go(0, x.id)}
                >
                  <FileText />
                  <span>{x.title}</span>
                </button>
              ))}
            </div>
          </>
        )}
        <div className="sidefoot">
          <div className="row">
            <Avatar name={u.user_id} />
            <div>
              <strong>{u.user_id}</strong>
              <small>{u.roles.map((r) => roles[r]).join(", ")}</small>
            </div>
          </div>
        </div>
      </aside>
      <div className="area">
        <header>
          <div className="row crumb">
            <button
              className="icon"
              aria-label="Bật tắt menu"
              onClick={() => (innerWidth < 900 ? M(!mobile) : H(!side))}
            >
              <PanelLeft />
            </button>
            <span>{nav[view]}</span>
            {work && m && (
              <>
                <ChevronRight />
                <strong>{hs(id)}</strong>
              </>
            )}
          </div>
          <div className="row">
            <span className="preview">
              <Sparkles />
              GPT-4.1 mini
            </span>
            <button
              className="outline"
              disabled={!!busy}
              onClick={async () => {
                try {
                  await api.logout();
                  await endSso();
                } finally {
                  exit();
                }
              }}
            >
              <LogOut />
              Đăng xuất
            </button>
          </div>
        </header>
        <main id="main" key={view + id} className={work ? "work" : "scroll"}>
          {work ? (
            <>
              <div className="center">
                <div className="casehead">
                  <div className="row spread">
                    <span className="meta">
                      {m?.tax_types.map((t) => tax[t]).join(", ")} ·{" "}
                      {m?.tax_period} · {m?.client_name}
                    </span>
                    {m && (
                      <button
                        className="history"
                        disabled={!!busy}
                        onClick={() => O("documents")}
                      >
                        <Files /> Tài liệu
                      </button>
                    )}
                    <button
                      className="history"
                      disabled={!!busy}
                      onClick={() => O("history")}
                    >
                      <History />
                      Lịch sử
                    </button>
                  </div>
                  <div className="mainTitle">
                    <h1>{m?.title || "Tra cứu pháp luật"}</h1>
                    {draft && (
                      <Badge
                        s={Math.max(
                          0,
                          Object.keys(stages).indexOf(h!.review_status),
                        )}
                      />
                    )}
                    <button
                      aria-label="Mở nguồn"
                      className={"icon " + (show ? "toggle" : "")}
                      onClick={() => {
                        W(true);
                        if (innerWidth < 1120) O("evidence");
                      }}
                    >
                      <BookOpen />
                    </button>
                  </div>
                </div>
                {!modal && alert}
                <div className="conversation" key={hid}>
                  {!h ? (
                    noData
                  ) : (
                    <>
                      <div className="question">
                        {h.question}
                        {h.material_facts && <small>{h.material_facts}</small>}
                      </div>
                      <div className="ai row">
                        <span className="spark">
                          <Sparkles />
                        </span>
                        THTax Copilot{" "}
                        <span className="small">
                          {h.provenance?.model} · V{h.answer_version}
                        </span>
                        <button
                          aria-label="Sao chép"
                          className="icon"
                          onClick={() =>
                            run("Đang sao chép", async () => {
                              await navigator.clipboard.writeText(
                                h.answer ||
                                  Object.values(res?.sections || {})
                                    .flat()
                                    .map((b) => b.text)
                                    .join("\n"),
                              );
                              T("Đã sao chép");
                            })
                          }
                        >
                          <Copy />
                        </button>
                      </div>
                      <div className="answer">
                        {draft ? (
                          Object.entries(labels).map(([key, title], i) =>
                            res.sections[key]?.length ? (
                              <div key={key} className="point">
                                <b>{i + 1}</b>
                                <div>
                                  <strong>{title}</strong>
                                  {res.sections[key].map((b, j) => (
                                    <p key={j}>
                                      {b.text}{" "}
                                      {b.citation_ids.map((c) => (
                                        <button
                                          key={c}
                                          className="cite"
                                          onClick={() => openSource(c)}
                                        >
                                          [
                                          {1 +
                                            refs.findIndex(
                                              (x) => x.source_id === c,
                                            )}
                                          ]
                                        </button>
                                      ))}
                                    </p>
                                  ))}
                                </div>
                              </div>
                            ) : null,
                          )
                        ) : (
                          <>
                            <h2>
                              {res?.status === "clarify"
                                ? "Cần bổ sung thông tin"
                                : "Chưa thể đưa ra kết luận"}
                            </h2>
                            {res?.clarification_questions.map((c) => (
                              <p key={c}>{c}</p>
                            ))}
                            <p>
                              {h.warnings.find(
                                (w) => !w.match(/^(abstain|clarify|draft):/),
                              ) || h.answer}
                            </p>
                          </>
                        )}
                        {h.review_note && (
                          <p className="alert">Nhận xét · {h.review_note}</p>
                        )}
                        {[
                          ...new Set([
                            ...(res?.warnings || []),
                            ...h.warnings.filter(
                              (x) => !x.match(/^(abstain|clarify|draft):/),
                            ),
                          ]),
                        ].length > 0 && (
                          <details>
                            <summary>Lưu ý khi sử dụng</summary>
                            {[
                              ...new Set([
                                ...(res?.warnings || []),
                                ...h.warnings,
                              ]),
                            ]
                              .filter(
                                (x) => !x.match(/^(abstain|clarify|draft):/),
                              )
                              .map((w) => (
                                <p key={w}>{w}</p>
                              ))}
                          </details>
                        )}
                        {refs.map((l, i) => (
                          <button
                            className="ref"
                            key={l.source_id}
                            onClick={() => openSource(l.source_id)}
                          >
                            <BookMarked />[{i + 1}] {l.legal_identifier} · Điều{" "}
                            {l.dieu || "—"}
                            <ChevronRight />
                          </button>
                        ))}
                      </div>
                    </>
                  )}
                </div>
                {m && (
                  <footer>
                    {busy && (
                      <p className="hint" role="status">
                        {busy}…
                      </p>
                    )}
                    {writer && !review && (
                      <form className="composer" onSubmit={ask}>
                        <textarea
                          rows={2}
                          maxLength={2000}
                          aria-label="Câu hỏi"
                          value={q}
                          onChange={(e) => Q(e.target.value)}
                          disabled={!!busy}
                          placeholder={
                            original
                              ? "Thêm dữ kiện cho câu vừa hỏi…"
                              : "Hỏi GPT về quy định thuế…"
                          }
                          onKeyDown={(e) => {
                            if (
                              e.key === "Enter" &&
                              !e.shiftKey &&
                              !e.nativeEvent.isComposing &&
                              !busy
                            )
                              ask(e);
                          }}
                        />
                        <button
                          className="primary"
                          aria-label="Gửi câu hỏi"
                          disabled={!!busy || !q.trim()}
                        >
                          <ArrowUp />
                        </button>
                      </form>
                    )}
                    {h && (
                      <>
                        {reviewer && h.review_status === "under_review" && (
                          <textarea
                            rows={2}
                            aria-label="Nhận xét thẩm định"
                            value={note}
                            onChange={(e) => N(e.target.value)}
                            placeholder="Nhập nhận xét hoặc lý do từ chối…"
                          />
                        )}
                        <div className="row end">
                          {original ? (
                            <button
                              onClick={() => {
                                R("");
                                F("");
                                Q("");
                              }}
                            >
                              Hủy bổ sung
                            </button>
                          ) : (
                            writer &&
                            res?.status === "clarify" && (
                              <button
                                className="outline"
                                onClick={() => {
                                  R(h.question);
                                  F(h.material_facts || "");
                                  Q("");
                                }}
                              >
                                Bổ sung dữ kiện
                              </button>
                            )
                          )}
                          {draft && (
                            <>
                              <button
                                disabled={!!busy}
                                className="sub"
                                onClick={() => exportFile(false)}
                              >
                                <Download />
                                {h.review_status === "approved"
                                  ? "Tải Word"
                                  : "Word nháp"}
                              </button>
                              {h.review_status === "approved" && (
                                <button
                                  disabled={!!busy}
                                  className="outline"
                                  onClick={() => exportFile(true)}
                                >
                                  PDF
                                </button>
                              )}
                              {writer &&
                                !review &&
                                ["draft", "approved", "rejected"].includes(
                                  h.review_status,
                                ) && (
                                  <button
                                    className="outline"
                                    disabled={!!busy}
                                    onClick={() => O("edit")}
                                  >
                                    <PenLine />
                                    Chỉnh sửa
                                  </button>
                                )}
                              {writer && h.review_status === "draft" && (
                                <button
                                  className="primary"
                                  disabled={!!busy}
                                  onClick={() => O("submit")}
                                >
                                  <Send />
                                  Gửi duyệt
                                </button>
                              )}
                              {writer &&
                                h.review_status === "under_review" &&
                                h.submitted_by === u.user_id && (
                                  <button
                                    className="outline"
                                    disabled={!!busy}
                                    onClick={() => O("withdraw")}
                                  >
                                    <RotateCcw />
                                    Thu hồi
                                  </button>
                                )}
                              {reviewer &&
                                h.review_status === "under_review" &&
                                h.submitted_by !== u.user_id && (
                                  <>
                                    <button
                                      className="danger"
                                      disabled={!!busy}
                                      onClick={() =>
                                        note.trim()
                                          ? O("reject")
                                          : T("Cần nhập lý do từ chối")
                                      }
                                    >
                                      Từ chối
                                    </button>
                                    <button
                                      disabled={!!busy}
                                      className="primary"
                                      onClick={() => O("approve")}
                                    >
                                      <Check />
                                      Phê duyệt
                                    </button>
                                  </>
                                )}
                            </>
                          )}
                        </div>
                      </>
                    )}
                  </footer>
                )}
              </div>
              {show && (
                <div className="right" key={hid}>
                  <div className="row spread">
                    <h2 className="row">
                      <BookOpen />
                      Căn cứ pháp lý
                    </h2>
                    <button aria-label="Ẩn nguồn" onClick={() => W(false)}>
                      <PanelRight />
                    </button>
                  </div>
                  {evidence}
                  <button className="outline wide" onClick={() => go(4)}>
                    <Search />
                    Tra cứu kho pháp luật
                  </button>
                  <p className="hint">
                    Nguồn v2.2 · Kiểm tra văn bản sửa đổi trước khi sử dụng. Dữ
                    liệu nhập cho GPT có thể phát sinh phí.
                  </p>
                </div>
              )}
            </>
          ) : (
            <div className="container">
              <div className="row spread pagehead">
                <h1>{view === 2 ? "Quản lý nhân viên" : nav[view]}</h1>
                <div className="row">
                  <button
                    className="icon"
                    aria-label="Tải lại"
                    onClick={() => go(view)}
                  >
                    <RefreshCw />
                  </button>
                  {view === 2 && (
                    <button
                      className="primary"
                      onClick={() => {
                        C(null);
                        O("user");
                      }}
                    >
                      <Plus />
                      Thêm nhân viên
                    </button>
                  )}
                </div>
              </div>
              {!modal && alert}
              {busy && <p role="status">{busy}…</p>}
              {view === 2 && (
                <div className="stats">
                  {[Users, UserRoundCheck, UserRoundMinus].map((Icon, i) => (
                    <div className="card row" key={i}>
                      <span className={"stat c" + i}>
                        <Icon />
                      </span>
                      <div>
                        {["Tổng nhân viên", "Đang hoạt động", "Đã khóa"][i]}
                        <b>
                          {
                            people.filter(
                              (p) => i === 0 || p.is_active === (i === 1),
                            ).length
                          }
                        </b>
                      </div>
                    </div>
                  ))}
                </div>
              )}
              {view === 3 && (
                <div className="row filters">
                  {!admin && pick}
                  <button
                    className="outline"
                    onClick={() =>
                      run("Đang kiểm tra", async () => {
                        const v = await api.verifyAudit();
                        T(
                          v.ok
                            ? "Nhật ký toàn vẹn · " + v.checked + " sự kiện"
                            : "Cần kiểm tra nhật ký",
                        );
                      })
                    }
                  >
                    <ShieldCheck />
                    Kiểm tra toàn vẹn
                  </button>
                </div>
              )}
              <form
                className="row filters"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (view === 4 && filter.trim())
                    run("Tìm nguồn", async () => {
                      const a = await api.searchSources(filter.trim());
                      A(a);
                      if (!a.length) T("Không có kết quả phù hợp");
                    });
                }}
              >
                <label className="search">
                  <Search />
                  <input
                    type="search"
                    aria-label="Tìm kiếm"
                    placeholder={
                      view === 4
                        ? "Nhập điều khoản, số hiệu hoặc từ khóa…"
                        : "Tìm trong danh sách…"
                    }
                    value={filter}
                    onChange={(e) => {
                      K(e.target.value);
                      if (view === 4) A([]);
                    }}
                  />
                </label>
                {view === 4 && (
                  <button
                    className="primary"
                    disabled={!filter.trim() || !!busy}
                  >
                    Tìm văn bản
                  </button>
                )}
              </form>
              {loading && <p>Đang tải…</p>}
              {view === 4 ? (
                <div className="lawlist">
                  {!hits.length && (
                    <p>
                      Tra cứu 12 văn bản bằng từ khóa. Thao tác này không gọi
                      GPT.
                    </p>
                  )}
                  {hits.map((l) => (
                    <button
                      key={l.source_id}
                      className="card"
                      onClick={() => openSource(l.source_id)}
                    >
                      <span className="doc">
                        <FileText />
                      </span>
                      <div>
                        <small>
                          {l.title} · {l.legal_identifier}
                        </small>
                        <h3>{l.citation_path}</h3>
                        <p>{l.snippet}</p>
                      </div>
                      <ChevronRight />
                    </button>
                  ))}
                </div>
              ) : view === 2 ? (
                <>
                  <div className="card table">
                    <table>
                      <thead>
                        <tr>
                          <th>Nhân viên</th>
                          <th>Vai trò</th>
                          <th>Trạng thái</th>
                          <th>Thao tác</th>
                        </tr>
                      </thead>
                      <tbody>
                        {staff.map((p) => (
                          <tr key={p.user_id}>
                            <td>
                              <div className="row">
                                <Avatar name={p.display_name || p.user_id} />
                                <div>
                                  <strong>{p.display_name || p.user_id}</strong>
                                  <small>{p.user_id}</small>
                                </div>
                              </div>
                            </td>
                            <td>{p.roles.map((r) => roles[r]).join(", ")}</td>
                            <td>
                              <span
                                className={"badge s" + (p.is_active ? 2 : 3)}
                              >
                                <i />
                                {p.is_active ? "Hoạt động" : "Đã khóa"}
                              </span>
                            </td>
                            <td>
                              <button
                                className="icon"
                                aria-label={"Quản lý " + p.user_id}
                                disabled={p.user_id === u.user_id}
                                onClick={() => {
                                  C(p);
                                  O("user");
                                }}
                              >
                                <Ellipsis />
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <h2 className="row grant">
                    <UserCog />
                    Phân quyền hồ sơ
                  </h2>
                  <div className="row filters">
                    {pick}
                    <button
                      className="primary"
                      disabled={!id || loading}
                      onClick={() => {
                        AD("");
                        O("grant");
                      }}
                    >
                      Cấp quyền
                    </button>
                  </div>
                  {access.map((a) => (
                    <div className="card row grantRow" key={a.user_id}>
                      <strong>{a.user_id}</strong>
                      <small>
                        Đọc {a.can_export ? "· Word/PDF" : ""}{" "}
                        {a.can_export_json ? "· JSON" : ""}
                      </small>
                      <button
                        className="outline"
                        onClick={() => {
                          AD(a.user_id);
                          O("grant");
                        }}
                      >
                        Chỉnh sửa
                      </button>
                      <button
                        className="danger"
                        onClick={() => {
                          AD(a.user_id);
                          O("revoke");
                        }}
                      >
                        Thu hồi
                      </button>
                    </div>
                  ))}
                </>
              ) : view === 3 ? (
                <div className="audit">
                  <div className="card table">
                    <table>
                      <thead>
                        <tr>
                          <th>Thời gian</th>
                          <th>Người dùng</th>
                          <th>Hoạt động</th>
                        </tr>
                      </thead>
                      <tbody>
                        {logs
                          .filter((l) =>
                            matches(
                              l.actor + " " + l.action + " " + action(l.action),
                            ),
                          )
                          .map((l) => (
                            <tr
                              key={l.id}
                              className={event === l ? "current" : ""}
                              onClick={() => selectLog(l.id)}
                            >
                              <td>
                                <button onClick={() => selectLog(l.id)}>
                                  {time(l.created_at)}
                                </button>
                              </td>
                              <td>{l.actor}</td>
                              <td>{action(l.action)}</td>
                            </tr>
                          ))}
                      </tbody>
                    </table>
                    {!logs.length && <p className="count">Chưa có sự kiện.</p>}
                  </div>
                  {event && (
                    <section className="card detail">
                      <h2 className="row">
                        <ShieldCheck />
                        Chi tiết sự kiện
                      </h2>
                      <h3>{action(event.action)}</h3>
                      {[
                        ["Thời gian", time(event.created_at)],
                        ["Người thực hiện", event.actor],
                        [
                          "Đối tượng",
                          event.resource_type + " · " + event.resource_id,
                        ],
                        ...Object.entries(event.detail || {}).map(([k, v]) => [
                          action(k),
                          typeof v === "object" ? JSON.stringify(v) : String(v),
                        ]),
                      ].map(([k, v]) => (
                        <div key={k}>
                          <small>{k}</small>
                          <strong>{v}</strong>
                        </div>
                      ))}
                    </section>
                  )}
                </div>
              ) : view === 6 ? (
                <div className="lawlist">
                  {pending
                    .filter((c) => matches(c.matter_title + c.client_name))
                    .map((c) => (
                      <button
                        className="card"
                        key={c.id}
                        onClick={() => go(1, c.matter_id, c.id)}
                      >
                        <span className="doc">
                          <ClipboardCheck />
                        </span>
                        <div>
                          <h3>{c.matter_title}</h3>
                          <small>
                            {c.client_name} · {c.submitted_by} · Phiên bản{" "}
                            {c.answer_version}
                          </small>
                          <p>{c.question}</p>
                        </div>
                        <ChevronRight />
                      </button>
                    ))}
                  {!loading && !pending.length && (
                    <div className="empty">
                      <Inbox />
                      <h2>Không có hồ sơ chờ duyệt</h2>
                      <p>
                        Chuyên viên cần gửi bản nháp và quản trị viên cần phân
                        công hồ sơ.
                      </p>
                    </div>
                  )}
                </div>
              ) : (
                <div className="lawlist">
                  {matters
                    .filter((x) => matches(x.title + x.client_name))
                    .map((x) => (
                      <button
                        className="card"
                        key={x.id}
                        onClick={() => go(admin && !writer ? 2 : 0, x.id)}
                      >
                        <span className="doc">
                          <FileText />
                        </span>
                        <div>
                          <h3>{x.title}</h3>
                          <small>
                            {hs(x.id)} · {x.client_name} · {x.tax_period} ·{" "}
                            {x.tax_types.join(", ")}
                          </small>
                        </div>
                        <ChevronRight />
                      </button>
                    ))}
                  {!matters.length && noData}
                </div>
              )}
            </div>
          )}
        </main>
      </div>
      {modal && (
        <Modal
          close={() => {
            if (!busy) close();
          }}
          title={modal === "evidence" ? "Căn cứ pháp lý" : titles[modal]}
        >
          {alert}
          {modal === "documents" && m && (
            <Documents key={m.id} matter={m} user={u} />
          )}
          {modal === "source" && source && detail(source)}
          {modal === "evidence" && evidence}
          {modal === "history" && (
            <div className="lawlist">
              {history.map((x) => (
                <button className="card" key={x.id} onClick={() => choose(x)}>
                  <div>
                    <small>
                      {time(x.created_at)} · V{x.answer_version} ·{" "}
                      {x.research_result?.status === "draft"
                        ? stages[x.review_status]
                        : "Chưa có bản nháp"}
                    </small>
                    <p>{x.question}</p>
                  </div>
                </button>
              ))}
              {!history.length && <p>Chưa có lượt tra cứu.</p>}
              {history.length === limit && limit < 100 && (
                <button onClick={() => LM(100)}>Xem thêm</button>
              )}
            </div>
          )}
          {["submit", "approve", "reject", "withdraw"].includes(modal) && (
            <>
              <p>
                {m?.title} · Phiên bản {h?.answer_version}
              </p>
              <p>{note || h?.question}</p>
              <div className="row end">
                <button className="outline" onClick={close} disabled={!!busy}>
                  Hủy
                </button>
                <button
                  className="primary"
                  disabled={!!busy}
                  onClick={() => act(modal)}
                >
                  Xác nhận
                </button>
              </div>
            </>
          )}
          {modal === "revoke" && (
            <>
              <p>
                Thu hồi quyền của {aid} trong {m?.title}?
              </p>
              <button
                className="danger"
                disabled={!!busy}
                onClick={() =>
                  run("Đang thu hồi", async () => {
                    await api.revokeMatterAccess(id, aid);
                    close();
                    refresh();
                  })
                }
              >
                Xác nhận thu hồi
              </button>
            </>
          )}
          {["grant", "new", "edit", "user"].includes(modal) && (
            <form onSubmit={saveForm}>
              {modal === "new" && (
                <>
                  <label>
                    Tên hồ sơ
                    <input required name="title" maxLength={110} />
                  </label>
                  <label>
                    Khách hàng giả lập
                    <input name="client" required maxLength={100} />
                  </label>
                  <label>
                    Sắc thuế
                    <select name="tax">
                      {Object.entries(tax).map(([k, v]) => (
                        <option key={k} value={k}>
                          {v}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Kỳ thuế
                    <input
                      required
                      name="year"
                      defaultValue="2026"
                      placeholder="2026 hoặc 2026-08"
                    />
                  </label>
                </>
              )}
              {modal === "edit" && res && (
                <>
                  {Object.entries(labels).map(([k, t]) =>
                    res.sections[k].map((b, i) => (
                      <label key={k + i}>
                        {t}
                        <textarea required name={k + i} defaultValue={b.text} />
                      </label>
                    )),
                  )}
                  <label>
                    Lý do chỉnh sửa
                    <input name="reason" required />
                  </label>
                </>
              )}
              {modal === "user" && (
                <>
                  {!person && (
                    <>
                      <label>
                        Tên đăng nhập
                        <input
                          name="uid"
                          pattern="[a-z0-9._\-]{3,64}"
                          required
                          autoComplete="off"
                        />
                      </label>
                      <label>
                        Mật khẩu tạm
                        <input
                          type="password"
                          name="password"
                          required
                          minLength={8}
                          autoComplete="new-password"
                        />
                      </label>
                    </>
                  )}
                  <label>
                    Họ tên
                    <input
                      name="name"
                      defaultValue={person?.display_name}
                      maxLength={128}
                    />
                  </label>
                  {(Object.keys(roles) as Role[]).map((r) => (
                    <label className="row" key={r}>
                      <input
                        type="checkbox"
                        name="roles"
                        value={r}
                        defaultChecked={
                          person ? person.roles.includes(r) : r === "researcher"
                        }
                      />
                      {roles[r]}
                    </label>
                  ))}
                  {person && (
                    <label className="row">
                      <input
                        type="checkbox"
                        name="active"
                        defaultChecked={person.is_active}
                      />
                      Cho phép hoạt động
                    </label>
                  )}
                </>
              )}
              {modal === "grant" && (
                <>
                  <strong>{m?.title}</strong>
                  <label>
                    Nhân viên
                    <select name="uid" required defaultValue={aid}>
                      {people
                        .filter(
                          (p) =>
                            p.is_active &&
                            p.user_id !== u.user_id &&
                            p.user_id !== m?.created_by &&
                            (aid
                              ? p.user_id === aid
                              : !access.some((a) => a.user_id === p.user_id)),
                        )
                        .map((p) => (
                          <option key={p.user_id} value={p.user_id}>
                            {p.display_name || p.user_id}
                          </option>
                        ))}
                    </select>
                  </label>
                  <label className="row">
                    <input
                      type="checkbox"
                      name="export"
                      defaultChecked={
                        access.find((a) => a.user_id === aid)?.can_export
                      }
                    />
                    Cho phép xuất Word/PDF
                  </label>
                  <label className="row">
                    <input
                      type="checkbox"
                      name="json"
                      defaultChecked={
                        access.find((a) => a.user_id === aid)?.can_export_json
                      }
                    />
                    Cho phép xuất JSON
                  </label>
                </>
              )}
              <button className="primary" disabled={!!busy}>
                {busy || "Lưu"}
              </button>
            </form>
          )}
        </Modal>
      )}
    </div>
  );
}
const titles: Record<string, string> = {
  documents: "Tài liệu hồ sơ",
  source: "Căn cứ pháp lý",
  history: "Lịch sử tra cứu",
  submit: "Gửi thẩm định",
  approve: "Phê duyệt bản nháp",
  reject: "Từ chối bản nháp",
  withdraw: "Thu hồi bản gửi",
  revoke: "Thu hồi quyền",
  grant: "Phân quyền hồ sơ",
  new: "Tạo hồ sơ",
  edit: "Lưu phiên bản mới",
  user: "Tài khoản nhân viên",
};
function action(k: string) {
  return (
    (
      {
        "history.view": "Xem lịch sử",
        "history.add": "Lưu tra cứu",
        "history.submit": "Gửi thẩm định",
        "history.review": "Thẩm định",
        "history.withdraw": "Thu hồi",
        "matter.create": "Tạo hồ sơ",
        "auth.login": "Đăng nhập",
        "auth.logout": "Đăng xuất",
        "research.guardrail": "Kiểm tra căn cứ",
        matter_id: "Mã hồ sơ",
        request_id: "Mã yêu cầu",
        source_ids: "Nguồn trích dẫn",
        "access.denied": "Từ chối truy cập",
      } as Record<string, string>
    )[k] || k
  );
}
