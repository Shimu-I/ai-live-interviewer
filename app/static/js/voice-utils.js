// Small pure helpers for the live interview page (kept separate so they can be
// unit tested in Node: `node tests/js/test_voice_utils.js`).
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.VoiceUtils = factory();
})(typeof self !== "undefined" ? self : this, function () {
  function base64ToBytes(b64) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return bytes;
  }

  function base64ToUtf8(b64) {
    return new TextDecoder("utf-8").decode(base64ToBytes(b64 || ""));
  }

  // Length of a PCM WAV file in seconds, read from its header.
  function wavDurationSeconds(bytes) {
    if (!bytes || bytes.length < 44) return 0;
    const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const channels = dv.getUint16(22, true);
    const sampleRate = dv.getUint32(24, true);
    const bits = dv.getUint16(34, true);
    if (!channels || !sampleRate || !bits) return 0;
    return (bytes.length - 44) / (sampleRate * channels * (bits / 8));
  }

  // For each word, the fraction (0..1) of the sentence's audio at which it
  // starts being spoken, estimated from character counts.
  function wordStarts(words) {
    const lens = words.map((w) => w.length + 1);
    const total = lens.reduce((a, b) => a + b, 0) || 1;
    let acc = 0;
    return lens.map((l) => {
      const start = acc / total;
      acc += l;
      return start;
    });
  }

  // How many words should be visible at a given playback progress (0..1).
  function revealCount(starts, progress) {
    let n = 0;
    for (const s of starts) {
      if (s <= progress) n++;
      else break;
    }
    return n;
  }

  function sameWords(a, b) {
    return a.length === b.length && a.every((w, i) => w === b[i]);
  }

  // One animation step toward `target`: words that no longer match the new
  // draft are dropped, then the next word is added.
  function stepWords(shown, target) {
    let k = 0;
    while (k < shown.length && k < target.length && shown[k] === target[k]) k++;
    const next = shown.slice(0, k);
    if (next.length < target.length) next.push(target[next.length]);
    return next;
  }

  return { base64ToBytes, base64ToUtf8, wavDurationSeconds, wordStarts, revealCount, sameWords, stepWords };
});
