import { ArrowRight, BarChart3, Ear, FileText, Lock, MessagesSquare, Mic, Play, Square, Target } from "lucide-react";
import { Link } from "react-router";
import wave from "../assets/robot-wave.webp";
import { Robot } from "../components/Robot";
import { Logo, ThemeButton } from "../components/Shell";
import { Appear, ButtonLink, motion } from "../components/ui";
import { useMe, useOptions, useTitle } from "../lib/hooks";
import { sampleOf, useListen } from "../lib/listen";

const WHY = [
  { icon: <Ear />, title: "It listens", text: "You just talk. It waits when you stop to think, and you can interrupt it." },
  { icon: <MessagesSquare />, title: "It follows up", text: "The next question comes from what you said, your resume and the job you want." },
  { icon: <BarChart3 />, title: "It's honest", text: "You get a score for five skills, what was missing in each answer, and what to do about it." },
  { icon: <Lock />, title: "It's private", text: "Your voice and answers stay on the computer it runs on. No subscription, no usage fees." },
];
const STEPS = [
  { icon: <Target />, title: "Pick a role", text: "Choose one of 14 roles or type your own. Add your resume and the job description if you like." },
  { icon: <Mic />, title: "Have the conversation", text: "Five minutes or forty-five. Pause any time and carry on later." },
  { icon: <FileText />, title: "Read your report", text: "It's written a few minutes after you finish, and your dashboard shows what keeps coming up." },
];
const EXAMPLE = [
  { who: "Maya", text: "So when recall went up to eighty percent, what did that cost you in false alarms?" },
  { who: "You", text: "Precision dropped a bit. But a missed customer cost us about ten times more than a needless call, so…" },
  { who: "Maya", text: "Mm, I see. And how did you work out that ten times?" },
];

export function Landing() {
  const me = useMe().data;
  const roles = useOptions().data?.roles ?? [];
  useTitle("Practise interviews out loud");
  const start = me ? "/setup" : "/signup";
  return (
    <div className="overflow-x-clip">
      <header className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-5">
        <Logo />
        <nav aria-label="Main" className="flex items-center gap-2">
          <ThemeButton />
          {me ? <ButtonLink to="/dashboard" look="quiet" size="sm">Dashboard</ButtonLink> : <ButtonLink to="/login" look="quiet" size="sm">Log in</ButtonLink>}
        </nav>
      </header>

      <main>
        <section className="relative mx-auto grid max-w-6xl items-center gap-6 px-4 pt-8 pb-16 lg:grid-cols-[1.05fr_1fr] lg:pt-14">
          <div>
            <motion.h1 initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }} className="text-[2.6rem] leading-[1.06] font-extrabold sm:text-6xl">
              Practise interviews with an AI that <em className="text-brand not-italic underline decoration-mint decoration-4 underline-offset-8">actually listens</em>.
            </motion.h1>
            <p className="mt-7 max-w-lg text-lg text-muted">
              A real spoken conversation, not a quiz. It asks, you talk, it follows up. Afterwards you get honest feedback on every answer.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <ButtonLink to={start} size="lg">Start an interview <ArrowRight className="size-4.5" /></ButtonLink>
              <a href="#how" className="inline-flex h-13 items-center rounded-full px-5 font-semibold text-muted hover:text-ink">How it works</a>
            </div>
          </div>
          <div className="relative mx-auto w-full max-w-lg">
            <div className="absolute inset-[6%_0_0] rounded-[45%_55%_48%_52%/55%_48%_52%_45%] bg-linear-to-br from-mint/70 to-tint" aria-hidden="true" />
            <motion.img src={wave} alt="A friendly white and green robot with headphones, waving you in" width={900} height={812} className="relative w-full mask-b-from-88% mask-b-to-98%" animate={{ y: [0, -9, 0] }} transition={{ duration: 5.5, repeat: Infinity, ease: "easeInOut" }} />
          </div>
        </section>

        <section aria-label="Example" className="mx-auto max-w-3xl px-4 pb-20">
          <div className="rounded-card border border-line bg-surface p-5 shadow-card sm:p-7">
            <p className="mb-4 text-sm font-semibold text-muted">An example of how a conversation goes</p>
            <ol className="grid gap-3">
              {EXAMPLE.map((line, i) => (
                <Appear item key={i} delay={i * 0.35} className={`max-w-[85%] rounded-2xl px-4 py-3 ${line.who === "You" ? "ml-auto w-fit rounded-br-md bg-brand text-on-brand" : "w-fit rounded-bl-md bg-sunken"}`}>
                  <span className="block text-xs font-bold opacity-75">{line.who}</span>{line.text}
                </Appear>
              ))}
            </ol>
          </div>
        </section>

        <TryVoices />

        <section className="border-y border-line bg-surface">
          <div className="mx-auto grid max-w-6xl gap-x-10 gap-y-9 px-4 py-16 sm:grid-cols-2 lg:grid-cols-4">
            {WHY.map((w, i) => (
              <Appear key={w.title} delay={i * 0.06}>
                <span className="grid size-11 place-items-center rounded-2xl bg-tint text-brand-strong [&_svg]:size-5.5">{w.icon}</span>
                <h2 className="mt-4 text-lg font-bold">{w.title}</h2>
                <p className="mt-1.5 text-muted">{w.text}</p>
              </Appear>
            ))}
          </div>
        </section>

        {roles.length > 0 && (
          <section className="mx-auto max-w-6xl px-4 py-20">
            <h2 className="text-3xl font-extrabold">What do you want to practise for?</h2>
            <ul className="mt-7 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {roles.slice(0, 9).map((r) => (
                <li key={r.title}>
                  <Link to={me ? `/setup?role=${encodeURIComponent(r.title)}` : "/signup"} state={{ from: `/setup?role=${encodeURIComponent(r.title)}` }} className="group flex h-full items-center gap-4 rounded-2xl border border-line bg-surface p-4 transition hover:-translate-y-0.5 hover:border-brand hover:shadow-card">
                    <span className="min-w-0 flex-1"><span className="block font-bold">{r.title}</span><span className="block text-sm text-muted">{r.blurb}</span></span>
                    <ArrowRight className="size-4.5 text-muted transition group-hover:translate-x-1 group-hover:text-brand" aria-hidden="true" />
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        )}

        <section id="how" className="mx-auto max-w-6xl scroll-mt-8 px-4 pb-20">
          <h2 className="text-3xl font-extrabold">How it works</h2>
          <ol className="mt-7 grid gap-4 lg:grid-cols-3">
            {STEPS.map((s, i) => (
              <Appear item key={s.title} delay={i * 0.08} className="h-full rounded-card border border-line bg-surface p-6">
                  <div className="flex items-center gap-3 text-brand-strong [&_svg]:size-5.5">{s.icon}<span className="text-sm font-bold">Step {i + 1}</span></div>
                  <h3 className="mt-3 text-xl font-bold">{s.title}</h3>
                  <p className="mt-1.5 text-muted">{s.text}</p>
              </Appear>
            ))}
          </ol>
        </section>

        <section className="mx-auto max-w-6xl px-4 pb-20">
          <div className="rounded-[2rem] bg-[#0a4f38] px-6 py-14 text-center text-white">
            <h2 className="text-3xl font-extrabold sm:text-4xl">The first one is always the hardest.</h2>
            <p className="mx-auto mt-3 max-w-md text-white/80">So have it here, where it doesn't count.</p>
            <ButtonLink to={start} size="lg" look="quiet" className="mt-7">Start an interview <ArrowRight className="size-4.5" /></ButtonLink>
          </div>
        </section>
      </main>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-7 text-sm text-muted">
          <span>AI Live Interviewer is free and open source.</span>
          <a className="font-semibold underline underline-offset-4 hover:text-ink" href="https://github.com/Shimu-I/ai-live-interviewer">Source code on GitHub</a>
        </div>
      </footer>
    </div>
  );
}

/** Hearing one is more convincing than reading about it. */
function TryVoices() {
  const people = useOptions().data?.interviewers;
  const { now, loading, play, level } = useListen();
  if (!people) return null;
  return (
    <section className="mx-auto max-w-5xl px-4 pb-20">
      <div className="grid items-center gap-8 rounded-[2rem] bg-linear-to-br/oklch from-[var(--stage-from)] to-[#0a4f38] p-7 text-white sm:grid-cols-[14rem_1fr] sm:p-10">
        <Robot mood={now ? "speaking" : "happy"} level={level} className="mx-auto w-52" />
        <div className="max-sm:text-center">
          <h2 className="text-3xl font-extrabold">Say hello to your interviewer</h2>
          <p className="mt-2 text-white/85">Five people to practise with. Pick one and listen.</p>
          <ul className="mt-5 flex flex-wrap gap-2.5 max-sm:justify-center">
            {people.map((p) => {
              const url = sampleOf(p.id);
              return (
                <li key={p.id}>
                  <button type="button" onClick={() => void play(url)} aria-label={now === url ? `Stop ${p.name}` : `Hear ${p.name}, ${p.style}`} className={`inline-flex h-11 items-center gap-2 rounded-full px-4 font-semibold transition active:scale-95 ${now === url ? "bg-mint text-[#04190f]" : "bg-white/15 hover:bg-white/25"}`}>
                    {loading === url ? <span className="size-3.5 animate-spin rounded-full border-2 border-current border-r-transparent" /> : now === url ? <Square className="size-3.5 fill-current" /> : <Play className="size-3.5 fill-current" />}
                    {p.name}
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
      </div>
    </section>
  );
}
