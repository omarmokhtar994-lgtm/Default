# © 2026 Omar Mokhtar. All rights reserved.
"""Phase CB (owner, 2026-12-07: "Check on rescue button and how it operates because it's not functioning well"; it proposes nothing, on SAKS Tier 1
today, whose operating day starts at 12:00). Root cause: on a page that starts at the operating day's start, everyone whose shift began before it
(offset -1 in the window) was left out of Rescue the day, so none of their remaining breaks could move; with a 12:00 start that is the whole morning.
The same day counted from midnight found the moves. Now the breaks still ahead of those people move too (never one before the window's start or before
now), each move carries its own shift's date, and a person with two shifts in the window keeps them apart. Made-up people."""
import unittest
from datetime import date

from webapp.tests.test_overtime_side import _Overtime
from webapp.tests.test_runs import token

ON = date(2026, 10, 14)
START = 600  # the page's day starts at 10:00


class _Breaks(_Overtime):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        rid = cls.store.list_runs()[0]["id"]
        first = cls.app.extensions["schedules"].versions(rid)[-1]["id"]
        cls.client.post(f"/schedules/{first}/auto-breaks", data={"csrf_token": token(cls.client), "use": "1"})
        own = [l["name"] for l in cls.days.page(cls.key, ON)["view"]["lanes"] if any(s["offset"] == 0 for s in l["segments"])]
        for name in own[:9]:  # a short day: nine of 26 off sick
            cls.days.set_status(cls.key, ON, name, "Sick", 1)
        window = cls.days._window(cls.key, ON, START)
        cls.early = {l["name"] for l in window["view"]["lanes"] for s in l["segments"]
                     if s["offset"] == -1 and s["start"] < START < s["end"] and s.get("date") == ON}


class TheWindow(_Breaks):
    def test_the_window_finds_what_the_midnight_day_finds(self):
        day = self.days.rescue_plan(self.key, ON, None)
        window = self.days.rescue_plan(self.key, ON, None, start=START)
        self.assertGreater(day["after"]["now"], day["before"]["now"])            # the day counted from midnight rescues one
        self.assertTrue(window["moves"], window["said"])
        self.assertGreater(window["after"]["now"], window["before"]["now"])

    def test_people_already_on_shift_at_the_start_have_their_later_breaks_moved(self):
        window = self.days.rescue_plan(self.key, ON, None, start=START)
        theirs = [m for m in window["moves"] if m["name"] in self.early]
        self.assertTrue(theirs, f"no move for anyone on shift before 10:00 ({sorted(self.early)})")
        for m in theirs:
            self.assertEqual(m["date"], ON)
            self.assertGreaterEqual(m["from"], START)                            # never a break before the window's start
            self.assertGreaterEqual(m["to"], START)

    def test_nothing_that_has_started_moves(self):
        now = START + 180
        window = self.days.rescue_plan(self.key, ON, now, start=START)
        for m in window["moves"]:
            self.assertGreater(m["from"], now, m)
            self.assertGreater(m["to"], now, m)

    def test_each_move_carries_its_own_shifts_date(self):
        window = self.days.rescue_plan(self.key, ON, None, start=START)
        page = self.days._window(self.key, ON, START)
        dates = {(l["name"], s.get("date"), b["idx"]) for l in page["view"]["lanes"] for s in l["segments"] for b in s["breaks"]}
        for m in window["moves"]:
            self.assertIn((m["name"], m["date"], m["idx"]), dates, m)
            self.assertEqual(m["day_to"], m["to"] - 1440 * (m["date"] - ON).days)

    def test_applying_it_keeps_the_moves_on_the_right_shifts(self):
        window = self.days.rescue_plan(self.key, ON, None, start=START)
        moves = [(m["name"], m["idx"], m["day_to"], m["date"]) for m in window["moves"]]
        self.assertEqual(self.days.apply_rescue(self.key, ON, moves, 1, now=None, start=START), len(moves))
        page = self.days._window(self.key, ON, START)
        at = {(l["name"], s.get("date"), b["idx"]): b["start"] for l in page["view"]["lanes"] for s in l["segments"] for b in s["breaks"]}
        for m in window["moves"]:
            self.assertEqual(at[(m["name"], m["date"], m["idx"])], m["to"], m)
        self.assertGreater(page["target"]["now"], window["before"]["now"])
        self.days.undo_last(self.key, ON, 1)                                     # one step for Undo: the day is as it was for the other tests
        self.assertEqual(self.days._window(self.key, ON, START)["target"]["now"], window["before"]["now"])


if __name__ == "__main__":
    unittest.main()
