import { beforeEach, describe, expect, it, vi } from "vitest";
import { LiveInterview, withAnswer, type Line } from "./live";
import { clock, wordsSaid } from "./words";

class FakeSocket {
  static OPEN = 1;
  static last: FakeSocket;
  readyState = 1;
  sent: unknown[] = [];
  onopen?: () => void;
  onmessage?: (e: { data: string }) => void;
  onclose?: (e: { code: number }) => void;
  constructor(readonly url: string) {
    FakeSocket.last = this;
  }
  send(data: unknown) {
    this.sent.push(typeof data === "string" ? JSON.parse(data) : data);
  }
  close() {}
  push(event: object) {
    this.onmessage?.({ data: JSON.stringify(event) });
  }
}

const say = (turn: number, line: number, text: string) => ({ type: "say", turn, line, text, seconds: 1, audio: "" });

describe("a live interview in the browser", () => {
  let live: LiveInterview;
  let ws: FakeSocket;
  beforeEach(() => {
    vi.useFakeTimers();
    vi.stubGlobal("WebSocket", FakeSocket);
    live = new LiveInterview("i1", 600);
    live.connect();
    ws = FakeSocket.last;
    ws.onopen?.();
  });

  it("plays a turn, reports it, and shows the words", async () => {
    ws.push({ type: "ready" });
    expect(live.state.phase).toBe("ready");
    ws.push({ type: "state", state: "speaking", remaining: 600 });
    ws.push(say(1, 0, "Hello there."));
    ws.push(say(1, 1, "What do you do?"));
    ws.push({ type: "say_end", turn: 1 });
    await vi.advanceTimersByTimeAsync(50);
    expect(ws.sent).toEqual([
      { type: "playing", turn: 1, line: 0 }, { type: "playing", turn: 1, line: 1 }, { type: "played", turn: 1 },
    ]);
    expect(live.state.lines).toEqual([{ id: "t1", who: "AI", text: "Hello there. What do you do?" }]);
  });

  it("sends the microphone only when it should be heard", () => {
    const hear = () => live.mic.onPiece?.(new ArrayBuffer(8));
    const count = () => ws.sent.filter((m) => m instanceof ArrayBuffer).length;
    hear();
    expect(count()).toBe(0);
    ws.push({ type: "state", state: "speaking", remaining: 600 });
    hear();
    expect(count()).toBe(1);
    live.setInterrupt(false);
    hear();
    expect(count()).toBe(1);
    ws.push({ type: "state", state: "listening", remaining: 600 });
    hear();
    live.mute(true);
    hear();
    expect(count()).toBe(2);
  });

  it("reconnects after a drop, but not when told to stay away", () => {
    ws.onclose?.({ code: 1006 });
    expect(live.state.phase).toBe("lost");
    vi.advanceTimersByTime(600);
    expect(FakeSocket.last).not.toBe(ws);
    const second = FakeSocket.last;
    second.onclose?.({ code: 4409 });
    vi.advanceTimersByTime(20000);
    expect(FakeSocket.last).toBe(second);
    expect(live.state.error).toContain("another tab");
  });

  it("runs the clock only while the interview is going", () => {
    expect(live.left()).toBe(600);
    vi.advanceTimersByTime(5000);
    expect(live.left()).toBe(600);
    ws.push({ type: "started", remaining: 600 });
    ws.push({ type: "state", state: "listening", remaining: 600 });
    vi.advanceTimersByTime(5000);
    expect(Math.round(live.left())).toBe(595);
    ws.push({ type: "state", state: "paused", remaining: 595 });
    vi.advanceTimersByTime(5000);
    expect(live.left()).toBe(595);
  });

  it("keeps the result when it ends", () => {
    ws.push({ type: "ended", status: "COMPLETED", seconds: 300 });
    ws.onclose?.({ code: 1000 });
    expect(live.state).toMatchObject({ phase: "ended", ended: { status: "COMPLETED", seconds: 300 }, error: null });
  });
});

describe("transcript", () => {
  const lines: Line[] = [{ id: "t1", who: "AI", text: "What do you do?" }, { id: "l1", who: "USER", text: "I teach." }, { id: "t2", who: "AI", text: "Okay." }];
  it("extends an answer that went on", () => {
    expect(withAnswer(lines, "I teach. And I write.", () => "x").map((l) => l.text)).toEqual(["What do you do?", "I teach. And I write."]);
  });
  it("adds a new answer", () => {
    expect(withAnswer(lines, "For ten years.", () => "x")).toHaveLength(4);
  });
  it("shows words in step with the voice", () => {
    expect(wordsSaid("one two three four", 0)).toBe("one");
    expect(wordsSaid("one two three four", 1)).toBe("one two three four");
    expect(wordsSaid("one two three four", 0.5).split(" ").length).toBeLessThan(4);
  });
  it("formats the clock", () => {
    expect([clock(65), clock(0), clock(-3), clock(600)]).toEqual(["01:05", "00:00", "00:00", "10:00"]);
  });
});
