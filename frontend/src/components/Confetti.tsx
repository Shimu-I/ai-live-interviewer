import { motion, useReducedMotion } from "motion/react";
import { useState } from "react";

const COLOURS = ["#6fe3b2", "#8df0c6", "#f2bd5c", "#8f7be8", "#ffffff"];

const scatter = () =>
  Array.from({ length: 36 }, (_, i) => ({ x: (Math.random() - 0.5) * 620, up: -70 * Math.random(), y: 120 + Math.random() * 220, turn: Math.random() * 720 - 360, size: 6 + Math.random() * 6, colour: COLOURS[i % COLOURS.length], wait: Math.random() * 0.25 }));

/** A short burst, for beating your best score. */
export function Confetti() {
  const still = useReducedMotion();
  const [pieces] = useState(scatter);
  if (still) return null;
  return (
    <div aria-hidden="true" className="no-print pointer-events-none absolute inset-0 overflow-hidden">
      {pieces.map((p, i) => (
        <motion.i key={i} className="absolute top-1/4 left-1/2 rounded-[2px]" style={{ width: p.size, height: p.size * 0.6, background: p.colour }} initial={{ opacity: 1, x: 0, y: 0 }} animate={{ opacity: [1, 1, 0], x: p.x, y: [p.up, p.y], rotate: p.turn }} transition={{ duration: 1.9, delay: 0.7 + p.wait, ease: "easeOut" }} />
      ))}
    </div>
  );
}
