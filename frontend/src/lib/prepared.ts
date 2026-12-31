import { useState } from "react";

const KEY = "prepared";

/** Which questions someone feels ready for. Kept in this browser, so it works without an account. */
function read(): Record<string, string[]> {
  try {
    const kept = JSON.parse(localStorage.getItem(KEY) ?? "{}") as unknown;
    return kept && typeof kept === "object" ? (kept as Record<string, string[]>) : {};
  } catch {
    return {};
  }
}

export function usePrepared() {
  const [all, setAll] = useState(read);
  const of = (set: string) => (Array.isArray(all[set]) ? all[set] : []);
  const toggle = (set: string, topic: string) => {
    const now = of(set);
    const next = { ...all, [set]: now.includes(topic) ? now.filter((t) => t !== topic) : [...now, topic] };
    setAll(next);
    try {
      localStorage.setItem(KEY, JSON.stringify(next));
    } catch {
      // Private windows may refuse. The ticks then last until the page is closed.
    }
  };
  return { of, toggle };
}
