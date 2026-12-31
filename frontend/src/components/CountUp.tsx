import { animate, useReducedMotion } from "motion/react";
import { useEffect, useRef } from "react";

/** A number that counts up to its value once. Screen readers get the final one. */
export function CountUp({ to, seconds = 1.1 }: { to: number; seconds?: number }) {
  const ref = useRef<HTMLSpanElement>(null);
  const still = useReducedMotion();
  useEffect(() => {
    if (still) return;
    const run = animate(0, to, { duration: seconds, ease: "easeOut", onUpdate: (v) => ref.current && (ref.current.textContent = String(Math.round(v))) });
    return () => run.stop();
  }, [to, seconds, still]);
  return (
    <>
      <span ref={ref} aria-hidden="true">{to}</span>
      <span className="sr-only">{to}</span>
    </>
  );
}
