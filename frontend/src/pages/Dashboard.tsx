import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { ArrowRight, BarChart3, CalendarDays, Flame, History, Repeat2, Sparkles, Star, Target, TrendingUp } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Link } from "react-router";
import { api } from "../api/client";
import type { Dashboard as Data, HistoryRow } from "../api/types";
import { ActivityChart, ScoreChart, SkillRadar } from "../components/charts";
import { Robot } from "../components/Robot";
import { ButtonLink, Card, Loading, Notice, Score } from "../components/ui";
import { useMe, useTitle } from "../lib/hooks";

const FILTERS = [["all", "All"], ["completed", "Completed"], ["quit", "Ended early"], ["expired", "Time ran out"]] as const;

export default function Dashboard() {
  useTitle("Dashboard");
  const me = useMe().data;
  const [status, setStatus] = useState("all");
  const query = useQuery({ queryKey: ["dashboard", status], queryFn: () => api.dashboard(status), placeholderData: keepPreviousData });
  if (query.isPending) return <Loading />;
  if (query.isError) return <Notice>{query.error.message}</Notice>;
  const d = query.data;
  const name = me?.full_name?.split(" ")[0];
  if (!d.has_data) return <Empty name={name} />;
  return (
    <div className="grid grid-cols-1 gap-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-3xl font-extrabold">{name ? `Welcome back, ${name}` : "Welcome back"}</h1>
        <ButtonLink to="/setup">New interview <ArrowRight className="size-4.5" /></ButtonLink>
      </div>
      <Stats d={d} />
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <Card title="Minutes practised" icon={<CalendarDays />} aside="Last 14 days"><ActivityChart days={d.days} /></Card>
        {d.scores.length > 0 && <Card title="Scores over time" icon={<TrendingUp />}><ScoreChart points={d.scores} /></Card>}
        {d.skills.length > 2 && <Card title="Your skills" icon={<BarChart3 />} className={d.scores.length ? "" : "xl:col-span-2"}><SkillRadar skills={d.skills} /><Strong d={d} /></Card>}
        {d.focus.length > 0 && <Focus d={d} />}
      </div>
      {d.themes.length > 0 && <Themes d={d} />}
      <Card title="Your interviews" icon={<History />}>
        <div role="group" aria-label="Filter" className="mb-4 flex flex-wrap gap-2">
          {FILTERS.map(([key, label]) => (
            <button key={key} type="button" aria-pressed={status === key} onClick={() => setStatus(key)} className={`rounded-full border px-3.5 py-1.5 text-sm font-semibold transition ${status === key ? "border-brand bg-brand text-on-brand" : "border-line hover:border-brand"}`}>{label}</button>
          ))}
        </div>
        <ul className={`divide-y divide-line transition-opacity ${query.isPlaceholderData ? "opacity-50" : ""}`}>
          {d.history.map((h) => <Row key={h.id} h={h} />)}
          {!d.history.length && <li className="py-6 text-center text-muted">No interviews like that yet.</li>}
        </ul>
      </Card>
    </div>
  );
}

function Stat({ icon, value, label, note }: { icon: ReactNode; value: ReactNode; label: string; note?: string }) {
  return (
    <div className="rounded-card border border-line bg-surface p-4 shadow-card sm:p-5">
      <div className="flex items-center gap-2 text-sm font-medium text-muted [&_svg]:size-4.5 [&_svg]:text-brand">{icon}{label}</div>
      <div className="mt-2 text-3xl font-extrabold tabular-nums">{value}</div>
      {note && <div className="mt-0.5 text-sm text-muted">{note}</div>}
    </div>
  );
}

function Stats({ d }: { d: Data }) {
  const trend = d.trend === null ? undefined : d.trend > 0 ? `Up ${Math.round(d.trend)} lately` : d.trend < 0 ? `Down ${Math.round(-d.trend)} lately` : "Steady lately";
  return (
    <div className="grid grid-cols-2 gap-3 sm:gap-5 xl:grid-cols-4">
      <Stat icon={<History />} label="Interviews" value={d.given} note={`${d.completed} completed`} />
      <Stat icon={<CalendarDays />} label="Minutes practised" value={Math.round(d.minutes_total)} />
      <Stat icon={<Star />} label="Average score" value={d.average ?? "–"} note={trend ?? (d.best !== null ? `Best ${d.best}` : "After your first report")} />
      <Stat icon={<Flame />} label="Days in a row" value={d.streak} note={`${d.week_interviews} ${d.week_interviews === 1 ? "interview" : "interviews"} this week`} />
    </div>
  );
}

function Focus({ d }: { d: Data }) {
  return (
    <Card title="Work on these next" icon={<Target />} className="flex flex-col">
      <ol className="grid gap-5">
        {d.focus.map((f) => (
          <li key={f.key}>
            <div className="flex items-baseline justify-between gap-3"><strong>{f.label}</strong><span className="text-sm text-muted tabular-nums">{f.avg} now, aim for {f.goal}</span></div>
            <div className="relative mt-2 h-2 rounded-full bg-sunken">
              <div className="h-full rounded-full bg-chart-1" style={{ width: `${f.avg}%` }} />
              <span className="absolute -top-1 h-4 w-0.5 rounded bg-ink" style={{ left: `${f.goal}%` }} aria-hidden="true" />
            </div>
            <p className="mt-2 text-sm text-muted">{f.action}</p>
          </li>
        ))}
      </ol>
    </Card>
  );
}

function Strong({ d }: { d: Data }) {
  if (!d.strengths.length) return null;
  return (
    <div className="mt-6 border-t border-line pt-4">
      <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold"><Sparkles className="size-4 text-brand" />What you do well</h3>
      <ul className="flex flex-wrap gap-2">{d.strengths.map((s) => <li key={s.label} className="rounded-full bg-tint px-3 py-1 text-sm font-medium text-brand-strong">{s.label}</li>)}</ul>
    </div>
  );
}

function Themes({ d }: { d: Data }) {
  return (
    <Card title="What keeps coming up" icon={<Repeat2 />}>
      <ul className="grid gap-x-8 gap-y-6 md:grid-cols-2">
        {d.themes.map((t) => (
          <li key={t.key}>
            <div className="flex items-baseline justify-between gap-3"><strong>{t.label}</strong><span className="text-sm text-muted">{t.interviews} of {t.total} {t.total === 1 ? "report" : "reports"}</span></div>
            <p className="mt-1">{t.tip}</p>
            <details className="mt-1.5 text-sm text-muted">
              <summary className="w-fit cursor-pointer rounded font-medium hover:text-ink">What your reports said</summary>
              <ul className="mt-2 grid list-disc gap-1 pl-5">{t.issues.map((i) => <li key={i}>{i}</li>)}</ul>
            </details>
          </li>
        ))}
      </ul>
    </Card>
  );
}

function Row({ h }: { h: HistoryRow }) {
  const open = !["COMPLETED", "QUIT", "TIME_EXPIRED"].includes(h.status);
  const writing = h.eval_status === "PENDING";
  return (
    <li>
      <Link to={open ? `/interviews/${h.id}` : `/interviews/${h.id}/report`} className="group -mx-3 flex items-center gap-4 rounded-xl px-3 py-3 transition hover:bg-sunken">
        <Score value={h.score} />
        <span className="min-w-0 flex-1">
          <span className="block truncate font-bold">{h.role}</span>
          <span className="block truncate text-sm text-muted">{h.date_label}, {h.time_label} · {h.status === "CREATED" ? "Not started" : `${h.duration_label} · ${h.status_label}`}</span>
        </span>
        <span className="text-sm font-semibold text-brand-strong max-sm:hidden">{open ? (h.status === "CREATED" ? "Start" : "Continue") : writing ? "Being written" : "Report"}</span>
        <ArrowRight className="size-4.5 text-muted transition group-hover:translate-x-0.5" aria-hidden="true" />
      </Link>
    </li>
  );
}

function Empty({ name }: { name?: string }) {
  return (
    <div className="mx-auto grid max-w-lg justify-items-center py-10 text-center">
      <Robot mood="happy" className="w-56" />
      <h1 className="mt-6 text-3xl font-extrabold">{name ? `Hello, ${name}` : "Hello"}</h1>
      <p className="mt-2 text-muted">After your first interview, your scores and what to work on will be here.</p>
      <ButtonLink to="/setup" size="lg" className="mt-6">Set up your first interview <ArrowRight className="size-4.5" /></ButtonLink>
    </div>
  );
}
