/**
 * Typed client for the DevTeam AI platform API.
 *
 * Types come from `schema.d.ts`, generated from the API's OpenAPI document (`npm run gen:api`), so the UI
 * cannot drift from the backend contract without a type error. `npm run check:api` fails on drift.
 *
 * Authentication (D-29 (a)): the browser holds only an HttpOnly session cookie scoped to `/api`, obtained
 * once from the sign-in link. Scripts never see it. Every request is same-origin through the Vite proxy.
 */
import type { components } from "./schema";

type Schemas = components["schemas"];
export type HealthResponse = Schemas["HealthResponse"];
export type VersionResponse = Schemas["VersionResponse"];
export type SessionInfo = Schemas["SessionInfo"];
export type Project = Schemas["ProjectOut"];
export type DocumentSummary = Schemas["DocumentOut"];
export type DocumentDetail = Schemas["DocumentDetail"];
export type ChunkPage = Schemas["ChunkPage"];
export type Chunk = Schemas["ChunkOut"];
export type UploadResponse = Schemas["UploadResponse"];
export type FileResult = Schemas["FileResult"];
export type AuditPage = Schemas["AuditPage"];
export type AuditEvent = Schemas["AuditEventOut"];
export type AuditIntegrity = Schemas["AuditIntegrity"];
export type Run = Schemas["RunOut"];
export type RunDetail = Schemas["RunDetail"];
export type GateInfo = Schemas["GateInfo"];
export type GateDecisionOut = Schemas["GateDecisionOut"];
export type RunTask = Schemas["TaskOut"];
export type RunEvent = Schemas["RunEventOut"];
export type RunTrace = Schemas["TraceOut"];
export type Span = Schemas["SpanOut"];
export type HistoryItem = Schemas["HistoryItem"];
export type RunMetrics = Schemas["MetricsOut"];
export type SandboxStatus = Schemas["SandboxStatusOut"];
export type StarterKit = Schemas["TemplateOut"];
export type Verification = Schemas["VerificationOut"];
export type ModelsSettings = Schemas["ModelsOut"];
export type ProfileSettings = Schemas["ProfileOut"];
export type LimitsSettings = Schemas["LimitsOut"];
export type PromptStatus = Schemas["PromptStatusOut"];
export type CatalogSettings = Schemas["CatalogOut"];
export type Feasibility = Schemas["FeasibilityOut"];
export type BrdAnalysis = Schemas["BrdAnalystOutput"];
export type FeasibilityItem = Schemas["FeasibilityItemOut"];
export type CatalogEntry = Schemas["CatalogEntryOut"];
export type IndexStatus = Schemas["IndexStatusOut"];
export type IndexJob = Schemas["IndexJobOut"];
export type ModelCall = Schemas["ModelCallOut"];
export type Requirements = Schemas["RequirementsOut"];
export type BuildPlan = Schemas["PlanOut"];
export type RequirementQuestion = Schemas["QuestionOut"];
export type ClarificationAnswer = Schemas["AnswerIn"];
export type ClarificationOut = Schemas["ClarificationOut"];
export type ResolutionOut = Schemas["ResolutionOut"];

export class ApiError extends Error {
  readonly status: number;
  readonly code: string | null;

  constructor(status: number, message: string, code: string | null = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

type RequestOptions = {
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  json?: unknown;
  form?: FormData;
  signal?: AbortSignal;
  acceptStatus?: readonly number[];
};

async function errorFrom(response: Response, path: string): Promise<ApiError> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    const detail = body.detail;
    if (detail && typeof detail === "object" && "message" in detail) {
      const { message, code } = detail as { message: string; code?: string };
      return new ApiError(response.status, message, code ?? null);
    }
    if (Array.isArray(detail)) {
      return new ApiError(response.status, "Some of the entered values are not valid.", "request.invalid");
    }
  } catch {
    // fall through to the generic message
  }
  return new ApiError(response.status, `${path} returned HTTP ${response.status}`);
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  const init: RequestInit = { method: options.method ?? "GET", headers, credentials: "same-origin" };
  if (options.json !== undefined) {
    headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(options.json);
  } else if (options.form) {
    init.body = options.form; // the browser sets the multipart boundary itself
  }
  if (options.signal) init.signal = options.signal;
  const response = await fetch(path, init);
  if (!response.ok && !(options.acceptStatus ?? []).includes(response.status)) {
    throw await errorFrom(response, path);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

const opt = (signal?: AbortSignal) => (signal ? { signal } : {});

/** `/health` answers 503 with a valid body when a component is unhealthy, so 503 is not an exception. */
export function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return request<HealthResponse>("/health", { acceptStatus: [503], ...opt(signal) });
}

export function getVersion(signal?: AbortSignal): Promise<VersionResponse> {
  return request<VersionResponse>("/version", opt(signal));
}

// ---------------------------------------------------------------- session
export const signIn = (token: string) => request<SessionInfo>("/api/session", { method: "POST", json: { token } });
export const getSession = (signal?: AbortSignal) => request<SessionInfo>("/api/session", opt(signal));
export const signOut = () => request<void>("/api/session", { method: "DELETE" });

// ---------------------------------------------------------------- projects
export const listProjects = (signal?: AbortSignal) => request<Project[]>("/api/projects", opt(signal));
export const getProject = (projectId: string, signal?: AbortSignal) =>
  request<Project>(`/api/projects/${encodeURIComponent(projectId)}`, opt(signal));
export const createProject = (name: string, description: string) =>
  request<Project>("/api/projects", { method: "POST", json: { name, description } });

// ---------------------------------------------------------------- documents
const docsPath = (projectId: string) => `/api/projects/${encodeURIComponent(projectId)}/documents`;

export const listDocuments = (projectId: string, signal?: AbortSignal) =>
  request<DocumentSummary[]>(docsPath(projectId), opt(signal));

export function uploadDocuments(projectId: string, files: readonly File[]): Promise<UploadResponse> {
  const form = new FormData();
  for (const file of files) form.append("files", file, file.name);
  return request<UploadResponse>(docsPath(projectId), { method: "POST", form });
}

export const getDocument = (projectId: string, documentId: string, signal?: AbortSignal) =>
  request<DocumentDetail>(`${docsPath(projectId)}/${encodeURIComponent(documentId)}`, opt(signal));

export const listChunks = (projectId: string, documentId: string, offset: number, limit: number, signal?: AbortSignal) =>
  request<ChunkPage>(
    `${docsPath(projectId)}/${encodeURIComponent(documentId)}/chunks?offset=${offset}&limit=${limit}`,
    opt(signal),
  );

// ---------------------------------------------------------------- audit
export const verifyAudit = (signal?: AbortSignal) => request<AuditIntegrity>("/api/audit/verify", opt(signal));

export const listAudit = (projectId: string | null, offset: number, limit: number, signal?: AbortSignal) =>
  request<AuditPage>(
    projectId
      ? `/api/projects/${encodeURIComponent(projectId)}/audit?offset=${offset}&limit=${limit}`
      : `/api/audit?offset=${offset}&limit=${limit}`,
    opt(signal),
  );

// ---------------------------------------------------------------- runs (Part D)
const runsPath = (projectId: string) => `/api/projects/${encodeURIComponent(projectId)}/runs`;
export const runPath = (projectId: string, runId: string) => `${runsPath(projectId)}/${encodeURIComponent(runId)}`;

export const listRuns = (projectId: string, signal?: AbortSignal) => request<Run[]>(runsPath(projectId), opt(signal));
export const startRun = (projectId: string) => request<Run>(runsPath(projectId), { method: "POST", json: {} });
export const getRun = (projectId: string, runId: string, signal?: AbortSignal) =>
  request<RunDetail>(runPath(projectId, runId), opt(signal));
export const controlRun = (projectId: string, runId: string, action: "pause" | "resume" | "cancel") =>
  request<Run>(`${runPath(projectId, runId)}/${action}`, { method: "POST" });
export const getGate = (projectId: string, runId: string, signal?: AbortSignal) =>
  request<GateInfo>(`${runPath(projectId, runId)}/gate`, opt(signal));
export type GateOptions = { acknowledge_low_coverage?: boolean; reason?: "cancel" | "revise" };
export const decideGate = (
  projectId: string,
  runId: string,
  gate: string,
  decision: "approved" | "rejected",
  options: GateOptions = {},
) =>
  request<GateDecisionOut>(`${runPath(projectId, runId)}/gates/${encodeURIComponent(gate)}/decision`, {
    method: "POST",
    json: { decision, ...options },
  });
export const getFeasibility = (projectId: string, runId: string, signal?: AbortSignal) =>
  request<Feasibility>(`${runPath(projectId, runId)}/feasibility`, opt(signal));
export const feasibilityReportUrl = (projectId: string, runId: string) =>
  `${runPath(projectId, runId)}/feasibility/report.md`;
export const getBrdAnalysis = (projectId: string, runId: string, signal?: AbortSignal) =>
  request<BrdAnalysis>(`${runPath(projectId, runId)}/analysis`, opt(signal));
export const brdAnalysisReportUrl = (projectId: string, runId: string) =>
  `${runPath(projectId, runId)}/analysis/report.md`;
// ---------------------------------------------------------------- requirements (Part I)
export const getRequirements = (projectId: string, runId: string, signal?: AbortSignal) =>
  request<Requirements>(`${runPath(projectId, runId)}/requirements`, opt(signal));
export const submitClarification = (projectId: string, runId: string, answers: ClarificationAnswer[]) =>
  request<ClarificationOut>(`${runPath(projectId, runId)}/clarification`, { method: "POST", json: { answers } });
export const resolveRequirementItem = (
  projectId: string,
  runId: string,
  itemKey: string,
  resolution: { text?: string; exclude?: boolean },
) =>
  request<ResolutionOut>(
    `${runPath(projectId, runId)}/requirements/items/${encodeURIComponent(itemKey)}/resolution`,
    { method: "POST", json: resolution },
  );
// ---------------------------------------------------------------- build plan and contract (Part J)
export const getBuildPlan = (projectId: string, runId: string, signal?: AbortSignal) =>
  request<BuildPlan>(`${runPath(projectId, runId)}/plan`, opt(signal));
export const listRunTasks = (projectId: string, runId: string, signal?: AbortSignal) =>
  request<RunTask[]>(`${runPath(projectId, runId)}/tasks`, opt(signal));
export const listRunEvents = (projectId: string, runId: string, after: number, signal?: AbortSignal) =>
  request<RunEvent[]>(`${runPath(projectId, runId)}/events?after=${after}`, opt(signal));
export const runEventsStreamUrl = (projectId: string, runId: string, after: number) =>
  `${runPath(projectId, runId)}/events/stream?after=${after}`;
export const getRunTrace = (projectId: string, runId: string, signal?: AbortSignal) =>
  request<RunTrace>(`${runPath(projectId, runId)}/trace`, opt(signal));
export const getRunHistory = (projectId: string, runId: string, signal?: AbortSignal) =>
  request<HistoryItem[]>(`${runPath(projectId, runId)}/history`, opt(signal));
export const getRunMetrics = (projectId: string, runId: string, signal?: AbortSignal) =>
  request<RunMetrics>(`${runPath(projectId, runId)}/metrics`, opt(signal));

// ---------------------------------------------------------------- sandbox (Part E)
export const getSandboxStatus = (signal?: AbortSignal) => request<SandboxStatus>("/api/sandbox/status", opt(signal));
export const listStarterKits = (signal?: AbortSignal) => request<StarterKit[]>("/api/sandbox/templates", opt(signal));
export const requestVerification = (templateId: string) =>
  request<Verification>(`/api/sandbox/templates/${encodeURIComponent(templateId)}/verifications`, { method: "POST" });
export const getVerification = (verificationId: string, signal?: AbortSignal) =>
  request<Verification>(`/api/sandbox/verifications/${encodeURIComponent(verificationId)}`, opt(signal));

// ---------------------------------------------------------------- settings, knowledge (Part F)
export const getModelSettings = (signal?: AbortSignal) => request<ModelsSettings>("/api/settings/models", opt(signal));
export const getProfileSettings = (signal?: AbortSignal) => request<ProfileSettings>("/api/settings/profile", opt(signal));
export const getLimitSettings = (signal?: AbortSignal) => request<LimitsSettings>("/api/settings/limits", opt(signal));
export const getCatalog = (signal?: AbortSignal) => request<CatalogSettings>("/api/settings/catalog", opt(signal));
export const getEvalStatus = (signal?: AbortSignal) => request<PromptStatus[]>("/api/settings/evals", opt(signal));
export const getIndexStatus = (projectId: string, signal?: AbortSignal) =>
  request<IndexStatus>(`/api/projects/${encodeURIComponent(projectId)}/knowledge/index`, opt(signal));
export const requestIndexRebuild = (projectId: string) =>
  request<IndexJob>(`/api/projects/${encodeURIComponent(projectId)}/knowledge/index`, { method: "POST" });
export const listModelCalls = (projectId: string, runId: string, signal?: AbortSignal) =>
  request<ModelCall[]>(
    `/api/projects/${encodeURIComponent(projectId)}/runs/${encodeURIComponent(runId)}/model-calls`,
    opt(signal),
  );
