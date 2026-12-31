import { useQuery, type QueryClient } from "@tanstack/react-query";
import { BriefcaseBusiness, Check, FileUp, FileUser, X } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";
import { api } from "../api/client";
import type { Topic } from "../api/types";

type Source = Topic["source"];
const SHORTEST = 60;            // characters; less than that has nothing to pick from

const search = (source: Source, text: string, role: string) => ({
  queryKey: ["topics", source, role.trim(), text.trim()],
  queryFn: () => api.topics({ source, text: text.trim(), job_role: role.trim() }),
  staleTime: Infinity,
  retry: false,
});

/** The topics for a text that may only just have been pasted. Waits for a search that is still running. */
export async function topicsOf(client: QueryClient, source: Source, text: string, role: string): Promise<Topic[]> {
  if (text.trim().length < SHORTEST) return [];
  return client.fetchQuery(search(source, text, role)).catch(() => []);
}

/** What the interviewer will ask about, looked up a moment after the typing stops. */
export function useTopics(source: Source, text: string, role: string) {
  const [settled, setSettled] = useState({ text: "", role: "" });
  useEffect(() => {
    const t = setTimeout(() => setSettled({ text, role }), 1200);
    return () => clearTimeout(t);
  }, [text, role]);
  const enabled = settled.text.trim().length >= SHORTEST && settled.role.trim().length >= 2;
  const found = useQuery({ ...search(source, settled.text, settled.role), enabled });
  const current = text === settled.text && enabled;
  return { topics: current ? (found.data ?? []) : [], looking: text.trim().length >= SHORTEST && role.trim().length >= 2 && (!current || found.isFetching), failed: current && found.isError };
}

const LOOKS = {
  resume: { label: "Your resume", hint: "Or paste the text here", icon: <FileUser />, from: "From your resume" },
  job: { label: "Job description", hint: "Or paste the job ad here", icon: <BriefcaseBusiness />, from: "From the job description" },
} as const;

/** One paper: upload it, drop it here or paste it, and see what the interviewer takes from it. */
export function Paper({ source, value, max, set, found, left, leave }: {
  source: Source; value: string; max: number; set: (v: string) => void;
  found: ReturnType<typeof useTopics>; left: Set<string>; leave: (topic: string) => void;
}) {
  const { label, hint, icon, from } = LOOKS[source];
  const id = useId();
  const file = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const [reading, setReading] = useState(false);
  const [error, setError] = useState("");
  const words = value.trim() ? value.trim().split(/\s+/).length : 0;
  const shown = found.topics.filter((t) => !left.has(t.topic));

  const read = async (f?: File) => {
    if (!f) return;
    setError("");
    if (f.size > 5 * 1024 * 1024) return setError("That file is over 5 MB. Try a smaller one, or paste the text.");
    setReading(true);
    try {
      set((await api.readDocument(new Blob([f]))).text.slice(0, max));
    } catch (e) {
      setError((e as Error).message);
    }
    setReading(false);
  };

  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { if (e.dataTransfer.files.length) { e.preventDefault(); void read(e.dataTransfer.files[0]); } setOver(false); }}
      className={`flex flex-col rounded-2xl border-2 p-4 transition ${over ? "border-brand bg-tint" : words ? "border-brand" : "border-dashed border-line"}`}
    >
      <div className="mb-3 flex items-center gap-3">
        <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-tint text-brand-strong [&_svg]:size-5.5" aria-hidden="true">{icon}</span>
        <label htmlFor={id} className="min-w-0 flex-1 font-bold">{label}</label>
        {words > 0 && <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-tint px-2.5 py-0.5 text-xs font-bold text-brand-strong"><Check className="size-3.5" aria-hidden="true" />{words} words</span>}
      </div>
      <input ref={file} type="file" accept=".pdf,.docx,.txt,.md" aria-label={`File with ${label.toLowerCase()}`} className="hidden" onChange={(e) => { void read(e.target.files?.[0]); e.target.value = ""; }} />
      <button type="button" disabled={reading} onClick={() => file.current?.click()} aria-label={`Upload ${label.toLowerCase()}`} className="flex h-11 items-center justify-center gap-2 rounded-xl bg-sunken font-bold text-brand-strong transition hover:bg-brand hover:text-on-brand">
        {reading ? <span className="size-4 animate-spin rounded-full border-2 border-current border-r-transparent" /> : <FileUp className="size-4.5" aria-hidden="true" />}{reading ? "Reading" : "Upload PDF, Word or text"}
      </button>
      <textarea id={id} value={value} onChange={(e) => { set(e.target.value); setError(""); }} maxLength={max} rows={words ? 4 : 3} placeholder={hint} className="mt-2.5 w-full resize-y rounded-xl border border-line bg-page p-3.5 outline-none focus:border-brand focus:ring-3 focus:ring-brand/20" />
      {error && <p role="alert" className="mt-2 text-sm font-semibold text-bad">{error}</p>}
      <div aria-live="polite">
        {found.looking && <p className="mt-3 flex items-center gap-2 text-sm text-muted"><span className="size-4 shrink-0 animate-spin rounded-full border-2 border-brand border-r-transparent" />Picking out what to ask</p>}
        {found.failed && <p className="mt-3 text-sm text-muted">The topics couldn't be picked out, but the interviewer will still read this.</p>}
        {shown.length > 0 && (
          <>
            <p className="mt-3 mb-2 text-sm font-semibold">The interviewer can ask about</p>
            <ul aria-label={from} className="grid gap-2">
              {shown.map((t) => (
                <li key={t.topic} className="flex items-start gap-2 rounded-xl bg-tint py-2 pr-1.5 pl-3">
                  <span className="min-w-0 flex-1"><strong className="block leading-snug first-letter:uppercase">{t.topic}</strong><span className="line-clamp-2 text-sm text-muted">{t.quote}</span></span>
                  <button type="button" onClick={() => leave(t.topic)} aria-label={`Leave out ${t.topic}`} title="Leave this out" className="grid size-8 shrink-0 place-items-center rounded-full text-muted transition hover:bg-surface hover:text-ink"><X className="size-4" /></button>
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
    </div>
  );
}
