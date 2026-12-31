import type { Basis, EndStatus, ServerEvent } from "./events";
import { Mic } from "./mic";
import { Player, type Piece } from "./player";
import { wordsSaid } from "./words";

export type Phase = "connecting" | "preparing" | "ready" | "speaking" | "thinking" | "listening" | "paused" | "stuck" | "lost" | "ended";
export type Line = { id: string; who: "AI" | "USER"; text: string };
export type LiveState = {
  phase: Phase;
  started: boolean;
  lines: Line[];
  caption: string;
  hearing: boolean;
  muted: boolean;
  typing: boolean;
  canInterrupt: boolean;
  timeUp: boolean;
  topic: string | null;
  basis: Basis | null;
  progress: { done: number; total: number };
  /** The clock: `remaining` seconds were left at the moment `at`. */
  remaining: number;
  at: number;
  error: string | null;
  ended: { status: EndStatus; seconds: number } | null;
};

const RETRY_MS = [500, 1000, 2000, 4000, 8000];
const CLOSED_FOR_GOOD: Record<number, string> = {
  4403: "This interview isn't available. It may already be finished.",
  4409: "This interview was opened in another tab, so it continues there.",
};

/** One live interview seen from the browser: sends the microphone, plays the interviewer, and
 * keeps the state the screen draws. Whose turn it is gets decided on the server. */
export class LiveInterview {
  readonly mic = new Mic();
  readonly player: Player;
  private ws: WebSocket | null = null;
  private listeners = new Set<() => void>();
  private frame = 0;
  private attempts = 0;
  private timer = 0;
  private closed = false;
  private turn = { id: 0, said: "", complete: false };
  private lineCount = 0;
  state: LiveState;

  constructor(private id: string, seconds: number, earlier: Line[] = []) {
    this.player = new Player((piece) => this.lineStarted(piece), () => this.lineEnded());
    this.mic.onPiece = (samples) => this.hear(samples);
    this.state = {
      phase: "connecting", started: earlier.length > 0, lines: earlier, caption: "", hearing: false, muted: false, typing: false,
      canInterrupt: true, timeUp: false, topic: null, basis: null, progress: { done: 0, total: 0 }, remaining: seconds, at: performance.now(),
      error: null, ended: null,
    };
  }

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };
  snapshot = () => this.state;

  private set(change: Partial<LiveState>): void {
    this.state = { ...this.state, ...change };
    this.listeners.forEach((l) => l());
  }

  // ── connection ─────────────────────────────────────────────────────────
  connect(): void {
    if (this.closed) return;
    const resume = this.state.phase === "lost" && this.turn.id > 0;
    const ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws/interviews/${this.id}`);
    this.ws = ws;
    ws.onopen = () => {
      this.attempts = 0;
      this.set({ phase: "preparing", error: null });
    };
    ws.onmessage = ({ data }) => {
      const event = JSON.parse(data as string) as ServerEvent;
      this.handle(event);
      if (event.type === "ready" && resume) this.send({ type: "begin" });
    };
    ws.onclose = ({ code }) => {
      if (ws !== this.ws || this.closed || this.state.phase === "ended") return;
      this.quiet();
      const final = CLOSED_FOR_GOOD[code];
      const wait = RETRY_MS[this.attempts++];
      this.set({ phase: "lost", hearing: false, error: final ?? (wait === undefined ? "The connection was lost. Reload the page to continue where you left off." : "The connection dropped. Reconnecting…") });
      if (!final && wait !== undefined) this.timer = window.setTimeout(() => this.connect(), wait);
    };
  }

  private send(message: Record<string, unknown>): void {
    if (this.ws?.readyState === WebSocket.OPEN) this.ws.send(JSON.stringify(message));
  }

  private hear(samples: ArrayBuffer): void {
    const { phase, muted, canInterrupt } = this.state;
    if (muted || this.ws?.readyState !== WebSocket.OPEN) return;
    if (phase === "listening" || phase === "thinking" || (phase === "speaking" && canInterrupt)) this.ws.send(samples);
  }

  // ── what the server says ───────────────────────────────────────────────
  handle(e: ServerEvent): void {
    switch (e.type) {
      case "ready":
        if (this.state.phase !== "ended") this.set({ phase: "ready" });
        break;
      case "started":
        this.set({ started: true, remaining: e.remaining, at: performance.now() });
        break;
      case "state":
        this.set({
          phase: e.state, remaining: e.remaining, at: performance.now(),
          ...(e.state === "listening" ? { caption: "", hearing: false } : {}),
          ...(e.state === "stuck" ? {} : { error: null }),
        });
        break;
      case "say":
        if (e.turn !== this.turn.id) this.turn = { id: e.turn, said: "", complete: false };
        this.player.add(e);
        break;
      case "say_end":
        this.turn.complete = true;
        if (this.player.idle) this.lineEnded();
        break;
      case "hush":
        this.quiet();
        break;
      case "hearing":
        this.set({ hearing: e.talking });
        break;
      case "caption":
        this.set({ caption: e.text });
        break;
      case "answer":
        this.set({ lines: withAnswer(this.state.lines, e.text, () => this.newId()), caption: "", hearing: false });
        break;
      case "topic":
        this.set({ topic: e.topic, basis: e.basis, progress: { done: e.done, total: e.total } });
        break;
      case "notice":
        this.set({ timeUp: true });
        break;
      case "error":
        this.set({ error: e.detail });
        break;
      case "ended":
        this.quiet();
        this.mic.close();
        this.set({ phase: "ended", ended: { status: e.status, seconds: e.seconds }, caption: "", hearing: false, error: null });
        break;
      case "said":
        break;
    }
  }

  private newId = () => `l${++this.lineCount}`;

  // ── the interviewer's words, in step with the voice ────────────────────
  private lineStarted(piece: Piece): void {
    this.send({ type: "playing", turn: piece.turn, line: piece.line });
    cancelAnimationFrame(this.frame);
    const before = this.turn.said;
    this.turn.said = `${before} ${piece.text}`.trim();
    let last = "";
    const draw = () => {
      const shown = `${before} ${wordsSaid(piece.text, this.player.progress())}`.trim();
      if (shown !== last) this.show(piece.turn, (last = shown));
      this.frame = requestAnimationFrame(draw);
    };
    draw();
  }

  private lineEnded(): void {
    cancelAnimationFrame(this.frame);
    if (this.turn.said) this.show(this.turn.id, this.turn.said);
    if (this.turn.complete) {
      this.turn.complete = false;
      this.send({ type: "played", turn: this.turn.id });
    }
  }

  private show(turn: number, text: string): void {
    const id = `t${turn}`;
    const lines = this.state.lines.some((l) => l.id === id)
      ? this.state.lines.map((l) => (l.id === id ? { ...l, text } : l))
      : [...this.state.lines, { id, who: "AI" as const, text }];
    this.set({ lines });
  }

  private quiet(): void {
    cancelAnimationFrame(this.frame);
    this.player.hush();
    this.turn.complete = false;
  }

  // ── what the person does ───────────────────────────────────────────────
  async begin(typing: boolean): Promise<void> {
    await this.player.unlock();
    this.set({ typing });
    this.send({ type: "begin" });
  }
  done = () => this.send({ type: "done" });
  say = (text: string) => this.send({ type: "text", text });
  retry = () => this.send({ type: "retry" });
  end = () => this.send({ type: "end" });
  setInterrupt = (on: boolean) => this.set({ canInterrupt: on });
  setTyping = (on: boolean) => this.set({ typing: on });
  mute(on: boolean): void {
    this.set({ muted: on, hearing: false });
    this.send({ type: "mute", on });
  }
  pause(): void {
    void this.player.hold();
    this.send({ type: "pause" });
  }
  resume(): void {
    void this.player.release();
    this.send({ type: "resume" });
  }

  /** Seconds left right now. The clock only runs once the interview has started. */
  left(): number {
    const { remaining, at, phase, started } = this.state;
    const running = started && !["paused", "ready", "connecting", "preparing", "ended", "stuck"].includes(phase);
    return Math.max(0, remaining - (running ? (performance.now() - at) / 1000 : 0));
  }

  close(): void {
    this.closed = true;
    clearTimeout(this.timer);
    cancelAnimationFrame(this.frame);
    this.ws?.close();
    this.mic.close();
    this.player.close();
  }
}

/** Adds an answer. When it only continues the last one (they paused, we replied too soon and
 * they went on), it replaces it, along with the reaction that got in between. */
export function withAnswer(lines: Line[], text: string, newId: () => string): Line[] {
  const at = lines.findLastIndex((l) => l.who === "USER");
  const last = lines[at];
  if (last && text.startsWith(last.text) && text.length > last.text.length) return [...lines.slice(0, at), { ...last, text }];
  return [...lines, { id: newId(), who: "USER", text }];
}
