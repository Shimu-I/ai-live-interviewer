import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowRight, Check, Play, Search, Square } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { api } from "../api/client";
import type { InterviewIn } from "../api/types";
import { Button, Card, Choice, Loading, Notice } from "../components/ui";
import { useOptions, useTitle } from "../lib/hooks";

type Kind = NonNullable<InterviewIn["interview_type"]>;
type Level = NonNullable<InterviewIn["difficulty"]>;
const KINDS: { value: Kind; label: string; hint: string }[] = [
  { value: "MIXED", label: "Mixed", hint: "Some of everything, like most first interviews." },
  { value: "TECHNICAL", label: "Technical", hint: "How deep you go in the subject itself." },
  { value: "BEHAVIORAL", label: "Behavioural", hint: "Stories about how you handled real situations." },
  { value: "HR", label: "HR", hint: "Motivation, fit and what you're looking for." },
];
const LEVELS: { value: Level; label: string; hint: string }[] = [
  { value: "ADAPTIVE", label: "Adaptive", hint: "Gets harder when you do well and easier when you're stuck." },
  { value: "EASY", label: "Easy", hint: "Friendly questions to warm up." },
  { value: "MEDIUM", label: "Medium", hint: "A typical interview." },
  { value: "HARD", label: "Hard", hint: "Expect to be pushed on details." },
];

export default function Setup() {
  useTitle("New interview");
  const go = useNavigate();
  const [params] = useSearchParams();
  const options = useOptions();
  const health = useQuery({ queryKey: ["health"], queryFn: api.health, staleTime: 10_000 });
  const [role, setRole] = useState(params.get("role") ?? "");
  const [level, setLevel] = useState("Junior");
  const [kind, setKind] = useState<Kind>("MIXED");
  const [difficulty, setDifficulty] = useState<Level>("ADAPTIVE");
  const [minutes, setMinutes] = useState(10);
  const [who, setWho] = useState("maya");
  const [job, setJob] = useState("");
  const [resume, setResume] = useState("");
  const create = useMutation({ mutationFn: api.create, onSuccess: (i) => go(`/interviews/${i.id}`) });

  const shown = useMemo(() => {
    const roles = options.data?.roles ?? [];
    const q = role.trim().toLowerCase();
    if (!q || roles.some((r) => r.title.toLowerCase() === q)) return roles;
    return roles.filter((r) => `${r.title} ${r.group} ${r.blurb}`.toLowerCase().includes(q));
  }, [options.data, role]);

  if (options.isPending) return <Loading />;
  if (options.isError) return <Notice>{options.error.message}</Notice>;
  const groups = [...new Set(shown.map((r) => r.group))];
  const h = health.data;

  return (
    <form
      className="mx-auto grid max-w-3xl grid-cols-1 gap-5"
      onSubmit={(e) => {
        e.preventDefault();
        create.mutate({ job_role: role, experience_level: level, interview_type: kind, difficulty, minutes, interviewer: who, job_description: job, resume_text: resume });
      }}
    >
      <h1 className="text-3xl font-extrabold">Set up your interview</h1>
      {h && !h.ready && <Notice tone="warn"><strong>The interviewer isn't ready yet.</strong> {[h.model, h.hearing].filter((c) => !c.ok).map((c) => c.detail).join(" ")}</Notice>}

      <Card title="Which role?">
        <label className="relative block">
          <span className="sr-only">Role</span>
          <Search className="pointer-events-none absolute top-3.5 left-4 size-5 text-muted" aria-hidden="true" />
          <input value={role} onChange={(e) => setRole(e.target.value)} required minLength={2} maxLength={80} placeholder="Search, or type any other role" className="h-12 w-full rounded-xl border border-line bg-page pr-4 pl-12 outline-none focus:border-brand focus:ring-3 focus:ring-brand/20" />
        </label>
        {groups.map((g) => (
          <div key={g} className="mt-5">
            <h3 className="mb-2 text-sm font-semibold text-muted">{g}</h3>
            <div className="flex flex-wrap gap-2">
              {shown.filter((r) => r.group === g).map((r) => {
                const on = r.title === role;
                return (
                  <button key={r.title} type="button" title={r.blurb} aria-pressed={on} onClick={() => setRole(on ? "" : r.title)} className={`inline-flex items-center gap-1.5 rounded-full border px-4 py-2 text-sm font-semibold transition ${on ? "border-brand bg-brand text-on-brand" : "border-line bg-surface hover:border-brand"}`}>
                    {on && <Check className="size-4" aria-hidden="true" />}{r.title}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
        {shown.length === 0 && <p className="mt-4 text-sm text-muted">Not on the list, and that's fine. The questions will be general ones about your work as "{role}".</p>}
      </Card>

      <Card title="What kind of interview?">
        <div className="grid gap-6">
          <Choice name="kind" legend="Type" value={kind} options={KINDS} onChange={setKind} />
          <Choice name="difficulty" legend="Difficulty" value={difficulty} options={LEVELS} onChange={setDifficulty} />
          <Choice name="level" legend="Your level" value={level} options={options.data.levels.map((l) => ({ value: l, label: l }))} onChange={setLevel} />
          <Choice name="minutes" legend="Length" value={minutes} options={options.data.durations.filter((d) => d <= options.data.max_minutes).map((d) => ({ value: d, label: `${d} min` }))} onChange={setMinutes} />
        </div>
      </Card>

      <Card title="Who interviews you?">
        <div className="grid gap-3 sm:grid-cols-2">
          {options.data.interviewers.map((i) => (
            <Voice key={i.id} id={i.id} name={i.name} style={i.style} on={who === i.id} pick={() => setWho(i.id)} />
          ))}
        </div>
      </Card>

      <Card title="Make it yours" aside="Optional">
        <p className="mb-4 text-muted">Paste your resume and the job description, and the questions will be about them.</p>
        <div className="grid gap-4">
          <Paste label="Your resume" value={resume} max={20000} set={setResume} />
          <Paste label="Job description" value={job} max={12000} set={setJob} />
        </div>
      </Card>

      {create.isError && <Notice>{create.error.message}</Notice>}
      <div className="sticky bottom-24 z-20 flex items-center gap-4 rounded-full border border-line bg-surface/95 p-2 pl-6 shadow-card backdrop-blur lg:bottom-5">
        <p className="min-w-0 flex-1 truncate text-sm sm:text-base">
          {role.trim() ? <><strong>{role}</strong><span className="text-muted">, {minutes} minutes with {options.data.interviewers.find((i) => i.id === who)?.name}</span></> : <span className="text-muted">Pick a role to continue</span>}
        </p>
        <Button type="submit" busy={create.isPending} disabled={role.trim().length < 2}>Continue <ArrowRight className="size-4.5" /></Button>
      </div>
    </form>
  );
}

function Paste({ label, value, max, set }: { label: string; value: string; max: number; set: (v: string) => void }) {
  return (
    <label className="block cursor-auto!">
      <span className="mb-1.5 block text-sm font-semibold">{label}</span>
      <textarea value={value} onChange={(e) => set(e.target.value)} maxLength={max} rows={4} className="w-full resize-y rounded-xl border border-line bg-page p-4 outline-none focus:border-brand focus:ring-3 focus:ring-brand/20" />
    </label>
  );
}

let playing: HTMLAudioElement | null = null;

function Voice({ id, name, style, on, pick }: { id: string; name: string; style: string; on: boolean; pick: () => void }) {
  const [state, setState] = useState<"idle" | "loading" | "playing">("idle");
  const audio = useRef<HTMLAudioElement | null>(null);
  useEffect(() => () => audio.current?.pause(), []);
  const listen = () => {
    if (state !== "idle") {
      audio.current?.pause();
      return;
    }
    playing?.pause();
    const a = new Audio(`/api/v1/interviewers/${id}/sample`);
    playing = audio.current = a;
    setState("loading");
    a.onplaying = () => setState("playing");
    a.onpause = a.onended = a.onerror = () => setState("idle");
    void a.play().catch(() => setState("idle"));
  };
  return (
    <div className={`flex items-center gap-3 rounded-2xl border p-3 transition ${on ? "border-brand bg-tint" : "border-line hover:border-brand"}`}>
      <label className="flex min-w-0 flex-1 items-center gap-3 rounded-xl has-focus-visible:outline-2 has-focus-visible:outline-brand">
        <input type="radio" name="interviewer" aria-label={`${name}, ${style}`} checked={on} onChange={pick} className="size-4.5 accent-brand" />
        <span className="min-w-0"><span className="block font-bold">{name}</span><span className="block truncate text-sm text-muted">{style}</span></span>
      </label>
      <button type="button" onClick={listen} aria-label={state === "idle" ? `Hear ${name}` : `Stop ${name}`} className="grid size-10 shrink-0 place-items-center rounded-full border border-line bg-surface text-brand-strong hover:border-brand">
        {state === "loading" ? <span className="size-4 animate-spin rounded-full border-2 border-current border-r-transparent" /> : state === "playing" ? <Square className="size-3.5 fill-current" /> : <Play className="size-4 fill-current" />}
      </button>
    </div>
  );
}
