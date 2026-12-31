import { useEffect, useRef, useState } from "react";
import robot from "../assets/robot.webp";

export type Mood = "calm" | "listening" | "thinking" | "speaking" | "happy" | "asleep";

const EYE_LEFT = 172;
const EYE_RIGHT = 297;
const EYE_Y = 217;

/** Each interviewer has a colour of their own. Maya keeps the green of the app. */
const HUE: Record<string, number> = { claire: 45, marcus: 100, emma: 165, george: -115 };

/**
 * The interviewer. The picture stays still; the face on its screen is drawn live, so it
 * blinks, looks up while it thinks, and its mouth follows the sound of its own voice.
 * `level` returns how loud the voice is right now, 0 to 1.
 */
export function Robot({ mood = "calm", level, who, className = "" }: { mood?: Mood; level?: () => number; who?: string; className?: string }) {
  const mouth = useRef<SVGPathElement>(null);
  const eyes = useRef<SVGGElement>(null);
  const box = useRef<HTMLDivElement>(null);
  const [blink, setBlink] = useState(false);

  useEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let timer = 0;
    const next = () => {
      timer = window.setTimeout(() => {
        setBlink(true);
        window.setTimeout(() => setBlink(false), 130);
        next();
      }, 2400 + Math.random() * 3200);
    };
    next();
    return () => clearTimeout(timer);
  }, []);

  const watches = mood !== "thinking" && mood !== "asleep";
  useEffect(() => {
    const group = eyes.current;
    if (!group || !watches || !matchMedia("(hover: hover) and (prefers-reduced-motion: no-preference)").matches) return;
    const follow = (e: PointerEvent) => {
      const r = box.current?.getBoundingClientRect();
      if (!r) return;
      const dx = e.clientX - (r.left + r.width / 2);
      const dy = e.clientY - (r.top + r.height / 2);
      const far = Math.min(1, Math.hypot(dx, dy) / 420) / (Math.hypot(dx, dy) || 1);
      group.style.transform = `translate(${dx * far * 13}px, ${dy * far * 9}px)`;
    };
    addEventListener("pointermove", follow, { passive: true });
    return () => {
      removeEventListener("pointermove", follow);
      group.style.transform = "";
    };
  }, [watches]);

  useEffect(() => {
    const path = mouth.current;
    if (!path) return;
    const smile = "M 217 252 Q 235 270 253 252 Q 235 270 217 252 Z";
    if (mood !== "speaking" || !level) {
      path.setAttribute("d", mood === "thinking" || mood === "asleep" ? "M 224 260 Q 235 260 246 260 Q 235 260 224 260 Z" : smile);
      return;
    }
    let frame = 0;
    let open = 0;
    const draw = () => {
      open += (Math.min(1, level() * 3.2) - open) * 0.4;
      const h = 4 + open * 24;
      path.setAttribute("d", `M 217 254 Q 235 ${254 + h * 0.35} 253 254 Q 235 ${258 + h * 1.6} 217 254 Z`);
      frame = requestAnimationFrame(draw);
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, [mood, level]);

  const open = mood === "listening" || mood === "thinking";
  const look = mood === "thinking" ? "translate(5px, -9px)" : "none";
  const eye = (x: number) =>
    blink || mood === "asleep" ? (
      <path d={`M ${x - 21} ${EYE_Y + 4} h 42`} />
    ) : open ? (
      <ellipse cx={x} cy={EYE_Y} rx="13" ry="19" fill="#5ff5c0" stroke="none" />
    ) : (
      <path d={`M ${x - 25} ${EYE_Y + 12} Q ${x} ${EYE_Y - 34} ${x + 25} ${EYE_Y + 12}`} />
    );

  return (
    <div ref={box} className={`relative ${className}`} style={HUE[who ?? ""] ? { filter: `hue-rotate(${HUE[who ?? ""]}deg)` } : undefined} aria-hidden="true">
      <img src={robot} alt="" className="block w-full select-none" draggable={false} />
      <svg viewBox="0 0 460 455" className="absolute inset-0 h-full w-full">
        <defs>
          <radialGradient id="screen" cx="50%" cy="50%" r="62%">
            <stop offset="0.72" stopColor="#02090f" />
            <stop offset="1" stopColor="#02090f" stopOpacity="0" />
          </radialGradient>
          <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="4" result="b" />
            <feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge>
          </filter>
        </defs>
        {/* Hides the face that is part of the picture. */}
        <rect x="118" y="166" width="234" height="122" rx="44" fill="url(#screen)" />
        <rect x="136" y="180" width="198" height="94" rx="34" fill="#02090f" />
        <g fill="none" stroke="#5ff5c0" strokeWidth="9" strokeLinecap="round" filter="url(#glow)">
          <g style={{ transform: look, transition: "transform .5s ease" }}>
            <g ref={eyes} style={{ transition: "transform .18s ease-out" }}>{eye(EYE_LEFT)}{eye(EYE_RIGHT)}</g>
          </g>
          <path ref={mouth} strokeWidth="7" strokeLinejoin="round" fill="#5ff5c0" />
        </g>
      </svg>
    </div>
  );
}
