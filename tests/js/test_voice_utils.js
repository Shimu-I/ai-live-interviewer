const assert = require("assert");
const U = require("../../app/static/js/voice-utils.js");

// wav duration: 44-byte header + 1 second of 16-bit mono at 22050 Hz
function makeWav(seconds, rate = 22050) {
  const data = rate * 2 * seconds;
  const bytes = new Uint8Array(44 + data);
  const dv = new DataView(bytes.buffer);
  dv.setUint16(22, 1, true);
  dv.setUint32(24, rate, true);
  dv.setUint16(34, 16, true);
  return bytes;
}
assert.strictEqual(U.wavDurationSeconds(makeWav(1)), 1);
assert.strictEqual(Math.round(U.wavDurationSeconds(makeWav(2.5)) * 10) / 10, 2.5);
assert.strictEqual(U.wavDurationSeconds(new Uint8Array(10)), 0);

// base64 helpers (incl. UTF-8)
const b64 = Buffer.from("héllo — wörld", "utf8").toString("base64");
assert.strictEqual(U.base64ToUtf8(b64), "héllo — wörld");
assert.deepStrictEqual(Array.from(U.base64ToBytes(Buffer.from([1, 2, 3]).toString("base64"))), [1, 2, 3]);

// word reveal: first word shows immediately, all words by the end, monotonic
const words = "Tell me about the hardest bug you fixed".split(" ");
const starts = U.wordStarts(words);
assert.strictEqual(starts[0], 0);
assert.ok(starts.every((s, i) => i === 0 || s > starts[i - 1]));
assert.strictEqual(U.revealCount(starts, 0), 1);
assert.strictEqual(U.revealCount(starts, 0.999), words.length);
let prev = 0;
for (let p = 0; p <= 1; p += 0.05) {
  const n = U.revealCount(starts, p);
  assert.ok(n >= prev, "reveal count never goes backwards");
  prev = n;
}
// longer words take longer: "hardest" (7 chars) starts later than its index fraction of 1/8 words
assert.ok(starts[5] > 5 / 8 - 0.2);

// live user text: grows word by word, rewrites revised words
let shown = [];
const draft1 = ["I", "built", "a", "web"];
for (let i = 0; i < 4; i++) shown = U.stepWords(shown, draft1);
assert.deepStrictEqual(shown, draft1);
assert.ok(U.sameWords(shown, draft1));
const draft2 = ["I", "built", "an", "app", "for", "orders"];       // "a web" revised to "an app ..."
shown = U.stepWords(shown, draft2);                                  // drops "a web", adds "an"
assert.deepStrictEqual(shown, ["I", "built", "an"]);
for (let i = 0; i < 5; i++) shown = U.stepWords(shown, draft2);
assert.deepStrictEqual(shown, draft2);
// target shorter than shown -> truncated
assert.deepStrictEqual(U.stepWords(["a", "b", "c"], ["a", "b"]), ["a", "b"]);
assert.deepStrictEqual(U.stepWords([], []), []);

console.log("voice-utils: all JS tests passed");
