"use client";

/**
 * Typed client for the backend API.
 */

type ApiError = { code: string; message: string };

export type Me = {
  id: string;
  name: string;
  email: string;
  firm_id: string | null;
  firm_name: string | null;
  role: "partner" | "editor" | "reviewer" | "deactivated";
  case_ids: string[];
};

export type CaseSummary = {
  id: string;
  code: string;
  name: string;
  client_name: string;
  firm_name: string;
  my_role: string;
  allowed_actions: string[];
};

export type CaseDetail = CaseSummary & {
  client_id: string;
  firm_id: string;
};

export type CaseMember = {
  id: string;
  name: string;
  email: string;
  role: string;
  status: string;
  firm_role: string;
};

export type AssignablePerson = {
  id: string;
  name: string;
  email: string;
  firm_role: string;
  allowed_roles: string[];
};

type Invitation = {
  id: string;
  email: string;
  role: string;
  expires_at: string;
  state: "Pending" | "Used" | "Expired" | "Revoked";
  token?: string | null;
};

export type FolderItem = {
  id: string;
  name: string;
  kind: "folder" | "file";
  parent_id: string | null;
  filename?: string;
  size?: number;
  created_at: string;
};

export type FileItem = {
  id: string;
  filename: string;
  size: number;
  folder_id: string | null;
  logical_source_id: string;
  status: string;
  created_at: string;
  created_by_name: string;
};

type CaseTree = { folders: FolderItem[]; files: FileItem[] };

type ActivityEvent = {
  id: string;
  actor_name: string;
  action: string;
  object_type: string;
  object_id: string | null;
  created_at: string;
  meta: Record<string, unknown> | null;
};

type FirmMember = {
  id: string;
  name: string;
  email: string;
  role: string;
  status: string;
  cases: number;
};

type FirmDirectory = {
  firm_id: string;
  firm_name: string;
  members: FirmMember[];
  pending: Invitation[];
};

type InvitationDetails = {
  kind: string;
  email: string;
  role: string;
  firm_name: string | null;
  case_name: string | null;
  needs_account: boolean;
};

type FirmClient = { id: string; name: string };

export type DemoAccount = {
  name: string;
  email: string;
  password: string;
  role: string;
  firm: string;
  cases: string[];
};

type SearchResult = {
  file_id: string;
  filename: string;
  snippet: string;
};

type DashboardData = {
  role: string;
  sentences: string[];
  metrics: Record<string, number>;
  alerts: Record<string, unknown>[];
  cases: { id: string; code: string; name: string }[];
};

export type BlockSpan = { t: string; marks?: string[] | null };

export type Block = {
  id: string;
  type: string;
  content: BlockSpan[];
  level?: number | null;
  list?: string | null;
  depth?: number | null;
};

export type Branch = {
  id: string;
  name: string;
  head_revision_id: string | null;
  created_from_revision_id: string | null;
};

export type DocumentSummary = {
  id: string;
  title: string;
  folder_id: string | null;
  origin_source_file_id: string | null;
  created_at: string;
  main_branch_id: string | null;
  head_revision_id: string | null;
  revision_count: number;
};

export type DocumentDetail = {
  id: string;
  case_id: string;
  title: string;
  origin_source_file_id: string | null;
  main_branch_id: string;
  branch: Branch;
  head_revision_id: string | null;
  content_hash: string;
  blocks: Block[];
  branches: Branch[];
  import_warnings: Record<string, unknown>;
  my_role: string;
  allowed_actions: string[];
};

export type RevisionSummary = {
  id: string;
  document_id: string;
  branch_id: string;
  branch_name: string;
  kind: string;
  author_id: string | null;
  author_name: string | null;
  note: string | null;
  content_hash: string;
  created_at: string;
  parents: string[];
};

export type RevisionDetail = RevisionSummary & {
  blocks: Block[];
  case_id: string;
};

export type DiffSegment = { t: string; mark: string };
type DiffBlock = {
  block_id: string;
  change: string;
  old_text: string;
  new_text: string;
  segments: DiffSegment[];
};
type DiffResponse = {
  from_revision_id: string;
  to_revision_id: string;
  blocks: DiffBlock[];
};

type EditResult = {
  op_id: string;
  revision_id: string | null;
  outcome: string;
  conflict_id: string | null;
};

export type ConflictRow = {
  id: string;
  branch_id: string;
  block_id: string;
  base_text: string | null;
  server_text: string | null;
  client_text: string | null;
  client_user_id: string | null;
  client_name: string | null;
  status: string;
  resolved_by: string | null;
  resolution_text: string | null;
  reason: string | null;
  resolved_revision_id: string | null;
  created_at: string;
  resolved_at: string | null;
};

export type Comment = {
  id: string;
  case_id: string;
  document_id: string;
  branch_id: string;
  anchor_block_id: string;
  anchor_start: number | null;
  anchor_end: number | null;
  anchor_quote: string;
  anchor_prefix: string | null;
  anchor_suffix: string | null;
  created_revision_id: string | null;
  location_status: string;
  author_id: string | null;
  author_name: string | null;
  body: string;
  status: string;
  parent_id: string | null;
  created_at: string;
};

export type FindingRowView = {
  id: string;
  field_key: string;
  origin: string;
  provenance: string;
  kind: string;
  value_raw: string;
  value_norm: string;
  source_file_id: string | null;
  source_filename: string | null;
  source_revision: number | null;
  source_version: string;
  source_block_id: string | null;
  quote: string | null;
  quote_start: number | null;
  quote_end: number | null;
  author_name: string | null;
  reason: string | null;
  approval: string;
  confirmed: boolean;
  created_at: string;
};

export type FindingField = {
  field_key: string;
  label: string;
  status: string;
  rows: FindingRowView[];
};

export type ReferenceItem = {
  kind: string;
  id: string;
  quote: string;
  status: string;
  where: string | null;
  note: string;
};

export type ReferenceReport = {
  source_file_id: string;
  items: ReferenceItem[];
};

export type SourceBlock = {
  idx: number;
  page: number | null;
  type: string;
  text: string;
  block_id?: string | null;
};

export type ContextItem = {
  id: string;
  case_id: string;
  body: string;
  source_file_id: string | null;
  source_filename: string | null;
  source_block_id: string | null;
  version: number;
  created_by_name: string | null;
  created_at: string;
  updated_at: string;
};

export type AiReply = {
  reply_id: string;
  body: string;
  disposition: string;
  created_at: string;
};

export type AiRequest = {
  id: string;
  case_id: string;
  document_id: string;
  branch_id: string;
  user_id: string | null;
  status: string;
  outcome: string | null;
  error_code: string | null;
  progress: string | null;
  scenario: string | null;
  selection: {
    block_id?: string;
    text?: string;
    start?: number;
    end?: number;
    block_text_hash?: string;
  };
  instruction: string;
  context_refs: { item_id: string; version: number }[];
  current_attempt_id: string | null;
  result_revision_id: string | null;
  created_at: string;
  updated_at: string;
  reply: AiReply | null;
};

export type Preview = {
  id: string;
  preview_no: number;
  base_rev_id: string;
  source_rev_id: string;
  target_rev_id: string;
  result_hash: string;
  blocks: Block[];
  conflicts: Record<string, unknown>[];
  resolutions: Record<string, unknown>;
  status: string;
};

export type Approval = {
  id: string;
  review_id: string;
  preview_id: string;
  approver_id: string | null;
  base_rev_id: string;
  source_rev_id: string;
  target_rev_id: string;
  result_hash: string;
  status: string;
  superseded_reason: string | null;
  approver_name?: string | null;
  created_at: string | null;
};

export type ReviewEvent = {
  id: string;
  actor_id: string | null;
  actor_name: string | null;
  kind: string;
  meta: Record<string, unknown> | null;
  created_at: string;
};

export type ReviewSummary = {
  id: string;
  document_id: string;
  document_title: string;
  state: string;
  source_branch_id: string;
  source_branch_name: string;
  target_branch_id: string;
  target_branch_name: string;
  requested_by_name: string | null;
  merged_revision_id: string | null;
  created_at: string;
  updated_at: string;
  active_approval: Approval | null;
};

export type ReviewDetail = {
  id: string;
  case_id: string;
  document_id: string;
  document_title: string;
  state: string;
  source_branch_id: string;
  source_branch_name: string;
  target_branch_id: string;
  target_branch_name: string;
  requested_by_name: string | null;
  due_at: string | null;
  merged_revision_id: string | null;
  created_at: string;
  updated_at: string;
  preview: Preview | null;
  previews: Preview[];
  active_approval: Approval | null;
  approval_history: Approval[];
  events: ReviewEvent[];
  safe_to_merge: boolean;
  stale_approval_message: string;
};

type MergeResult = {
  review_id: string;
  revision_id: string;
  already_merged: boolean;
};

type DevInvariants = { ok: boolean; issues: string[] };

type Failure = Error & { code: string; status: number };

function failFrom(status: number, body: { error?: ApiError } | null): Failure {
  const error = (body?.error ?? { code: "error", message: "Request failed." }) as ApiError;
  const failure = new Error(error.message) as Failure;
  failure.code = error.code;
  failure.status = status;
  return failure;
}

function guardUnauthorized(response: Response) {
  if (response.status === 401 && typeof window !== "undefined") {
    const path = window.location.pathname;
    const isPublicPage =
      path === "/" ||
      path === "/login" ||
      path === "/register" ||
      path.startsWith("/accept-invite/");
    if (!isPublicPage) {
      const next = encodeURIComponent(window.location.pathname);
      window.location.href = `/login?next=${next}`;
    }
    throw new Error("unauthorized");
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...init,
    credentials: "include",
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  guardUnauthorized(response);
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw failFrom(response.status, body);
  }
  return body as T;
}

async function requestMultipart<T>(path: string, body: FormData): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method: "POST",
    credentials: "include",
    body,
  });
  guardUnauthorized(response);
  const responseBody = await response.json().catch(() => null);
  if (!response.ok) {
    throw failFrom(response.status, responseBody);
  }
  return responseBody as T;
}

function jsonBody(method: string, payload: unknown, headers?: HeadersInit): RequestInit {
  return {
    method,
    body: JSON.stringify(payload ?? {}),
    ...(headers ? { headers } : {}),
  };
}

export const api = {
  // Auth
  login: (email: string, password: string) =>
    request<Me>("/auth/login", jsonBody("POST", { email, password })),
  logout: () => request<{ ok: boolean }>("/auth/logout", { method: "POST" }),
  me: () => request<Me>("/me"),
  registerFirm: (payload: {
    firm_name: string;
    name: string;
    email: string;
    password: string;
  }) => request<Me>("/auth/register-firm", jsonBody("POST", payload)),

  // Cases
  cases: () => request<{ items: CaseSummary[] }>("/cases"),
  case: (id: string) => request<CaseDetail>(`/cases/${id}`),
  createCase: (payload: {
    name: string;
    new_client_name?: string;
    client_id?: string;
    code?: string;
  }) => request<CaseDetail>("/cases", jsonBody("POST", payload)),
  caseMembers: (id: string) =>
    request<{ items: CaseMember[] }>(`/cases/${id}/members`),
  assignablePeople: (id: string) =>
    request<{ items: AssignablePerson[] }>(`/cases/${id}/assignable-people`),
  assignMember: (caseId: string, userId: string, role: string) =>
    request<CaseMember>(`/cases/${caseId}/members/${userId}`, jsonBody("PUT", { role })),
  changeMemberRole: (caseId: string, userId: string, role: string) =>
    request<CaseMember>(`/cases/${caseId}/members/${userId}`, jsonBody("PATCH", { role })),
  removeMember: (caseId: string, userId: string) =>
    request<{ ok: boolean }>(`/cases/${caseId}/members/${userId}`, { method: "DELETE" }),
  caseInvitations: (id: string) =>
    request<{ items: Invitation[] }>(`/cases/${id}/invitations`),
  createCaseInvitation: (id: string, payload: { email: string; role: string }) =>
    request<Invitation>(`/cases/${id}/invitations`, jsonBody("POST", payload)),
  revokeCaseInvitation: (caseId: string, invId: string) =>
    request<{ ok: boolean }>(`/cases/${caseId}/invitations/${invId}`, { method: "DELETE" }),
  caseActivity: (id: string) =>
    request<{ items: ActivityEvent[] }>(`/cases/${id}/activity`),
  caseTree: (id: string) => request<CaseTree>(`/cases/${id}/tree`),
  uploadFile: (caseId: string, formData: FormData) =>
    requestMultipart<FileItem>(`/cases/${caseId}/files`, formData),
  caseSearch: (id: string, q: string) =>
    request<{ items: SearchResult[] }>(
      `/cases/${id}/search?q=${encodeURIComponent(q)}`,
    ),
  sourceBlocks: (caseId: string, fileId: string) =>
    request<{ items: SourceBlock[] }>(`/cases/${caseId}/sources/${fileId}/blocks`),
  importAsDocument: (fileId: string, title?: string) =>
    request<{ document_id: string; branch_id: string; revision_id: string }>(
      `/files/${fileId}/import-as-document`,
      jsonBody("POST", { title: title || null }),
    ),

  // Documents, revisions, edits
  documents: (caseId: string) =>
    request<{ items: DocumentSummary[] }>(`/cases/${caseId}/documents`),
  document: (docId: string, branchId?: string) =>
    request<DocumentDetail>(
      `/documents/${docId}${branchId ? `?branch=${encodeURIComponent(branchId)}` : ""}`,
    ),
  createBranch: (docId: string, payload: { name: string; from_revision_id: string }) =>
    request<Branch>(`/documents/${docId}/branches`, jsonBody("POST", payload)),
  revisions: (docId: string, branchId?: string) =>
    request<{ items: RevisionSummary[] }>(
      `/documents/${docId}/revisions${branchId ? `?branch=${encodeURIComponent(branchId)}` : ""}`,
    ),
  revision: (revisionId: string) =>
    request<RevisionDetail>(`/revisions/${revisionId}`),
  diff: (fromId: string, toId: string) =>
    request<DiffResponse>(`/revisions/${fromId}/diff/${toId}`),
  saveVersion: (docId: string, branchId: string, note?: string) =>
    request<{ revision_id: string }>(
      `/documents/${docId}/branches/${branchId}/save-version`,
      jsonBody("POST", { note: note || null }),
    ),
  restoreRevision: (revisionId: string) =>
    request<{ revision_id: string }>(`/revisions/${revisionId}/restore`, {
      method: "POST",
    }),
  applyOp: (
    docId: string,
    branchId: string,
    op: {
      op_id: string;
      base_revision_id: string | null;
      type: string;
      block_id?: string | null;
      payload: Record<string, unknown>;
    },
  ) => request<EditResult>(`/documents/${docId}/branches/${branchId}/ops`, jsonBody("POST", op)),
  conflicts: (docId: string, branchId: string, status = "open") =>
    request<{ items: ConflictRow[] }>(
      `/documents/${docId}/branches/${branchId}/conflicts?status=${status}`,
    ),
  resolveConflict: (
    conflictId: string,
    payload: { choice: string; custom_text?: string | null; reason: string },
    idempotencyKey?: string,
  ) =>
    request<{ revision_id: string }>(
      `/conflicts/${conflictId}/resolve`,
      jsonBody(
        "POST",
        payload,
        idempotencyKey ? { "Idempotency-Key": idempotencyKey } : undefined,
      ),
    ),
  exportUrl: (docId: string, revisionId?: string) =>
    `/api/documents/${docId}/export${revisionId ? `?revision_id=${revisionId}` : ""}`,

  // Comments
  comments: (docId: string, branchId: string) =>
    request<{ items: Comment[] }>(`/documents/${docId}/branches/${branchId}/comments`),
  createComment: (
    docId: string,
    branchId: string,
    payload: { anchor_block_id: string; quote: string; body: string },
  ) => request<Comment>(`/documents/${docId}/branches/${branchId}/comments`, jsonBody("POST", payload)),
  resolveComment: (commentId: string) =>
    request<Comment>(`/comments/${commentId}/resolve`, { method: "POST" }),
  reopenComment: (commentId: string) =>
    request<Comment>(`/comments/${commentId}/reopen`, { method: "POST" }),
  replyComment: (commentId: string, body: string) =>
    request<Comment>(`/comments/${commentId}/replies`, jsonBody("POST", { body })),

  // Evidence
  findings: (caseId: string) => request<{ fields: FindingField[] }>(`/cases/${caseId}/findings`),
  extractFindings: (caseId: string) =>
    request<{ inserted: number }>(`/cases/${caseId}/findings/extract`, { method: "POST" }),
  correctFinding: (
    findingId: string,
    payload: { value_raw: string; reason: string; field_key?: string | null },
  ) => request<{ id: string }>(`/findings/${findingId}/correct`, jsonBody("POST", payload)),
  confirmFinding: (findingId: string) =>
    request<{ ok: boolean }>(`/findings/${findingId}/confirm`, { method: "POST" }),
  checkReferences: (caseId: string, source: string) =>
    request<ReferenceReport>(
      `/cases/${caseId}/references/check?source=${encodeURIComponent(source)}`,
    ),
  sourceBlocksByFile: (fileId: string) =>
    request<{ items: SourceBlock[] }>(`/sources/${fileId}/blocks`),

  // Reviews and merge
  reviews: (caseId: string) => request<{ items: ReviewSummary[] }>(`/cases/${caseId}/reviews`),
  review: (reviewId: string) => request<ReviewDetail>(`/reviews/${reviewId}`),
  createReview: (payload: {
    document_id: string;
    source_branch_id: string;
    target_branch_id: string;
    due_at?: string | null;
  }) => request<{ id: string }>("/reviews", jsonBody("POST", payload)),
  buildPreview: (reviewId: string) =>
    request<Preview>(`/reviews/${reviewId}/preview`, { method: "POST" }),
  saveResolutions: (
    reviewId: string,
    payload: {
      preview_id: string;
      resolutions: { block_id: string; choice: string; custom_text?: string | null; reason: string }[];
    },
  ) => request<Preview>(`/reviews/${reviewId}/resolutions`, jsonBody("POST", payload)),
  approveReview: (reviewId: string, previewId: string, idempotencyKey?: string) =>
    request<Approval>(
      `/reviews/${reviewId}/approve`,
      jsonBody(
        "POST",
        { preview_id: previewId },
        idempotencyKey ? { "Idempotency-Key": idempotencyKey } : undefined,
      ),
    ),
  mergeReview: (reviewId: string, idempotencyKey?: string) =>
    request<MergeResult>(
      `/reviews/${reviewId}/merge`,
      idempotencyKey
        ? { method: "POST", headers: { "Idempotency-Key": idempotencyKey } }
        : { method: "POST" },
    ),
  requestChanges: (reviewId: string, body: string) =>
    request<{ ok: boolean }>(`/reviews/${reviewId}/request-changes`, jsonBody("POST", { body })),
  commentOnReview: (reviewId: string, body: string) =>
    request<{ ok: boolean }>(`/reviews/${reviewId}/comment`, jsonBody("POST", { body })),

  // AI
  aiRequests: (caseId: string) =>
    request<{ items: AiRequest[] }>(`/cases/${caseId}/ai/requests`),
  aiRequest: (requestId: string) => request<AiRequest>(`/ai/requests/${requestId}`),
  createAiRequest: (payload: {
    case_id: string;
    document_id: string;
    branch_id: string;
    block_id: string;
    start?: number;
    end?: number;
    instruction: string;
    context_item_ids?: string[];
    scenario?: string;
  }) => request<AiRequest>("/ai/rewrite", jsonBody("POST", payload)),
  cancelAi: (requestId: string) =>
    request<AiRequest>(`/ai/requests/${requestId}/cancel`, { method: "POST" }),
  retryAi: (requestId: string) =>
    request<AiRequest>(`/ai/requests/${requestId}/retry`, { method: "POST" }),
  acceptAi: (requestId: string) =>
    request<{ request_id: string; revision_id: string; already_accepted?: boolean }>(
      `/ai/requests/${requestId}/accept`,
      { method: "POST" },
    ),
  rejectAi: (requestId: string) =>
    request<{ ok: boolean }>(`/ai/requests/${requestId}/reject`, { method: "POST" }),
  undoAi: (requestId: string) =>
    request<{ ok: boolean }>(`/ai/requests/${requestId}/undo`, { method: "POST" }),
  aiFeedback: (requestId: string, payload: { rating: string; note?: string }) =>
    request<{ ok: boolean }>(
      `/ai/requests/${requestId}/feedback`,
      jsonBody("POST", payload),
    ),
  contextList: (caseId: string) =>
    request<{ items: ContextItem[] }>(`/cases/${caseId}/context`),
  createContext: (
    caseId: string,
    payload: { body: string; source_file_id?: string | null; source_block_id?: string | null },
  ) => request<ContextItem>(`/cases/${caseId}/context`, jsonBody("POST", payload)),
  updateContext: (contextId: string, body: string) =>
    request<ContextItem>(`/context/${contextId}`, jsonBody("PATCH", { body })),
  deleteContext: (contextId: string) =>
    request<{ ok: boolean }>(`/context/${contextId}`, { method: "DELETE" }),

  // Firm
  firmDirectory: () => request<FirmDirectory>("/firm"),
  firmInvitations: () => request<{ items: Invitation[] }>("/firm/invitations"),
  createFirmInvitation: (payload: { email: string; role: string }) =>
    request<Invitation>("/firm/invitations", jsonBody("POST", payload)),
  changeFirmMemberRole: (uid: string, role: string) =>
    request<FirmMember>(`/firm/members/${uid}`, jsonBody("PATCH", { role })),
  deactivateFirmMember: (uid: string) =>
    request<{ ok: boolean }>(`/firm/members/${uid}`, { method: "DELETE" }),
  firmClients: () => request<{ items: FirmClient[] }>("/firm/clients"),
  createFirmClient: (name: string) =>
    request<FirmClient>("/firm/clients", jsonBody("POST", { name })),

  // Invitations
  invitationDetails: (token: string) =>
    request<InvitationDetails>(`/invitations/${token}`),
  acceptInvitation: (token: string, payload?: { name?: string; password?: string }) =>
    request<Me>(`/invitations/${token}/accept`, jsonBody("POST", payload ?? {})),

  // Dev
  demoAccounts: () => request<{ items: DemoAccount[] }>("/dev/demo-accounts"),
  devReset: () => request<{ ok: boolean }>("/dev/reset", { method: "POST" }),
  devImportReplacement: () =>
    request<{ file_id: string; references: ReferenceItem[] }>("/dev/import-replacement", {
      method: "POST",
    }),
  devSimulateConflict: (payload: {
    document_id: string;
    branch_id: string;
    block_id?: string | null;
  }) => request<{ conflict_id: string | null; block_id: string }>(
    "/dev/simulate-conflict",
    jsonBody("POST", payload),
  ),
  devArmFault: (name: string) =>
    request<{ ok: boolean }>("/dev/fault", jsonBody("POST", { name })),
  devInvariants: () => request<DevInvariants>("/dev/invariants"),
  devAiRelease: (requestId: string, duplicate = false) =>
    request<Record<string, unknown>>(
      "/dev/ai/release",
      jsonBody("POST", { request_id: requestId, duplicate }),
    ),
  devAiHold: (hold: boolean) =>
    request<{ ok: boolean }>("/dev/ai/hold", jsonBody("POST", { hold })),

  // Dashboard
  dashboard: () => request<DashboardData>("/dashboard"),
};
