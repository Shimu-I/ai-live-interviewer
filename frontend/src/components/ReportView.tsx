import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BarChart3, Bookmark, BookmarkCheck, ChevronDown, Clock, Download, FileText, Footprints, Lightbulb, ListChecks, MessageSquareQuote, MessagesSquare, Mic, Pencil, Printer, RefreshCw, Text, ThumbsUp, TriangleAlert } from "lucide-react";
import { useEffect, useRef, type ReactNode } from "react";
import { Link } from "react-router";
import { api } from "../api/client";
import type { Message, Report } from "../api/types";
import { clock } from "../voice/words";
import { Ring, SkillRadar } from "./charts";
import { Confetti } from "./Confetti";
import { anchor, AnswerChart, FoundIn, LengthChart, SmallRing } from "./reportCharts";
import { Robot } from "./Robot";
import { Stage } from "./Stage";
import { StrategyFlow } from "./StrategyFlow";
import { Button, ButtonLink, Card, Loading, Notice, scoreWord } from "./ui";

/** Loads a report and, while it is still being written, waits for it. */
export function useReport(id: string) {
  const client = useQueryClient();
  const report = useQuery({ queryKey: ["report", id], queryFn: () => api.report(id), refetchInterval: (q) => (q.state.data?.adding_cues ? 5000 : false) });
  const waiting = report.data?.status === "PENDING" || report.data?.status === "NONE";
  const status = useQuery({ queryKey: ["report-status", id], queryFn: () => api.reportStatus(id), enabled: waiting, refetchInterval: 3000, staleTime: 0 });
  const done = waiting && status.data && !["PENDING", "NONE"].includes(status.data.status);
  useEffect(() => {
    if (!done) return;
    void client.invalidateQueries({ queryKey: ["report", id] });
    void client.invalidateQueries({ queryKey: ["dashboard"] });
  }, [done, client, id]);
  return report;
}

export function ReportView({ id }: { id: string }) {
  const report = useReport(id);
  const client = useQueryClient();
  const again = useMutation({ mutationFn: () => api.rewriteReport(id), onSuccess: () => client.invalidateQueries({ queryKey: ["report", id] }) });
  if (report.isPending) return <Loading label="Opening your report" />;
  if (report.isError) return <Notice>{report.error.message}</Notice>;
  const r = report.data;
  const unfinished = !["COMPLETED", "QUIT", "TIME_EXPIRED"].includes(r.interview.status);
  if (unfinished) {
    return (
      <Card className="text-center">
        <h2 className="text-xl font-bold">This interview isn't finished</h2>
        <p className="mt-1 text-muted">Your report is written when it ends.</p>
        <ButtonLink to={`/interviews/${id}`} className="mt-5">{r.interview.messages.length ? "Continue the interview" : "Start the interview"}</ButtonLink>
      </Card>
    );
  }
  return (
    <div className="grid grid-cols-1 gap-5">
      {(r.status === "PENDING" || r.status === "NONE") && <Writing />}
      {r.status === "FAILED" && <Notice action={<Button size="sm" look="quiet" busy={again.isPending} onClick={() => again.mutate()}>Try again</Button>}>{r.error}</Notice>}
      {r.status === "SKIPPED" && <Notice tone="warn">No spoken answers were recorded, so there was nothing to judge.</Notice>}
      {r.status === "COMPLETED" && <Verdict r={r} />}
      {r.status === "COMPLETED" && !r.adding_cues && (
        <p className="no-print flex flex-wrap items-center justify-center gap-x-2 text-sm text-muted">
          Does something look wrong?
          <button type="button" disabled={again.isPending} onClick={() => again.mutate()} className="inline-flex items-center gap-1.5 rounded font-semibold text-brand-strong underline underline-offset-4"><RefreshCw className="size-3.5" aria-hidden="true" />Write this report again</button>
        </p>
      )}
      {again.isError && <Notice>{again.error.message}</Notice>}
      <Transcript id={id} lines={r.interview.messages} name={r.interview.interviewer.name} open={r.status !== "COMPLETED"} />
    </div>
  );
}

function Writing() {
  return (
    <Card>
      <div role="status" className="flex flex-col items-center gap-5 py-4 text-center sm:flex-row sm:text-left">
        <Robot mood="thinking" className="w-32 shrink-0" />
        <div className="flex-1">
          <h2 className="text-xl font-bold">Your report is being written</h2>
          <p className="mt-1 text-muted">This takes a few minutes on most computers. You can leave this page; it will be on your dashboard.</p>
          <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-sunken"><div className="h-full w-1/3 animate-[slide_1.8s_ease-in-out_infinite] rounded-full bg-brand" /></div>
        </div>
      </div>
    </Card>
  );
}

function Fact({ value, label, icon }: { value: ReactNode; label: string; icon: ReactNode }) {
  return (
    <div className="relative flex flex-col-reverse rounded-2xl bg-white/10 py-2.5 pr-4 pl-12 text-left">
      <dt className="text-xs text-white/80"><span className="absolute top-1/2 left-4 -translate-y-1/2 text-mint [&_svg]:size-5" aria-hidden="true">{icon}</span>{label}</dt>
      <dd className="text-xl leading-tight font-extrabold tabular-nums">{value}</dd>
    </div>
  );
}

function Verdict({ r }: { r: Report }) {
  const s = r.speaking;
  const history = useQuery({ queryKey: ["dashboard", "all"], queryFn: () => api.dashboard("all") }).data?.scores ?? [];
  const others = history.filter((h) => h.id !== r.interview.id).map((h) => h.score);
  const best = r.score !== null && history.at(-1)?.id === r.interview.id && others.length > 0 && r.score > Math.max(...others);
  return (
    <>
      <Stage className="flex flex-col items-center gap-7 p-6 sm:flex-row sm:p-8">
        {best && <Confetti />}
        {r.score !== null && <Ring score={r.score} />}
        <div className="min-w-0 flex-1 max-sm:text-center">
          {r.score !== null && <h2 className="text-2xl font-extrabold">{scoreWord(r.score)}{best && <span className="ml-3 inline-block rounded-full bg-mint px-3 py-1 align-middle text-sm font-bold text-[#04190f]">Your best so far</span>}</h2>}
          <p className="mt-2 text-white/90">{r.summary}</p>
          <dl className="mt-5 flex flex-wrap gap-2.5 max-sm:justify-center">
            <Fact icon={<Clock />} value={clock(r.interview.actual_seconds ?? 0)} label="minutes" />
            <Fact icon={<MessagesSquare />} value={s.answers_given} label={s.answers_given === 1 ? "answer" : "answers"} />
            <Fact icon={<Text />} value={Math.round(s.avg_words_per_answer)} label="words per answer" />
          </dl>
        </div>
        <Robot who={r.interview.interviewer.id} mood={(r.score ?? 0) >= 60 ? "happy" : "listening"} className="no-print hidden w-40 shrink-0 self-end lg:block" />
      </Stage>
      {r.questions.length > 1 && (
        <Card title="How each answer went" icon={<BarChart3 />} aside="Pick a column to read about it"><AnswerChart questions={r.questions} /></Card>
      )}
      <Card title="Your skills" icon={<ListChecks />}><SkillRadar skills={r.skills} /></Card>
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Points title="What went well" items={r.strengths} icon={<ThumbsUp />} look="bg-tint text-brand-strong" />
        <Points title="What was missing" items={r.weaknesses} icon={<TriangleAlert />} look="bg-warn-tint text-warn" />
      </div>
      {r.tips.length > 0 && (
        <Card title="How to do better" icon={<Footprints />}>
          <ol className="grid gap-x-5 sm:grid-cols-2 lg:grid-cols-3">
            {r.tips.map((t, i) => (
              <li key={i} className="relative flex gap-4 pb-5 sm:flex-col sm:gap-3">
                <span className="flex items-center self-stretch max-sm:flex-col">
                  <span className="grid size-11 shrink-0 place-items-center rounded-full bg-brand text-lg font-extrabold text-on-brand">{i + 1}</span>
                  {i < r.tips.length - 1 && <i className="flex-1 border-line max-sm:mt-2 max-sm:border-l-2 sm:ml-3 sm:border-t-2 sm:border-dashed" />}
                </span>
                <p className="pt-2 sm:pt-0">{t}</p>
              </li>
            ))}
          </ol>
        </Card>
      )}
      {r.questions.length > 0 && (
        <Card title="Question by question" icon={<MessageSquareQuote />} aside={<Link to="/practice" className="no-print font-semibold text-brand-strong underline underline-offset-4">Practise the weak ones</Link>}>
          <ol className="divide-y divide-line">
            {r.questions.map((q, i) => (
              <li key={i} id={anchor(i)} className="print-whole scroll-mt-6 rounded-xl py-6 transition-colors duration-700 first:pt-0 last:pb-0 target:bg-tint/50">
                <div className="flex items-start gap-4">
                  <SmallRing score={q.score} />
                  <div className="min-w-0 flex-1"><p className="text-xs font-semibold text-muted">Answer {i + 1}</p><h3 className="font-bold">{q.question}</h3></div>
                  <SaveQuestion question={q.question} id={r.interview.id} />
                </div>
                <div className="sm:pl-18">
                  {q.found && <FoundIn found={q.found} />}
                  <div className="mt-3 grid gap-2">
                    {q.answer_summary && <p className="flex gap-3 text-muted"><Pencil className="mt-1 size-4 shrink-0" aria-hidden="true" />{q.answer_summary}</p>}
                    <p className="flex gap-3"><Lightbulb className="mt-1 size-4 shrink-0 text-brand" aria-hidden="true" />{q.feedback}</p>
                  </div>
                  <StrategyFlow strategy={q.strategy} found={q.found} busy={r.adding_cues} />
                </div>
              </li>
            ))}
          </ol>
        </Card>
      )}
      <Card title="How you spoke" icon={<Mic />}>
        <div className="grid gap-8 md:grid-cols-2">
          <LengthChart lines={r.interview.messages} />
          <div>
            <h3 className="mb-3 text-sm font-semibold">Filler words</h3>
            {s.fillers.length > 0 && (
              <ul className="mb-3 grid gap-2">
                {s.fillers.slice(0, 5).map((f) => (
                  <li key={f.word} className="grid grid-cols-[5.5rem_1fr_2rem] items-center gap-3 text-sm">
                    <span className="truncate font-medium">{f.word}</span>
                    <span className="h-2.5 rounded-full bg-sunken"><span className="block h-full rounded-full bg-chart-2" style={{ width: `${(f.count / Math.max(...s.fillers.map((x) => x.count))) * 100}%` }} /></span>
                    <strong className="text-right tabular-nums">{f.count}</strong>
                  </li>
                ))}
              </ul>
            )}
            <p className="text-muted">
              {s.fillers.length ? <>They came up {s.fillers_per_100_words} times in every 100 words.</> : "None were noticed."}{" "}
              {s.very_short_answers > 0 && <>{s.very_short_answers} of your answers {s.very_short_answers === 1 ? "was" : "were"} under ten words.</>}
            </p>
          </div>
        </div>
      </Card>
    </>
  );
}

function SaveQuestion({ question, id }: { question: string; id: string }) {
  const client = useQueryClient();
  const saved = useQuery({ queryKey: ["practice"], queryFn: api.practice }).data?.find((q) => q.question === question);
  const toggle = useMutation({
    mutationFn: () => (saved ? api.bookmark(saved.id, !saved.bookmarked) : api.saveQuestion({ question, interview_id: id })),
    onSuccess: () => client.invalidateQueries({ queryKey: ["practice"] }),
  });
  if (question.length < 8) return null;
  const on = saved?.bookmarked ?? false;
  return (
    <button type="button" aria-pressed={on} disabled={toggle.isPending} onClick={() => toggle.mutate()} aria-label={`Bookmark: ${question}`} title={on ? "Bookmarked for practice" : "Bookmark for practice"} className={`no-print grid size-8 place-items-center rounded-full transition hover:bg-tint ${on ? "text-brand" : "text-muted"}`}>
      {on ? <BookmarkCheck className="size-5" /> : <Bookmark className="size-5" />}
    </button>
  );
}

function Points({ title, items, icon, look }: { title: string; items: string[]; icon: ReactNode; look: string }) {
  return (
    <Card title={title}>
      {items.length === 0 && <p className="text-muted">Nothing stood out here.</p>}
      <ul className="grid gap-4">
        {items.map((t, i) => <li key={i} className="flex gap-3.5"><span className={`grid size-9 shrink-0 place-items-center rounded-xl [&_svg]:size-4.5 ${look}`} aria-hidden="true">{icon}</span><span className="pt-1.5">{t}</span></li>)}
      </ul>
    </Card>
  );
}

function Transcript({ id, lines, name, open }: { id: string; lines: Message[]; name: string; open: boolean }) {
  const box = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    // A closed transcript would be missing from the PDF.
    let was = false;
    const before = () => {
      if (box.current) [was, box.current.open] = [box.current.open, true];
    };
    const after = () => {
      if (box.current) box.current.open = was;
    };
    addEventListener("beforeprint", before);
    addEventListener("afterprint", after);
    return () => {
      removeEventListener("beforeprint", before);
      removeEventListener("afterprint", after);
    };
  }, []);
  return (
    <details ref={box} open={open} className="group rounded-card border border-line bg-surface shadow-card">
      <summary className="flex cursor-pointer list-none items-center gap-3 rounded-card p-5 sm:px-6 [&::-webkit-details-marker]:hidden">
        <span className="grid size-8 place-items-center rounded-xl bg-tint text-brand-strong"><FileText className="size-4.5" /></span>
        <h2 className="flex-1 text-lg font-bold">Transcript</h2>
        <ChevronDown className="size-5 text-muted transition group-open:rotate-180" />
      </summary>
      <div className="px-5 pb-5 sm:px-6">
        <ol className="grid gap-3">
          {lines.map((m) => (
            <li key={m.id} className={`w-fit max-w-[88%] rounded-2xl px-4 py-2.5 ${m.speaker === "USER" ? "ml-auto rounded-br-md bg-brand text-on-brand" : "rounded-bl-md bg-sunken"}`}>
              <span className="block text-xs font-bold opacity-75">{m.speaker === "AI" ? name : "You"}</span>{m.text}
            </li>
          ))}
          {!lines.length && <li className="text-muted">Nothing was said.</li>}
        </ol>
        <div className="no-print mt-5 flex flex-wrap gap-2 text-sm">
          <a className="inline-flex items-center gap-1.5 font-semibold text-brand-strong underline underline-offset-4" href={`/api/v1/interviews/${id}/transcript?format=txt`}><Download className="size-4" />Text</a>
          <a className="ml-3 inline-flex items-center gap-1.5 font-semibold text-brand-strong underline underline-offset-4" href={`/api/v1/interviews/${id}/transcript?format=md`}><Download className="size-4" />Markdown</a>
        </div>
      </div>
    </details>
  );
}

export const PrintButton = () => <Button look="quiet" size="sm" onClick={() => window.print()}><Printer className="size-4" />Save as PDF</Button>;
