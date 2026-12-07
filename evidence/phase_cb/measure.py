# © 2026 Omar Mokhtar. All rights reserved.
"""Phase CB: Rescue the day on a page that starts at the operating day's start, before (only the page's own shifts move) and after (the breaks
still ahead of shifts that began before the start move too). Made-up week (the test workbook, breaks planned automatically), Wednesday 14 Oct 2026,
k people off sick, nothing started yet. Counted by the solver's own figures: intervals at the target and with 10 minutes to spare.
Run from the repository root with the web venv:  PYTHONPATH=. python evidence/phase_cb/measure.py"""
import io
import tempfile
from datetime import date
from pathlib import Path

from webapp import rescue as R
from webapp.programs import ProgramBook
from webapp.tests.test_ready import make_ready
from webapp.tests.test_runs import REPO, make_app, sign_in, token, wait
from webapp.window_tools import rebase

ON = date(2026, 10, 14)


def setup():
    d = Path(tempfile.mkdtemp())
    app, store, *_ = make_app(VALIDATOR_ROOT=str(REPO))
    store.add_user("omar", "Omar", "Owner-pass-123", is_admin=True, must_change=False)
    pb = ProgramBook(store)
    key = pb.add_lob(pb.add_program("SAKS"), "NMG Tier 2")
    c = sign_in(app, "omar", "Owner-pass-123")
    c.post("/runs", data={"csrf_token": token(c), "kind": "ready", "mode": "QUICK", "program": key, "week_start": "2026-10-11",
                          "workbook": (io.BytesIO(make_ready(d / "r.xlsx").read_bytes()), "w.xlsx")}, content_type="multipart/form-data")
    rid = store.list_runs()[0]["id"]
    wait(store, rid, statuses=("DONE", "REJECTED", "FAILED"))
    first = app.extensions["schedules"].versions(rid)[-1]["id"]
    c.post(f"/schedules/{first}/auto-breaks", data={"csrf_token": token(c), "use": "1"})
    return app, store, key


def main():
    print("| sick | day starts | at target now | before: at target / 10 min spare | after: at target / 10 min spare | breaks that may move before / after |")
    print("|---|---|---|---|---|---|")
    for k in (6, 9, 12):
        app, store, key = setup()
        days = app.extensions["days"]
        own = [l["name"] for l in days.page(key, ON)["view"]["lanes"] if any(s["offset"] == 0 for s in l["segments"])]
        for name in own[:k]:
            days.set_status(key, ON, name, "Sick", 1)
        for start in (0, 600, 720):
            page = days._window(key, ON, start) if start else days.page(key, ON)
            view = rebase(page["view"], start, page["views"]) if start else page["view"]
            t = page["target"]["target"]
            old = R.solve(view, page["inputs"], t, None, 3)
            new = R.solve(view, page["inputs"], t, None, 3, earlier=True)
            print(f"| {k} | {start // 60:02d}:00 | {old['before_at']} | {old['after_at']} / {old['after_safe']} | {new['after_at']} / {new['after_safe']} | {old['moving']} / {new['moving']} |")


if __name__ == "__main__":
    main()
