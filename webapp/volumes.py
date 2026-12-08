# © 2026 Omar Mokhtar. All rights reserved.
"""Phase BI: volumes, forecast, people needed and how the week went (owner, 2026-11-03).

One ``VolumeBook`` per site. It keeps a program's actual volumes per channel (``webapp/volumes_io.py`` reads them in), turns a typed week total
into calls per day and interval from the program's own last weeks (``webapp/forecast.py``), works out the people needed on the floor with Erlang
for programs counted by service level or volume weighted (``webapp/erlang.py``), and reports how a week went: offered over forecast, the trend of
that over the weeks, and for one day the calls, the people the system asked for, the people Erlang says the calls needed, and who was there.

A suggestion is computed when a page is opened from the stored actuals (the same N whole weeks for every weekday), the planner's events, AI periods,
growth rates and last year's totals (``webapp/drivers.py``). A forecast the planner saves keeps its own grid and the weeks and handle time behind it
(Phase BJ), so later changes to the history, events or settings do not move it; the people needed are always worked out from the grid and the
current settings. Days run in the input sheet's order (Sun to Sat); intervals are the program's interval (30 minutes unless its schedule says
otherwise). The people needed are the people on the floor: the engine adds the program's shrinkage itself when it builds the schedule, so the
requirement workbook is not divided by it.
"""
from __future__ import annotations

import io
import math
from dataclasses import replace
from datetime import date, datetime, timedelta
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

from openpyxl import Workbook

from . import drivers as D, erlang, forecast as F, forecast_methods as M, volumes_grain as G, volumes_zone as Z
import calendar
from collections import Counter

from . import capacity as CAP, open_hours as H, outlook as O, sites as SITES
from .channel_template import _head, _title
from .volumes_io import CHANNELS, DAY_NAMES, FIRST_DAY, ParsedVolumes

MAX_TOTAL = 5_000_000
LAST_WEEK = date(2100, 1, 1)
MIN_DAYS_IN_A_WEEK = 5          # a week counts in the weekly totals when it holds at least this many days of data
TREND_WEEKS = 8
FALLBACK_AHT = {"Phone": 300.0, "Chat": 420.0, "Email": 600.0}

DEFAULTS: Dict[str, Dict[str, Any]] = {
    "Phone": {"aht": None, "sl_target": 80, "sl_seconds": 20, "occupancy": 88, "shrinkage": 30, "concurrency": 1.0,
              "forecast_weeks": 6, "band_low": 90, "band_high": 110},
    "Chat": {"aht": None, "sl_target": 80, "sl_seconds": 30, "occupancy": 85, "shrinkage": 30, "concurrency": 2.0,
             "forecast_weeks": 6, "band_low": 90, "band_high": 110},
    "Email": {"aht": None, "sl_target": 80, "sl_seconds": 3600, "occupancy": 85, "shrinkage": 30, "concurrency": 1.0,
              "forecast_weeks": 6, "band_low": 90, "band_high": 110},
}
RANGES = {"aht": (10, 7200), "sl_target": (50, 100), "sl_seconds": (5, 86400), "occupancy": (50, 100), "shrinkage": (0, 60),
          "concurrency": (1, 5), "forecast_weeks": (3, 26), "band_low": (50, 100), "band_high": (100, 200)}
LABELS = {"aht": "Handle time (seconds)", "sl_target": "Service level target (%)", "sl_seconds": "Answer within (seconds)",
          "occupancy": "Highest occupancy (%)", "shrinkage": "Shrinkage (%)", "concurrency": "Chats at once per agent",
          "forecast_weeks": "Weeks of history (the same weeks for every weekday)", "band_low": "OTF on target from (%)", "band_high": "OTF on target up to (%)"}
EGYPT = ZoneInfo("Africa/Cairo")


def _today() -> date:
    return datetime.now(EGYPT).date()


def _whole(value: Any, what: str) -> int:
    """A whole number of calls from a number or the text a form sent ("12,600"); ValueError in words otherwise."""
    if isinstance(value, bool):
        raise ValueError(f"{what} is a whole number.")
    if isinstance(value, float):
        if value != int(value):
            raise ValueError(f"{what} is a whole number.")
        value = int(value)
    if isinstance(value, str):
        text = value.strip().replace(",", "").replace(" ", "")
        if not text.isdecimal():                                   # not isdigit: "²" is a digit that int() cannot read
            raise ValueError(f"{what} is a whole number of zero or more.")
        value = int(text)
    if not isinstance(value, int) or value < 0 or value > MAX_TOTAL:
        raise ValueError(f"{what} is a whole number from 0 to {MAX_TOTAL:,}.")
    return value


def _check_week(week_start: date) -> None:
    """A week between 2015 and 2100; outside that the calendar arithmetic runs off the end of Python's dates, so it is refused in words instead."""
    if not FIRST_DAY <= week_start < LAST_WEEK:
        raise ValueError(f"Pick a week between {FIRST_DAY.year} and {LAST_WEEK.year}.")


def _iso(text: str) -> date:
    return date.fromisoformat(text)


def site_day(weekday: int) -> int:
    """Python's weekday (Monday 0) as the input sheet's day index (Sunday 0)."""
    return (weekday + 1) % 7


def py_day(index: int) -> int:
    return (index - 1) % 7


class VolumeBook:
    def __init__(self, store: Any, measure_of: Callable[[str], str] = lambda key: "interval",
                 staffing: Callable[[str, date], Optional[Dict[int, Tuple[float, float, float]]]] = lambda key, on: None,
                 step_of: Callable[[str], int] = lambda key: 30):
        self.store = store
        self.measure_of = measure_of
        self.staffing = staffing
        self.step_of = step_of

    # ---------------------------------------------------------------- settings
    def settings(self, key: str) -> Dict[str, Dict[str, Any]]:
        saved = self.store.volume_settings(key) or {}
        return {ch: {**DEFAULTS[ch], **{k: v for k, v in (saved.get(ch) or {}).items() if k in DEFAULTS[ch]}} for ch in CHANNELS}

    def zone(self, key: str) -> str:
        """The time zone the program's volumes are kept in (Cairo, the site's own, unless set): every interval of every day is in it."""
        saved = self.store.volume_settings(key) or {}
        return saved["zone"] if saved.get("zone") in Z.NAMES else Z.HOME

    def set_zone(self, key: str, zone: Any, user_id: Optional[int]) -> None:
        """Change the zone the volumes are read in. Volumes already held are not moved: they were kept in the zone they were saved in, so change it before adding
        any, or delete and add them again."""
        Z.check_zone(zone)
        saved = {**(self.store.volume_settings(key) or {}), "zone": zone}
        self.store.set_volume_settings(key, saved, user_id)

    def set_settings(self, key: str, data: Dict[str, Dict[str, Any]], user_id: Optional[int]) -> None:
        """Save settings for some channels (merged with what is kept). Everything is checked first: nothing is saved when anything is wrong."""
        merged = self.settings(key)
        for channel, values in data.items():
            if channel not in CHANNELS:
                raise ValueError("The channel is Phone, Chat or Email.")
            for name, raw in values.items():
                if name not in DEFAULTS[channel]:
                    raise ValueError("That setting does not exist.")
                if name == "aht" and (raw is None or str(raw).strip() == ""):
                    merged[channel]["aht"] = None
                    continue
                try:
                    number = float(str(raw).replace(",", "")) if not isinstance(raw, (int, float)) else float(raw)
                except ValueError:
                    raise ValueError(f"{LABELS[name]} is a number.") from None
                low, high = RANGES[name]
                if not math.isfinite(number) or not low <= number <= high:
                    raise ValueError(f"{LABELS[name]} is {low} to {high}.")
                merged[channel][name] = int(number) if name not in ("concurrency", "aht") and number == int(number) else number
            if merged[channel]["band_low"] >= merged[channel]["band_high"]:
                raise ValueError("The OTF band starts below where it ends.")
        self.store.set_volume_settings(key, {**(self.store.volume_settings(key) or {}), **merged, "zone": self.zone(key)}, user_id)

    def open_hours(self, key: str) -> Dict[str, Dict[str, Any]]:
        """The hours each channel is worked and its minimum cover (Phase BL). Nothing set is ``{"min_cover": 1, "days": {}}``: open all day, as before."""
        saved = (self.store.volume_settings(key) or {}).get("hours")
        saved = saved if isinstance(saved, dict) else {}
        return {ch: H.read(saved.get(ch)) for ch in CHANNELS}

    def set_open_hours(self, key: str, data: Dict[str, Dict[str, Any]], user_id: Optional[int], typed_in: Any = None, on: Optional[date] = None) -> None:
        """Save the hours of some channels (merged with what is kept). Everything is checked first: nothing is saved when anything is wrong.
        ``typed_in`` (Phase BM): the zone the hours were typed in; they are kept in the program's zone, moved by the difference between the two on
        the day ``on`` (today)."""
        merged = self.open_hours(key)
        move = 0 if typed_in in (None, self.zone(key)) else Z.minutes_between(typed_in, self.zone(key), on or datetime.now(EGYPT).date())
        for channel, hours in data.items():
            if channel not in CHANNELS:
                raise ValueError("The channel is Phone, Chat or Email.")
            read = H.read(hours)
            if move:
                try:
                    read = H.read({**read, "days": Z.shift_hours(read["days"], move)})
                except ValueError as exc:
                    raise ValueError(f"{channel}: {exc}") from None
            merged[channel] = read
        self.store.set_volume_settings(key, {**(self.store.volume_settings(key) or {}), "hours": merged}, user_id)

    # ---------------------------------------------------------------- sites (Phase BL)
    def sites(self, key: str) -> Dict[str, Any]:
        """The program's sites and who takes which contacts; no sites until some are entered."""
        return SITES.read((self.store.volume_settings(key) or {}).get("sites"))

    def set_sites(self, key: str, doc: Any, user_id: Optional[int]) -> None:
        """Save the sites and rules, checked whole first (nothing is kept when anything is wrong); the settings, hours and zone stay."""
        self.store.set_volume_settings(key, {**(self.store.volume_settings(key) or {}), "sites": SITES.clean(doc)}, user_id)

    def for_site(self, key: str, f: Dict[str, Any], site: Optional[str]) -> Dict[str, Any]:
        """The forecast ``f`` as one site sees it: its share of every interval's contacts (every contact with exactly one site) and the people
        that share needs, worked out for that site alone. No site, or no grid, comes back as it is."""
        if not site:
            return f
        doc = self.sites(key)
        names = [s["name"] for s in doc["sites"]]
        if site not in names:
            raise ValueError("That site does not exist.")
        if not f.get("calls") or f.get("error"):
            return f
        step, channel = f["step"], f["channel"]
        shares = SITES.table(doc, channel, step)
        pick = names.index(site)
        calls = [[F.distribute(int(c), [shares[d][i].get(n, 0.0) for n in names])[pick] if c else 0 for i, c in enumerate(row)]
                 for d, row in enumerate(f["calls"])]
        out = dict(f)
        out.update(calls=calls, day_totals={d: sum(calls[d]) for d in range(7)}, site=site, total=sum(sum(r) for r in calls))
        if f.get("needs") is not None:
            try:
                events = self.drivers(key)["events"]
            except ValueError:
                events = []
            needs, service = self._needs(key, channel, calls, f["aht"], self.settings(key)[channel], self._dates(date.fromisoformat(f["week_start"])), events)
            for d in range(7):   # a site with no share of an interval needs nobody there, not even the minimum cover
                for i in range(len(needs[d])):
                    if shares[d][i].get(site, 0.0) <= 0:
                        needs[d][i] = 0
                        if service is not None:
                            service[d][i] = None
            out["needs"], out["service"] = needs, service
        return out

    # ---------------------------------------------------------------- the months ahead (Phase BL)
    def outlook_index(self, key: str, channel: str) -> Dict[int, float]:
        """The seasonal index (percent of the trend) the planner typed per month for a channel, for months the history has not seen."""
        saved = (((self.store.volume_settings(key) or {}).get("outlook") or {}).get(channel)) or {}
        return {int(m): float(v) for m, v in saved.items() if str(m).isdigit() and 1 <= int(m) <= 12 and isinstance(v, (int, float))}

    def set_outlook_index(self, key: str, channel: str, months: Dict[int, Any], user_id: Optional[int]) -> None:
        """Save the typed index of some months (a blank removes it). Everything is checked first; nothing is kept when anything is wrong."""
        if channel not in CHANNELS:
            raise ValueError("The channel is Phone, Chat or Email.")
        merged = {str(m): v for m, v in self.outlook_index(key, channel).items()}
        for month, raw in months.items():
            if not isinstance(month, int) or not 1 <= month <= 12:
                raise ValueError("A month is 1 to 12.")
            if raw is None or str(raw).strip() == "":
                merged.pop(str(month), None)
                continue
            try:
                number = float(str(raw).replace(",", "").rstrip("% "))
            except ValueError:
                raise ValueError(f"{calendar.month_name[month]}: the index is a percent of the trend, such as 120.") from None
            if not math.isfinite(number) or not 10 <= number <= 400:
                raise ValueError(f"{calendar.month_name[month]}: the index is 10 to 400 percent of the trend.")
            merged[str(month)] = number
        saved = self.store.volume_settings(key) or {}
        self.store.set_volume_settings(key, {**saved, "outlook": {**(saved.get("outlook") or {}), channel: merged}}, user_id)

    # ---------------------------------------------------------------- Phase BS: the capacity plan
    def capacity_inputs(self, key: str, channel: str) -> Optional[Dict[str, Any]]:
        """The figures the planner saved for a channel's capacity plan (checked when saved), or None."""
        saved = (((self.store.volume_settings(key) or {}).get("capacity") or {}).get(channel))
        return dict(saved) if saved else None

    def set_capacity_inputs(self, key: str, channel: str, raw: Dict[str, Any], user_id: Optional[int]) -> Dict[str, Any]:
        """Check the figures and keep them; nothing is kept when any is wrong."""
        if channel not in CHANNELS:
            raise ValueError("The channel is Phone, Chat or Email.")
        checked = CAP.check_inputs(raw, self._next_week())
        saved = self.store.volume_settings(key) or {}
        self.store.set_volume_settings(key, {**saved, "capacity": {**(saved.get("capacity") or {}), channel: checked}}, user_id)
        return checked

    @staticmethod
    def _next_week() -> date:
        today = _today()
        return today + timedelta(days=7 - (today.weekday() + 1) % 7)

    def capacity(self, key: str, channel: str, months: Any = 6) -> Dict[str, Any]:
        """The months ahead (``outlook``) turned into agent hours on the floor week by week, through this channel's latest interval shape and the
        Staffing tab's own rule (Erlang for phone and chat, work for email), then into people needed against people held (``capacity.plan``).
        ``plan`` is None until the planner has saved the figures, or when the history cannot carry a plan (``error`` says why)."""
        start = self._next_week()
        out: Dict[str, Any] = {"channel": channel, "start": start.isoformat(), "inputs": self.capacity_inputs(key, channel), "plan": None, "error": "",
                               "shrinkage": None, "aht": None}
        s = self.settings(key)[channel]
        out["shrinkage"] = float(s["shrinkage"])
        try:
            o = self.outlook(key, channel, start=start, months=months)
            doc = self.drivers(key)
            skip = sorted(set(doc["skip_weeks"]) | set(D.holiday_weeks(doc["events"], channel, start)))
            _, choice, profile, _ = self._read(key, channel, start, self._weeks_wanted(s, None), skip)
        except ValueError as exc:
            out["error"] = str(exc)
            return out
        aht = float(s["aht"]) if s["aht"] else self._aht(key, channel, choice.used)
        out["aht"] = aht
        hours_per_interval = self.step(key) / 60.0
        weeks: List[Dict[str, Any]] = []
        for w in o["weeks"]:
            week_start = date.fromisoformat(w["week"])
            calls = [F.distribute(day["expected"], profile.shares[py_day(d)]) if sum(profile.shares[py_day(d)]) > 0 else [0] * self._slots(key)
                     for d, day in enumerate(w["days"])]
            needs, _ = self._needs(key, channel, calls, aht, s, self._dates(week_start), doc["events"])
            hours = sum(sum(day) for day in needs) * hours_per_interval
            ratio_low = w["low"] / w["expected"] if w["expected"] else 1.0
            ratio_high = w["high"] / w["expected"] if w["expected"] else 1.0
            weeks.append({"week": w["week"], "hours": hours, "low": hours * ratio_low, "high": hours * ratio_high, "contacts": w["expected"]})
        out["weeks_hours"] = weeks
        if out["inputs"]:
            out["plan"] = CAP.plan(weeks, out["inputs"], out["shrinkage"] / 100.0)
            for row, w in zip(out["plan"]["weeks"], weeks):
                row["contacts"] = w["contacts"]
        return out

    def outlook(self, key: str, channel: str, start: Optional[date] = None, months: Any = 6, site: Optional[str] = None) -> Dict[str, Any]:
        """The weeks and months ahead from the history: months (the last may be partial at the front), weeks and their days, each with a range
        and how it was worked out. ``start`` is the Sunday it begins (the week after this one); ``site`` gives one site's share. Events and AI periods
        multiply the days they touch, holidays in the past are left out of the line, and a typed year-over-year rate replaces the measured trend."""
        if channel not in CHANNELS:
            raise ValueError("The channel is Phone, Chat or Email.")
        try:
            n_months = int(months)
        except (TypeError, ValueError):
            raise ValueError("The months ahead are a whole number from 1 to 24.") from None
        if not 1 <= n_months <= 24:
            raise ValueError("The months ahead are a whole number from 1 to 24.")
        start = start or (_today() + timedelta(days=7 - (_today().weekday() + 1) % 7))
        start = start - timedelta(days=(start.weekday() + 1) % 7)
        _check_week(start)
        try:
            doc = self.drivers(key)
        except ValueError:
            raise ValueError("The events and AI periods saved for this program could not be read. Ask for them to be cleared and enter them again.") from None
        sites_doc = self.sites(key)
        names = [x["name"] for x in sites_doc["sites"]]
        if site and site not in names:
            raise ValueError("That site does not exist.")
        days_held = self.store.volume_days(key, channel)
        if not days_held:
            raise ValueError(f"There is no {channel} history. Add actual volumes first.")
        first = max(date.fromisoformat(days_held[0]), start - timedelta(weeks=O.LOOK_BACK_WEEKS + 8))
        daily: Dict[date, float] = {}
        for r in self.store.volume_rows(key, channel, first.isoformat(), (start - timedelta(days=1)).isoformat()):
            day = date.fromisoformat(r["day"])
            daily[day] = daily.get(day, 0.0) + r["offered"]
        # the whole weeks: every weekday most weeks have, with volume
        by_week: Dict[date, Dict[int, float]] = {}
        for day, total in daily.items():
            by_week.setdefault(day - timedelta(days=(day.weekday() + 1) % 7), {})[site_day(day.weekday())] = total
        usual = [d for d in range(7) if sum(1 for w in by_week.values() if w.get(d, 0) > 0) * 2 >= max(1, len(by_week))]
        whole = {w: sum(v.values()) for w, v in by_week.items() if usual and all(v.get(d, 0) > 0 for d in usual) and w + timedelta(days=7) <= start}
        held = D.holiday_weeks(doc["events"], channel, start)
        left_out = {date.fromisoformat(w) for w in list(doc["skip_weeks"]) + list(held)}
        model = O.fit(sorted(whole.items()), left_out)
        # the weekdays' shares of the week, from the newest weeks kept; the intervals' shape only matters to a site's share
        recent = [w for w in sorted(whole) if w not in left_out][-8:]
        share = [sum(by_week[w].get(d, 0) / whole[w] for w in recent) / len(recent) if d in usual else 0.0 for d in range(7)]
        total_share = sum(share) or 1.0
        share = [x / total_share for x in share]
        site_share = [1.0] * 7
        if site:
            step = self.step(key)
            table = SITES.table(sites_doc, channel, step)
            try:
                _, _, profile, _ = self._read(key, channel, model.last + timedelta(days=7), self._weeks_wanted(self.settings(key)[channel], None),
                                              sorted({str(w) for w in left_out}))
                shape = [profile.shares.get(py_day(d)) or [1.0 / (1440 // step)] * (1440 // step) for d in range(7)]
            except ValueError:
                shape = [[1.0 / (1440 // step)] * (1440 // step) for _ in range(7)]
            site_share = [sum(shape[d][i] * table[d][i].get(site, 0.0) / 100.0 for i in range(len(shape[d]))) for d in range(7)]
        growth = doc["growth"]
        yoy = growth["yoy"].get(channel) if growth["method"] == "growth" else None
        typed = self.outlook_index(key, channel)
        m0 = start.month - 1 + n_months
        end = date(start.year + m0 // 12, m0 % 12 + 1, 1) - timedelta(days=1) if True else start
        if end < start:
            end = start
        weeks_out: List[Dict[str, Any]] = []
        months_out: Dict[str, Dict[str, Any]] = {}
        unreached = 0
        w = start
        while w <= end:
            p = O.project(model, w, yoy=yoy, typed=typed)
            if p is None:
                unreached += 1
                w += timedelta(days=7)
                continue
            dates = [w + timedelta(days=k) for k in range(7)]
            factors = D.day_factors(doc["events"], doc["ai"], channel, dates)
            week_days = []
            for k, day in enumerate(dates):
                base = p["expected"] * share[k] * factors[k] * site_share[k]
                low, high = p["low"] * share[k] * factors[k] * site_share[k], p["high"] * share[k] * factors[k] * site_share[k]
                week_days.append({"date": day.isoformat(), "weekday": DAY_NAMES[k], "expected": int(round(base)), "low": int(round(low)), "high": int(round(high)),
                                  "factor": round(factors[k], 4), "events": [e["name"] for e in doc["events"] if channel in e["channels"]
                                                                                and _iso(e["start"]) <= day <= _iso(e["end"])]})
            weeks_out.append({"week": w.isoformat(), "basis": p["basis"], "expected": sum(d["expected"] for d in week_days),
                              "low": sum(d["low"] for d in week_days), "high": sum(d["high"] for d in week_days), "days": week_days})
            touched = set()
            for day, row in zip(dates, week_days):
                if start <= day <= end:
                    label = f"{day.year}-{day.month:02d}"
                    m = months_out.setdefault(label, {"month": label, "label": f"{calendar.month_abbr[day.month]} {day.year}", "days": 0, "expected": 0, "low": 0,
                                                      "high": 0, "weeks": 0, "bases": Counter(),
                                                      "in_month": calendar.monthrange(day.year, day.month)[1]})
                    m["days"] += 1
                    m["expected"] += row["expected"]
                    m["low"] += row["low"]
                    m["high"] += row["high"]
                    if label not in touched:
                        touched.add(label)
                        m["weeks"] += 1
                        m["bases"][p["basis"]] += 1
            w += timedelta(days=7)
        month_rows = []
        for label in sorted(months_out):
            m = months_out[label]
            month_rows.append({**m, "bases": dict(m["bases"]), "partial": m["days"] < m.pop("in_month")})
        notes: List[str] = []
        if model.kind == "trend":
            notes.append(f"Only {O.TREND_REACH} weeks ahead are shown: there are {model.weeks} weeks of history. The months ahead need 26 weeks, and a forecast that follows "
                         "the seasons needs a year.")
        elif model.kind == "partial" or any(wk["basis"] == "unseen" for wk in weeks_out):
            notes.append("The history does not cover every week of the year, so the weeks it has not seen are the trend alone, marked no seasonal pattern yet, with a wider "
                         "range. If you know the pattern of a month, type its index below.")
        if held:
            notes.append("Weeks with a holiday are left out of the trend: " + ", ".join(sorted(held)[:6]) + (" and more" if len(held) > 6 else "") + ".")
        gap = (start - model.last).days // 7 - 1
        if gap > 0:
            notes.append(f"The history ends the week of {model.last.isoformat()}; the {gap} week{'s' if gap != 1 else ''} since then "
                         f"{'are' if gap != 1 else 'is'} projected too.")
        return {"channel": channel, "site": site or "", "start": start.isoformat(), "end": end.isoformat(), "months": month_rows, "weeks": weeks_out,
                "total": {"expected": sum(m["expected"] for m in month_rows), "low": sum(m["low"] for m in month_rows), "high": sum(m["high"] for m in month_rows)},
                "notes": notes, "unreached_weeks": unreached, "growth_rate": yoy,
                "model": {"kind": model.kind, "weeks": model.weeks, "last": model.last.isoformat()}}

    def uses_erlang(self, key: str) -> bool:
        return self.measure_of(key) in ("sl", "volume")

    def step(self, key: str) -> int:
        return int(self.step_of(key) or 30)

    # ---------------------------------------------------------------- the data held
    def coverage(self, key: str, channel: str) -> Dict[str, Any]:
        days = self.store.volume_days(key, channel)
        if not days:
            return {"days": 0, "first": None, "last": None, "weeks": []}
        weeks = sorted({(date.fromisoformat(d) - timedelta(days=(date.fromisoformat(d).weekday() + 1) % 7)).isoformat() for d in days})
        return {"days": len(days), "first": days[0], "last": days[-1], "weeks": weeks}

    def save_actuals(self, key: str, parsed: ParsedVolumes, user_id: Optional[int], cells: bool = False) -> Dict[str, Dict[str, int]]:
        """Keep checked rows. A day in the rows replaces that day as a whole, unless ``cells``: rows moved from another time zone replace only their own intervals."""
        if parsed.problems:
            raise ValueError("The table has problems; nothing was saved.")
        save = self.store.upsert_volume_cells if cells else self.store.replace_volume_rows
        return {channel: save(key, channel, rows, user_id) for channel, rows in parsed.rows.items()}

    def as_hourly(self, key: str, parsed: ParsedVolumes) -> ParsedVolumes:
        """Phase BM: checked rows with the days that are hourly history (volume only on the hour) shared over the program's intervals, and a note
        saying how many. Rows with problems, and days that are not hourly, come back as they are."""
        step = self.step(key)
        if parsed.problems or step >= 60:
            return parsed
        out = ParsedVolumes(rows={}, problems=[], summary=dict(parsed.summary), notes=list(parsed.notes))
        for channel, rows in parsed.rows.items():
            fixed, days = self._spread(rows, step)
            out.rows[channel] = fixed
            if days:
                out.summary[channel] = {**out.summary.get(channel, {}), "rows": len(fixed)}
                out.notes.append(f"{channel}: {days} day{'s' if days != 1 else ''} had volume only on the hour, so the site reads "
                                 f"{'them' if days != 1 else 'it'} as hourly and shares each hour evenly over its {step}-minute intervals.")
        return out

    def _spread(self, rows: Sequence[Tuple[str, int, float, Optional[float]]], step: int) -> Tuple[List[Tuple[str, int, float, Optional[float]]], int]:
        """(rows with each hourly day spread, how many days were)."""
        slots = 1440 // step
        by_day: Dict[str, List[Tuple[str, int, float, Optional[float]]]] = {}
        for row in rows:
            by_day.setdefault(str(row[0]), []).append(row)
        out: List[Tuple[str, int, float, Optional[float]]] = []
        changed = 0
        for day in sorted(by_day):
            line = [0.0] * slots
            aht: Dict[int, Optional[float]] = {}
            for _, minute, offered, seconds in by_day[day]:
                line[min(slots - 1, int(minute) // step)] += offered
                aht[int(minute) // 60] = seconds if seconds is not None else aht.get(int(minute) // 60)
            if not G.looks_hourly(line, step):
                out += by_day[day]
                continue
            changed += 1
            had = {int(minute) // 60 for _, minute, _, _ in by_day[day]}
            out += [(day, i * step, float(v), aht.get(i * step // 60)) for i, v in enumerate(G.spread_hour(line, step)) if i * step // 60 in had]
        return out, changed

    def hourly_days(self, key: str, channel: str) -> List[str]:
        """The days held for the channel that look like hourly history."""
        step, slots = self.step(key), self._slots(key)
        days = self.store.volume_days(key, channel)
        if step >= 60 or not days:
            return []
        lines: Dict[str, List[float]] = {}
        for r in self.store.volume_rows(key, channel, days[0], days[-1]):
            lines.setdefault(r["day"], [0.0] * slots)[min(slots - 1, r["minute"] // step)] += r["offered"]
        return sorted(d for d, line in lines.items() if G.looks_hourly(line, step))

    def spread_hourly(self, key: str, channel: str, user_id: Optional[int]) -> int:
        """Share each hour of the held days that look hourly over its intervals (their totals unchanged); how many days were changed."""
        days = self.hourly_days(key, channel)
        if not days:
            return 0
        want = set(days)
        rows = [(r["day"], r["minute"], r["offered"], r["aht"]) for r in self.store.volume_rows(key, channel, days[0], days[-1]) if r["day"] in want]
        fixed, changed = self._spread(rows, self.step(key))
        self.store.replace_volume_rows(key, channel, fixed, user_id)
        return changed

    def convert_actuals(self, key: str, parsed: ParsedVolumes, from_zone: Any) -> ParsedVolumes:
        """Checked rows read in ``from_zone`` as rows in the program's zone. Everything is converted or nothing is: a time the clocks cannot place refuses the lot, in words."""
        to_zone = self.zone(key)
        Z.check_zone(from_zone, "The zone the file is in")
        if parsed.problems or from_zone == to_zone:
            return parsed
        out = ParsedVolumes(notes=list(parsed.notes))
        for channel, rows in parsed.rows.items():
            said: List[str] = []
            moved, problems = Z.convert_rows(rows, from_zone, to_zone, self.step(key), said)
            out.notes += [f"{channel}: {n}" for n in said]
            out.problems += [f"{channel}: {p}" for p in problems]
            if not problems:
                out.rows[channel] = moved
                days = sorted({r[0] for r in moved})
                out.summary[channel] = {"rows": len(moved), "days": len(days), "first": days[0], "last": days[-1]}
        if out.problems:
            out.rows, out.summary = {}, {}
        else:
            out.notes.append(f"Read in {Z.NAMES[from_zone].split(' (')[0]} time and kept in {Z.NAMES[to_zone].split(' (')[0]} time, the program's; "
                             "an evening there can be the next morning here, so the first and last days hold only part of a day until the next upload fills them.")
        return out

    def _slots(self, key: str) -> int:
        return 1440 // self.step(key)

    def history(self, key: str, channel: str, before: date, weeks: int) -> Dict[date, List[float]]:
        """Volume per interval for each day with any in the ``weeks`` weeks before ``before``, and the older weeks that may step in for one left out."""
        step, slots = self.step(key), self._slots(key)
        rows = self.store.volume_rows(key, channel, (before - timedelta(weeks=weeks + F.EXTRA_LOOKBACK)).isoformat(),
                                      (before - timedelta(days=1)).isoformat())
        days: Dict[date, List[float]] = {}
        for r in rows:
            grid = days.setdefault(date.fromisoformat(r["day"]), [0.0] * slots)
            grid[min(slots - 1, r["minute"] // step)] += r["offered"]
        return days

    def _aht(self, key: str, channel: str, used: Sequence[date]) -> float:
        """The handle time of the weeks used, weighted by volume; the channel's usual when those weeks carry none."""
        weighted = volume = 0.0
        for start in used:
            for r in self.store.volume_rows(key, channel, start.isoformat(), (start + timedelta(days=6)).isoformat()):
                if r["aht"] and r["offered"] > 0:
                    weighted += r["aht"] * r["offered"]
                    volume += r["offered"]
        return round(weighted / volume, 1) if volume else FALLBACK_AHT[channel]

    # ---------------------------------------------------------------- what is known about the weeks ahead
    def drivers(self, key: str) -> Dict[str, Any]:
        """Events, AI periods, growth rates, last year's totals and the weeks left out, for a program (empty until something is entered)."""
        return D.clean_document(self.store.volume_drivers(key))

    def _keep(self, key: str, doc: Dict[str, Any], user_id: Optional[int]) -> Dict[str, Any]:
        self.store.set_volume_drivers(key, doc, user_id)
        return doc

    def add_driver(self, key: str, which: str, row: Dict[str, Any], user_id: Optional[int]) -> Dict[str, Any]:
        return self._keep(key, D.add_row(self.drivers(key), which, row), user_id)

    def remove_driver(self, key: str, which: str, ident: str, user_id: Optional[int]) -> Dict[str, Any]:
        return self._keep(key, D.remove_row(self.drivers(key), which, ident), user_id)

    def set_growth(self, key: str, yoy: Any, method: Any, user_id: Optional[int]) -> Dict[str, Any]:
        return self._keep(key, D.with_growth(self.drivers(key), yoy, method), user_id)

    def set_last_year(self, key: str, week_start: date, values: Any, user_id: Optional[int]) -> Dict[str, Any]:
        """Last year's totals for the same week as ``week_start`` (52 weeks earlier, so the same weekdays)."""
        _check_week(week_start)
        return self._keep(key, D.with_last_year(self.drivers(key), (week_start - timedelta(days=364)).isoformat(), values), user_id)

    def set_skip_weeks(self, key: str, weeks: Any, user_id: Optional[int]) -> Dict[str, Any]:
        return self._keep(key, D.with_skip_weeks(self.drivers(key), weeks), user_id)

    # ---------------------------------------------------------------- the forecast
    def _needs(self, key: str, channel: str, calls: List[List[int]], aht: float, s: Dict[str, Any], dates: Sequence[date] = (),
               events: Sequence[Dict[str, Any]] = ()):
        step_s = self.step(key) * 60
        hours = self.open_hours(key)[channel]
        needs: List[List[float]] = []
        service: List[List[Optional[float]]] = []
        for d, day in enumerate(calls):
            n_row, s_row = [], []
            for c in day:
                if channel == "Phone":
                    n = erlang.agents_needed(c, aht, step_s, s["sl_target"] / 100.0, s["sl_seconds"], s["occupancy"] / 100.0) if c else 0
                    sl = round(erlang.service_level(n, c, aht, step_s, s["sl_seconds"]) * 100, 1) if c else None
                elif channel == "Chat":
                    n = erlang.chat_agents_needed(c, aht, step_s, s["sl_target"] / 100.0, s["sl_seconds"], s["concurrency"],
                                                  s["occupancy"] / 100.0) if c else 0
                    sl = round(erlang.service_level(n, c, aht / s["concurrency"], step_s, s["sl_seconds"]) * 100, 1) if c else None
                else:
                    n = round(erlang.workload_agents(c, aht, step_s, s["occupancy"] / 100.0), 2) if c else 0
                    sl = None
                n_row.append(n)
                s_row.append(sl)
            open_ranges = H.ranges(hours, d)  # Phase BL: nobody outside the hours, at least the minimum cover inside them
            free = H.free_from(hours, d)  # an unset day that only holds yesterday's overnight spill keeps the rest of its day
            special = D.event_hours(events, channel, dates[d]) if d < len(dates) else None
            if special is not None:  # a holiday or event on this date sets the hours for the day: closed, or only inside its window
                open_ranges = [] if special["hours"] == "closed" else H.ranges({"days": {str(d): special["window"]}}, d)
                free = None
            if channel == "Email" and open_ranges is not None and free is None:
                # email waits up to 24 hours, so the day's work is spread evenly over the open intervals and none is lost to the closed ones
                step = self.step(key)
                open_at = [i for i in range(len(day)) if any(i * step < hi and (i + 1) * step > lo for lo, hi in open_ranges)]
                each = round(erlang.workload_agents(sum(day) / len(open_at), aht, step_s, s["occupancy"] / 100.0), 2) if open_at and sum(day) else 0
                n_row = [each if i in open_at else 0 for i in range(len(day))]
                open_ranges = None
            if open_ranges is not None:
                kept = H.apply(n_row, open_ranges, self.step(key), 0 if channel == "Email" else hours["min_cover"], free)
                for i, (was, now) in enumerate(zip(n_row, kept)):
                    if now != was:
                        c = day[i]
                        if channel == "Phone":
                            s_row[i] = round(erlang.service_level(now, c, aht, step_s, s["sl_seconds"]) * 100, 1) if (c and now) else None
                        elif channel == "Chat":
                            s_row[i] = round(erlang.service_level(now, c, aht / s["concurrency"], step_s, s["sl_seconds"]) * 100, 1) if (c and now) else None
                n_row = kept
            needs.append(n_row)
            service.append(s_row)
        return needs, (None if channel == "Email" else service)

    @staticmethod
    def _weeks_wanted(s: Dict[str, Any], weeks: Any) -> int:
        try:
            wanted = int(s["forecast_weeks"] if weeks is None else weeks)
        except (TypeError, ValueError):
            raise ValueError("Weeks of history is 3 to 26.") from None
        if not 3 <= wanted <= 26:
            raise ValueError("Weeks of history is 3 to 26.")
        return wanted

    @staticmethod
    def _dates(week_start: date) -> List[date]:
        """The seven dates of the week in the input sheet's order (Sunday first)."""
        out: List[Optional[date]] = [None] * 7
        for k in range(7):
            d = week_start + timedelta(days=k)
            out[site_day(d.weekday())] = d
        return out  # type: ignore[return-value]

    def _read(self, key: str, channel: str, week_start: date, wanted: int, skip: Sequence[str], out: Optional[Dict[str, Any]] = None,
              reasons: Optional[Dict[str, str]] = None):
        """The history, the weeks chosen from it, their shape and their weekly totals. ValueError in words when the history cannot carry a shape; the
        weeks chosen are put into ``out`` first, so they are shown even then."""
        step = self.step(key)
        hist = self.history(key, channel, week_start, wanted)
        if not hist:
            raise ValueError(f"There is no {channel} history in the weeks before this week. Add actual volumes first.")
        choice = F.choose_weeks(hist, step, week_start, weeks=wanted, exclude_weeks=skip, exclude_reasons=reasons)
        if out is not None:
            out["weeks"] = {"wanted": wanted, "used": [d.isoformat() for d in choice.used], "skipped": [list(x) for x in choice.skipped], "short": choice.short}
        profile = F.build_profile(hist, step, choice)
        points = [(-((week_start - start).days // 7), int(round(sum(sum(hist[start + timedelta(days=o)]) for o in range(7)
                                                                  if start + timedelta(days=o) in hist)))) for start in choice.used]
        return hist, choice, profile, points

    @staticmethod
    def _history_base(channel: str, points: Sequence[Tuple[int, int]], doc: Dict[str, Any], notes: List[str],
                      series: Optional[Sequence[Tuple[date, float]]] = None, week_start: Optional[date] = None):
        """(method, value, low, high) for the week from the history alone: the equal-weight combination of the methods on the clean weekly ``series``
        (Phase CD, R3, evidence/phase_cd/RULES.md), the measured trend when no series is given or the combination cannot run, or the typed
        year-over-year rate when the planner chose it. The range is the trend's spread, carried to the value."""
        found = F.suggest_total(points)
        method, value, low, high = "trend", (found[0] if found else None), (found[1] if found else None), (found[2] if found else None)
        combined = M.predict("combined", series, week_start) if series and week_start else None
        if combined is not None:
            method, value = "combined", int(round(combined))
            if found and found[0] > 0:
                low, high = int(round(value * found[1] / found[0])), int(round(value * found[2] / found[0]))
        if doc["growth"]["method"] == "growth":
            yoy = doc["growth"]["yoy"].get(channel)
            if yoy is None:
                notes.append(f"The year-over-year rate is chosen but none is typed for {channel}, so its measured trend is used.")
            else:
                method, value = "growth", int(round(D.growth_level(points, yoy)))
                if found and found[0] > 0:                               # the history's own spread, carried to the grown level
                    low, high = int(round(value * found[1] / found[0])), int(round(value * found[2] / found[0]))
                else:                                                    # a flat-zero trend has no spread to carry
                    low = high = None
        return method, value, low, high

    def _moved_in(self, key: str, channel: str, week_start: date, dates: Sequence[date], doc: Dict[str, Any], skip: Sequence[str],
                  shapes: Sequence[float], notes: List[str]) -> List[float]:
        """Contacts per day that AI takes off other channels and that arrive on ``channel``: the share of what each source loses, from the source's own
        history-based forecast. A destination day with no hours of its own takes none."""
        moved = [0.0] * 7
        for src in CHANNELS:
            rows = [r for r in doc["ai"] if r["channel"] == src and r["move_to"] == channel and src != channel]
            if not rows:
                continue
            ss = self.settings(key)[src]
            try:
                _, _, prof, pts = self._read(key, src, week_start, int(ss["forecast_weeks"]), skip)
            except ValueError:
                notes.append(f"{src} has no usable history, so nothing is counted as moving from {src} to {channel}.")
                continue
            _, base, _, _ = self._history_base(src, pts, doc, notes)
            if not base:
                continue
            events = D.day_factors(doc["events"], [], src, dates)
            before_ai = [base * prof.day_shares[py_day(d)] * events[d] for d in range(7)]
            got = D.ai_moves(rows, src, dates, before_ai).get(channel)
            if got:
                moved = [a + b for a, b in zip(moved, got)]
        for d in range(7):
            if moved[d] > 0 and shapes[d] <= 0:
                notes.append(f"{channel} has no hours on {DAY_NAMES[d]}, so contacts moved from another channel for that day are not counted.")
                moved[d] = 0.0
        return moved

    def _suggest(self, key: str, channel: str, week_start: date, profile: F.Profile, points: Sequence[Tuple[int, int]], doc: Dict[str, Any],
                 skip: Sequence[str], kind: str, dates: Sequence[date], notes: List[str], series: Optional[Sequence[Tuple[date, float]]] = None):
        """(suggestion, last_year, why not): the week's calls from the history (or last year), then every event and AI period in turn, then what AI moves
        in from other channels."""
        yoy = doc["growth"]["yoy"].get(channel)
        ly_week = (week_start - timedelta(days=364)).isoformat()
        raw = doc["last_year"].get(ly_week, {}).get(channel)
        last_year = None if raw is None else {"week": ly_week, "total": raw, "grown": D.last_year_total(raw, yoy), "yoy": yoy}
        method, value, low, high = self._history_base(channel, points, doc, notes, series, week_start)
        if kind == "last_year":
            if last_year is None:
                return None, last_year, (f"There is no last-year figure for {channel}: type last year's total for the week starting {ly_week}, "
                                         f"or start from the history.")
            method, value, low, high = "last_year", last_year["grown"], None, None
        if value is None:
            return None, last_year, "There are not enough clean weeks for a suggestion; type the week's calls."
        shares = [profile.day_shares[py_day(d)] for d in range(7)]
        wf = D.waterfall(value, shares, dates, channel, doc["events"], doc["ai"])
        moved = self._moved_in(key, channel, week_start, dates, doc, skip, [sum(profile.shares[py_day(d)]) for d in range(7)], notes)
        move_total = int(round(sum(moved)))
        steps = list(wf["steps"])
        if move_total:
            steps.append({"kind": "move", "id": None, "name": "Moved in from other channels", "change": None, "days": [d for d in range(7) if moved[d] > 0],
                          "delta": move_total, "total": wf["total"] + move_total})
        ratio = wf["total"] / value if value else 1.0
        sug = {"base": value, "method": method, "final": wf["total"] + move_total, "value": wf["total"] + move_total, "steps": steps,
               "low": None if low is None else int(round(low * ratio)) + move_total, "high": None if high is None else int(round(high * ratio)) + move_total}
        return sug, last_year, ""

    def _clean_series(self, key: str, channel: str, week_start: date, left_out: Sequence[str], reasons: Dict[str, str]):
        """(the clean weekly totals before ``week_start``, a year and twelve weeks back, unusual weeks left out; the unusual weeks), or None with none."""
        step = self.step(key)
        hist = self.history(key, channel, week_start, M.YEAR.days // 7 + 12)
        if not hist:
            return None
        try:
            choice = F.choose_weeks(hist, step, week_start, weeks=M.YEAR.days // 7 + 12, exclude_weeks=left_out, exclude_reasons=reasons)
        except ValueError:
            return None
        series = sorted((start, float(sum(sum(hist[start + timedelta(days=o)]) for o in range(7) if start + timedelta(days=o) in hist)))
                        for start in choice.used)
        if not series:
            return None
        odd = M.unusual(series)
        return [w for w in series if w[0] not in odd], odd

    def _accuracy(self, key: str, channel: str, week_start: date, left_out: Sequence[str], reasons: Dict[str, str]) -> Optional[Dict[str, Any]]:
        """Phase BM: how each way of working out the week's contacts did on this program's own last weeks (``forecast_methods.backtest``), what each
        says for this week, and the weeks left out of the test as unusual. Information only: the suggestion is not changed by it
        (evidence/phase_bm/methods.md). None when there is no clean week to test."""
        found = self._clean_series(key, channel, week_start, left_out, reasons)
        if found is None:
            return None
        clean, odd = found
        out = M.backtest(clean, week_start)
        for name in M.METHODS:
            value = M.predict(name, clean, week_start)
            row = out["methods"].setdefault(name, {"wape": None, "bias": None, "tested": 0})
            row.update(value=None if value is None else int(round(value)), words=M.WORDS[name])
        out["unusual"] = {d.isoformat(): why for d, why in sorted(odd.items())}
        out["clean_weeks"] = len(clean)
        return out

    def forecast(self, key: str, channel: str, week_start: date, total: Any = None, day_totals: Optional[Dict[int, Any]] = None,
                 weeks: Any = None, skip_weeks: Optional[Sequence[str]] = None, base: str = "history") -> Dict[str, Any]:
        """The week starting ``week_start`` for one channel: calls per day (Sun to Sat) and interval, from the typed total (else the saved forecast, else the
        suggestion), and for service-level programs the people needed and the service level they give.

        ``weeks`` is how many clean whole weeks every weekday is read from (the channel's setting, six unless changed); ``skip_weeks`` are week starts the
        planner leaves out (the stored ones unless given). ``base`` is where the suggestion starts: the "history" (its trend, or the year-over-year rate when
        chosen) or "last_year". Events and AI periods change the suggestion step by step; with a typed total they only shape its days. A saved forecast
        is returned as it was saved."""
        if channel not in CHANNELS:
            raise ValueError("The channel is Phone, Chat or Email.")
        _check_week(week_start)
        if base not in ("history", "last_year"):
            raise ValueError("Start from the history or from last year.")
        s = self.settings(key)[channel]
        wanted = self._weeks_wanted(s, weeks)
        typed = None if total in (None, "") else _whole(total, "The week's calls")
        typed_days = {int(d): _whole(v, "A day's calls") for d, v in (day_totals or {}).items() if v not in (None, "")}
        step, slots = self.step(key), self._slots(key)
        out: Dict[str, Any] = {"channel": channel, "week_start": week_start.isoformat(), "step": step, "days": list(DAY_NAMES), "calls": [],
                               "needs": None, "service": None, "total": None, "source": None, "needs_total": False, "suggestion": None, "aht": None, "profile": None,
                               "weeks": None, "last_year": None, "last_year_week": (week_start - timedelta(days=364)).isoformat(), "notes": [],
                               "day_factors": [1.0] * 7, "base": base, "error": "", "accuracy": None}
        try:
            doc = self.drivers(key)
        except ValueError:
            out["error"] = "The events and AI periods saved for this program could not be read. Ask for them to be cleared and enter them again."
            return out
        skip = [str(x) for x in (doc["skip_weeks"] if skip_weeks is None else skip_weeks)]
        out["skip_weeks"] = sorted(skip)
        dates = self._dates(week_start)
        saved = self.store.volume_forecast(key, channel, week_start.isoformat())
        grid = saved.get("grid") if saved else None
        grid_ok = bool(grid) and len(grid) == 7 and all(len(r) == slots for r in grid)
        if saved and grid and not grid_ok:
            out["notes"].append("The forecast saved for this week was made at a different interval, so it is rebuilt from its saved week total.")
        use_saved = typed is None and not typed_days and grid_ok
        problem, profile, choice, points = "", None, None, []
        try:
            held = D.holiday_weeks(doc["events"], channel, week_start)  # Phase BL: a week with a holiday is not an ordinary week
            reasons = {w: "a holiday: " + ", ".join(names) for w, names in held.items()}
            _, choice, profile, points = self._read(key, channel, week_start, wanted, sorted(set(skip) | set(held)), out, reasons)
            left = [(w, r) for w, r in choice.skipped if w in held and w not in skip]
            if left:
                out["notes"].append("Left out of the weekday pattern because of a holiday: " + "; ".join(f"week of {w} ({', '.join(held[w])})" for w, _ in left[:5])
                                    + (f" and {len(left) - 5} more" if len(left) > 5 else "") + ".")
        except ValueError as exc:
            problem = str(exc)
        sug, why_not = None, problem
        if profile is not None:
            clean = self._clean_series(key, channel, week_start, sorted(set(skip) | set(held)), reasons)  # Phase CD, R3
            sug, out["last_year"], why_not = self._suggest(key, channel, week_start, profile, points, doc, skip, base, dates, out["notes"],
                                                           clean[0] if clean else None)
            if sug:
                out["suggestion"] = {**sug, "weeks": [(d.isoformat(), t) for d, (_, t) in zip(choice.used, points)]}
            acc = self._accuracy(key, channel, week_start, sorted(set(skip) | set(held)), reasons)
            if acc is not None:
                acc["used"] = sug["method"] if sug else None
                if sug and sug["method"] in ("trend", "combined") and sug["method"] in acc["methods"]:  # the suggestion's own row agrees with it
                    acc["methods"][sug["method"]]["value"] = sug["base"]
                out["accuracy"] = acc
        if use_saved:
            basis = saved.get("basis") or {}
            calls, total_used, source = [list(map(int, r)) for r in grid], int(saved["total"]), "saved"
            out["weeks"] = basis.get("weeks") or out["weeks"]
            out["profile"] = basis.get("profile")
            out["day_factors"] = basis.get("day_factors") or out["day_factors"]
            aht = float(s["aht"]) if s["aht"] else float(basis.get("aht") or FALLBACK_AHT[channel])
        else:
            if profile is None:
                out["error"] = problem
                return out
            factors = D.day_factors(doc["events"], doc["ai"], channel, dates)
            shape = [profile.day_shares[py_day(d)] * factors[d] for d in range(7)]
            if typed is not None:
                total_used, source, weights = typed, "typed", shape
                out["day_factors"] = factors
            elif saved:
                total_used, source, weights = int(saved["total"]), "saved", [profile.day_shares[py_day(d)] for d in range(7)]
                typed_days = typed_days or {int(d): v for d, v in saved["days"].items()}
            else:                                                  # the total is the planner's: the suggestion is only shown, never taken
                out["needs_total"] = True
                out["profile"] = self._profile_note(profile)
                if why_not and sug is None and profile is not None and base == "last_year":
                    out["notes"].append(why_not)
                return out
            if sum(weights) <= 0:
                weights = [profile.day_shares[py_day(d)] for d in range(7)]
            shaped = replace(profile, day_shares={py_day(d): weights[d] for d in range(7)})
            week = F.forecast_week(total_used, shaped, {py_day(d): v for d, v in typed_days.items()})
            calls = [list(week[py_day(d)]) for d in range(7)]
            aht = float(s["aht"]) if s["aht"] else self._aht(key, channel, choice.used)
            out["profile"] = self._profile_note(profile)
        out.update(calls=calls, total=total_used, source=source, aht=aht, day_totals={d: sum(calls[d]) for d in range(7)})
        if self.uses_erlang(key):
            out["needs"], out["service"] = self._needs(key, channel, calls, aht, s, dates, doc["events"])
            if channel == "Email":
                for d in range(7):
                    if sum(calls[d]) > 0 and not any(out["needs"][d]):
                        out["notes"].append(f"{DAY_NAMES[d]}: {sum(calls[d]):,} emails arrive on a day the channel is closed, so nobody is planned for "
                                            "them. Open that day on the Settings tab, or move the volume.")
        return out

    def view_in(self, key: str, f: Dict[str, Any], week_start: date, zone: Any, site: Optional[str] = None) -> Dict[str, Any]:
        """The forecast ``f`` with its grids read in ``zone`` (a copy; ``f`` itself is untouched). The program's own zone, or a forecast with no grid,
        comes back as it is. Phase BM: the hours past the week's edge come from the neighbouring weeks' saved forecasts (``site``'s share of them when
        ``f`` is a site's); where a neighbour has none saved, this week's own pattern stands in for it. ``edge`` says which: "saved", "pattern" or
        "mixed"."""
        Z.check_zone(zone, "The zone to show")
        own = self.zone(key)
        if zone == own or not f.get("calls"):
            return f
        step = f["step"]
        beside: List[Optional[Dict[str, Any]]] = []
        for weeks in (-1, 1):
            other = week_start + timedelta(weeks=weeks)
            found = None
            saved = self.store.volume_forecast(key, f["channel"], other.isoformat())
            if saved and saved.get("grid"):
                try:
                    got = self.for_site(key, self.forecast(key, f["channel"], other), site)
                    if got.get("source") == "saved" and got.get("calls") and len(got["calls"][0]) == len(f["calls"][0]):
                        found = got
                except ValueError:
                    found = None
            beside.append(found)
        before, after = beside

        def part(name: str, combine: str) -> List[List[Any]]:
            return Z.stitch(before[name] if before and before.get(name) else None, f[name], after[name] if after and after.get(name) else None,
                            week_start, own, zone, step, combine)

        out = dict(f)
        out["calls"] = part("calls", "sum")
        if f.get("needs"):
            out["needs"] = part("needs", "max")
        if f.get("service"):
            out["service"] = part("service", "first")
        out["day_totals"] = {d: sum(out["calls"][d]) for d in range(7)}
        out["show_zone"] = zone
        out["edge"] = "saved" if before and after else ("pattern" if not before and not after else "mixed")
        return out

    # ---------------------------------------------------------------- Phase BM: the same numbers every 30 or every 60 minutes
    def every_choices(self, key: str) -> List[int]:
        """The intervals the program's numbers can be looked at: its own, then 30 and 60 minutes where they are coarser and a whole number of it."""
        step = self.step(key)
        return [step] + [v for v in (30, 60) if v > step and v % step == 0]

    @staticmethod
    def _every_ok(step: int, every: Any) -> int:
        if every == step or (every in (30, 60) and every > step and every % step == 0):
            return int(every)
        raise ValueError("The intervals can be shown every 30 or 60 minutes, and not finer than the program's own.")

    def view_every(self, f: Dict[str, Any], every: Any) -> Dict[str, Any]:
        """The forecast ``f`` with its grids at ``every`` minutes (a copy; ``f`` itself when that is its own interval): contacts added up, people needed
        the larger of the intervals inside (the hour has to cover its busier half), the service level weighted by the contacts."""
        step = f["step"]
        every = self._every_ok(step, every)
        if every == step or not f.get("calls"):
            return f
        out = dict(f)
        out["calls"] = G.regrid(f["calls"], step, every, "sum")
        if f.get("needs"):
            out["needs"] = G.regrid(f["needs"], step, every, "max")
        if f.get("service"):
            out["service"] = G.regrid(f["service"], step, every, "mean", weights=f["calls"])
        out["step"], out["shown_every"] = every, every
        return out

    def report_every(self, r: Dict[str, Any], every: Any) -> Dict[str, Any]:
        """The week's report ``r`` at ``every`` minutes: offered and forecast added up, offered over forecast and its band worked out again."""
        step = r["step"]
        every = self._every_ok(step, every)
        if every == step:
            return r
        out = dict(r)
        out["actual"] = G.regrid(r["actual"], step, every, "sum")
        if r.get("forecast"):
            s = r["settings"]
            out["forecast"] = G.regrid(r["forecast"], step, every, "sum")
            out["otf"] = [[F.otf(a, c) for a, c in zip(out["actual"][d], out["forecast"][d])] for d in range(7)]
            out["band"] = [[F.band(v, s["band_low"], s["band_high"]) for v in row] for row in out["otf"]]
        out["step"], out["shown_every"] = every, every
        return out

    def _profile_note(self, p: F.Profile) -> Dict[str, Any]:
        return {"weeks_used": {DAY_NAMES[site_day(w)]: n for w, n in p.weeks_used.items()}, "used": list(p.used),
                "skipped": [list(x) for x in p.skipped], "closed": [DAY_NAMES[site_day(w)] for w in p.closed], "short": p.short}

    def save_forecast(self, key: str, channel: str, week_start: date, total: Any, day_totals: Dict[int, Any], user_id: Optional[int],
                      weeks: Any = None, skip_weeks: Optional[Sequence[str]] = None) -> None:
        """Keep the forecast as it is now: the week's total, the typed days, and the calls per day and interval with the weeks, handle time and drivers
        behind them, so later changes to the history, events or settings do not move it. Refused without history to spread the total over."""
        if channel not in CHANNELS:
            raise ValueError("The channel is Phone, Chat or Email.")
        _check_week(week_start)
        n = _whole(total, "The week's calls")
        days = {str(int(d)): _whole(v, "A day's calls") for d, v in (day_totals or {}).items() if v not in (None, "")}
        if sum(days.values()) > n:
            raise ValueError("The days add up to more than the week's calls.")
        f = self.forecast(key, channel, week_start, total=n, day_totals={int(d): v for d, v in days.items()}, weeks=weeks, skip_weeks=skip_weeks)
        if f["error"]:
            raise ValueError(f["error"])
        basis = {"weeks": f["weeks"], "profile": f["profile"], "aht": f["aht"], "day_factors": f["day_factors"], "step": f["step"],
                 "from": f["suggestion"]["method"] if f["suggestion"] else ""}
        self.store.set_volume_forecast(key, channel, week_start.isoformat(), n, days, user_id, grid=f["calls"], basis=basis)

    # ---------------------------------------------------------------- grids to copy
    def grid(self, values: Sequence[Sequence[Any]], step: int, empty: str = "") -> List[List[Any]]:
        """The input sheet's layout: a header (Interval, Sun ... Sat) and a row per interval of the day; a number per cell, ready to paste."""
        rows: List[List[Any]] = [["Interval", *DAY_NAMES]]
        slots = 1440 // step
        for i in range(slots):
            minute = i * step
            row: List[Any] = [f"{minute // 60:02d}:{minute % 60:02d}"]
            for d in range(7):
                value = values[d][i] if d < len(values) and i < len(values[d]) else None
                row.append(empty if value is None else value)
            rows.append(row)
        return rows

    def requirement_workbook(self, key: str, week_start: date, forecasts: Dict[str, Dict[str, Any]], site: Optional[str] = None) -> bytes:
        """``FT Wise {n} Min`` (the channels added up: people needed on the floor) and a ``{Channel} {n} Min`` tab each, in the input sheet's layout."""
        if not self.uses_erlang(key):
            raise ValueError("This program is counted by interval compliance, so there is no Erlang requirement to write.")
        step = self.step(key)
        if site:   # Phase BL: this site's share of the contacts, and the people that share needs
            forecasts = {ch: self.for_site(key, f, site) for ch, f in forecasts.items() if f}
        where = f" For the site {site}." if site else ""
        chosen = {ch: f for ch, f in forecasts.items() if ch in CHANNELS and f and f.get("needs")}
        if not chosen:
            raise ValueError("Save a forecast for at least one channel first: the requirement tabs are written from saved forecasts.")
        slots = 1440 // step
        wb = Workbook()
        wb.remove(wb.active)
        total = [[round(sum(f["needs"][d][i] for f in chosen.values()), 2) for i in range(slots)] for d in range(7)]

        def tab(name: str, note: str, values: List[List[float]]) -> None:
            ws = wb.create_sheet(name)
            _title(ws, name, note)
            _head(ws, 4, ["Interval", *DAY_NAMES])
            ws.column_dimensions["A"].width = 11
            for i in range(slots):
                minute = i * step
                ws.cell(5 + i, 1, f"{minute // 60:02d}:{minute % 60:02d}")
                for d in range(7):
                    ws.cell(5 + i, 2 + d, values[d][i])
            ws.freeze_panes = "B5"

        tab(f"FT Wise {step} Min", f"People needed on the floor per interval for the week of {week_start.isoformat()}, from the forecast with "
            "Erlang; the schedule engine adds the program's shrinkage itself." + where, total)
        for ch in sorted(chosen):
            tab(f"{ch} {step} Min", f"{ch}: people needed on the floor per interval, from {chosen[ch]['total']:,} forecast contacts." + where, chosen[ch]["needs"])
        out = io.BytesIO()
        wb.save(out)
        return out.getvalue()

    # ---------------------------------------------------------------- how did we do
    def _actual(self, key: str, channel: str, week_start: date, zone: Optional[str] = None) -> Tuple[List[List[int]], List[List[Optional[float]]], List[date]]:
        step, slots = self.step(key), self._slots(key)
        dates: List[Optional[date]] = [None] * 7
        for k in range(7):
            d = week_start + timedelta(days=k)
            dates[site_day(d.weekday())] = d
        if zone is None:
            rows = self.store.volume_rows(key, channel, week_start.isoformat(), (week_start + timedelta(days=6)).isoformat())
        else:  # Phase BM: the week as read in another zone, from the real days either side of it
            held = self.store.volume_rows(key, channel, (week_start - timedelta(days=1)).isoformat(), (week_start + timedelta(days=7)).isoformat())
            moved, problems = Z.convert_rows([(r["day"], r["minute"], r["offered"], r["aht"]) for r in held], self.zone(key), zone, step)
            if problems:
                raise ValueError(problems[0])
            inside = {d.isoformat() for d in dates if d is not None}
            rows = [{"day": d, "minute": m, "offered": v, "aht": a} for d, m, v, a in moved if d in inside]
        offered = [[0.0] * slots for _ in range(7)]
        aht_sum = [[0.0] * slots for _ in range(7)]
        aht_vol = [[0.0] * slots for _ in range(7)]
        index = {d.isoformat(): i for i, d in enumerate(dates)}
        for r in rows:
            i, slot = index[r["day"]], min(slots - 1, r["minute"] // step)
            offered[i][slot] += r["offered"]
            if r["aht"] and r["offered"] > 0:
                aht_sum[i][slot] += r["aht"] * r["offered"]
                aht_vol[i][slot] += r["offered"]
        aht = [[(aht_sum[d][i] / aht_vol[d][i]) if aht_vol[d][i] > 0 else None for i in range(slots)] for d in range(7)]
        return [[int(round(v)) for v in day] for day in offered], aht, dates  # type: ignore[return-value]

    def _otf_week(self, key: str, channel: str, week_start: date) -> Optional[Dict[str, Any]]:
        """The forecast saved for the week, as it was saved (its own grid); one saved before grids were kept is rebuilt from today's history."""
        saved = self.store.volume_forecast(key, channel, week_start.isoformat())
        if not saved:
            return None
        grid = saved.get("grid")
        if grid and len(grid) == 7 and all(len(r) == self._slots(key) for r in grid):
            return {"calls": [list(map(int, r)) for r in grid], "total": int(saved["total"])}
        f = self.forecast(key, channel, week_start)
        return None if f["error"] else f

    def report(self, key: str, channel: str, week_start: date, on: Optional[date] = None, zone: Any = None) -> Dict[str, Any]:
        """How the week starting ``week_start`` went for one channel: offered over forecast, the trend, and for the day ``on`` the staffing lines.
        ``zone`` (Phase BM): read the week in that zone instead of the program's: the offered from the real neighbouring days, the forecast from the
        neighbouring weeks' saved ones. The staffing lines follow the schedule, which is in the program's zone, so they are left out then."""
        if channel not in CHANNELS:
            raise ValueError("The channel is Phone, Chat or Email.")
        _check_week(week_start)
        s = self.settings(key)[channel]
        step = self.step(key)
        other = zone if zone is not None and Z.check_zone(zone, "The zone to show") != self.zone(key) else None
        actual, actual_aht, dates = self._actual(key, channel, week_start, other)
        actual_total = sum(sum(d) for d in actual)
        out: Dict[str, Any] = {"channel": channel, "week_start": week_start.isoformat(), "step": step, "days": list(DAY_NAMES),
                               "dates": [d.isoformat() for d in dates], "actual": actual, "actual_total": actual_total, "forecast": None,
                               "forecast_total": None, "otf": None, "band": None, "day_otf": None, "week_otf": None, "note": "",
                               "trend": [], "staffing": None, "uses_erlang": self.uses_erlang(key), "settings": s}
        if not actual_total:
            out["note"] = "No actual volume has been uploaded for this week."
        fc = self._otf_week(key, channel, week_start)
        if other is not None:
            out["show_zone"] = other
            on = None
            if fc is not None:
                beside = [self._otf_week(key, channel, week_start + timedelta(weeks=w)) for w in (-1, 1)]
                calls = Z.stitch(beside[0]["calls"] if beside[0] else None, fc["calls"], beside[1]["calls"] if beside[1] else None,
                                 week_start, self.zone(key), other, step, "sum")
                fc = {**fc, "calls": calls, "total": sum(map(sum, calls))}
        if fc is None and not out["note"]:
            out["note"] = "No forecast was saved for this week, so there is no offered-over-forecast figure. Save one on the Forecast tab."
        if fc is not None and actual_total:
            calls = fc["calls"]
            out.update(forecast=calls, forecast_total=fc["total"])
            out["otf"] = [[F.otf(actual[d][i], calls[d][i]) for i in range(len(calls[d]))] for d in range(7)]
            out["band"] = [[F.band(v, s["band_low"], s["band_high"]) for v in row] for row in out["otf"]]
            out["day_otf"] = [F.otf_total(actual[d], calls[d]) for d in range(7)]
            out["week_otf"] = F.otf_total([v for d in actual for v in d], [v for d in calls for v in d])
        for k in range(TREND_WEEKS - 1, -1, -1):
            wk = week_start - timedelta(weeks=k)
            ff = fc if k == 0 else self._otf_week(key, channel, wk)
            if ff is None:
                continue
            act = actual if k == 0 else self._actual(key, channel, wk)[0]
            a_tot = sum(sum(d) for d in act)
            if a_tot:
                out["trend"].append({"week": wk.isoformat(), "forecast": ff["total"], "actual": a_tot,
                                     "otf": F.otf_total([v for d in act for v in d], [v for d in ff["calls"] for v in d])})
        if on is not None:
            out["staffing"] = self._staffing(key, channel, on, actual, actual_aht, dates, s)
        return out

    def _staffing(self, key: str, channel: str, on: date, actual, actual_aht, dates, s) -> Dict[str, Any]:
        step, slots = self.step(key), self._slots(key)
        got = self.staffing(key, on)
        base: Dict[str, Any] = {"date": on.isoformat(), "required": None, "planned": None, "floor": None, "at_actual": None,
                                "modelled_sl": None, "note": ""}
        if got is None:
            base["note"] = "There is no schedule in use for that day, so the system's requirement and who was on the floor are not shown."
            return base
        d = next((i for i, x in enumerate(dates) if x == on), None)
        required = [(got.get(i * step) or (None, None, None))[0] for i in range(slots)]
        planned = [(got.get(i * step) or (None, None, None))[1] for i in range(slots)]
        floor = [(got.get(i * step) or (None, None, None))[2] for i in range(slots)]
        base.update(required=required, planned=planned, floor=floor)
        if self.uses_erlang(key) and d is not None:
            step_s = step * 60
            fallback = float(s["aht"]) if s["aht"] else FALLBACK_AHT[channel]
            at, sl = [], []
            for i in range(slots):
                calls = actual[d][i]
                aht = actual_aht[d][i] or fallback
                if channel == "Phone":
                    n = erlang.agents_needed(calls, aht, step_s, s["sl_target"] / 100.0, s["sl_seconds"], s["occupancy"] / 100.0) if calls else 0
                    eff = aht
                elif channel == "Chat":
                    n = erlang.chat_agents_needed(calls, aht, step_s, s["sl_target"] / 100.0, s["sl_seconds"], s["concurrency"],
                                                  s["occupancy"] / 100.0) if calls else 0
                    eff = aht / s["concurrency"]
                else:
                    n = round(erlang.workload_agents(calls, aht, step_s, s["occupancy"] / 100.0), 2) if calls else 0
                    eff = None
                at.append(n)
                if channel != "Email" and calls and floor[i] is not None:
                    sl.append(round(erlang.service_level(max(0, int(round(floor[i]))), calls, eff, step_s, s["sl_seconds"]) * 100, 1))
                else:
                    sl.append(None)
            base["at_actual"] = at
            base["modelled_sl"] = None if channel == "Email" else sl
            base["note"] = ("Needed at actual calls and the service level are modelled with Erlang from the calls and handle time that came and the "
                            "people on the floor; they are not the ACD's own figures.")
        return base
