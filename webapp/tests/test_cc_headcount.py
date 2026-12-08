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
        # Emp ID added the same day (owner: "tracking things accurately with emp id or names"); blank here
        self.assertEqual(got, {"Associate 01": {"emp_id": "", "language": "English", "tl": "Team Lead 001", "state": "working"},
                               "Associate 02": {"emp_id": "", "language": "Arabic", "tl": "Team Lead 002", "state": "leave"},
                               "Associate 03": {"emp_id": "", "language": "English", "tl": "Team Lead 001", "state": "off"}})

    def test_compare_names_who_joined_and_who_left(self):
        a = H.roster(week(person("Associate 01", WORK), person("Associate 02", WORK)))
        b = H.roster(week(person("Associate 02", WORK), person("Associate 04", WORK), person("Associate 03", WORK)))
        self.assertEqual(H.compare(a, b), {"joined": ["Associate 03", "Associate 04"], "left": ["Associate 01"], "renamed": []})

    def test_by_emp_id_a_new_spelling_is_a_rename_not_a_leaver_and_a_joiner(self):
        a = H.roster(week(dict(person("Associate 01", WORK), emp_id="1001"), dict(person("Associate 02", WORK), emp_id="1002")))
        b = H.roster(week(dict(person("Associate 1", WORK), emp_id="1001"), dict(person("Associate 02", WORK), emp_id="1003")))
        # 1001 renamed; Associate 02 kept the name but has a new Emp ID: a different person, so one left and one joined
        self.assertEqual(H.compare(a, b), {"joined": ["Associate 02"], "left": ["Associate 02"], "renamed": [("Associate 01", "Associate 1", "1001")]})

    def test_without_emp_ids_the_name_is_matched_ignoring_spaces_and_case(self):
        a = H.roster(week(person("Associate  01", WORK)))
        b = H.roster(week(person("associate 01", WORK)))
        self.assertEqual(H.compare(a, b), {"joined": [], "left": [], "renamed": []})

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


import html as _html  # noqa: E402

from webapp.permissions import ENDPOINTS  # noqa: E402


class ThePage(_TwoWeeks):
    def get(self, path="/headcount", **args):
        args.setdefault("program", self.key)
        return self.client.get(path, query_string=args)

    def text(self, **args):
        reply = self.get(**args)
        self.assertEqual(reply.status_code, 200)
        return _html.unescape(reply.get_data(as_text=True))

    def test_the_rights(self):
        self.assertEqual((ENDPOINTS["headcount_page"], ENDPOINTS["headcount_xlsx"], ENDPOINTS["headcount_reason"]),
                         ("schedules_view", "schedules_view", "schedules_change"))

    def test_the_page_shows_each_week_and_who_left(self):
        page = self.text()
        self.assertIn("<h1>Headcount</h1>", page)
        rows = self.book.weeks(self.key)["rows"]
        self.assertRegex(page, rf'<th scope="row">\s*Sun 18 Oct 2026\s*</th>\s*<td class="n">{rows[1]["hc"]}</td>')
        for name in self.gone:
            self.assertIn(name, page)
        self.assertIn("−2", page)                                 # net change, with a real minus sign
        self.assertIn('href="/headcount?program=', page.split('aria-label="Main"')[1].split("</nav>")[0])   # in the menu

    def test_a_reason_is_saved_from_the_page_and_shown(self):
        reply = self.client.post("/headcount/reason", data={"csrf_token": token(self.client), "program": self.key, "week": SECOND.isoformat(),
                                                            "name": self.gone[0], "kind": "left", "reason": "Resigned", "note": "Moved abroad"},
                                 follow_redirects=True)
        page = _html.unescape(reply.get_data(as_text=True))
        self.assertIn(f"Saved: {self.gone[0]} left, Resigned.", page)
        self.assertRegex(page, rf'(?s){self.gone[0]}.*?<option value="Resigned" selected>')
        self.assertIn("Moved abroad", page)

    def test_a_bad_reason_is_refused_in_words(self):
        reply = self.client.post("/headcount/reason", data={"csrf_token": token(self.client), "program": self.key, "week": SECOND.isoformat(),
                                                            "name": self.gone[0], "kind": "left", "reason": "Bored"}, follow_redirects=True)
        self.assertIn("Pick a reason", _html.unescape(reply.get_data(as_text=True)))
        self.assertEqual(self.store.list_hc_moves(self.key), [])

    def test_the_download_holds_the_table(self):
        import io as _io
        from openpyxl import load_workbook as _load
        reply = self.get("/headcount.xlsx")
        self.assertEqual(reply.status_code, 200)
        wb = _load(_io.BytesIO(reply.data))
        weekly = [tuple(r) for r in wb["Weeks"].iter_rows(values_only=True)]
        self.assertEqual(weekly[0][:7], ("Week starting", "Headcount", "Working", "On leave all week", "Joined", "Left", "Net change"))
        rows = self.book.weeks(self.key)["rows"]
        self.assertEqual(weekly[2][:7], ("2026-10-18", rows[1]["hc"], rows[1]["working"], rows[1]["on_leave"], 0, 2, -2))
        moves = [tuple(r) for r in wb["Joined and left"].iter_rows(values_only=True)]
        self.assertEqual(moves[0], ("Week starting", "Name", "Joined or left", "Reason", "Note", "Team manager"))
        self.assertEqual(sorted(m[1] for m in moves[1:]), self.gone)

    def test_a_program_the_person_lacks_is_refused(self):
        from webapp.tests.test_runs import sign_in
        self.store.add_user("plan_x", "Associate 90", "Made-up-pass-123", must_change=False)
        other = sign_in(self.app, "plan_x", "Made-up-pass-123")
        self.assertEqual(other.get("/headcount", query_string={"program": self.key}).status_code, 403)


from unittest import mock  # noqa: E402


class TheCapacityHint(_TwoWeeks):
    def capacity(self):
        reply = self.client.get("/volumes", query_string={"program": self.key, "tab": "capacity", "channel": "Phone"})
        self.assertEqual(reply.status_code, 200)
        return _html.unescape(reply.get_data(as_text=True))

    def test_the_measured_rate_is_a_hint_beside_the_box_and_never_typed_in(self):
        real = self.book.weeks(self.key)
        with mock.patch.object(self.book, "weeks", return_value={**real, "monthly": 3.2}):
            page = self.capacity()
        self.assertIn("Measured on the Headcount page: 3.2% a month", page)
        box = re_search(r'<input[^>]*name="attrition"[^>]*>', page)
        self.assertIn('value=""', box)                                   # nothing filled in for the planner

    def test_without_a_measured_rate_there_is_no_hint(self):
        self.assertNotIn("Measured on the Headcount page", self.capacity())


def re_search(pattern, text):
    import re
    found = re.search(pattern, text)
    return found.group(0) if found else ""
