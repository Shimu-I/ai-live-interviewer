import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Bookmark, BookmarkCheck, Check, Mic as MicIcon, Plus, Square, Trash2, Volume2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { api } from "../api/client";
import type { Attempt, PracticeQuestionOut } from "../api/types";
import { Meter } from "../components/Meter";
import { Robot } from "../components/Robot";
import { Button, ButtonLink, Card, Confirm, Loading, motion, Notice, Score } from "../components/ui";
import { useTitle } from "../lib/hooks";
import { Mic } from "../voice/mic";
import { clock } from "../voice/words";

const LIMIT = 175; // seconds; the server takes at most 180
const VIEWS = [
  { key: "open", label: "To practise", has: (q: PracticeQuestionOut) => q.status !== "COMPLETED" },
  { key: "marked", label: "Bookmarked", has: (q: PracticeQuestionOut) => q.bookmarked },
  { key: "done", label: "Done", has: (q: PracticeQuestionOut) => q.status === "COMPLETED" },
] as const;

const latest = (q: PracticeQuestionOut) => q.attempts.at(-1)?.score ?? q.score;

export default function Practice() {
  useTitle("Practice");
  const { id } = useParams();
  const list = useQuery({ queryKey: ["practice"], queryFn: api.practice });
  const [view, setView] = useState<(typeof VIEWS)[number]["key"]>("open");
  if (list.isPending) return <Loading />;
  if (list.isError) return <Notice>{list.error.message}</Notice>;
  const all = list.data;
  const open = all.find((q) => q.id === id);
  const shown = all.filter(VIEWS.find((v) => v.key === view)!.has);

  if (!all.length) return <Empty />;
  return (
    <div>
      <h1 className={`mb-5 text-3xl font-extrabold ${open ? "max-lg:hidden" : ""}`}>Practice</h1>
      <div className="grid grid-cols-1 items-start gap-5 lg:grid-cols-[minmax(0,22rem)_minmax(0,1fr)]">
        <section aria-label="Questions" className={open ? "max-lg:hidden" : ""}>
          <div role="group" aria-label="Show" className="mb-3 flex gap-2">
            {VIEWS.map((v) => (
              <button key={v.key} type="button" aria-pressed={view === v.key} onClick={() => setView(v.key)} className={`rounded-full border px-3.5 py-1.5 text-sm font-semibold transition ${view === v.key ? "border-brand bg-brand text-on-brand" : "border-line bg-surface hover:border-brand"}`}>
                {v.label} <span className="tabular-nums opacity-75">{all.filter(v.has).length}</span>
              </button>
            ))}
          </div>
          <ul className="grid gap-2.5">
            {shown.map((q) => (
              <li key={q.id}>
                <Link to={`/practice/${q.id}`} aria-current={q.id === id ? "true" : undefined} className="flex items-start gap-3 rounded-2xl border border-line bg-surface p-4 transition hover:border-brand aria-[current=true]:border-brand aria-[current=true]:bg-tint">
                  <span className="min-w-0 flex-1"><span className="block font-semibold">{q.question}</span>{q.job_role && <span className="mt-1 block text-sm text-muted">{q.job_role}</span>}</span>
                  <Score value={latest(q)} />
                </Link>
              </li>
            ))}
            {!shown.length && <li className="rounded-2xl border border-dashed border-line p-6 text-center text-muted">{view === "open" ? "Nothing left to practise. Nice." : view === "marked" ? "Bookmark a question to keep it here." : "Questions move here once an answer scores 75."}</li>}
          </ul>
          <AddQuestion />
        </section>
        {open ? <Question key={open.id} q={open} /> : (
          <div className="hidden rounded-card border border-dashed border-line p-12 text-center lg:block">
            <Robot mood="happy" className="mx-auto w-40" />
            <p className="mt-4 text-muted">Pick a question and answer it out loud.</p>
          </div>
        )}
      </div>
    </div>
  );
}

function Empty() {
  return (
    <div className="mx-auto grid max-w-lg justify-items-center py-10 text-center">
      <Robot mood="happy" className="w-52" />
      <h1 className="mt-6 text-3xl font-extrabold">Nothing to practise yet</h1>
      <p className="mt-2 text-muted">After an interview, the questions you struggled with are saved here so you can try them again.</p>
      <ButtonLink to="/setup" size="lg" className="mt-6">Start an interview</ButtonLink>
      <div className="mt-2 w-full"><AddQuestion /></div>
    </div>
  );
}

function AddQuestion() {
  const [open, setOpen] = useState(false);
  const client = useQueryClient();
  const go = useNavigate();
  const add = useMutation({
    mutationFn: (question: string) => api.saveQuestion({ question }),
    onSuccess: async (q) => {
      setOpen(false);
      await client.invalidateQueries({ queryKey: ["practice"] });
      void go(`/practice/${q.id}`);
    },
  });
  if (!open) return <Button look="ghost" className="mt-3" onClick={() => setOpen(true)}><Plus className="size-4.5" />Add your own question</Button>;
  return (
    <form className="mt-3 grid gap-2 text-left" onSubmit={(e) => { e.preventDefault(); add.mutate(String(new FormData(e.currentTarget).get("question"))); }}>
      <textarea name="question" aria-label="Your question" required minLength={8} maxLength={400} rows={3} autoFocus placeholder="For example: Tell me about a time you missed a deadline." className="w-full rounded-xl border border-line bg-surface p-3.5 outline-none focus:border-brand focus:ring-3 focus:ring-brand/20" />
      {add.isError && <Notice>{add.error.message}</Notice>}
      <div className="flex justify-end gap-2"><Button look="ghost" size="sm" onClick={() => setOpen(false)}>Cancel</Button><Button type="submit" size="sm" busy={add.isPending}>Add</Button></div>
    </form>
  );
}

function Question({ q }: { q: PracticeQuestionOut }) {
  const client = useQueryClient();
  const go = useNavigate();
  const refresh = () => client.invalidateQueries({ queryKey: ["practice"] });
  const [asking, setAsking] = useState(false);
  const [draft, setDraft] = useState("");
  const [shown, setShown] = useState<Attempt | null>(q.attempts.at(-1) ?? null);
  const mark = useMutation({ mutationFn: () => api.bookmark(q.id, !q.bookmarked), onSuccess: refresh });
  const remove = useMutation({ mutationFn: () => api.removeQuestion(q.id), onSuccess: async () => { await refresh(); void go("/practice"); } });
  const judge = useMutation({
    mutationFn: (answer: string) => api.attempt(q.id, answer),
    onSuccess: async (a) => {
      setShown(a);
      setDraft("");
      await refresh();
    },
  });
  const before = shown ? (q.attempts[q.attempts.findIndex((a) => a.id === shown.id) - 1]?.score ?? q.score) : null;

  return (
    <div className="grid grid-cols-1 gap-5">
      <Link to="/practice" className="flex w-fit items-center gap-1.5 font-semibold text-muted hover:text-ink lg:hidden"><ArrowLeft className="size-4.5" />All questions</Link>
      <Card>
        <div className="flex flex-wrap items-start gap-2">
          <h2 className="flex-1 text-2xl max-sm:basis-full leading-snug font-bold">{q.question}</h2>
          <ReadAloud id={q.id} />
          <IconButton label={q.bookmarked ? "Remove bookmark" : "Bookmark"} on={q.bookmarked} onClick={() => mark.mutate()}>{q.bookmarked ? <BookmarkCheck /> : <Bookmark />}</IconButton>
          <IconButton label="Remove this question" onClick={() => setAsking(true)}><Trash2 /></IconButton>
        </div>
        {!q.attempts.length && (q.previous_answer || q.feedback) && (
          <div className="mt-4 rounded-xl bg-sunken p-4">
            <h3 className="flex items-center gap-2 text-sm font-semibold">In your interview {q.score !== null && <Score value={q.score} />}</h3>
            {q.previous_answer && <p className="mt-2 text-muted">{q.previous_answer}</p>}
            {q.feedback && <p className="mt-2">{q.feedback}</p>}
          </div>
        )}
        {judge.isPending ? (
          <div role="status" className="mt-6 flex items-center gap-4"><Robot mood="thinking" className="w-24" /><div><strong>Listening back to your answer</strong><p className="text-sm text-muted">This usually takes under a minute.</p></div></div>
        ) : (
          <Answer draft={draft} setDraft={setDraft} again={q.attempts.length > 0} onDone={(text) => judge.mutate(text)} />
        )}
        {judge.isError && <div className="mt-4"><Notice>{judge.error.message}</Notice></div>}
      </Card>

      {shown && !judge.isPending && (
        <motion.div key={shown.id} initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
          <Card title={before === null ? "Your answer" : shown.score > before ? `Up from ${before}` : "Your answer"} aside={<Score value={shown.score} />}>
            <dl className="grid gap-4">
              <div><dt className="text-sm font-semibold text-muted">What worked</dt><dd className="mt-0.5">{shown.good}</dd></div>
              <div><dt className="text-sm font-semibold text-muted">What to add</dt><dd className="mt-0.5">{shown.missing}</dd></div>
              {shown.stronger && <div className="rounded-xl bg-tint p-4"><dt className="text-sm font-semibold text-brand-strong">A stronger way to say it</dt><dd className="mt-1">{shown.stronger}</dd></div>}
            </dl>
            <details className="mt-4 text-sm text-muted"><summary className="w-fit cursor-pointer rounded font-medium hover:text-ink">What you said</summary><p className="mt-2">{shown.answer}</p></details>
          </Card>
        </motion.div>
      )}
      {q.attempts.length > 1 && (
        <section>
          <h3 className="mb-2 text-sm font-semibold text-muted">Your tries</h3>
          <ol className="flex flex-wrap gap-2">
            {q.attempts.map((a, i) => (
              <li key={a.id}><button type="button" aria-pressed={shown?.id === a.id} onClick={() => setShown(a)} className="rounded-full border border-line bg-surface px-3.5 py-1.5 text-sm font-semibold hover:border-brand aria-pressed:border-brand aria-pressed:bg-tint">{i + 1}. <span className="tabular-nums">{a.score}</span></button></li>
            ))}
          </ol>
        </section>
      )}
      <Confirm open={asking} title="Remove this question?" yes="Remove" danger busy={remove.isPending} onYes={() => remove.mutate()} onNo={() => setAsking(false)}>{q.attempts.length ? "Your tries at it are removed too." : "It disappears from your practice list."}</Confirm>
    </div>
  );
}

function IconButton({ label, on, ...rest }: { label: string; on?: boolean; onClick: () => void; children: React.ReactNode }) {
  return <button type="button" aria-label={label} title={label} aria-pressed={on} {...rest} className={`grid size-10 shrink-0 place-items-center rounded-full transition hover:bg-tint [&_svg]:size-5 ${on ? "text-brand" : "text-muted"}`} />;
}

function ReadAloud({ id }: { id: string }) {
  const audio = useRef<HTMLAudioElement | null>(null);
  useEffect(() => () => audio.current?.pause(), []);
  const play = () => {
    audio.current ??= new Audio(`/api/v1/practice/${id}/audio`);
    audio.current.currentTime = 0;
    void audio.current.play().catch(() => {});
  };
  return <IconButton label="Hear the question" onClick={play}><Volume2 /></IconButton>;
}

/** Say it or type it. A spoken answer is shown as text first, so mishearings can be fixed. */
function Answer({ draft, setDraft, again, onDone }: { draft: string; setDraft: (t: string) => void; again: boolean; onDone: (text: string) => void }) {
  const [mic] = useState(() => new Mic());
  const pieces = useRef<ArrayBuffer[]>([]);
  const [state, setState] = useState<"idle" | "opening" | "recording" | "reading">("idle");
  const [seconds, setSeconds] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => () => mic.close(), [mic]);
  const record = async () => {
    setError("");
    setState("opening");
    pieces.current = [];
    try {
      mic.listen((p) => {
        pieces.current.push(p);
        const length = (pieces.current.length * 1024) / 16000;
        setSeconds(length);
        if (length >= LIMIT) void stop();
      });
      await mic.open();
      setState("recording");
    } catch (e) {
      setState("idle");
      setError((e as Error).message);
    }
  };
  const stop = async () => {
    mic.close();
    setState("reading");
    try {
      const { text } = await api.transcribe(new Blob(pieces.current));
      if (text) setDraft(draft ? `${draft} ${text}` : text);
      else setError("Nothing was heard. Check your microphone and try again.");
    } catch (e) {
      setError((e as Error).message);
    }
    setSeconds(0);
    setState("idle");
  };

  return (
    <div className="mt-5">
      {state === "recording" ? (
        <div className="grid justify-items-center gap-4 rounded-xl bg-sunken p-6">
          <Meter level={mic.level} className="h-12 bg-brand" />
          <div role="timer" className="text-xl font-bold tabular-nums">{clock(seconds)}</div>
          <Button size="lg" onClick={() => void stop()}><Square className="size-4 fill-current" />I'm done</Button>
        </div>
      ) : (
        <>
          <textarea aria-label="Your answer" value={draft} onChange={(e) => setDraft(e.target.value)} rows={5} maxLength={6000} disabled={state === "reading"} placeholder={state === "reading" ? "Writing down what you said" : "Say your answer, or type it here"} className="w-full resize-y rounded-xl border border-line bg-page p-4 outline-none focus:border-brand focus:ring-3 focus:ring-brand/20" />
          <div className="mt-3 flex flex-wrap gap-3">
            <Button look={draft ? "quiet" : "primary"} busy={state !== "idle"} onClick={() => void record()}><MicIcon className="size-4.5" />{draft ? "Say more" : again ? "Try again out loud" : "Answer out loud"}</Button>
            {draft.trim() && <Button disabled={state !== "idle"} onClick={() => onDone(draft.trim())}><Check className="size-4.5" />Get feedback</Button>}
          </div>
        </>
      )}
      {error && <div className="mt-3"><Notice>{error}</Notice></div>}
    </div>
  );
}
