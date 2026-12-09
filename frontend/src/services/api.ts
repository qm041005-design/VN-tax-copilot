const API_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  "http://localhost:8000/api/v1";

const TOKEN = process.env.NEXT_PUBLIC_DEV_API_TOKEN;

export type TaxType = "VAT" | "CIT" | "PIT";


export type ClarificationScenario = "goods_rate" | "residency";
export type CaseFacts = Partial<Record<
  "goods_description" | "transaction_type" | "transaction_date" |
  "presence_period" | "accommodation" | "foreign_residency", string
>>;

export interface ResearchRequest {
  matter_id: string;
  question: string;
  tax_type?: TaxType;
  tax_period?: string;
  research_as_of?: string;
  material_facts?: string;
  clarification_scenario?: ClarificationScenario;
  case_facts?: CaseFacts;
}

export type ResearchStatus = "draft" | "clarify" | "abstain";

export interface ResearchResult {
  status: ResearchStatus;
  sections: Record<
    string,
    {
      text: string;
      citation_ids: string[];
    }[]
  >;
  clarification_questions: string[];
  warnings: string[];
}
export interface Matter {
  id: string;
  tenant_id: string;
  title: string;
  client_name: string;
  description: string | null;
  tax_types: TaxType[];
  tax_period: string | null;
  status: "active" | "archived";
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface MatterList {
  items: Matter[];
  total: number;
  limit: number;
  offset: number;
}

export interface MatterCreate {
  title: string;
  client_name: string;
  description?: string | null;
  tax_types?: TaxType[];
  tax_period?: string | null;
}

export interface Citation {
  source_id: string;
  title: string | null;
  legal_identifier: string | null;
  dieu: string | null;
  khoan: string | null;
  diem: string | null;
  url: string | null;
}

export interface HistoryItem {
  id: string;
  matter_id: string;
  actor: string;
  question: string;
  tax_type: TaxType | null;
  tax_period: string | null;
  research_as_of: string | null;
  material_facts: string | null;
  // Optional: older history responses may not include structured facts.
  clarification_scenario?: ClarificationScenario | null;
  case_facts?: CaseFacts | null;
  answer: string | null;
  citations: Citation[];
  warnings: string[];
  review_status: string;
  research_result?: ResearchResult | null;
  answer_version: number;
  created_at: string;
}

export interface SourceHit extends Citation {
  citation_path: string;
  doc_type: string;
  hierarchy_level: number;
  effective_date: string | null;
  expiry_date: string | null;
  source_page?: number | null;
  version?: string | null;
  snippet: string;
}

export interface SourceDetail extends SourceHit {
  content: string;
  article_title: string | null;
  issuer: string | null;
  version: string;
  source_page: number | null;
}

export interface ResearchResponse {
  history: HistoryItem;
  sources: SourceHit[];
  research_result?: ResearchResult | null;
}

const DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document";

async function request(path: string, options: RequestInit = {}): Promise<Response> {
  if (!TOKEN) throw new Error("Chưa cấu hình token API thử nghiệm.");
  const headers = new Headers(options.headers);
  headers.set("Authorization", `Bearer ${TOKEN}`);
  if (options.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...options, headers, cache: "no-store" });
  } catch {
    throw new Error("Không thể kết nối máy chủ. Kiểm tra backend và thử lại.");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = body?.detail;
    const messages: Record<number, string> = {
      401: "Token API không hợp lệ.", 403: "Bạn không có quyền thực hiện thao tác này.",
      404: "Không tìm thấy dữ liệu hoặc API chưa được tích hợp.",
      409: "Chưa đủ điều kiện xuất báo cáo.", 422: "Dữ liệu không hợp lệ hoặc chưa đầy đủ.",
    };
    const fallback = messages[response.status] ?? (response.status >= 500 ? "Máy chủ gặp lỗi. Vui lòng thử lại." : "Yêu cầu API thất bại.");
    const extra = typeof detail === "string" ? detail : Array.isArray(detail) ? detail.map((e) => e.msg).filter(Boolean).join("; ") : "";
    throw new Error(`${fallback} (HTTP ${response.status})${extra ? `: ${extra}` : ""}`);
  }
  return response;
}

async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  return (await request(path, options)).json() as Promise<T>;
}

export const api = {
  exportWord: async (matterId: string, historyId: string): Promise<Blob> => {
    const response = await request(
      `/matters/${encodeURIComponent(matterId)}/history/${encodeURIComponent(historyId)}/export`,
      { method: "GET", headers: { Accept: DOCX_TYPE } }
    );
    if (response.headers.get("Content-Type")?.split(";")[0].trim().toLowerCase() !== DOCX_TYPE) {
      throw new Error("Backend không trả về đúng định dạng Word (.docx).");
    }
    const blob = await response.blob();
    const signature = new Uint8Array(await blob.slice(0, 4).arrayBuffer());
    if (signature.join(",") !== "80,75,3,4") throw new Error("File Word trả về không hợp lệ.");
    return blob;
  },

  getMatters: (q = "") =>
    apiRequest<MatterList>(
      `/matters?${new URLSearchParams({
        status: "active",
        q,
        limit: "100",
        offset: "0",
      })}`
    ),

  createMatter: (data: MatterCreate) =>
    apiRequest<Matter>("/matters", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  getMatter: (id: string) =>
    apiRequest<Matter>(`/matters/${encodeURIComponent(id)}`),

  getHistory: (id: string) =>
    apiRequest<HistoryItem[]>(
      `/matters/${encodeURIComponent(id)}/history`
    ),

  research: (data: ResearchRequest) =>
    apiRequest<ResearchResponse>("/research", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  searchSources: (query: string) =>
    apiRequest<SourceHit[]>(
      `/sources/search?${new URLSearchParams({ q: query })}`
    ),

  getSource: (id: string) =>
    apiRequest<SourceDetail>(
      `/sources/${encodeURIComponent(id)}`
    ),
};
