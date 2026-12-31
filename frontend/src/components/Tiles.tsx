import { Check } from "lucide-react";
import { useId, type ReactNode } from "react";

/** One choice out of a few, each with a picture. Real radio buttons, so the keyboard and screen readers work. */
export function Tiles<T extends string | number>({ legend, value, options, onChange, className }: {
  legend: string; value: T; options: { value: T; label: string; hint?: string; picture: ReactNode }[]; onChange: (v: T) => void; className: string;
}) {
  const id = useId();
  return (
    <fieldset>
      <legend className="mb-2.5 font-bold">{legend}</legend>
      <div className={`grid gap-2.5 ${className}`}>
        {options.map((o) => {
          const on = o.value === value;
          return (
            <label key={String(o.value)} className={`relative flex flex-col rounded-2xl border-2 p-4 transition has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-brand ${on ? "border-brand bg-tint" : "border-line bg-surface hover:-translate-y-0.5 hover:border-brand"} ${o.hint ? "" : "items-center text-center"}`}>
              <input type="radio" name={id} aria-label={o.label} aria-describedby={o.hint ? `${id}-${o.value}` : undefined} className="sr-only" checked={on} onChange={() => onChange(o.value)} />
              <span aria-hidden="true" className={`grid size-12 place-items-center rounded-2xl transition [&_svg]:size-6 ${on ? "bg-brand text-on-brand" : "bg-sunken text-brand-strong"}`}>{o.picture}</span>
              <span className="mt-3 font-bold">{o.label}</span>
              {o.hint && <span id={`${id}-${o.value}`} className="mt-0.5 text-sm text-muted">{o.hint}</span>}
              {on && <span aria-hidden="true" className="absolute -top-2 -right-2 grid size-6 place-items-center rounded-full bg-brand text-on-brand"><Check className="size-3.5" strokeWidth={3} /></span>}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

/** Bars that rise, like the strength of a signal. */
export const Rising = ({ on, of }: { on: number; of: number }) => (
  <svg viewBox="0 0 24 24" fill="currentColor">
    {Array.from({ length: of }, (_, i) => {
      const w = 20 / of;
      const h = 6 + (i / Math.max(1, of - 1)) * 14;
      return <rect key={i} x={2 + i * w} y={22 - h} width={w - 1.4} height={h} rx="1.2" opacity={i < on ? 1 : 0.25} />;
    })}
  </svg>
);

/** A clock with the part of an hour that it takes. */
export const Dial = ({ minutes }: { minutes: number }) => {
  const round = 2 * Math.PI * 5;
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
      <circle cx="12" cy="12" r="10.5" strokeWidth="1.8" />
      <circle cx="12" cy="12" r="5" strokeWidth="8" opacity="0.9" transform="rotate(-90 12 12)" strokeDasharray={`${Math.min(1, minutes / 60) * round} ${round}`} />
    </svg>
  );
};
