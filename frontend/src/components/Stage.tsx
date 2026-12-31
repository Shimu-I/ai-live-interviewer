import type { PointerEvent, ReactNode } from "react";
import { Robot, type Mood } from "./Robot";

/** Lets the light in a stage lean towards the pointer. */
export const lean = (e: PointerEvent<HTMLElement>) => {
  if (e.pointerType !== "mouse") return;
  const r = e.currentTarget.getBoundingClientRect();
  e.currentTarget.style.setProperty("--x", String((e.clientX - r.left) / r.width - 0.5));
  e.currentTarget.style.setProperty("--y", String((e.clientY - r.top) / r.height - 0.5));
};

/** Deep green with slow moving light. The same picture is behind the top of every page. */
export function Backdrop({ children }: { children?: ReactNode }) {
  return (
    <div aria-hidden="true" className="absolute inset-0 -z-10 overflow-hidden rounded-[inherit]">
      <div className="absolute inset-0 bg-linear-to-br from-[#04231a] via-[#07402d] to-[#04190f]" />
      <div className="hero-glow no-print absolute -top-1/4 right-[-5%] size-[46rem] max-w-[140%] rounded-full bg-[radial-gradient(closest-side,#1fd996aa,transparent)]" />
      <div className="hero-glow no-print absolute -bottom-1/3 left-[-8%] size-[40rem] max-w-[120%] rounded-full bg-[radial-gradient(closest-side,#0b8fa899,transparent)] [animation-delay:-6s]" />
      <div className="absolute inset-0 bg-[radial-gradient(#ffffff2e_1px,transparent_1.5px)] mask-[linear-gradient(transparent,black_30%,transparent_85%)] bg-size-[1.6rem_1.6rem]" />
      {children}
    </div>
  );
}

/** A panel with that light. It's dark in both themes, so what's on it uses the dark colours. */
export function Stage({ className = "", label, children }: { className?: string; label?: string; children: ReactNode }) {
  return <section data-theme="dark" aria-label={label} onPointerMove={lean} className={`print-whole relative isolate rounded-[2rem] bg-[#06301f] text-white shadow-card ${className}`}><Backdrop />{children}</section>;
}

/** The top of a page: what it is, one line about it, and the main thing to do. */
export function Banner({ title, text, icon, action, mood = "happy", robot = true, className = "", children }: {
  title: string; text?: ReactNode; icon?: ReactNode; action?: ReactNode; mood?: Mood; robot?: boolean; className?: string; children?: ReactNode;
}) {
  return (
    <Stage className={`flex flex-wrap items-center gap-x-6 gap-y-5 px-6 py-7 sm:px-9 ${className}`}>
      {icon && <span className="grid size-18 shrink-0 place-items-center rounded-3xl bg-mint text-[#04190f] shadow-[0_0_34px_#6fe3b255] [&_svg]:size-9">{icon}</span>}
      <div className="min-w-52 flex-1">
        <h1 className="text-3xl font-extrabold sm:text-4xl">{title}</h1>
        {text && <p className="mt-2 max-w-xl text-lg text-white/85">{text}</p>}
        {children}
      </div>
      {action}
      {robot && <Robot mood={mood} className="-mb-7 w-36 shrink-0 self-end max-md:hidden" />}
    </Stage>
  );
}

/** How far you are, on a stage. */
export function Progress({ done, of, words }: { done: number; of: number; words: string }) {
  return (
    <div className="mt-4 flex max-w-sm items-center gap-3">
      <span className="h-2 flex-1 overflow-hidden rounded-full bg-white/20"><span className="block h-full rounded-full bg-mint transition-[width] duration-500" style={{ width: `${of ? (done / of) * 100 : 0}%` }} /></span>
      <span className="text-sm font-bold tabular-nums" role="status">{done} of {of} {words}</span>
    </div>
  );
}

/** For a page with nothing in it yet. */
export function EmptyStage({ title, text, mood = "happy", children }: { title: string; text: string; mood?: Mood; children: ReactNode }) {
  return (
    <Stage className="grid min-h-[60dvh] place-content-center justify-items-center px-6 py-12 text-center">
      <Robot mood={mood} className="hero-float w-56" />
      <h1 className="mt-6 text-3xl font-extrabold sm:text-4xl">{title}</h1>
      <p className="mt-3 max-w-md text-lg text-white/85">{text}</p>
      <div className="mt-6 grid w-full max-w-md justify-items-center gap-2">{children}</div>
    </Stage>
  );
}
