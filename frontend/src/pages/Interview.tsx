import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, FileUser, Keyboard, Mic, MicOff, Pause, Play, RotateCcw, Send, Settings2, Square } from "lucide-react";
import { useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import { Navigate, useNavigate, useParams } from "react-router";
import { api } from "../api/client";
import type { InterviewOut } from "../api/types";
import { ReportView } from "../components/ReportView";
import { Meter } from "../components/Meter";
import { Robot, type Mood } from "../components/Robot";
import { NAV, SiteHeader } from "../components/Shell";
import { AnimatePresence, Button, ButtonLink, Confirm, Loading, motion, Notice } from "../components/ui";
import { useTitle } from "../lib/hooks";
import { LiveInterview, type LiveState, type Phase } from "../voice/live";
import { Mic as Microphone } from "../voice/mic";
import { clock } from "../voice/words";

export default function Interview() {
  const id = useParams().id!;
  const interview = useQuery({ queryKey: ["interview", id], queryFn: () => api.interview(id), staleTime: Infinity, gcTime: 0 });
  useTitle(interview.data ? `${interview.data.job_role} interview` : "Interview");
  if (interview.isPending) return <Loading />;
  if (interview.isError) return <div className="mx-auto max-w-md p-8"><Notice action={<ButtonLink to="/dashboard" look="quiet" size="sm">Dashboard</ButtonLink>}>{interview.error.message}</Notice></div>;
  if (["COMPLETED", "QUIT", "TIME_EXPIRED"].includes(interview.data.status)) return <Navigate to={`/interviews/${id}/report`} replace />;
  return <Room interview={interview.data} />;
}

function Room({ interview }: { interview: InterviewOut }) {
  const [live, setLive] = useState<LiveInterview | null>(null);
  useEffect(() => {
    const session = new LiveInterview(interview.id, interview.seconds, interview.messages.map((m) => ({ id: m.id, who: m.speaker, text: m.text })));
    session.connect();
    // The session owns a socket, so it has to be made here and closed on the way out.
    // oxlint-disable-next-line react/set-state-in-effect
    setLive(session);
    return () => session.close();
  }, [interview]);
  return live ? <Conversation live={live} interview={interview} /> : <Loading />;
}

const MOOD: Record<Phase, Mood> = {
  connecting: "asleep", preparing: "thinking", ready: "happy", speaking: "speaking", thinking: "thinking", listening: "listening",
  paused: "asleep", stuck: "thinking", lost: "asleep", ended: "happy",
};

function Conversation({ live, interview }: { live: LiveInterview; interview: InterviewOut }) {
  const s = useSyncExternalStore(live.subscribe, live.snapshot);
  const client = useQueryClient();
  const [asking, setAsking] = useState(false);
  const [leaving, setLeaving] = useState<{ to: string; paused: boolean } | null>(null);
  const go = useNavigate();
  const [joined, setJoined] = useState(false);
  const name = interview.interviewer.name;
  const ended = s.ended !== null;

  useEffect(() => {
    if (ended) void client.invalidateQueries({ queryKey: ["dashboard"] });
  }, [ended, client]);
  useEffect(() => {
    if (!joined || ended) return;
    const warn = (e: BeforeUnloadEvent) => e.preventDefault();
    addEventListener("beforeunload", warn);
    return () => removeEventListener("beforeunload", warn);
  }, [joined, ended]);

  const leave = (to: string) => {
    const running = ["listening", "speaking", "thinking"].includes(s.phase);
    if (running) live.pause();
    setLeaving({ to, paused: running });
  };
  const stay = () => {
    if (leaving?.paused) live.resume();
    setLeaving(null);
  };

  if (s.ended) {
    const words = { COMPLETED: "That's a wrap", QUIT: "Interview ended early", TIME_EXPIRED: "That's all the time we had" }[s.ended.status];
    return (
      <div className="mx-auto max-w-5xl px-4 pb-16">
        <SiteHeader className="px-0!" />
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className="mb-6 flex flex-wrap items-end justify-between gap-4 pt-4">
          <div><h1 className="text-3xl font-extrabold">{words}</h1><p className="mt-1 text-muted">You talked with {name} for {clock(s.ended.seconds)}.</p></div>
          <div className="flex gap-2"><ButtonLink to="/dashboard" look="quiet">Dashboard</ButtonLink><ButtonLink to={`/setup?role=${encodeURIComponent(interview.job_role)}`}>Another one</ButtonLink></div>
        </motion.div>
        <ReportView id={interview.id} />
      </div>
    );
  }
  if (!joined) return <Lobby live={live} s={s} interview={interview} onJoin={() => setJoined(true)} />;

  return (
    <div className="mx-auto flex min-h-dvh max-w-[88rem] flex-col gap-4 p-3 sm:p-5 lg:h-dvh">
      <header className="flex items-center gap-3 rounded-card border border-line bg-surface px-3 py-3 shadow-card sm:gap-4 sm:px-4">
        <nav aria-label="Main" className="flex gap-1 border-line sm:border-r sm:pr-3">
          {NAV.map((n, i) => (
            <button key={n.to} type="button" aria-label={n.label} title={n.label} onClick={() => leave(n.to)} className={`flex h-10 items-center gap-2 rounded-full px-2.5 text-sm font-semibold text-muted transition hover:bg-tint hover:text-ink [&_svg]:size-4.5 ${i ? "max-md:hidden" : ""}`}>{n.icon}{i === 0 && <span className="max-xl:hidden">{n.label}</span>}</button>
          ))}
        </nav>
        <div className="min-w-0 flex-1">
          <h1 className="truncate font-bold">{interview.job_role}</h1>
          <p className="truncate text-sm text-muted">{s.topic ? `Talking about ${s.topic.replace(/\btheir\b/g, "your")}` : `With ${name}`}</p>
        </div>
        {s.progress.total > 0 && (
          <div className="hidden items-center gap-1.5 md:flex" role="img" aria-label={`Topic ${s.progress.done + 1} of ${s.progress.total}`}>
            {s.progress.total > 9 ? <span className="h-2 w-40 overflow-hidden rounded-full bg-sunken"><span className="block h-full rounded-full bg-brand transition-all" style={{ width: `${(s.progress.done / s.progress.total) * 100}%` }} /></span> : Array.from({ length: s.progress.total }, (_, i) => <span key={i} className={`h-2 rounded-full transition-all ${i < s.progress.done ? "w-5 bg-brand" : i === s.progress.done ? "w-9 bg-mint" : "w-5 bg-sunken"}`} />)}
          </div>
        )}
        <Timer live={live} />
        <Button look="danger" size="sm" onClick={() => setAsking(true)}><Square className="size-3.5 fill-current" />End</Button>
      </header>

      <div className="grid min-h-0 flex-1 gap-4 lg:grid-cols-[1.35fr_1fr]">
        <Stage live={live} s={s} name={name} />
        <TranscriptPanel s={s} name={name} />
      </div>
      <Confirm open={asking} title="End the interview?" yes="End it" danger onYes={() => { setAsking(false); live.end(); }} onNo={() => setAsking(false)}>Your report will be written from what you've said so far.</Confirm>
      <Confirm open={leaving !== null} title="Leave the interview?" yes="Leave" onYes={() => void go(leaving?.to ?? "/dashboard")} onNo={stay}>It's paused and will be kept. Continue it from your dashboard whenever you like.</Confirm>
    </div>
  );
}

function Timer({ live }: { live: LiveInterview }) {
  const [left, setLeft] = useState(() => live.left());
  useEffect(() => {
    const t = setInterval(() => setLeft(live.left()), 250);
    return () => clearInterval(t);
  }, [live]);
  return <div role="timer" aria-label="Time left" className={`rounded-full px-3 py-1.5 text-lg font-extrabold tabular-nums ${left <= 60 ? "bg-warn-tint text-warn" : "bg-sunken"}`}>{clock(left)}</div>;
}

// ── before it starts ─────────────────────────────────────────────────────
function Lobby({ live, s, interview, onJoin }: { live: LiveInterview; s: LiveState; interview: InterviewOut; onJoin: () => void }) {
  const [mic, setMic] = useState<"off" | "asking" | "on">("off");
  const [error, setError] = useState("");
  const [devices, setDevices] = useState<{ id: string; label: string }[]>([]);
  const ready = s.phase === "ready";
  const again = interview.messages.length > 0;

  const openMic = async (device?: string) => {
    setMic("asking");
    setError("");
    try {
      await live.mic.open(device);
      setDevices(await Microphone.devices());
      setMic("on");
      return true;
    } catch (e) {
      setMic("off");
      setError((e as Error).message);
      return false;
    }
  };
  const join = async (typing: boolean) => {
    if (!typing && !live.mic.isOpen && !(await openMic())) return;
    await live.begin(typing);
    onJoin();
  };

  return (
    <div className="mx-auto flex min-h-dvh max-w-4xl flex-col px-4">
      <SiteHeader className="w-full px-0!" />
      <main className="grid flex-1 content-center gap-8 pb-16 md:grid-cols-2 md:items-center">
        <div className="text-center">
          <Robot mood={MOOD[s.phase]} className="mx-auto w-64 sm:w-72" />
          <h1 className="mt-6 text-3xl font-extrabold">{again ? `${interview.interviewer.name} is waiting for you` : `Meet ${interview.interviewer.name}`}</h1>
          <p className="mt-1 text-muted">{interview.job_role}, {Math.round(interview.seconds / 60)} minutes</p>
        </div>
        <div className="grid gap-4 rounded-card border border-line bg-surface p-6 shadow-card">
          <h2 className="text-lg font-bold">Before you start</h2>
          <ul className="grid gap-2.5 text-muted">
            {["Just talk. You don't press anything to answer.", "Take your time. Pausing to think is fine.", "You can interrupt, or ask to hear a question again.", "Headphones work best."].map((t) => (
              <li key={t} className="flex gap-2.5"><Check className="mt-0.5 size-4.5 shrink-0 text-brand" aria-hidden="true" />{t}</li>
            ))}
          </ul>
          {mic === "on" ? (
            <div className="rounded-xl bg-sunken p-4">
              <Meter level={live.mic.level} />
              <p className="mt-2 text-sm text-muted">Say something. The bars should move.</p>
              {devices.length > 1 && (
                <label className="mt-3 block text-sm font-semibold">Microphone
                  <select className="mt-1 h-10 w-full rounded-lg border border-line bg-surface px-3 font-normal" onChange={(e) => void openMic(e.target.value)}>{devices.map((d) => <option key={d.id} value={d.id}>{d.label}</option>)}</select>
                </label>
              )}
            </div>
          ) : (
            <Button look="quiet" busy={mic === "asking"} onClick={() => void openMic()}><Mic className="size-4.5" />Test my microphone</Button>
          )}
          {(error || s.error) && <Notice>{error || s.error}</Notice>}
          <Button size="lg" disabled={!ready} busy={!ready && !s.error} onClick={() => void join(false)}>{ready ? (again ? "Continue" : "Begin the interview") : s.error ? "Not available" : `${interview.interviewer.name} is getting ready`}</Button>
          <button type="button" disabled={!ready} onClick={() => void join(true)} className="text-sm font-semibold text-muted underline underline-offset-4 hover:text-ink disabled:opacity-50">I can't talk right now, let me type</button>
        </div>
      </main>
    </div>
  );
}

// ── during ───────────────────────────────────────────────────────────────
function status(s: LiveState, name: string): string {
  if (s.phase === "speaking") return `${name} is speaking`;
  if (s.phase === "thinking") return `${name} is thinking`;
  if (s.phase === "paused") return "Paused. The clock has stopped.";
  if (s.phase === "stuck") return `${name} got stuck`;
  if (s.phase === "lost") return "Reconnecting";
  if (s.phase !== "listening") return "One moment";
  if (s.typing) return "Your turn";
  if (s.muted) return "You're muted";
  return s.hearing ? "Listening" : s.caption ? "Take your time" : "Your turn, just talk";
}

function Stage({ live, s, name }: { live: LiveInterview; s: LiveState; name: string }) {
  const [settings, setSettings] = useState(false);
  const question = s.lines.findLast((l) => l.who === "AI")?.text ?? "";
  const mine = s.phase === "listening";
  const level = s.phase === "speaking" ? live.player.level : live.mic.level;
  const [micError, setMicError] = useState("");
  const canPause = ["listening", "speaking", "thinking"].includes(s.phase);
  const canRepeat = mine && !s.caption && !s.hearing && s.lines.length > 0;
  const sayAgain = () => live.say("Could you say that again?");
  const canFinish = mine && !s.typing && Boolean(s.caption || s.hearing);

  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      const at = e.target as HTMLElement;
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || at.closest("input, textarea, select, dialog") || document.querySelector("dialog[open]")) return;
      const act: Record<string, (() => void) | false> = {
        m: !s.typing && (() => live.mute(!s.muted)),
        p: s.phase === "paused" ? () => live.resume() : canPause && (() => live.pause()),
        r: canRepeat && sayAgain,
        d: canFinish && live.done,
      };
      const run = act[e.key.toLowerCase()];
      if (!run) return;
      e.preventDefault();
      run();
    };
    addEventListener("keydown", key);
    return () => removeEventListener("keydown", key);
  });
  const toggleTyping = async () => {
    setMicError("");
    if (s.typing && !live.mic.isOpen) {
      try {
        await live.mic.open();
      } catch (e) {
        setMicError((e as Error).message);
        return;
      }
    }
    live.setTyping(!s.typing);
  };
  return (
    <section aria-label="Interviewer" className="relative flex min-h-[34rem] flex-col items-center overflow-hidden rounded-card border border-line bg-linear-to-b/oklch from-[var(--stage-from)] via-[var(--stage-to)] via-55% to-surface p-4 shadow-card sm:p-6 lg:min-h-0">
      <div role="status" className="self-start rounded-full bg-surface px-3.5 py-1.5 text-sm font-semibold shadow-card">
        <i className={`mr-2 inline-block size-2.5 rounded-full ${mine ? "bg-brand" : s.phase === "speaking" ? "bg-chart-2" : "bg-warn"} ${s.hearing || s.phase === "speaking" ? "animate-pulse" : ""}`} />{status(s, name)}
      </div>
      <div className="flex min-h-0 w-full flex-1 items-center justify-center gap-3 sm:gap-6">
        <div className="w-20 sm:w-32"><Meter level={level} bars={12} className="h-20 bg-white/80" /></div>
        <Robot mood={MOOD[s.phase]} level={live.player.level} className="w-44 shrink-0 sm:w-56 xl:w-80 [@media(max-height:760px)]:w-44" />
        <div className="w-20 sm:w-32"><Meter level={level} bars={12} className="h-20 bg-white/80" /></div>
      </div>
      <p className="mt-3 min-h-20 max-w-2xl text-center text-xl leading-snug font-semibold sm:text-2xl">{question}</p>
      <AnimatePresence>
        {s.basis && (
          <motion.p key={s.basis.text} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="mt-2 line-clamp-2 flex max-w-xl items-start gap-2 text-sm text-muted">
            <FileUser className="mt-0.5 size-4 shrink-0" aria-hidden="true" /><span>From your {s.basis.source}: “{s.basis.text}”</span>
          </motion.p>
        )}
      </AnimatePresence>
      <div className="mt-3 w-full max-w-2xl empty:hidden">
        {(s.error || micError) && <Notice action={s.phase === "stuck" && <Button size="sm" look="quiet" onClick={live.retry}>Try again</Button>}>{micError || s.error}</Notice>}
        {s.timeUp && <Notice tone="warn">Time is up. Finish your answer and {name} will wrap up.</Notice>}
      </div>
      {s.typing && <Typed onSend={live.say} disabled={!mine && s.phase !== "speaking"} />}
      <div className="mt-4 flex items-start justify-center gap-0.5 sm:gap-4">
        {!s.typing && <Control label={s.muted ? "Unmute" : "Mute"} on={s.muted} onClick={() => live.mute(!s.muted)}>{s.muted ? <MicOff /> : <Mic />}</Control>}
        {!s.typing && (
          <Control label="I'm done" big disabled={!canFinish} onClick={live.done}><Check /></Control>
        )}
        {s.phase === "paused" ? <Control label="Resume" big onClick={() => live.resume()}><Play /></Control> : <Control label="Pause" disabled={!canPause} onClick={() => live.pause()}><Pause /></Control>}
        <Control label="Say again" disabled={!canRepeat} onClick={sayAgain}><RotateCcw /></Control>
        <Control label={s.typing ? "Talk" : "Type"} onClick={() => void toggleTyping()}>{s.typing ? <Mic /> : <Keyboard />}</Control>
        {!s.typing && <Control label="Options" on={settings} onClick={() => setSettings(!settings)}><Settings2 /></Control>}
      </div>
      {settings && !s.typing && (
        <div className="mt-4 grid max-w-xl gap-3 rounded-xl bg-sunken p-4 text-sm">
        <label className="flex items-start gap-3">
          <input type="checkbox" aria-label="Let me interrupt" checked={s.canInterrupt} onChange={(e) => live.setInterrupt(e.target.checked)} className="mt-0.5 size-4.5 accent-brand" />
          <span><strong className="block">Let me interrupt</strong><span className="text-muted">Turn this off if {name} keeps stopping because your speakers are loud.</span></span>
        </label>
        <p className="flex flex-wrap gap-x-4 gap-y-1 text-muted max-sm:hidden">
          {[["D", "I'm done"], ["R", "Say again"], ["M", "Mute"], ["P", "Pause"]].map(([k, what]) => <span key={k}><kbd className="mr-1.5 rounded border border-line bg-surface px-1.5 py-0.5 font-sans text-xs font-bold text-ink">{k}</kbd>{what}</span>)}
        </p>
        </div>
      )}
    </section>
  );
}

function Control({ label, children, big, on, ...rest }: { label: string; children: ReactNode; big?: boolean; on?: boolean; disabled?: boolean; onClick: () => void }) {
  return (
    <button type="button" {...rest} aria-pressed={on} className="group grid w-14 justify-items-center sm:w-16 gap-1.5 text-xs font-semibold disabled:opacity-40">
      <span className={`grid place-items-center rounded-full border transition group-active:scale-95 ${big ? "size-14 border-transparent bg-brand text-on-brand group-enabled:group-hover:bg-brand-strong [&_svg]:size-6" : `size-12 border-line [&_svg]:size-5 ${on ? "bg-warn-tint text-warn" : "bg-surface group-enabled:group-hover:border-brand"}`}`}>{children}</span>
      {label}
    </button>
  );
}

function Typed({ onSend, disabled }: { onSend: (text: string) => void; disabled: boolean }) {
  const [text, setText] = useState("");
  const send = () => {
    if (!text.trim() || disabled) return;
    onSend(text.trim());
    setText("");
  };
  return (
    <form className="mt-4 flex w-full max-w-2xl items-end gap-2" onSubmit={(e) => { e.preventDefault(); send(); }}>
      <textarea aria-label="Your answer" autoFocus value={text} rows={3} maxLength={6000} onChange={(e) => setText(e.target.value)} placeholder="Type your answer. Enter sends it." onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(); } }} className="min-w-0 flex-1 resize-none rounded-2xl border border-line bg-surface p-3.5 outline-none focus:border-brand focus:ring-3 focus:ring-brand/20" />
      <Button type="submit" aria-label="Send" disabled={disabled || !text.trim()} className="size-12 px-0!"><Send className="size-5" /></Button>
    </form>
  );
}

function TranscriptPanel({ s, name }: { s: LiveState; name: string }) {
  const box = useRef<HTMLOListElement>(null);
  const stick = useRef(true);
  useEffect(() => {
    const el = box.current;
    if (el && stick.current) el.scrollTop = el.scrollHeight;
  }, [s.lines, s.caption]);
  return (
    <section aria-label="Transcript" className="flex max-h-[28rem] min-h-0 flex-col rounded-card border border-line bg-surface shadow-card lg:max-h-none">
      <h2 className="border-b border-line px-5 py-3.5 font-bold">Transcript</h2>
      {/* Scrolling up to re-read must not be undone by the next word. */}
      <ol ref={box} tabIndex={0} onScroll={(e) => { const el = e.currentTarget; stick.current = el.scrollHeight - el.scrollTop - el.clientHeight < 60; }} className="grid flex-1 content-start gap-3 overflow-y-auto p-5">
        {s.lines.map((l) => <Bubble key={l.id} me={l.who === "USER"} name={name}>{l.text}</Bubble>)}
        {s.caption && <Bubble me name={name} draft>{s.caption}</Bubble>}
      </ol>
    </section>
  );
}

function Bubble({ me, name, draft, children }: { me: boolean; name: string; draft?: boolean; children: ReactNode }) {
  return (
    <motion.li initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className={`w-fit max-w-[88%] rounded-2xl px-4 py-2.5 ${me ? "ml-auto rounded-br-md" : "rounded-bl-md bg-sunken"} ${me ? (draft ? "border border-dashed border-brand bg-tint" : "bg-brand text-on-brand") : ""}`}>
      <span className="block text-xs font-bold opacity-75">{me ? "You" : name}</span>{children}
    </motion.li>
  );
}
