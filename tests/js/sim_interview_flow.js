// Simulated interviews (fake DOM, fake fetch, fake microphone) that drive the real voice.js through
// the end-of-interview rules. Run: node tests/js/sim_interview_flow.js
//
// Rules being checked (a 60 s interview, wrap-up window 20 s):
//   * 20 s left: the interviewer cuts in with the wrap-up warning, even mid-answer (answer saved first).
//   * Time up while you are answering: you are NOT cut off. You finish and click Stop, then the
//     interviewer concludes ("closing"), then the interview ends.
//   * A very long answer is cut off politely after the grace period ("time_up").
//   * Time up while nothing is in progress: conclude straight away ("time_up").
//   * Time up while the interviewer is speaking: it finishes, then concludes ("time_up").
const assert = require("assert");
const path = require("path");
const U = require(path.join(__dirname, "../../app/static/js/voice-utils.js"));
const VOICE_JS = path.join(__dirname, "../../app/static/js/voice.js");
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const WAV = Buffer.concat([Buffer.alloc(44), Buffer.alloc(4410)]).toString("base64");
const realSetInterval = global.setInterval;

async function scenario(name, opts, driver) {
  const calls = [];
  const mkEl = (id) => {
    const el = { id, style: {}, dataset: {}, textContent: "", children: [], scrollTop: 0, scrollHeight: 0,
      classList: { add() {}, remove() {}, toggle() {} },
      addEventListener(t, f) { (el._h ||= {})[t] = f; }, append(...c) { el.children.push(...c); },
      appendChild(c) { el.children.push(c); return c; }, remove() {},
      querySelectorAll() { return el.children.filter((c) => String(c.className || "").includes("user")); } };
    return el;
  };
  const ids = ["orb", "orb-label", "error-box", "timer", "transcript", "ai-audio", "wrap-banner", "start-btn", "record-btn",
    "end-btn", "start-controls", "answer-controls", "live-controls", "ended-panel", "ended-title", "ended-summary",
    "eval-status", "report-link", "interview-root"];
  const els = Object.fromEntries(ids.map((i) => [i, mkEl(i)]));
  const audio = els["ai-audio"];
  let plays = 0, tickFn = null, domReady = null;
  audio.paused = true;
  audio.pause = () => { audio.paused = true; };
  audio.play = () => {
    plays += 1; audio.paused = false; audio.duration = 1; audio.currentTime = 0;
    if (!(opts.holdFirstAudio && plays === 1)) setTimeout(() => audio.onended && audio.onended(), 40);
    return Promise.resolve();
  };

  global.document = { getElementById: (i) => els[i], createElement: () => mkEl("x"), cookie: "",
    addEventListener: (t, f) => { if (t === "DOMContentLoaded") domReady = f; } };
  global.window = { VoiceUtils: U, INTERVIEW_ID: "iv1", INTERVIEW_DURATION_SECONDS: 60, WRAP_UP_SECONDS: 20,
    GRACE_SECONDS: opts.graceSeconds || 120, isSecureContext: true, addEventListener() {} };
  global.URL = { createObjectURL: () => "blob:x", revokeObjectURL() {} };
  global.Blob = class { constructor() { this.size = 99999; } };
  global.FormData = class { append() {} };
  global.requestAnimationFrame = () => 0;
  global.cancelAnimationFrame = () => {};
  global.confirm = () => true;
  global.AbortController = class { constructor() { this.signal = {}; } abort() {} };
  Object.defineProperty(global, "navigator", { configurable: true, value: { sendBeacon() {},
    mediaDevices: { getUserMedia: async () => ({ getTracks: () => [{ stop() {} }] }) } } });
  global.MediaRecorder = class {
    static isTypeSupported() { return true; }
    constructor() { this.state = "inactive"; }
    start() { this.state = "recording"; setTimeout(() => this.ondataavailable && this.ondataavailable({ data: { size: 8000 } }), 5); }
    stop() { this.state = "inactive"; setTimeout(() => this.onstop && this.onstop(), 5); }
  };
  global.fetch = async (url, o = {}) => {
    const tail = url.replace("/api/interviews/iv1/", "");
    if (tail === "interrupt") calls.push("interrupt:" + JSON.parse(o.body).kind);
    else if (tail === "end") calls.push("end:" + JSON.parse(o.body).status);
    else if (tail !== "partial-transcript" && tail !== "evaluation-status") calls.push(tail);
    if (tail === "ai-turn") {
      const body = JSON.stringify({ type: "sentence", text: "Hello there, welcome.", audio: WAV }) + "\n" +
                   JSON.stringify({ type: "done", text: "x", wrap_up: false }) + "\n";
      let sent = false;
      return { ok: true, body: { getReader: () => ({ read: async () => (sent ? { done: true } : (sent = true, { value: new TextEncoder().encode(body), done: false })) }) } };
    }
    if (tail === "interrupt") {
      const kind = JSON.parse(o.body).kind;
      return { ok: true, headers: { get: () => Buffer.from(`Interruption ${kind}.`).toString("base64") }, arrayBuffer: async () => Buffer.from(WAV, "base64").buffer.slice(0) };
    }
    if (tail === "user-turn") return { ok: true, json: async () => ({ text: "I built a web app for restaurants." }) };
    if (tail === "evaluation-status") return { ok: true, json: async () => ({ status: "COMPLETED" }) };
    return { ok: true, json: async () => ({ ok: true }) };
  };
  global.setInterval = (fn, ms) => { if (ms === 1000) { tickFn = fn; return 1; } const h = realSetInterval(fn, ms); h.unref && h.unref(); return h; };
  global.clearInterval = (id) => { if (id !== 1 && id) clearTimeout(id); };

  delete require.cache[require.resolve(VOICE_JS)];
  require(VOICE_JS);
  domReady();
  const ctl = {
    els, calls, sleep,
    click: (id) => els[id]._h.click(),
    tick: (n) => { for (let i = 0; i < n; i++) tickFn(); },
    finishAudio: () => audio.onended && audio.onended(),
  };
  await driver(ctl);
  console.log(`  ok  ${name}\n      ${calls.join("  >  ")}`);
}

(async () => {
  const startAndSpeak = async (c) => { await c.click("start-btn"); await c.sleep(150); };
  const warnedMidAnswer = async (c) => {              // answering when the 20 s warning fires
    await c.click("record-btn"); await c.sleep(30);
    c.tick(40); await c.sleep(300);
    assert.deepStrictEqual(c.calls, ["ai-turn", "user-turn", "interrupt:wrap_up"], "warning must save your answer first, then play");
  };

  await scenario("1. time up while you are answering: you finish, then the interviewer concludes", {}, async (c) => {
    await startAndSpeak(c);
    await warnedMidAnswer(c);
    await c.click("record-btn"); await c.sleep(30);           // keep answering after the warning
    assert.strictEqual(c.els["orb"].dataset.state, "listening");
    c.tick(20); await c.sleep(250);                           // the clock reaches zero mid-answer
    assert.deepStrictEqual(c.calls, ["ai-turn", "user-turn", "interrupt:wrap_up"], "must NOT cut you off at zero");
    assert.strictEqual(c.els["wrap-banner"].style.display, "block", "tells you to finish your answer");
    assert.strictEqual(c.els["orb"].dataset.state, "listening", "still listening to you");
    await c.click("record-btn"); await c.sleep(500);          // you finish and press Stop
    assert.deepStrictEqual(c.calls, ["ai-turn", "user-turn", "interrupt:wrap_up", "user-turn", "interrupt:closing", "end:TIME_EXPIRED"]);
    assert.strictEqual(c.els["ended-title"].textContent, "Time's up");
  });

  await scenario("2. a very long answer is cut off politely after the grace period", { graceSeconds: 0.15 }, async (c) => {
    await startAndSpeak(c);
    await warnedMidAnswer(c);
    await c.click("record-btn"); await c.sleep(30);
    c.tick(20); await c.sleep(700);                           // never presses Stop
    assert.deepStrictEqual(c.calls, ["ai-turn", "user-turn", "interrupt:wrap_up", "user-turn", "interrupt:time_up", "end:TIME_EXPIRED"]);
  });

  await scenario("3. time up while nothing is in progress: conclude straight away", {}, async (c) => {
    await startAndSpeak(c);
    c.tick(40); await c.sleep(300);
    assert.deepStrictEqual(c.calls, ["ai-turn", "interrupt:wrap_up"]);
    c.tick(20); await c.sleep(400);
    assert.deepStrictEqual(c.calls, ["ai-turn", "interrupt:wrap_up", "interrupt:time_up", "end:TIME_EXPIRED"]);
  });

  await scenario("4. time up while the interviewer is speaking: it finishes, then concludes", { holdFirstAudio: true }, async (c) => {
    await startAndSpeak(c);                                   // first sentence is still playing
    c.tick(60); await c.sleep(150);
    assert.deepStrictEqual(c.calls, ["ai-turn"], "the interviewer is not cut off mid-sentence");
    c.finishAudio(); await c.sleep(500);
    assert.deepStrictEqual(c.calls, ["ai-turn", "interrupt:time_up", "end:TIME_EXPIRED"]);
  });

  console.log("INTERVIEW FLOW SIMULATIONS OK");
  process.exit(0);
})().catch((e) => { console.error("FAIL:", e.message); process.exit(1); });
