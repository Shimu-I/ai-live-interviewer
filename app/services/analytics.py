"""
Turns a user's interviews (plain dicts) into the numbers shown on their
personal dashboard: totals, practice minutes, score trend, skill breakdown,
weak areas, tips, per-role stats and daily activity. Pure functions — the
database queries live in app/routers/dashboard.py.
"""
import math
from datetime import datetime, timedelta

from app.clock import utcnow
from app.services.eval_parse import CATEGORY_KEYS, CATEGORY_LABELS

STATUS_LABELS = {
    "COMPLETED": "Completed",
    "QUIT": "Quit early",
    "TIME_EXPIRED": "Time ran out",
    "ACTIVE": "In progress",
    "STARTING": "In progress",
    "PAUSED": "Paused",
    "FAILED": "Failed",
    "CREATED": "Not started",
}
STATUS_CLASSES = {
    "COMPLETED": "completed",
    "QUIT": "quit",
    "TIME_EXPIRED": "expired",
    "FAILED": "quit",
}
FILTERS = {"completed": {"COMPLETED"}, "quit": {"QUIT"}, "expired": {"TIME_EXPIRED"}}


# ── Turning long AI feedback into something you can scan ──────────────────────────────────────────
# Themes group similar feedback (by keywords) so the dashboard can show "this came up in 3 of 4
# interviews" instead of a wall of near-identical sentences. Each theme has one short default tip.
THEMES = [
    ("examples", "Concrete examples",
     ("example", "specific", "evidence", "concrete", "detail", "instance", "illustrat", "metric", "quantif", "number"),
     "Prepare three short stories with a clear result, and quote numbers where you can."),
    ("depth", "Depth of answers",
     ("depth", "superficial", "brief", "elaborate", "shallow", "thin", "surface", "vague", "short", "expand"),
     "Answer in three parts: your approach, one concrete detail, and the result."),
    ("structure", "Structure and clarity",
     ("structur", "organi", "coheren", "rambl", "logical", "flow"),
     "Use a simple frame: your point, the reason, then an example."),
    ("technical", "Technical knowledge",
     ("technical", "knowledge", "concept", "understanding", "fundamental", "theory", "algorithm", "expertise", "skills"),
     "Review the core concepts for this role and explain one aloud in plain words."),
    ("problem", "Problem solving",
     ("problem", "approach", "solve", "solution", "critical", "reasoning", "analy", "on your feet"),
     "Think aloud: restate the problem, list the options, pick one and say why."),
    ("communication", "Communication",
     ("communicat", "articulat", "explain", "express", "confus", "jargon", "clear"),
     "Slow down, use short sentences, and cut the filler words."),
]
THEME_LABELS = {key: label for key, label, _w, _t in THEMES}
THEME_TIPS = {key: tip for key, _l, _w, tip in THEMES}
STRENGTH_LABELS = {
    "examples": "Concrete examples", "depth": "Depth", "structure": "Clear structure",
    "technical": "Technical knowledge", "problem": "Problem solving", "communication": "Clear communication",
}
CATEGORY_THEME = {
    "communication": "communication", "role_knowledge": "technical", "problem_solving": "problem",
    "structure_clarity": "structure", "examples_evidence": "examples",
}
RADAR_LABELS = {
    "communication": "Communication", "role_knowledge": "Role knowledge", "problem_solving": "Problem solving",
    "structure_clarity": "Structure", "examples_evidence": "Examples",
}


def classify(text: str) -> str:
    """The theme whose keywords match the text best ('other' if none match). Ties go to the earlier theme."""
    low = str(text).lower()
    best_key, best_hits = "other", 0
    for key, _label, words, _tip in THEMES:
        hits = sum(1 for w in words if w in low)
        if hits > best_hits:
            best_key, best_hits = key, hits
    return best_key


def short(text: str, limit: int = 90) -> str:
    """Shorten a sentence for display, cutting at a natural pause if there is one."""
    text = " ".join(str(text).split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    for sep in (". ", "; ", ", "):
        i = cut.rfind(sep)
        if i >= limit * 0.5:
            return cut[:i].rstrip(",;.") + "…"
    i = cut.rfind(" ")
    return (cut[:i] if i > 0 else cut).rstrip(",;.") + "…"


def next_goal(avg: float) -> int:
    return 60 if avg < 60 else 75 if avg < 75 else 90 if avg < 90 else 100


def build_radar(averages: dict, latest=None):
    """Geometry for a five-axis skill radar drawn as inline SVG (viewBox 300 x 270)."""
    keys = [k for k in CATEGORY_KEYS if k in averages]
    n = len(keys)
    if n < 3:
        return None
    cx, cy, radius = 150.0, 132.0, 82.0

    def point(i, fraction):
        angle = -math.pi / 2 + 2 * math.pi * i / n
        return cx + radius * fraction * math.cos(angle), cy + radius * fraction * math.sin(angle), angle

    def fmt(p):
        return f"{p[0]:.1f},{p[1]:.1f}"

    labels, dots, legend = [], [], []
    for i, key in enumerate(keys):
        x, y, angle = point(i, 1 + 18 / radius)
        cos, sin = math.cos(angle), math.sin(angle)
        labels.append({"x": round(x, 1), "y": round(y + (-2 if sin < -0.8 else 10 if sin > 0.8 else 4), 1),
                       "anchor": "middle" if abs(cos) < 0.25 else ("start" if cos > 0 else "end"),
                       "text": RADAR_LABELS.get(key, key)})
        px, py, _ = point(i, averages[key] / 100)
        dots.append({"x": round(px, 1), "y": round(py, 1), "score": averages[key]})
        legend.append({"key": key, "label": CATEGORY_LABELS.get(key, key), "score": averages[key]})

    show_latest = bool(latest) and all(k in latest for k in keys)
    return {
        "cx": cx, "cy": cy,
        "rings": [" ".join(fmt(point(i, f)) for i in range(n)) for f in (0.25, 0.5, 0.75, 1.0)],
        "axes": [{"x": round(point(i, 1)[0], 1), "y": round(point(i, 1)[1], 1)} for i in range(n)],
        "poly": " ".join(fmt(point(i, averages[k] / 100)) for i, k in enumerate(keys)),
        "latest_poly": " ".join(fmt(point(i, latest[k] / 100)) for i, k in enumerate(keys)) if show_latest else None,
        "dots": dots, "labels": labels, "legend": legend,
    }


def build_insights(evaluated, categories) -> dict:
    """
    evaluated: rows with a finished report, oldest first. categories: [{key, label, avg}] weakest first.
    Returns the visual pieces for the dashboard: recurring-issue cards, a focus plan, strength chips, a radar.
    """
    total = len(evaluated)
    newest_first = list(reversed(evaluated))
    info = {key: {"interviews": 0, "issues": [], "tips": []} for key, *_ in THEMES}
    other_issues = []
    strength_counts, other_strengths = {}, []

    def add_unique(items, text):
        if text.strip() and text.strip().lower() not in {i.lower() for i in items}:
            items.append(text.strip())

    for row in newest_first:
        seen_issue_themes, seen_strength_themes = set(), set()
        for text in row.get("weaknesses") or []:
            key = classify(text)
            if key == "other":
                add_unique(other_issues, text)
                continue
            seen_issue_themes.add(key)
            add_unique(info[key]["issues"], text)
        for text in row.get("tips") or []:
            key = classify(text)
            if key != "other":
                add_unique(info[key]["tips"], text)
        for text in row.get("strengths") or []:
            key = classify(text)
            if key == "other":
                add_unique(other_strengths, text)
            else:
                seen_strength_themes.add(key)
        for key in seen_issue_themes:
            info[key]["interviews"] += 1
        for key in seen_strength_themes:
            strength_counts[key] = strength_counts.get(key, 0) + 1

    order = {key: i for i, (key, *_r) in enumerate(THEMES)}
    themes = [
        {"key": key, "label": THEME_LABELS[key], "interviews": v["interviews"], "total": total,
         "pct": round(100 * v["interviews"] / total) if total else 0,
         "issues": v["issues"][:6], "headline": short(v["issues"][0]) if v["issues"] else "",
         "tip": THEME_TIPS[key], "tips": v["tips"][:5]}
        for key, v in info.items() if v["interviews"]
    ]
    themes.sort(key=lambda t: (-t["interviews"], -len(t["issues"]), order[t["key"]]))

    plan = []
    for c in categories[:3]:
        if c["avg"] >= 90:
            continue
        goal = next_goal(c["avg"])
        plan.append({"key": c["key"], "label": c["label"], "avg": c["avg"], "goal": goal, "gap": goal - c["avg"],
                     "action": THEME_TIPS[CATEGORY_THEME[c["key"]]]})

    chips = [{"label": STRENGTH_LABELS[k], "count": n, "title": ""} for k, n in strength_counts.items()]
    chips.sort(key=lambda c: (-c["count"], c["label"]))
    chips += [{"label": short(t, 60), "count": 1, "title": t} for t in other_strengths[:2]]

    averages = {c["key"]: c["avg"] for c in categories}
    latest = newest_first[0].get("category_scores") if total >= 2 else None
    return {
        "evaluated": total,
        "themes": themes[:4],
        "other_issues": [short(t, 110) for t in other_issues[:3]] if not themes else [],
        "focus_plan": plan,
        "strength_chips": chips[:6],
        "radar": build_radar(averages, latest),
    }


def score_class(score) -> str:
    if score is None:
        return "score-none"
    return "score-high" if score >= 75 else "score-mid" if score >= 55 else "score-low"


def duration_label(seconds) -> str:
    if not seconds:
        return "—"
    return f"{round(seconds / 60)} min" if seconds >= 90 else f"{int(seconds)} s"


def _unique(items, limit):
    seen, out = set(), []
    for text in items:
        key = text.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(text.strip())
        if len(out) >= limit:
            break
    return out


def _mean(values):
    return sum(values) / len(values) if values else None


def summarize(rows, tz_offset_minutes: int = 0, now=None, status_filter: str = "all", history_limit: int = 50) -> dict:
    """
    rows: list of dicts with keys id, job_role, interview_type, status (str),
    when (datetime, UTC), actual_duration (seconds|None), eval_status,
    overall_score, category_scores, strengths, weaknesses, tips.
    tz_offset_minutes is JavaScript's Date.getTimezoneOffset() (UTC minus local).
    """
    now = now or utcnow()
    local = lambda dt: dt - timedelta(minutes=tz_offset_minutes)
    today = local(now).date()

    given = [r for r in rows if r["status"] != "CREATED"]
    evaluated = sorted(
        (r for r in given if r.get("eval_status") == "COMPLETED" and r.get("overall_score") is not None),
        key=lambda r: r["when"],
    )

    # ── totals & time spent ───────────────────────────────────────────────
    completed = sum(1 for r in given if r["status"] == "COMPLETED")
    totals = {
        "given": len(given),
        "completed": completed,
        "quit": sum(1 for r in given if r["status"] == "QUIT"),
        "expired": sum(1 for r in given if r["status"] == "TIME_EXPIRED"),
        "in_progress": sum(1 for r in given if r["status"] in ("ACTIVE", "STARTING", "PAUSED")),
    }
    durations = [r["actual_duration"] for r in given if r.get("actual_duration")]
    minutes_total = round(sum(durations) / 60, 1)

    # ── scores ────────────────────────────────────────────────────────────
    scores = [r["overall_score"] for r in evaluated]
    trend = None
    if len(scores) >= 2:
        recent, earlier = scores[-3:], scores[-6:-3]
        trend = round(_mean(recent) - _mean(earlier), 1) if earlier else round(scores[-1] - scores[0], 1)
    score_info = {
        "count": len(scores),
        "avg": round(_mean(scores)) if scores else None,
        "best": max(scores) if scores else None,
        "latest": scores[-1] if scores else None,
        "trend": trend,
    }
    score_history = [
        {"id": r["id"], "score": r["overall_score"], "role": r["job_role"],
         "date": local(r["when"]).strftime("%d %b")}
        for r in evaluated[-12:]
    ]

    # ── skill breakdown, weak areas, tips ──────────────────────────────────
    categories = []
    for key in CATEGORY_KEYS:
        vals = [r["category_scores"][key] for r in evaluated
                if isinstance(r.get("category_scores"), dict) and isinstance(r["category_scores"].get(key), (int, float))]
        if vals:
            categories.append({"key": key, "label": CATEGORY_LABELS[key], "avg": round(_mean(vals))})
    categories.sort(key=lambda c: c["avg"])

    newest_first = list(reversed(evaluated))
    flatten = lambda field: [t for r in newest_first for t in (r.get(field) or [])]

    # ── per role ──────────────────────────────────────────────────────────
    roles = {}
    for r in given:
        info = roles.setdefault(r["job_role"], {"role": r["job_role"], "count": 0, "seconds": 0, "scores": []})
        info["count"] += 1
        info["seconds"] += r.get("actual_duration") or 0
        if r in evaluated:
            info["scores"].append(r["overall_score"])
    role_rows = sorted(
        ({"role": v["role"], "count": v["count"], "minutes": round(v["seconds"] / 60, 1),
          "avg_score": round(_mean(v["scores"])) if v["scores"] else None} for v in roles.values()),
        key=lambda v: (-v["count"], v["role"]),
    )

    # ── activity over the last 14 days ─────────────────────────────────────
    per_day = {}
    for r in given:
        day = local(r["when"]).date()
        entry = per_day.setdefault(day, {"count": 0, "seconds": 0})
        entry["count"] += 1
        entry["seconds"] += r.get("actual_duration") or 0
    days = []
    for offset in range(13, -1, -1):
        day = today - timedelta(days=offset)
        entry = per_day.get(day, {"count": 0, "seconds": 0})
        days.append({"label": day.strftime("%d"), "weekday": day.strftime("%a"), "count": entry["count"],
                     "minutes": round(entry["seconds"] / 60, 1)})
    peak = max((d["count"] for d in days), default=0)
    for d in days:
        d["pct"] = 0 if not d["count"] else max(12, round(100 * d["count"] / peak))
    streak, day = 0, today if per_day.get(today) else today - timedelta(days=1)
    while per_day.get(day):
        streak += 1
        day -= timedelta(days=1)
    week = days[-7:]

    # ── history table ──────────────────────────────────────────────────────
    wanted = FILTERS.get(status_filter)
    table = []
    for r in sorted(rows, key=lambda r: r["when"], reverse=True):
        if wanted and r["status"] not in wanted:
            continue
        stamp = local(r["when"])
        table.append({
            "id": r["id"], "role": r["job_role"], "type": str(r.get("interview_type", "")).title(),
            "status": r["status"], "status_label": STATUS_LABELS.get(r["status"], r["status"].title()),
            "status_class": STATUS_CLASSES.get(r["status"], "active"),
            "date_label": stamp.strftime("%d %b %Y"), "time_label": stamp.strftime("%H:%M"),
            "duration_label": duration_label(r.get("actual_duration")),
            "score": r.get("overall_score") if r.get("eval_status") == "COMPLETED" else None,
            "eval_status": r.get("eval_status"),
        })

    return {
        "has_data": bool(given),
        "totals": totals,
        "completion_rate": round(100 * completed / len(given)) if given else 0,
        "minutes_total": minutes_total,
        "minutes_avg": round(minutes_total / len(durations), 1) if durations else 0,
        "scores": score_info,
        "score_history": score_history,
        "categories": categories,
        "weakest": [c["label"] for c in categories[:2]],
        "strongest": [c["label"] for c in reversed(categories[-2:])] if len(categories) > 2 else [],
        "weaknesses": _unique(flatten("weaknesses"), 6),
        "tips": _unique(flatten("tips"), 6),
        "strengths": _unique(flatten("strengths"), 5),
        "insights": build_insights(evaluated, categories),
        "roles": role_rows,
        "activity": {
            "days": days,
            "streak": streak,
            "week_interviews": sum(d["count"] for d in week),
            "week_minutes": round(sum(d["minutes"] for d in week), 1),
            "active_days": sum(1 for d in days if d["count"]),
        },
        "history": table[:history_limit],
        "history_total": len(table),
    }
