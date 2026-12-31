import { Check, CircleDashed, MessageCircleQuestion, Ruler, Shapes, X } from "lucide-react";
import type { ReactNode } from "react";
import type { Message, Report } from "../api/types";
import { CountUp } from "./CountUp";
import { motion, scoreWord } from "./ui";

type Question = Report["questions"][number];

const level = (score: number) => (score >= 75 ? "good" : score >= 55 ? "fair" : "weak");
const FILL = { good: "bg-brand", fair: "bg-chart-fair", weak: "bg-chart-weak" };
const STROKE = { good: "stroke-brand", fair: "stroke-chart-fair", weak: "stroke-chart-weak" };
export const anchor = (i: number) => `answer-${i + 1}`;

/** One column per answer, so the good and the weak moments stand out. Each one jumps to its text. */
export function AnswerChart({ questions }: { questions: Question[] }) {
  return (
    <div className="relative ml-8">
      <div className="absolute inset-x-0 top-6 h-44" aria-hidden="true">
        {[0, 50, 100].map((v) => (
          <div key={v} className="absolute inset-x-0 border-t border-line" style={{ bottom: `${v}%` }}><span className="absolute -left-8 w-6 -translate-y-1/2 text-right text-xs text-muted tabular-nums">{v}</span></div>
        ))}
      </div>
      <ol className="relative flex gap-2 sm:gap-4">
        {questions.map((q, i) => {
          const score = q.score ?? 0;
          return (
            <li key={i} className="min-w-0 flex-1">
              <a href={`#${anchor(i)}`} aria-label={`Answer ${i + 1}, ${q.score ?? "no score"}: ${q.question}`} title={q.question} className="group block rounded-xl">
                <div className="flex h-50 flex-col justify-end">
                  <div className="mb-1 text-center text-sm font-extrabold tabular-nums">{q.score ?? "–"}</div>
                  <motion.div className={`mx-auto w-full max-w-14 rounded-t-lg transition group-hover:brightness-110 ${FILL[level(score)]}`} initial={{ height: 0 }} whileInView={{ height: `${Math.max(2, score * 1.76)}px` }} viewport={{ once: true }} transition={{ duration: 0.6, delay: i * 0.07, ease: "easeOut" }} />
                </div>
                <div className="mt-2 text-center text-xs font-semibold text-muted group-hover:text-ink"><span className="max-sm:hidden">Answer </span>{i + 1}</div>
              </a>
            </li>
          );
        })}
      </ol>
      <ul className="mt-4 flex flex-wrap gap-x-5 gap-y-1 text-xs text-muted">
        {([["good", "75 and up"], ["fair", "55 to 74"], ["weak", "under 55"]] as const).map(([k, text]) => <li key={k} className="flex items-center gap-1.5"><i className={`size-2.5 rounded-sm ${FILL[k]}`} />{text}</li>)}
      </ul>
    </div>
  );
}

export function SmallRing({ score }: { score: number | null }) {
  const length = 2 * Math.PI * 20;
  return (
    <div role="img" aria-label={score === null ? "No score" : `${score} out of 100, ${scoreWord(score)}`} className="relative size-14 shrink-0">
      <svg viewBox="0 0 48 48" className="size-full -rotate-90" aria-hidden="true">
        <circle cx="24" cy="24" r="20" fill="none" className="stroke-sunken" strokeWidth="5" />
        {score !== null && <motion.circle cx="24" cy="24" r="20" fill="none" className={STROKE[level(score)]} strokeWidth="5" strokeLinecap="round" strokeDasharray={length} initial={{ strokeDashoffset: length }} whileInView={{ strokeDashoffset: length * (1 - score / 100) }} viewport={{ once: true }} transition={{ duration: 0.8, ease: "easeOut" }} />}
      </svg>
      <span className="absolute inset-0 grid place-content-center text-sm font-extrabold tabular-nums" aria-hidden="true">{score === null ? "–" : <CountUp to={score} />}</span>
    </div>
  );
}

/** What was in the answer. These four things are what the score is made of. */
export function FoundIn({ found }: { found: NonNullable<Question["found"]> }) {
  const signs: { icon: ReactNode; label: string; got: 0 | 1 | 2; says: string }[] = [
    { icon: <MessageCircleQuestion />, label: "Answered", got: ({ no: 0, partly: 1, yes: 2 } as const)[found.answered], says: { no: "no", partly: "partly", yes: "yes" }[found.answered] },
    { icon: <Shapes />, label: "Details", got: ({ none: 0, some: 1, specific: 2 } as const)[found.detail], says: { none: "none", some: "a few", specific: "concrete" }[found.detail] },
    { icon: <CircleDashed />, label: "Reason why", got: found.reason ? 2 : 0, says: found.reason ? "given" : "missing" },
    { icon: <Ruler />, label: "Result", got: ({ none: 0, vague: 1, measured: 2 } as const)[found.result], says: { none: "missing", vague: "vague", measured: "measured" }[found.result] },
  ];
  return (
    <ul className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
      {signs.map((s) => (
        <li key={s.label} className={`flex items-center gap-2.5 rounded-xl border px-3 py-2 ${s.got === 2 ? "border-transparent bg-tint" : s.got === 1 ? "border-transparent bg-warn-tint" : "border-dashed border-line"}`}>
          <span className={`[&_svg]:size-5 ${s.got === 2 ? "text-brand-strong" : s.got === 1 ? "text-warn" : "text-muted"}`} aria-hidden="true">{s.icon}</span>
          <span className="min-w-0 flex-1 text-xs"><strong className="block text-ink">{s.label}</strong><span className={s.got === 2 ? "text-brand-strong" : s.got === 1 ? "text-warn" : "text-muted"}>{s.says}</span></span>
          {s.got === 2 ? <Check className="size-4 text-brand-strong" aria-hidden="true" /> : s.got === 0 && <X className="size-4 text-muted" aria-hidden="true" />}
        </li>
      ))}
    </ul>
  );
}

/** How long you spoke each time, in the order it happened. */
export function LengthChart({ lines }: { lines: Message[] }) {
  const counts = lines.filter((l) => l.speaker === "USER").map((l) => l.text.trim().split(/\s+/).length);
  const top = Math.max(...counts, 1);
  if (counts.length < 2) return null;
  return (
    <figure>
      <figcaption className="mb-3 text-sm font-semibold">Words each time you spoke</figcaption>
      <ol className="flex h-28 items-end gap-[3px]">
        {counts.map((n, i) => (
          <li key={i} title={`${n} words`} className="flex h-full min-w-0 flex-1 flex-col justify-end text-center">
            <span className={`text-xs text-muted tabular-nums ${counts.length > 12 ? "sr-only" : ""}`}>{n}</span>
            <motion.span className="mx-auto block w-full max-w-10 rounded-t bg-chart-1" initial={{ height: 0 }} whileInView={{ height: Math.max(3, (n / top) * 88) }} viewport={{ once: true }} transition={{ duration: 0.5, delay: Math.min(i, 12) * 0.04 }} />
          </li>
        ))}
      </ol>
      <div className="mt-1.5 flex justify-between border-t border-line pt-1.5 text-xs text-muted"><span>Start</span><span>End</span></div>
    </figure>
  );
}
