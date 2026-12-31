import { useId, useState } from "react";
import { Link } from "react-router";
import type { Day, ScorePoint, Skill } from "../api/types";
import { CountUp } from "./CountUp";
import { motion } from "./ui";

/** The same numbers as text, for screen readers and anyone who prefers a table. */
function AsTable({ head, rows }: { head: string[]; rows: (string | number)[][] }) {
  return (
    <details className="no-print mt-3 text-sm text-muted">
      <summary className="w-fit cursor-pointer rounded font-medium hover:text-ink">Show as a table</summary>
      <table className="mt-2 w-full text-left tabular-nums">
        <thead><tr>{head.map((h) => <th key={h} className="py-1 pr-4 font-semibold">{h}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => <tr key={i} className="border-t border-line">{r.map((c, j) => <td key={j} className="py-1 pr-4">{c}</td>)}</tr>)}</tbody>
      </table>
    </details>
  );
}

function Tip({ x, y, value, label }: { x: number; y: number; value: string; label: string }) {
  return (
    <div role="status" className="pointer-events-none absolute z-10 -translate-x-1/2 -translate-y-full rounded-lg bg-ink px-2.5 py-1.5 text-center text-xs whitespace-nowrap text-page shadow-card" style={{ left: `${Math.max(12, Math.min(88, x))}%`, top: `${y}%`, marginTop: -8 }}>
      <strong className="block text-sm">{value}</strong>{label}
    </div>
  );
}

export function ActivityChart({ days }: { days: Day[] }) {
  const [over, setOver] = useState<number | null>(null);
  const top = Math.max(10, Math.ceil(Math.max(...days.map((d) => d.minutes)) / 10) * 10);
  const day = over === null ? null : days[over];
  return (
    <div>
      <div className="relative ml-8 h-40" onPointerLeave={() => setOver(null)}>
        {[0, 0.5, 1].map((f) => (
          <div key={f} className="absolute inset-x-0 border-t border-line" style={{ bottom: `${f * 100}%` }}>
            <span className="absolute -left-8 w-6 -translate-y-1/2 text-right text-xs text-muted tabular-nums">{top * f}</span>
          </div>
        ))}
        <div className="absolute inset-0 flex items-end">
          {days.map((d, i) => (
            <button key={i} type="button" tabIndex={d.count ? 0 : -1} aria-label={`${d.weekday} ${d.label}: ${d.minutes} minutes, ${d.count} interviews`} onPointerEnter={() => setOver(i)} onFocus={() => setOver(i)} onBlur={() => setOver(null)} className="flex h-full flex-1 cursor-default! items-end justify-center px-[2px]">
              <span className={`w-full max-w-6 rounded-t transition-all ${over === i ? "brightness-115" : ""} ${d.count ? "bg-chart-1" : ""}`} style={{ height: d.count ? `max(4px, ${(d.minutes / top) * 100}%)` : 0 }} />
            </button>
          ))}
        </div>
        {day && over !== null && <Tip x={((over + 0.5) / days.length) * 100} y={100 - (day.minutes / top) * 100} value={`${day.minutes} min`} label={`${day.weekday} ${day.label} · ${day.count} interview${day.count === 1 ? "" : "s"}`} />}
      </div>
      <div className="mt-1.5 ml-8 flex text-xs text-muted tabular-nums">{days.map((d, i) => <span key={i} className={`flex-1 text-center ${i % 2 ? "max-sm:invisible" : ""}`}>{d.label}</span>)}</div>
      <AsTable head={["Day", "Minutes", "Interviews"]} rows={days.filter((d) => d.count).map((d) => [`${d.weekday} ${d.label}`, d.minutes, d.count])} />
    </div>
  );
}

export function ScoreChart({ points }: { points: ScorePoint[] }) {
  const [over, setOver] = useState<number | null>(null);
  const x = (i: number) => (points.length === 1 ? 50 : 3 + (i / (points.length - 1)) * 94);
  const y = (s: number) => 100 - s;
  const line = points.map((p, i) => `${i ? "L" : "M"} ${x(i)} ${y(p.score)}`).join(" ");
  const last = points.length - 1;
  const point = over === null ? null : points[over];
  return (
    <div>
      <div
        className="relative ml-8 h-40"
        onPointerLeave={() => setOver(null)}
        onPointerMove={(e) => {
          const box = e.currentTarget.getBoundingClientRect();
          const at = ((e.clientX - box.left) / box.width) * 100;
          setOver(points.reduce((best, _p, i) => (Math.abs(x(i) - at) < Math.abs(x(best) - at) ? i : best), 0));
        }}
      >
        {[0, 50, 100].map((v) => (
          <div key={v} className="absolute inset-x-0 border-t border-line" style={{ bottom: `${v}%` }}><span className="absolute -left-8 w-6 -translate-y-1/2 text-right text-xs text-muted tabular-nums">{v}</span></div>
        ))}
        <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="absolute inset-0 h-full w-full overflow-visible" aria-hidden="true">
          <path d={`${line} L ${x(last)} 100 L ${x(0)} 100 Z`} className="fill-chart-1 opacity-10" />
          <path d={line} fill="none" className="stroke-chart-1" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
        </svg>
        {point && over !== null && <span className="absolute inset-y-0 w-px bg-muted/50" style={{ left: `${x(over)}%` }} aria-hidden="true" />}
        {points.map((p, i) => (
          <Link key={p.id} to={`/interviews/${p.id}/report`} aria-label={`${p.date}, ${p.role}: ${p.score}. Open the report`} onFocus={() => setOver(i)} onBlur={() => setOver(null)} className="absolute grid size-6 -translate-1/2 place-items-center rounded-full" style={{ left: `${x(i)}%`, top: `${y(p.score)}%` }}>
            <span className={`rounded-full bg-chart-1 ring-2 ring-surface transition-all ${over === i ? "size-3.5" : "size-2.5"}`} />
          </Link>
        ))}
        {over === null && points[last] && <span className="absolute -translate-x-full -translate-y-8 text-sm font-bold" style={{ left: `calc(${x(last)}% + 10px)`, top: `${y(points[last].score)}%` }}>{points[last].score}</span>}
        {point && over !== null && <Tip x={x(over)} y={y(point.score)} value={String(point.score)} label={`${point.role} · ${point.date}`} />}
      </div>
      <AsTable head={["Date", "Role", "Score"]} rows={points.map((p) => [p.date, p.role, p.score])} />
    </div>
  );
}

const SHORT: Record<string, string> = { role_knowledge: "Knowledge", problem_solving: "Problem solving", structure_clarity: "Structure", examples_evidence: "Examples" };

/** Five skills as a shape. The numbers are listed next to it, so the shape only has to show balance. */
export function SkillRadar({ skills }: { skills: Skill[] }) {
  const id = useId();
  const n = skills.length;
  const at = (i: number, f: number) => {
    const a = -Math.PI / 2 + (2 * Math.PI * i) / n;
    return [160 + 92 * f * Math.cos(a), 122 + 92 * f * Math.sin(a)] as const;
  };
  const shape = (f: (s: Skill) => number) => skills.map((s, i) => at(i, f(s) / 100).map((v) => v.toFixed(1)).join(",")).join(" ");
  const [over, setOver] = useState<string | null>(null);
  const both = skills.every((s) => s.latest !== null);
  return (
    <div className="grid items-center gap-5 sm:grid-cols-[1.1fr_1fr]">
      <div>
        <svg viewBox="0 0 320 238" role="img" aria-labelledby={id} className="w-full overflow-visible">
          <title id={id}>{skills.map((s) => `${s.label} ${s.score}`).join(", ")}</title>
          {[0.25, 0.5, 0.75, 1].map((f) => <polygon key={f} points={skills.map((_s, i) => at(i, f).join(",")).join(" ")} className="fill-none stroke-line" />)}
          {skills.map((s, i) => { const [x, y] = at(i, 1); return <line key={s.key} x1="160" y1="122" x2={x} y2={y} className="stroke-line" />; })}
          <polygon points={shape((s) => s.score)} className="fill-chart-1/15 stroke-chart-1" strokeWidth="2" strokeLinejoin="round" />
          {both && <polygon points={shape((s) => s.latest ?? 0)} className="fill-none stroke-chart-2" strokeWidth="2" strokeDasharray="5 4" strokeLinejoin="round" />}
          {skills.map((s, i) => { const [x, y] = at(i, s.score / 100); return <circle key={s.key} cx={x} cy={y} r={over === s.key ? 7.5 : 4.5} className="fill-chart-1 stroke-surface transition-all" strokeWidth="2" onPointerEnter={() => setOver(s.key)} onPointerLeave={() => setOver(null)} />; })}
          {skills.map((s, i) => {
            const [x, y] = at(i, 1.13);
            return <text key={s.key} x={x} y={y + 4} textAnchor={Math.abs(x - 160) < 12 ? "middle" : x > 160 ? "start" : "end"} className={`text-[11px] font-semibold ${over === s.key ? "fill-ink" : "fill-muted"}`}>{SHORT[s.key] ?? s.label}</text>;
          })}
        </svg>
        {both && (
          <div className="mt-1 flex justify-center gap-5 text-xs text-muted">
            <span className="flex items-center gap-1.5"><i className="h-0.5 w-5 bg-chart-1" />Average</span>
            <span className="flex items-center gap-1.5"><i className="w-5 border-t-2 border-dashed border-chart-2" />Latest</span>
          </div>
        )}
      </div>
      <SkillBars skills={skills} over={over} setOver={setOver} />
    </div>
  );
}

export function SkillBars({ skills, over, setOver }: { skills: Skill[]; over?: string | null; setOver?: (key: string | null) => void }) {
  return (
    <ul className="grid gap-3.5">
      {skills.map((s) => (
        <li key={s.key} onPointerEnter={() => setOver?.(s.key)} onPointerLeave={() => setOver?.(null)} className={`transition-opacity ${over && over !== s.key ? "opacity-50" : ""}`}>
          <div className="flex justify-between text-sm"><span className="font-medium">{s.label}</span><span className="font-bold tabular-nums">{s.score}</span></div>
          <div className="mt-1.5 h-2 rounded-full bg-sunken"><motion.div className="h-full rounded-full bg-chart-1" initial={{ width: 0 }} whileInView={{ width: `${s.score}%` }} viewport={{ once: true }} transition={{ duration: 0.8, ease: "easeOut" }} /></div>
        </li>
      ))}
    </ul>
  );
}

export function Ring({ score }: { score: number }) {
  const length = 2 * Math.PI * 52;
  return (
    <div className="relative size-36 shrink-0">
      <svg viewBox="0 0 120 120" className="size-full -rotate-90" aria-hidden="true">
        <circle cx="60" cy="60" r="52" fill="none" stroke="rgb(255 255 255 / .22)" strokeWidth="10" />
        <motion.circle cx="60" cy="60" r="52" fill="none" stroke="#8df0c6" strokeWidth="10" strokeLinecap="round" strokeDasharray={length} initial={{ strokeDashoffset: length }} animate={{ strokeDashoffset: length * (1 - score / 100) }} transition={{ duration: 1.1, ease: "easeOut" }} />
      </svg>
      <div className="absolute inset-0 grid place-content-center text-center"><span className="text-4xl font-extrabold tabular-nums"><CountUp to={score} /></span><span className="text-xs text-white/75">out of 100</span></div>
    </div>
  );
}
