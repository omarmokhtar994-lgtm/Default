# © 2026 Omar Mokhtar. All rights reserved.
"""Phase CC (owner, 2026-12-08: "Something to track HC changes WoW and to be captured also"): headcount week over week, counted from each week's
schedule in use. Headcount is everyone on the week's roster; working is everyone with a shift that week; on leave is everyone whose working days are
all leave (still headcount, never a leaver). Joined and left compare names with the last earlier week that had a schedule. Pure: weeks in, rows out."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .versions import shift_span

WEEKS_A_MONTH = 4.345
REASONS = {"joined": ("New hire", "Transfer in", "Return", "Other"),
           "left": ("Resigned", "Terminated", "Transfer out", "Long leave", "Other")}


def roster(week: Dict[str, Any]) -> Dict[str, Dict[str, str]]:
    """Name -> Emp ID (the Schedule tab's column, "" when blank), language, team lead (the TL column) and the week's state: working, leave or
    off."""
    out: Dict[str, Dict[str, str]] = {}
    for a in week.get("associates", []):
        cells = [str(c or "").strip() for c in a.get("days", [])]
        state = ("working" if any(shift_span(c) for c in cells) else
                 "leave" if any(c.casefold().startswith("leave") for c in cells) else "off")
        out[a["name"]] = {"emp_id": str(a.get("emp_id") or "").strip(), "language": a.get("language", "") or "",
                          "tl": " ".join((a.get("tl") or "").split()), "state": state}
    return out


def _fold(name: str) -> str:
    return " ".join(name.split()).casefold()


def compare(prev: Dict[str, Any], cur: Dict[str, Any]) -> Dict[str, Any]:
    """Who joined and who left, by Emp ID where both weeks have one (owner, 2026-12-08: "tracking things accurately with emp id or names"), else by
    name (spaces and letter case aside). The same Emp ID under another name is a rename, not a leaver and a joiner: ``renamed`` lists
    (old name, new name, Emp ID)."""
    left, joined = set(prev), set(cur)
    renamed = []
    by_id = {v["emp_id"]: n for n, v in prev.items() if v.get("emp_id")}
    for n, v in cur.items():
        old = by_id.get(v.get("emp_id") or "")
        if old is not None and old in left:
            left.discard(old)
            joined.discard(n)
            if old != n:
                renamed.append((old, n, v["emp_id"]))
    by_name = {_fold(n): n for n in left if not (prev[n].get("emp_id") and any(c.get("emp_id") for c in cur.values()))}
    for n in sorted(joined):
        old = by_name.get(_fold(n))
        if old is not None and not (cur[n].get("emp_id") and prev[old].get("emp_id")):
            left.discard(old)
            joined.discard(n)
            del by_name[_fold(n)]
    return {"joined": sorted(joined), "left": sorted(left), "renamed": sorted(renamed)}


def _count(names: Dict[str, Dict[str, str]], key: str) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for info in names.values():
        label = info[key] or "Not given"
        out[label] = out.get(label, 0) + 1
    return dict(sorted(out.items()))


def rows(weeks: Sequence[Tuple[date, Optional[Dict[str, Any]]]]) -> List[Dict[str, Any]]:
    """One row a week, oldest first. A week with no schedule is ``{"week", "missing": True}``; the next week compares with the last one that had one."""
    out: List[Dict[str, Any]] = []
    last: Optional[Tuple[date, Dict[str, Dict[str, str]]]] = None
    for when, week in sorted(weeks, key=lambda w: w[0]):
        if week is None:
            out.append({"week": when, "missing": True})
            continue
        names = roster(week)
        row: Dict[str, Any] = {"week": when, "missing": False, "hc": len(names),
                               "working": sum(1 for v in names.values() if v["state"] == "working"),
                               "on_leave": sum(1 for v in names.values() if v["state"] == "leave"),
                               "joined": [], "left": [], "renamed": [], "net": None, "attrition": None, "compared_with": None, "prev_hc": None,
                               "by_language": _count(names, "language"), "by_tl": _count(names, "tl"), "names": names}
        if last is not None:
            moved = compare(last[1], names)
            row.update(moved, gone={n: last[1][n] for n in moved["left"]},  # a leaver's Emp ID, language and team lead, from the week before
                       net=len(names) - len(last[1]), compared_with=last[0], prev_hc=len(last[1]),
                       attrition=round(100 * len(moved["left"]) / len(last[1]), 1) if last[1] else None)
        out.append(row)
        last = (when, names)
    return out


def monthly_attrition(table: Sequence[Dict[str, Any]], last: int = 12) -> Optional[float]:
    """Leavers over the average previous headcount, per 4.345 weeks, over the last ``last`` comparisons (the weeks they span); None under 2."""
    compared = [r for r in table if not r["missing"] and r["compared_with"] is not None and r["prev_hc"]][-last:]
    if len(compared) < 2:
        return None
    weeks = sum((r["week"] - r["compared_with"]).days / 7 for r in compared)
    mean_hc = sum(r["prev_hc"] for r in compared) / len(compared)
    return round(sum(len(r["left"]) for r in compared) / mean_hc * WEEKS_A_MONTH / weeks * 100, 1)


class HeadcountBook:
    """The week-by-week page's figures for one program (LOB): each week's schedule in use (as the RTA reads it, ``DayBook.version``), the team
    manager of each person (``DayBook.team_of``: account, team managers sheet, then the Schedule tab's TL column) and the reasons people captured."""

    def __init__(self, store, days) -> None:  # type: ignore[no-untyped-def]
        self.store, self.days = store, days

    def _week_of(self, program: str, start: date) -> Optional[Dict[str, Any]]:
        row, _ = self.days.version(program, start)
        return self.days._week(row) if row is not None else None

    def weeks(self, program: str, last: int = 12) -> Dict[str, Any]:
        starts = sorted({date.fromisoformat(v["week_start"]) for v in self.store.list_schedules(program=program) if v.get("week_start")})
        if not starts:
            return {"rows": [], "monthly": None}
        first = max(starts[0], starts[-1] - timedelta(weeks=last - 1))
        span = [first + timedelta(weeks=i) for i in range((starts[-1] - first).days // 7 + 1)]
        table = rows([(w, self._week_of(program, w)) for w in span])
        kept = {(m["week_start"], m["kind"], m["associate"]): m for m in self.store.list_hc_moves(program)}
        for r in table:
            if r["missing"]:
                continue
            team = self.days.team_of(program, r["week"])
            r["tm"] = {n: (team.get(n) or {}).get("name", "") for n in list(r["names"]) + list(r.get("gone", {}))}
            r["by_tm"] = _count({n: {"tm": r["tm"][n]} for n in r["names"]}, "tm")
            r["reasons"] = {(kind, n): kept[(r["week"].isoformat(), kind, n)] for kind in ("joined", "left") for n in r[kind]
                            if (r["week"].isoformat(), kind, n) in kept}
        return {"rows": table, "monthly": monthly_attrition(table)}

    def set_reason(self, program: str, week_start: date, name: str, kind: str, reason: str, note: str, user_id: int) -> None:
        """Keep why ``name`` joined or left (``kind``) in the week starting ``week_start``; ValueError in words otherwise."""
        if kind not in REASONS:
            raise ValueError("Say whether they joined or left.")
        if reason not in REASONS[kind]:
            raise ValueError(f"Pick a reason: {', '.join(REASONS[kind])}.")
        note = " ".join((note or "").split())
        if len(note) > 200:
            raise ValueError("Keep the note to 200 characters.")
        row = next((r for r in self.weeks(program, last=520)["rows"] if r["week"] == week_start and not r["missing"]), None)
        if row is None or name not in row[kind]:
            raise ValueError(f"{name} {'did not join' if kind == 'joined' else 'did not leave'} in the week of {week_start:%d %b %Y}.")
        self.store.set_hc_move(program=program, week_start=week_start.isoformat(), associate=name, kind=kind, reason=reason, note=note,
                               user_id=user_id)
