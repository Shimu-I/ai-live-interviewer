import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Blend, Briefcase, FileUser, Handshake, MessagesSquare, Play, Search, SlidersHorizontal, Square, TrendingUpDown, Users, Wrench } from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { api } from "../api/client";
import type { InterviewerOut, InterviewIn } from "../api/types";
import { Robot } from "../components/Robot";
import { ROLE_ICONS } from "../components/roleIcons";
import { Stage } from "../components/Stage";
import { Dial, Rising, Tiles } from "../components/Tiles";
import { Button, Card, Loading, Notice } from "../components/ui";
import { Paper, topicsOf, useTopics } from "../components/YourPapers";
import { useOptions, useTitle } from "../lib/hooks";
import { sampleOf, useListen } from "../lib/listen";

type Kind = NonNullable<InterviewIn["interview_type"]>;
type Level = NonNullable<InterviewIn["difficulty"]>;
const KINDS: { value: Kind; label: string; hint: string; picture: ReactNode }[] = [
  { value: "MIXED", label: "Mixed", hint: "Some of everything, like most first interviews.", picture: <Blend /> },
  { value: "TECHNICAL", label: "Technical", hint: "How deep you go in the subject itself.", picture: <Wrench /> },
  { value: "BEHAVIORAL", label: "Behavioural", hint: "Stories about how you handled real situations.", picture: <MessagesSquare /> },
  { value: "HR", label: "HR", hint: "Motivation, fit and what you're looking for.", picture: <Handshake /> },
];
const LEVELS: { value: Level; label: string; hint: string; picture: ReactNode }[] = [
  { value: "ADAPTIVE", label: "Adaptive", hint: "Gets harder when you do well and easier when you're stuck.", picture: <TrendingUpDown /> },
  { value: "EASY", label: "Easy", hint: "Friendly questions to warm up.", picture: <Rising on={1} of={3} /> },
  { value: "MEDIUM", label: "Medium", hint: "A typical interview.", picture: <Rising on={2} of={3} /> },
  { value: "HARD", label: "Hard", hint: "Expect to be pushed on details.", picture: <Rising on={3} of={3} /> },
];

const SHORTEST = 2;
const LONGEST = 120;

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
  const [custom, setCustom] = useState<string | null>(null);      // what is typed, while a length of your own is chosen
  const [who, setWho] = useState("maya");
  const [job, setJob] = useState("");
  const [resume, setResume] = useState("");
  const voice = useListen();
  const [left, setLeft] = useState<Set<string>>(new Set());        // topics somebody doesn't want
  const leave = (topic: string) => setLeft(new Set([...left, topic]));
  const fromResume = useTopics("resume", resume, role);
  const fromJob = useTopics("job", job, role);
  const own = [...fromJob.topics, ...fromResume.topics].filter((t) => !left.has(t.topic));
  const client = useQueryClient();
  const create = useMutation({
    mutationFn: async (body: InterviewIn) => {
      const found = await Promise.all([topicsOf(client, "job", job, role), topicsOf(client, "resume", resume, role)]);
      return api.create({ ...body, focus: found.flat().filter((t) => !left.has(t.topic)) });
    },
    onSuccess: (i) => go(`/interviews/${i.id}`),
  });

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
  const longest = Math.min(options.data.max_minutes, LONGEST);
  const length = custom === null ? minutes : Number(custom);
  const lengthOk = Number.isInteger(length) && length >= SHORTEST && length <= longest;

  const picked = options.data.roles.find((r) => r.title.toLowerCase() === role.trim().toLowerCase());
  const person = options.data.interviewers.find((i) => i.id === who);
  const levels = options.data.levels;

  return (
    <form
      className="grid grid-cols-1 items-start gap-5 lg:grid-cols-[minmax(0,1fr)_22rem]"
      onSubmit={(e) => {
        e.preventDefault();
        create.mutate({ job_role: role, experience_level: level, interview_type: kind, difficulty, minutes: length, interviewer: who, job_description: job, resume_text: resume });
      }}
    >
      <div className="grid min-w-0 grid-cols-1 gap-5">
        <h1 className="text-3xl font-extrabold sm:text-4xl">Set up your interview</h1>
        {h && !h.ready && <Notice tone="warn"><strong>The interviewer isn't ready yet.</strong> {[h.model, h.hearing].filter((c) => !c.ok).map((c) => c.detail).join(" ")}</Notice>}

        <Card title="Which job?" icon={<Briefcase />}>
          <label className="relative block">
            <span className="sr-only">Role</span>
            <Search className="pointer-events-none absolute top-3.5 left-4 size-5 text-muted" aria-hidden="true" />
            <input value={role} onChange={(e) => setRole(e.target.value)} required minLength={2} maxLength={80} placeholder="Search, or type any other role" className="h-12 w-full rounded-xl border border-line bg-page pr-4 pl-12 outline-none focus:border-brand focus:ring-3 focus:ring-brand/20" />
          </label>
          {groups.map((g) => (
            <div key={g} className="mt-5">
              <h3 className="mb-2.5 text-sm font-semibold text-muted">{g}</h3>
              <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 xl:grid-cols-4">
                {shown.filter((r) => r.group === g).map((r) => {
                  const on = r.title === role;
                  const Icon = ROLE_ICONS[r.id] ?? Briefcase;
                  return (
                    <button key={r.title} type="button" title={r.blurb} aria-pressed={on} onClick={() => setRole(on ? "" : r.title)} className={`flex items-center gap-3 rounded-2xl border-2 p-3 text-left text-sm leading-tight font-bold transition max-sm:flex-col max-sm:items-start ${on ? "border-brand bg-tint" : "border-line bg-surface hover:-translate-y-0.5 hover:border-brand"}`}>
                      <span className={`grid size-11 shrink-0 place-items-center rounded-xl transition ${on ? "bg-brand text-on-brand" : "bg-sunken text-brand-strong"}`}><Icon className="size-5.5" aria-hidden="true" /></span>{r.title}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
          {shown.length === 0 && <p className="mt-4 text-sm text-muted">Not on the list, and that's fine. The questions will be general ones about your work as "{role}".</p>}
        </Card>

        <Card title="Make it yours" icon={<FileUser />} aside="Optional">
          <p className="mb-4 text-muted">Add your resume and the job description, and the interviewer asks about them. A longer interview gets to more topics. Both stay on this computer.</p>
          <div className="grid items-start gap-4 md:grid-cols-2">
            <Paper source="resume" value={resume} max={20000} set={setResume} found={fromResume} left={left} leave={leave} />
            <Paper source="job" value={job} max={12000} set={setJob} found={fromJob} left={left} leave={leave} />
          </div>
        </Card>

        <Card title="What kind of interview?" icon={<SlidersHorizontal />}>
          <div className="grid gap-7">
            <Tiles legend="Type" value={kind} options={KINDS} onChange={setKind} className="grid-cols-2 xl:grid-cols-4" />
            <Tiles legend="Difficulty" value={difficulty} options={LEVELS} onChange={setDifficulty} className="grid-cols-2 xl:grid-cols-4" />
            <Tiles legend="Your level" value={level} options={levels.map((l, i) => ({ value: l, label: l, picture: <Rising on={i + 1} of={levels.length} /> }))} onChange={setLevel} className="grid-cols-3 sm:grid-cols-5" />
            <div>
              <Tiles legend="Length" value={custom === null ? minutes : 0} options={[...options.data.durations.filter((d) => d <= longest).map((d) => ({ value: d, label: `${d} min`, picture: <Dial minutes={d} /> })), { value: 0, label: "Custom", picture: <SlidersHorizontal /> }]} onChange={(v) => { if (v) setMinutes(v); setCustom(v ? null : String(minutes)); }} className="grid-cols-3 sm:grid-cols-4 xl:grid-cols-7" />
              {custom !== null && <OwnLength text={custom} set={setCustom} longest={longest} ok={lengthOk} />}
            </div>
          </div>
        </Card>

        <Card title="Who interviews you?" icon={<Users />}>
          <People who={who} pick={setWho} list={options.data.interviewers} voice={voice} />
        </Card>

        {create.isError && <Notice>{create.error.message}</Notice>}
        <div className="sticky bottom-24 z-20 flex items-center gap-4 rounded-full border border-line bg-surface/95 p-2 pl-6 shadow-card backdrop-blur lg:bottom-5">
          <p className="min-w-0 flex-1 truncate text-sm sm:text-base">
            {role.trim() ? <><strong>{role}</strong><span className="text-muted">, {lengthOk ? length : "…"} minutes with {person?.name}{own.length > 0 && `, ${own.length} ${own.length === 1 ? "topic" : "topics"} of your own`}</span></> : <span className="text-muted">Pick a role to continue</span>}
          </p>
          <Button type="submit" busy={create.isPending} disabled={role.trim().length < 2 || !lengthOk}>Continue <ArrowRight className="size-4.5" /></Button>
        </div>
      </div>

      <Preview
        own={own.map((t) => t.topic)} role={role.trim()} roleId={picked?.id} person={person} voice={voice}
        facts={[
          { icon: KINDS.find((k) => k.value === kind)!.picture, text: KINDS.find((k) => k.value === kind)!.label },
          { icon: LEVELS.find((l) => l.value === difficulty)!.picture, text: LEVELS.find((l) => l.value === difficulty)!.label },
          { icon: <Rising on={levels.indexOf(level) + 1} of={levels.length} />, text: level },
          { icon: <Dial minutes={lengthOk ? length : 0} />, text: `${lengthOk ? length : "…"} min` },
        ]}
      />
    </form>
  );
}

type Voice = ReturnType<typeof useListen>;

/** The interview as it's being put together. It repeats the choices, so screen readers skip it. */
function Preview({ own, role, roleId, person, facts, voice }: { own: string[]; role: string; roleId?: string; person?: InterviewerOut; facts: { icon: ReactNode; text: string }[]; voice: Voice }) {
  const guide = useQuery({ queryKey: ["guide", roleId], queryFn: () => api.guide(roleId!), enabled: Boolean(roleId), staleTime: Infinity });
  const Icon = ROLE_ICONS[roleId ?? ""] ?? Briefcase;
  const speaking = Boolean(person) && voice.now === sampleOf(person!.id);
  const line = speaking ? `Hi, I'm ${person!.name}.` : !role ? "What job are we talking about?" : own.length ? `Let's talk about ${own[0]}.` : (guide.data?.questions[0]?.question ?? "Tell me about the work you do.");
  return (
    <div aria-hidden="true" className="sticky top-22 max-lg:hidden">
      <Stage className="grid justify-items-center p-6 text-center">
        <p className="relative w-full rounded-2xl bg-white p-4 text-left leading-snug font-bold text-[#0e241b]">
          <span className="mb-1 block text-xs text-[#075c3f]">{person?.name} might ask</span>{line}
          <i className="absolute -bottom-1.5 left-1/2 size-4 -translate-x-1/2 rotate-45 bg-white" />
        </p>
        <Robot who={person?.id} mood={speaking ? "speaking" : role ? "happy" : "thinking"} level={voice.level} className="mt-6 w-48" />
        <p className="mt-4 text-2xl font-extrabold">{person?.name}</p>
        <p className="text-white/85">{person?.style}</p>
        <p className="mt-5 flex w-full items-center gap-3 rounded-2xl bg-mint p-3 text-left leading-tight font-bold text-[#04190f]"><Icon className="size-6 shrink-0" />{role || "Pick a job"}</p>
        <ul className="mt-2.5 grid w-full grid-cols-2 gap-2.5">
          {facts.map((f, i) => <li key={i} className="flex items-center gap-2.5 rounded-2xl bg-white/10 p-3 text-sm font-semibold [&_svg]:size-5 [&_svg]:shrink-0 [&_svg]:text-mint">{f.icon}{f.text}</li>)}
        </ul>
      </Stage>
    </div>
  );
}

function OwnLength({ text, set, longest, ok }: { text: string; set: (v: string) => void; longest: number; ok: boolean }) {
  const n = Number(text);
  const topics = Math.max(1, Math.min(20, Math.round((n * 60 - 60) / 150)));
  return (
    <div className="mt-4 rounded-2xl bg-sunken p-4">
      <div className="flex items-center gap-4">
        <input type="range" aria-label="Length" min={SHORTEST} max={longest} value={ok ? n : SHORTEST} onChange={(e) => set(e.target.value)} className="h-2 min-w-0 flex-1 cursor-pointer accent-brand" />
        <label className="flex items-center gap-2 text-sm font-semibold">
          <input type="number" aria-label="Minutes" aria-invalid={!ok} inputMode="numeric" min={SHORTEST} max={longest} value={text} onChange={(e) => set(e.target.value)} className={`h-11 w-20 rounded-xl border bg-page text-center text-lg font-extrabold tabular-nums outline-none focus:border-brand focus:ring-3 focus:ring-brand/20 ${ok ? "border-line" : "border-bad"}`} />min
        </label>
      </div>
      <p role="status" className={`mt-2 text-sm ${ok ? "text-muted" : "font-semibold text-bad"}`}>{ok ? `Time for about ${topics} topic${topics === 1 ? "" : "s"}.` : `Choose a whole number from ${SHORTEST} to ${longest}.`}</p>
    </div>
  );
}

function People({ who, pick, list, voice }: { who: string; pick: (id: string) => void; list: InterviewerOut[]; voice: Voice }) {
  const { now, loading, play, level } = voice;
  return (
    <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 xl:grid-cols-5">
      {list.map(({ id, name, style }) => {
        const url = sampleOf(id);
        const on = who === id;
        return (
          <div key={id} className={`flex flex-col rounded-2xl border-2 transition ${on ? "border-brand bg-tint" : "border-line bg-surface hover:-translate-y-0.5 hover:border-brand"}`}>
            <label className="flex flex-1 flex-col rounded-2xl p-2.5 text-center has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-brand">
              <input type="radio" name="interviewer" aria-label={`${name}, ${style}`} checked={on} onChange={() => pick(id)} className="sr-only" />
              <span className="grid justify-items-center overflow-hidden rounded-xl bg-linear-to-br from-[#04231a] to-[#0a5a40] px-3 pt-4"><Robot who={id} mood={now === url ? "speaking" : "happy"} level={level} className="w-24" /></span>
              <span className="mt-3 text-lg font-extrabold">{name}</span>
              <span className="text-sm text-muted">{style}</span>
            </label>
            <button type="button" onClick={() => { pick(id); void play(url); }} aria-label={now === url ? `Stop ${name}` : `Hear ${name}`} className={`m-2.5 mt-1 flex h-10 items-center justify-center gap-2 rounded-xl text-sm font-bold transition ${now === url ? "bg-brand text-on-brand" : "bg-sunken text-brand-strong hover:bg-brand hover:text-on-brand"}`}>
              {loading === url ? <span className="size-4 animate-spin rounded-full border-2 border-current border-r-transparent" /> : now === url ? <Square className="size-3.5 fill-current" /> : <Play className="size-3.5 fill-current" />}{now === url ? "Stop" : "Listen"}
            </button>
          </div>
        );
      })}
    </div>
  );
}
