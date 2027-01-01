"use client";

import { Fragment, useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import {
  api,
  type Citation,
  type CaseFacts,
  type ClarificationScenario,
  type ResearchRequest,
  type HistoryItem,
  type Matter as ApiMatter,
  type SourceDetail,
  type SourceHit,
  type TaxType,
  type AuthUser,
  getAccessToken,
} from "@/services/api";
import { LoginScreen, RoleLabel } from "@/components/Scrum64Panels";
import { ReviewWorkspace } from "@/components/ReviewWorkspace";
import { AdminWorkspace } from "@/components/AdminWorkspace";
import { AuditWorkspace } from "@/components/AuditWorkspace";

type ResearchStatus = "draft" | "clarify" | "abstain";
type ResearchBlock = { text: string; citation_ids?: string[] };
type ResearchResult = {
  status: ResearchStatus;
  sections?: Record<string, ResearchBlock[]>;
  clarification_questions?: string[];
  warnings?: string[];
};

// Kiểu mở rộng để tương thích với API cũ và mới.
type ResearchApiResponse = Awaited<ReturnType<typeof api.research>> & {
  research_result?: ResearchResult | null;
};
type ResearchHistory = HistoryItem & {
  research_result?: ResearchResult | null;
};


type CaseInput = {
  material: string;
  scenario: ClarificationScenario | "";
  facts: CaseFacts;
};
type PendingClarification = {
  request: ResearchRequest;
  questions: string[];
};
const EMPTY_CASE_INPUT: CaseInput = { material: "", scenario: "", facts: {} };
const FACT_FIELDS: Record<ClarificationScenario, { key: keyof CaseFacts; label: string; placeholder: string }[]> = {
  goods_rate: [
    { key: "goods_description", label: "Mô tả hàng hóa", placeholder: "Ví dụ: Máy tính xách tay" },
    { key: "transaction_type", label: "Loại giao dịch", placeholder: "Ví dụ: Bán trong nước" },
    { key: "transaction_date", label: "Ngày giao dịch", placeholder: "YYYY-MM-DD" },
  ],
  residency: [
    { key: "presence_period", label: "Thời gian hiện diện", placeholder: "Ví dụ: 190 ngày trong năm" },
    { key: "accommodation", label: "Nơi ở / chỗ ở", placeholder: "Ví dụ: Nhà thuê tại Việt Nam" },
    { key: "foreign_residency", label: "Tình trạng cư trú nước ngoài", placeholder: "Ví dụ: Không có chứng nhận cư trú nước ngoài" },
  ],
};

function buildCaseFacts(input: CaseInput): CaseFacts {
  const facts: CaseFacts = {};
  if (input.scenario) {
    for (const { key } of FACT_FIELDS[input.scenario]) {
      const value = input.facts[key]?.trim();
      if (value) facts[key] = value;
    }
  }
  return facts;
}

const sectionTitles: Record<string, string> = {
  issue: "1. Vấn đề pháp lý",
  facts: "2. Thông tin và tình tiết",
  authority: "3. Căn cứ pháp lý",
  analysis: "4. Phân tích pháp lý",
  limitations: "5. Hạn chế và lưu ý",
  next_steps: "6. Hướng xử lý tiếp theo",
};

const sectionOrder = [
  "issue",
  "facts",
  "authority",
  "analysis",
  "limitations",
  "next_steps",
] as const;

type SectionKey = (typeof sectionOrder)[number];
type SectionDraft = Record<SectionKey, string>;

const EMPTY_SECTION_DRAFT: SectionDraft = {
  issue: "", facts: "", authority: "", analysis: "", limitations: "", next_steps: "",
};

// Gộp các block của một phần thành văn bản để hiển thị trong ô nhập.
function blocksToText(blocks: ResearchBlock[] | undefined): string {
  return (blocks ?? []).map((block) => block.text ?? "").join("\n\n");
}

// Tách văn bản người dùng nhập trở lại thành mảng block; giữ citation_ids cũ của phần đó
// theo thứ tự block để không làm mất liên kết trích dẫn khi chỉ sửa chữ.
function textToBlocks(text: string, previous: ResearchBlock[] | undefined): ResearchBlock[] {
  const parts = text.split(/\n\s*\n/).map((part) => part.trim()).filter(Boolean);
  if (parts.length === 0) return [];
  return parts.map((part, index) => {
    const citationIds = previous?.[index]?.citation_ids;
    return citationIds && citationIds.length > 0 ? { text: part, citation_ids: citationIds } : { text: part };
  });
}

function draftFromSections(sections: Record<string, ResearchBlock[]> | undefined): SectionDraft {
  const draft = { ...EMPTY_SECTION_DRAFT };
  for (const key of sectionOrder) draft[key] = blocksToText(sections?.[key]);
  return draft;
}

function sectionsFromDraft(
  draft: SectionDraft,
  previous: Record<string, ResearchBlock[]> | undefined,
): Record<string, ResearchBlock[]> {
  const sections: Record<string, ResearchBlock[]> = {};
  for (const key of sectionOrder) sections[key] = textToBlocks(draft[key] ?? "", previous?.[key]);
  return sections;
}

function ResearchPanel({
  result,
  citations,
  onOpenCitation,
}: {
  result: ResearchResult;
  citations: Citation[];
  onOpenCitation: (citation: Citation) => void;
}) {
  const statusLabels: Record<ResearchStatus, string> = {
    draft: "Bản dự thảo — chưa thẩm định",
    clarify: "Cần bổ sung thông tin",
    abstain: "Chưa đủ căn cứ để kết luận",
  };

  return (
    <div className="research-result">
      <div
        className={`research-status ${result.status}`}
        role="status"
      >
        {statusLabels[result.status]}
      </div>

      {sectionOrder.map((key) => {
        const blocks = result.sections?.[key] ?? [];

        return (
          <section key={key} className="research-section">
            <h3>{sectionTitles[key]}</h3>

            {blocks.length === 0 && (
              <p className="research-empty">
                Chưa có nội dung.
              </p>
            )}

            {blocks.map((block, index) => (
              <div key={index} className="research-block">
                <p>{block.text}</p>

                {(block.citation_ids ?? []).map(
                  (citationId, citationIndex) => {
                    const citation = citations.find(
                      (c) =>
                        String(c.source_id) === String(citationId) ||
                        ("id" in c &&
                          String(c.id) === String(citationId))
                    );

                    return citation ? (
                      <button
                        key={citationIndex}
                        type="button"
                        className="citation-link"
                        onClick={() => onOpenCitation(citation)}
                      >
                        {citationLabel(citation)} ↗
                      </button>
                    ) : (
                      <small key={citationIndex}>
                        Mã trích dẫn: {citationId} (chưa đối chiếu được nguồn)
                      </small>
                    );
                  }
                )}
              </div>
            ))}
          </section>
        );
      })}

      {(result.clarification_questions ?? []).length > 0 && (
        <div className="research-clarification">
          <strong>Câu hỏi cần bổ sung</strong>

          <ol>
            {result.clarification_questions?.map((question, index) => (
              <li key={index}>{question}</li>
            ))}
          </ol>
        </div>
      )}

      {(result.warnings ?? []).length > 0 && (
        <div className="research-warning" role="alert">
          <strong>Cảnh báo từ hệ thống</strong>

          <ul>
            {result.warnings?.map((warning, index) => (
              <li key={index}>
                {warning === "missing_context"
                  ? "Thiếu thông tin về tình huống tra cứu."
                  : warning}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

type Matter = {
  id: string;
  name: string;
  company: string;
  tax: string;
  updated: string;
  status: "Đang xử lý" | "Lưu trữ";
};

function fromApiMatter(item: ApiMatter): Matter {
  return {
    id: item.id,
    name: item.title,
    company: item.client_name,
    tax: item.tax_types[0] ?? "VAT",
    updated: new Date(item.updated_at).toLocaleDateString("vi-VN"),
    status: item.status === "archived" ? "Lưu trữ" : "Đang xử lý",
  };
}

function getError(error: unknown): string {
  return error instanceof Error ? error.message : "Có lỗi khi kết nối máy chủ.";
}

function citationLabel(item: Citation): string {
  const parts = [
    item.diem ? `Điểm ${item.diem}` : null,
    item.khoan ? `Khoản ${item.khoan}` : null,
    item.dieu ? `Điều ${item.dieu}` : null,
    item.legal_identifier,
  ].filter(Boolean);
  return parts.join(", ") || item.title || `Nguồn #${item.source_id}`;
}

function byCreatedAt(a: HistoryItem, b: HistoryItem): number {
  return new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
}

function reviewLabel(status: string | undefined): string {
  switch (status) {
    case "draft": return "Bản nháp — chưa thẩm định";
    case "under_review": return "Đang thẩm định";
    case "approved": return "Đã duyệt";
    case "rejected": return "Bị từ chối";
    case "superseded": return "Đã thay thế";
    default: return "Chưa có kết quả tra cứu";
  }
}

export default function Home() {
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [activeView, setActiveView] = useState<"workspace" | "admin" | "reviews" | "audit">("workspace");
  const [matters, setMatters] = useState<Matter[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const selectedIdRef = useRef("");
  selectedIdRef.current = selectedId;

  const [loadingMatters, setLoadingMatters] = useState(true);
  const [creatingMatter, setCreatingMatter] = useState(false);
  const [mattersError, setMattersError] = useState("");
  const [search, setSearch] = useState("");
  const [taxFilter, setTaxFilter] = useState("Tất cả");
  const [year, setYear] = useState("2026");

  // Dữ liệu lịch sử được lưu ở backend và tách riêng cho từng hồ sơ.
  const [histories, setHistories] = useState<Record<string, HistoryItem[]>>({});
  const [researchResults, setResearchResults] = useState<Record<string, ResearchResult | null>>({});
  const [historyLoadingId, setHistoryLoadingId] = useState<string | null>(null);
  const [historyErrors, setHistoryErrors] = useState<Record<string, string>>({});
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [caseInputs, setCaseInputs] = useState<Record<string, CaseInput>>({});
  const [clarifications, setClarifications] = useState<Record<string, PendingClarification | undefined>>({});
  const researchLock = useRef(false);
  const conversationRef = useRef<HTMLDivElement>(null);
  const [sendingId, setSendingId] = useState<string | null>(null);
  const [sendErrors, setSendErrors] = useState<Record<string, string>>({});
  const [drawerOpen, setDrawerOpen] = useState(true);
  const [notice, setNotice] = useState("");
  const [exporting, setExporting] = useState(false);
  const [editingRevision, setEditingRevision] = useState(false);
  const [revisionDraft, setRevisionDraft] = useState<SectionDraft>(EMPTY_SECTION_DRAFT);
  const [revisionSaving, setRevisionSaving] = useState(false);
  // Khoá chung cho mọi thao tác thẩm định: đang gửi, đang thu hồi hoặc đang lưu phiên bản.
  const [reviewBusy, setReviewBusy] = useState(false);
  const reviewLock = useRef(false);
  const [exportErrors, setExportErrors] = useState<Record<string, string>>({});
  const exportLock = useRef(false);

  // Tìm kiếm nguồn luật thật, không lấy dữ liệu luật từ hằng số giả.
  const [sourceQuery, setSourceQuery] = useState("");
  const [sourceHits, setSourceHits] = useState<SourceHit[]>([]);
  const [sourceSearchDone, setSourceSearchDone] = useState(false);
  const [sourceSearchLoading, setSourceSearchLoading] = useState(false);
  const [sourceSearchError, setSourceSearchError] = useState("");
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null);
  const [sourceDetail, setSourceDetail] = useState<SourceDetail | null>(null);
  const [sourceLoading, setSourceLoading] = useState(false);
  const [sourceError, setSourceError] = useState("");

  useEffect(() => {
    const onUnauthorized = () => { setAuthUser(null); setActiveView("workspace"); setMatters([]); setSelectedId(""); setHistories({}); setDrafts({}); };
    window.addEventListener("vntax:unauthorized", onUnauthorized);
    return () => window.removeEventListener("vntax:unauthorized", onUnauthorized);
  }, []);

  useEffect(() => {
    let active = true;
    if (!getAccessToken()) { setAuthChecked(true); return () => { active = false; }; }
    api.me().then(user => { if (active) setAuthUser(user); })
      .catch(() => { /* token không hợp lệ đã bị xóa bởi lớp API */ })
      .finally(() => { if (active) setAuthChecked(true); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    if (!authUser) { setLoadingMatters(false); return () => { active = false; }; }
    setLoadingMatters(true);
    api.getMatters()
      .then((data) => {
        if (!active) return;
        setMatters(data.items.map(fromApiMatter));
        setSelectedId((current) => current || data.items[0]?.id || "");
        setMattersError("");
      })
      .catch((error: unknown) => {
        if (active) setMattersError(getError(error));
      })
      .finally(() => { if (active) setLoadingMatters(false); });
    return () => { active = false; };
  }, [authUser]);

  useEffect(() => {
    if (!authUser || !selectedId) return;
    let active = true;
    const id = selectedId;
    setHistoryLoadingId(id);
    setHistoryErrors((current) => ({ ...current, [id]: "" }));
    api.getHistory(id)
      .then((items) => {
        if (!active) return;
        setHistories((current) => {
          // Giữ những lượt tra cứu mới gửi trong khi GET lịch sử còn đang tải.
          const merged = new Map<string, HistoryItem>();
          const previous = new Map((current[id] ?? []).map((item) => [item.id, item]));
          for (const item of items) {
            const cached = previous.get(item.id);
            merged.set(item.id, {
              ...item,
              material_facts: item.material_facts ?? cached?.material_facts ?? null,
              clarification_scenario: item.clarification_scenario ?? cached?.clarification_scenario ?? null,
              case_facts: item.case_facts ?? cached?.case_facts,
              research_result: item.research_result ?? cached?.research_result,
            });
          }
          for (const item of current[id] ?? []) {
            if (!merged.has(item.id)) merged.set(item.id, item);
          }
          return { ...current, [id]: Array.from(merged.values()).sort(byCreatedAt) };
        });
      })
      .catch((error: unknown) => {
        if (active) setHistoryErrors((current) => ({ ...current, [id]: getError(error) }));
      })
      .finally(() => {
        if (active) setHistoryLoadingId((current) => current === id ? null : current);
      });
    return () => { active = false; };
  }, [authUser, selectedId]);

  useEffect(() => {
    // Đóng khung chỉnh sửa khi đổi hồ sơ để không gửi nội dung của hồ sơ cũ sang hồ sơ mới.
    setEditingRevision(false);
    setRevisionDraft(EMPTY_SECTION_DRAFT);
    setNotice("");
  }, [selectedId]);

  useEffect(() => {
    // Không để nguồn luật từ hồ sơ A xuất hiện khi đang chọn hồ sơ B.
    setNotice("");
    setSourceHits([]);
    setSourceQuery("");
    setSourceSearchDone(false);
    setSourceSearchError("");
    setSelectedCitation(null);
    setSourceDetail(null);
    setSourceError("");
  }, [selectedId]);

  useEffect(() => {
    let active = true;
    setSourceDetail(null);
    setSourceError("");
    if (!selectedCitation) {
      setSourceLoading(false);
      return () => { active = false; };
    }
    setSourceLoading(true);
    api.getSource(selectedCitation.source_id)
      .then((data) => { if (active) setSourceDetail(data); })
      .catch((error: unknown) => { if (active) setSourceError(getError(error)); })
      .finally(() => { if (active) setSourceLoading(false); });
    return () => { active = false; };
  }, [selectedCitation]);

  const selectedMatter = matters.find((item) => item.id === selectedId);
  const history = histories[selectedId] ?? [];
  const latestHistory = history[history.length - 1];
  const latestResult = latestHistory
    ? (latestHistory as ResearchHistory).research_result ?? researchResults[latestHistory.id]
    : null;
  const caseInput = caseInputs[selectedId] ?? EMPTY_CASE_INPUT;
  const latestHistoryId = latestHistory?.id;
  // Only scroll the history viewport, never the document or the composer.
  useEffect(() => {
    const area = conversationRef.current;
    if (area) area.scrollTop = area.scrollHeight;
  }, [selectedId, latestHistoryId, historyLoadingId, sendingId]);
  const pending = clarifications[selectedId];
  const exportReason = !selectedMatter ? "Hãy chọn hồ sơ."
    : historyLoadingId === selectedId ? "Đang tải lịch sử."
    : historyErrors[selectedId] ? "Không thể xác nhận lịch sử tra cứu."
    : sendingId === selectedId ? "Đang xử lý lượt tra cứu."
    : !latestHistory ? "Chưa có lượt tra cứu."
    : !latestResult ? "Chưa có kết quả sáu phần để xuất Word."
    : !sectionOrder.every((key) => Array.isArray(latestResult.sections?.[key])) ? "Kết quả chưa đủ sáu phần."
    : "";
  const draft = drafts[selectedId || "__unselected__"] ?? "";
  const filteredMatters = useMemo(() => matters.filter((item) => {
    const lower = search.toLowerCase();
    return (item.name.toLowerCase().includes(lower) || item.company.toLowerCase().includes(lower)) &&
      (taxFilter === "Tất cả" || item.tax === taxFilter);
  }), [matters, search, taxFilter]);

  function setDraft(value: string) {
    // Cho phép nhập nháp kể cả khi backend chưa tải được hồ sơ.
    // Nháp khi chưa chọn hồ sơ được tách riêng để không lẫn vào hồ sơ thật.
    const draftKey = selectedId || "__unselected__";
    setDrafts((current) => ({ ...current, [draftKey]: value }));
  }

  function updateCaseInput(patch: Partial<CaseInput>) {
    const id = selectedId;
    if (!id || sendingId === id) return;
    setCaseInputs((current) => ({
      ...current,
      [id]: { ...(current[id] ?? EMPTY_CASE_INPUT), ...patch },
    }));
  }

  function updateCaseFact(key: keyof CaseFacts, value: string) {
    const id = selectedId;
    if (!id || sendingId === id) return;
    setCaseInputs((current) => {
      const input = current[id] ?? EMPTY_CASE_INPUT;
      return { ...current, [id]: { ...input, facts: { ...input.facts, [key]: value } } };
    });
  }

  function resumeClarification() {
    if (!selectedId || !latestHistory || latestResult?.status !== "clarify" || sendingId !== null) return;
    const item = latestHistory;
    const scenario = item.clarification_scenario === "goods_rate" || item.clarification_scenario === "residency"
      ? item.clarification_scenario : "";
    const facts = item.case_facts ?? {};
    const inferredScenario = scenario || (Object.keys(facts).some((key) =>
      FACT_FIELDS.goods_rate.some((field) => field.key === key)) ? "goods_rate" :
      Object.keys(facts).some((key) => FACT_FIELDS.residency.some((field) => field.key === key)) ? "residency" : "");
    const input: CaseInput = { material: item.material_facts ?? "", scenario: inferredScenario, facts };
    if (!item.case_facts && inferredScenario) {
      setNotice("Lịch sử chưa trả đủ dữ kiện có cấu trúc. Kiểm tra và nhập lại các trường còn thiếu.");
    }
    const request: ResearchRequest = {
      matter_id: selectedId, question: item.question,
      ...(item.tax_type ? { tax_type: item.tax_type } : {}),
      ...(item.tax_period ? { tax_period: item.tax_period } : {}),
      ...(item.research_as_of ? { research_as_of: item.research_as_of } : {}),
      ...(input.material ? { material_facts: input.material } : {}),
      ...(input.scenario ? { clarification_scenario: input.scenario } : {}),
      case_facts: buildCaseFacts(input),
    };
    setCaseInputs((current) => ({ ...current, [selectedId]: input }));
    setClarifications((current) => ({ ...current, [selectedId]: {
      request, questions: latestResult.clarification_questions ?? [],
    } }));
  }

  function cancelClarification() {
    if (!selectedId || sendingId === selectedId) return;
    setClarifications((current) => ({ ...current, [selectedId]: undefined }));
    setCaseInputs((current) => ({ ...current, [selectedId]: EMPTY_CASE_INPUT }));
    setDrafts((current) => ({ ...current, [selectedId]: "" }));
    setSendErrors((current) => ({ ...current, [selectedId]: "" }));
  }

  async function createMatter() {
    if (creatingMatter) return;
    const title = window.prompt("Nhập tên hồ sơ:");
    if (!title?.trim()) return;
    const clientName = window.prompt("Nhập tên khách hàng:");
    if (!clientName?.trim()) return;

    try {
      setCreatingMatter(true);
      setMattersError("");
      const tax: TaxType = taxFilter === "VAT" || taxFilter === "CIT" || taxFilter === "PIT"
        ? taxFilter : "VAT";
      const created = await api.createMatter({
        title: title.trim(), client_name: clientName.trim(),
        tax_types: [tax], tax_period: year,
      });
      setMatters((current) => [fromApiMatter(created), ...current]);
      setSearch("");
      setTaxFilter("Tất cả");
      setSelectedId(created.id);
      setNotice("Đã tạo và lưu hồ sơ.");
    } catch (error) {
      setMattersError(getError(error));
    } finally {
      setCreatingMatter(false);
    }
  }

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedId || sendingId !== null || researchLock.current) return;
    const matterId = selectedId;
    const question = (pending?.request.question ?? draft).trim();
    if (!question) return;
    if (question.length > 2000) {
      setSendErrors((current) => ({ ...current, [matterId]: "Câu hỏi tối đa 2000 ký tự." }));
      return;
    }
    const tax: TaxType | undefined =
      taxFilter === "VAT" || taxFilter === "CIT" || taxFilter === "PIT"
        ? taxFilter : selectedMatter?.tax === "VAT" || selectedMatter?.tax === "CIT" || selectedMatter?.tax === "PIT"
          ? selectedMatter.tax : undefined;
    // Preserve the original question, matter, tax, period and research date on retries.
    const original = pending?.request ?? {
      matter_id: matterId, question, ...(tax ? { tax_type: tax } : {}), tax_period: year,
    };
    const request: ResearchRequest = {
      ...original,
      material_facts: caseInput.material.trim() || undefined,
      clarification_scenario: caseInput.scenario || undefined,
      case_facts: buildCaseFacts(caseInput),
    };
    researchLock.current = true;
    try {
      setSendingId(matterId);
      setSendErrors((current) => ({ ...current, [matterId]: "" }));
      const result: ResearchApiResponse = await api.research(request);
      const structured = result.research_result ?? result.history.research_result ?? null;
      // Keep submitted context in the current session even if an older API omits it.
      const item: HistoryItem = {
        ...result.history,
        material_facts: result.history.material_facts ?? request.material_facts ?? null,
        clarification_scenario: result.history.clarification_scenario ?? request.clarification_scenario ?? null,
        case_facts: result.history.case_facts ?? request.case_facts ?? {},
        research_result: structured,
      };
      setResearchResults((current) => ({ ...current, [item.id]: structured }));
      setHistories((current) => {
        const merged = new Map((current[matterId] ?? []).map((entry) => [entry.id, entry]));
        merged.set(item.id, item);
        return { ...current, [matterId]: Array.from(merged.values()).sort(byCreatedAt) };
      });
      setClarifications((current) => ({ ...current, [matterId]: structured?.status === "clarify"
        ? { request, questions: structured.clarification_questions ?? [] } : undefined }));
      setDrafts((current) => ({ ...current, [matterId]: "" }));
      if (structured?.status !== "clarify") {
        // A new question must not silently inherit facts from a completed turn.
        setCaseInputs((current) => ({ ...current, [matterId]: EMPTY_CASE_INPUT }));
      }
      if (selectedIdRef.current === matterId) {
        setSourceHits(result.sources);
        setSourceSearchDone(true);
        setSourceSearchError("");
        setSelectedCitation(result.sources[0] ?? item.citations[0] ?? null);
        setNotice(structured?.status === "clarify"
          ? "Cần bổ sung dữ kiện rồi gửi lại câu hỏi gốc."
          : "Đã lưu lượt tra cứu vào hồ sơ. Vui lòng kiểm tra kết quả và căn cứ pháp lý.");
      }
    } catch (error) {
      setSendErrors((current) => ({ ...current, [matterId]: getError(error) }));
    } finally {
      researchLock.current = false;
      setSendingId(null);
    }
  }

  async function searchLegalSources(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const query = sourceQuery.trim();
    if (!query || sourceSearchLoading) return;
    const matterId = selectedId;
    try {
      setSourceSearchLoading(true);
      setSourceSearchError("");
      const hits = await api.searchSources(query);
      if (selectedIdRef.current !== matterId) return;
      setSourceHits(hits);
      setSourceSearchDone(true);
      setSelectedCitation(hits[0] ?? null);
    } catch (error) {
      if (selectedIdRef.current === matterId) setSourceSearchError(getError(error));
    } finally {
      setSourceSearchLoading(false);
    }
  }

  function openCitation(citation: Citation) {
    setSelectedCitation(citation);
    setDrawerOpen(true);
  }

  async function copyCitation() {
    if (!sourceDetail) return;
    try {
      if (!navigator.clipboard) throw new Error("Clipboard unavailable");
      await navigator.clipboard.writeText(`${citationLabel(sourceDetail)}\n${sourceDetail.content}\n${sourceDetail.url ?? ""}`);
      setNotice("Đã sao chép nguyên văn nguồn luật.");
    } catch {
      setNotice("Không thể sao chép. Vui lòng sao chép thủ công.");
    }
  }

  async function exportReport() {
    if (!selectedMatter || !latestHistory || exportReason || exportLock.current) return;
    const matterId = selectedMatter.id;
    const historyId = latestHistory.id;
    exportLock.current = true;
    setExporting(true);
    setExportErrors((current) => ({ ...current, [matterId]: "" }));
    setNotice("");
    try {
      const blob = await api.exportWord(matterId, historyId);
      const url = URL.createObjectURL(blob);
      try {
        const link = document.createElement("a");
        link.href = url;
        link.download = `bao-cao-${historyId}.docx`;
        document.body.appendChild(link);
        link.click();
        link.remove();
      } finally {
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      }
      if (selectedIdRef.current === matterId) setNotice("Đã gửi file Word tới trình duyệt để tải xuống.");
    } catch (error) {
      setExportErrors((current) => ({ ...current, [matterId]: getError(error) }));
    } finally {
      exportLock.current = false;
      setExporting(false);
    }
  }

  async function exportJsonReport() {
    if (!selectedMatter || exportReason || exportLock.current || authUser === null || authUser.can_export_json !== true) return;
    const matterId = selectedMatter.id;
    exportLock.current = true; setExporting(true); setExportErrors((c) => ({ ...c, [matterId]: "" }));
    try {
      const blob = await api.exportMatterJson(matterId);
      const url = URL.createObjectURL(blob);
      try {
        const link = document.createElement("a"); link.href = url; link.download = `ho-so-${matterId}.json`;
        document.body.appendChild(link); link.click(); link.remove();
      } finally { window.setTimeout(() => URL.revokeObjectURL(url), 1000); }
      if (selectedIdRef.current === matterId) setNotice("Đã gửi file JSON của hồ sơ tới trình duyệt để tải xuống.");
    } catch (e) { setExportErrors((c) => ({ ...c, [matterId]: getError(e) })); }
    finally { exportLock.current = false; setExporting(false); }
  }

  if (!authChecked) return <main className="auth-screen"><div className="auth-card">Đang kiểm tra phiên đăng nhập...</div></main>;
  if (!authUser) return <LoginScreen onLogin={(user) => { setAuthUser(user); setActiveView("workspace"); }} />;

  if (activeView === "admin") return <AdminWorkspace currentUser={authUser} onOpenAudit={() => setActiveView("audit")} onOpenLibrary={() => { setDrawerOpen(true); setActiveView("workspace"); }} onBack={() => setActiveView("workspace")} />;
  if (activeView === "reviews") return <ReviewWorkspace user={authUser} onBack={() => setActiveView("workspace")} onOpenLibrary={() => { setDrawerOpen(true); setActiveView("workspace"); }} onLogout={async () => { await api.logout().catch(() => undefined); setAuthUser(null); setMatters([]); setSelectedId(""); setHistories({}); setDrafts({}); }} />;
  if (activeView === "audit") return <AuditWorkspace currentUser={authUser} onBack={() => setActiveView("workspace")} onOpenAdmin={() => setActiveView("admin")} onOpenLibrary={() => { setDrawerOpen(true); setActiveView("workspace"); }} onLogout={async () => { await api.logout().catch(() => undefined); setAuthUser(null); setMatters([]); setSelectedId(""); setHistories({}); setDrafts({}); }} />;

  return (
    <main className={`app-shell workspace-bounded${drawerOpen ? "" : " drawer-closed"}`}>
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">V</div>
          <div>
            <div className="brand-name">VN TAX COPILOT</div>
            <div className="brand-subtitle">Nghiên cứu pháp luật thuế</div>
          </div>
        </div>

        <div className="topbar-center">
          <span className="workspace-label">KHÔNG GIAN LÀM VIỆC</span>
          <span className="topbar-divider">/</span>
          <span className="topbar-current">Nghiên cứu thuế</span>
        </div>

        <div className="topbar-actions">
          <span className="system-status">
            <span className="status-dot" />
            Hệ thống hoạt động
          </span>
          {authUser.is_admin && <button className="top-nav-button" onClick={() => setActiveView("admin")}>Quản trị</button>}
          {authUser.can_review && <button className="top-nav-button" onClick={() => setActiveView("reviews")}>Chờ thẩm định</button>}
          {(authUser.is_admin || authUser.roles.includes("auditor")) && <button className="top-nav-button" onClick={() => setActiveView("audit")}>Kiểm toán</button>}
          <div className="avatar">{(authUser.user_id[0] ?? "U").toUpperCase()}</div>
          <div className="user-info">
            <strong>{authUser.user_id}</strong>
            <span><RoleLabel user={authUser} /></span>
          </div>
          <button className="outline-button small" onClick={async () => { try { await api.logout(); } finally { setAuthUser(null); setMatters([]); setSelectedId(""); } }}>Đăng xuất</button>
        </div>
      </header>

      <div className="workspace-grid">
        <aside className="sidebar">
          <div className="rv-ws-nav">
            <div className="rv-ws-brand">THTax</div>
            <button type="button" className="ws-nav-item active" aria-current="page">Tra cứu AI</button>
            <button type="button" className="ws-nav-item" onClick={() => setDrawerOpen(true)}>Kho pháp luật</button>
            {authUser.can_review && <button type="button" className="ws-nav-item" onClick={() => setActiveView("reviews")}>Chờ duyệt</button>}
            {authUser.is_admin && <button type="button" className="ws-nav-item" onClick={() => setActiveView("admin")}>Quản trị</button>}
          </div>
          <div className="sidebar-heading">
            <div>
              <span className="eyebrow">LÀM VIỆC</span>
              <h2>Hồ sơ vụ việc</h2>
            </div>
            <button
              className="icon-button create-button"
              onClick={createMatter}
              disabled={creatingMatter}
              title="Tạo hồ sơ mới"
            >
              +
            </button>
          </div>

          <button className="new-matter-button" onClick={createMatter}
              disabled={creatingMatter}>
            <span>＋</span> Tạo hồ sơ mới
          </button>

          <div className="search-box">
            <span>⌕</span>
            <input
              aria-label="Tìm hồ sơ hoặc khách hàng"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Tìm hồ sơ, khách hàng..."
            />
          </div>

          <div className="sidebar-section-title">
            DANH SÁCH HỒ SƠ
            <span>{filteredMatters.length}</span>
          </div>

          <div className="matter-list">
            {loadingMatters && <div className="empty-state" role="status">Đang tải danh sách hồ sơ...</div>}
            {mattersError && <div className="empty-state" role="alert" style={{ color: "#dc2626" }}>{mattersError}</div>}
            {!loadingMatters && !mattersError && filteredMatters.length === 0 && (
              <div className="empty-state">{search.trim() ? "Không tìm thấy hồ sơ phù hợp." : "Chưa có hồ sơ nào."}</div>
            )}
            {filteredMatters.map((matter) => (
              <button
                key={matter.id}
                className={`matter-card ${
                  selectedId === matter.id ? "selected" : ""
                }`}
                onClick={() => {
                  setSelectedId(matter.id);
                }}
              >
                <div className="matter-card-top">
                  <span className={`tax-tag ${matter.tax.toLowerCase()}`}>
                    {matter.tax}
                  </span>
                  <span className="matter-time">{matter.updated}</span>
                </div>
                <strong className="matter-name">{matter.name}</strong>
                <span className="matter-company">{matter.company}</span>
                <div className="matter-card-bottom">
                  <span className="matter-id">{matter.id}</span>
                  <span
                    className={`matter-status ${
                      matter.status === "Lưu trữ" ? "pending" : ""
                    }`}
                  >
                    {matter.status}
                  </span>
                </div>
              </button>
            ))}

          </div>

          <div className="sidebar-bottom">
            <button type="button" className="storage-card" onClick={() => { setDrawerOpen(true); window.setTimeout(() => document.getElementById("source-search")?.focus(), 0); }}>
              <div className="storage-icon">▤</div>
              <div>
                <strong>Kho dữ liệu pháp luật</strong>
                <span>Tra cứu văn bản và điều khoản</span>
              </div>
              <span className="arrow">→</span>
            </button>
            <div className="sidebar-footer">
              VN Tax Copilot <span>v1.0.0</span>
            </div>
          </div>
        </aside>

        <section className="chat-workspace">
          <div className="page-heading">
            <div>
              <div className="breadcrumb">
                Hồ sơ <span>/</span> {selectedMatter?.id ?? "Chưa chọn"}
              </div>
              <h1>{selectedMatter?.name ?? "Chưa chọn hồ sơ"}</h1>
              <p>
                {selectedMatter?.company ?? "Chọn một hồ sơ để bắt đầu"}
                <span className="heading-separator">·</span>
                Nghiên cứu và tư vấn pháp luật thuế
              </p>
            </div>
            <button
              className="outline-button"
              onClick={() => setDrawerOpen((value) => !value)}
            >
              {drawerOpen ? "Ẩn trích dẫn" : "Hiện trích dẫn"}
            </button>
          </div>

          <div className="filter-panel">
            <div className="filter-group">
              <label>SẮC THUẾ</label>
              <div className="filter-options">
                {["Tất cả", "VAT", "CIT", "PIT"].map((tax) => (
                  <button
                    key={tax}
                    className={taxFilter === tax ? "active" : ""}
                    onClick={() => setTaxFilter(tax)}
                  >
                    {tax}
                  </button>
                ))}
              </div>
            </div>
            <div className="filter-divider" />
            <div className="year-filter">
              <label htmlFor="tax-year">NĂM ÁP DỤNG</label>
              <select
                id="tax-year"
                value={year}
                onChange={(event) => setYear(event.target.value)}
              >
                <option value="2024">2024</option>
                <option value="2025">2025</option>
                <option value="2026">2026</option>
              </select>
            </div>
            <div className="filter-context">
              <span className="context-dot" />
              Đang lọc dữ liệu
            </div>
          </div>

          <div className="conversation-area" ref={conversationRef} tabIndex={0} aria-label="Lịch sử tra cứu">
            <div className="conversation-date">
              <span />
              LỊCH SỬ TRA CỨU TRONG HỒ SƠ
              <span />
            </div>

            <div className="ai-intro">
              <div className="ai-avatar">AI</div>
              <div className="message-content">
                <div className="message-author">
                  VN Tax Copilot <span>Tra cứu pháp lý</span>
                </div>
                <div className="message-bubble">
                  Nhập câu hỏi để tra cứu căn cứ pháp lý và lưu vào lịch sử hồ sơ.
                  Kết quả tra cứu cần được chuyên viên kiểm tra và đối chiếu căn cứ pháp lý.
                </div>
              </div>
            </div>

            {!selectedId && !loadingMatters && (
              <div className="empty-state">Hãy chọn hoặc tạo hồ sơ để bắt đầu.</div>
            )}
            {historyLoadingId === selectedId && selectedId && (
              <div className="empty-state" role="status">Đang tải lịch sử tra cứu...</div>
            )}
            {historyErrors[selectedId] && (
              <div className="empty-state" role="alert" style={{ color: "#dc2626" }}>
                Không thể tải lịch sử: {historyErrors[selectedId]}
              </div>
            )}
            {selectedId && historyLoadingId !== selectedId && !historyErrors[selectedId] && history.length === 0 && (
              <div className="empty-state">Hồ sơ này chưa có lượt tra cứu nào được lưu.</div>
            )}

            {history.map((item) => (
              <Fragment key={item.id}>
                <div className="message-row user-message">
                  <div className="message-content">
                    <div className="message-bubble">
                      {item.question}
                      {item.material_facts && <p className="submitted-facts"><strong>Tình tiết:</strong> {item.material_facts}</p>}
                      {item.case_facts && Object.entries(item.case_facts).filter(([, value]) => value).length > 0 && (
                        <dl className="submitted-facts">
                          {Object.entries(item.case_facts).filter(([, value]) => value).map(([key, value]) => (
                            <Fragment key={key}>
                              <dt>{Object.values(FACT_FIELDS).flat().find((field) => field.key === key)?.label ?? key}</dt>
                              <dd>{value}</dd>
                            </Fragment>
                          ))}
                        </dl>
                      )}
                    </div>
                  </div>
                </div>
                <div className="message-row ai-message">
                  <div className="ai-avatar small">AI</div>
                  <div className="message-content">
                    <div className="message-author">
                      VN Tax Copilot <span>{reviewLabel(item.review_status)}</span>
                    </div>
                    <div className="message-bubble">
                      {(() => {
                         const structured = (item as ResearchHistory).research_result ?? researchResults[item.id];
                         return structured ? (
                           <ResearchPanel result={structured} citations={item.citations} onOpenCitation={openCitation} />
                         ) : (item.answer?.trim() || "Chưa có câu trả lời AI cho lượt tra cứu này.");
                       })()}
                    </div>
                    {item.warnings.length > 0 && (
                      <div className="highlight-note" style={{ marginTop: 8 }} role="status">
                        <div className="note-heading">Lưu ý từ hệ thống</div>
                        {item.warnings.map((warning, index) => <p key={index}>{warning}</p>)}
                      </div>
                    )}
                    {item.citations.length > 0 && (
                      <div className="citation-preview">
                        <div className="citation-label"><span>▤</span> CĂN CỨ TỪ HỆ THỐNG · CHƯA THẨM ĐỊNH</div>
                        {item.citations.map((citation, index) => (
                          <button
                            key={`${item.id}-${citation.source_id}-${index}`}
                            className="citation-link"
                            onClick={() => openCitation(citation)}
                          >
                            {citationLabel(citation)} <span>↗</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </Fragment>
            ))}
            {sendingId === selectedId && (
              <div className="empty-state" role="status">Đang tra cứu và lưu lịch sử...</div>
            )}
            {sendErrors[selectedId] && (
              <div className="empty-state" role="alert" style={{ color: "#dc2626" }}>
                Không gửi được câu hỏi: {sendErrors[selectedId]}
              </div>
            )}
          </div>

          <div className="chat-bottom">
            <div className="suggestion-row" hidden={!!pending}>
              <button
                disabled={!!pending || sendingId === selectedId}
                onClick={() =>
                  setDraft("Điều kiện khấu trừ thuế GTGT đầu vào là gì?")
                }
              >
                Điều kiện khấu trừ thuế GTGT?
              </button>
              <button
                disabled={!!pending || sendingId === selectedId}
                onClick={() =>
                  setDraft("Các quy định thuế mới áp dụng năm 2026?")
                }
              >
                Quy định thuế mới 2026?
              </button>
            </div>

            {!pending && latestResult?.status === "clarify" && (
              <button type="button" className="outline-button" onClick={resumeClarification}
                disabled={sendingId !== null || historyLoadingId === selectedId}>
                Tiếp tục bổ sung lượt tra cứu gần nhất
              </button>
            )}
            {authUser.can_write ? <form className="chat-input-area" onSubmit={sendMessage}>
              <details key={`${selectedId}:${!!pending}`} className="case-facts-panel" open={!!pending || undefined}>
                <summary>{pending ? "Bổ sung dữ kiện theo yêu cầu" : "Nhập tình tiết và dữ kiện vụ việc"}</summary>
                {pending && (
                  <div className="clarify-context" role="status">
                    <strong>Cần bổ sung thông tin</strong>
                    <p>Câu hỏi gốc: {pending.request.question}</p>
                    <p>Sắc thuế: {pending.request.tax_type ?? "Tự động"} · Năm: {pending.request.tax_period ?? "Không xác định"}</p>
                    <ol>{pending.questions.map((question, index) => <li key={index}>{question}</li>)}</ol>
                    <p>Giữ lại tình tiết đã nhập, thêm thông tin còn thiếu rồi gửi lại. Nếu câu hỏi thuộc thuế suất hàng hóa hoặc cư trú, chọn đúng nhóm dữ kiện bên dưới.</p>
                    <button type="button" className="outline-button" onClick={cancelClarification}
                      disabled={sendingId === selectedId}>Soạn câu hỏi mới</button>
                  </div>
                )}
                <label htmlFor="material-facts">Tình tiết vụ việc</label>
                <textarea id="material-facts" rows={3} value={caseInput.material}
                  disabled={!selectedId || sendingId === selectedId}
                  onChange={(event) => updateCaseInput({ material: event.target.value })}
                  placeholder="Mô tả tình huống thực tế; bổ sung thông tin còn thiếu tại đây." />
                <label htmlFor="clarification-scenario">Nhóm dữ kiện</label>
                <select id="clarification-scenario" value={caseInput.scenario}
                  disabled={!selectedId || sendingId === selectedId}
                  onChange={(event) => updateCaseInput({ scenario: event.target.value as CaseInput["scenario"] })}>
                  <option value="">Tự động / tình huống khác</option>
                  <option value="goods_rate">Thuế suất hàng hóa</option>
                  <option value="residency">Tình trạng cư trú</option>
                </select>
                {caseInput.scenario && FACT_FIELDS[caseInput.scenario].map(({ key, label, placeholder }) => (
                  <div className="case-field" key={key}>
                    <label htmlFor={`case-${key}`}>{label}</label>
                    <input id={`case-${key}`} value={caseInput.facts[key] ?? ""}
                      maxLength={2000} placeholder={placeholder}
                      disabled={!selectedId || sendingId === selectedId}
                      onChange={(event) => updateCaseFact(key, event.target.value)} />
                  </div>
                ))}
              </details>
              <textarea
                aria-label="Nhập câu hỏi về thuế"
                value={pending?.request.question ?? draft}
                readOnly={!!pending || sendingId === selectedId}
                maxLength={2000}
                onChange={(event) => setDraft(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                    event.preventDefault();
                    event.currentTarget.form?.requestSubmit();
                  }
                }}
                placeholder="Nhập câu hỏi về thuế hoặc yêu cầu tra cứu văn bản pháp luật..."
                rows={2}
              />
              <div className="input-toolbar">
                <span>AI có thể đưa ra thông tin chưa chính xác. Hãy kiểm tra căn cứ pháp lý.</span>
                <button type="submit" disabled={!(pending?.request.question ?? draft).trim() || !selectedId || sendingId !== null || (pending?.request.question ?? draft).trim().length > 2000}>
                  {sendingId === selectedId ? "Đang tra cứu..." : pending ? "Gửi lại câu hỏi bổ sung" : "Gửi câu hỏi"} <span>↑</span>
                </button>
              </div>
            </form> : <div className="read-only-notice">Tài khoản của bạn chỉ có quyền xem. Liên hệ quản trị viên nếu cần quyền nghiên cứu.</div>}
          </div>
        </section>

        {drawerOpen && (
          <aside className="legal-panel">
            <div className="legal-header" id="legal-header">
              <div>
                <span className="eyebrow">THAM CHIẾU PHÁP LÝ</span>
                <h2>Trích dẫn pháp lý</h2>
              </div>
              <button
                className="icon-button close-button"
                onClick={() => setDrawerOpen(false)}
                title="Đóng bảng trích dẫn"
              >×</button>
            </div>

            <div className="legal-toolbar">
              <span className="verified-tag">NGUỒN HỆ THỐNG · CHƯA THẨM ĐỊNH</span>
              <button className="copy-button" onClick={copyCitation} disabled={!sourceDetail}>
                Sao chép
              </button>
            </div>

            <form onSubmit={searchLegalSources} style={{ padding: "12px 18px" }}>
              <label htmlFor="source-search" className="source-heading">TÌM VĂN BẢN PHÁP LUẬT</label>
              <div className="search-box" style={{ display: "flex", gap: 6, marginTop: 8 }}>
                <input
                  id="source-search"
                  aria-label="Tìm nguồn luật"
                  placeholder="Nhập từ khóa hoặc điều luật..."
                  value={sourceQuery}
                  onChange={(event) => setSourceQuery(event.target.value)}
                  maxLength={500}
                  style={{ minWidth: 0, flex: 1 }}
                />
                <button type="submit" disabled={sourceSearchLoading || !sourceQuery.trim()}>
                  {sourceSearchLoading ? "Đang tìm" : "Tìm"}
                </button>
              </div>
            </form>

            {sourceSearchError && (
              <div className="empty-state" role="alert" style={{ color: "#dc2626" }}>
                {sourceSearchError}
              </div>
            )}
            {sourceSearchDone && !sourceSearchLoading && sourceHits.length === 0 && (
              <div className="empty-state">Không tìm thấy nguồn luật phù hợp trong cơ sở dữ liệu.</div>
            )}
            {sourceHits.length > 0 && (
              <div style={{ padding: "0 18px 10px" }}>
                <div className="source-heading">NGUỒN TÌM ĐƯỢC ({sourceHits.length})</div>
                {sourceHits.map((hit) => (
                  <div className="citation-preview" key={hit.source_id}>
                    <button className="citation-link" onClick={() => openCitation(hit)}>
                      {hit.citation_path || citationLabel(hit)} ↗
                    </button>
                    {hit.snippet && <p style={{ fontSize: 12, margin: "6px 0" }}>{hit.snippet}</p>}
                  </div>
                ))}
              </div>
            )}

            {!selectedCitation && !sourceLoading && (
              <div className="legal-content">
                <h3>Chưa chọn nguồn luật</h3>
                <p>Gửi câu hỏi hoặc tìm nguồn luật ở phía trên để xem điều khoản.</p>
                <div className="highlight-note">
                  <div className="note-heading"><span>i</span> Lưu ý pháp lý</div>
                  Không sử dụng nội dung minh họa làm căn cứ pháp luật. Mọi kết quả tra cứu cần được chuyên viên đối chiếu trước khi sử dụng.
                </div>
              </div>
            )}
            {sourceLoading && (
              <div className="empty-state" role="status">Đang tải nguyên văn điều luật...</div>
            )}
            {sourceError && (
              <div className="empty-state" role="alert" style={{ color: "#dc2626" }}>
                Không tải được nguồn luật: {sourceError}
              </div>
            )}
            {sourceDetail && (
              <>
                <div className="law-card">
                  <div className="law-icon">§</div>
                  <div>
                    <span className="law-type">{sourceDetail.doc_type || "VĂN BẢN PHÁP LUẬT"}</span>
                    <h3>{sourceDetail.title || sourceDetail.article_title || "Nguồn luật"}</h3>
                    <p>Số {sourceDetail.legal_identifier || "Chưa có số hiệu"}</p>
                  </div>
                </div>
                <div className="legal-content">
                  <div className="article-meta">
                    <span>ĐIỀU KHOẢN TỪ CƠ SỞ DỮ LIỆU</span>
                    <span className="article-number">{sourceDetail.dieu ? `Điều ${sourceDetail.dieu}` : "Nguồn luật"}</span>
                  </div>
                  <h3>{sourceDetail.article_title || citationLabel(sourceDetail)}</h3>
                  <p style={{ whiteSpace: "pre-wrap" }}>{sourceDetail.content}</p>
                  <div className="highlight-note">
                    <div className="note-heading"><span>i</span> Lưu ý pháp lý</div>
                    Nguồn do hệ thống trả về, chưa đồng nghĩa đã được chuyên viên thẩm định hoặc xác nhận hiệu lực.
                  </div>
                </div>
                <div className="source-details">
                  <div className="source-heading">THÔNG TIN NGUỒN</div>
                  <div className="source-row"><span>Loại văn bản</span><strong>{sourceDetail.doc_type}</strong></div>
                  <div className="source-row"><span>Số hiệu</span><strong>{sourceDetail.legal_identifier ?? "—"}</strong></div>
                  <div className="source-row"><span>Phiên bản</span><strong>{sourceDetail.version}</strong></div>
                   <div className="source-row"><span>Trang nguồn</span><strong>{("source_page" in sourceDetail ? String(sourceDetail.source_page ?? "Chưa xác định") : "Chưa xác định")}</strong></div>
                  <div className="source-row"><span>Hiệu lực từ</span><strong>{sourceDetail.effective_date?.slice(0, 10) ?? "Chưa rõ"}</strong></div>
                  <div className="source-row"><span>Hiệu lực đến</span><strong>{sourceDetail.expiry_date?.slice(0, 10) ?? "Chưa rõ"}</strong></div>
                  <div className="source-row"><span>Sắc thuế hồ sơ</span><strong>{selectedMatter?.tax ?? "—"}</strong></div>
                  {sourceDetail.url && (
                    <div className="source-row">
                      <span>Văn bản gốc</span>
                      <a href={sourceDetail.url} target="_blank" rel="noopener noreferrer">Mở nguồn ↗</a>
                    </div>
                  )}
                </div>
              </>
            )}
            <div className="legal-footer">
              <span>VN Tax Copilot · Nghiên cứu pháp lý</span>
              <span>↗</span>
            </div>
          </aside>
        )}
      </div>

      <footer className="review-bar">
        <div className="review-info">
          <span className="review-indicator" />
          <div>
            <strong>Thẩm định kết quả</strong>
            <span>{reviewLabel(latestHistory?.review_status)}. Cần đối chiếu nguồn pháp luật trước khi sử dụng.</span>
          </div>
        </div>
        {notice && <span className="notice-message" role="status">{notice}</span>}
        {exportErrors[selectedId] ? (
          <span className="notice-message" role="alert">{exportErrors[selectedId]}</span>
        ) : exportReason && (
          <span className="notice-message" role="status">{exportReason}</span>
        )}
        {editingRevision && <div className="revision-editor">
          <p className="revision-editor-title">Chỉnh sửa nội dung 6 phần</p>
          <p className="revision-editor-hint">Mỗi đoạn cách nhau bằng một dòng trống. Liên kết trích dẫn của đoạn giữ nguyên theo thứ tự đoạn.</p>
          {sectionOrder.map((key) => (
            <div className="revision-field" key={key}>
              <label htmlFor={`revision-${key}`}>{sectionTitles[key]}</label>
              <textarea
                id={`revision-${key}`}
                rows={4}
                value={revisionDraft[key]}
                disabled={revisionSaving || reviewBusy}
                onChange={(event) => setRevisionDraft((current) => ({ ...current, [key]: event.target.value }))}
              />
            </div>
          ))}
          <div className="revision-editor-actions">
            <button type="button" className="outline-button" disabled={revisionSaving || reviewBusy}
              onClick={(event) => { event.preventDefault(); event.stopPropagation();
                if (revisionSaving || reviewBusy) return;
                setEditingRevision(false); setRevisionDraft(EMPTY_SECTION_DRAFT); }}>Hủy</button>
            <button className="primary-button" disabled={revisionSaving || reviewBusy || !selectedId || !latestHistory} onClick={async () => {
              if (revisionSaving || reviewBusy || reviewLock.current) return;
              if (!selectedId || !latestHistory) return;
              const sections = sectionsFromDraft(revisionDraft, latestResult?.sections);
              if (sectionOrder.every((key) => (sections[key]?.length ?? 0) === 0)) {
                setNotice("Cần nhập nội dung cho ít nhất một trong sáu phần."); return;
              }
              const note = window.prompt("Nhập lý do chỉnh sửa (bắt buộc):");
              if (!note?.trim()) return;
              setRevisionSaving(true); setReviewBusy(true); reviewLock.current = true;
              try {
                const updated = await api.reviseHistory(selectedId, latestHistory.id, sections, note.trim());
                setHistories(old => ({ ...old, [selectedId]: (old[selectedId] ?? []).map(h => h.id === latestHistory.id ? { ...h, review_status: "superseded" } : h).concat(updated).sort(byCreatedAt) }));
                setEditingRevision(false); setRevisionDraft(EMPTY_SECTION_DRAFT); setNotice("Đã tạo phiên bản chỉnh sửa mới. Bản mới cần gửi thẩm định lại.");
              } catch (e) { setNotice(getError(e)); }
              finally { setRevisionSaving(false); setReviewBusy(false); reviewLock.current = false; }
            }}>Lưu phiên bản mới</button>
          </div>
        </div>}
        <div className="review-actions">
          {authUser.can_write && (latestHistory?.review_status === "draft" || latestHistory?.review_status === "rejected" || latestHistory?.review_status === "approved") && latestResult?.status === "draft" && <button type="button" className="outline-button" disabled={reviewBusy || revisionSaving} onClick={() => { if (reviewBusy || revisionSaving) return; setRevisionDraft(draftFromSections(latestResult.sections)); setEditingRevision(true); }}>Chỉnh sửa bản nháp</button>}
          {authUser.can_write && latestHistory?.review_status === "draft" && latestResult?.status === "draft" && <button type="button" className="outline-button" disabled={reviewBusy || revisionSaving} title={reviewBusy ? "Đang xử lý yêu cầu khác" : "Gửi bản nháp để thẩm định"} onClick={async () => {
            if (!selectedId || !latestHistory || reviewLock.current || reviewBusy || revisionSaving) return;
            if (editingRevision) { setNotice("Đang mở khung chỉnh sửa. Hãy lưu hoặc bấm Hủy trước khi gửi thẩm định."); return; }
            if (!window.confirm("Gửi bản nháp này để thẩm định?")) return;
            reviewLock.current = true; setReviewBusy(true);
            try { const updated = await api.submitHistory(selectedId, latestHistory.id); setHistories(old => ({ ...old, [selectedId]: (old[selectedId] ?? []).map(h => h.id === updated.id ? updated : h) })); setEditingRevision(false); setRevisionDraft(EMPTY_SECTION_DRAFT); setNotice("Đã gửi bản nháp để thẩm định."); }
            catch (e) { setNotice(getError(e)); }
            finally { reviewLock.current = false; setReviewBusy(false); }
          }}>Gửi thẩm định</button>}
          {authUser.can_write && latestHistory?.review_status === "under_review" && latestHistory.submitted_by === authUser.user_id && <button type="button" className="outline-button" disabled={reviewBusy || revisionSaving} onClick={async () => {
            if (!selectedId || !latestHistory || reviewLock.current || reviewBusy || revisionSaving) return;
            if (!window.confirm("Thu hồi bản gửi thẩm định này?")) return;
            reviewLock.current = true; setReviewBusy(true);
            try { const updated = await api.withdrawHistory(selectedId, latestHistory.id); setHistories(old => ({ ...old, [selectedId]: (old[selectedId] ?? []).map(h => h.id === updated.id ? updated : h) })); setNotice("Đã thu hồi bản gửi thẩm định."); }
            catch (e) { setNotice(getError(e)); }
            finally { reviewLock.current = false; setReviewBusy(false); }
          }}>Thu hồi bản gửi</button>}
          {authUser.can_export_json === true && (
            <button type="button" className="export-button" onClick={exportJsonReport}
              disabled={exporting || !!exportReason}
              title={exportReason || "Tải toàn bộ hồ sơ dạng JSON"}>
              {exporting ? "Đang tải JSON..." : "↓ Tải hồ sơ (JSON)"}
            </button>
          )}
          <button className="export-button" onClick={exportReport}
            disabled={exporting || !!exportReason || !authUser.can_export}
           title={!authUser.can_export ? "Vai trò hiện tại không được xuất báo cáo" : exportReason || (latestHistory?.review_status === "approved" ? "Tải báo cáo Word của lượt tra cứu mới nhất" : "Tải Word nội bộ — bản chưa được phê duyệt, không gửi khách hàng")}>
            {exporting ? "Đang tải Word..." : latestHistory?.review_status === "approved"
              ? "↓ Tải báo cáo chính thức"
              : latestHistory?.review_status === "rejected"
                ? "↓ Tải bản ĐÃ BỊ TỪ CHỐI (nội bộ)"
                : "↓ Tải bản DỰ THẢO (nội bộ)"}
          </button>
          {latestHistory && latestHistory.review_status !== "approved" && (
            <span className="export-warning" role="status">
              {latestHistory.review_status === "rejected"
                ? "Bản này đã bị chuyên gia từ chối — chỉ dùng nội bộ, không gửi khách hàng."
                : "Bản chưa được phê duyệt — chỉ dùng nội bộ, không gửi khách hàng."}
            </span>
          )}
        </div>
      </footer>
    </main>
  );
}
