import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowLeft, ArrowRight, Check, ExternalLink, Eye, Flag, ListChecks, MapPin, MessageCircleQuestion, Mic, Trophy, Wrench } from "lucide-react";
import { useState, type KeyboardEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { api, ApiError } from "../api/client";
import type { Guide, PrepQuestion } from "../api/types";
import { Robot } from "../components/Robot";
import { ROLE_ICONS } from "../components/roleIcons";
import { NotFound } from "../components/Shell";
import { TOPIC_ICONS } from "../components/topicIcons";
import { AnimatePresence, Appear, Button, ButtonLink, Card, Loading, motion, Notice } from "../components/ui";
import { useMe, useOptions, useTitle } from "../lib/hooks";
import { usePrepared } from "../lib/prepared";

const TOPICS = 8;

// ── all roles ────────────────────────────────────────────────────────────
export function PrepareList() {
  useTitle("Prepare for an interview");
  const options = useOptions();
  const { of } = usePrepared();
  if (options.isPending) return <Loading />;
  if (options.isError) return <Notice>{options.error.message}</Notice>;
  const roles = options.data.roles;
  return (
    <div className="mx-auto grid max-w-5xl gap-12">
      <section className="flex items-center gap-8 overflow-hidden rounded-[2rem] bg-[#0a4f38] px-6 pt-8 text-white sm:px-10">
        <div className="flex-1 pb-8">
          <h1 className="text-3xl font-extrabold sm:text-4xl">Know what's coming</h1>
          <p className="mt-3 max-w-md text-white/85">Real interview questions for {roles.length} jobs, each with a link to where it's published. Pick yours.</p>
        </div>
        <Robot mood="happy" className="w-52 shrink-0 max-sm:hidden" />
      </section>
      {[...new Set(roles.map((r) => r.group))].map((g) => (
        <section key={g}>
          <h2 className="text-xl font-extrabold">{g}</h2>
          <ul className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {roles.filter((r) => r.group === g).map((r, i) => {
              const Icon = ROLE_ICONS[r.id] ?? MessageCircleQuestion;
              const done = Math.min(TOPICS, of(r.id).length);
              return (
                <Appear item key={r.id} delay={(i % 3) * 0.05}>
                  <Link to={`/prepare/${r.id}`} className="group flex h-full flex-col rounded-card border border-line bg-surface p-5 shadow-card transition hover:-translate-y-1 hover:border-brand">
                    <span className="grid size-14 place-items-center rounded-2xl bg-tint text-brand-strong transition group-hover:scale-105 group-hover:bg-brand group-hover:text-on-brand"><Icon className="size-7" aria-hidden="true" /></span>
                    <span className="mt-4 text-lg font-bold">{r.title}</span>
                    <span className="mt-0.5 mb-4 text-sm text-muted">{r.blurb}</span>
                    <span className="mt-auto flex items-center gap-1" aria-hidden="true">{Array.from({ length: TOPICS }, (_, n) => <i key={n} className={`h-1.5 flex-1 rounded-full ${n < done ? "bg-brand" : "bg-sunken"}`} />)}</span>
                    <span className="mt-2 text-xs font-semibold text-muted">{done ? `Ready for ${done} of ${TOPICS}` : `${TOPICS} questions`}</span>
                  </Link>
                </Appear>
              );
            })}
          </ul>
        </section>
      ))}
      <AnswerShape />
    </div>
  );
}

const SHAPE = [
  { icon: <MapPin />, title: "Situation", text: "Where were you?" },
  { icon: <Flag />, title: "Task", text: "What had to be done?" },
  { icon: <Wrench />, title: "Action", text: "What did you do?" },
  { icon: <Trophy />, title: "Result", text: "What came of it?" },
];

/** The STAR method as a picture. */
function AnswerShape() {
  return (
    <section>
      <h2 className="text-xl font-extrabold">A shape for any story</h2>
      <ol className="mt-4 grid gap-3 sm:grid-cols-4">
        {SHAPE.map((s, i) => (
          <Appear item key={s.title} delay={i * 0.12} className="relative flex items-center gap-4 rounded-card border border-line bg-surface p-4 sm:flex-col sm:p-6 sm:text-center">
            <span className="grid size-12 shrink-0 place-items-center rounded-full bg-brand text-on-brand [&_svg]:size-6">{s.icon}</span>
            <span><strong className="block text-lg">{s.title}</strong><span className="text-sm text-muted">{s.text}</span></span>
            {i < 3 && <ArrowRight className="absolute top-1/2 -right-4 z-10 size-5 -translate-y-1/2 text-brand max-sm:hidden" aria-hidden="true" />}
          </Appear>
        ))}
      </ol>
    </section>
  );
}

// ── one role ─────────────────────────────────────────────────────────────
type Part = "job" | "you" | "fit";
const PARTS: { id: Part; label: string }[] = [{ id: "job", label: "The job" }, { id: "you", label: "Your stories" }, { id: "fit", label: "You and them" }];

export function PrepareRole() {
  const id = useParams().id!;
  const guide = useQuery({ queryKey: ["guide", id], queryFn: () => api.guide(id), staleTime: Infinity });
  useTitle(guide.data ? `${guide.data.title} interview questions` : "Prepare");
  if (guide.isPending) return <Loading />;
  if (guide.isError) return guide.error instanceof ApiError && guide.error.status === 404 ? <NotFound /> : <Notice>{guide.error.message}</Notice>;
  return <Role key={id} guide={guide.data} />;
}

function Role({ guide }: { guide: Guide }) {
  const me = useMe().data;
  const { of, toggle } = usePrepared();
  const [part, setPart] = useState<Part>("job");
  const Icon = ROLE_ICONS[guide.id] ?? MessageCircleQuestion;
  // Stories and motives are the same for every job, so being ready for them counts everywhere.
  const set = { job: guide.id, you: "behavioral", fit: "hr" }[part];
  const questions = { job: guide.questions, you: guide.behavioral, fit: guide.hr }[part];
  const ready = guide.questions.filter((q) => of(guide.id).includes(q.short)).length;
  const setup = `/setup?role=${encodeURIComponent(guide.title)}`;
  const sources = [...new Map([...guide.questions, ...guide.behavioral, ...guide.hr].map((q) => [q.source.url, q.source])).values()];
  return (
    <div className="mx-auto grid max-w-5xl gap-6">
      <Link to="/prepare" className="flex w-fit items-center gap-1.5 text-sm font-semibold text-muted hover:text-ink"><ArrowLeft className="size-4" aria-hidden="true" />All jobs</Link>
      <section className="flex flex-wrap items-center gap-5 rounded-[2rem] bg-[#0a4f38] p-6 text-white sm:p-8">
        <span className="grid size-18 shrink-0 place-items-center rounded-3xl bg-mint text-[#04190f]"><Icon className="size-9" aria-hidden="true" /></span>
        <div className="min-w-52 flex-1">
          <h1 className="text-3xl font-extrabold">{guide.title}</h1>
          <p className="mt-1 text-white/85">{guide.blurb}</p>
          <div className="mt-4 flex max-w-xs items-center gap-3">
            <span className="h-2 flex-1 overflow-hidden rounded-full bg-white/20"><motion.span className="block h-full rounded-full bg-mint" animate={{ width: `${(ready / guide.questions.length) * 100}%` }} /></span>
            <span className="text-sm font-bold tabular-nums" role="status">{ready} of {guide.questions.length} ready</span>
          </div>
        </div>
        <ButtonLink to={me ? setup : "/signup"} state={{ from: setup }} look="quiet" size="lg"><Mic className="size-4.5" />Practise this interview</ButtonLink>
      </section>

      <div role="group" aria-label="Kind of question" className="flex gap-1 rounded-full border border-line bg-surface p-1 sm:w-fit">
        {PARTS.map((p) => <button key={p.id} type="button" aria-pressed={part === p.id} onClick={() => setPart(p.id)} className={`flex-1 rounded-full px-3 py-2 text-sm font-semibold whitespace-nowrap transition sm:px-6 ${part === p.id ? "bg-brand text-on-brand" : "text-muted hover:text-ink"}`}>{p.label}</button>)}
      </div>

      <Deck key={part} questions={questions} ready={of(set)} toggle={(topic) => toggle(set, topic)} role={guide.title} back={`/prepare/${guide.id}`} />

      <details className="group rounded-card border border-line bg-surface">
        <summary className="flex cursor-pointer items-center gap-3 rounded-card p-5 font-bold"><ListChecks className="size-5 text-brand" aria-hidden="true" />All of them as a list</summary>
        <ol className="grid gap-4 px-5 pb-5">
          {questions.map((q) => <li key={q.short}><strong>{q.question}</strong><span className="block text-sm text-muted">{q.points.join(". ")}.</span></li>)}
        </ol>
      </details>

      <Card title="Where these questions come from">
        <p className="text-muted">They're on these published lists, put here in our own words. What a good answer has is our advice. Your interviewer covers the same topics, but asks in their own way.</p>
        <ul className="mt-4 flex flex-wrap gap-2">
          {sources.map((s) => <li key={s.url}><SourceLink {...s} /></li>)}
        </ul>
      </Card>
    </div>
  );
}

const SourceLink = ({ name, url }: { name: string; url: string }) => (
  <a href={url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 rounded-full bg-sunken px-3 py-1.5 text-sm font-medium transition hover:bg-tint">{name}<ExternalLink className="size-3.5 shrink-0" aria-label="opens in a new tab" /></a>
);

/** The topics as a path to walk along, with one question open at a time. */
function Deck({ questions, ready, toggle, role, back }: { questions: PrepQuestion[]; ready: string[]; toggle: (topic: string) => void; role: string; back: string }) {
  const me = useMe().data;
  const go = useNavigate();
  const [at, setAt] = useState(0);
  const [shown, setShown] = useState(false);
  const practise = useMutation({ mutationFn: (question: string) => api.saveQuestion({ question, job_role: role }), onSuccess: (q) => go(`/practice/${q.id}`) });
  const q = questions[at]!;
  const Icon = TOPIC_ICONS[q.short] ?? MessageCircleQuestion;
  const done = ready.includes(q.short);
  const open = (i: number) => {
    setAt((i + questions.length) % questions.length);
    setShown(false);
  };
  const keys = (e: KeyboardEvent) => {
    if (e.key === "ArrowRight") open(at + 1);
    if (e.key === "ArrowLeft") open(at - 1);
  };
  return (
    // The arrow keys are a shortcut; every step also has a button.
    // oxlint-disable-next-line jsx-a11y/no-static-element-interactions
    <div className="grid grid-cols-1 gap-6" onKeyDown={keys}>
      <ol className="grid grid-cols-4 gap-y-5 lg:grid-cols-8" aria-label="Topics">
        {questions.map((t, i) => {
          const Topic = TOPIC_ICONS[t.short] ?? MessageCircleQuestion;
          const on = i === at;
          const ok = ready.includes(t.short);
          return (
            <li key={t.short} className="relative">
              {i > 0 && <i className={`absolute top-[1.625rem] right-[calc(50%+1.75rem)] h-1 w-[calc(100%-3.5rem)] ${i === 4 ? "max-lg:hidden" : ""} ${ok ? "bg-brand" : "bg-line"}`} aria-hidden="true" />}
              <button type="button" aria-current={on ? "step" : undefined} aria-label={`${t.short}${ok ? ", ready" : ""}`} onClick={() => open(i)} className="group relative grid w-full justify-items-center gap-2">
                <span className={`relative grid size-14 place-items-center rounded-full border-3 transition ${ok ? "border-brand bg-brand text-on-brand" : on ? "border-brand bg-tint text-brand-strong" : "border-line bg-surface text-muted group-hover:border-brand"} ${on ? "scale-112 ring-4 ring-brand/25" : ""}`}>
                  <Topic className="size-6" aria-hidden="true" />
                  {ok && <span className="absolute -right-1 -bottom-1 grid size-5 place-items-center rounded-full bg-mint text-[#04190f]"><Check className="size-3.5" strokeWidth={3} aria-hidden="true" /></span>}
                </span>
                <span className={`px-1 text-center text-xs leading-tight font-semibold ${on ? "text-ink" : "text-muted"}`}>{t.short}</span>
              </button>
            </li>
          );
        })}
      </ol>

      <section aria-label="Question" aria-live="polite" className="overflow-hidden rounded-[2rem] border border-line bg-surface shadow-card">
        <AnimatePresence mode="wait" initial={false}>
          <motion.div key={q.short} initial={{ opacity: 0, x: 40 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -40 }} transition={{ duration: 0.18 }} className="grid lg:grid-cols-[15rem_1fr]">
            <div className="relative grid place-items-center overflow-hidden bg-linear-to-br from-tint to-sunken p-6 lg:p-8" aria-hidden="true">
              <span className="absolute size-44 rounded-full border-2 border-dashed border-brand/25" /><span className="absolute size-64 rounded-full border-2 border-dashed border-brand/15" />
              <motion.span initial={{ scale: 0.7, rotate: -8 }} animate={{ scale: 1, rotate: 0 }} transition={{ type: "spring", stiffness: 260, damping: 16 }} className="relative grid size-24 place-items-center rounded-[1.75rem] bg-brand text-on-brand shadow-card lg:size-28"><Icon className="size-12" /></motion.span>
            </div>
            <div className="p-6 sm:p-8">
              <p className="text-sm font-semibold text-muted">{at + 1} of {questions.length}</p>
              <h2 className="mt-1 text-2xl leading-snug font-extrabold">{q.question}</h2>
              <div className="mt-6 min-h-32">
                {shown ? (
                  <>
                    <p className="mb-3 text-sm font-semibold text-muted">A good answer has</p>
                    <ul className="grid gap-3 sm:grid-cols-3">
                      {q.points.map((p, i) => (
                        <motion.li key={p} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.12 }} className="flex items-center gap-3 rounded-2xl bg-tint p-4 font-semibold sm:flex-col sm:items-start">
                          <span className="grid size-7 shrink-0 place-items-center rounded-full bg-brand text-on-brand"><Check className="size-4" strokeWidth={3} aria-hidden="true" /></span>{p}
                        </motion.li>
                      ))}
                    </ul>
                  </>
                ) : (
                  <button type="button" onClick={() => setShown(true)} className="grid min-h-32 w-full place-content-center justify-items-center gap-2 rounded-2xl border-2 border-dashed border-line font-semibold text-brand-strong transition hover:border-brand hover:bg-tint"><Eye className="size-6" aria-hidden="true" />Think of your answer, then look</button>
                )}
              </div>
              {practise.isError && <div className="mt-4"><Notice>{practise.error.message}</Notice></div>}
              <div className="mt-6 flex flex-wrap items-center gap-2">
                <Button look={done ? "quiet" : "primary"} aria-pressed={done} onClick={() => toggle(q.short)}><Check className="size-4.5" />{done ? "Ready" : "I'm ready for this"}</Button>
                {me ? <Button look="quiet" busy={practise.isPending} onClick={() => practise.mutate(q.question)}><Mic className="size-4.5" />Say it out loud</Button>
                  : <ButtonLink look="quiet" to="/signup" state={{ from: back }}><Mic className="size-4.5" />Say it out loud</ButtonLink>}
                <span className="ml-auto flex gap-2">
                  <Button look="quiet" aria-label="Previous question" className="w-11 px-0!" onClick={() => open(at - 1)}><ArrowLeft className="size-4.5" /></Button>
                  <Button look="quiet" aria-label="Next question" className="w-11 px-0!" onClick={() => open(at + 1)}><ArrowRight className="size-4.5" /></Button>
                </span>
              </div>
              <p className="mt-5 text-sm text-muted">Listed by <a href={q.source.url} target="_blank" rel="noreferrer" className="font-semibold text-brand-strong underline underline-offset-4">{q.source.name}</a></p>
            </div>
          </motion.div>
        </AnimatePresence>
      </section>
    </div>
  );
}
