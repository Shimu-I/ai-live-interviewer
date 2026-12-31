import { AnimatePresence, motion } from "motion/react";
import { useEffect, useRef, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode } from "react";
import { Link, type LinkProps } from "react-router";

const BUTTON = {
  primary: "bg-brand text-on-brand hover:bg-brand-strong shadow-card",
  quiet: "bg-surface text-ink border border-line hover:border-brand hover:text-brand-strong",
  ghost: "text-muted hover:text-ink hover:bg-tint",
  danger: "bg-bad-tint text-bad hover:brightness-95",
};
const SIZE = { md: "h-11 px-5 text-[0.95rem]", lg: "h-13 px-7 text-base", sm: "h-9 px-3.5 text-sm" };
type Look = { look?: keyof typeof BUTTON; size?: keyof typeof SIZE };

export const buttonClass = ({ look = "primary", size = "md" }: Look = {}) =>
  `inline-flex items-center justify-center gap-2 rounded-full font-semibold whitespace-nowrap transition active:scale-[0.98] disabled:opacity-50 disabled:active:scale-100 ${BUTTON[look]} ${SIZE[size]}`;

export function Button({ look, size, busy, className = "", children, ...rest }: Look & { busy?: boolean } & ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button type="button" {...rest} disabled={busy || rest.disabled} aria-busy={busy} className={`${buttonClass({ look, size })} ${className}`}>
      {busy && <span className="size-4 animate-spin rounded-full border-2 border-current border-r-transparent" />}
      {children}
    </button>
  );
}

export function ButtonLink({ look, size, className = "", ...rest }: Look & LinkProps) {
  return <Link {...rest} className={`${buttonClass({ look, size })} ${className}`} />;
}

export function Card({ title, icon, aside, className = "", children }: { title?: string; icon?: ReactNode; aside?: ReactNode; className?: string; children: ReactNode }) {
  return (
    <section className={`print-whole rounded-card border border-line bg-surface p-5 shadow-card sm:p-6 ${className}`}>
      {title && (
        <header className="mb-4 flex flex-wrap items-center gap-x-3 gap-y-2">
          {icon && <span className="grid size-10 place-items-center rounded-xl bg-tint text-brand-strong [&_svg]:size-5">{icon}</span>}
          <h2 className="text-xl font-extrabold">{title}</h2>
          {aside && <div className="ml-auto text-sm text-muted">{aside}</div>}
        </header>
      )}
      {children}
    </section>
  );
}

export function Field({ label, hint, className = "", ...rest }: { label: string; hint?: string } & InputHTMLAttributes<HTMLInputElement>) {
  return (
    <label className={`block cursor-auto! ${className}`}>
      <span className="mb-1.5 block text-sm font-semibold">{label}</span>
      <input {...rest} className="h-12 w-full rounded-xl border border-line bg-page px-4 text-base outline-none transition placeholder:text-muted/70 focus:border-brand focus:ring-3 focus:ring-brand/20" />
      {hint && <span className="mt-1.5 block text-sm text-muted">{hint}</span>}
    </label>
  );
}

/** Shows one part of a page out of a few. */
export function Tabs<T extends string>({ label, value, options, onChange, className = "" }: { label: string; value: T; options: { value: T; label: ReactNode }[]; onChange: (v: T) => void; className?: string }) {
  return (
    <div role="group" aria-label={label} className={`flex w-fit max-w-full flex-wrap gap-1 rounded-3xl border border-line bg-surface p-1 ${className}`}>
      {options.map((o) => <button key={o.value} type="button" aria-pressed={value === o.value} onClick={() => onChange(o.value)} className={`flex-1 rounded-full px-4 py-2 text-sm font-semibold whitespace-nowrap transition ${value === o.value ? "bg-brand text-on-brand" : "text-muted hover:bg-tint hover:text-ink"}`}>{o.label}</button>)}
    </div>
  );
}

export function Notice({ tone = "bad", children, action }: { tone?: "bad" | "warn" | "good"; children: ReactNode; action?: ReactNode }) {
  const look = { bad: "bg-bad-tint text-bad", warn: "bg-warn-tint text-warn", good: "bg-tint text-brand-strong" }[tone];
  return (
    <div role={tone === "bad" ? "alert" : "status"} className={`flex flex-wrap items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium ${look}`}>
      <div className="min-w-0 flex-1">{children}</div>
      {action}
    </div>
  );
}

export function Loading({ label = "Loading" }: { label?: string }) {
  return (
    <div role="status" className="grid place-items-center py-24 text-muted">
      <div className="flex items-end gap-1" aria-hidden="true">
        {[0, 1, 2, 3, 4].map((i) => (
          <motion.span key={i} className="w-1.5 rounded-full bg-brand" animate={{ height: [8, 26, 8] }} transition={{ duration: 0.9, repeat: Infinity, delay: i * 0.1 }} />
        ))}
      </div>
      <span className="mt-4 text-sm">{label}</span>
    </div>
  );
}

export const scoreTone = (score: number | null) =>
  score === null ? "text-muted bg-sunken" : score >= 75 ? "text-brand-strong bg-tint" : score >= 55 ? "text-warn bg-warn-tint" : "text-bad bg-bad-tint";
export const scoreWord = (score: number) => (score >= 90 ? "Exceptional" : score >= 75 ? "Strong" : score >= 60 ? "Acceptable" : score >= 40 ? "Below the bar" : "Weak");

export function Score({ value }: { value: number | null }) {
  return <span className={`inline-block min-w-11 rounded-full px-2.5 py-1 text-center text-sm font-bold tabular-nums ${scoreTone(value)}`}>{value ?? "–"}</span>;
}

/** A question that blocks the page: the browser's own dialog, so focus and Escape just work. */
export function Confirm({ open, title, children, yes, danger, onYes, onNo, busy }: {
  open: boolean; title: string; children: ReactNode; yes: string; danger?: boolean; busy?: boolean; onYes: () => void; onNo: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);
  return (
    <dialog ref={ref} onCancel={onNo} onClose={onNo} aria-label={title} className="m-auto w-[min(26rem,calc(100vw-2rem))] rounded-card border border-line bg-surface p-6 text-ink shadow-card backdrop:bg-black/45 backdrop:backdrop-blur-sm">
      <h2 className="text-xl font-bold">{title}</h2>
      <div className="mt-2 text-muted">{children}</div>
      <div className="mt-6 flex justify-end gap-2">
        <Button look="quiet" onClick={onNo}>Cancel</Button>
        <Button look={danger ? "danger" : "primary"} busy={busy} onClick={onYes}>{yes}</Button>
      </div>
    </dialog>
  );
}

export function Appear({ children, delay = 0, className, item }: { children: ReactNode; delay?: number; className?: string; item?: boolean }) {
  const Tag = item ? motion.li : motion.div;
  return (
    <Tag className={className} initial={{ opacity: 0, y: 14 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, margin: "-40px" }} transition={{ duration: 0.45, delay, ease: "easeOut" }}>
      {children}
    </Tag>
  );
}

export { AnimatePresence, motion };
