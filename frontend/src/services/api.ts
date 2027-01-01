const API_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:18052/api/v1";

const TOKEN_KEY = "thtax52_session";

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.sessionStorage.getItem(TOKEN_KEY);
}
export function setAccessToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) window.sessionStorage.setItem(TOKEN_KEY, token);
  else window.sessionStorage.removeItem(TOKEN_KEY);
}

export type Role = "researcher" | "reviewer" | "admin" | "auditor";
export interface AuthUser {
  user_id: string;
  tenant_id: string;
  role: Role;
  roles: Role[];
  can_write: boolean;
  can_review: boolean;
  is_admin: boolean;
}
export interface AdminUser {
  user_id: string;
  tenant_id: string;
  display_name: string;
  roles: Role[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}
export interface AuditEntry {
  id: string;
  actor: string;
  action: string;
  resource_type: string;
  resource_id: string;
  detail: Record<string, unknown>;
  created_at: string;
  hash?: string | null;
}
export interface ReviewQueueItem {
  id: string;
  matter_id: string;
  matter_title: string;
  client_name: string;
  question: string;
  actor: string;
  submitted_by: string | null;
  submitted_at: string | null;
  answer_version: number;
}

export type TaxType = "VAT" | "CIT" | "PIT";

export type ClarificationScenario = "goods_rate" | "residency";
export type CaseFacts = Partial<
  Record<
    | "goods_description"
    | "transaction_type"
    | "transaction_date"
    | "presence_period"
    | "accommodation"
    | "foreign_residency",
    string
  >
>;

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
  provenance?: { model?: string; source_snapshot?: string[] };
  review_status: string;
  submitted_by?: string | null;
  submitted_at?: string | null;
  reviewed_by?: string | null;
  reviewed_at?: string | null;
  review_note?: string | null;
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

const DOCX_TYPE =
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document";

async function request(
  path: string,
  options: RequestInit = {},
): Promise<Response> {
  const token = getAccessToken();
  if (!token)
    throw new Error("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.");
  const headers = new Headers(options.headers);
  headers.set("Authorization", `Bearer ${token}`);
  if (
    options.body &&
    !(options.body instanceof FormData) &&
    !headers.has("Content-Type")
  )
    headers.set("Content-Type", "application/json");
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      ...options,
      headers,
      cache: "no-store",
    });
  } catch {
    throw new Error("Không thể kết nối máy chủ. Kiểm tra backend và thử lại.");
  }
  if (response.status === 401) {
    setAccessToken(null);
    if (typeof window !== "undefined")
      window.dispatchEvent(new Event("vntax:unauthorized"));
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = body?.detail;
    const messages: Record<number, string> = {
      401: "Token API không hợp lệ.",
      403: "Bạn không có quyền thực hiện thao tác này.",
      404: "Không tìm thấy dữ liệu hoặc API chưa được tích hợp.",
      409: "Chưa đủ điều kiện xuất báo cáo.",
      422: "Dữ liệu không hợp lệ hoặc chưa đầy đủ.",
    };
    const fallback =
      messages[response.status] ??
      (response.status >= 500
        ? "Máy chủ gặp lỗi. Vui lòng thử lại."
        : "Yêu cầu API thất bại.");
    const extra =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail
              .map((e) => e.msg)
              .filter(Boolean)
              .join("; ")
          : "";
    throw new Error(
      `${fallback} (HTTP ${response.status})${extra ? `: ${extra}` : ""}`,
    );
  }
  return response;
}

async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  return (await request(path, options)).json() as Promise<T>;
}

export interface ClientDocument {
  id: string;
  filename: string;
  size: number;
  uploaded_by: string;
}
export const api = {
  documents: (id: string) =>
    apiRequest<ClientDocument[]>("/matters/" + id + "/documents"),
  documentSearch: (id: string, q: string) =>
    apiRequest<{ document_id: string; text: string }[]>(
      "/matters/" + id + "/documents/search?q=" + encodeURIComponent(q),
    ),
  uploadDocument: (id: string, file: File) => {
    const body = new FormData();
    body.append("file", file);
    return apiRequest<ClientDocument>("/matters/" + id + "/documents", {
      method: "POST",
      body,
    });
  },
  downloadDocument: async (id: string, key: string) =>
    (await request("/matters/" + id + "/documents/" + key)).blob(),
  removeDocument: (id: string, key: string) =>
    request("/matters/" + id + "/documents/" + key, { method: "DELETE" }),
  login: async (username: string, password: string) => {
    const response = await fetch(`${API_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
      cache: "no-store",
    });
    const body = await response.json().catch(() => null);
    if (!response.ok)
      throw new Error(
        body?.detail ?? `Đăng nhập thất bại (HTTP ${response.status}).`,
      );
    setAccessToken(body.access_token);
    return body as {
      access_token: string;
      token_type: string;
      expires_at: string;
      user: AuthUser;
    };
  },
  logout: async () => {
    try {
      await request("/auth/logout", { method: "POST" });
    } finally {
      setAccessToken(null);
    }
  },
  me: () => apiRequest<AuthUser>("/me"),
  listUsers: () => apiRequest<AdminUser[]>("/admin/users"),
  createUser: (data: {
    user_id: string;
    display_name: string;
    roles: Role[];
    password: string;
  }) =>
    apiRequest<AdminUser>("/admin/users", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateUser: (
    userId: string,
    data: Partial<{
      display_name: string;
      roles: Role[];
      is_active: boolean;
      password: string;
    }>,
  ) =>
    apiRequest<AdminUser>(`/admin/users/${encodeURIComponent(userId)}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  pendingReviews: () =>
    apiRequest<ReviewQueueItem[]>("/reviews/pending?limit=100&offset=0"),
  submitHistory: (matterId: string, historyId: string) =>
    apiRequest<HistoryItem>(
      `/matters/${encodeURIComponent(matterId)}/history/${encodeURIComponent(historyId)}/submit`,
      { method: "POST" },
    ),
  withdrawHistory: (matterId: string, historyId: string) =>
    apiRequest<HistoryItem>(
      `/matters/${encodeURIComponent(matterId)}/history/${encodeURIComponent(historyId)}/withdraw`,
      { method: "POST" },
    ),
  reviewHistory: (
    matterId: string,
    historyId: string,
    decision: "approved" | "rejected",
    note?: string,
  ) =>
    apiRequest<HistoryItem>(
      `/matters/${encodeURIComponent(matterId)}/history/${encodeURIComponent(historyId)}/review`,
      {
        method: "POST",
        body: JSON.stringify({ decision, note }),
      },
    ),
  reviseHistory: (
    matterId: string,
    historyId: string,
    sections: Record<string, { text: string; citation_ids?: string[] }[]>,
    note: string,
  ) =>
    apiRequest<HistoryItem>(
      `/matters/${encodeURIComponent(matterId)}/history/${encodeURIComponent(historyId)}/revisions`,
      {
        method: "POST",
        body: JSON.stringify({ sections, note }),
      },
    ),
  listAudit: (
    params: { matter_id?: string; action?: string; actor?: string } = {},
  ) => {
    const query = new URLSearchParams({ limit: "100", offset: "0" });
    if (params.matter_id) query.set("matter_id", params.matter_id);
    if (params.action) query.set("action", params.action);
    if (params.actor) query.set("actor", params.actor);
    return apiRequest<AuditEntry[]>(`/audit?${query}`);
  },
  verifyAudit: () =>
    apiRequest<{
      ok: boolean;
      checked: number;
      broken_at: string | null;
      reason: string | null;
    }>("/audit/verify"),
  listMatterAccess: (matterId: string) =>
    apiRequest<
      {
        matter_id: string;
        user_id: string;
        granted_by: string;
        can_export: boolean;
        can_export_json: boolean;
        created_at: string;
      }[]
    >(`/admin/matters/${encodeURIComponent(matterId)}/access`),
  grantMatterAccess: (
    matterId: string,
    userId: string,
    flags?: { can_export: boolean; can_export_json: boolean },
  ) =>
    apiRequest(
      `/admin/matters/${encodeURIComponent(matterId)}/access/${encodeURIComponent(userId)}`,
      { method: "PUT", body: JSON.stringify(flags) },
    ),
  revokeMatterAccess: (matterId: string, userId: string) =>
    request(
      `/admin/matters/${encodeURIComponent(matterId)}/access/${encodeURIComponent(userId)}`,
      { method: "DELETE" },
    ),

  exportPDF: async (m: string, h: string) => {
    const r = await request(
      "/matters/" +
        encodeURIComponent(m) +
        "/history/" +
        encodeURIComponent(h) +
        "/export?format=pdf",
    );
    if (!r.headers.get("Content-Type")?.startsWith("application/pdf"))
      throw Error("Không nhận được PDF");
    return r.blob();
  },
  exportWord: async (matterId: string, historyId: string): Promise<Blob> => {
    const response = await request(
      `/matters/${encodeURIComponent(matterId)}/history/${encodeURIComponent(historyId)}/export`,
      { method: "GET", headers: { Accept: DOCX_TYPE } },
    );
    if (
      response.headers
        .get("Content-Type")
        ?.split(";")[0]
        .trim()
        .toLowerCase() !== DOCX_TYPE
    ) {
      throw new Error("Backend không trả về đúng định dạng Word (.docx).");
    }
    const blob = await response.blob();
    const signature = new Uint8Array(await blob.slice(0, 4).arrayBuffer());
    if (signature.join(",") !== "80,75,3,4")
      throw new Error("File Word trả về không hợp lệ.");
    return blob;
  },

  getMatters: (q = "") =>
    apiRequest<MatterList>(
      `/matters?${new URLSearchParams({
        status: "active",
        q,
        limit: "100",
        offset: "0",
      })}`,
    ),

  createMatter: (data: MatterCreate) =>
    apiRequest<Matter>("/matters", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  getMatter: (id: string) =>
    apiRequest<Matter>(`/matters/${encodeURIComponent(id)}`),

  getHistory: (id: string, limit = 100) =>
    apiRequest<HistoryItem[]>(
      `/matters/${encodeURIComponent(id)}/history?limit=${limit}`,
    ),

  research: (data: ResearchRequest) =>
    apiRequest<ResearchResponse>("/research", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  searchSources: (query: string) =>
    apiRequest<SourceHit[]>(
      `/sources/search?${new URLSearchParams({ q: query })}`,
    ),

  getSource: (id: string) =>
    apiRequest<SourceDetail>(`/sources/${encodeURIComponent(id)}`),
};
