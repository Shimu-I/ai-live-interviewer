import { useEffect, useRef } from "react";

const WAVES = [
  { height: 34, length: 1.6, speed: 0.55, look: "stroke-[#6fe3b2] opacity-70", width: 3 },
  { height: 52, length: 1.1, speed: -0.38, look: "stroke-[#35c792] opacity-45", width: 2.5 },
  { height: 70, length: 0.8, speed: 0.26, look: "stroke-[#8fd8ff] opacity-30", width: 2 },
];
const line = (w: (typeof WAVES)[number], time: number, loud: number) => {
  let d = "";
  for (let x = 0; x <= 1200; x += 20) {
    const calm = Math.sin((x / 1200) * Math.PI) ** 2; // flat at both ends
    const y = 100 + Math.sin((x / 190) * w.length + time * w.speed * 3) * w.height * calm * (0.5 + loud);
    d += `${x ? "L" : "M"}${x} ${y.toFixed(1)}`;
  }
  return d;
};

/** Slow waves that rise with the voice that is playing. Only a picture, so it's hidden from screen readers. */
export function SoundWaves({ level, className = "" }: { level: () => number; className?: string }) {
  const svg = useRef<SVGSVGElement>(null);
  useEffect(() => {
    const paths = svg.current?.querySelectorAll("path");
    if (!svg.current || !paths) return;
    const draw = (time: number, loud: number) => paths.forEach((p, i) => p.setAttribute("d", line(WAVES[i]!, time, loud)));
    draw(0, 0);
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let frame = 0;
    let loud = 0;
    const step = (now: number) => {
      loud += (Math.min(1.3, level() * 9) - loud) * 0.18;
      draw(now / 1000, loud);
      frame = requestAnimationFrame(step);
    };
    // Rests while it's scrolled out of view.
    const seen = new IntersectionObserver(([e]) => {
      cancelAnimationFrame(frame);
      if (e?.isIntersecting) frame = requestAnimationFrame(step);
    });
    seen.observe(svg.current);
    return () => {
      seen.disconnect();
      cancelAnimationFrame(frame);
    };
  }, [level]);
  return (
    <svg ref={svg} viewBox="0 0 1200 200" preserveAspectRatio="none" aria-hidden="true" className={className}>
      {WAVES.map((w) => <path key={w.speed} fill="none" className={w.look} strokeWidth={w.width} vectorEffect="non-scaling-stroke" />)}
    </svg>
  );
}
