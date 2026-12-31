import { useQuery } from "@tanstack/react-query";
import { ArrowRight, BookOpen, ChevronDown, FileText, Lock, MessageCircleQuestion, Mic, Play, Repeat, Shuffle, Square } from "lucide-react";
import { useState, type ReactNode } from "react";
import { api } from "../api/client";
import { SkillBars } from "../components/charts";
import { SmallRing } from "../components/reportCharts";
import { Robot } from "../components/Robot";
import { SoundWaves } from "../components/SoundWaves";
import { Backdrop, lean } from "../components/Stage";
import { TOPIC_ICONS } from "../components/topicIcons";
import { AnimatePresence, ButtonLink, motion } from "../components/ui";
import { useMe, useOptions, useTitle } from "../lib/hooks";
import { sampleOf, useListen } from "../lib/listen";

const FIRST = "data-scientist";

/** One screen to try it, and one small part that shows what happens. */
export function Landing() {
  useTitle("Practise interviews out loud");
  const me = useMe().data;
  const options = useOptions().data;
  const [role, setRole] = useState(FIRST);
  const [turn, setTurn] = useState(0);
  const guide = useQuery({ queryKey: ["guide", role], queryFn: () => api.guide(role), staleTime: Infinity });
  const { now, loading, play, level } = useListen();

  const title = options?.roles.find((r) => r.id === role)?.title ?? "Data Scientist";
  const setup = `/setup?role=${encodeURIComponent(title)}`;
  const talking = options?.interviewers.find((p) => sampleOf(p.id) === now);
  const questions = guide.data?.questions ?? [];

  const picked = questions.length ? turn % questions.length : -1;

  const says = talking ? `Hi, I'm ${talking.name}.` : questions[picked]?.question;

  return (
    <>
      <section data-theme="dark" onPointerMove={lean} className="relative isolate overflow-hidden bg-[#04190f] text-ink">
        <Backdrop><SoundWaves level={level} className="absolute inset-x-0 bottom-0 h-3/5 w-full lg:mask-[linear-gradient(to_right,transparent_30%,black_60%)]" /></Backdrop>

        <div className="mx-auto grid max-w-7xl items-center gap-x-8 gap-y-12 px-4 py-10 lg:min-h-[calc(100dvh-4rem)] lg:grid-cols-[1.05fr_1fr] lg:px-6 lg:py-6">
          <div>
            <motion.h1 initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6, ease: "easeOut" }} className="text-[2.9rem] leading-[1.02] font-extrabold text-white sm:text-7xl">
              Practise interviews with an AI that{" "}
              <em className="relative inline-block bg-linear-to-r from-[#6fe3b2] via-[#d6ff9a] to-[#6fe3b2] bg-clip-text pb-2 text-transparent not-italic">
                actually listens
                <svg viewBox="0 0 300 14" preserveAspectRatio="none" aria-hidden="true" className="absolute inset-x-0 -bottom-1 h-3 w-full overflow-visible">
                  <motion.path d="M4 9 C 60 2, 110 13, 160 7 S 260 3, 296 8" fill="none" stroke="#6fe3b2" strokeWidth="5" strokeLinecap="round" initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ delay: 0.5, duration: 0.9, ease: "easeOut" }} />
                </svg>
              </em>
            </motion.h1>
            <p className="mt-6 max-w-lg text-xl text-white/85">Talk out loud, get asked back, and see how to improve every answer.</p>
            <label className="mt-8 block max-w-lg font-bold text-white">
              What job is it for?
              <span className="relative mt-2 block">
                <select value={role} onChange={(e) => { setRole(e.target.value); setTurn(0); }} className="h-15 w-full appearance-none rounded-2xl bg-white pr-12 pl-5 text-lg font-bold text-[#0e241b] shadow-[0_12px_40px_-12px_#000a] transition [color-scheme:light] hover:bg-[#e8fff5]">
                  {options ? options.roles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>) : <option value={FIRST}>Data Scientist</option>}
                </select>
                <ChevronDown className="pointer-events-none absolute top-1/2 right-4 size-6 -translate-y-1/2 text-[#0b7a54]" aria-hidden="true" />
              </span>
            </label>
            <div className="mt-4 flex flex-wrap gap-3">
              <ButtonLink to={me ? setup : "/signup"} state={me ? undefined : { from: setup }} size="lg" className="group h-15! px-8! text-lg! shadow-[0_0_44px_-6px_#35c792]">Start an interview <ArrowRight className="size-5 transition group-hover:translate-x-1" /></ButtonLink>
              <ButtonLink to={`/prepare/${role}`} look="quiet" size="lg" className="h-15! border-white/25! bg-white/10! text-white! backdrop-blur hover:bg-white/20!"><BookOpen className="size-5" />See the questions</ButtonLink>
            </div>
          </div>

          <div className="mx-auto w-full max-w-[33rem]">
            <div className="hero-lean relative aspect-[1/0.8]">
              <div aria-hidden="true" className="absolute top-[50%] left-1/2 aspect-square w-[62%] -translate-1/2">
                {[0, 1, 2].map((i) => <span key={i} className="hero-ring absolute inset-0 rounded-full border-2 border-[#6fe3b2]" style={{ animationDelay: `${i * -1.6}s` }} />)}
                <span className="absolute inset-0 rounded-full bg-[radial-gradient(closest-side,#6fe3b299,transparent)]" />
              </div>
              <div className="hero-float absolute top-[17%] left-1/2 w-[51%] -translate-x-1/2"><Robot who={talking?.id} mood={talking ? "speaking" : "happy"} level={level} /></div>
              {/* The job's topics stand in an arc around the robot. */}
              <ul key={role} aria-label={`Topics for a ${title}`}>
                {questions.map((q, i) => {
                  const angle = ((158 + (i * 224) / Math.max(1, questions.length - 1)) * Math.PI) / 180;
                  const Icon = TOPIC_ICONS[q.short] ?? MessageCircleQuestion;
                  const on = i === picked;
                  return (
                    <li key={q.short} className="absolute -translate-1/2" style={{ left: `${50 + Math.cos(angle) * 43}%`, top: `${50 + Math.sin(angle) * 43}%` }}>
                      <motion.button type="button" aria-pressed={on} aria-label={q.short} title={q.short} onClick={() => setTurn(i)} initial={{ opacity: 0, scale: 0.3 }} animate={{ opacity: 1, scale: on ? 1.18 : 1 }} whileHover={{ scale: 1.18 }} transition={{ type: "spring", stiffness: 260, damping: 16, delay: on ? 0 : i * 0.04 }} className={`grid size-12 place-items-center rounded-2xl border sm:size-14 ${on ? "border-transparent bg-[#6fe3b2] text-[#04190f] shadow-[0_0_34px_#6fe3b2aa]" : "border-white/25 bg-[#0d4a36] text-[#b9f5da] hover:bg-[#12664a]"}`}><Icon className="size-6 sm:size-7" aria-hidden="true" /></motion.button>
                    </li>
                  );
                })}
              </ul>
            </div>
            <div className="relative -mt-4 flex min-h-26 items-center gap-3 rounded-3xl bg-white p-4 pl-6 text-[#0e241b] shadow-[0_24px_60px_-18px_#000c]">
              <i aria-hidden="true" className="absolute -top-2 left-1/2 size-5 -translate-x-1/2 rotate-45 rounded-sm bg-white" />
              <div className="min-w-0 flex-1" aria-live="polite">
                <p className="text-sm font-bold text-[#075c3f]">{talking ? talking.style : `They might ask a ${title}`}</p>
                <AnimatePresence mode="wait" initial={false}>
                  <motion.p key={says} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.18 }} className="mt-1 text-lg leading-snug font-extrabold">{says ?? "…"}</motion.p>
                </AnimatePresence>
              </div>
              <button type="button" onClick={() => setTurn((t) => t + 1)} disabled={questions.length < 2} aria-label="Another question" title="Another question" className="grid size-12 shrink-0 place-items-center rounded-full bg-[#0b7a54] text-white transition hover:scale-110 hover:bg-[#075c3f] active:rotate-180"><Shuffle className="size-5" /></button>
            </div>
            <ul aria-label="Hear who interviews you" className="mt-4 flex min-h-11 flex-wrap items-center justify-center gap-1.5">
              {options?.interviewers.map((p) => {
                const url = sampleOf(p.id);
                return (
                  <li key={p.id}>
                    <button type="button" onClick={() => void play(url)} aria-label={now === url ? `Stop ${p.name}` : `Hear ${p.name}, ${p.style}`} title={p.style} className={`inline-flex h-11 items-center gap-1.5 rounded-full border px-3 text-sm font-semibold transition active:scale-95 ${now === url ? "border-transparent bg-[#6fe3b2] text-[#04190f]" : "border-white/20 bg-[#0a3a2a] text-white hover:bg-[#12664a]"}`}>
                      {loading === url ? <span className="size-3.5 animate-spin rounded-full border-2 border-current border-r-transparent" /> : now === url ? <Square className="size-3.5 fill-current" /> : <Play className="size-3.5 fill-current" />}
                      {p.name}
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>
        </div>
      </section>

      <HowItGoes />

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-x-8 gap-y-3 px-4 py-6 text-sm text-muted lg:px-6">
          <span className="flex items-center gap-2"><Lock className="size-4 shrink-0" aria-hidden="true" />Your voice and answers stay on the computer it runs on.</span>
          <span>Free and open source. <a className="font-semibold underline underline-offset-4 hover:text-ink" href="https://github.com/Shimu-I/ai-live-interviewer">Source code</a></span>
        </div>
      </footer>
    </>
  );
}

// ── what happens, one step at a time ─────────────────────────────────────
const TALK = [
  { me: false, text: "So when recall went up to eighty percent, what did that cost you in false alarms?" },
  { me: true, text: "Precision dropped a bit. But a missed customer cost us about ten times more, so…" },
  { me: false, text: "Mm, I see. And how did you work out that ten times?" },
];
const SKILLS = [
  { key: "technical", label: "Technical", score: 78, latest: null },
  { key: "communication", label: "Communication", score: 72, latest: null },
  { key: "problem", label: "Problem solving", score: 64, latest: null },
];
const Bubble = ({ me, at, children }: { me: boolean; at: number; children: ReactNode }) => (
  <motion.li initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: at * 0.45 }} className={`w-fit max-w-[88%] rounded-2xl px-4 py-3 ${me ? "ml-auto rounded-br-md bg-brand text-on-brand" : "rounded-bl-md bg-sunken"}`}>{children}</motion.li>
);

const STEPS: { icon: ReactNode; title: string; text: string; show: ReactNode }[] = [
  {
    icon: <Mic />, title: "Talk", text: "It waits while you think, and asks about what you said.",
    show: <ol className="grid gap-3">{TALK.map((l, i) => <Bubble key={i} me={l.me} at={i}>{l.text}</Bubble>)}</ol>,
  },
  {
    icon: <FileText />, title: "Read your report", text: "A score for each answer, and what was missing.",
    show: (
      <div className="grid gap-6">
        <div className="flex items-center gap-4"><SmallRing score={76} /><p className="text-lg font-bold">Clear answers, but say how you measured the result.</p></div>
        <SkillBars skills={SKILLS} />
      </div>
    ),
  },
  {
    icon: <Repeat />, title: "Try it again", text: "Practise the weak answers until they're strong.",
    show: (
      <ol className="grid gap-3">
        {[{ score: 52, text: "It worked quite well and people liked it." }, { score: 81, text: "Complaints fell by a third in two months, so we kept it." }].map((a, i) => (
          <motion.li key={a.score} initial={{ opacity: 0, x: -10 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.5 }} className={`flex items-center gap-4 rounded-2xl p-4 ${i ? "bg-tint" : "bg-sunken"}`}><SmallRing score={a.score} /><p className="text-lg">{a.text}</p></motion.li>
        ))}
      </ol>
    ),
  },
];

function HowItGoes() {
  const [step, setStep] = useState(0);
  return (
    <section aria-labelledby="how" className="mx-auto max-w-7xl px-4 py-14 lg:px-6">
      <h2 id="how" className="text-3xl font-extrabold">How it goes</h2>
      <div className="mt-6 grid gap-5 lg:grid-cols-[1fr_1.4fr]">
        <div className="grid gap-3" role="group" aria-label="Steps">
          {STEPS.map((s, i) => (
            <button key={s.title} type="button" aria-pressed={i === step} onClick={() => setStep(i)} className={`flex items-center gap-4 rounded-card border p-4 text-left transition ${i === step ? "border-brand bg-tint" : "border-line bg-surface hover:border-brand"}`}>
              <span className={`grid size-12 shrink-0 place-items-center rounded-2xl transition [&_svg]:size-6 ${i === step ? "bg-brand text-on-brand" : "bg-tint text-brand-strong"}`} aria-hidden="true">{s.icon}</span>
              <span><span className="block text-lg font-bold">{s.title}</span><span className="block text-muted">{s.text}</span></span>
            </button>
          ))}
        </div>
        <div className="flex min-h-80 flex-col rounded-card border border-line bg-surface p-5 shadow-card sm:p-7">
          <p className="mb-4 text-sm font-semibold text-muted">An example</p>
          <div key={step} className="my-auto">{STEPS[step]?.show}</div>
        </div>
      </div>
    </section>
  );
}
