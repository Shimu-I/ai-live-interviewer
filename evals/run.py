"""How good are the interviewer and the report writer? Runs the real model on fixed
interviews and checks the results with plain rules. Needs Ollama; the voice is left out.

    python evals/run.py interviewer     about 2 minutes
    python evals/run.py reports         about 4 minutes
    python evals/run.py                 both, and writes docs/EVALUATION.md

Run it before and after changing a prompt or the model.
"""
import asyncio
import json
import os
import re
import statistics
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/evals.db"

from evals.cases import INTERVIEWS, REPORTS  # noqa: E402

RESULTS = ROOT / "evals" / "results.json"
PRAISE = re.compile(r"\b(great|excellent|fantastic|impressive|amazing|wonderful|good (?:answer|point|job)|well done)\b", re.I)
LEAKS = re.compile(r"\b(the candidate|follow-up question|topic|you already said|as an ai|interviewer)\b|[\[\]*#<>]|\(.*\)", re.I)
SMALL = set("a an the and or but so of to in on for with at by from is are was were be been do did does you your i my we our it that this what how why when which who can could would tell me about any have has had not just".split())


def content(text):
    return {w for w in re.findall(r"[a-z][a-z'-]+", text.lower()) if w not in SMALL}


def check_reply(text, answer, context, earlier):
    """Name of each rule -> did the reply keep it?"""
    question = re.split(r"(?<=[.!])\s+", text)[-1]
    asked = content(question)
    repeated = any(len(asked & content(q)) / max(1, len(asked | content(q))) > 0.7 for q in earlier)
    return {
        "asks exactly one question": text.count("?") == 1,
        "is short enough to say (45 words)": len(text.split()) <= 45,
        "gives no empty praise": not PRAISE.search(text),
        "doesn't mention its instructions": not LEAKS.search(text),
        "doesn't repeat a question": not repeated,
        "is about the answer, the topic or the resume": bool(content(text) & (content(answer) | content(context))),
    }


async def hold_interview(case):
    from app.database import SessionLocal
    from app.models import Interview, User
    from app.services import focus
    from app.services.evaluation import ask_json
    from app.services.speech import Speech
    from app.voice.director import make_plan
    from app.voice.session import LiveInterview

    own = []
    for kind, text in (("job", case.get("job")), ("resume", case["resume"])) if case.get("job") else ():
        own += focus.read_topics(kind, ask_json(focus.build_messages(kind, case["role"], text), focus.reply_schema(kind), 400, 0.0), text)
        print(f"  from the {kind}: {', '.join(t['topic'] for t in own if t['source'] == kind)}")
    with SessionLocal() as db:
        user = User(email=f"{time.time()}@evals.test", hashed_password="x")
        db.add(user)
        db.flush()
        interview = Interview(user_id=user.id, job_role=case["role"], experience_level="Junior", duration=900, interviewer="maya",
                              resume_text=case["resume"], job_description=case.get("job"), candidate_profile={"focus": own},
                              topics_remaining=make_plan(case["role"], "MIXED", 900, own), topics_completed=[])
        db.add(interview)
        db.commit()
        iid = interview.id
    turns, now, listening, topic = [], [], asyncio.Event(), [""]

    async def send(m):
        if m["type"] == "say":
            now.append(m["text"])
            session.spawn(session.played(m["turn"], m["line"]))
        elif m["type"] == "say_end":
            session.spawn(session.played_all(m["turn"]))
        elif m["type"] == "topic":
            topic[0] = m["topic"] or ""
        elif m["type"] == "error":
            raise SystemExit(m["detail"])
        elif m["type"] == "state" and m["state"] == "listening":
            listening.set()

    with mock.patch("app.voice.session.speak", lambda text, *_: Speech(b"", 0.01)), \
            mock.patch("app.voice.session.speak_cached", lambda text, *_: Speech(b"", 0.01)):
        session = LiveInterview(iid, send)
        await session.prepare()
        await session.begin()
        for answer in case["answers"]:
            await asyncio.wait_for(listening.wait(), 120)
            earlier = [t["reply"] for t in turns]
            now.clear()
            listening.clear()
            began = time.monotonic()
            await session.answer(answer)
            await asyncio.wait_for(listening.wait(), 120)
            text = " ".join(now)
            turns.append({"answer": answer, "reply": text, "seconds": round(time.monotonic() - began, 1),
                          "rules": check_reply(text, answer, f"{topic[0]} {case['resume']} {case.get('job', '')} {' '.join(case['answers'])}", earlier)})
            print(f"  {turns[-1]['seconds']:5.1f}s  {text}")
            for rule, ok in turns[-1]["rules"].items():
                if not ok:
                    print(f"         broken: {rule}")
        session.close()
    return turns


def interviewer():
    turns = []
    for case in INTERVIEWS:
        print(f"\n{case['role']}")
        turns += asyncio.run(hold_interview(case))
    rules = {rule: sum(t["rules"][rule] for t in turns) for rule in turns[0]["rules"]}
    return {"replies": len(turns), "rules": rules, "median_seconds": statistics.median(t["seconds"] for t in turns),
            "examples": [{"answer": t["answer"], "reply": t["reply"]} for t in turns]}


def reports():
    from app.services.evaluation import write_report
    from app.services.metrics import compute_speaking_metrics

    out = {}
    for name, pairs in REPORTS.items():
        metrics = compute_speaking_metrics([t for who, t in pairs if who == "USER"])
        began = time.monotonic()
        try:
            r = write_report("Data Scientist", "Junior", "Mixed", 10, "COMPLETED", metrics, pairs)
        except RuntimeError as e:
            r = {"overall_score": None, "error": str(e), "summary": "", "question_feedback": []}
        out[name] = {"score": r["overall_score"], "seconds": round(time.monotonic() - began), "summary": r["summary"],
                     "questions": [(q["question"], q["score"]) for q in r["question_feedback"]]}
        print(f"\n{name}: {r['overall_score']} in {out[name]['seconds']} s, answers {[q[1] for q in out[name]['questions']]}\n  {r['summary']}")
    a, b, c = (out[k]["score"] for k in ("strong", "mixed", "weak"))
    usable = None not in (a, b, c)
    texts = [r["summary"] for r in out.values()]
    return {"reports": out, "rules": {
        "every report could be read": usable,
        "strong > mixed > weak": usable and a > b > c,
        "strong and weak are at least 25 apart": usable and a - c >= 25,
        "the weak interview scores under 50": usable and c < 50,
        "speaks to the person as \"you\"": all(re.search(r"\byou", t, re.I) and not re.search(r"\bthe candidate", t, re.I) for t in texts),
        "doesn't guess at confidence or feelings": not any(re.search(r"\b(confiden|nervous|anxious|enthusias)", t, re.I) for t in texts),
        "doesn't say a finished interview was cut short": not any("cut short" in t.lower() for t in texts),
    }}


def scorecard(results) -> str:
    from app.config import settings

    lines = ["# How good is the AI?", "", "Made by `python evals/run.py`, which runs the real model on fixed interviews and checks the",
             "results with plain rules. Small numbers of cases, so read these as a warning system, not as a grade.", "",
             f"Model: `{settings.ollama_model}` for the interviewer, `{settings.ollama_eval_model or settings.ollama_model}` for reports.", ""]
    if i := results.get("interviewer"):
        lines += ["## The interviewer", "", f"{i['replies']} replies in {len(INTERVIEWS)} interviews. Half of the replies were complete within {i['median_seconds']} seconds.", "",
                  "| A reply | Kept |", "|---|---|", *(f"| {rule} | {n} of {i['replies']} |" for rule, n in i["rules"].items()), "",
                  "Some of the replies:", ""]
        for t in i["examples"][:3]:
            lines += [f"> **Answer:** {t['answer']}  ", f"> **Reply:** {t['reply']}", ""]
    if r := results.get("reports"):
        lines += ["## The report writer", "", "Three made-up interviews with the same questions and very different answers.", "",
                  "| Interview | Score | Time to write |", "|---|---|---|", *(f"| {k} | {v['score']} | {v['seconds']} s |" for k, v in r["reports"].items()), "",
                  "| Rule | Kept |", "|---|---|", *(f"| {rule} | {'yes' if ok else 'no'} |" for rule, ok in r["rules"].items()), ""]
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    from app.migrate import upgrade_database

    upgrade_database()
    wanted = sys.argv[1:] or ["interviewer", "reports"]
    results = json.loads(RESULTS.read_text()) if RESULTS.is_file() else {}
    for part in wanted:
        results[part] = {"interviewer": interviewer, "reports": reports}[part]()
        print(json.dumps(results[part]["rules"], indent=1))
    RESULTS.write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n")
    (ROOT / "docs" / "EVALUATION.md").write_text(scorecard(results))
