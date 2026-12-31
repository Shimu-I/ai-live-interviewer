import { useEffect, useRef } from "react";

/** Bars that move with a sound level, drawn without re-rendering the page. */
export function Meter({ level, bars = 24, className = "h-8 bg-brand" }: { level: () => number; bars?: number; className?: string }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let frame = 0;
    let shown = 0;
    const draw = (t: number) => {
      shown += (Math.min(1, level() * 7) - shown) * 0.25;
      const items = box.current?.children ?? [];
      for (let i = 0; i < items.length; i++) {
        const hill = 1 - Math.abs(i - (items.length - 1) / 2) / (items.length / 2);
        const move = 0.55 + 0.45 * Math.sin(t / 110 + i * 1.7);
        (items[i] as HTMLElement).style.scale = `1 ${0.12 + shown * hill * move * 0.88}`;
      }
      frame = requestAnimationFrame(draw);
    };
    frame = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(frame);
  }, [level]);
  const [height, colour] = className.split(" ");
  return <div ref={box} aria-hidden="true" className={`flex items-center justify-center gap-1 ${height}`}>{Array.from({ length: bars }, (_, i) => <i key={i} className={`h-full w-1 rounded-full ${colour}`} />)}</div>;
}
