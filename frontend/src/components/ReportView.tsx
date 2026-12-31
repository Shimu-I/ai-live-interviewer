import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, BookmarkCheck, ChevronDown, Download, FileText, Lightbulb, ListChecks, MessageSquareQuote, Mic, Printer, ThumbsUp, TriangleAlert } from "lucide-react";
import { useEffect, useRef, type ReactNode } from "react";
import { Link } from "react-router";
import { api } from "../api/client";
import type { Message, Report } from "../api/types";
import { clock } from "../voice/words";
import { Ring, SkillBars } from "./charts";
import { Confetti } from "./Confetti";
import { Robot } from "./Robot";
import { Button, ButtonLink, Card, Loading, Notice, Score, scoreWord } from "./ui";

/** Loads a report and, while it is still being written, waits for it. */
export function useReport(id: string) {
  const client = useQueryClient();
  const report = useQuery({ queryKey: ["report", id], queryFn: () => api.report(id) });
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

function Fact({ value, label }: { value: ReactNode; label: string }) {
  return <div><dd className="text-2xl font-extrabold tabular-nums">{value}</dd><dt className="text-sm text-white/75">{label}</dt></div>;
}

function Verdict({ r }: { r: Report }) {
  const s = r.speaking;
  const history = useQuery({ queryKey: ["dashboard", "all"], queryFn: () => api.dashboard("all") }).data?.scores ?? [];
  const others = history.filter((h) => h.id !== r.interview.id).map((h) => h.score);
  const best = r.score !== null && history.at(-1)?.id === r.interview.id && others.length > 0 && r.score > Math.max(...others);
  return (
    <>
      <section className="print-whole relative flex flex-col items-center gap-7 rounded-card bg-[#0a4f38] p-6 text-white sm:flex-row sm:p-8">
        {best && <Confetti />}
        {r.score !== null && <Ring score={r.score} />}
        <div className="min-w-0 flex-1 max-sm:text-center">
          {r.score !== null && <h2 className="text-2xl font-extrabold">{scoreWord(r.score)}{best && <span className="ml-3 inline-block rounded-full bg-mint px-3 py-1 align-middle text-sm font-bold text-[#04190f]">Your best so far</span>}</h2>}
          <p className="mt-2 text-white/90">{r.summary}</p>
          <dl className="mt-5 flex flex-wrap gap-x-9 gap-y-3 max-sm:justify-center">
            <Fact value={clock(r.interview.actual_seconds ?? 0)} label="minutes" />
            <Fact value={s.answers_given} label={s.answers_given === 1 ? "answer" : "answers"} />
            <Fact value={Math.round(s.avg_words_per_answer)} label="words per answer" />
          </dl>
        </div>
      </section>
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card title="Your skills" icon={<ListChecks />}><SkillBars skills={r.skills} /></Card>
        <Card title="How to do better" icon={<Lightbulb />}>
          <ol className="grid gap-3">{r.tips.map((t, i) => <li key={i} className="flex gap-3"><span className="grid size-6 shrink-0 place-items-center rounded-full bg-tint text-xs font-bold text-brand-strong">{i + 1}</span>{t}</li>)}</ol>
        </Card>
        <Card title="What went well" icon={<ThumbsUp />}><Points items={r.strengths} mark="bg-brand" /></Card>
        <Card title="What was missing" icon={<TriangleAlert />}><Points items={r.weaknesses} mark="bg-warn" /></Card>
      </div>
      {r.questions.length > 0 && (
        <Card title="Question by question" icon={<MessageSquareQuote />} aside={<Link to="/practice" className="no-print font-semibold text-brand-strong underline underline-offset-4">Practise the weak ones</Link>}>
          <ul className="divide-y divide-line">
            {r.questions.map((q, i) => (
              <li key={i} className="py-4 first:pt-0 last:pb-0">
                <div className="flex items-start gap-3"><h3 className="flex-1 font-bold">{q.question}</h3><SaveQuestion question={q.question} id={r.interview.id} /><Score value={q.score} /></div>
                {q.answer_summary && <p className="mt-1.5 text-muted">{q.answer_summary}</p>}
                <p className="mt-1.5">{q.feedback}</p>
              </li>
            ))}
          </ul>
        </Card>
      )}
      <Card title="How you spoke" icon={<Mic />}>
        <p>
          You said {s.total_words} words in {s.answers_given} {s.answers_given === 1 ? "answer" : "answers"}
          {s.very_short_answers > 0 && <>, {s.very_short_answers} of them under ten words</>}.{" "}
          {s.fillers.length ? <>Filler words came up {s.fillers_per_100_words} times in every 100 words.</> : "No filler words were noticed."}
        </p>
        {s.fillers.length > 0 && <ul className="mt-3 flex flex-wrap gap-2">{s.fillers.map((f) => <li key={f.word} className="rounded-full bg-sunken px-3 py-1 text-sm">{f.word} <strong>×{f.count}</strong></li>)}</ul>}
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

function Points({ items, mark }: { items: string[]; mark: string }) {
  if (!items.length) return <p className="text-muted">Nothing stood out here.</p>;
  return <ul className="grid gap-3">{items.map((t, i) => <li key={i} className="flex gap-3"><i className={`mt-2 size-2 shrink-0 rounded-full ${mark}`} />{t}</li>)}</ul>;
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
