"""
Turns a user's interviews (plain dicts) into the numbers shown on their
personal dashboard: totals, practice minutes, score trend, skill breakdown,
weak areas, tips, per-role stats and daily activity. Pure functions — the
database queries live in app/routers/dashboard.py.
"""
from datetime import datetime, timedelta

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
    now = now or datetime.utcnow()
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
