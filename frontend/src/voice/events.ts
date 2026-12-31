/** What the server sends during a live interview (app/voice/session.py). */
export type ServerState = "speaking" | "thinking" | "listening" | "paused" | "stuck";
export type Basis = { source: string; text: string };
export type EndStatus = "COMPLETED" | "QUIT" | "TIME_EXPIRED";
export type ServerEvent =
  | { type: "ready" }
  | { type: "started"; remaining: number }
  | { type: "state"; state: ServerState; remaining: number }
  | { type: "say"; turn: number; line: number; text: string; seconds: number; audio: string }
  | { type: "say_end"; turn: number }
  | { type: "said"; turn: number; metrics?: Record<string, number> }
  | { type: "hush"; turn: number }
  | { type: "hearing"; talking: boolean }
  | { type: "caption"; text: string }
  | { type: "answer"; text: string }
  | { type: "topic"; topic: string | null; basis: Basis | null; done: number; total: number }
  | { type: "notice"; kind: "time_up" }
  | { type: "error"; detail: string; retry?: boolean }
  | { type: "ended"; status: EndStatus; seconds: number };
