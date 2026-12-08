# © 2026 Omar Mokhtar. All rights reserved.
"""Phase BR (owner, 2026-11-18: "develop current forecast first to be perfect"): each weekday's interval shape is pooled over the chosen weeks
(its contacts summed, over the weekday's total), the candidate that met its pre-registered rule (evidence/phase_br/RULES.md, R1). Made-up volumes."""
import re
import unittest
from datetime import date, timedelta

from webapp import forecast as F
from webapp.tests.test_bi_volumes_routes import PASSWORD, _Volumes
from webapp.tests.test_runs import sign_in

STEP = 360                      # four intervals a day keeps the hand-worked numbers small
TARGET = date(2026, 6, 7)       # a Sunday
MONDAYS = ([0, 10, 10, 0], [0, 30, 10, 0], [0, 10, 20, 0])   # oldest first


def history():
    days = {}
    for k, monday in enumerate(MONDAYS):
        start = TARGET - timedelta(weeks=len(MONDAYS) - k)
        for off in range(7):
            day = start + timedelta(days=off)
            days[day] = [float(v) for v in (monday if day.weekday() == 0 else [0, 10, 10, 0])]
    return days


class ThePooledShape(unittest.TestCase):
    def setUp(self):
        days = history()
        self.profile = F.build_profile(days, STEP, F.choose_weeks(days, STEP, TARGET, weeks=3))

    def test_a_weekday_shape_is_its_contacts_summed_over_the_weeks(self):
        # Monday: 50 of 90 contacts in the second interval, 40 of 90 in the third (the median of the day shares would give 0.5 and 0.5).
        # Re-pinned 2026-12-08 (Phase CD, R1b met its pre-registered rule): a weekday this quiet (under 100 contacts per open interval per week)
        # has its pooled shape smoothed 1, 2, 1 over its open intervals, so the pooled 50/90 and 40/90 are what is smoothed.
        mon = self.profile.shares[0]
        expect = F.smooth([0.0, 50 / 90, 40 / 90, 0.0])
        self.assertAlmostEqual(mon[1], expect[1], places=12)
        self.assertAlmostEqual(mon[2], expect[2], places=12)
        self.assertEqual((mon[0], mon[3]), (0.0, 0.0))

    def test_the_day_mix_is_still_the_median_of_the_week_shares(self):
        # untouched by R1: Monday's share of each week is 20/140, 40/160 and 30/150; the median is 0.2, then renormalised with the other days
        mix = [20 / 140, 40 / 160, 30 / 150]
        others = sorted(20 / t for t in (140, 160, 150))[1]
        expected = sorted(mix)[1] / (sorted(mix)[1] + 6 * others)
        self.assertAlmostEqual(self.profile.day_shares[0], expected, places=12)


class TheHeadings(_Volumes):
    """Found in the Phase BR screen review: the Staffing tab's heading read "Volumes:" and stopped (the tab had no title in the template)."""

    def test_every_tab_has_a_heading_that_says_what_it_shows(self):
        client = sign_in(self.app, "plan_a", PASSWORD)
        for tab in ("actuals", "forecast", "staffing", "outlook", "how", "settings"):
            page = client.get("/volumes", query_string={"program": self.alpha, "tab": tab}).get_data(as_text=True)
            heading = re.search(r"<h1>(.*?)</h1>", page, re.S).group(1)
            self.assertRegex(heading, r"^Volumes: \S", tab)
        page = client.get("/volumes", query_string={"program": self.alpha, "tab": "staffing"}).get_data(as_text=True)
        self.assertIn("<h1>Volumes: people needed</h1>", page)


if __name__ == "__main__":
    unittest.main()
