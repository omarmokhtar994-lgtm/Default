# © 2026 Omar Mokhtar. All rights reserved.
"""Phase CD: four forecast candidates measured against a known truth (rules: evidence/phase_cd/RULES.md, written and committed before this file).

R1 smoothed interval shape (P today, S3, S5); R2 pattern window (6, 12, 24 weeks); R3 weekly total (trend today, C the equal-weight mean of the
methods); R4 updating the rest of the day from the morning (none today, U). Made-up histories, Poisson counts around known expectations.
Run from the repository root:  PYTHONPATH=. python evidence/phase_cd/accuracy.py FIRST_SEED   (seeds FIRST_SEED to FIRST_SEED + 4)"""
import math
import random
import statistics
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase_br"))
from accuracy import DAY_MIX, poisson  # noqa: E402  (Phase BR's day mix and Poisson draws)

from webapp import forecast as F  # noqa: E402
from webapp import forecast_methods as M  # noqa: E402

TARGET = date(2026, 6, 7)        # a Sunday
LEVELS = (1500, 7000, 35000, 200000)


def shape(weekday, slots=48, grow=1.0, step_open=False, spike=False):
    """Shares of the day per interval (open 08:00 to 24:00, peaks at 11:00 and 19:00). ``step_open`` opens at the full rate; ``spike`` puts 13:00 to
    13:30 60% above its neighbours."""
    per_hour = slots // 24
    raw = []
    for s in range(slots):
        h = s / per_hour + 0.5 / per_hour
        if h < 8:
            raw.append(0.0)
            continue
        v = 0.08 + math.exp(-((h - 11.0) ** 2) / 4.0) + (0.8 if weekday < 5 else 1.1) * grow * math.exp(-((h - 19.0) ** 2) / 5.0)
        if step_open:
            v += 0.5
        if spike and 13.0 <= h < 13.5:
            v *= 1.6
        raw.append(v)
    total = sum(raw)
    return [v / total for v in raw]


def make_history(rng, weeks, expect):
    """``expect(k, weekday)`` -> expected counts per interval for week k (k = weeks is the target week). Days of counts before TARGET, and the truth."""
    days = {}
    for k in range(weeks):
        start = TARGET - timedelta(weeks=weeks - k)
        for off in range(7):
            day = start + timedelta(days=off)
            days[day] = [float(poisson(rng, lam)) for lam in expect(k, day.weekday())]
    return days, {w: expect(weeks, w) for w in range(7)}


def smooth(shares, weights):
    """Each open interval (share above zero) as the weighted mean of itself and its open neighbours; closed ones stay zero; renormalised."""
    half = len(weights) // 2
    out = []
    for i, v in enumerate(shares):
        if v <= 0:
            out.append(0.0)
            continue
        num = den = 0.0
        for j, wt in enumerate(weights):
            k = i + j - half
            if 0 <= k < len(shares) and shares[k] > 0:
                num += wt * shares[k]
                den += wt
        out.append(num / den)
    return F._normalise(out)


def wape_week(forecast, truth):
    diff = sum(abs(f - t) for w in range(7) for f, t in zip(forecast[w], truth[w]))
    return 100.0 * diff / sum(sum(truth[w]) for w in range(7))


def shape_score(days, truth, step, weeks, variant="P"):
    choice = F.choose_weeks(days, step, TARGET, weeks)
    prof = F.build_profile(days, step, choice)
    if variant != "P":
        weights = (1, 2, 1) if variant == "S3" else (1, 2, 3, 2, 1)
        prof = F.Profile(step=step, shares={w: smooth(prof.shares[w], weights) for w in range(7)}, day_shares=prof.day_shares,
                         weeks_used=prof.weeks_used)
    total = int(round(sum(sum(v) for v in truth.values())))
    return wape_week(F.forecast_week(total, prof), truth)


# ------------------------------------------------------------------ R1
R1_CASES = [(f"{lv:,}", dict(level=lv)) for lv in LEVELS] + [("drift 7,000", dict(level=7000, drift=True)),
            ("step and spike", dict(level=7000, step_open=True, spike=True)), ("15-minute", dict(level=7000, slots=96))]


def r1(seed, name, level, drift=False, step_open=False, spike=False, slots=48):
    rng = random.Random(seed * 1009 + level + len(name))

    def expect(k, w):
        grow = 1.02 ** k if drift else 1.0
        return [level * DAY_MIX[w] * v for v in shape(w, slots, grow, step_open, spike)]
    days, truth = make_history(rng, 6, expect)
    return {v: shape_score(days, truth, 1440 // slots, 6, v) for v in ("P", "S3", "S5")}


# ------------------------------------------------------------------ R2
R2_CASES = [("7,000", dict(level=7000)), ("35,000", dict(level=35000)), ("drift 7,000", dict(level=7000, drift=True)),
            ("level shift", dict(level=7000, level_shift=True)), ("shape shift", dict(level=7000, shape_shift=True))]


def r2(seed, name, level, drift=False, level_shift=False, shape_shift=False):
    rng = random.Random(seed * 2003 + level + len(name))
    weeks = 30

    def expect(k, w):
        grow = 1.02 ** (k - weeks) if drift else (1.4 if shape_shift and k >= weeks - 4 else 1.0)
        lv = level * (1.3 if level_shift and k >= weeks - 3 else 1.0)
        return [lv * DAY_MIX[w] * v for v in shape(w, 48, grow)]
    days, truth = make_history(rng, weeks, expect)
    return {n: shape_score(days, truth, 30, n) for n in (6, 12, 24)}


# ------------------------------------------------------------------ R3
R3_CASES = ("flat", "growth", "seasonal", "level shift", "noisy")


def series(seed, kind):
    rng = random.Random(seed * 3001 + len(kind))
    first = TARGET - timedelta(weeks=60)
    out = []
    for k in range(60):
        base = {"flat": 7000, "growth": 5000 * 1.01 ** k, "seasonal": 7000 * (1 + 0.2 * math.sin(2 * math.pi * k / 52)),
                "level shift": 7000 if k < 45 else 9100, "noisy": 7000}[kind]
        noise = 0.15 if kind == "noisy" else 0.06
        out.append((first + timedelta(weeks=k), max(0.0, rng.gauss(base, base * noise))))
    return out


def r3(seed, kind, horizon):
    s = series(seed, kind)
    errs = {"trend": [], "C": [], "actual": []}
    for when, actual in s[-12:]:
        past = [(d, t) for d, t in s if d <= when - timedelta(weeks=horizon)]
        got = {n: M.predict(n, past, when) for n in ("trend", "recent", "last_week", "seasonal")}
        if got["trend"] is None:
            continue
        ok = [v for v in got.values() if v is not None]
        errs["trend"].append(abs(got["trend"] - actual))
        errs["C"].append(abs(statistics.mean(ok) - actual))
        errs["actual"].append(actual)
    base = sum(errs["actual"])
    return {k: 100.0 * sum(errs[k]) / base for k in ("trend", "C")}


# ------------------------------------------------------------------ R4
TIMES = (600, 720, 840)


def r4(seed, level, surprise):
    rng = random.Random(seed * 4007 + level + (1 if surprise else 0))
    out = {t: {"none": [0.0, 0.0], "U": [0.0, 0.0]} for t in TIMES}
    for _ in range(40):
        w = rng.randrange(7)
        forecast = [level * DAY_MIX[w] * v for v in shape(w)]
        factor = max(0.3, rng.gauss(1.0, 0.15)) if surprise else 1.0
        truth = [f * factor for f in forecast]
        actual = [poisson(rng, lam) for lam in truth]
        for t in TIMES:
            cut = t // 30
            a, f = sum(actual[:cut]), sum(forecast[:cut])
            weight = a / (a + 200.0)
            mult = 1 + weight * (a / f - 1) if f > 0 else 1.0
            rest_truth = truth[cut:]
            for name, rest in (("none", forecast[cut:]), ("U", [x * mult for x in forecast[cut:]])):
                out[t][name][0] += sum(abs(x - y) for x, y in zip(rest, rest_truth))
                out[t][name][1] += sum(rest_truth)
    return {t: {k: 100.0 * v[0] / v[1] for k, v in d.items()} for t, d in out.items()}


def main(first):
    seeds = range(first, first + 5)
    mean = statistics.mean
    print(f"Seeds {first} to {first + 4}; each figure is the mean over the five seeds.\n")

    print("R1, interval shape: WAPE % (given the true week total)")
    print(f"{'history':>16} {'P (today)':>10} {'S3':>8} {'S5':>8}")
    rows = {}
    for name, kw in R1_CASES:
        runs = [r1(s, name, **kw) for s in seeds]
        rows[name] = {k: mean(r[k] for r in runs) for k in ("P", "S3", "S5")}
        print(f"{name:>16} {rows[name]['P']:>10.2f} {rows[name]['S3']:>8.2f} {rows[name]['S5']:>8.2f}")
    for c in ("S3", "S5"):
        lower = sum(1 for r in rows.values() if r[c] < r["P"])
        worst = max(r[c] - r["P"] for r in rows.values())
        print(f"  {c}: lower than P on {lower} of {len(rows)}; largest excess {worst:+.2f}; mean {mean(r[c] for r in rows.values()):.3f}"
              f" (P {mean(r['P'] for r in rows.values()):.3f})")

    print("\nR2, pattern window: WAPE % (given the true week total)")
    print(f"{'history':>16} {'6 weeks':>8} {'12':>8} {'24':>8}")
    rows2 = {}
    for name, kw in R2_CASES:
        runs = [r2(s, name, **kw) for s in seeds]
        rows2[name] = {k: mean(r[k] for r in runs) for k in (6, 12, 24)}
        print(f"{name:>16} {rows2[name][6]:>8.2f} {rows2[name][12]:>8.2f} {rows2[name][24]:>8.2f}")
    for c in (12, 24):
        lower = sum(1 for r in rows2.values() if r[c] < r[6])
        guard = max(rows2[n][c] - rows2[n][6] for n in ("drift 7,000", "shape shift"))
        print(f"  {c} weeks: lower than 6 on {lower} of 5; on drift and shape shift at most {guard:+.2f}; mean {mean(r[c] for r in rows2.values()):.3f}"
              f" (6 weeks {mean(r[6] for r in rows2.values()):.3f})")

    print("\nR3, weekly total: WAPE % over the last 12 weeks")
    for h in (1, 2, 4):
        print(f"  {h} week{'s' if h > 1 else ''} ahead")
        lower, worst = 0, -99.0
        for kind in R3_CASES:
            runs = [r3(s, kind, h) for s in seeds]
            tr, c = mean(r["trend"] for r in runs), mean(r["C"] for r in runs)
            lower += c < tr
            worst = max(worst, c - tr)
            print(f"{kind:>16} trend {tr:6.2f}   C {c:6.2f}")
        print(f"  C lower than trend on {lower} of 5; largest excess {worst:+.2f}")

    print("\nR4, the rest of the day: WAPE % after the time")
    for surprise in (True, False):
        for lv in LEVELS:
            runs = [r4(s, lv, surprise) for s in seeds]
            cells = "  ".join(f"{t // 60:02d}:00 none {mean(r[t]['none'] for r in runs):6.2f} U {mean(r[t]['U'] for r in runs):6.2f}" for t in TIMES)
            print(f"{('surprise ' if surprise else 'control ') + f'{lv:,}':>18}  {cells}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
