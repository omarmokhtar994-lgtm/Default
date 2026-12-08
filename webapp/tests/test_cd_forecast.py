# © 2026 Omar Mokhtar. All rights reserved.
"""Phase CD (owner, 2026-12-08: "develop the forecast search well and start working on that"): the two changes that met their pre-registered rules
(evidence/phase_cd/RULES.md). R3: the suggested weekly total is the equal-weight mean of the methods that can run (trend, recent weeks, last week, and
the same week last year when a year exists). R1b: a weekday whose mean contacts per open interval per chosen week is under 100 has its interval shape
smoothed with weights 1, 2, 1 over open intervals; busier weekdays keep the pooled shape. Made-up volumes."""
import statistics
import unittest
from datetime import date, timedelta

from webapp import forecast as F
from webapp import forecast_methods as M
from webapp.tests.test_bi_volumes_routes import TODAY, _Volumes

W = date(2026, 6, 7)


def weekly(values, last=W):
    return [(last - timedelta(weeks=len(values) - i), float(v)) for i, v in enumerate(values)]


class TheCombination(unittest.TestCase):
    def test_combined_is_the_mean_of_the_methods_that_can_run(self):
        s = weekly([100, 120, 110, 130, 125, 140])
        parts = [M.predict(n, s, W) for n in ("trend", "recent", "last_week", "seasonal")]
        self.assertIsNone(parts[3])                                      # no year of history: seasonal cannot run
        self.assertAlmostEqual(M.predict("combined", s, W), statistics.mean(parts[:3]))

    def test_with_a_year_the_same_week_last_year_takes_part(self):
        s = weekly([1000 + 10 * i for i in range(60)])
        parts = [M.predict(n, s, W) for n in ("trend", "recent", "last_week", "seasonal")]
        self.assertTrue(all(p is not None for p in parts))
        self.assertAlmostEqual(M.predict("combined", s, W), statistics.mean(parts))

    def test_too_little_history_gives_none(self):
        self.assertIsNone(M.predict("combined", weekly([100, 110]), W))

    def test_blend_and_combined_do_not_include_each_other(self):
        s = weekly([100, 120, 110, 130, 125, 140])
        others = [M.predict(n, s, W) for n in ("trend", "recent", "last_week")]
        self.assertAlmostEqual(M.predict("blend", s, W), statistics.median(others))


def flat_days(level_per_interval, slots=48, weeks=6, start=W):
    """Six weeks of a two-step day: open 08:00 to 24:00, the second half twice the first."""
    days = {}
    for k in range(weeks):
        for o in range(7):
            day = start - timedelta(weeks=weeks - k) + timedelta(days=o)
            days[day] = [0.0] * 16 + [float(level_per_interval)] * 16 + [float(2 * level_per_interval)] * 16
    return days


class TheShape(unittest.TestCase):
    def profile(self, level):
        days = flat_days(level)
        return F.build_profile(days, 30, F.choose_weeks(days, 30, W, 6))

    def test_a_busy_weekday_keeps_the_pooled_shape(self):
        shares = self.profile(150).shares[2]                             # 150 and 300 contacts an interval: busy
        self.assertAlmostEqual(shares[31], 1 / 48)
        self.assertAlmostEqual(shares[32], 2 / 48)

    def test_a_quiet_weekday_is_smoothed_over_open_intervals_only(self):
        shares = self.profile(20).shares[2]                              # 20 and 40: quiet
        self.assertEqual(shares[:16], [0.0] * 16)                        # closed stays closed
        raw = [0.0] * 16 + [1.0] * 16 + [2.0] * 16
        expect = []
        for i, v in enumerate(raw):
            if v == 0:
                expect.append(0.0)
                continue
            near = [(w, raw[j]) for w, j in ((1, i - 1), (2, i), (1, i + 1)) if 0 <= j < 48 and raw[j] > 0]
            expect.append(sum(w * x for w, x in near) / sum(w for w, _ in near))
        total = sum(expect)
        for got, want in zip(shares, [e / total for e in expect]):
            self.assertAlmostEqual(got, want, places=12)
        self.assertLess(shares[31], shares[32])                         # the step is softened, not removed


class TheSuggestion(_Volumes):
    def setUp(self):
        self.history(self.alpha, weeks=10)

    def test_the_suggestion_is_the_combination_and_says_so(self):
        week = TODAY - timedelta(days=(TODAY.weekday() + 1) % 7)
        f = self.vb.forecast(self.alpha, "Phone", week)
        self.assertEqual(f["suggestion"]["method"], "combined")
        acc = f["accuracy"]
        self.assertEqual(acc["methods"]["combined"]["value"], f["suggestion"]["base"])
        page = self.page("plan_a", tab="forecast").get_data(as_text=True)
        self.assertIn("The average of the methods", page)


if __name__ == "__main__":
    unittest.main()
