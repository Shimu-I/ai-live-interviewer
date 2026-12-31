/** How much of a line has been said, guessed from word lengths: longer words take longer. */
export function wordsSaid(text: string, fraction: number): string {
  const words = text.split(" ");
  const total = words.reduce((n, w) => n + w.length + 1, 0);
  // A touch ahead of the voice: reading along feels late otherwise.
  const target = Math.max(0, fraction) * total + 3;
  let used = 0;
  let count = 0;
  for (const word of words) {
    if (used >= target) break;
    used += word.length + 1;
    count++;
  }
  return words.slice(0, fraction >= 1 ? words.length : count).join(" ");
}

export function clock(seconds: number): string {
  const s = Math.max(0, Math.round(seconds));
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}

export function toBytes(base64: string): ArrayBuffer {
  const raw = atob(base64);
  const bytes = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
  return bytes.buffer;
}
