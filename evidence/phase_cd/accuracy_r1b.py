# © 2026 Omar Mokhtar. All rights reserved.
"""Phase CD, R1b (RULES.md): S3 only for a weekday whose mean contacts per open interval per chosen week is below 100, else P. Fresh seeds.
Run from the repository root:  PYTHONPATH=. python evidence/phase_cd/accuracy_r1b.py FIRST_SEED"""
import random
import statistics
import sys
from pathlib import Path

import importlib.util  # noqa: E402

_SPEC = importlib.util.spec_from_file_location("cd_accuracy", Path(__file__).resolve().parent / "accuracy.py")  # Phase BR's file has the same name
A = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(A)

from webapp import forecast as F  # noqa: E402

LOW = 100


def gated(days, truth, step):
    choice = F.choose_weeks(days, step, A.TARGET, 6)
    prof = F.build_profile(days, step, choice)
    shares = {}
    for w in range(7):
        rows = [days[d] for d in days if d.weekday() == w and d - A.timedelta(days=(d.weekday() + 1) % 7) in choice.used]
        open_n = sum(1 for v in prof.shares[w] if v > 0) or 1
        mean = sum(sum(r) for r in rows) / max(1, len(rows)) / open_n
        shares[w] = A.smooth(prof.shares[w], (1, 2, 1)) if mean < LOW else prof.shares[w]
    alt = F.Profile(step=step, shares=shares, day_shares=prof.day_shares, weeks_used=prof.weeks_used)
    total = int(round(sum(sum(v) for v in truth.values())))
    return A.wape_week(F.forecast_week(total, alt), truth), A.shape_score(days, truth, step, 6, "P")


def run(seed, name, level, drift=False, step_open=False, spike=False, slots=48):
    rng = random.Random(seed * 1009 + level + len(name))

    def expect(k, w):
        grow = 1.02 ** k if drift else 1.0
        return [level * A.DAY_MIX[w] * v for v in A.shape(w, slots, grow, step_open, spike)]
    days, truth = A.make_history(rng, 6, expect)
    g, p = gated(days, truth, 1440 // slots)
    return {"G": g, "P": p}


def main(first):
    seeds = range(first, first + 5)
    print(f"Seeds {first} to {first + 4}. R1b: WAPE % (given the true week total)")
    rows = {}
    for name, kw in A.R1_CASES:
        runs = [run(s, name, **kw) for s in seeds]
        rows[name] = {k: statistics.mean(r[k] for r in runs) for k in ("P", "G")}
        print(f"{name:>16}  P {rows[name]['P']:6.2f}  G {rows[name]['G']:6.2f}")
    lower = sum(1 for r in rows.values() if r["G"] < r["P"])
    worst = max(r["G"] - r["P"] for r in rows.values())
    print(f"  G lower than P on {lower} of 7; largest excess {worst:+.2f}")


if __name__ == "__main__":
    main(int(sys.argv[1]))
