import { Check, Eye, Flag, Lightbulb, ListOrdered, MapPin, Sparkles, TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";
import type { Found, Strategy } from "../api/types";

const PICTURES: Record<Strategy["steps"][number]["shows"], ReactNode> = { answered: <MapPin />, detail: <ListOrdered />, reason: <Lightbulb />, result: <Flag /> };

const lower = (text: string) => text.charAt(0).toLowerCase() + text.slice(1);

/** Whether the answer already had what a step is for. */
function had(found: Found, step: Strategy["steps"][number]["shows"]): boolean {
  if (found.answered === "no") return false;
  return { answered: found.answered === "yes", detail: found.detail === "specific", reason: found.reason, result: found.result === "measured" }[step];
}

/** How to approach a question, as a path of four steps. With `found` it shows which of them the answer had. */
export function StrategyFlow({ strategy, found, busy = false, title = "How to approach it" }: { strategy: Strategy; found?: Found | null; busy?: boolean; title?: string }) {
  const cues = strategy.steps.some((s) => s.cues.length > 0);
  return (
    <section aria-label={title} className="mt-4 rounded-2xl border border-line bg-page p-4 sm:p-5">
      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <h4 className="font-extrabold">{title}</h4>
        <span className="font-semibold text-brand-strong">{strategy.name}</span>
      </div>
      <p className="mt-1.5 flex gap-2 text-sm text-muted"><Eye className="mt-0.5 size-4 shrink-0" aria-hidden="true" /><span>They want to see {lower(strategy.looks_for)}</span></p>
      <ol className="mt-4 grid gap-y-4 lg:grid-cols-4 lg:gap-x-4">
        {strategy.steps.map((s, i) => {
          const done = found ? had(found, s.shows) : null;
          return (
            <li key={s.title} className="relative flex gap-3.5 lg:flex-col lg:gap-2.5">
              {i < strategy.steps.length - 1 && <i aria-hidden="true" className="absolute border-dashed border-line max-lg:top-11 max-lg:-bottom-4 max-lg:left-5 max-lg:border-l-2 lg:top-5 lg:right-[-1rem] lg:left-11 lg:border-t-2" />}
              <span aria-hidden="true" className={`relative grid size-10 shrink-0 place-items-center rounded-full border-2 [&>svg]:size-4.5 ${done ? "border-brand bg-brand text-on-brand" : done === false ? "border-warn bg-warn-tint text-warn" : "border-brand bg-tint text-brand-strong"}`}>{PICTURES[s.shows]}</span>
              <div className="min-w-0">
                <h5 className="leading-snug font-bold">{i + 1}. {s.title}</h5>
                {done !== null && <span className={`mt-1 inline-flex items-center gap-1 text-xs font-bold ${done ? "text-brand-strong" : "text-warn"}`}>{done ? <><Check className="size-3.5" aria-hidden="true" />You did this</> : "Add this next time"}</span>}
                <p className="mt-1 text-sm text-muted">{s.hint}</p>
                {s.cues.length > 0 && <ul aria-label="Things to think of" className="mt-2 flex flex-wrap gap-1.5">{s.cues.map((c) => <li key={c} className="rounded-lg bg-tint px-2 py-1 text-xs font-semibold text-brand-strong">{c}</li>)}</ul>}
              </div>
            </li>
          );
        })}
      </ol>
      {busy && !cues && <p role="status" className="no-print mt-4 flex items-center gap-2 text-sm text-muted"><Sparkles className="size-4 animate-pulse text-brand" aria-hidden="true" />Thinking of cues for this question</p>}
      <p className="mt-4 flex gap-2 border-t border-line pt-3 text-sm"><TriangleAlert className="mt-0.5 size-4 shrink-0 text-warn" aria-hidden="true" /><span><strong>Watch out for:</strong> {lower(strategy.avoid)}</span></p>
    </section>
  );
}
