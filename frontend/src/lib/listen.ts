import { useEffect, useRef, useState } from "react";

let playing: HTMLAudioElement | null = null;

/** Plays a sound, and says how loud it is so a robot can move its mouth to it. Only one
 * sound plays at a time in the whole app. */
export function useListen() {
  const [now, setNow] = useState<string | null>(null);
  const [loading, setLoading] = useState<string | null>(null);
  const audio = useRef<HTMLAudioElement | null>(null);
  const meter = useRef<{ ctx: AudioContext; node: AnalyserNode; data: Float32Array<ArrayBuffer> } | null>(null);

  useEffect(
    () => () => {
      audio.current?.pause();
      void meter.current?.ctx.close();
      meter.current = null;
    },
    [],
  );

  const play = async (url: string) => {
    if (now === url || loading === url) {
      audio.current?.pause();
      setLoading(null);
      return;
    }
    playing?.pause();
    if (!meter.current) {
      const ctx = new AudioContext();
      const node = ctx.createAnalyser();
      node.fftSize = 512;
      node.connect(ctx.destination);
      meter.current = { ctx, node, data: new Float32Array(512) };
    }
    void meter.current.ctx.resume();
    const a = new Audio(url);
    playing = audio.current = a;
    meter.current.ctx.createMediaElementSource(a).connect(meter.current.node);
    const stop = () => {
      setNow((n) => (n === url ? null : n));
      setLoading((l) => (l === url ? null : l));
    };
    a.onplaying = () => {
      setLoading(null);
      setNow(url);
    };
    a.onpause = a.onended = a.onerror = stop;
    setLoading(url);
    await a.play().catch(stop);
  };

  const [level] = useState(() => () => {
    const m = meter.current;
    if (!m) return 0;
    m.node.getFloatTimeDomainData(m.data);
    return Math.sqrt(m.data.reduce((sum, v) => sum + v * v, 0) / m.data.length);
  });
  return { now, loading, play, level };
}

export const sampleOf = (interviewer: string) => `/api/v1/interviewers/${interviewer}/sample`;
