import type { Attempt, Dashboard, DocumentText, Guide, Health, Heard, InterviewIn, InterviewOut, Login, Me, Ok, Options, PracticeIn, PracticeQuestionOut, Report, ReportStatus, Signup, Topic, TopicsIn } from "./types";

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

/** FastAPI reports a wrong field as a list; everything else as one sentence. */
export function readable(detail: unknown, status: number): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) {
    const field = String(detail[0].loc?.at(-1) ?? "").replaceAll("_", " ");
    return field ? `${field[0]?.toUpperCase()}${field.slice(1)}: ${detail[0].msg}` : String(detail[0].msg);
  }
  return status >= 500 ? "Something went wrong on the server. Try again in a moment." : `Request failed (${status}).`;
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api/v1${path}`, {
      method,
      headers: {
        "X-TZ-Offset": String(new Date().getTimezoneOffset()),
        ...(body === undefined ? {} : { "Content-Type": body instanceof Blob ? "application/octet-stream" : "application/json" }),
      },
      body: body === undefined || body instanceof Blob ? body : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Can't reach the server. Is it running?", 0);
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(readable(data?.detail, res.status), res.status);
  return data as T;
}

export const api = {
  me: () => call<Me | null>("GET", "/auth/me"),
  signup: (body: Signup) => call<Me>("POST", "/auth/signup", body),
  login: (body: Login) => call<Me>("POST", "/auth/login", body),
  logout: () => call<Ok>("POST", "/auth/logout"),
  options: () => call<Options>("GET", "/options"),
  guide: (role: string) => call<Guide>("GET", `/roles/${encodeURIComponent(role)}`),
  health: () => call<Health>("GET", "/health"),
  readDocument: (file: Blob) => call<DocumentText>("POST", "/documents/text", file),
  topics: (body: TopicsIn) => call<Topic[]>("POST", "/topics", body),
  create: (body: InterviewIn) => call<InterviewOut>("POST", "/interviews", body),
  interview: (id: string) => call<InterviewOut>("GET", `/interviews/${id}`),
  remove: (id: string) => call<Ok>("DELETE", `/interviews/${id}`),
  report: (id: string) => call<Report>("GET", `/interviews/${id}/report`),
  reportStatus: (id: string) => call<ReportStatus>("GET", `/interviews/${id}/report/status`),
  rewriteReport: (id: string) => call<ReportStatus>("POST", `/interviews/${id}/report`),
  practice: () => call<PracticeQuestionOut[]>("GET", "/practice"),
  saveQuestion: (body: PracticeIn) => call<PracticeQuestionOut>("POST", "/practice", body),
  bookmark: (id: string, on: boolean) => call<PracticeQuestionOut>("POST", `/practice/${id}/bookmark`, { on }),
  removeQuestion: (id: string) => call<Ok>("DELETE", `/practice/${id}`),
  attempt: (id: string, answer: string) => call<Attempt>("POST", `/practice/${id}/attempts`, { answer }),
  transcribe: (sound: Blob) => call<Heard>("POST", "/practice/transcribe", sound),
  dashboard: (status: string) => call<Dashboard>("GET", `/dashboard?status=${status}`),
};
