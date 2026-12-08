# © 2026 Omar Mokhtar. All rights reserved.
"""Phase CC (owner, 2026-12-08: "Something to track HC changes WoW and to be captured also"): headcount week over week from the schedules in use,
who joined and who left (by name), people on leave all week kept apart from leavers, a reason captured for every join and leave, and a measured
monthly attrition rate. Made-up people."""
import unittest
from datetime import date, timedelta

from webapp import headcount as H

W1 = date(2026, 11, 1)


def person(name, cells, language="English", tl="Team Lead 001"):
    return {"name": name, "language": language, "tl": tl, "days": cells}


WORK = ["08:00 - 17:00"] * 5 + ["OFF", "OFF"]
LEAVE = ["Leave"] * 5 + ["OFF", "OFF"]
OFF = ["OFF"] * 7


def week(*people):
    return {"associates": list(people)}


class TheCounting(unittest.TestCase):
    def test_a_roster_says_who_works_who_is_on_leave_and_who_is_off(self):
        got = H.roster(week(person("Associate 01", WORK), person("Associate 02", LEAVE, "Arabic", "Team Lead 002"), person("Associate 03", OFF)))
        self.assertEqual(got, {"Associate 01": {"language": "English", "tl": "Team Lead 001", "state": "working"},
                               "Associate 02": {"language": "Arabic", "tl": "Team Lead 002", "state": "leave"},
                               "Associate 03": {"language": "English", "tl": "Team Lead 001", "state": "off"}})

    def test_compare_names_who_joined_and_who_left(self):
        a = H.roster(week(person("Associate 01", WORK), person("Associate 02", WORK)))
        b = H.roster(week(person("Associate 02", WORK), person("Associate 04", WORK), person("Associate 03", WORK)))
        self.assertEqual(H.compare(a, b), {"joined": ["Associate 03", "Associate 04"], "left": ["Associate 01"]})

    def weeks(self):
        return [(W1, week(person("Associate 01", WORK), person("Associate 02", WORK), person("Associate 03", WORK), person("Associate 04", WORK))),
                (W1 + timedelta(weeks=1), week(person("Associate 01", WORK), person("Associate 02", LEAVE), person("Associate 03", WORK))),
                (W1 + timedelta(weeks=2), None),                                   # no schedule that week
                (W1 + timedelta(weeks=3), week(person("Associate 01", WORK), person("Associate 02", WORK), person("Associate 05", WORK))),
                (W1 + timedelta(weeks=4), week(person("Associate 01", WORK), person("Associate 02", WORK), person("Associate 05", WORK),
                                               person("Associate 04", WORK, "Arabic")))]   # Associate 04 comes back

    def test_rows_week_by_week(self):
        rows = H.rows(self.weeks())
        self.assertEqual([(r["hc"], r["working"], r["on_leave"], r["joined"], r["left"], r["net"]) for r in rows if not r["missing"]],
                         [(4, 4, 0, [], [], None), (3, 2, 1, [], ["Associate 04"], -1), (3, 3, 0, ["Associate 05"], ["Associate 03"], 0),
                          (4, 4, 0, ["Associate 04"], [], 1)])
        self.assertEqual([r["attrition"] for r in rows if not r["missing"]], [None, 25.0, round(100 / 3, 1), 0.0])

    def test_a_week_with_no_schedule_is_said_and_the_next_compares_with_the_last_one_that_had_one(self):
        rows = H.rows(self.weeks())
        self.assertTrue(rows[2]["missing"])
        self.assertNotIn("hc", rows[2])
        self.assertEqual(rows[3]["compared_with"], W1 + timedelta(weeks=1))
        self.assertEqual(rows[1]["compared_with"], W1)
        self.assertIsNone(rows[0]["compared_with"])

    def test_leave_all_week_is_not_leaving(self):
        rows = H.rows(self.weeks())
        self.assertNotIn("Associate 02", rows[1]["left"])
        self.assertEqual(rows[1]["on_leave"], 1)

    def test_the_breakdowns_count_by_language_and_team_lead(self):
        last = H.rows(self.weeks())[-1]
        self.assertEqual(last["by_language"], {"Arabic": 1, "English": 3})
        self.assertEqual(last["by_tl"], {"Team Lead 001": 4})

    def test_monthly_attrition_is_leavers_over_average_headcount_scaled_to_a_month(self):
        rows = H.rows(self.weeks())
        # three comparisons over four weeks (one spans the week with no schedule): 2 left, previous headcounts 4, 3, 3 (mean 10/3);
        # a month is 4.345 weeks
        self.assertAlmostEqual(H.monthly_attrition(rows), round(2 / (10 / 3) * 4.345 / 4 * 100, 1))
        self.assertIsNone(H.monthly_attrition(rows[:2]))                    # one compared week is too few

    def test_reasons_are_the_listed_ones(self):
        self.assertEqual(H.REASONS["joined"], ("New hire", "Transfer in", "Return", "Other"))
        self.assertEqual(H.REASONS["left"], ("Resigned", "Terminated", "Transfer out", "Long leave", "Other"))


if __name__ == "__main__":
    unittest.main()


import io  # noqa: E402
from openpyxl import load_workbook  # noqa: E402

from webapp.tests.test_overtime_side import _Overtime  # noqa: E402
from webapp.tests.test_ready import make_ready  # noqa: E402
from webapp.tests.test_runs import token, wait  # noqa: E402

FIRST, SECOND = date(2026, 10, 11), date(2026, 10, 18)


class _TwoWeeks(_Overtime):
    """The made-up week of 11 Oct, and the next week uploaded with two people taken off the roster."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        path = make_ready(cls.dir / "next.xlsx")
        wb = load_workbook(path)
        ws = wb["Schedule"]
        head = next(r for r in range(1, 10) if "sun" in [str(c.value or "").strip().lower() for c in ws[r]])
        col = {str(c.value or "").strip().lower(): c.column for c in ws[head] if c.value}["sf name"]
        names = [ws.cell(r, col).value for r in range(head + 1, ws.max_row + 1) if ws.cell(r, col).value]
        cls.gone = sorted(names[-2:])
        for r in range(head + 1, ws.max_row + 1):
            if ws.cell(r, col).value in cls.gone:
                for c in range(1, ws.max_column + 1):
                    ws.cell(r, c).value = None
        wb.save(path)
        cls.client.post("/runs", data={"csrf_token": token(cls.client), "kind": "ready", "mode": "QUICK", "program": cls.key,
                                       "week_start": SECOND.isoformat(), "workbook": (io.BytesIO(path.read_bytes()), "next.xlsx")},
                        content_type="multipart/form-data")
        wait(cls.store, cls.store.list_runs()[0]["id"], statuses=("DONE", "REJECTED", "FAILED"))
        cls.book = cls.app.extensions["headcount"]

    def tearDown(self):
        with self.store._db() as db:
            db.execute("delete from hc_moves")


class TheBook(_TwoWeeks):
    def test_the_weeks_come_from_the_schedules_in_use(self):
        got = self.book.weeks(self.key)
        rows = got["rows"]
        self.assertEqual([r["week"] for r in rows], [FIRST, SECOND])
        self.assertEqual(rows[1]["left"], self.gone)
        self.assertEqual(rows[1]["joined"], [])
        self.assertEqual(rows[1]["hc"], rows[0]["hc"] - 2)
        self.assertEqual(rows[1]["net"], -2)

    def test_a_reason_is_kept_for_a_leaver_and_shown_with_the_week(self):
        self.book.set_reason(self.key, SECOND, self.gone[0], "left", "Resigned", "Moved abroad", 1)
        row = self.book.weeks(self.key)["rows"][1]
        self.assertEqual(row["reasons"][("left", self.gone[0])]["reason"], "Resigned")
        self.assertEqual(row["reasons"][("left", self.gone[0])]["note"], "Moved abroad")
        self.book.set_reason(self.key, SECOND, self.gone[0], "left", "Transfer out", "", 1)   # changed, not doubled
        row = self.book.weeks(self.key)["rows"][1]
        self.assertEqual([k for k in row["reasons"]], [("left", self.gone[0])])
        self.assertEqual(row["reasons"][("left", self.gone[0])]["reason"], "Transfer out")

    def test_a_reason_for_someone_who_did_not_join_or_leave_is_refused(self):
        stayed = next(n for n in self.book.weeks(self.key)["rows"][1]["names"])
        for name, kind, reason, note, words in ((stayed, "left", "Resigned", "", "did not leave"), (self.gone[0], "left", "Bored", "", "Pick a reason"),
                                                (self.gone[0], "joined", "New hire", "", "did not join"),
                                                (self.gone[0], "left", "Resigned", "x" * 201, "200 characters")):
            with self.assertRaisesRegex(ValueError, words):
                self.book.set_reason(self.key, SECOND, name, kind, reason, note, 1)

    def test_the_team_manager_of_each_person_is_the_schedules_tl(self):
        row = self.book.weeks(self.key)["rows"][1]
        self.assertEqual(row["by_tm"], {"Team Lead 001": row["hc"]})

    def test_too_few_weeks_give_no_monthly_attrition(self):
        self.assertIsNone(self.book.weeks(self.key)["monthly"])
