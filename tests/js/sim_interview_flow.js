// Simulated interview (fake DOM/fetch): wrap-up warning and time-up cutoff while the candidate is mid-answer.
// Run: node tests/js/sim_interview_flow.js
// Drives voice.js in Node with a fake DOM to check the wrap-up / time-up flow.
const fs = require("fs");
const U = require(require("path").join(__dirname, "../../app/static/js/voice-utils.js"));
const calls = [];
let now = 0;
const timers = [];
const mkEl = (id) => { const el = { id, style: {}, dataset: {}, textContent: "", children: [], classList: { add() {}, remove() {}, toggle() {} },
  addEventListener(t, f) { (el._h ||= {})[t] = f; }, append(...c) { el.children.push(...c); }, appendChild(c) { el.children.push(c); return c; },
  querySelectorAll() { return el.children.filter((c) => (c.className || "").includes("user")); }, remove() {}, scrollTop: 0, scrollHeight: 0 }; return el; };
const els = {}; ["orb","orb-label","error-box","timer","transcript","ai-audio","wrap-banner","start-btn","record-btn","end-btn","start-controls","answer-controls","live-controls","ended-panel","ended-title","ended-summary","eval-status","report-link","interview-root"].forEach((i) => els[i] = mkEl(i));
els["ai-audio"].paused = true; els["ai-audio"].pause = () => { els["ai-audio"].paused = true; };
els["ai-audio"].play = () => { els["ai-audio"].paused = false; els["ai-audio"].duration = 1; els["ai-audio"].currentTime = 0;
  setTimeout(() => els["ai-audio"].onended && els["ai-audio"].onended(), 50); return Promise.resolve(); };
let domReady; 
global.document = { getElementById: (i) => els[i], createElement: () => mkEl("x"), addEventListener: (t, f) => { if (t === "DOMContentLoaded") domReady = f; }, cookie: "" };
global.window = { VoiceUtils: U, INTERVIEW_ID: "iv1", INTERVIEW_DURATION_SECONDS: 60, WRAP_UP_SECONDS: 20, isSecureContext: true, addEventListener() {} };
global.URL = { createObjectURL: () => "blob:x", revokeObjectURL() {} };
global.Blob = class { constructor(p) { this.size = 99999; } };
global.requestAnimationFrame = () => 0; global.cancelAnimationFrame = () => {};
global.confirm = () => true;
Object.defineProperty(global, 'navigator', { configurable: true, value: { sendBeacon() {}, mediaDevices: { getUserMedia: async () => ({ getTracks: () => [{ stop() {} }] }) } } });
global.MediaRecorder = class { static isTypeSupported() { return true; } constructor() { this.state = "inactive"; }
  start() { this.state = "recording"; setTimeout(() => this.ondataavailable && this.ondataavailable({ data: { size: 8000 } }), 10); }
  stop() { this.state = "inactive"; setTimeout(() => this.onstop && this.onstop(), 10); } };
global.FormData = class { append() {} };
global.AbortController = class { constructor() { this.signal = {}; } abort() { this.aborted = true; } };
const wav = Buffer.concat([Buffer.alloc(44), Buffer.alloc(4410)]).toString("base64");
global.fetch = async (url, opts = {}) => {
  calls.push(url.replace("/api/interviews/iv1/", ""));
  if (url.endsWith("/ai-turn")) {
    const body = JSON.stringify({ type: "sentence", text: "Hello there, welcome.", audio: wav }) + "\n" + JSON.stringify({ type: "done", text: "x", wrap_up: false }) + "\n";
    let sent = false;
    return { ok: true, body: { getReader: () => ({ read: async () => sent ? { done: true } : (sent = true, { value: new TextEncoder().encode(body), done: false }) }) } };
  }
  if (url.endsWith("/interrupt")) {
    const kind = JSON.parse(opts.body).kind;
    return { ok: true, headers: { get: () => Buffer.from(kind === "time_up" ? "Sorry, out of time." : "Wrap up now.").toString("base64") }, arrayBuffer: async () => Buffer.from(wav, "base64").buffer.slice(0) };
  }
  if (url.endsWith("/end")) return { ok: true, json: async () => ({ ok: true }) };
  if (url.endsWith("/evaluation-status")) return { ok: true, json: async () => ({ status: "COMPLETED" }) };
  if (url.endsWith("/user-turn")) return { ok: true, json: async () => ({ text: "I built a web app for restaurants." }) };
  return { ok: true, json: async () => ({ text: "" }) };
};
let fakeNow = 0; const realSetInterval = global.setInterval;
// virtual 1-second ticks: capture the 1000ms interval used by the timer
let tickFn = null;
global.setInterval = (fn, ms) => { if (ms === 1000) { tickFn = fn; return 1; } return realSetInterval(fn, ms); };
global.clearInterval = () => {};
require(require("path").join(__dirname, "../../app/static/js/voice.js"));

require(require("path").join(__dirname, "../../app/static/js/voice.js"));
domReady();
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  await els["start-btn"]._h.click();  await sleep(250);            // AI greets; timer starts
  await els["record-btn"]._h.click(); await sleep(50);              // candidate starts answering
  console.log("recording started; orb =", els["orb"].dataset.state);
  for (let s = 0; s < 40; s++) tickFn();                            // reach 20 s left WHILE answering
  await sleep(500);
  console.log("after wrap-up threshold:", calls.filter((c) => c !== "partial-transcript").join(", "));
  const i1 = calls.indexOf("user-turn"), i2 = calls.indexOf("interrupt");
  if (!(i1 >= 0 && i2 > i1)) { console.error("FAIL: partial answer must be saved BEFORE the interruption"); process.exit(1); }
  await els["record-btn"]._h.click(); await sleep(50);              // candidate keeps going after the warning
  for (let s = 0; s < 25; s++) tickFn();                            // run out of time WHILE answering
  await sleep(700);
  const seq = calls.filter((c) => c !== "partial-transcript");
  console.log("full sequence:", seq.join(", "));
  const expected = ["ai-turn", "user-turn", "interrupt", "user-turn", "interrupt", "end"];
  if (JSON.stringify(seq.slice(0, 6)) !== JSON.stringify(expected)) { console.error("FAIL: expected", expected.join(", ")); process.exit(1); }
  if (els["ended-title"].textContent !== "Time's up") { console.error("FAIL: title"); process.exit(1); }
  console.log("MID-ANSWER INTERRUPTION OK");
  process.exit(0);
})();
