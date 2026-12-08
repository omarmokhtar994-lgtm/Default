# © 2026 Omar Mokhtar. All rights reserved.
"""Phase I task 3: the website in a real browser (Playwright + Chromium).

Skips with a clear message where Playwright or Chromium is missing (the
server needs neither). Screenshots go to evidence/phase_i/screens/."""
import os
import re
import sys
import tempfile
import threading
import unittest
import urllib.parse
from unittest import mock
from pathlib import Path

from werkzeug.serving import make_server

from webapp.tests import test_au_tomorrow as _au_tomorrow

from webapp.tests.test_runs import REPO, make_app, seed_week, versioned_run

# Phase AY: pages default to the zone of the computer (the pc_tz cookie); the browser here is in Egypt, as the expected times are
os.environ["TZ"] = "Africa/Cairo"

# Phase J (owner-approved control-room redesign): screenshots of the new look.
SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_j" / "screens"
CHROMIUM = "/opt/pw-browsers/chromium"

try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:  # pragma: no cover - depends on the machine
    sync_playwright = None


@unittest.skipIf(sync_playwright is None, "Playwright is not installed here; UI tests skipped")
class InTheBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app, cls.store, cls.data, _ = make_app()
        cls.store.add_user("omar", "Omar Mokhtar", "Owner-pass-123", is_admin=True, must_change=False)
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        try:
            cls.browser = cls.pw.chromium.launch(**launch)
        except Exception as exc:  # pragma: no cover
            cls.pw.stop()
            cls.server.shutdown()
            raise unittest.SkipTest(f"Chromium could not start: {exc}")
        SCREENS.mkdir(parents=True, exist_ok=True)
        workbook = Path(tempfile.mkdtemp()) / "week42_NMG.xlsx"
        workbook.write_bytes(b"PK\x03\x04 fake workbook")
        cls.workbook = workbook

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()

    def page(self, width=1280, height=860, scheme="dark"):
        # Phase L: the site follows the device's light or dark setting until the
        # person picks one; headless Chromium reports "light", so say which.
        page = self.browser.new_page(viewport={"width": width, "height": height}, color_scheme=scheme)
        self.addCleanup(page.close)
        return page

    def sign_in(self, page, username="omar", password="Owner-pass-123"):
        page.goto(self.base + "/login")
        page.get_by_label("Username").fill(username)
        page.get_by_label("Password").fill(password)
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_url(self.base + "/")
        page.wait_for_timeout(600)  # let the page-to-page crossfade finish before any screenshot

    def test_a_page_to_page_crossfade_never_leaves_an_error(self):
        """Phase BQ: Chromium 157 skips some page-to-page crossfades and rejects the transition's promises
        (InvalidStateError, "Transition was aborted because of invalid state"); about 1 in 6 clicks left an uncaught
        error on the page. The site handles that one error: the page is fine, only the fade was skipped."""
        page = self.page(scheme="light")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        for _ in range(20):
            for href in ("/account/password", "/"):
                page.evaluate("h => { const a = document.createElement('a'); a.href = h; a.textContent = 'go';"
                              " document.body.appendChild(a); a.click(); }", href)
                page.wait_for_load_state("load")
                page.wait_for_timeout(400)
        self.assertEqual(errors, [])

    def test_login_page_renders_with_copyright(self):
        page = self.page()
        page.goto(self.base + "/login")
        expect(page.get_by_role("heading", name="Sign in")).to_be_visible()
        expect(page.locator("footer")).to_contain_text("© 2026 Omar Mokhtar. All rights reserved.")
        # re-pinned (Phase BA): the flat week of shift bars was replaced by the four-day deck of shift cards
        expect(page.locator(".deck3d")).to_be_visible()
        page.screenshot(path=str(SCREENS / "01_login.png"), full_page=True)

    def test_dashboard_upload_run_flow(self):
        page = self.page()
        self.sign_in(page)
        page.screenshot(path=str(SCREENS / "02_dashboard_empty.png"), full_page=True)
        page.locator("input[type=file]").set_input_files(str(self.workbook))
        page.get_by_label("Quick").check()
        page.get_by_role("button", name="Check and run").click()
        page.wait_for_url(self.base + "/runs/*")
        # Re-pinned in Phase J: the owner-approved redesign shows the run's stages as a ring
        # on the run page (the thin bar stays in the runs list, checked below).
        expect(page.locator(".progress .ring")).to_be_visible()
        # The page follows the run by itself, without a reload, until it ends.
        expect(page.locator(".status-word")).to_have_text("Approved", timeout=20000)
        expect(page.get_by_role("link", name="Download the schedule")).to_be_visible()
        expect(page.get_by_role("link", name="Download all results")).to_be_visible()
        page.screenshot(path=str(SCREENS / "03_run_approved.png"), full_page=True)
        page.goto(self.base + "/")
        expect(page.locator(".runs .stagebar").first).to_be_visible()
        page.screenshot(path=str(SCREENS / "04_dashboard_with_runs.png"), full_page=True)

    def test_run_page_follows_a_run_without_reloading(self):
        page = self.page()
        self.sign_in(page)
        slow = self.workbook.with_name("SLOW_week43.xlsx")
        slow.write_bytes(b"PK\x03\x04 slow")
        page.locator("input[type=file]").set_input_files(str(slow))
        page.get_by_role("button", name="Check and run").click()
        page.wait_for_url(self.base + "/runs/*")
        expect(page.locator(".status-word")).to_have_text("Running", timeout=15000)
        expect(page.locator(".ring .arc.active")).to_have_count(1)  # Phase J: ring replaces the run-page bar
        page.screenshot(path=str(SCREENS / "09_run_in_progress.png"), full_page=True)
        expect(page.locator(".status-word")).to_have_text("Approved", timeout=20000)

    def test_run_page_shows_the_week_wall(self):
        page = self.page(height=1100)
        self.sign_in(page)
        real = self.workbook.with_name("REAL_week42.xlsx")
        real.write_bytes(b"PK\x03\x04 real")
        page.locator("input[type=file]").set_input_files(str(real))
        page.get_by_role("button", name="Check and run").click()
        expect(page.locator(".status-word")).to_have_text("Approved", timeout=20000)
        expect(page.locator(".grid.after .cell")).to_have_count(126)
        expect(page.locator(".grid.before")).to_be_hidden()
        page.get_by_text("Before breaks", exact=True).click()
        expect(page.locator(".grid.before")).to_be_visible()
        page.get_by_text("After breaks (published)").click()
        expect(page.get_by_role("heading", name="Headcount suggestions")).to_be_visible()
        page.wait_for_timeout(800)  # let the wall's one-time fade-in finish before the screenshot
        page.screenshot(path=str(SCREENS / "10_run_wall_and_headcount.png"), full_page=True)
        page.goto(self.base + "/")
        expect(page.locator(".latest .grid .cell")).to_have_count(126)
        page.mouse.move(0, 0)
        page.wait_for_timeout(800)
        page.screenshot(path=str(SCREENS / "11_dashboard_latest_wall.png"), full_page=True)

    def test_light_theme_run_page(self):
        """Phase L: the light look, chosen with the switch in the header."""
        page = self.page(height=1100)
        self.sign_in(page)
        page.get_by_role("button", name="Atelier").click()  # Phase BA: the look control names the looks; Phase BN: Tide became Atelier
        expect(page.locator("html")).to_have_attribute("data-theme", "light")
        real = self.workbook.with_name("REAL_light.xlsx")
        real.write_bytes(b"PK\x03\x04 real")
        page.locator("input[type=file]").set_input_files(str(real))
        page.get_by_role("button", name="Check and run").click()
        expect(page.locator(".status-word")).to_have_text("Approved", timeout=20000)
        expect(page.locator(".grid.after .cell")).to_have_count(126)
        background = page.evaluate("getComputedStyle(document.body).backgroundColor")
        # re-pinned in Phase BA: the day look is Tide (owner, 2026-10-25), page #E8EFF6 (was #F1F2F4); re-pinned in Phase BN (owner, 2026-11-12):
        # the day look is Atelier, page #F3F4F6
        self.assertEqual(background, "rgb(243, 244, 246)")
        page.wait_for_timeout(800)
        L_SCREENS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(L_SCREENS / "light_run_page.png"), full_page=True)
        page.goto(self.base + "/")
        page.mouse.move(0, 0)
        page.wait_for_timeout(800)
        page.screenshot(path=str(L_SCREENS / "light_home.png"), full_page=True)
        page.get_by_role("button", name="Lacquer").click()  # re-pinned in Phase BN: Night watch became Lacquer
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")

    def drop(self, page, name, data=b"PK\x03\x04 dropped"):
        """Drop a file on the upload area the way a browser does (DataTransfer)."""
        handle = page.evaluate_handle(
            """([name, bytes]) => { const t = new DataTransfer();
                 t.items.add(new File([new Uint8Array(bytes)], name)); return t; }""", [name, list(data)])
        for kind in ("dragenter", "dragover", "drop"):
            page.dispatch_event("[data-drop]", kind, {"dataTransfer": handle})

    def test_drop_a_workbook_onto_the_upload_area(self):
        page = self.page()
        self.sign_in(page)
        self.drop(page, "REAL_dropped.xlsx")
        expect(page.locator("[data-drop] .chosen")).to_have_text("REAL_dropped.xlsx")
        self.assertEqual(page.evaluate("document.querySelector('input[type=file]').files[0].name"), "REAL_dropped.xlsx")
        L_SCREENS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(L_SCREENS / "home_dropped_file.png"))
        page.get_by_role("button", name="Check and run").click()
        expect(page.locator("h1")).to_have_text("REAL_dropped.xlsx")

    def test_drop_rejects_other_files(self):
        page = self.page()
        self.sign_in(page)
        self.drop(page, "REAL_first.xlsx")
        self.drop(page, "notes.pdf")
        expect(page.locator("[data-drop] .chosen")).to_contain_text("notes.pdf is not an Excel workbook")
        self.assertEqual(page.evaluate("document.querySelector('input[type=file]').files[0].name"), "REAL_first.xlsx")

    def upload_as(self, page, name, mode="Quick"):
        page.goto(self.base + "/")
        path = self.workbook.with_name(name)
        path.write_bytes(b"PK\x03\x04 fake")
        page.locator("input[type=file]").set_input_files(str(path))
        page.get_by_label(mode, exact=False).first.check()
        page.get_by_role("button", name="Check and run").click()

    def test_failed_run_says_why_and_what_to_change(self):
        page = self.page(height=1000)
        self.sign_in(page)
        self.upload_as(page, "CONFLICT_English.xlsx")
        expect(page.locator(".status-word")).to_have_text("Can't be scheduled", timeout=20000)
        expect(page.get_by_role("heading", name="What to change in the input workbook")).to_be_visible()
        page.mouse.move(0, 0)
        page.wait_for_timeout(600)
        L_SCREENS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(L_SCREENS / "failed_run_fix_list.png"), full_page=True)
        page.get_by_role("link", name="Upload the corrected workbook").click()
        expect(page.locator("#newrun")).to_be_visible()

    def test_ready_check_starts_the_real_run(self):
        page = self.page(height=900)
        self.sign_in(page)
        self.upload_as(page, "READY_Spanish.xlsx", mode="Readiness check")
        expect(page.locator(".status-word")).to_have_text("Ready to run", timeout=20000)
        expect(page.get_by_role("button", name="Resume")).to_have_count(0)
        page.mouse.move(0, 0)
        page.wait_for_timeout(600)
        page.screenshot(path=str(L_SCREENS / "ready_check_start.png"), full_page=True)
        page.get_by_label("Deep").check()
        page.get_by_role("button", name="Start the run").click()
        expect(page.locator(".byline").first).to_contain_text("Deep run")
        page.get_by_role("link", name="‹ Back").click()
        expect(page.locator(".status-word")).to_have_text("Ready to run")

    def test_advanced_options_fold(self):
        page = self.page()
        self.sign_in(page)
        expect(page.get_by_label("Language working window")).to_be_hidden()
        page.get_by_text("Advanced options").click()
        expect(page.get_by_label("Language working window")).to_be_visible()
        page.screenshot(path=str(SCREENS / "12_advanced_options.png"), full_page=True)

    def test_rejected_workbook_says_what_to_fix(self):
        page = self.page()
        self.sign_in(page)
        bad = self.workbook.with_name("bad_week.xlsx")
        bad.write_bytes(b"PK\x03\x04 bad")
        page.locator("input[type=file]").set_input_files(str(bad))
        page.get_by_role("button", name="Check and run").click()
        expect(page.locator(".status-word")).to_have_text("Rejected")
        expect(page.locator(".message")).to_contain_text("Schedule!C7: unknown associate 'Zed'")
        page.screenshot(path=str(SCREENS / "05_run_rejected.png"), full_page=True)

    def test_mobile_width_has_no_horizontal_scroll(self):
        page = self.page(width=390, height=844)
        page.goto(self.base + "/login")
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        page.screenshot(path=str(SCREENS / "06_login_mobile.png"), full_page=True)
        self.sign_in(page)
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        page.screenshot(path=str(SCREENS / "07_dashboard_mobile.png"), full_page=True)

    def test_keyboard_focus_visible(self):
        page = self.page()
        page.goto(self.base + "/login")
        page.get_by_label("Username").focus()
        outline = page.evaluate("getComputedStyle(document.activeElement).outlineStyle")
        width = page.evaluate("parseFloat(getComputedStyle(document.activeElement).outlineWidth)")
        self.assertNotEqual(outline, "none")
        self.assertGreaterEqual(width, 2)

    def test_admin_people_page(self):
        page = self.page()
        self.sign_in(page)
        # re-pinned (Phase U): the menu also has "Departments and people", so the People link is matched exactly
        # re-pinned (Phase AU): other headings on the page now contain "people" too, so the heading is matched exactly
        page.get_by_role("link", name="Accounts", exact=True).click()  # re-pinned (Phase BN): the menu link to People reads Accounts
        expect(page.get_by_role("heading", name="People", exact=True)).to_be_visible()
        page.screenshot(path=str(SCREENS / "08_people.png"), full_page=True)


# Phase K: the program history pages. Own app, so these weeks stay off the
# Phase J screenshots. The weeks are the real Phase I run's figures varied
# per week (test data; the page draws whatever the runs stored).
K_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_k" / "screens"
L_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_l" / "screens"
M_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_m" / "screens"
HISTORY = [  # week, associates, after, before, at 90%, efficiency, over h, under h, hours, short cells
    ("2026-08-09", 9, 96, 118, 110, 66, 61.0, 6.5, 360, ["Tue 20:30", "Thu 20:30", "Sat 14:00", "Mon 20:30"]),
    ("2026-08-16", 9, 99, 120, 112, 68, 58.5, 5.0, 360, ["Tue 20:30", "Thu 21:00", "Mon 20:30"]),
    ("2026-08-23", 8, 97, 119, 113, 71, 49.0, 5.5, 320, ["Tue 20:30", "Thu 20:30", "Fri 09:00"]),
    ("2026-08-30", 8, 101, 121, 115, 72, 47.5, 4.5, 320, ["Tue 20:30", "Thu 20:30"]),
    ("2026-09-06", 8, 103, 122, 117, 73, 46.0, 4.0, 320, ["Tue 21:00", "Thu 20:30", "Mon 20:30"]),
    ("2026-09-13", 8, 100, 123, 116, 72, 47.0, 4.5, 320, ["Tue 20:30", "Wed 13:00"]),
    ("2026-09-20", 8, 104, 124, 118, 74, 44.5, 3.5, 320, ["Tue 20:30", "Thu 20:30", "Mon 20:30"]),
    ("2026-09-27", 8, 102, 125, 119, 74, 44.0, 3.5, 320, ["Tue 20:30", "Thu 21:00"]),
    ("2026-10-04", 8, 105, 125, 120, 75, 43.0, 3.0, 320, ["Tue 20:30", "Thu 20:30", "Mon 20:30"]),
]


def seed_history(store):
    for week, people, after, before, at90, eff, over, under, hours, cells in HISTORY:
        seed_week(store, "NMG Spanish", week, associates=people, fully_covered=after, before_full=before, at_90=at90,
                  efficiency={"pct": eff, "over_hours": over, "under_hours": under}, productive_hours=hours,
                  slack_hours=hours - 207.4, short_cells=cells)
    seed_week(store, "NMG Spanish", "2026-10-11", outcome="REVIEW")  # the real run's own figures: 7 people, 107 of 126
    seed_week(store, "AE/AR B2B", "2026-10-04", associates=14, fully_covered=118, before_full=126)
    seed_week(store, "AE/AR B2B", "2026-10-11", associates=15, fully_covered=121, before_full=126)


@unittest.skipIf(sync_playwright is None, "Playwright is not installed here; UI tests skipped")
class TheProgramPagesInTheBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app, cls.store, _, _ = make_app(start_worker=False)
        cls.store.add_user("omar", "Omar Mokhtar", "Owner-pass-123", is_admin=True, must_change=False)
        seed_history(cls.store)
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        try:
            cls.browser = cls.pw.chromium.launch(**launch)
        except Exception as exc:  # pragma: no cover
            cls.pw.stop()
            cls.server.shutdown()
            raise unittest.SkipTest(f"Chromium could not start: {exc}")
        K_SCREENS.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()

    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in

    def test_program_analytics_page(self):
        page = self.page(height=900)
        self.sign_in(page)
        # re-pinned (Phase R): Home also links "Show all my programs", so the menu's link is matched exactly
        page.get_by_role("link", name="Programs", exact=True).click()
        expect(page.get_by_role("heading", name="Programs")).to_be_visible()
        page.wait_for_timeout(600)  # the page-to-page crossfade
        page.screenshot(path=str(K_SCREENS / "01_programs.png"), full_page=True)
        page.get_by_role("link", name="NMG Spanish").click()
        expect(page.get_by_role("heading", name="What happened")).to_be_visible()
        page.wait_for_timeout(600)
        expect(page.get_by_text("Associates: 7 this week, down 1 from 8 in the week of 04 Oct.")).to_be_visible()
        bar = page.locator("section[aria-labelledby=c-people] rect.hit").last
        bar.hover()
        expect(page.locator(".tip")).to_have_text("11 Oct: 7 associates (down 1)")
        page.screenshot(path=str(K_SCREENS / "06_chart_tip.png"))
        page.mouse.move(1, 1)
        page.evaluate("window.scrollTo(0, 0)")  # the sticky header would otherwise sit mid-page in a full-page shot
        page.screenshot(path=str(K_SCREENS / "02_program_history.png"), full_page=True)
        page.locator("section[aria-labelledby=c-cover] summary").click()
        expect(page.locator("section[aria-labelledby=c-cover] table")).to_be_visible()

    def test_light_theme_pages(self):
        page = self.page(height=900)
        page.context.add_cookies([{"name": "theme", "value": "light", "url": self.base}])
        self.sign_in(page)
        L_SCREENS.mkdir(parents=True, exist_ok=True)
        page.goto(self.base + "/programs/NMG%20Spanish")
        expect(page.get_by_role("heading", name="What happened")).to_be_visible()
        fill = page.evaluate("getComputedStyle(document.querySelector('.chart rect.bar')).fill")
        self.assertEqual(fill, "rgb(42, 120, 214)")  # the light step of the blue series
        page.wait_for_timeout(600)
        page.screenshot(path=str(L_SCREENS / "light_program_history.png"), full_page=True)
        page.goto(self.base + "/programs")
        page.wait_for_timeout(600)
        page.screenshot(path=str(L_SCREENS / "light_programs.png"), full_page=True)
        page.goto(self.base + "/login")

    def test_week_view_page(self):
        page = self.page(height=900)
        self.sign_in(page)
        page.get_by_role("link", name="Weeks", exact=True).click()
        expect(page.locator("h1")).to_contain_text(", week of 11 Oct")
        page.wait_for_load_state("load")  # the picker's script runs after the heading is on screen
        page.select_option("select[name=program]", "NMG Spanish")
        expect(page.locator("h1")).to_have_text("NMG Spanish, week of 11 Oct")
        expect(page.get_by_role("heading", name="Where overtime is needed")).to_be_visible()
        page.locator("td.wk.short").first.hover()
        expect(page.locator(".tip")).to_contain_text("needed for 100%")
        M_SCREENS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(M_SCREENS / "week_view_tip.png"))
        page.mouse.move(1, 1)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(500)
        page.screenshot(path=str(M_SCREENS / "week_view.png"), full_page=True)
        page.get_by_role("link", name="Before breaks").click()
        expect(page.locator(".tile b").first).to_have_text("125 of 126")
        phone = self.page(width=390, height=844)
        self.sign_in(phone)
        phone.goto(self.base + "/week?program=NMG%20Spanish&week=2026-10-11")
        self.assertLessEqual(phone.evaluate("document.documentElement.scrollWidth"), 390)
        phone.screenshot(path=str(M_SCREENS / "week_view_phone.png"), full_page=True)

    def test_program_page_on_a_phone(self):
        page = self.page(width=390, height=844)
        self.sign_in(page)
        page.goto(self.base + "/programs/NMG%20Spanish")
        self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 390)
        page.screenshot(path=str(K_SCREENS / "03_program_phone.png"), full_page=True)

    def test_team_page_and_upload_fields(self):
        page = self.page()
        self.sign_in(page)
        # Re-pinned in Phase Q (owner, 2026-10-08): the left menu has its own Program and LOB picker now, so the
        # upload form's field is looked for inside the upload form.
        expect(page.locator("form[action='/runs']").get_by_label("Program and LOB")).to_be_visible()
        # Re-pinned in Phase P (owner, 2026-10-08): "Schedule week" became the "Schedule starts" dropdown;
        # its value is still the chosen date.
        expect(page.get_by_label("Schedule starts")).to_have_value(re.compile(r"\d{4}-\d{2}-\d{2}"))
        page.screenshot(path=str(K_SCREENS / "04_new_run_with_program.png"))
        page.get_by_role("link", name="Team", exact=True).click()
        expect(page.get_by_role("heading", name="Team", exact=True)).to_be_visible()
        page.wait_for_timeout(600)
        page.screenshot(path=str(K_SCREENS / "05_team.png"), full_page=True)


N_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_n" / "screens"


@unittest.skipIf(sync_playwright is None, "Playwright is not installed here; UI tests skipped")
class TheSchedulesInTheBrowser(unittest.TestCase):
    """Phase N: edit a shift, see the warning, keep it, see the marks."""

    @classmethod
    def setUpClass(cls):
        cls.app, cls.store, _, _ = make_app(VALIDATOR_ROOT=str(REPO))
        cls.store.add_user("omar", "Omar Mokhtar", "Owner-pass-123", is_admin=True, must_change=False)
        from webapp.tests.test_runs import client_for
        cls.run_id = versioned_run(cls.app, cls.store, client_for(cls.app), program="AE/AR B2B", week_start="2026-10-11")
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        cls.browser = cls.pw.chromium.launch(**launch)
        N_SCREENS.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()

    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in

    def test_edit_with_warning_and_marks(self):
        page = self.page(width=1440, height=950)
        self.sign_in(page)
        page.goto(f"{self.base}/runs/{self.run_id}/schedules")
        page.wait_for_load_state("load")
        page.locator('button.ed[data-name="Associate 001"][data-day="Wed"]').click()
        page.select_option("#edit-dialog select[name=value]", "21:00 - 06:00")
        expect(page.locator("#dlg-h")).to_have_text("This change breaks 2 rules", timeout=30000)
        expect(page.locator("#edit-dialog .sevlist li")).to_have_count(3)
        page.screenshot(path=str(N_SCREENS / "edit_warning.png"))
        page.get_by_role("button", name="Yes, keep it").click()
        expect(page.locator("#edit-dialog input[name=reason]")).to_have_attribute("aria-invalid", "true")
        page.fill("#edit-dialog input[name=reason]", "Swap requested by the associate")
        page.get_by_role("button", name="Yes, keep it").click()
        page.wait_for_url("**/schedules?v=*", timeout=30000)
        cell = page.locator('button.ed[data-name="Associate 001"][data-day="Wed"]')
        expect(cell).to_have_class("ed changed sev-red")
        expect(page.locator(".vbar a.cur")).to_contain_text("Version 2")
        page.mouse.move(1, 1)
        page.wait_for_timeout(500)
        page.screenshot(path=str(N_SCREENS / "edit_marked.png"), full_page=True)

    def test_a_change_without_problems_needs_no_reason(self):
        page = self.page(width=1440, height=950)
        self.sign_in(page)
        page.goto(f"{self.base}/runs/{self.run_id}/schedules")
        page.wait_for_load_state("load")
        page.locator('button.ed[data-name="Associate 002"][data-day="Mon"]').click()
        page.select_option("#edit-dialog select[name=value]", "09:00 - 18:00")
        expect(page.locator("#dlg-h")).to_contain_text("This change", timeout=30000)
        page.get_by_role("button", name="No, undo it").click()
        expect(page.locator("#edit-dialog")).not_to_be_visible()


class TheRtaListInTheBrowser(unittest.TestCase):
    """Phase BA (owner, 2026-10-25: "for RTA only give the choice to the viewer to see it as scrolling or as a whole thing"): the
    list of people on the RTA Timeline is a scrolling panel by default and each viewer can switch to the whole list; the choice
    is kept in this browser only."""

    setUpClass = classmethod(TheSchedulesInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(TheSchedulesInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    url = "/day?program=AE/AR+B2B&date=2026-10-14"

    def test_the_viewer_chooses_a_scrolling_panel_or_the_whole_list(self):
        page = self.page(width=1500, height=700)
        self.sign_in(page)
        page.goto(self.base + self.url)
        page.wait_for_load_state("load")
        box = page.locator(".tl-scroll")
        expect(box).to_have_attribute("data-mode", "scroll")
        expect(page.locator("[data-tl-mode-set=scroll]")).to_have_attribute("aria-pressed", "true")
        self.assertNotEqual(page.evaluate("getComputedStyle(document.querySelector('.tl-scroll')).maxHeight"), "none")
        self.assertLessEqual(page.evaluate("document.querySelector('.tl-scroll').clientHeight"), 700)  # the panel fits the window
        page.locator("[data-tl-mode-set=whole]").click()
        expect(box).to_have_attribute("data-mode", "whole")
        expect(page.locator("[data-tl-mode-set=whole]")).to_have_attribute("aria-pressed", "true")
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.tl-scroll')).maxHeight"), "none")
        page.reload()
        page.wait_for_load_state("load")
        expect(page.locator(".tl-scroll")).to_have_attribute("data-mode", "whole")  # kept in this browser
        page.locator("[data-tl-mode-set=scroll]").click()
        expect(page.locator(".tl-scroll")).to_have_attribute("data-mode", "scroll")
        page.close()

    def test_the_panel_is_a_named_keyboard_region_and_the_axis_stays_in_view(self):
        page = self.page(width=1500, height=700)
        self.sign_in(page)
        page.goto(self.base + self.url)
        page.wait_for_load_state("load")
        box = page.locator(".tl-scroll")
        expect(box).to_have_attribute("role", "region")
        expect(box).to_have_attribute("tabindex", "0")
        self.assertIn("Who is on the floor", box.get_attribute("aria-label"))
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.tl-axis')).position"), "sticky")
        page.close()


class TheDepthInTheBrowser(unittest.TestCase):
    """Phase BA (owner, 2026-10-25: "go for what you suggested"): the little 3D moves only where it is meant to, and not for a person who asks for
    calm."""

    setUpClass = classmethod(TheSchedulesInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(TheSchedulesInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in

    def names(self, page):
        return page.evaluate("[getComputedStyle(document.querySelector('.deck3d')).animationName, getComputedStyle(document.querySelector('.mark3d')).animationName]")

    def test_the_sign_in_stack_and_mark_move_and_stop_for_reduced_motion(self):
        page = self.page(width=1280, height=900)
        page.goto(self.base + "/login")
        self.assertEqual(self.names(page), ["ts-drift", "ts-spin"])
        calm = self.browser.new_page(viewport={"width": 1280, "height": 900}, reduced_motion="reduce")
        self.addCleanup(calm.close)
        calm.goto(self.base + "/login")
        self.assertEqual(self.names(calm), ["none", "none"])
        expect(calm.get_by_label("Username")).to_be_visible()  # the form is still there beside the stack

    def test_the_still_class_pauses_the_stack_and_the_mark(self):
        # the observer and the visibility listener in app.js add "paused" or "still" to the page; the stylesheet then holds both animations
        page = self.page(width=1280, height=900)
        page.goto(self.base + "/login")
        for cls in ("paused", "still"):
            page.evaluate("(c) => document.documentElement.classList.add(c)", cls)
            self.assertEqual(page.evaluate("[getComputedStyle(document.querySelector('.deck3d')).animationPlayState, getComputedStyle(document.querySelector('.mark3d')).animationPlayState]"), ["paused", "paused"])
            page.evaluate("(c) => document.documentElement.classList.remove(c)", cls)

    def test_a_home_card_leans_toward_the_pointer_and_back(self):
        page = self.page(width=1400, height=900)
        self.sign_in(page)
        card = page.locator(".pcard[data-tilt]").first
        box = card.bounding_box()
        page.mouse.move(box["x"] + box["width"] * 0.9, box["y"] + box["height"] * 0.2)
        page.wait_for_timeout(250)
        self.assertNotEqual(card.evaluate("el => el.style.getPropertyValue('--ry')"), "")
        page.mouse.move(2, 2)
        page.wait_for_timeout(250)
        self.assertEqual(card.evaluate("el => el.style.getPropertyValue('--ry')"), "")

    def test_the_approved_word_turns_over_once(self):
        page = self.page(width=1280, height=900)
        self.sign_in(page)
        page.evaluate("sessionStorage.setItem('ts-flip', 'yes')")  # what the run page leaves when the person watched the run finish
        page.goto(self.base + f"/runs/{self.run_id}")
        expect(page.locator(".status-word.flip")).to_have_count(1)
        page.reload()
        expect(page.locator(".status-word.flip")).to_have_count(0)  # once, not on every visit

    def test_no_flip_for_a_run_nobody_watched(self):
        page = self.page(width=1280, height=900)
        self.sign_in(page)
        page.goto(self.base + f"/runs/{self.run_id}")
        expect(page.locator(".status-word.flip")).to_have_count(0)


if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(sync_playwright is None, "Playwright is not installed here; UI tests skipped")
class TheDayInTheBrowser(unittest.TestCase):
    """Phase N task 4: the day page: attendance, moving a break with its warning, the board, slot swaps."""

    setUpClass = classmethod(TheSchedulesInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(TheSchedulesInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    url = "/day?program=AE/AR+B2B&date=2026-10-14"

    def test_the_add_dialog_shows_the_break_counts_and_the_late_choice_only_where_they_belong(self):
        # Phase AY (owner: the counts of breaks showed for every kind): counts for overtime and a call-in only, the allowance or incident choice for a
        # late login or early leave only, and an early leave cannot be an incident
        page = self.page(width=1500, height=1000)
        self.sign_in(page)
        page.goto(self.base + self.url + "&view=board&add=600")
        page.wait_for_load_state("load")
        counts, late = page.locator("[data-extra-breaks]"), page.locator("[data-add-late]")
        for kind, want_counts, want_late in (("Break", False, False), ("Coaching", False, False), ("Overtime", True, False),
                                             ("Late", False, True), ("Left early", False, True), ("Sick", False, False)):
            page.locator(f'#add-dialog input[name=what][value="{kind}"]').check(force=True)
            self.assertEqual(counts.is_visible(), want_counts, kind)
            self.assertEqual(late.is_visible(), want_late, kind)
            if kind == "Left early":
                self.assertFalse(page.locator("[data-incident]").is_visible())
            if kind == "Late":
                self.assertTrue(page.locator("[data-incident]").is_visible())

    def test_the_split_view_fills_the_width_and_the_height_of_the_tab(self):
        # Phase AY (owner, screenshot: "this is not fixed, it should adapt based on tab width and height"): the panes follow the window, not a fixed
        # width or a fixed height
        for width, height in ((2200, 1000), (1500, 1300)):
            page = self.page(width=width, height=height)
            self.sign_in(page)
            for layout, count in (("cols", 2), ("rows", 2), ("cols", 3)):
                query = "".join(f"&p{i}=AE/AR+B2B&d{i}=2026-10-14" for i in range(1, count + 1))
                page.goto(self.base + f"/day/split?layout={layout}{query}")
                page.wait_for_load_state("load")
                boxes = [page.locator("iframe.split-pane").nth(n).bounding_box() for n in range(count)]
                left, right = min(b["x"] for b in boxes), max(b["x"] + b["width"] for b in boxes)
                bottom = max(b["y"] + b["height"] for b in boxes)
                where = f"{width}x{height} {layout} {count}"
                self.assertGreaterEqual(right, width - 60, where)               # across the whole tab, whatever its width
                self.assertGreaterEqual(bottom, height - 40, where)             # and down to the bottom of it
                self.assertLessEqual(bottom, height + 700, where)               # the page itself does not run away
                if layout == "cols":
                    self.assertAlmostEqual(boxes[0]["width"], boxes[-1]["width"], delta=4, msg=where)
                else:
                    self.assertAlmostEqual(boxes[0]["height"], boxes[-1]["height"], delta=4, msg=where)
            page.close()

    def test_the_split_view_shows_two_embedded_days_without_the_page_header(self):
        # Phase AY (owner: split the RTA between 2 or 3 LOBs or programs)
        page = self.page(width=1500, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        page.goto(self.base + "/day/split?p1=AE/AR+B2B&d1=2026-10-14&p2=AE/AR+B2B&d2=2026-10-15&layout=cols")
        page.wait_for_load_state("load")
        expect(page.locator("iframe.split-pane")).to_have_count(2)
        for n in (0, 1):
            frame = page.frame_locator("iframe.split-pane").nth(n)
            expect(frame.locator("h1")).to_contain_text("the day", timeout=20000)
            expect(frame.locator("header.top")).to_be_hidden()
        left, right = [page.locator("iframe.split-pane").nth(n).bounding_box() for n in (0, 1)]
        self.assertGreater(right["x"], left["x"] + left["width"] - 2)  # side by side
        self.assertEqual(errors, [])

    def test_day_page(self):
        page = self.page(width=1500, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        page.goto(self.base + self.url)
        page.wait_for_load_state("load")
        expect(page.locator("h1")).to_have_text("AE/AR B2B, Wednesday 14 Oct: the day")
        # attendance: unplanned leave counts at once; a late login asks for the arrival time
        page.select_option('select.att[data-name="Associate 013"]', "Unplanned leave")
        expect(page.locator(".log")).to_contain_text("Associate 013, Unplanned leave", timeout=15000)  # reloaded
        page.wait_for_load_state("load")  # the reloaded page's script is attached
        page.select_option('select.att[data-name="Associate 001"]', "Late")
        expect(page.locator("#att-dialog")).to_be_visible()
        page.fill("#att-dialog input[name=to]", "13:00")
        # re-pinned (Phase AY, owner: a late login is first said to be from the allowance or an incident): the dialog asks before it saves
        page.locator("#att-dialog [data-keep]").click()
        expect(page.locator("#att-dialog .dlg-result")).to_contain_text("Choose whether this late login is from the allowance or an incident")
        page.locator("#att-dialog input[name=late_kind][value=allowance]").check()
        expect(page.locator("#att-dialog [data-policy-text]")).to_contain_text("this month (allowance: 2 hours, 2 times a month)", timeout=15000)
        page.locator("#att-dialog [data-keep]").click()
        expect(page.locator(".log")).to_contain_text("Associate 001, Late, arrived 13:00", timeout=15000)
        page.wait_for_load_state("load")  # the reloaded page's script is attached
        expect(page.locator('select.att[data-name="Associate 001"]')).to_have_value("Late")
        page.select_option('select.att[data-name="Associate 012"]', "Coaching|1")
        page.fill("#att-dialog input[name=from]", "10:00")
        page.fill("#att-dialog input[name=to]", "11:00")
        # re-pinned (Phase T): an aux is kept with who it is with and why (owner, 2026-10-09)
        page.fill("#att-dialog input[name=with_whom]", "Sara")
        page.fill("#att-dialog input[name=why]", "Call quality review")
        page.locator("#att-dialog [data-keep]").click()
        expect(page.locator(".log")).to_contain_text("Coaching (billable) 10:00 to 11:00", timeout=15000)
        expect(page.locator('select.att[data-name="Associate 012"]')).to_have_value("Coaching|1")
        page.wait_for_load_state("load")  # the reloaded page's script is attached
        # a break: Enter opens the dialog; a time too close to Break 1 warns before it is kept
        lunch = page.locator('rect.brk[data-name="Associate 008"][data-idx="1"]')
        lunch.focus()
        page.keyboard.press("Enter")
        expect(page.locator("#break-dialog")).to_be_visible()
        page.fill("#break-dialog input[name=at]", "10:30")  # Break 1 ends 10:00: 30 minutes apart
        page.locator("#break-dialog input[name=at]").dispatch_event("change")
        expect(page.locator("#break-dialog .sevlist li").first).to_contain_text("minimum gap between breaks", timeout=15000)
        expect(page.locator("#break-dialog .fits li").first).to_be_visible()
        page.screenshot(path=str(N_SCREENS / "day_break_warning.png"))
        page.locator("#break-dialog [data-keep]").click()
        expect(page.locator('rect.brk.moved[data-name="Associate 008"]')).to_have_count(1, timeout=15000)
        page.wait_for_load_state("load")  # the reloaded page's script is attached
        page.mouse.move(1, 1)
        page.evaluate("window.scrollTo(0, 0)")  # the fixed header stays at the top of a full-page shot
        page.screenshot(path=str(N_SCREENS / "day_timeline.png"), full_page=True)
        # dragging a break on the timeline opens the same dialog with the new time
        other = page.locator('rect.brk[data-name="Associate 021"][data-idx="2"]')
        other.scroll_into_view_if_needed()  # below the fold since Phase O added the tabs and the autopilot button
        box = other.bounding_box()
        page.mouse.move(box["x"] + 2, box["y"] + box["height"] / 2)
        page.mouse.down()
        page.mouse.move(box["x"] + 40, box["y"] + box["height"] / 2, steps=5)
        page.mouse.up()
        expect(page.locator("#break-dialog")).to_be_visible()
        self.assertNotEqual(page.locator("#break-dialog input[name=at]").input_value(), "15:30")
        page.locator("#break-dialog [data-cancel]").click()
        # the interval board, in service-level terms
        page.goto(self.base + self.url + "&view=board&measure=sl")
        page.wait_for_load_state("load")
        expect(page.locator(".rb-row.rb-head")).to_contain_text("Buffer (h:mm)")
        expect(page.locator('button.chip.moved[data-name="Associate 008"]')).to_be_visible()
        page.evaluate("window.scrollTo(0, 0)")
        page.screenshot(path=str(N_SCREENS / "day_board.png"), full_page=True)
        self.assertEqual(errors, [])

    def test_slot_swap_in_the_browser(self):
        page = self.page(width=1440, height=950)
        self.sign_in(page)
        page.goto(f"{self.base}/runs/{self.run_id}/schedules")
        page.wait_for_load_state("load")
        page.get_by_role("button", name="Swap slots").click()
        page.select_option("#swap-dialog select[name=first]", "Associate 009")
        page.select_option("#swap-dialog select[name=second]", "Associate 010")
        expect(page.locator("#swap-h")).to_contain_text("This swap", timeout=30000)
        page.screenshot(path=str(N_SCREENS / "slot_swap.png"))
        page.fill("#swap-dialog input[name=reason]", "Both asked for it")
        page.get_by_role("button", name="Yes, swap them").click()
        page.wait_for_url("**/schedules?v=*", timeout=30000)
        expect(page.locator(".log")).to_contain_text("Associate 009 moved from Slot 9 to Slot 10 (slot swap)")


O_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_o" / "screens"


@unittest.skipIf(sync_playwright is None, "Playwright is not installed here; UI tests skipped")
class TheFloorToolsInTheBrowser(unittest.TestCase):
    """Phase O: exports, adherence, find a time, overtime and VTO, the autopilot, the coach, the handover, the wallboard."""

    setUpClass_base = classmethod(TheSchedulesInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(TheSchedulesInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    day = "/day?program=AE/AR+B2B&date=2026-10-14"

    @classmethod
    def setUpClass(cls):
        cls.setUpClass_base()
        O_SCREENS.mkdir(parents=True, exist_ok=True)
        from datetime import date
        days = cls.app.extensions["days"]
        omar = next(u for u in cls.store.list_users() if u["username"] == "omar")["id"]
        wed = date(2026, 10, 14)
        week = days.page("AE/AR B2B", wed)["view"]
        everyone = [l["name"] for l in week["lanes"] for s in l["segments"]
                    if s["offset"] == 0 and s["start"] <= 13 * 60 and s["end"] >= 17 * 60]
        afternoon, cls.free = everyone[:9], everyone[9:11]  # nine with records, two left free for a meeting
        for name in afternoon[:7]:
            days.set_status("AE/AR B2B", wed, name, "Unplanned leave", omar)
        # re-pinned (Phase AY: a late login over 2 hours needs the account manager's approval as an exception): the scenario stays the same
        days.set_status("AE/AR B2B", wed, afternoon[7], "Late", omar, end="14:20", am_note="Approved by the account manager (test fixture)")
        days.add_activity("AE/AR B2B", wed, afternoon[8], "Coaching", "15:00", "15:30", omar, billable=True)

    def go(self, page, url, errors):
        page.goto(self.base + url)
        page.wait_for_load_state("load")
        page.mouse.move(1, 1)
        page.evaluate("window.scrollTo(0, 0)")
        self.assertEqual(errors, [])

    def test_every_floor_tool(self):
        page = self.page(width=1500, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, "/exports?from=2026-10-11&to=2026-10-17", errors)
        expect(page.locator("h1")).to_have_text("Exports")
        page.screenshot(path=str(O_SCREENS / "exports.png"), full_page=True)
        with page.expect_download() as got:
            page.get_by_role("button", name="Download").click()
        self.assertTrue(got.value.suggested_filename.endswith(".xlsx"))
        self.go(page, self.day + "&view=adherence", errors)
        expect(page.locator(".adh-t").first).to_be_visible()
        page.screenshot(path=str(O_SCREENS / "adherence.png"), full_page=True)
        who = "".join(f"&who={name.replace(' ', '+')}" for name in self.free)
        self.go(page, self.day + "&view=meeting" + who + "&minutes=30&from=12:00&to=19:00", errors)
        expect(page.locator(".fit-list li").first).to_be_visible()
        page.screenshot(path=str(O_SCREENS / "find_a_time.png"), full_page=True)
        self.go(page, self.day + "&view=cover", errors)
        expect(page.locator("#ot-h")).to_be_visible()
        page.screenshot(path=str(O_SCREENS / "overtime_vto.png"), full_page=True)
        self.go(page, self.day + "&view=replan", errors)
        expect(page.locator("#rp-h")).to_have_text("Fix the rest of the day's breaks")
        page.screenshot(path=str(O_SCREENS / "autopilot.png"), full_page=True)
        self.go(page, self.day + "&view=board", errors)
        page.screenshot(path=str(O_SCREENS / "board_with_activities.png"), full_page=True)
        self.go(page, "/coach?program=AE/AR+B2B&from=2026-10-11&to=2026-10-17", errors)
        expect(page.locator(".coach-t")).to_be_visible()
        page.screenshot(path=str(O_SCREENS / "coach.png"), full_page=True)
        self.go(page, "/day/handover?program=AE/AR+B2B&date=2026-10-14", errors)
        expect(page.locator("h1")).to_contain_text("Handover")
        page.screenshot(path=str(O_SCREENS / "handover.png"), full_page=True)
        wall = self.page(width=1600, height=900)
        self.sign_in(wall)
        wall.goto(self.base + "/day/wallboard?program=AE/AR+B2B&date=2026-10-14&at=14:10")
        wall.wait_for_load_state("load")
        expect(wall.locator(".wall-row")).to_have_count(4)
        wall.screenshot(path=str(O_SCREENS / "wallboard.png"))

    def test_the_board_adds_cover(self):  # runs after test_every_floor_tool, so its screenshots stay as they were
        page = self.page(width=1500, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, self.day + "&view=board", errors)
        row = page.locator(".rb-row[data-t='900']")  # 15:00, short: seven are on unplanned leave
        row.get_by_role("link", name="Add cover").click()
        page.wait_for_load_state("load")
        panel = page.locator("#cover")
        expect(panel.locator("h3")).to_contain_text("Cover 15:00 to 16:00")
        expect(panel.get_by_role("heading", name="Day off cancelled")).to_be_visible()
        offer = panel.locator("form:has(input[name='kind'][value='Called in']) button").first
        expect(offer).to_be_visible()
        top = page.locator("header.top").bounding_box()["height"]
        self.assertGreater(row.bounding_box()["y"], top - 1)  # the row lands below the header, its panel under it
        self.assertGreater(panel.bounding_box()["y"], row.bounding_box()["y"])
        page.wait_for_load_state("networkidle")
        page.screenshot(path=str(O_SCREENS / "board_add_cover.png"))  # the panel below the header, the board under it
        who, shift = offer.inner_text().split(":", 1)
        shift = shift.split("·")[0].strip()
        offer.click()
        page.wait_for_load_state("load")
        self.assertIn("cover=900", page.url)
        expect(page.locator(".flash, .flashes").first).to_contain_text(f"Recorded: {who}, day off cancelled (called in).")
        self.go(page, self.day, errors)
        expect(page.locator(".tl-tag.called")).to_have_attribute("title", f"Day off cancelled: called in {shift}")
        expect(page.get_by_text(f"Day off cancelled: called in {shift}").first).to_be_visible()
        page.screenshot(path=str(O_SCREENS / "called_in_timeline.png"), full_page=True)


P_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_p" / "screens"


class TheRunDetailsInTheBrowser(unittest.TestCase):
    """Phase P: the start-date dropdown, Edit details with its check before saving, and Rename or merge."""

    setUpClass_base = classmethod(TheSchedulesInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(TheSchedulesInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in

    @classmethod
    def setUpClass(cls):
        cls.setUpClass_base()
        P_SCREENS.mkdir(parents=True, exist_ok=True)
        from datetime import date
        sara = next(u for u in cls.store.list_users() if u["username"] == "sara")["id"]
        cls.store.add_run("0123456789ab", sara, "NMG_week.xlsx", "QUICK", "DONE", program="NMG", week_start="2026-10-12")
        cls.app.extensions["days"].set_status("AE/AR B2B", date(2026, 10, 14), "Associate 001", "Sick", sara)
        seed_week(cls.store, "AE/AR B2B", "2026-10-04", associates=14, fully_covered=118, before_full=126)  # a page

    def test_start_date_edit_and_rename(self):
        page = self.page(width=1280, height=900)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        starts = page.locator("select[name=week_start]")
        page.locator("select[name=program]").select_option("NMG")  # NMG starts on Mondays: its Monday is preselected
        self.assertEqual(starts.locator("option:checked").get_attribute("data-day"), "1")
        starts.scroll_into_view_if_needed()
        page.locator("form:has(select[name=week_start])").screenshot(path=str(P_SCREENS / "upload_start_date.png"))
        page.goto(self.base + f"/runs/{self.run_id}")
        page.wait_for_load_state("load")
        page.get_by_text("Edit details").click()
        expect(page.locator("select[name=user_id]")).to_be_visible()
        page.locator("details.tag").screenshot(path=str(P_SCREENS / "run_edit_details.png"))
        page.locator("details.tag select[name=week_start]").select_option("2026-10-18")
        page.locator("details.tag").get_by_role("button", name="Save").click()
        page.wait_for_load_state("load")
        panel = page.locator("#check")
        expect(panel.locator("h2")).to_have_text("Check before saving")
        expect(panel).to_contain_text("Sun 11 Oct 2026 → Sun 18 Oct 2026")
        expect(panel).to_contain_text("stay on their dates")
        panel.scroll_into_view_if_needed()
        page.wait_for_timeout(600)
        panel.screenshot(path=str(P_SCREENS / "run_check_before_saving.png"))
        panel.get_by_role("link", name="No, keep as it was").click()
        page.wait_for_load_state("load")
        self.assertEqual(self.store.get_run(self.run_id)["week_start"], "2026-10-11")  # nothing changed
        page.get_by_role("link", name="AE/AR B2B").first.click()
        page.wait_for_load_state("load")
        # re-pinned (Phase R): a program's data moves into a program or LOB picked from the list; typing a new
        # name made stray programs (owner, 2026-10-08). Display names change under LOBs and defaults.
        from webapp.programs import ProgramBook
        book = ProgramBook(self.store)
        target = book.add_lob(book.add_program("AE"), "AR B2B")
        page.reload()
        page.wait_for_load_state("load")
        page.get_by_text("Move this program into another program or LOB").click()
        page.locator("select[name=new]").select_option(target)
        page.get_by_role("button", name="Check what moves").click()
        page.wait_for_load_state("load")
        expect(page.locator("h1")).to_have_text("Move AE/AR B2B into AE, AR B2B")
        page.wait_for_timeout(600)  # let the page-to-page crossfade finish before the screenshot
        page.screenshot(path=str(P_SCREENS / "program_rename.png"), full_page=True)
        self.assertEqual(errors, [])


Q_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_q" / "screens"


class TheNewLayoutInTheBrowser(unittest.TestCase):
    """Phase Q: the slim top bar and left menu, Home from the programs, Overview apart from RTA, People with
    roles and programs, Programs and LOBs; and no sideways scroll on a phone."""

    setUpClass_base = classmethod(TheSchedulesInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(TheSchedulesInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in

    @classmethod
    def setUpClass(cls):
        cls.setUpClass_base()
        Q_SCREENS.mkdir(parents=True, exist_ok=True)
        from datetime import date
        from webapp.programs import ProgramBook
        seed_week(cls.store, "NMG", "2026-10-12")
        book = ProgramBook(cls.store)
        book.sync()
        ae = book.add_program("AE")
        book.adopt("AE/AR B2B", ae, "AR B2B")
        book.add_lob(ae, "IT")
        nmg = next(p["id"] for p in book.tree() if p["name"] == "NMG")
        book.set_defaults(nmg, 1, "QUICK", {})
        sara = next(u for u in cls.store.list_users() if u["username"] == "sara")["id"]
        for name in ("Associate 008", "Associate 021", "Associate 037"):
            cls.app.extensions["days"].set_status("AE/AR B2B", date(2026, 10, 14), name, "Unplanned leave", sara)
        sup = cls.store.add_user("associate.014", "Associate 014", "Sup-pass-1234", must_change=False)
        cls.store.update_user(sup, is_supervisor=1)
        cls.store.set_user_programs(sup, [ae])
        planner = cls.store.add_user("associate.001", "Associate 001", "Plan-pass-1234", must_change=False)
        cls.store.set_user_programs(planner, [ae, nmg])

    def go(self, page, url, errors):
        page.goto(self.base + url)
        page.wait_for_load_state("load")
        page.wait_for_timeout(500)
        self.assertEqual(errors, [])

    def test_the_new_layout(self):
        page = self.page(width=1440, height=900)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        top = page.locator("header.top")
        for words in ("Settings", "Sign out"):
            expect(top).to_contain_text(words)
        expect(top.get_by_role("link", name="Exports")).to_have_count(0)
        # re-pinned (Phase R): Home shows the program picked on the left (owner, 2026-10-08), with the others
        # one link away; "Show all my programs" shows both cards
        expect(page.locator("section.programs-home article.pcard")).to_have_count(1)
        expect(page.locator("p.home-scope a.lob")).to_have_count(1)
        page.screenshot(path=str(Q_SCREENS / "home.png"), full_page=True)
        self.go(page, "/overview?program=AE/AR+B2B&date=2026-10-14", errors)
        expect(page.locator("h1")).to_have_text("AE, AR B2B: Wednesday 14 Oct")
        expect(page.locator("aside.leftnav a[aria-current=page]")).to_have_text("Overview")
        page.screenshot(path=str(Q_SCREENS / "overview.png"), full_page=True)
        page.locator("aside.leftnav").get_by_role("link", name="RTA").click()
        page.wait_for_load_state("load")
        page.wait_for_timeout(500)
        expect(page.locator("p.rta-sum")).to_contain_text("On shift today")
        page.screenshot(path=str(Q_SCREENS / "rta.png"))
        self.go(page, "/admin/users", errors)
        expect(page.locator("table.people")).to_contain_text("Supervisor")
        page.screenshot(path=str(Q_SCREENS / "people.png"), full_page=True)
        self.go(page, "/setup/programs", errors)
        expect(page.locator("h1")).to_have_text("Programs and LOBs")
        page.screenshot(path=str(Q_SCREENS / "programs_and_lobs.png"), full_page=True)
        self.go(page, "/", errors)
        page.locator("select[name=program]").select_option("NMG")  # NMG's saved defaults: Monday, Quick
        self.assertEqual(page.locator("select[name=week_start] option:checked").get_attribute("data-day"), "1")

    def test_a_phone_has_no_sideways_scroll(self):
        phone = self.page(width=390, height=844)
        errors = []
        phone.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(phone)
        for url in ("/", "/overview?program=AE/AR+B2B&date=2026-10-14", "/admin/users", "/setup/programs"):
            self.go(phone, url, errors)
            width = phone.evaluate("document.scrollingElement.scrollWidth")
            self.assertLessEqual(width, 390, url)
        expect(phone.locator("details[data-menu]")).not_to_have_attribute("open", "")
        self.go(phone, "/", errors)
        phone.screenshot(path=str(Q_SCREENS / "phone_home.png"), full_page=True)


R_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_r" / "screens"


class TheRtaActionsInTheBrowser(unittest.TestCase):
    """Phase R task 5: "+ Add" on any interval of the board (with the effect shown first), and one person's
    day with everything recorded and Delete."""

    setUpClass_base = classmethod(TheSchedulesInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(TheSchedulesInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in

    @classmethod
    def setUpClass(cls):
        cls.setUpClass_base()
        R_SCREENS.mkdir(parents=True, exist_ok=True)

    def go(self, page, url, errors):
        page.goto(self.base + url)
        page.wait_for_load_state("load")
        page.wait_for_timeout(500)
        self.assertEqual(errors, [])

    def test_add_a_break_from_the_board(self):
        page = self.page(width=1440, height=900)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-15&view=board", errors)
        page.locator("#row-900 a.rb-add").click()
        page.wait_for_load_state("load")
        dialog = page.locator("#add-dialog")
        expect(dialog).to_be_visible()
        self.assertTrue(page.evaluate("document.getElementById('add-dialog').matches(':modal')"))
        # re-pinned (Phase S): the dialog also holds the people off that day for "Day off cancelled" (owner,
        # 2026-10-09), a second, disabled "associate" list; this is the working people's
        dialog.locator("select[name=associate]:not([data-off])").select_option("Associate 001")  # Thursday 12:00 - 21:00
        expect(dialog.locator("[data-effect]")).to_contain_text("the floor at its tightest")
        page.wait_for_timeout(300)
        page.screenshot(path=str(R_SCREENS / "board_add.png"))
        dialog.get_by_role("button", name="Add break").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash")).to_contain_text("Recorded: Associate 001, Break 15:00 to 15:15.")
        expect(page.locator("#row-900 a.chip.added", has_text="Associate 001")).to_be_visible()
        self.assertEqual(errors, [])

    def test_a_board_chip_drops_anywhere_on_a_row(self):
        """Phase AI (owner, 2026-10-15: "Drag and drop for breacks is lagging needs to be jn specefic place sevral places
        in the box are lagging and not working"): a break dragged with the mouse lands on any part of a row that can be
        seen, says the time it moves to while it is carried, and a drop back on its own time asks nothing."""
        page = self.page(width=1440, height=900)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-15&view=board", errors)
        rows = page.locator(".rb-row[data-t]")
        step = int(rows.nth(1).get_attribute("data-t")) - int(rows.nth(0).get_attribute("data-t"))
        source = rows.nth(9)
        chip = source.locator("button.chip[data-idx]").first
        target = rows.nth(10)
        start = chip.get_attribute("data-start")
        want = int(target.get_attribute("data-t")) + (int(start[:2]) * 60 + int(start[3:])) % step
        want = f"{want // 60:02d}:{want % 60:02d}"
        board = page.locator(".rb-scroll").bounding_box()
        cells, missed = target.locator(".rb-c"), []
        for i in range(cells.count()):
            for fx in (0.1, 0.5, 0.9):
                source.scroll_into_view_if_needed()
                from_box, box = chip.bounding_box(), cells.nth(i).bounding_box()
                x, y = box["x"] + box["width"] * fx, box["y"] + box["height"] / 2
                if not board["x"] + 2 < x < board["x"] + board["width"] - 2:
                    continue  # scrolled out of sight: nobody can drop there
                page.mouse.move(from_box["x"] + from_box["width"] / 2, from_box["y"] + from_box["height"] / 2)
                page.mouse.down()
                page.mouse.move(x, y, steps=8)
                carried = page.locator(".chip-ghost").text_content() if page.locator(".chip-ghost").count() else ""
                page.mouse.up()
                heading = page.locator("dialog[open] #brk-h")
                if not heading.count() or not (heading.text_content() or "").endswith(f" to {want}?") \
                        or not carried.endswith(want):
                    missed.append((i, fx))
                if page.locator("dialog[open]").count():
                    page.keyboard.press("Escape")
        self.assertEqual(missed, [])
        source.scroll_into_view_if_needed()
        from_box, own = chip.bounding_box(), source.locator(".rb-c").nth(2).bounding_box()
        page.mouse.move(from_box["x"] + 5, from_box["y"] + 5)
        page.mouse.down()
        page.mouse.move(own["x"] + 10, own["y"] + 10, steps=6)
        page.mouse.up()
        self.assertEqual(page.locator("dialog[open]").count(), 0)  # the same time: nothing to ask
        row_box, last = target.bounding_box(), cells.last.bounding_box()
        self.assertGreaterEqual(row_box["x"] + row_box["width"] + 1, last["x"] + last["width"])  # the row holds its cells
        self.assertEqual(errors, [])

    def test_a_break_moved_in_new_york_from_16(self):
        """Phase AI (owner, 2026-10-15: "break should show in the new time zone and can be changed"): on the board in
        New York time from 16:00, a break dragged to the next row says the New York time and is kept in the
        schedule's own time (Cairo, 7 hours later)."""
        from datetime import date
        page = self.page(width=1440, height=900)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-15&view=board&tz=America/New_York&start=16:00", errors)
        rows = page.locator(".rb-row[data-t]")
        self.assertEqual(int(rows.nth(0).get_attribute("data-t")) % 1440, (16 * 60 + 420) % 1440)  # 16:00 in New York
        step = int(rows.nth(1).get_attribute("data-t")) - int(rows.nth(0).get_attribute("data-t"))
        source = next(rows.nth(i) for i in range(rows.count() - 1)
                      if rows.nth(i).locator("button.chip[data-idx]").count())
        index = next(i for i in range(rows.count()) if rows.nth(i).get_attribute("data-t") == source.get_attribute("data-t"))
        chip, target = source.locator("button.chip[data-idx]").first, rows.nth(index + 1)
        name, day, idx = chip.get_attribute("data-name"), chip.get_attribute("data-date"), int(chip.get_attribute("data-idx"))
        start = chip.get_attribute("data-start")  # in New York time
        into = (int(start[:2]) * 60 + int(start[3:]) + 420) % step
        kept = int(target.get_attribute("data-t")) + into  # the schedule's minutes from the page's day
        want = f"{(kept - 420) // 60 % 24:02d}:{(kept - 420) % 60:02d}"
        source.scroll_into_view_if_needed()
        from_box, box = chip.bounding_box(), target.locator(".rb-c").nth(3).bounding_box()
        page.mouse.move(from_box["x"] + from_box["width"] / 2, from_box["y"] + from_box["height"] / 2)
        page.mouse.down()
        page.mouse.move(box["x"] + 10, box["y"] + box["height"] / 2, steps=8)
        page.mouse.up()
        expect(page.locator("dialog[open] #brk-h")).to_have_text(re.compile(rf" to {want}\?$"))
        with page.expect_navigation():
            page.locator("dialog[open] [data-keep]").click()
            # A move that takes the break out of the default (Phase AX) asks "Keep this time anyway?" once the advice has come
            # back, which can be after the click: wait for the question a moment rather than look once.
            from playwright.sync_api import TimeoutError as PwTimeout
            try:
                page.locator("dialog[open] .dlg-ask:not([hidden])").wait_for(timeout=1500)
                page.locator("dialog[open] [data-keep]").click()
            except PwTimeout:
                pass
        moved = next(b for lane in self.app.extensions["days"].page("AE/AR B2B", date.fromisoformat(day))["view"]["lanes"]
                     if lane["name"] == name for s in lane["segments"] if s["offset"] == 0 for b in s["breaks"]
                     if b["idx"] == idx)
        self.assertEqual(moved["start"] % 1440, (kept - 1440 * ((date.fromisoformat(day) - date(2026, 10, 15)).days)) % 1440)
        self.assertEqual(errors, [])

    def test_delete_overtime_from_the_person_dialog(self):
        from datetime import date
        days = self.app.extensions["days"]
        days.add_activity("AE/AR B2B", date(2026, 10, 16), "Associate 001", "Overtime", "21:00", "22:00", 1)
        page = self.page(width=1440, height=900)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-16&view=board&who=Associate+001", errors)
        dialog = page.locator("#person-dialog")
        expect(dialog).to_be_visible()
        expect(dialog).to_contain_text("Overtime 21:00 to 22:00")
        page.screenshot(path=str(R_SCREENS / "person.png"))
        dialog.locator("li", has_text="Overtime 21:00 to 22:00").get_by_role("button", name="Delete").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash")).to_contain_text("Cancelled.")
        self.assertEqual(self.store.list_activities("AE/AR B2B", ["2026-10-16"]), [])
        self.assertEqual(errors, [])


class ThePhaseRInTheBrowser(unittest.TestCase):
    """Phase R task 9: every new screen in a real browser, saved for the owner, and no sideways scroll on a phone."""

    setUpClass_base = classmethod(TheSchedulesInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(TheSchedulesInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in

    @classmethod
    def setUpClass(cls):
        import io
        from webapp.programs import ProgramBook
        from webapp.tests.test_ready import make_ready
        from webapp.tests.test_runs import client_for, run_id_of, token
        cls.setUpClass_base()
        R_SCREENS.mkdir(parents=True, exist_ok=True)
        book = ProgramBook(cls.store)
        book.sync()
        saks = book.add_program("SAKS")
        book.add_lob(saks, "NMG Tier 1")
        cls.tier2 = book.add_lob(saks, "NMG Tier 2")
        book.add_lob(saks, "SAKS Tier 1")
        cls.stray = seed_week(cls.store, "SAKS, NMG Tier 2", "2026-10-18")
        book.sync()
        client = client_for(cls.app)
        ready = make_ready(Path(tempfile.mkdtemp()) / "ready.xlsx").read_bytes()
        cls.ready_run = run_id_of(client.post("/runs", data={
            "csrf_token": token(client), "kind": "ready", "program": cls.tier2, "week_start": "2026-10-11",
            "workbook": (io.BytesIO(ready), "SAKS_week_ready.xlsx")}, content_type="multipart/form-data"))
        cls.ready_version = cls.app.extensions["schedules"].versions(cls.ready_run)[0]

    def go(self, page, url, errors):
        page.goto(self.base + url)
        page.wait_for_load_state("load")
        page.wait_for_timeout(500)
        self.assertEqual(errors, [])

    def test_phase_r_screens(self):
        page = self.page(width=1440, height=900, scheme="light")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, f"/?program={self.tier2.replace(' ', '+')}", errors)
        expect(page.locator("section.programs-home article.pcard")).to_have_count(1)
        expect(page.locator("section.programs-home h1")).to_have_text("SAKS")
        page.screenshot(path=str(R_SCREENS / "home_picked.png"))
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-16&view=board&cover=1260", errors)
        panel = page.locator("#cover")
        expect(panel.locator("form.ot-offer").first).to_be_visible()
        panel.scroll_into_view_if_needed()
        panel.screenshot(path=str(R_SCREENS / "ot_lengths.png"))
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-14&view=cover", errors)
        # re-pinned (Phase AY, owner: "remove VTO option"): the panel that offered a VTO stretch is gone
        expect(page.locator("section[aria-labelledby=vto-h]")).to_have_count(0)
        self.go(page, "/setup/programs", errors)
        stray = page.locator("section.setup-program", has=page.locator("h2", has_text="SAKS, NMG Tier 2"))
        expect(stray).to_contain_text("Move all of it into")
        stray.screenshot(path=str(R_SCREENS / "programs_move_delete.png"))
        self.go(page, f"/runs/{self.stray}", errors)
        page.get_by_text("Edit details").click()
        page.locator("details.tag").screenshot(path=str(R_SCREENS / "edit_details.png"))
        self.go(page, "/", errors)
        page.locator("input[name=kind][value=ready]").check()
        expect(page.locator("fieldset[data-build-only]")).to_be_hidden()
        expect(page.locator("[data-submit-label]")).to_have_text("Check and upload")
        page.locator("#newrun").screenshot(path=str(R_SCREENS / "upload_ready.png"))
        self.go(page, f"/runs/{self.ready_run}", errors)
        expect(page.locator("section.ready-run")).to_contain_text("Ready schedule uploaded")
        page.get_by_role("link", name="Plan breaks").click()
        page.wait_for_load_state("load")
        page.locator(".bp-days").get_by_role("button", name="Wed").click()
        page.wait_for_load_state("load")
        expect(page.locator(".bp-grid")).to_contain_text("Not placed yet")
        page.get_by_role("button", name="Suggest times for the empty ones").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash")).to_contain_text("Suggested times for the empty breaks on Wed")
        expect(page.locator(".bp-grid")).not_to_contain_text("Not placed yet")
        page.wait_for_timeout(500)
        page.screenshot(path=str(R_SCREENS / "plan_breaks.png"), full_page=True)
        self.assertEqual(errors, [])

    def test_a_phone_has_no_sideways_scroll(self):
        phone = self.page(width=390, height=844)
        errors = []
        phone.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(phone)
        for url in ("/day?program=AE/AR+B2B&date=2026-10-14&view=board&add=600",
                    f"/schedules/{self.ready_version['id']}/breaks?day=Wed", "/setup/programs"):
            self.go(phone, url, errors)
            self.assertLessEqual(phone.evaluate("document.scrollingElement.scrollWidth"), 390, url)
        self.go(phone, "/day?program=AE/AR+B2B&date=2026-10-14&view=board&add=600", errors)
        phone.screenshot(path=str(R_SCREENS / "phone_add.png"))



S_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_s" / "screens"


class ThePhaseSInTheBrowser(unittest.TestCase):
    """Phase S: the owner's seven points of 2026-10-09 in a real browser, saved for the owner, and no sideways
    scroll on a phone."""

    setUpClass_base = classmethod(TheSchedulesInTheBrowser.setUpClass.__func__)
    tearDownClass_base = classmethod(TheSchedulesInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    go = ThePhaseRInTheBrowser.go

    @classmethod
    def setUpClass(cls):
        import io
        from unittest import mock
        from webapp.programs import ProgramBook
        from webapp.tests.test_as_pages import _Noon
        from webapp.tests.test_ready import make_ready
        from webapp.tests.test_runs import client_for, run_id_of, token
        # The clock stops at noon on 14 October 2026, the week these screens are set in (2026-11-18): the start
        # dates offered run from 4 weeks before today, so on the real clock 18 October left the list after 15
        # November and filing the unfiled upload could not pick it. What is checked is unchanged.
        cls.clock = mock.patch("webapp.app.datetime", _Noon)
        cls.clock.start()
        cls.setUpClass_base()
        S_SCREENS.mkdir(parents=True, exist_ok=True)
        book = ProgramBook(cls.store)
        book.sync()
        saks = book.add_program("SAKS")
        cls.tier2 = book.add_lob(saks, "NMG Tier 2")
        book.set_defaults(saks, 1, "QUICK", {})  # SAKS starts on Monday
        client = client_for(cls.app)
        ready = make_ready(Path(tempfile.mkdtemp()) / "ready.xlsx").read_bytes()

        def upload(program, week, name):
            return run_id_of(client.post("/runs", data={
                "csrf_token": token(client), "kind": "ready", "program": program, "week_start": week,
                "workbook": (io.BytesIO(ready), name)}, content_type="multipart/form-data"))
        cls.ready_run = upload(cls.tier2, "2026-10-11", "SAKS_week_ready.xlsx")
        cls.unfiled = upload("", "", "Uploaded_without_a_program.xlsx")

    @classmethod
    def tearDownClass(cls):
        cls.clock.stop()
        cls.tearDownClass_base()

    def test_a_phone_has_no_sideways_scroll(self):
        phone = self.page(width=390, height=844)
        errors = []
        phone.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(phone)
        for url in ("/?all=1", "/day?program=AE/AR+B2B&date=2026-10-14&view=cover",
                    "/day/wallboard?program=AE/AR+B2B&date=2026-10-14&at=12:00", f"/runs/{self.ready_run}",
                    f"/runs/{self.ready_run}/schedules", "/day?program=AE/AR+B2B&date=2026-10-14&view=board&add=600"):
            self.go(phone, url, errors)
            self.assertLessEqual(phone.evaluate("document.scrollingElement.scrollWidth"), 390, url)
        dialog = phone.locator("#add-dialog")
        dialog.get_by_label("Day off cancelled").check()
        expect(dialog.locator("select[data-off]")).to_be_visible()
        phone.wait_for_timeout(1500)
        dialog.screenshot(path=str(S_SCREENS / "phone_day_off.png"))

    def test_phase_s_screens(self):
        page = self.page(width=1440, height=900, scheme="light")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        # 1: the upload form takes the program and LOB picked on the left, and that program's defaults
        self.go(page, f"/?program={self.tier2.replace(' ', '+')}", errors)
        self.go(page, "/", errors)
        expect(page.locator("#newrun select[name=program]")).to_have_value(self.tier2)
        self.assertEqual(page.locator("#newrun select[name=week_start] option:checked").get_attribute("data-day"), "1")
        page.locator("#newrun").screenshot(path=str(S_SCREENS / "upload_picked.png"))
        # 2: a schedule uploaded without a program is listed on Home and filed there
        self.go(page, "/?all=1", errors)
        panel = page.locator("section.unfiled")
        expect(panel).to_contain_text("Uploaded_without_a_program.xlsx")
        panel.screenshot(path=str(S_SCREENS / "home_unfiled.png"))
        panel.locator("select[name=program]").select_option(self.tier2)
        panel.locator("select[name=week_start]").select_option("2026-10-18")
        panel.get_by_role("button", name="File it").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash")).to_contain_text("Details saved.")
        expect(page.locator("section.unfiled")).to_have_count(0)
        # 3: the Schedules page says the name, program and start date, and opens the editor
        self.go(page, f"/runs/{self.ready_run}/schedules", errors)
        expect(page.locator("p.rundetails")).to_contain_text("starts Sunday 11 Oct")
        page.locator("div.phead").screenshot(path=str(S_SCREENS / "schedules_details.png"))
        page.get_by_role("link", name="Edit the name, program or start date").click()
        page.wait_for_load_state("load")
        expect(page.locator("details#edit")).to_have_attribute("open", "")
        page.locator("details#edit").screenshot(path=str(S_SCREENS / "edit_open.png"))
        # 4: Day off cancelled from RTA's + Add, on typed times
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-14&view=board&add=600", errors)
        dialog = page.locator("#add-dialog")
        dialog.get_by_label("Day off cancelled").check()
        expect(dialog.locator("select[data-off]")).to_be_visible()
        expect(dialog.locator("button[type=submit]")).to_have_text("Call in")
        dialog.locator("select[data-shift-pick]").select_option("")
        dialog.locator("input[name=from]").fill("10:30")
        dialog.locator("input[name=to]").fill("16:30")
        expect(dialog.locator("[data-effect]")).to_contain_text("called in 10:30 - 16:30", timeout=15000)
        dialog.screenshot(path=str(S_SCREENS / "day_off_add.png"))
        who = dialog.locator("select[data-off]").input_value()
        dialog.locator("button[type=submit]").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash")).to_contain_text(f"Recorded: {who}, Day off cancelled: called in 10:30 - 16:30.")
        # 5: an uploaded schedule's coverage summary
        self.go(page, f"/runs/{self.ready_run}", errors)
        coverage = page.locator("section.coverage")
        expect(coverage).to_contain_text("Breaks are not planned yet")
        coverage.screenshot(path=str(S_SCREENS / "ready_summary.png"))
        # 6: Find a time for two people lists the times; no person popup
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-14&view=meeting", errors)
        for name in ("Associate 001", "Associate 012"):
            page.locator(f"input[name=who][value='{name}']").check()
        # re-pinned (Phase T): Find a time asks who the session is with and why (owner, 2026-10-09)
        page.locator("form.exp-form input[name=with_whom]").fill("Sara")
        page.locator("form.exp-form input[name=why]").fill("Team huddle")
        page.get_by_role("button", name="Find times").click()
        page.wait_for_load_state("load")
        expect(page.locator("#person-dialog")).to_have_count(0)
        expect(page.locator("ol.fit-list li").first).to_be_visible()
        page.locator("section[aria-labelledby=fits-h]").screenshot(path=str(S_SCREENS / "find_a_time.png"))
        # 7: Analysis of a LOB with only uploaded schedules explains, not "Not found"
        self.go(page, f"/programs/{self.tier2}", errors)
        expect(page.locator("main")).to_contain_text("No analysis yet")
        page.screenshot(path=str(S_SCREENS / "analysis_ready_only.png"))
        self.assertEqual(errors, [])



T_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_t" / "screens"


class ThePhaseTInTheBrowser(unittest.TestCase):
    """Phase T: every aux asks who it is with and why, in a real browser (owner, 2026-10-09: "in case of any aux
    being placed like meeting coaching etc we need to specify with who and why in a comment while reserving")."""

    setUpClass_base = classmethod(TheSchedulesInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(TheSchedulesInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    go = ThePhaseRInTheBrowser.go

    @classmethod
    def setUpClass(cls):
        cls.setUpClass_base()
        T_SCREENS.mkdir(parents=True, exist_ok=True)

    def test_a_phone_has_no_sideways_scroll(self):
        phone = self.page(width=390, height=844)
        errors = []
        phone.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(phone)
        self.go(phone, "/day?program=AE/AR+B2B&date=2026-10-13&view=board&add=900", errors)
        phone.locator("#add-dialog").get_by_label("Meeting").check()
        expect(phone.locator("#add-dialog input[name=why]")).to_be_visible()
        self.assertLessEqual(phone.evaluate("document.scrollingElement.scrollWidth"), 390)
        self.go(phone, "/day?program=AE/AR+B2B&date=2026-10-13&view=meeting", errors)
        self.assertLessEqual(phone.evaluate("document.scrollingElement.scrollWidth"), 390)

    def test_phase_t_screens(self):
        page = self.page(width=1440, height=900, scheme="light")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        # + Add: an aux shows With and Why, both required; the record and the log carry them
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-15&view=board&add=900", errors)
        dialog = page.locator("#add-dialog")
        expect(dialog.locator("input[name=with_whom]")).to_be_hidden()  # a break asks neither
        dialog.locator("select[name=associate]:not([data-off])").select_option("Associate 001")
        dialog.get_by_label("Coaching").check()
        for name in ("with_whom", "why"):
            expect(dialog.locator(f"input[name={name}]")).to_be_visible()
            self.assertTrue(dialog.locator(f"input[name={name}]").evaluate("e => e.required && !e.disabled"))
        dialog.locator("input[name=with_whom]").fill("Sara")
        dialog.locator("input[name=why]").fill("Monthly quality review")
        expect(dialog.locator("[data-effect]")).to_contain_text("Coaching 15:00 to 15:30", timeout=15000)
        dialog.screenshot(path=str(T_SCREENS / "add_coaching.png"))
        dialog.get_by_role("button", name="Add coaching").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash")).to_contain_text("with Sara: Monthly quality review")
        # the timeline's attendance list: the popup asks both, and the server says what is missing
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-14", errors)
        page.select_option('select.att[data-name="Associate 021"]', "Meeting|0")
        att = page.locator("#att-dialog")
        expect(att.locator("input[name=with_whom]")).to_be_visible()
        att.locator("input[name=from]").fill("10:00")
        att.locator("input[name=to]").fill("10:30")
        att.locator("[data-keep]").click()
        expect(att.locator(".dlg-result")).to_have_text("Say who the meeting is with.")
        att.screenshot(path=str(T_SCREENS / "attendance_meeting_refused.png"))
        att.locator("input[name=with_whom]").fill("Ops manager")
        att.locator("input[name=why]").fill("Process update")
        expect(att.locator(".dlg-result")).to_have_text("")  # the message goes once they type
        att.screenshot(path=str(T_SCREENS / "attendance_meeting.png"))
        att.locator("[data-keep]").click()
        expect(page.locator(".log")).to_contain_text("with Ops manager: Process update", timeout=15000)
        # one person's day lists who and why
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-14&view=board&who=Associate+021", errors)
        expect(page.locator("#person-dialog")).to_contain_text("with Ops manager: Process update")
        page.locator("#person-dialog").screenshot(path=str(T_SCREENS / "person_with_why.png"))
        # Find a time asks both before the times, and Book carries them
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-14&view=meeting", errors)
        for name in ("Associate 001", "Associate 012"):
            page.locator(f"input[name=who][value='{name}']").check()
        page.locator("form.exp-form input[name=with_whom]").fill("IT trainer")
        page.locator("form.exp-form input[name=why]").fill("New CRM release")
        page.get_by_role("button", name="Find times").click()
        page.wait_for_load_state("load")
        page.locator("div.adh").first.screenshot(path=str(T_SCREENS / "find_a_time_with_why.png"))
        page.locator("ol.fit-list li").first.get_by_role("button", name="Book").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash")).to_contain_text("Booked: meeting")
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-14&view=cover", errors)
        expect(page.locator("section[aria-labelledby=acts-h]")).to_contain_text("with IT trainer: New CRM release")
        page.locator("section[aria-labelledby=acts-h]").screenshot(path=str(T_SCREENS / "activities_list.png"))
        self.assertEqual(errors, [])


U_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_u" / "screens"


class ThePhaseUInTheBrowser(unittest.TestCase):
    """Phase U: With is picked from the program's departments and people, kept by admins and supervisors (owner,
    2026-10-09: "categorized as well by 2 things department and names ... popup as a drop down list")."""

    setUpClass_base = classmethod(TheSchedulesInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(TheSchedulesInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    go = ThePhaseRInTheBrowser.go

    @classmethod
    def setUpClass(cls):
        from webapp.contacts import ContactBook
        from webapp.programs import ProgramBook
        cls.setUpClass_base()
        U_SCREENS.mkdir(parents=True, exist_ok=True)
        book = ProgramBook(cls.store)
        book.sync()
        cls.program = next(p["id"] for p in book.tree() if p["key"] == "AE/AR B2B")
        ContactBook(cls.store).add_many(cls.program, "Quality, Lina\nTraining, IT trainer\nWorkforce", 1)

    def test_a_phone_has_no_sideways_scroll(self):
        phone = self.page(width=390, height=844)
        errors = []
        phone.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(phone)
        for url in ("/setup/with?program=AE/AR+B2B", "/day?program=AE/AR+B2B&date=2026-10-13&view=board&add=900"):
            self.go(phone, url, errors)
            self.assertLessEqual(phone.evaluate("document.scrollingElement.scrollWidth"), 390, url)
        phone.locator("#add-dialog").get_by_label("Meeting").check()
        expect(phone.locator("#add-dialog select[name=with_dept]")).to_be_visible()
        phone.locator("#add-dialog").screenshot(path=str(U_SCREENS / "phone_add_department.png"))

    def test_phase_u_screens(self):
        page = self.page(width=1440, height=900, scheme="light")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        # the lists: an admin (or the program's supervisor) adds a person
        self.go(page, "/setup/with?program=AE/AR+B2B", errors)
        add = page.locator("form.wl-add").first
        add.get_by_label("Department").fill("Quality")
        add.get_by_label("Name").fill("Omar")
        add.get_by_role("button", name="Add").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash")).to_have_text("Added Omar to Quality.")
        page.screenshot(path=str(U_SCREENS / "departments_and_people.png"), full_page=True)
        # + Add: the department first, then only its people
        page.set_viewport_size({"width": 1440, "height": 1200})  # the whole dialog in the screen
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-15&view=board&add=900", errors)
        dialog = page.locator("#add-dialog")
        dialog.locator("select[name=associate]:not([data-off])").select_option("Associate 001")
        dialog.get_by_label("Coaching").check()
        dept, who = dialog.locator("select[name=with_dept]"), dialog.locator("select[name=with_whom]")
        expect(dept).to_be_visible()
        dept.select_option("Quality")
        offered = who.evaluate("s => Array.from(s.options).filter(o => o.value && !o.hidden).map(o => o.value)")
        self.assertEqual(offered, ["Lina", "Omar"])  # Training's people are not offered under Quality
        who.select_option("Lina")
        dialog.locator("input[name=why]").fill("Monthly quality review")
        expect(dialog.locator("[data-effect]")).to_contain_text("Coaching 15:00 to 15:30", timeout=15000)
        dialog.screenshot(path=str(U_SCREENS / "add_with_department.png"))
        dialog.get_by_role("button", name="Add coaching").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash")).to_contain_text("with Lina (Quality): Monthly quality review")
        # the attendance popup picks the same way
        self.go(page, "/day?program=AE/AR+B2B&date=2026-10-14", errors)
        page.select_option('select.att[data-name="Associate 021"]', "Training|0")
        att = page.locator("#att-dialog")
        att.locator("input[name=from]").fill("10:00")
        att.locator("input[name=to]").fill("10:30")
        att.locator("select[name=with_dept]").select_option("Training")
        att.locator("select[name=with_whom]").select_option("IT trainer")
        att.locator("input[name=why]").fill("New CRM release")
        att.screenshot(path=str(U_SCREENS / "attendance_with_department.png"))
        att.locator("[data-keep]").click()
        expect(page.locator(".log")).to_contain_text("with IT trainer (Training): New CRM release", timeout=15000)
        self.assertEqual(errors, [])


V_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_v" / "screens"


@unittest.skipIf(sync_playwright is None, "Playwright is not installed here; UI tests skipped")
class ThePhaseVInTheBrowser(unittest.TestCase):
    """Phase V: Chat, Phone and Email planned per associate (owner, 2026-10-09), in a real browser: the upload's
    channel check, Associate channels, Plan channels (Suggest, Save), booking that warns about a channel, and the
    RTA's Channels tab with a fix applied. The day is test_channel_day's: Associate 001 (Arabic) alone on Chat,
    Associate 031 alone on Phone, Chat and Phone needed from 14:00 to 16:00 and in the 19:00 to 21:00 all-channels
    time."""

    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    go = ThePhaseRInTheBrowser.go

    @classmethod
    def setUpClass(cls):
        import io
        import shutil
        from webapp.channel_people import ChannelPeople
        from webapp.programs import ProgramBook
        from webapp.tests.test_channel_day import ARABIC_SPARE, channel_day
        from webapp.tests.test_runs import sign_in as client_sign_in, token, wait
        from webapp.versions import read_week
        cls.dir = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        # Phase AI (T11): the clock stopped on the Tuesday before the fixture's Wednesday, as when this was written:
        # channel warnings count only what is left of a day, and on the real clock that Wednesday is over
        from webapp.tests.test_channel_day import _BeforeWednesday
        clock = mock.patch("webapp.attendance.datetime", _BeforeWednesday)
        clock.start()
        cls.addClassCleanup(clock.stop)
        upload = channel_day(cls.dir / "upload.xlsx")
        cls.app, cls.store, _, _ = make_app(VALIDATOR_ROOT=str(REPO))
        cls.omar = cls.store.add_user("omar", "Omar Mokhtar", "Owner-pass-123", is_admin=True, must_change=False)
        programs = ProgramBook(cls.store)
        program_id = programs.add_program("SAKS")
        cls.key = programs.add_lob(program_id, "NMG Tier 2")
        client = client_sign_in(cls.app, "omar", "Owner-pass-123")
        client.post("/runs", data={"csrf_token": token(client), "kind": "ready", "mode": "QUICK", "program": cls.key,
                                   "week_start": "2026-10-11", "workbook": (io.BytesIO(upload.read_bytes()), "week.xlsx")},
                    content_type="multipart/form-data")
        cls.run_id = cls.store.list_runs()[0]["id"]
        wait(cls.store, cls.run_id, statuses=("DONE", "REJECTED", "FAILED"))
        cls.version = cls.app.extensions["schedules"].versions(cls.run_id)[0]
        everyone = [a["name"] for a in read_week(upload)["associates"]]
        ChannelPeople(cls.store).save(program_id, {n: "E" for n in everyone if n not in
                                                   ("Associate 001", "Associate 031", ARABIC_SPARE)}, cls.omar)
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        cls.browser = cls.pw.chromium.launch(**launch)
        V_SCREENS.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()

    def test_phase_v_screens(self):
        page = self.page(width=1440, height=900, scheme="light")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        q = self.key.replace(" ", "+")
        # the schedules page: the upload's channel check, and the way to plan channels
        self.go(page, f"/runs/{self.run_id}/schedules", errors)
        expect(page.get_by_role("heading", name="Channel tabs")).to_be_visible()
        page.screenshot(path=str(V_SCREENS / "schedules_channel_check.png"), full_page=True)
        # Associate channels: Associate 001 stops working Email
        self.go(page, f"/setup/channels?program={q}", errors)
        page.get_by_label("Associate 001 works Email").uncheck()
        page.get_by_role("button", name="Save", exact=True).click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash").first).to_have_text("Saved 1 change.")
        page.screenshot(path=str(V_SCREENS / "associate_channels.png"), full_page=True)
        # Plan channels: Thursday suggested, then saved as a new version in use
        self.go(page, f"/schedules/{self.version['id']}/channels?day=Thu", errors)
        page.get_by_role("button", name="Suggest the day").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash").first).to_contain_text("Suggested channels for Thursday")
        # Re-pinned (Phase AF, C1, owner's approved sample af02): Plan channels shows each person's stretches; the
        # quarter-hour table is kept under "Show quarter hours", closed until it is opened.
        expect(page.locator("svg a[data-cp-run] rect.ch-P").first).to_be_visible()
        page.locator("details.cp-quarters summary").click()
        expect(page.locator("table.cp-grid td.ch-P").first).to_be_visible()
        page.screenshot(path=str(V_SCREENS / "plan_channels.png"), full_page=True)
        page.get_by_role("button", name="Save as a new version").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash").first).to_contain_text("Saved as Version 2")
        # booking coaching for the only Arabic speaker on Chat: the dialog says so, and offers a time
        page.set_viewport_size({"width": 1440, "height": 1200})
        self.go(page, f"/day?program={q}&date=2026-10-14&view=board&add=900", errors)
        dialog = page.locator("#add-dialog")
        dialog.locator("select[name=associate]:not([data-off])").select_option("Associate 001")
        dialog.get_by_label("Coaching").check()
        effect = dialog.locator("[data-channel-effect]")
        expect(effect).to_contain_text("nobody on Chat, and no Arabic speaker on Chat")
        expect(dialog.get_by_role("button", name="Use 16:00")).to_be_visible()
        dialog.screenshot(path=str(V_SCREENS / "booking_channel_effect.png"))
        dialog.locator("input[name=with_whom]").fill("Associate 021")
        dialog.locator("input[name=why]").fill("Quality follow-up")
        dialog.get_by_role("button", name="Add coaching").click()
        page.wait_for_load_state("load")
        # the RTA's Channels tab: the warning, its cause, and a fix applied
        self.go(page, f"/day?program={q}&date=2026-10-14&view=channels", errors)
        expect(page.locator(".alert h3").first).to_have_text(
            "15:00 to 16:00: nobody on Chat, and no Arabic speaker on Chat")
        expect(page.locator(".alert").first).to_contain_text("Associate 001 is booked for Coaching, with Associate 021: "
                                                             "Quality follow-up")
        page.screenshot(path=str(V_SCREENS / "rta_channel_warning.png"), full_page=True)
        page.locator("form.fix", has_text="Associate 013: Email → Chat").get_by_role("button", name="Apply").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash").first).to_have_text("Associate 013: Chat from 15:00 to 16:00.")
        expect(page.locator(".alert")).to_have_count(0)
        page.screenshot(path=str(V_SCREENS / "rta_channel_fixed.png"), full_page=True)
        self.assertEqual(errors, [])

    def test_a_phone_has_no_sideways_scroll(self):
        phone = self.page(width=390, height=844)
        errors = []
        phone.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(phone)
        q = self.key.replace(" ", "+")
        for url in (f"/setup/channels?program={q}", f"/schedules/{self.version['id']}/channels?day=Wed",
                    f"/day?program={q}&date=2026-10-14&view=channels"):
            self.go(phone, url, errors)
            self.assertLessEqual(phone.evaluate("document.scrollingElement.scrollWidth"), 390, url)
        phone.screenshot(path=str(V_SCREENS / "phone_rta_channels.png"), full_page=True)

    def test_a_channel_shows_the_card_of_the_shift_under_it(self):
        """Phase AI, found in the final review: in the 24 hours from 16:00, Associate 008's shift of 08:00 began before
        and has Email from 16:00 to 17:00; their next shift starts at 05:00. Hovering the Email showed the 05:00
        shift's card (the row's), not the card of the shift the Email is on."""
        page = self.page(width=1440, height=900)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, f"/day?program={self.key.replace(' ', '+')}&date=2026-10-14&start=16:00", errors)
        track = page.locator('svg.tl-track[aria-label^="Associate 008:"]')
        track.scroll_into_view_if_needed()
        track.locator("rect.tl-ch").first.hover()
        card = page.locator(".tl-tip")
        expect(card).to_contain_text("Email 16:00 to 17:00")
        expect(card).to_contain_text("Associate 008, 08:00 - 17:00")
        self.assertEqual(errors, [])


W_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_w" / "screens"


class ThePhaseWInTheBrowser(unittest.TestCase):
    """Phase W (owner, 2026-10-09), in a real browser: the upload says the week already has a schedule, breaks
    planned automatically, Back after a save leaves the page, the interval target set on the Week page and counted
    on the RTA, the Timeline filtered by shift start through an attendance change, and an export that says Ready.
    The week is this week, so the upload form offers its start date."""

    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    go = ThePhaseRInTheBrowser.go

    @classmethod
    def setUpClass(cls):
        import io
        import shutil
        from datetime import date, timedelta
        from webapp.programs import ProgramBook
        from webapp.tests.test_ready import make_ready
        from webapp.tests.test_runs import sign_in as client_sign_in, token, wait
        cls.dir = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        today = date.today()
        cls.sunday = today - timedelta(days=(today.weekday() + 1) % 7)
        cls.wed = cls.sunday + timedelta(days=3)
        ready = make_ready(cls.dir / "ready.xlsx")
        cls.app, cls.store, _, _ = make_app(VALIDATOR_ROOT=str(REPO))
        cls.store.add_user("omar", "Omar Mokhtar", "Owner-pass-123", is_admin=True, must_change=False)
        programs = ProgramBook(cls.store)
        cls.key = programs.add_lob(programs.add_program("SAKS"), "NMG Tier 2")
        client = client_sign_in(cls.app, "omar", "Owner-pass-123")
        client.post("/runs", data={"csrf_token": token(client), "kind": "ready", "mode": "QUICK", "program": cls.key,
                                   "week_start": cls.sunday.isoformat(),
                                   "workbook": (io.BytesIO(ready.read_bytes()), "week.xlsx")},
                    content_type="multipart/form-data")
        cls.run_id = cls.store.list_runs()[0]["id"]
        wait(cls.store, cls.run_id, statuses=("DONE", "REJECTED", "FAILED"))
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        cls.browser = cls.pw.chromium.launch(**launch)
        W_SCREENS.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()

    def test_phase_w_screens(self):
        page = self.page(width=1440, height=900, scheme="light")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        q = self.key.replace(" ", "+")
        # the upload form: this LOB already has a schedule for the week
        self.go(page, "/", errors)
        page.locator("select[name=program][data-program-pick]").select_option(self.key)
        page.locator("select[name=week_start]").first.select_option(self.sunday.isoformat())
        warning = page.locator("[data-week-check]")
        expect(warning).to_be_visible()
        expect(warning).to_contain_text("has 1 schedule for the week of")
        warning.scroll_into_view_if_needed()
        page.wait_for_timeout(700)
        page.screenshot(path=str(W_SCREENS / "upload_same_week.png"))
        # plan breaks automatically on the schedules page
        self.go(page, f"/runs/{self.run_id}/schedules", errors)
        page.locator("summary", has_text="Plan breaks automatically").click()
        expect(page.get_by_text("This version has no breaks yet.")).to_be_visible()
        page.wait_for_timeout(700)
        page.screenshot(path=str(W_SCREENS / "plan_breaks_automatically.png"))
        page.get_by_role("button", name="Plan breaks", exact=True).click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash").first).to_contain_text("Breaks planned automatically for 7 days")
        expect(page.locator("summary", has_text="Re-plan breaks automatically")).to_be_visible()
        page.wait_for_timeout(700)
        page.screenshot(path=str(W_SCREENS / "breaks_planned.png"))
        made = self.app.extensions["schedules"].versions(self.run_id)[-1]
        # Back after a save on Plan breaks leaves the page (it used to reload the same one)
        self.go(page, f"/schedules/{made['id']}/breaks?day=Wed", errors)
        page.get_by_role("button", name="Suggest times for the empty ones").click()
        page.wait_for_load_state("load")
        page.get_by_role("link", name="‹ Back").click()
        page.wait_for_load_state("load")
        self.assertIn(f"/runs/{self.run_id}/schedules", page.url)
        # the interval target, set on the Week page and counted on the RTA
        self.go(page, f"/week?program={q}&week={self.sunday.isoformat()}", errors)
        page.locator("#target select[name=target]").select_option("90")
        page.wait_for_load_state("load")
        expect(page.locator("p.flash").first).to_contain_text("is now 90%")
        page.wait_for_timeout(700)
        page.locator("#target").screenshot(path=str(W_SCREENS / "week_interval_target.png"))
        self.go(page, f"/day?program={q}&date={self.wed.isoformat()}", errors)
        # Re-pinned in Phase Z: the count moved from the summary line's tile into the achievement block (sample 04).
        expect(page.locator(".achv")).to_contain_text("intervals at 90% or more")
        expect(page.locator(".tl-lbl", has_text="Achieved (target 90%)")).to_be_visible()
        page.wait_for_timeout(700)
        # Phase AC: the screenshot shows the achievement block the count now lives in (the summary line's own
        # screenshot cropped it); the assertions above are unchanged
        page.locator(".achv").screenshot(path=str(W_SCREENS / "rta_intervals_at_target.png"))
        # the Timeline by shift start, kept through an attendance change
        page.locator(".shiftbar a", has_text="08:00").click()
        page.wait_for_load_state("load")
        lanes = page.locator(".tl-lane select.att")
        expect(lanes).to_have_count(3)
        lanes.first.select_option("Sick")
        page.wait_for_load_state("load")
        # Re-pinned 2026-11-23 (Phase BX/BZ: a second filter row, by team manager, now sits under the shift starts, with its own picked button):
        # the picked button is looked for in the shift-start row
        expect(page.get_by_role("group", name="Filter by shift start").locator("a[aria-current]")).to_contain_text("1 off")
        expect(page.locator(".tl-lane select.att")).to_have_count(3)
        page.locator(".shiftpick").scroll_into_view_if_needed()
        page.wait_for_timeout(700)
        page.screenshot(path=str(W_SCREENS / "rta_filter_by_shift.png"))
        # an export that says what it is doing, then Ready
        self.go(page, f"/exports?from={self.sunday.isoformat()}&to={self.wed.isoformat()}", errors)
        with page.expect_download() as got:
            page.get_by_role("button", name="Download").click()
        self.assertTrue(got.value.suggested_filename.endswith(".xlsx"))
        expect(page.locator(".exp-ok")).to_contain_text("Ready: Team_Scheduler_")
        page.locator(".exp-ok").scroll_into_view_if_needed()
        page.wait_for_timeout(700)
        page.screenshot(path=str(W_SCREENS / "export_ready.png"))
        self.assertEqual(errors, [])

    def test_an_export_after_signing_out_says_so(self):
        """Final review: with the session gone, the script followed the redirect to the sign-in page and saved
        that page as the export file."""
        page = self.page(width=1280, height=900, scheme="light")
        self.sign_in(page)
        self.go(page, f"/exports?from={self.sunday.isoformat()}&to={self.wed.isoformat()}", [])
        page.context.clear_cookies()
        page.get_by_role("button", name="Download").click()
        expect(page.locator(".alert.bad")).to_contain_text("You were signed out: sign in again, then download.")
        expect(page.locator(".exp-ok")).to_have_count(0)

    def test_a_phone_has_no_sideways_scroll(self):
        phone = self.page(width=390, height=844)
        errors = []
        phone.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(phone)
        q = self.key.replace(" ", "+")
        for url in (f"/day?program={q}&date={self.wed.isoformat()}&shift=08:00",
                    f"/week?program={q}&week={self.sunday.isoformat()}"):
            self.go(phone, url, errors)
            self.assertLessEqual(phone.evaluate("document.scrollingElement.scrollWidth"), 390, url)
        phone.wait_for_timeout(700)
        phone.screenshot(path=str(W_SCREENS / "phone_week_target.png"), full_page=True)


# Phase XY task 6: colours as the browser draws them. Each pair is [foreground, background] in sRGB 0-255; a
# see-through background is laid over what is behind it, up to the page.
PAIRS_JS = """([selector, what]) => {
  const parse = (c) => { const m = c.match(/rgba?\\(([^)]+)\\)/); if (!m) return null;
    const p = m[1].split(/[\\s,\\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const over = (top, under) => [0, 1, 2].map(i => top[i] * top[3] + under[i] * (1 - top[3]));
  const behind = (el) => { const layers = [];
    for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor);
      if (c && c[3] > 0) { layers.push(c); if (c[3] >= 1) break; } }
    let base = [255, 255, 255]; for (let i = layers.length - 1; i >= 0; i--) base = over(layers[i], base); return base; };
  return [...document.querySelectorAll(selector)].slice(0, 60).filter(el => el.getClientRects().length).map(el => {
    const s = getComputedStyle(el);
    if (what === "text") { const bg = behind(el), fg = parse(s.color); return [over(fg, bg), bg]; }
    const bg = behind(el.parentElement);
    if (what === "edge") { const fg = parse(s.borderTopColor); return [over(fg, bg), bg]; }
    return [behind(el), bg];  // a filled cell against the panel it sits on
  });
}"""


def parse_colour(text):
    nums = [float(x) for x in re.findall(r"[\d.]+", text)] if "rgb" in text else None
    if nums is None:
        h = text.strip().lstrip("#")
        nums = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    return nums


def contrast(fg, bg):
    def lum(c):
        c = [v / 255 for v in c[:3]]
        c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    a, b = sorted((lum(fg), lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def oklch(rgb):
    """(chroma, hue in degrees) of an sRGB colour, by OKLab."""
    import math
    r, g, b = [v / 255 for v in rgb]
    r, g, b = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (r, g, b)]
    lc = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)  # the three cone responses
    mc = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    sc = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    a2 = 1.9779984951 * lc - 2.4285922050 * mc + 0.4505937099 * sc
    b2 = 0.0259040371 * lc + 0.7827717662 * mc - 0.8086757660 * sc
    return math.hypot(a2, b2), math.degrees(math.atan2(b2, a2)) % 360

XY_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_xy" / "screens"


@unittest.skipIf(sync_playwright is None, "Playwright is not installed here; UI tests skipped")
class ThePhaseXYInTheBrowser(unittest.TestCase):
    """Phase XY (the owner approved every review sample and the colour proposal): the review fixes and the new
    colours in a real browser. The Phase W week, plus a schedule still running, a planner with no program and a
    program with ten weeks of history."""

    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    go = ThePhaseRInTheBrowser.go

    @classmethod
    def setUpClass(cls):
        import io
        import shutil
        from datetime import date, timedelta
        from webapp.programs import ProgramBook
        from webapp.tests.test_ready import make_ready
        from webapp.tests.test_runs import sign_in as client_sign_in, token, wait
        cls.dir = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        today = date.today()
        cls.sunday = today - timedelta(days=(today.weekday() + 1) % 7)
        ready = make_ready(cls.dir / "ready.xlsx")
        cls.app, cls.store, _, _ = make_app(VALIDATOR_ROOT=str(REPO))
        owner = cls.store.add_user("omar", "Omar Mokhtar", "Owner-pass-123", is_admin=True, must_change=False)
        cls.store.add_user("agent", "Agent Seven", "Agent-pass-123", must_change=False)  # a planner with no program
        programs = ProgramBook(cls.store)
        cls.key = programs.add_lob(programs.add_program("SAKS"), "NMG Tier 2")
        client = client_sign_in(cls.app, "omar", "Owner-pass-123")
        client.post("/runs", data={"csrf_token": token(client), "kind": "ready", "mode": "QUICK", "program": cls.key,
                                   "week_start": cls.sunday.isoformat(),
                                   "workbook": (io.BytesIO(ready.read_bytes()), "week.xlsx")},
                    content_type="multipart/form-data")
        cls.run_id = cls.store.list_runs()[0]["id"]
        wait(cls.store, cls.run_id, statuses=("DONE", "REJECTED", "FAILED"))
        cls.version = version = cls.app.extensions["schedules"].versions(cls.run_id)[-1]["id"]
        client.post(f"/schedules/{version}/auto-breaks", data={"csrf_token": token(client), "use": "1"})
        seed_history(cls.store)
        cls.running = "0123456789ab"  # a run id as the queue makes them (12 hex digits)
        cls.store.add_run(cls.running, owner, "week_next_NMG.xlsx", "QUICK", "RUNNING", program=cls.key,
                          week_start=(cls.sunday + timedelta(days=7)).isoformat())
        cls.q = cls.key.replace(" ", "+")
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        cls.browser = cls.pw.chromium.launch(**launch)
        XY_SCREENS.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()

    def day(self, page, errors, view=""):
        self.go(page, f"/day?program={self.q}&date={self.sunday.isoformat()}" + (f"&view={view}" if view else ""), errors)

    def present_lane(self, page, skip=0):
        """The attendance box of a lane showing Present (the skip-th one) whose shift starts on the page's day, and
        its person. A shift from the Saturday before belongs to a week with no schedule here, so it cannot be marked."""
        # Phase CA (owner, 2026-11-23): nobody is checked Present until the RTA picks it ("Not checked"); these keyboard tests start
        # from a checked Present as before, so the first few people of the day are marked Present here, then the page is read again.
        names = page.evaluate("day => [...document.querySelectorAll('.tl-lane select.att')]"
                              ".filter(s => s.value === '' && s.dataset.date === day).map(s => s.dataset.name)", self.sunday.isoformat())
        days = self.app.extensions["days"]
        for n in names[:skip + 1]:
            days.set_status(self.key, self.sunday, n, "Present", 1)
        if names:
            page.reload()
            page.wait_for_load_state("load")
        i = page.evaluate("([skip, day]) => [...document.querySelectorAll('.tl-lane select.att')]"
                          ".map((s, k) => s.value === 'Present' && s.dataset.date === day ? k : -1)"
                          ".filter(k => k >= 0)[skip]", [skip, self.sunday.isoformat()])
        box = page.locator(".tl-lane select.att").nth(i)
        return box, box.get_attribute("data-name")

    def watch_posts(self, page):
        posts = []
        page.on("request", lambda r: posts.append(r.url) if r.method == "POST" and "/day/attendance" in r.url else None)
        return posts

    # ---------------------------------------------------------------- Task 4: keyboard moves wait for Enter
    def test_one_arrow_does_not_save_attendance(self):
        page = self.page(scheme="light")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.day(page, errors)
        posts = self.watch_posts(page)
        box, name = self.present_lane(page)
        box.focus()
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(1500)
        self.assertEqual(posts, [])
        expect(box).to_have_class(re.compile(r"\bpending\b"))
        expect(page.locator("p.pick-note")).to_have_text(
            "Not saved yet. Press Enter to save Unplanned leave, or Esc to keep Present.")
        with page.expect_navigation():
            page.keyboard.press("Enter")
        page.wait_for_load_state("load")
        self.assertEqual(len(posts), 1)
        expect(page.locator(f'.tl-lane select.att[data-name="{name}"]')).to_have_value("Unplanned leave")
        self.assertEqual(errors, [])

    def test_escape_and_tab_put_attendance_back(self):
        page = self.page(scheme="light")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.day(page, errors)
        posts = self.watch_posts(page)
        box, _ = self.present_lane(page, skip=2)
        for leave in ("Escape", "Tab"):
            box.focus()
            page.keyboard.press("ArrowDown")
            expect(page.locator("p.pick-note")).to_have_count(1)
            page.keyboard.press(leave)
            page.wait_for_timeout(800)
            expect(box).to_have_value("Present")
            expect(page.locator("p.pick-note")).to_have_count(0)
            expect(box).not_to_have_class(re.compile(r"\bpending\b"))
        self.assertEqual(posts, [])
        self.assertEqual(errors, [])

    def test_an_open_list_saves_with_one_enter(self):
        """Review focus 1: a list opened from the keyboard (Alt+Down, Space) and closed with Enter saves once, with no
        second Enter; the wait for Enter is only for arrows on a closed list."""
        for opener in ("Alt+ArrowDown", "Space"):
            page = self.page(scheme="light")
            self.sign_in(page)
            self.day(page, [])
            posts = self.watch_posts(page)
            box, name = self.present_lane(page, skip=6)
            box.focus()
            page.keyboard.press(opener)
            page.keyboard.press("ArrowDown")
            with page.expect_navigation():
                page.keyboard.press("Enter")
            page.wait_for_load_state("load")
            self.assertEqual(len(posts), 1, opener)
            expect(page.locator(f'.tl-lane select.att[data-name="{name}"]')).to_have_value("Unplanned leave")

    def test_a_mouse_pick_still_saves_at_once(self):
        page = self.page(scheme="light")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.day(page, errors)
        posts = self.watch_posts(page)
        box, name = self.present_lane(page, skip=4)
        with page.expect_navigation():
            box.select_option("Sick")
        page.wait_for_load_state("load")
        self.assertEqual(len(posts), 1)
        expect(page.locator(f'.tl-lane select.att[data-name="{name}"]')).to_have_value("Sick")

    def test_one_arrow_does_not_change_the_measure(self):
        page = self.page(scheme="light")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.day(page, errors)
        before = page.url
        pick = page.locator("select[name=measure][data-autosubmit]")
        second = pick.locator("option").nth(1).inner_text()
        pick.focus()
        page.keyboard.press("ArrowDown")
        page.wait_for_timeout(1500)
        self.assertEqual(page.url, before)
        expect(page.locator("p.pick-note")).to_have_text(f"Press Enter to show {second}, or Esc to go back.")
        with page.expect_navigation():
            page.keyboard.press("Enter")
        self.assertIn("measure=sl", page.url)

    # ---------------------------------------------------------------- Task 5: Home keeps a form in use
    def home_with_a_clock(self):
        """Home, with the page's timers on a clock the test moves; returns the page and its count of later loads."""
        page = self.page(scheme="light")
        self.sign_in(page)
        page.clock.install()
        page.goto(self.base + "/")
        page.wait_for_load_state("load")
        expect(page.locator(".now .ring")).to_have_count(1)
        loads = []
        page.on("load", lambda: loads.append(page.url))
        return page, loads

    def touch_the_form(self, page):
        page.locator("input[name=kind][value=ready]").check()
        page.locator("#newrun input[type=file]").set_input_files(str(self.dir / "ready.xlsx"))

    def test_home_does_not_reload_over_a_form_in_use(self):
        page, loads = self.home_with_a_clock()
        self.touch_the_form(page)
        page.clock.run_for(65000)
        page.wait_for_timeout(1500)
        self.assertEqual(loads, [])
        expect(page.locator("input[name=kind][value=ready]")).to_be_checked()
        self.assertEqual(page.evaluate("document.querySelector('#newrun input[type=file]').files[0].name"), "ready.xlsx")
        expect(page.locator("#newrun form p.paused")).to_have_text(
            "Updates paused while you fill in this form. They start again when you submit it.")

    def test_home_still_refreshes_when_the_form_is_untouched(self):
        page, loads = self.home_with_a_clock()
        with page.expect_event("load"):
            page.clock.run_for(31000)
        page.wait_for_timeout(800)
        self.assertEqual(len(loads), 1)
        expect(page.locator("#newrun form p.paused")).to_have_count(0)

    # ---------------------------------------------------------------- Phase AY: open pages ask whether they changed
    def watching(self, url):
        self.app.extensions["live"]._kept.clear()  # a stamp is kept for 10 s: one from the test before would still be there
        page = self.page()
        self.sign_in(page)
        page.clock.install()
        page.goto(self.base + url)
        page.wait_for_load_state("load")
        loads = []
        page.on("load", lambda: loads.append(page.url))
        return page, loads

    def change_a_break(self):
        import json
        row = self.app.extensions["days"].version(self.key, self.sunday)[0]
        week = json.loads(row["week"])
        first = next(b for b in week["breaks"] if b["day"] == "Sun")
        h, m = map(int, first["start"].split(":"))
        first["start"] = f"{(h * 60 + m + 15) // 60 % 24:02d}:{(h * 60 + m + 15) % 60:02d}"
        self.store.update_schedule(row["id"], week=json.dumps(week))
        self.addCleanup(self.store.update_schedule, row["id"], week=row["week"])
        self.app.extensions["days"]._pages.clear()
        self.app.extensions["live"]._kept.clear()

    def test_a_read_only_page_reloads_by_itself_after_a_change_and_not_before(self):
        page, loads = self.watching(f"/overview?program={self.q}&date={self.sunday.isoformat()}")
        page.clock.run_for(65000)
        page.wait_for_timeout(800)
        self.assertEqual(loads, [])  # nothing changed: nothing reloads
        self.change_a_break()
        with page.expect_event("load"):
            page.clock.run_for(36000)
        self.assertEqual(len(loads), 1)

    def test_the_rta_day_shows_a_bar_after_a_change_and_never_reloads(self):
        page, loads = self.watching(f"/day?program={self.q}&date={self.sunday.isoformat()}")
        expect(page.locator(".live-bar")).to_have_count(0)
        self.change_a_break()
        page.clock.run_for(36000)
        # re-pinned in Phase BA: the message floats at the bottom of the window ("This page is out of date.", Refresh, Hide)
        expect(page.locator(".live-bar")).to_contain_text("This page is out of date.", timeout=30000)  # the answer comes in real time: the day is built again
        expect(page.locator(".live-bar button.act")).to_have_text("Refresh")
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.live-bar')).position"), "fixed")
        page.locator(".live-bar button.x").click()
        expect(page.locator(".live-bar")).not_to_have_class(re.compile(r"\bon\b"))  # Hide keeps it out of the way
        page.clock.run_for(90000)
        page.wait_for_timeout(500)
        self.assertEqual(loads, [])
        self.assertEqual(page.locator(".live-bar").count(), 1)

    def test_a_read_only_page_with_a_field_in_use_gets_the_bar_not_a_reload(self):
        page, loads = self.watching(f"/overview?program={self.q}&date={self.sunday.isoformat()}")
        page.evaluate("document.dispatchEvent(new Event('input'))")  # somebody typed in a field
        self.change_a_break()
        page.clock.run_for(36000)
        expect(page.locator(".live-bar")).to_have_count(1, timeout=30000)
        self.assertEqual(loads, [])

    def test_a_finished_run_says_so_without_reloading(self):
        page, loads = self.home_with_a_clock()
        self.touch_the_form(page)
        self.store.update_run(self.running, status="DONE")
        self.addCleanup(self.store.update_run, self.running, status="RUNNING")
        page.clock.run_for(31000)
        expect(page.locator(".now")).to_contain_text("This schedule finished.")
        expect(page.locator(".now a", has_text="Open it")).to_have_attribute("href", f"/runs/{self.running}")
        self.assertEqual(loads, [])
        self.assertEqual(page.evaluate("document.querySelector('#newrun input[type=file]').files.length"), 1)

    # ---------------------------------------------------------------- Task 6: colour means state; layout fixes
    def look(self, name, width=1280):
        """A signed-in page in one look: night, day (the device's) or day picked with the switch on a dark device."""
        page = self.page(width=width, scheme="light" if name == "day" else "dark")
        self.sign_in(page)
        # re-pinned in Phase BA: the look control names the three looks (the old single toggle is gone); "picked" is Tide chosen on a
        # dark device, "draft" is Drafting table
        for wanted, value in (("picked", "light"), ("draft", "draft")):
            if name == wanted:
                with page.expect_navigation():
                    page.locator(f'button.look[data-look="{value}"]').click()
                self.assertEqual(page.evaluate("document.documentElement.dataset.theme"), value)
        return page

    def test_rendered_pairs_pass_in_both_looks(self):
        """The Phase Y pairs as the browser draws them (computed colours, see-through panels laid over the page)."""
        q, s = self.q, self.sunday.isoformat()
        # Phase AH: the owner (2026-10-15) had the Weeks grid coloured by the week's target instead of a fixed 90%; this
        # workbook's own target is 100%, which has no amber band, so the week is set to 90% to keep amber cells to measure
        owner = next(u["id"] for u in self.store.list_users() if u["username"] == "omar")
        self.store.set_interval_target(self.key, s, 90, owner)
        checks = [  # page, elements, what is measured, the least contrast
            (f"/day?program={q}&date={s}", "[data-day] .tc.ok", "text", 4.5),
            (f"/day?program={q}&date={s}&view=board", "[data-day] .chip small", "text", 4.5),
            (f"/week?program={q}&week={s}", ".wk.over", "text", 4.5),
            (f"/week?program={q}&week={s}", ".wk.over small", "text", 4.5),
            (f"/schedules/{self.version}/breaks", ".bp-strip .ok", "text", 4.5),
            (f"/runs/{self.run_id}", "main input[type=text], main select", "edge", 3.0),
            (f"/week?program={q}&week={s}", ".wk.covered", "fill", 3.0),
            (f"/week?program={q}&week={s}", ".wk.short", "fill", 3.0),
        ]
        for name in ("night", "day", "picked", "draft"):
            page = self.look(name)
            for url, selector, what, least in checks:
                page.goto(self.base + url)
                page.wait_for_load_state("load")
                if selector == ".wk.short":
                    # Phase AX re-pin: with the breaks spread over the quarter hours this fixture week has no interval between the
                    # target and 100% any more (measured: 134 cells over, 34 covered, none short at any target), so the
                    # stylesheet's amber fill is measured on a cell of that class laid in the grid beside the real ones
                    page.evaluate("""() => { const c = document.querySelector('td.wk.covered');
                        if (c && !document.querySelector('td.wk.short')) { const k = c.cloneNode(true); k.className = 'wk short'; c.parentNode.appendChild(k); } }""")
                pairs = page.evaluate(PAIRS_JS, [selector, what])
                self.assertTrue(pairs, f"{name}: nothing matched {selector} on {url}")
                low = sorted({round(contrast(fg, bg), 2) for fg, bg in pairs if contrast(fg, bg) < least})
                self.assertEqual(low, [], f"{name}: {selector} ({what}) on {url}")
            page.goto(self.base + f"/week?program={q}&week={s}")
            link, teal = page.evaluate("[getComputedStyle(document.querySelector('main p a, main td a, main li a')).color,"
                                       " getComputedStyle(document.documentElement).getPropertyValue('--covered')]")
            (l_c, l_h), (_, t_h) = oklch(parse_colour(link)[:3]), oklch(parse_colour(teal)[:3])
            apart = min(abs(l_h - t_h), 360 - abs(l_h - t_h))
            self.assertTrue(l_c < 0.03 or apart >= 15, f"{name}: links ({link}) wear the covered teal ({teal})")

    def test_ticks_are_ink_and_every_field_has_an_edge(self):
        """Proposal.css made every checkbox and radio ink and gave time fields and text areas the field edge too."""
        for name in ("night", "day"):
            page = self.look(name)
            for url, selector, prop, token in (("/exports", "main input[type=checkbox]", "accentColor", "--action"),
                                               ("/", "main input[type=radio]", "accentColor", "--action"),
                                               (f"/schedules/{self.version}/breaks", "main input[type=time]", "borderTopColor", "--edge"),
                                               (f"/setup/with?program={self.q}", "main textarea", "borderTopColor", "--edge")):
                page.goto(self.base + url)
                page.wait_for_load_state("load")
                got = page.evaluate("""([sel, prop, token]) => {
                  const probe = document.createElement('i'); probe.style.color = `var(${token})`; document.body.append(probe);
                  const want = getComputedStyle(probe).color; probe.remove();
                  return [...document.querySelectorAll(sel)].map(el => [getComputedStyle(el)[prop], want]);
                }""", [selector, prop, token])
                self.assertTrue(got, f"{name}: nothing matched {selector} on {url}")
                self.assertEqual({g for g, _ in got}, {got[0][1]}, f"{name}: {selector} {prop} on {url}")

    def test_focus_never_hides_under_the_top_bar(self):
        for width in (1280, 390):
            page = self.page(width=width, height=700, scheme="light")
            self.sign_in(page)
            page.goto(self.base + f"/runs/{self.run_id}/schedules")
            page.wait_for_load_state("load")
            page.keyboard.press("Tab")  # a keyboard user
            page.evaluate("""() => {
              const cells = [...document.querySelectorAll('button.ed')], target = cells[40], next = cells[41];
              window.scrollTo(0, window.scrollY + target.getBoundingClientRect().top - 10);  // on screen, behind the bar
              next.focus({ preventScroll: true });
            }""")
            page.keyboard.press("Shift+Tab")
            page.wait_for_timeout(400)
            top, bar = page.evaluate("[document.activeElement.getBoundingClientRect().top,"
                                     " document.querySelector('header.top').getBoundingClientRect().bottom]")
            self.assertGreaterEqual(top, bar, f"{width} px wide: the focused cell is under the top bar")

    def test_focus_clears_a_top_bar_that_wraps(self):
        """A long name wraps the top bar to two rows on a narrow desktop (83 px at 960 wide); focus still clears it."""
        page = self.page(width=960, height=700, scheme="light")
        self.sign_in(page)
        page.goto(self.base + f"/runs/{self.run_id}/schedules")
        page.wait_for_load_state("load")
        # Re-pinned (Phase BN, 2026-11-12): the name now sits in the account menu's summary, no longer in a span.who.
        # The contract measured here is the same: a long name wraps the bar and focus still clears it.
        page.evaluate("document.querySelector('header.top details.acct > summary').textContent ="
                      " 'Abdelrahman Mohamed Abdelaziz Elsayed Ibrahim, supervisor'")
        page.wait_for_timeout(300)
        self.assertGreater(page.evaluate("document.querySelector('header.top').getBoundingClientRect().height"), 72)
        page.keyboard.press("Tab")
        page.evaluate("""() => {  // the cell's top 8 px under the bar's lower edge: past a fixed padding, still covered
          const cells = [...document.querySelectorAll('button.ed')], target = cells[40], next = cells[41];
          const bar = document.querySelector('header.top').getBoundingClientRect().bottom;
          window.scrollTo(0, window.scrollY + target.getBoundingClientRect().top - (bar - 8));
          next.focus({ preventScroll: true });
        }""")
        page.keyboard.press("Shift+Tab")
        page.wait_for_timeout(400)
        top, bar = page.evaluate("[document.activeElement.getBoundingClientRect().top,"
                                 " document.querySelector('header.top').getBoundingClientRect().bottom]")
        self.assertGreaterEqual(top, bar)

    def test_a_focused_break_shows_its_ring(self):
        for name in ("night", "day"):
            page = self.look(name)
            self.day(page, [])
            brk = page.locator("[data-day] rect.brk").first
            brk.focus()
            page.keyboard.press("Shift+Tab")
            page.keyboard.press("Tab")  # reached with the keyboard, so :focus-visible holds
            style = page.evaluate("""() => { const s = getComputedStyle(document.activeElement);
              return [document.activeElement.tagName, s.outlineStyle, s.outlineWidth, s.outlineColor,
                      getComputedStyle(document.documentElement).getPropertyValue('--action')]; }""")
            tag, outline, width, colour, action = style
            self.assertEqual(tag.lower(), "rect")
            self.assertEqual((outline, width), ("solid", "2px"), name)
            self.assertEqual(parse_colour(colour)[:3], parse_colour(action)[:3], name)

    def test_names_fit_on_a_phone(self):
        page = self.page(width=320, height=700, scheme="light")
        self.sign_in(page)
        self.day(page, [])
        cut = page.evaluate("[...document.querySelectorAll('[data-day] .tl-who b')]"
                            ".filter(b => b.scrollWidth > b.clientWidth).map(b => b.textContent)")
        self.assertEqual(cut, [])
        sizes = page.evaluate("[...document.querySelectorAll('[data-day] select.att')].map(s => parseFloat(getComputedStyle(s).fontSize))")
        self.assertTrue(sizes)
        self.assertGreaterEqual(min(sizes), 16)

    # ---------------------------------------------------------------- Task 7: the screens for the report
    def test_phase_xy_screens(self):
        errors = []
        q, s = self.q, self.sunday.isoformat()
        shots = [  # look, width, url, file, what to show (None: the screen)
            ("night", 1280, "/", "home_night.png", None),
            ("day", 1280, f"/day?program={q}&date={s}", "rta_timeline_day.png", "section:has(#floor-h)"),
            ("night", 1280, f"/day?program={q}&date={s}", "rta_timeline_night.png", "section:has(#floor-h)"),
            ("day", 1280, f"/day?program={q}&date={s}&view=board", "board_day.png", "section:has(#board-h)"),
            ("day", 1280, f"/week?program={q}&week={s}", "week_day.png", None),
            ("night", 1280, f"/runs/{self.run_id}/schedules", "editor_night.png", None),
            ("day", 1280, "/exports", "exports_day.png", None),
        ]
        for look, width, url, name, part in shots:
            page = self.look(look, width=width)
            page.on("pageerror", lambda e: errors.append(str(e)))
            self.go(page, url, errors)
            page.wait_for_timeout(500)
            if part:
                page.locator(part).first.screenshot(path=str(XY_SCREENS / name))
            else:
                page.screenshot(path=str(XY_SCREENS / name))
        # a program the planner does not have: the page says why and who can fix it
        page = self.page(scheme="light")
        self.sign_in(page, "agent", "Agent-pass-123")
        page.goto(self.base + f"/day?program={q}")
        expect(page.locator("main h1")).to_contain_text("is not one of your programs")
        page.screenshot(path=str(XY_SCREENS / "not_your_program.png"))
        # removing a department asks first
        page = self.look("day")
        self.go(page, f"/setup/with?program={q}", errors)
        add = page.locator("form.wl-add").first
        add.get_by_label("Department").fill("Quality")
        add.get_by_label("Name").fill("Associate 090")
        add.get_by_role("button", name="Add").click()
        page.wait_for_load_state("load")
        page.get_by_role("link", name="Remove the department and its people").first.click()
        page.wait_for_load_state("load")
        expect(page.locator(".check-save h2")).to_contain_text("Remove Quality and its 1 person?")
        page.locator(".check-save").screenshot(path=str(XY_SCREENS / "remove_department_check.png"))
        # the skip link, the first stop for a keyboard
        page = self.look("night")
        self.go(page, "/", errors)
        page.keyboard.press("Tab")
        expect(page.locator("a.skip")).to_be_focused()
        page.screenshot(path=str(XY_SCREENS / "skip_link.png"), clip={"x": 0, "y": 0, "width": 640, "height": 160})
        # a phone: whole names on the timeline
        phone = self.page(width=390, height=844, scheme="dark")
        self.sign_in(phone)
        self.go(phone, f"/day?program={q}&date={s}", errors)
        phone.locator(".tl-lane").first.scroll_into_view_if_needed()
        phone.wait_for_timeout(400)
        phone.screenshot(path=str(XY_SCREENS / "phone_timeline.png"))
        self.assertEqual(errors, [])


Z_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_z" / "screens"


class ThePhaseZInTheBrowser(unittest.TestCase):
    """Phase Z (the owner approved samples 01 to 05): a week's schedules in one list, channel needs added to a
    schedule, and today's achievement on the RTA, in a real browser. This week has two uploads for SAKS, NMG Tier 2:
    week.xlsx (breaks planned automatically, in use) and week_v2.xlsx (not in use)."""

    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    go = ThePhaseRInTheBrowser.go

    @classmethod
    def setUpClass(cls):
        import io
        import shutil
        from datetime import datetime, timedelta

        from webapp.clock import EGYPT
        from webapp.programs import ProgramBook
        from webapp.tests.test_ready import make_ready
        from webapp.tests.test_runs import sign_in as client_sign_in, token, wait
        cls.dir = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        # the server's day: Egypt time on Cairo's clock, UTC+2 in winter (re-pinned 2026-10-14 from a fixed UTC+3)
        cls.today = datetime.now(EGYPT).date()
        cls.sunday = cls.today - timedelta(days=(cls.today.weekday() + 1) % 7)
        ready = make_ready(cls.dir / "ready.xlsx")
        cls.app, cls.store, _, _ = make_app(VALIDATOR_ROOT=str(REPO))
        cls.store.add_user("omar", "Omar Mokhtar", "Owner-pass-123", is_admin=True, must_change=False)
        programs = ProgramBook(cls.store)
        cls.key = programs.add_lob(programs.add_program("SAKS"), "NMG Tier 2")
        cls.q = cls.key.replace(" ", "+")
        cls.client = client = client_sign_in(cls.app, "omar", "Owner-pass-123")
        runs = []
        for name in ("week.xlsx", "week_v2.xlsx"):
            client.post("/runs", data={"csrf_token": token(client), "kind": "ready", "mode": "QUICK",
                                       "program": cls.key, "week_start": cls.sunday.isoformat(),
                                       "workbook": (io.BytesIO(ready.read_bytes()), name)},
                        content_type="multipart/form-data")
            runs.append(cls.store.list_runs()[0]["id"])
            wait(cls.store, runs[-1], statuses=("DONE", "REJECTED", "FAILED"))
            if name == "week.xlsx":
                first = cls.app.extensions["schedules"].versions(runs[-1])[-1]["id"]
                client.post(f"/schedules/{first}/auto-breaks", data={"csrf_token": token(client), "use": "1"})
        cls.run_id, cls.other = runs
        client.post("/week/target", data={"csrf_token": token(client), "program": cls.key,
                                          "week": cls.sunday.isoformat(), "target": "90"})
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        cls.browser = cls.pw.chromium.launch(**launch)
        Z_SCREENS.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()

    # ---------------------------------------------------------------- Task 6: today's achievement
    def test_the_now_mark_sits_at_the_current_time(self):
        page = self.page(width=1280, height=900)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, f"/day?program={self.q}&date={self.today.isoformat()}", errors)
        expect(page.get_by_role("heading", name="Today's achievement")).to_be_visible()
        mark = page.locator(".achv-now")
        expect(mark).to_be_visible()
        strip = page.locator(".achv-strip").bounding_box()
        line = mark.bounding_box()
        minutes = int(page.locator(".achv-strip").get_attribute("data-now"))
        at = (line["x"] + line["width"] / 2 - strip["x"]) / strip["width"]
        self.assertAlmostEqual(at, minutes / 1440, delta=0.01)
        from datetime import timedelta
        other = self.sunday if self.today != self.sunday else self.sunday + timedelta(days=1)  # same week, not today
        self.go(page, f"/day?program={self.q}&date={other.isoformat()}", errors)
        expect(page.get_by_role("heading", name=f"Achievement on {other:%a %d %b}")).to_be_visible()
        expect(page.locator(".achv-now")).to_have_count(0)
        self.assertEqual(errors, [])

    # ---------------------------------------------------------------- Task 7: the screens
    def test_phase_z_screens(self):
        from webapp.tests.test_channel_needs import filled
        page = self.page(width=1440, height=900)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        day = self.today.isoformat()
        # Home follows the picked program and the schedule in use; the Runs table tags both uploads
        self.go(page, f"/?program={self.q}", errors)
        expect(page.locator("#latest-h")).to_contain_text("In use for the week of")
        expect(page.locator("table.runs .wl-tag.use")).to_have_count(1)
        expect(page.locator("table.runs .wl-tag.off")).to_have_count(1)
        page.screenshot(path=str(Z_SCREENS / "home_in_use.png"))
        # the week's schedules, from the one not in use
        self.go(page, f"/runs/{self.other}/schedules", errors)
        listed = page.locator("#week-list")
        expect(listed).to_contain_text("Schedules for the week of")
        expect(listed.get_by_role("button", name="Set in use")).to_be_visible()
        page.screenshot(path=str(Z_SCREENS / "schedules_week_list.png"))
        # its Channels panel: three steps, the workbook made for the week, then the needs added
        panel = page.locator("#channels")
        expect(panel).to_contain_text("This schedule has no channel needs yet")
        panel.scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        panel.screenshot(path=str(Z_SCREENS / "channels_three_steps.png"))
        with page.expect_download() as got:
            panel.get_by_role("link", name="Download channel needs (.xlsx)").click()
        self.assertTrue(got.value.suggested_filename.startswith("Channel_needs_SAKS_NMG_Tier_2_"))
        panel.get_by_label("Channel needs workbook (.xlsx)").set_input_files(str(filled(self.dir / "needs.xlsx")))
        panel.get_by_role("button", name="Add channel needs").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash").first).to_contain_text("Channel needs added to week_v2.xlsx")
        expect(page.locator("#channels")).to_contain_text("From channel needs added on")
        expect(page.locator(".actions").get_by_role("link", name="Plan channels")).to_be_visible()
        page.locator("#channels").scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        page.locator("#channels").screenshot(path=str(Z_SCREENS / "channels_added.png"))
        # Associate channels says where the needs go
        self.go(page, f"/setup/channels?program={self.q}", errors)
        expect(page.locator(".ch-point")).to_contain_text("open Schedules, then Channels")
        page.screenshot(path=str(Z_SCREENS / "associate_channels_pointer.png"))
        # the Week page links to the other schedule and to the list
        self.go(page, f"/week?program={self.q}&week={self.sunday.isoformat()}", errors)
        # Re-pinned in Phase AA (2026-10-10): approved sample 04 replaced the "See both schedules" sentence with the
        # Week page's Schedule switch, which opens the other schedule and the week's comparison.
        expect(page.get_by_role("group", name="Schedule shown").get_by_role("link", name="week_v2.xlsx")).to_be_visible()
        expect(page.get_by_role("link", name="Compare the week's schedules")).to_be_visible()
        page.screenshot(path=str(Z_SCREENS / "week_page_links.png"))
        # today's achievement on the RTA: the Timeline, then the Interval board, night and day looks
        self.go(page, f"/day?program={self.q}&date={day}", errors)
        expect(page.locator(".achv-now")).to_be_visible()
        expect(page.locator(".tl-row").nth(1)).to_contain_text("Achieved (target 90%)")
        page.screenshot(path=str(Z_SCREENS / "rta_today_achievement.png"))
        self.go(page, f"/day?program={self.q}&date={day}&view=board", errors)
        expect(page.locator(".rb-head")).to_contain_text("Cover (target 90%)")
        expect(page.locator(".rb-c small.ok, .rb-c small.below").first).to_be_visible()
        page.locator(".rb-head").scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        page.screenshot(path=str(Z_SCREENS / "rta_board_at_target.png"))
        light = self.page(width=1440, height=900, scheme="light")
        light.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(light)
        self.go(light, f"/day?program={self.q}&date={day}", errors)
        light.locator(".achv").screenshot(path=str(Z_SCREENS / "rta_today_achievement_day_look.png"))
        # a phone: the block and the schedules list fit without sideways scroll
        phone = self.page(width=390, height=844)
        phone.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(phone)
        for url in (f"/day?program={self.q}&date={day}", f"/runs/{self.other}/schedules",
                    f"/runs/{self.run_id}/schedules"):  # the Channels panel with needs added, then its three steps
            self.go(phone, url, errors)
            self.assertLessEqual(phone.evaluate("document.documentElement.scrollWidth"), 390, url)
        narrow = self.page(width=320, height=700)
        self.sign_in(narrow)
        self.go(narrow, f"/runs/{self.run_id}/schedules", errors)
        self.assertLessEqual(narrow.evaluate("document.documentElement.scrollWidth"), 320)
        self.go(phone, f"/day?program={self.q}&date={day}", errors)
        phone.locator(".achv").scroll_into_view_if_needed()
        phone.wait_for_timeout(300)
        phone.screenshot(path=str(Z_SCREENS / "phone_rta_achievement.png"))
        self.assertEqual(errors, [])


AA_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_aa" / "screens"
BV_SCREENS = REPO / "evidence" / "phase_bv" / "screens"
BW_SCREENS = REPO / "evidence" / "phase_bw" / "screens"
BX_SCREENS = REPO / "evidence" / "phase_bx" / "screens"
BY_SCREENS = REPO / "evidence" / "phase_by" / "screens"
CA_SCREENS = REPO / "evidence" / "phase_ca" / "screens"
CC_SCREENS = REPO / "evidence" / "phase_cc" / "screens"


class ThePhaseAAInTheBrowser(unittest.TestCase):
    """Phase AA (the owner approved samples 01 to 04): overtime before or after the shift, deleting a schedule that is
    not needed, the Schedules page by week, and the Week page's schedule switch, in a real browser. This week for
    SAKS, NMG Tier 2 has week.xlsx (breaks planned, in use), week_v2.xlsx and week_v3.xlsx; next week has one."""

    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    go = ThePhaseRInTheBrowser.go

    @classmethod
    def setUpClass(cls):
        import io
        import shutil
        from datetime import datetime, timedelta

        from webapp.clock import EGYPT
        from webapp.programs import ProgramBook
        from webapp.tests.test_ready import make_ready
        from webapp.tests.test_runs import sign_in as client_sign_in, token, wait
        cls.dir = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        today = datetime.now(EGYPT).date()
        cls.sunday = today - timedelta(days=(today.weekday() + 1) % 7)
        cls.wed = cls.sunday + timedelta(days=3)
        ready = make_ready(cls.dir / "ready.xlsx")
        cls.app, cls.store, _, _ = make_app(VALIDATOR_ROOT=str(REPO))
        cls.store.add_user("omar", "Omar Mokhtar", "Owner-pass-123", is_admin=True, must_change=False)
        programs = ProgramBook(cls.store)
        cls.key = programs.add_lob(programs.add_program("SAKS"), "NMG Tier 2")
        cls.q = cls.key.replace(" ", "+")
        client = client_sign_in(cls.app, "omar", "Owner-pass-123")
        runs = {}
        for name, week in (("week.xlsx", cls.sunday), ("week_v2.xlsx", cls.sunday), ("week_v3.xlsx", cls.sunday),
                           ("week_next.xlsx", cls.sunday + timedelta(days=7))):
            client.post("/runs", data={"csrf_token": token(client), "kind": "ready", "mode": "QUICK",
                                       "program": cls.key, "week_start": week.isoformat(),
                                       "workbook": (io.BytesIO(ready.read_bytes()), name)},
                        content_type="multipart/form-data")
            runs[name] = cls.store.list_runs()[0]["id"]
            wait(cls.store, runs[name], statuses=("DONE", "REJECTED", "FAILED"))
        first = cls.app.extensions["schedules"].versions(runs["week.xlsx"])[-1]["id"]
        client.post(f"/schedules/{first}/auto-breaks", data={"csrf_token": token(client), "use": "1"})
        cls.runs = runs
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        cls.browser = cls.pw.chromium.launch(**launch)
        AA_SCREENS.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()

    def test_overtime_before_or_after_the_shift(self):
        page = self.page(width=1280, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, f"/day?program={self.q}&date={self.wed.isoformat()}&view=board&add=480&person=Associate+021",
                errors)
        dialog = page.locator("#add-dialog")
        dialog.get_by_label("Overtime").check()
        expect(dialog.locator("[data-from-label]")).to_be_hidden()
        expect(dialog.locator("[data-ot-shift]")).to_have_text("Associate 021's shift today: 08:00 to 17:00.")
        expect(dialog.locator("[data-ot-time=before]")).to_have_text("07:00 to 08:00")
        dialog.locator("select[name=minutes]").select_option("30")
        expect(dialog.locator("[data-ot-time=before]")).to_have_text("07:30 to 08:00")
        dialog.get_by_label("After the shift").check()
        expect(dialog.locator("[data-ot-time=after]")).to_have_text("17:00 to 17:30")
        expect(dialog.locator("[data-effect]")).to_contain_text("Overtime 17:00 to 17:30")
        dialog.screenshot(path=str(AA_SCREENS / "overtime_before_or_after.png"))
        dialog.get_by_role("button", name="Add overtime").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash").first).to_contain_text("Recorded: Associate 021, Overtime 17:00 to 17:30.")
        self.assertEqual(errors, [])

    def test_phase_bv_overtime_lengths_past_four_hours(self):
        # Phase BV (owner, 2026-11-23: "make it unlimited with warnings"): 5 to 16 hours for overtime only, and the preview says the warning
        page = self.page(width=1280, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, f"/day?program={self.q}&date={self.wed.isoformat()}&view=board&add=480&person=Associate+021", errors)
        dialog = page.locator("#add-dialog")
        long = dialog.locator('select[name=minutes] option[value="360"]')
        dialog.get_by_label("Break", exact=True).check()
        expect(long).to_have_attribute("disabled", "")      # (a hidden <option> is not read as disabled by to_be_disabled)
        dialog.get_by_label("Overtime").check()
        expect(long).not_to_have_attribute("disabled", "")
        dialog.locator("select[name=minutes]").select_option("360")
        dialog.get_by_label("Before the shift").check()
        expect(dialog.locator("[data-ot-time=before]")).to_have_text("02:00 to 08:00")
        expect(dialog.locator("[data-effect]")).to_contain_text("6 hours of overtime, more than 4")
        BV_SCREENS.mkdir(parents=True, exist_ok=True)
        dialog.screenshot(path=str(BV_SCREENS / "overtime_six_hours.png"))
        dialog.get_by_label("Break", exact=True).check()
        self.assertNotEqual(dialog.locator("select[name=minutes]").input_value(), "360")
        self.assertEqual(errors, [])

    def test_phase_bw_days_off_tab(self):
        # Phase BW (owner, 2026-11-23: a tab "for all available off days for that day in order to cancel any of them")
        BW_SCREENS.mkdir(parents=True, exist_ok=True)
        for width, name in ((1440, "desktop"), (390, "phone")):
            page = self.page(width=width, height=900)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            self.sign_in(page)
            self.go(page, f"/day?program={self.q}&date={self.wed.isoformat()}&view=daysoff", errors)
            expect(page.get_by_role("navigation", name="Views").get_by_role("link", name="Days off")).to_have_attribute("aria-current", "page")
            expect(page.get_by_role("heading", name="Days off")).to_be_visible()
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth - window.innerWidth"), 1, name)
            page.screenshot(path=str(BW_SCREENS / f"days_off_{name}.png"), full_page=True)
            self.assertEqual(errors, [])
        row = page.locator("table.adh-t tbody tr").first
        who = row.locator("input[name=associate]").get_attribute("value")   # the heading also holds the team manager (Phase BX/BZ)
        row.locator("select[name=shift]").select_option(index=1)
        row.get_by_role("button", name="Cancel day off").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash").first).to_contain_text(f"Recorded: {who}, Day off cancelled")
        expect(page.locator("table.adh-t tbody th", has_text=who)).to_have_count(0)
        self.assertEqual(errors, [])

    def test_phase_bx_team_manager_filter(self):
        from webapp.programs import ProgramBook
        # Phase BX (owner, 2026-11-23): a filter by team manager under the shift starts, and the team manager in small text beside each name
        store = self.store
        pid = ProgramBook(store).unit(self.key)["program"]["id"]
        lanes = [l["name"] for l in self.app.extensions["days"].page(self.key, self.wed)["view"]["lanes"]]
        if not any(u["username"] == "bx_tm01" for u in store.list_users()):
            for k, (tm_name, names) in enumerate((("Team Manager 01", lanes[:4]), ("Team Manager 02", lanes[4:7]))):
                tm = store.add_user(f"bx_tm0{k + 1}", tm_name, "Made-up-pass-123", must_change=False)
                store.update_user(tm, is_team_manager=1)
                store.set_user_programs(tm, [pid])
                for i, name in enumerate(names):
                    uid = store.add_user(f"bx_a{k}{i}", name, "Made-up-pass-123", must_change=False)
                    store.update_user(uid, is_associate=1, roster_name=name, team_manager_id=tm)
                    store.set_user_programs(uid, [pid])
        BX_SCREENS.mkdir(parents=True, exist_ok=True)
        for width, name in ((1440, "desktop"), (390, "phone")):
            page = self.page(width=width, height=1100)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            self.sign_in(page)
            self.go(page, f"/day?program={self.q}&date={self.wed.isoformat()}", errors)
            bar = page.get_by_role("group", name="Filter by team manager")
            expect(bar.get_by_role("link", name="Team Manager 01")).to_be_visible()
            expect(page.locator(".tl-who .tl-tm", has_text="Team Manager 02").first).to_be_visible()
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth - window.innerWidth"), 1, name)
            page.locator("#floor-h").scroll_into_view_if_needed()
            page.screenshot(path=str(BX_SCREENS / f"team_filter_{name}.png"))
            page.locator(".tl-scroll").screenshot(path=str(BX_SCREENS / f"team_rows_{name}.png"))
            bar.get_by_role("link", name="Team Manager 01").click()
            page.wait_for_load_state("load")
            expect(page.locator(".tl-lane .tl-who")).to_have_count(4)
            expect(page.get_by_role("group", name="Filter by team manager").get_by_role("link", name="Team Manager 01")).to_have_attribute("aria-current", "true")
            self.assertEqual(errors, [])

    def test_phase_by_team_managers_sheet(self):
        # Phase BY (owner, 2026-11-23: "build the roster name to team manager sheet"): upload it on the Timeline, the filter and names follow
        import csv as _csv
        days = self.app.extensions["days"]
        lanes = [l["name"] for l in days.page(self.key, self.wed)["view"]["lanes"]]
        sheet = self.dir / "teams.csv"
        with open(sheet, "w", newline="") as f:
            _csv.writer(f).writerows([["Roster name", "Team manager"]] + [[n, "Team Lead C"] for n in lanes[8:12]])
        BY_SCREENS.mkdir(parents=True, exist_ok=True)
        page = self.page(width=1440, height=1100)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, f"/day?program={self.q}&date={self.wed.isoformat()}", errors)
        box = page.locator("details.team-sheet")
        box.locator("summary").click()
        box.locator("input[name=sheet]").set_input_files(str(sheet))
        box.screenshot(path=str(BY_SCREENS / "team_sheet_box.png"))
        box.get_by_role("button", name="Upload").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash").first).to_contain_text("Team managers sheet kept: 4 people, 1 team manager.")
        expect(page.get_by_role("group", name="Filter by team manager").get_by_role("link", name="Team Lead C")).to_be_visible()
        expect(page.locator(".tl-who .tl-tm", has_text="Team Lead C")).to_have_count(4)
        days.set_team_sheet(self.key, {})
        self.assertEqual(errors, [])

    def test_phase_ca_present_not_checked(self):
        # Phase CA (owner, 2026-11-23): "Not checked" with an amber edge until the RTA picks Present, on today and later days only, so the
        # page is today's (the schedule covers this week); a day before today shows Present as before (test_ca_present_unchecked)
        from datetime import datetime as _dt
        from zoneinfo import ZoneInfo
        today = _dt.now(ZoneInfo("Africa/Cairo")).date()
        page = self.page(width=1440, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, f"/day?program={self.q}&date={today.isoformat()}", errors)
        box = page.locator(".tl-lane select.att.unchecked").first
        expect(box.locator("option:checked")).to_have_text("Not checked")
        name, when = box.get_attribute("data-name"), box.get_attribute("data-date")   # the shift's own day (last night's shift: the day before)
        CA_SCREENS.mkdir(parents=True, exist_ok=True)
        page.locator(".tl-scroll").screenshot(path=str(CA_SCREENS / "present_not_checked.png"))
        with page.expect_navigation():
            box.select_option("Present")
        page.wait_for_load_state("load")
        mine = page.locator(f'.tl-lane select.att[data-name="{name}"]').first
        expect(mine).to_have_value("Present")
        expect(mine).not_to_have_class(re.compile(r"\bunchecked\b"))
        self.assertTrue(any(r["associate"] == name and r["status"] == "Present" for r in self.store.list_attendance(self.key, [when])))
        with self.store._db() as db:
            db.execute("delete from attendance where program = ? and associate = ?", (self.key, name))
        self.assertEqual(errors, [])

    def test_phase_cc_headcount(self):
        # Phase CC (owner, 2026-12-08: "track HC changes WoW and to be captured", "fancy easy use and tracking things accurately with emp id")
        CC_SCREENS.mkdir(parents=True, exist_ok=True)
        for width, name in ((1440, "desktop"), (390, "phone")):
            page = self.page(width=width, height=1000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            self.sign_in(page)
            self.go(page, f"/headcount?program={self.q}", errors)
            expect(page.get_by_role("heading", name="Headcount", exact=True)).to_be_visible()
            expect(page.locator('nav[aria-label="Main"] a[href^="/headcount"]')).to_have_attribute("aria-current", "page")  # folded away on a phone
            expect(page.locator(".hc-chart .hc-bar").first).to_be_visible()
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth - window.innerWidth"), 1, name)
            page.screenshot(path=str(CC_SCREENS / f"headcount_{name}.png"), full_page=True)
            page.get_by_label("Find a name or Emp ID").fill("Associate 001")
            page.get_by_role("button", name="Find").click()
            page.wait_for_load_state("load")
            expect(page.get_by_role("link", name="Show everyone")).to_be_visible()
            self.assertEqual(errors, [])

    def test_phase_aa_screens(self):
        page = self.page(width=1440, height=900)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        week = self.sunday.isoformat()
        # the menu's Schedules: the week picker and the week's schedules side by side
        self.go(page, f"/schedules?program={self.q}&week={week}", errors)
        expect(page.locator("nav.weekpick a[aria-current]")).to_contain_text("3 schedules")
        expect(page.locator("table.cmp thead th b")).to_have_count(3)
        expect(page.locator("table.cmp thead th b").first).to_have_text("week.xlsx")
        page.screenshot(path=str(AA_SCREENS / "schedules_by_week.png"), full_page=True)
        # the Week page's switch, then the other schedule's week with Set in use
        self.go(page, f"/week?program={self.q}&week={week}", errors)
        switch = page.get_by_role("group", name="Schedule shown")
        expect(switch.locator("a[aria-current]")).to_contain_text("week.xlsx")
        page.locator("div.phead").screenshot(path=str(AA_SCREENS / "week_switch.png"))
        switch.get_by_role("link", name="week_v2.xlsx").click()
        page.wait_for_load_state("load")
        expect(page.get_by_role("button", name="Set week_v2.xlsx in use")).to_be_visible()
        page.locator("div.phead").screenshot(path=str(AA_SCREENS / "week_switch_not_in_use.png"))
        # delete: the tick is required, then the week's page opens without it
        self.go(page, f"/runs/{self.runs['week_v3.xlsx']}/schedules#delete", errors)
        section = page.locator("#delete")
        section.scroll_into_view_if_needed()
        section.screenshot(path=str(AA_SCREENS / "delete_section.png"))
        section.get_by_role("button", name="Delete schedule").click()
        page.wait_for_timeout(400)
        self.assertIn(f"/runs/{self.runs['week_v3.xlsx']}/schedules", page.url)  # the browser asks for the tick
        self.assertIsNotNone(self.store.get_run(self.runs["week_v3.xlsx"]))
        section.locator("input[name=confirm]").check()
        section.get_by_role("button", name="Delete schedule").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash").first).to_contain_text("Deleted week_v3.xlsx and its 1 version.")
        expect(page.locator("table.cmp thead th b")).to_have_count(2)
        page.screenshot(path=str(AA_SCREENS / "after_delete.png"))
        # phones: no sideways scroll
        for width in (390, 320):
            phone = self.page(width=width, height=800)
            phone.on("pageerror", lambda e: errors.append(str(e)))
            self.sign_in(phone)
            for url in (f"/schedules?program={self.q}&week={week}", f"/week?program={self.q}&week={week}",
                        f"/runs/{self.runs['week_v2.xlsx']}/schedules"):
                self.go(phone, url, errors)
                self.assertLessEqual(phone.evaluate("document.documentElement.scrollWidth"), width, f"{width} {url}")
            if width == 390:
                self.go(phone, f"/schedules?program={self.q}&week={week}", errors)
                phone.screenshot(path=str(AA_SCREENS / "phone_schedules_by_week.png"))
        self.assertEqual(errors, [])


AB_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_ab" / "screens"


class ThePhaseABInTheBrowser(unittest.TestCase):
    """Phase AB (the owner approved samples 01 to 04 and said "Start the Teams/Slack notifications now"): the
    Notifications page, and RTA changes reaching a Slack group, in a real browser. The group is a fake that records
    what it receives; the link is a made-up Slack link."""

    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    go = ThePhaseRInTheBrowser.go
    SLACK = "https://hooks.slack.com/services/T0000/B0000/abcdEFGHijkl"

    @classmethod
    def setUpClass(cls):
        import io
        import shutil
        from datetime import datetime, timedelta

        from webapp.clock import EGYPT
        from webapp.programs import ProgramBook
        from webapp.tests.test_notify_sender import Group
        from webapp.tests.test_ready import make_ready
        from webapp.tests.test_runs import sign_in as client_sign_in, token, wait
        cls.dir = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        cls.today = datetime.now(EGYPT).date()
        sunday = cls.today - timedelta(days=(cls.today.weekday() + 1) % 7)
        ready = make_ready(cls.dir / "ready.xlsx")
        cls.group = Group()
        cls.app, cls.store, _, _ = make_app(VALIDATOR_ROOT=str(REPO), NOTIFY_THREAD=False, NOTIFY_TRANSPORT=cls.group)
        cls.store.add_user("omar", "Omar Mokhtar", "Owner-pass-123", is_admin=True, must_change=False)
        programs = ProgramBook(cls.store)
        cls.key = programs.add_lob(programs.add_program("SAKS"), "NMG Tier 2")
        cls.q = cls.key.replace(" ", "+")
        client = client_sign_in(cls.app, "omar", "Owner-pass-123")
        client.post("/runs", data={"csrf_token": token(client), "kind": "ready", "mode": "QUICK", "program": cls.key,
                                   "week_start": sunday.isoformat(),
                                   "workbook": (io.BytesIO(ready.read_bytes()), "week.xlsx")},
                    content_type="multipart/form-data")
        run = cls.store.list_runs()[0]["id"]
        wait(cls.store, run, statuses=("DONE", "REJECTED", "FAILED"))
        first = cls.app.extensions["schedules"].versions(run)[-1]["id"]
        client.post(f"/schedules/{first}/auto-breaks", data={"csrf_token": token(client), "use": "1"})
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        cls.browser = cls.pw.chromium.launch(**launch)
        AB_SCREENS.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()

    def move_a_break(self, page, errors, tick):
        """Open the first break of someone not moved yet, set the tick, move it 5 minutes later; the log line."""
        day = f"/day?program={self.q}&date={self.today.isoformat()}"
        done = {e["associate"] for e in self.store.list_day_log(self.key, self.today.isoformat())}
        for rect in page.locator(f'rect.brk[data-date="{self.today.isoformat()}"]').all():
            name = rect.get_attribute("data-name")
            if name in done:
                continue
            rect.focus()
            page.keyboard.press("Enter")
            dialog = page.locator("#break-dialog")
            expect(dialog).to_be_visible()
            box = dialog.locator("input[name=post]")
            expect(box).to_be_checked()
            if not tick:
                box.uncheck()
            dialog.locator("[data-step='5']").click()
            dialog.locator("[data-keep]").click()
            try:
                expect(page.locator("#daylog-h + ul.log")).to_contain_text(name, timeout=8000)
                page.wait_for_load_state("load")  # the reloaded page's script is attached
                return name
            except AssertionError:
                self.go(page, day, errors)
        self.fail("no break could be moved")

    def test_notifications_page_and_rta_posts(self):
        import time as clock
        page = self.page(width=1440, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        # the page before any link
        self.go(page, "/notifications", errors)
        expect(page.locator("h1")).to_have_text("Notifications")
        expect(page.locator("table.nf-lobs")).to_contain_text("No group link yet")
        page.screenshot(path=str(AB_SCREENS / "notifications_empty.png"), full_page=True)
        # save a Slack link: shown again only by its end
        page.fill("input[name=link]", self.SLACK)
        page.get_by_label("On", exact=False).first.check()
        page.get_by_role("button", name="Save").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash").first).to_have_text("Notifications saved for SAKS, NMG Tier 2.")
        expect(page.locator("#nf-link-said")).to_contain_text("Ends in …ijkl.")
        self.assertEqual(page.locator("input[name=link]").input_value(), "")
        self.assertNotIn("abcdEFGH", page.content())
        # the test message reaches the group, and says so
        page.get_by_role("button", name="Send test message").click()
        page.wait_for_load_state("load")
        expect(page.locator("p.flash").first).to_have_text("Test message posted to Slack.")
        expect(page.locator("table.nf-recent")).to_contain_text("Posted to Slack")
        self.assertEqual(self.group.calls[-1][0], self.SLACK)
        page.screenshot(path=str(AB_SCREENS / "notifications_saved.png"), full_page=True)
        # on the RTA: one break move posted, one left out with the tick
        day = f"/day?program={self.q}&date={self.today.isoformat()}"
        self.go(page, day, errors)
        posted = self.move_a_break(page, errors, tick=True)
        left = self.move_a_break(page, errors, tick=False)
        expect(page.locator("#daylog-h + ul.log .post-st.waiting").first).to_contain_text("Waiting: posts by")
        calls = len(self.group.calls)
        self.app.extensions["notifier"].run_once(clock.time() + 200)
        self.assertEqual(len(self.group.calls), calls + 1)
        sent = str(self.group.calls[-1][1])
        self.assertIn(posted, sent)
        self.assertNotIn(left, sent)
        self.go(page, day, errors)
        log = page.locator("#daylog-h + ul.log")
        expect(log.locator("li", has_text=posted).locator(".post-st.sent")).to_contain_text("Posted to Slack, ")
        expect(log.locator("li", has_text=left).locator(".post-st.skipped")).to_have_text(
            "Not posted: left out on the RTA")
        page.locator("section[aria-labelledby=daylog-h]").screenshot(path=str(AB_SCREENS / "changes_today.png"))
        # the break dialog with its tick
        page.locator(f'rect.brk[data-date="{self.today.isoformat()}"]').first.focus()
        page.keyboard.press("Enter")
        page.locator("#break-dialog").screenshot(path=str(AB_SCREENS / "break_dialog_tick.png"))
        page.locator("#break-dialog [data-cancel]").click()
        # the last post, as the group saw it
        self.go(page, "/notifications", errors)
        expect(page.locator("section.nf-last")).to_contain_text(posted)
        expect(page.locator("table.nf-lobs")).to_contain_text("Posted 1 change at")
        page.screenshot(path=str(AB_SCREENS / "notifications_last_post.png"), full_page=True)
        # phones: no sideways scroll
        for width in (390, 320):
            phone = self.page(width=width, height=800)
            phone.on("pageerror", lambda e: errors.append(str(e)))
            self.sign_in(phone)
            for url in ("/notifications", day):
                self.go(phone, url, errors)
                self.assertLessEqual(phone.evaluate("document.documentElement.scrollWidth"), width, f"{width} {url}")
            if width == 390:
                self.go(phone, "/notifications", errors)
                phone.screenshot(path=str(AB_SCREENS / "phone_notifications.png"), full_page=True)
        self.assertEqual(errors, [])


AC_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_ac" / "screens"


class ThePhaseACInTheBrowser(unittest.TestCase):
    """Phase AC (owner: "Fix rest of the items, and make a deep review on the website current status and fix any
    bugs or improve any vision"): the review's fixes in a real browser. + Add opens on someone present and says who
    is away; the "Post to the group" tick follows what is picked; Back never returns to the sign-in page; the left
    menu's program picker waits for Enter; the Week page's figures stay on one line; nothing scrolls sideways on a
    phone."""

    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    go = ThePhaseRInTheBrowser.go
    SLACK = "https://hooks.slack.com/services/T0000/B0000/abcdEFGHijkl"

    @classmethod
    def setUpClass(cls):
        import io
        import shutil
        from datetime import datetime, timedelta

        from webapp.clock import EGYPT
        from webapp.notify import KINDS
        from webapp.programs import ProgramBook
        from webapp.tests.test_notify_sender import Group
        from webapp.tests.test_ready import make_ready
        from webapp.tests.test_runs import sign_in as client_sign_in, token, wait
        cls.dir = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        cls.today = datetime.now(EGYPT).date()
        cls.sunday = cls.today - timedelta(days=(cls.today.weekday() + 1) % 7)
        ready = make_ready(cls.dir / "ready.xlsx")
        cls.app, cls.store, _, _ = make_app(VALIDATOR_ROOT=str(REPO), NOTIFY_THREAD=False, NOTIFY_TRANSPORT=Group())
        cls.omar = cls.store.add_user("omar", "Omar Mokhtar", "Owner-pass-123", is_admin=True, must_change=False)
        programs = ProgramBook(cls.store)
        cls.key = programs.add_lob(programs.add_program("SAKS"), "NMG Tier 2")
        cls.other = programs.add_lob(programs.add_program("Demo"), "Voice")
        cls.q = cls.key.replace(" ", "+")
        client = client_sign_in(cls.app, "omar", "Owner-pass-123")
        client.post("/runs", data={"csrf_token": token(client), "kind": "ready", "mode": "QUICK", "program": cls.key,
                                   "week_start": cls.sunday.isoformat(),
                                   "workbook": (io.BytesIO(ready.read_bytes()), "week.xlsx")},
                    content_type="multipart/form-data")
        run = cls.store.list_runs()[0]["id"]
        wait(cls.store, run, statuses=("DONE", "REJECTED", "FAILED"))
        cls.store.set_notify(cls.key, link=cls.SLACK, service="slack", mode="on", kinds=",".join(KINDS), hold=120)
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        cls.browser = cls.pw.chromium.launch(**launch)
        AC_SCREENS.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()

    def add_dialog(self, page, errors):
        self.go(page, f"/day?program={self.q}&date={self.today.isoformat()}&view=board&add=600", errors)
        dialog = page.locator("#add-dialog")
        expect(dialog).to_be_visible()
        effect = dialog.locator("[data-effect]")
        expect(effect).not_to_have_text("The effect on the floor shows here before anything is kept.")
        return dialog, effect

    def test_add_opens_on_someone_present_and_follows_the_pick(self):
        page = self.page(width=1440, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        dialog, effect = self.add_dialog(page, errors)
        first = dialog.locator("select[name=associate]:not([data-off]) option").first.get_attribute("value")
        days = self.app.extensions["days"]
        days.set_status(self.key, self.today, first, "Sick", self.omar)
        self.addCleanup(days.set_status, self.key, self.today, first, "Present", self.omar)
        dialog, effect = self.add_dialog(page, errors)
        who = dialog.locator("select[name=associate]:not([data-off])")
        self.assertNotEqual(who.locator("option").first.get_attribute("value"), first)
        self.assertTrue(who.locator(f'option[value="{first}"]').inner_text().endswith(", sick"))
        self.assertNotIn("bad", effect.get_attribute("class"))  # opens on someone present: no error to start with
        title, tick = page.locator("#add-h"), dialog.locator(".post-tick")
        interval = title.get_attribute("data-add-title")
        self.assertRegex(interval, r"^Add for \d\d:\d\d to \d\d:\d\d$")
        dialog.locator('input[name=what][value="Sick"]').check()
        expect(tick).to_be_hidden()  # a private change never posts
        dialog.locator('input[name=what][value="Overtime"]').check()
        expect(title).to_have_text("Add overtime for " + who.input_value())
        expect(tick).to_be_visible()
        dialog.screenshot(path=str(AC_SCREENS / "add_overtime.png"))
        dialog.locator('input[name=what][value="Break"]').check()
        expect(title).to_have_text(interval)
        self.assertEqual(errors, [])

    def test_back_never_returns_to_the_sign_in_page(self):
        page = self.page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(self.base + f"/week?program={self.q}")
        page.wait_for_load_state("load")
        self.assertIn("/login", page.url)
        page.get_by_label("Username").fill("omar")
        page.get_by_label("Password").fill("Owner-pass-123")
        with page.expect_navigation():
            page.get_by_role("button", name="Sign in").click()
        page.wait_for_load_state("load")
        self.assertIn("/week?program=", page.url)  # signing in leads on to the page asked for
        page.get_by_role("link", name="‹ Back").click()
        page.wait_for_load_state("load")
        self.assertNotIn("/login", page.url)
        expect(page.get_by_role("button", name="Sign in")).to_have_count(0)
        self.assertEqual(errors, [])

    def test_the_left_menu_picker_waits_for_enter(self):
        page = self.page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, f"/day?program={self.q}&date={self.today.isoformat()}", errors)
        pick = page.locator("select[data-unit-pick]")
        self.assertEqual(pick.locator("option").count(), 2)
        before = page.url
        pick.focus()
        page.keyboard.press("ArrowDown" if pick.evaluate("s => s.selectedIndex") == 0 else "ArrowUp")
        page.wait_for_timeout(1500)
        self.assertEqual(page.url, before)  # one arrow does not leave the page
        expect(page.locator("p.pick-note")).to_contain_text("Press Enter to show ")
        with page.expect_navigation():
            page.keyboard.press("Enter")
        self.assertIn("program=" + self.other.replace(" ", "+").replace(",", "%2C"), page.url.replace("%20", "+"))
        self.assertEqual(errors, [])

    def test_week_figures_stay_on_one_line(self):
        page = self.page(width=1366, height=900)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, f"/week?program={self.q}&week={self.sunday.isoformat()}", errors)
        figures = page.locator(".tiles .tile b")
        self.assertGreaterEqual(figures.count(), 4)
        lines = page.evaluate("""() => Array.from(document.querySelectorAll('.tiles .tile b')).map(b => {
            const r = document.createRange(); r.selectNodeContents(b.firstChild);
            return b.getBoundingClientRect().height / r.getBoundingClientRect().height; })""")
        for ratio in lines:
            self.assertLess(ratio, 1.6, lines)  # one line, not two
        page.locator(".tiles").screenshot(path=str(AC_SCREENS / "week_tiles.png"))
        self.assertEqual(errors, [])

    def test_the_section_links_and_the_account_menu(self):
        """Phase BN: Weeks starts with links to its own sections, each landing on a heading; the name in the top bar opens Settings and Sign out."""
        errors = []
        page = self.page(width=1440, height=900)
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, f"/week?program={self.q}&week={self.sunday.isoformat()}", errors)
        links = page.locator("nav.jump a")
        self.assertGreaterEqual(links.count(), 3)
        for i in range(links.count()):
            target = links.nth(i).get_attribute("href")
            self.assertEqual(page.locator(f"h2{target}").count(), 1, target)
        links.nth(links.count() - 1).click()
        expect(page.locator("h2" + links.nth(links.count() - 1).get_attribute("href"))).to_be_in_viewport()
        menu = page.locator("details.acct")
        expect(menu.get_by_role("button", name="Sign out")).to_be_hidden()
        # the menu does not make the top bar taller: 56 px on one line, as before it (a 57.19 px bar shifted every page by a fraction)
        self.assertEqual(page.evaluate("document.querySelector('header.top').getBoundingClientRect().height"), 56)
        menu.locator("summary").click()
        expect(menu.get_by_role("button", name="Sign out")).to_be_visible()
        expect(menu.get_by_role("link", name="Settings")).to_be_visible()
        page.keyboard.press("Escape")
        expect(menu.get_by_role("button", name="Sign out")).to_be_hidden()
        self.assertEqual(errors, [])

    def test_phones_never_scroll_sideways(self):
        errors = []
        day = f"/day?program={self.q}&date={self.today.isoformat()}"
        urls = (day, day + "&view=board&add=600", f"/week?program={self.q}&week={self.sunday.isoformat()}",
                f"/schedules?program={self.q}&week={self.sunday.isoformat()}",
                f"/runs/{self.store.list_runs()[0]['id']}/schedules", "/notifications",
                f"/day/wallboard?program={self.q}&date={self.today.isoformat()}", "/runs")
        for width in (390, 320):
            phone = self.page(width=width, height=800)
            phone.on("pageerror", lambda e: errors.append(str(e)))
            self.sign_in(phone)
            for url in urls:
                self.go(phone, url, errors)
                self.assertLessEqual(phone.evaluate("document.documentElement.scrollWidth"), width, f"{width} {url}")
            if width == 390:
                self.go(phone, f"/week?program={self.q}&week={self.sunday.isoformat()}", errors)
                phone.screenshot(path=str(AC_SCREENS / "phone_week.png"), full_page=True)
        self.assertEqual(errors, [])


AD_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_ad" / "screens"


@unittest.skipIf(sync_playwright is None, "Playwright is not installed here; UI tests skipped")
class ThePhaseADInTheBrowser(unittest.TestCase):
    """Phase AD (owner, 2026-10-11; samples 01 to 06): cancel a break with a reason and bring it back; Change several
    breaks waits for Send, and Send again asks first; Undo goes back your own last 2 changes and then says why not;
    Rescue the day previews and applies as one change; + Add opens on Overtime at an hour nobody is on; nothing
    scrolls sideways on a phone. Each test works on its own day of the week, so one's changes never meet another's
    Undo; days other than today keep the tests independent of the clock."""

    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    go = ThePhaseRInTheBrowser.go
    SLACK = "https://hooks.slack.com/services/T0000/B0000/abcdEFGHijkl"

    @classmethod
    def setUpClass(cls):
        import io
        import shutil
        from datetime import datetime, timedelta

        from webapp.clock import EGYPT
        from webapp.notify import KINDS
        from webapp.programs import ProgramBook
        from webapp.tests.test_notify_sender import Group
        from webapp.tests.test_ready import make_ready
        from webapp.tests.test_runs import sign_in as client_sign_in, token, wait
        cls.dir = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.dir, True)
        cls.today = datetime.now(EGYPT).date()
        # re-pinned (Phase AO, 2026-10-21): the week was the current one, so on a real Wednesday "wed" was today and a
        # break that had passed was refused (400): the tests were not independent of the clock as this class says.
        # The week is now next week, so no day in it is ever today.
        cls.sunday = cls.today - timedelta(days=(cls.today.weekday() + 1) % 7) + timedelta(days=7)
        cls.day_of = {name: cls.sunday + timedelta(days=i) for i, name in
                      enumerate(("sun", "mon", "tue", "wed", "thu", "fri", "sat"))}
        ready = make_ready(cls.dir / "ready.xlsx")
        cls.app, cls.store, _, _ = make_app(VALIDATOR_ROOT=str(REPO), NOTIFY_THREAD=False, NOTIFY_TRANSPORT=Group())
        cls.omar = cls.store.add_user("omar", "Omar Mokhtar", "Owner-pass-123", is_admin=True, must_change=False)
        programs = ProgramBook(cls.store)
        cls.key = programs.add_lob(programs.add_program("SAKS"), "NMG Tier 2")
        cls.q = cls.key.replace(" ", "+")
        client = client_sign_in(cls.app, "omar", "Owner-pass-123")
        client.post("/runs", data={"csrf_token": token(client), "kind": "ready", "mode": "QUICK", "program": cls.key,
                                   "week_start": cls.sunday.isoformat(),
                                   "workbook": (io.BytesIO(ready.read_bytes()), "week.xlsx")},
                    content_type="multipart/form-data")
        run = cls.store.list_runs()[0]["id"]
        wait(cls.store, run, statuses=("DONE", "REJECTED", "FAILED"))
        first = cls.app.extensions["schedules"].versions(run)[-1]["id"]  # the ready upload's breaks, planned
        client.post(f"/schedules/{first}/auto-breaks", data={"csrf_token": token(client), "use": "1"})
        cls.store.set_notify(cls.key, link=cls.SLACK, service="slack", mode="on", kinds=",".join(KINDS), hold=120)
        cls.days = cls.app.extensions["days"]
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        cls.browser = cls.pw.chromium.launch(**launch)
        AD_SCREENS.mkdir(parents=True, exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()

    def url(self, on, extra=""):
        return f"/day?program={self.q}&date={on.isoformat()}{extra}"

    def present(self, on):
        view = self.days.page(self.key, on)["view"]
        return [(l["name"], s) for l in view["lanes"] for s in l["segments"]
                if s["offset"] == 0 and s["status"] == "Present"]

    def test_cancel_a_break_with_a_reason_and_bring_it_back(self):
        on = self.day_of["wed"]
        page = self.page(width=1440, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, self.url(on), errors)
        rect = page.locator(f'rect.brk[data-date="{on.isoformat()}"]:not(.cancelled)').first
        name, idx = rect.get_attribute("data-name"), rect.get_attribute("data-idx")
        self.addCleanup(self.store.clear_actual_break, self.key, on.isoformat(), name, int(idx))
        rect.focus()
        page.keyboard.press("Enter")
        dialog = page.locator("#break-dialog")
        expect(dialog).to_be_visible()
        dialog.locator("[data-cancel-break]").click()
        ask = dialog.locator("[data-cancel-ask]")
        expect(ask).to_be_visible()
        ask.locator("[data-cancel-yes]").click()
        expect(ask.locator("[data-cancel-said]")).to_have_text("Say why the break is cancelled.")  # next to Why
        expect(ask.locator("input[name=why]")).to_have_attribute("aria-invalid", "true")
        dialog.screenshot(path=str(AD_SCREENS / "cancel_needs_a_reason.png"))
        ask.locator("input[name=why]").fill("Queue is long after the outage")
        dialog.screenshot(path=str(AD_SCREENS / "cancel_a_break.png"))
        with page.expect_navigation():
            ask.locator("[data-cancel-yes]").click()
        page.wait_for_load_state("load")
        gone = page.locator(f'rect.brk.cancelled[data-name="{name}"][data-idx="{idx}"]')
        expect(gone).to_have_count(1)
        expect(page.locator("ul.log")).to_contain_text("cancelled")
        expect(page.locator("ul.log")).to_contain_text("Queue is long after the outage")  # the reason stays on the site
        gone.focus()
        page.keyboard.press("Enter")
        expect(dialog.locator("#brk-h")).to_contain_text("Bring back " + name)
        expect(dialog.locator("[data-keep]")).to_be_hidden()
        with page.expect_navigation():
            dialog.locator("[data-plan]").click()
        page.wait_for_load_state("load")
        expect(page.locator(f'rect.brk.cancelled[data-name="{name}"]')).to_have_count(0)
        self.assertEqual(errors, [])

    def test_bulk_change_waits_for_send_and_send_again_asks(self):
        on = self.day_of["thu"]
        # Phase AI (T11): the website's clock stopped on the fixture week's Sunday morning. Change several breaks
        # leaves breaks already started alone, so on a Thursday (as on 15 October 2026) the first three people's
        # breaks had started and there was nothing to cancel; the class means its days to be other than today.
        from datetime import datetime, time
        sunday = self.sunday

        class SundayMorning(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime.combine(sunday, time(9), tz)
        for target in ("webapp.app.datetime", "webapp.attendance.datetime"):
            clock = mock.patch(target, SundayMorning)
            clock.start()
            self.addCleanup(clock.stop)
        page = self.page(width=1440, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, self.url(on), errors)
        page.get_by_role("link", name="Change several breaks").first.click()
        page.wait_for_load_state("load")
        expect(page.locator("#bk-h")).to_have_text("Change several breaks")
        boxes = page.locator(".bk-who input[name=who]")
        picked = [boxes.nth(i).get_attribute("value") for i in range(3)]
        for i in range(3):
            boxes.nth(i).check()
        page.locator(".bk-form input[name=why]").fill("Queue is long after the outage")
        page.get_by_role("button", name="Show the effect").click()
        page.wait_for_load_state("load")
        apply = page.locator("form.bk-foot button[type=submit]")
        expect(apply).to_have_text("Cancel 3 breaks")
        page.locator("section[aria-labelledby=bk-h]").screenshot(path=str(AD_SCREENS / "change_several_breaks.png"))
        with page.expect_navigation():
            apply.click()
        page.wait_for_load_state("load")
        rows = self.store.list_actual_breaks(self.key, [on.isoformat()])
        for row in rows:
            self.addCleanup(self.store.clear_actual_break, self.key, on.isoformat(), row["associate"], row["idx"])
        self.assertEqual(sorted(r["associate"] for r in rows if r["cancelled"]), sorted(picked))
        bar = page.locator("#act-bar")
        expect(bar).to_contain_text("Change several breaks: cancelled 3 breaks")
        expect(bar).to_contain_text("Not posted to the Slack group yet.")
        bar.screenshot(path=str(AD_SCREENS / "bar_send.png"))
        with page.expect_navigation():
            bar.get_by_role("button", name="Send to group").click()
        page.wait_for_load_state("load")
        expect(page.locator("body")).to_contain_text("Posting to the Slack group now.")
        again = bar.get_by_role("button", name="Send again")
        expect(again).to_be_visible()
        again.click()
        dlg = page.locator("#resend-dialog")
        expect(dlg).to_be_visible()
        expect(dlg.locator("[data-resend-said]")).to_contain_text("was posted to the Slack group at")
        dlg.screenshot(path=str(AD_SCREENS / "send_again_asks.png"))
        dlg.get_by_role("button", name="Keep it as it is").click()
        expect(dlg).to_be_hidden()
        entry = self.store.day_actions(self.key, on.isoformat())[-1]
        self.assertEqual(entry["sends"], 1)  # kept as it is: nothing sent again
        again.click()
        with page.expect_navigation():
            dlg.get_by_role("button", name="Send again").click()
        page.wait_for_load_state("load")
        self.assertEqual(self.store.day_actions(self.key, on.isoformat())[-1]["sends"], 2)
        self.assertEqual(errors, [])

    def test_undo_goes_back_two_and_then_says_why_not(self):
        from webapp.attendance import hm
        on = self.day_of["fri"]
        moved = []
        for name, seg in self.present(on)[:3]:
            b = seg["breaks"][0]
            self.days.move_break(self.key, on, name, b["idx"], hm(b["start"] + 5), self.omar)
            self.addCleanup(self.store.clear_actual_break, self.key, on.isoformat(), name, b["idx"])
            moved.append(name)
        page = self.page(width=1440, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, self.url(on), errors)
        bar = page.locator("#act-bar")
        expect(bar).to_contain_text(moved[2])
        bar.screenshot(path=str(AD_SCREENS / "bar_undo.png"))
        for name in (moved[2], moved[1]):
            with page.expect_navigation():
                bar.get_by_role("button", name="Undo").click()
            page.wait_for_load_state("load")
            expect(page.locator("body")).to_contain_text("Undone: " + name)
        expect(page.get_by_role("button", name="Undo")).to_have_count(0)  # 2 back at most: the first move stays
        token = page.locator("input[name=csrf_token]").first.get_attribute("value")
        said = page.request.post(self.base + "/day/undo-last", form={"csrf_token": token, "program": self.key,
                                                                    "date": on.isoformat()})
        self.assertIn("Nothing of yours to undo on this day: Undo goes back 2 changes at most.", said.text())
        kept = {r["associate"] for r in self.store.list_actual_breaks(self.key, [on.isoformat()])}
        self.assertEqual(kept, {moved[0]})
        self.assertEqual(errors, [])

    def test_rescue_the_day_previews_and_applies(self):
        on = self.day_of["tue"]
        plan = None
        for name, seg in sorted(self.present(on), key=lambda p: (p[1]["start"], p[0])):
            if not 420 <= seg["start"] <= 720:
                continue
            self.days.set_status(self.key, on, name, "Sick", self.omar)
            self.addCleanup(self.days.set_status, self.key, on, name, "Present", self.omar)
            plan = self.days.rescue_plan(self.key, on)
            if len(plan["moves"]) >= 3:
                break
        self.assertTrue(plan and plan["moves"], "a made-short Tuesday needs something to rescue")
        page = self.page(width=1440, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, self.url(on), errors)
        page.get_by_role("link", name="Rescue the day").first.click()
        page.wait_for_load_state("load")
        panel = page.locator("section[aria-labelledby=rs-h]")
        expect(panel.locator("#rs-h")).to_have_text("Rescue the day")
        expect(panel).to_contain_text("The day may give up 3 at most")
        rows = panel.locator(".rs-t tbody tr")
        self.assertEqual(rows.count(), len(plan["moves"]))
        expect(panel.locator(".rs-strip.rs-after i.saved").first).to_be_visible()
        panel.screenshot(path=str(AD_SCREENS / "rescue_the_day.png"))
        light = self.page(width=1440, height=1000, scheme="light")
        self.sign_in(light)
        self.go(light, self.url(on, "&view=rescue"), errors)
        light.locator("section[aria-labelledby=rs-h]").screenshot(path=str(AD_SCREENS / "rescue_the_day_light.png"))
        n = rows.count()
        with page.expect_navigation():
            panel.get_by_role("button", name=f"Apply all {n}").click()
        page.wait_for_load_state("load")
        self.addCleanup(self.days.undo_last, self.key, on, self.omar)
        expect(page.locator("body")).to_contain_text(f"Rescue the day moved {n} break{'s' if n != 1 else ''}.")
        expect(page.locator("#act-bar")).to_contain_text(f"Rescue the day moved {n} break")
        expect(page.locator("#act-bar").get_by_role("button", name="Send to group")).to_be_visible()
        self.assertEqual(self.days.page(self.key, on)["target"]["now"], plan["after"]["now"])
        self.assertEqual(errors, [])

    def test_add_opens_on_overtime_where_nobody_is_on(self):
        on = self.day_of["mon"]
        present = self.present(on)
        on_at = {t: [n for n, s in present if s["start"] < t + 60 and t < s["end"]] for t in range(0, 1440, 60)}
        t = min((t for t in on_at if on_at[t]), key=lambda t: (len(on_at[t]), t))
        for name in on_at[t]:
            self.days.set_status(self.key, on, name, "Sick", self.omar)
            self.addCleanup(self.days.set_status, self.key, on, name, "Present", self.omar)
        page = self.page(width=1440, height=1000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.sign_in(page)
        self.go(page, self.url(on, f"&view=board&add={t}"), errors)
        dialog = page.locator("#add-dialog")
        expect(dialog).to_be_visible()
        expect(dialog.locator('input[name=what][value="Overtime"]')).to_be_checked()
        expect(page.locator("#add-h")).to_contain_text("Add overtime for ")
        dialog.screenshot(path=str(AD_SCREENS / "add_opens_on_overtime.png"))
        self.assertEqual(errors, [])

    def test_phones_never_scroll_sideways(self):
        errors = []
        on = self.day_of["sat"]
        name, seg = self.present(on)[0]
        self.days.cancel_break(self.key, on, name, seg["breaks"][0]["idx"], "Queue is long", self.omar)
        self.addCleanup(self.store.clear_actual_break, self.key, on.isoformat(), name, seg["breaks"][0]["idx"])
        urls = (self.url(on), self.url(on, "&view=bulk"), self.url(on, "&view=rescue"), self.url(on, "&view=replan"),
                self.url(on, "&view=bulk&who=" + name.replace(" ", "+") + "&act=shift&amount=15&show=1"),
                self.url(self.today))
        for width in (390, 320):
            phone = self.page(width=width, height=800)
            phone.on("pageerror", lambda e: errors.append(str(e)))
            self.sign_in(phone)
            for url in urls:
                self.go(phone, url, errors)
                self.assertLessEqual(phone.evaluate("document.documentElement.scrollWidth"), width, f"{width} {url}")
            if width == 390:
                self.go(phone, self.url(on, "&view=rescue"), errors)
                phone.screenshot(path=str(AD_SCREENS / "phone_rescue.png"), full_page=True)
                self.go(phone, self.url(on), errors)
                phone.locator("#act-bar").screenshot(path=str(AD_SCREENS / "phone_bar.png"))
        self.assertEqual(errors, [])


@unittest.skipIf(sync_playwright is None, "Playwright is not installed here; UI tests skipped")
class ThePeoplePickersInTheBrowser(unittest.TestCase):
    """Phase AO (owner, 2026-10-20): on People the name list shows only the ticked programs' names, and the bulk team
    manager list only team managers who share a program with every ticked associate."""

    @classmethod
    def setUpClass(cls):
        from webapp.programs import ProgramBook
        from webapp.tests.test_channel_people import add_version
        cls.app, cls.store, _, _ = make_app(start_worker=False)
        cls.store.add_user("omar", "Omar Mokhtar", "Owner-pass-123", is_admin=True, must_change=False)
        programs = ProgramBook(cls.store)
        saks, gdi = programs.add_program("SAKS"), programs.add_program("GDI")
        add_version(cls.store, programs.add_lob(saks, "NMG Tier 2"), "2026-10-11", [("Associate 101", "English")])
        add_version(cls.store, programs.add_lob(gdi, "GDI English"), "2026-10-11", [("Associate 201", "French")])
        for name, program in (("tm_saks", saks), ("tm_gdi", gdi)):
            uid = cls.store.add_user(name, name, "Manager-pass-1", must_change=False)
            cls.store.update_user(uid, is_team_manager=1)
            cls.store.set_user_programs(uid, [program])
        for name, who, program in (("a_saks", "Associate 101", saks), ("a_gdi", "Associate 201", gdi)):
            uid = cls.store.add_user(name, who, "Associate-pass-1", must_change=False)
            cls.store.update_user(uid, is_associate=1, roster_name=who)
            cls.store.set_user_programs(uid, [program])
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        try:
            cls.browser = cls.pw.chromium.launch(**launch)
        except Exception as exc:  # pragma: no cover
            cls.pw.stop()
            cls.server.shutdown()
            raise unittest.SkipTest(f"Chromium could not start: {exc}")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()

    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in

    def test_the_name_list_follows_the_ticked_program(self):
        page = self.page()
        self.sign_in(page)
        page.goto(self.base + "/admin/users")
        form = page.locator("form.people-form").first
        listing = form.locator("input[name=roster_name]").get_attribute("list")
        names = lambda: page.eval_on_selector_all(f"#{listing} option", "o => o.map(x => x.value)")
        self.assertEqual(names(), [])  # nothing ticked yet
        form.get_by_label("GDI").check()
        self.assertEqual(names(), ["Associate 201"])
        form.get_by_label("GDI").uncheck()
        form.get_by_label("SAKS").check()
        self.assertEqual(names(), ["Associate 101"])

    def test_the_bulk_team_manager_list_follows_the_ticked_associates(self):
        page = self.page()
        self.sign_in(page)
        page.goto(self.base + "/admin/users")
        bulk = page.locator("form[action$='/admin/users/team']")
        usable = lambda: bulk.locator("select[name=team_manager] option:not([disabled])").all_inner_texts()
        self.assertEqual(sorted(usable()), ["None", "tm_gdi", "tm_saks"])
        bulk.get_by_label("Associate 201").check()
        self.assertEqual(sorted(usable()), ["None", "tm_gdi"])


@unittest.skipIf(sync_playwright is None, "Playwright is not installed here; UI tests skipped")
class TheMergedViewsInTheBrowser(unittest.TestCase):
    """Phase AP (sample ap01): the RTA and the Week page with every LOB of a program together, in a real browser: the
    View pick, the LOB chips, the strict CSP (no console errors) and the daily views download."""

    @classmethod
    def setUpClass(cls):
        from webapp.tests import test_ap_merge_day as fx
        cls.fx = fx
        fx._TwoLobs.setUpClass.__func__(cls)
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        try:
            cls.browser = cls.pw.chromium.launch(**launch)
        except Exception as exc:  # pragma: no cover
            cls.pw.stop()
            cls.server.shutdown()
            raise unittest.SkipTest(f"Chromium could not start: {exc}")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.fx._TwoLobs.tearDownClass.__func__(cls)

    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in

    def day_url(self, **more):
        query = {"program": self.one, "date": self.fx.WED.isoformat(), "tz": self.fx.CAIRO, **more}
        return self.base + "/day?" + urllib.parse.urlencode(query)

    def test_the_merged_day_shows_both_lobs_and_the_pick_goes_back(self):
        page = self.page()
        problems = []
        page.on("console", lambda m: problems.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: problems.append(str(e)))
        self.sign_in(page)
        page.goto(self.day_url(merge="1"))
        chips = page.locator(".tl-who .tl-tag.lob")
        texts = set(chips.all_inner_texts())
        self.assertEqual(texts, {"Tier 1", "Tier 2"})
        # Re-pinned (Phase AX, owner 2026-10-22: tick the LOBs to show together): the View pick is a set of tick
        # boxes now, not a select with "This LOB" / "All LOBs"; going back is unticking the others.
        expect(page.locator(".lob-pick summary")).to_have_text("View: Tier 1 + Tier 2")
        page.locator(".lob-pick summary").click()
        page.get_by_role("checkbox", name="Tier 2").uncheck()
        page.get_by_role("button", name="Show together").click()
        page.wait_for_load_state()
        expect(page.locator(".tl-tag.lob")).to_have_count(0)
        self.assertEqual(problems, [])

    def test_the_daily_views_download_is_an_excel_file_with_a_sheet_each(self):
        page = self.page()
        self.sign_in(page)
        page.goto(self.day_url(merge="1"))
        with page.expect_download() as taken:
            page.get_by_role("link", name="Download daily views").click()
        saved = Path(tempfile.mkdtemp()) / "daily.xlsx"  # the browser's own copy has no extension
        taken.value.save_as(str(saved))
        from openpyxl import load_workbook
        names = load_workbook(saved).sheetnames
        self.assertEqual(names[0], "Everyone")
        self.assertIn("Associate 027", names)
        self.assertIn("Associate B027", names)

    def test_the_merged_week_draws_one_grid(self):
        page = self.page()
        self.sign_in(page)
        page.goto(self.base + "/week?" + urllib.parse.urlencode(
            {"program": self.one, "week": "2026-10-11", "merge": "1", "tz": self.fx.CAIRO}))
        expect(page.get_by_role("heading", name="SAKS, Tier 1 + Tier 2, week of")).to_be_visible()
        expect(page.locator("table.wkgrid")).to_be_visible()


@unittest.skipIf(sync_playwright is None, "Playwright is not installed here; UI tests skipped")
class TheRequestsInTheBrowser(_au_tomorrow.TheNextDay):
    """Phase AU: an associate's Today and Weeks tabs, a break change for tomorrow, the RTA deciding on its own tab, and
    the coaching list's search box, in a real browser with the strict CSP (no console errors). The clock is stopped on
    Wednesday 14 October 2026 at 12:00 Cairo time."""

    @classmethod
    def setUpClass(cls):
        from unittest import mock
        from webapp.tests.test_as_pages import _Noon
        super().setUpClass()
        cls.clock = mock.patch("webapp.app.datetime", _Noon)
        cls.clock.start()
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        try:
            cls.browser = cls.pw.chromium.launch(**launch)
        except Exception as exc:  # pragma: no cover
            cls.clock.stop()
            cls.pw.stop()
            cls.server.shutdown()
            raise unittest.SkipTest(f"Chromium could not start: {exc}")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.clock.stop()
        cls.pw.stop()
        cls.server.shutdown()
        super().tearDownClass()

    def setUp(self):
        self.clear()

    page = InTheBrowser.page

    for _name in [n for n in dir(_au_tomorrow.TheNextDay) if n.startswith("test_")]:
        locals()[_name] = None  # the fixture's own tests run in their own module, not again here
    del _name

    def sign_in(self, page, username, password):
        page.goto(self.base + "/login")
        page.get_by_label("Username").fill(username)
        page.get_by_label("Password").fill(password)
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_load_state()

    def watched(self):
        page = self.page()
        problems = []
        page.on("console", lambda m: problems.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: problems.append(str(e)))
        page.on("response", lambda r: problems.append(f"{r.status} {r.url}") if r.status in (403, 404, 500) else None)
        return page, problems

    def test_an_associate_moves_between_today_and_weeks_and_asks_for_tomorrow(self):
        with self.store._db() as db:
            db.execute("delete from change_requests")
        page, problems = self.watched()
        self.sign_in(page, "a027", "Associate-pass-1")
        expect(page.get_by_role("heading", name="My day")).to_be_visible()
        expect(page.locator("nav.tabs a[aria-current=page]")).to_have_text("Today")
        page.locator("nav.tabs").get_by_role("link", name="Weeks").click()
        expect(page.get_by_role("heading", name="My weeks")).to_be_visible()
        page.locator("nav.tabs").get_by_role("link", name="Today").click()
        page.get_by_role("link", name="Change").nth(2).click()  # tomorrow's first break
        expect(page.get_by_role("heading", name="Move Break 1 tomorrow")).to_be_visible()
        page.locator("input[name=to]:not([disabled])").first.check()
        page.get_by_role("button", name="Send to the RTA").click()
        expect(page.get_by_text("waiting for the RTA")).to_be_visible()
        self.assertEqual(problems, [])

    def test_the_rta_decides_on_its_own_tab_and_stays_there(self):
        with self.store._db() as db:
            db.execute("delete from change_requests")
        page, problems = self.watched()
        self.sign_in(page, "a027", "Associate-pass-1")
        page.goto(self.base + "/me/breaks?change=0")
        page.locator("input[name=to]:not([disabled])").first.check()
        page.get_by_role("button", name="Send to the RTA").click()
        other = self.page()
        self.sign_in(other, "rta1", "Staff-pass-123")
        other.goto(self.base + "/day?" + urllib.parse.urlencode({"program": self.key, "date": "2026-10-14", "view": "requests"}))
        expect(other.locator("nav.tabs a[aria-current=page]")).to_contain_text("Requests")
        other.get_by_role("button", name="Approve as asked").click()
        other.wait_for_load_state()
        self.assertIn("view=requests", other.url)
        expect(other.get_by_text("Approved:")).to_be_visible()
        self.assertEqual(problems, [])

    def test_the_coaching_list_filters_by_name(self):
        page, problems = self.watched()
        self.sign_in(page, "tm_only", "Manager-pass-123")
        page.goto(self.base + "/requests/coaching?" + urllib.parse.urlencode({"program": self.key}))
        rows = page.locator("#coach-list .exp-kind")
        total = rows.count()
        page.get_by_label("Find an associate").fill("027")
        self.assertEqual(page.locator("#coach-list .exp-kind:visible").count(), 1)
        page.get_by_label("Find an associate").fill("")
        self.assertEqual(page.locator("#coach-list .exp-kind:visible").count(), total)
        self.assertEqual(problems, [])

    def test_the_operating_day_window_fits_its_hours(self):
        from webapp.programs import ProgramBook
        pid = self.pid
        ProgramBook(self.store).set_rta_defaults(pid, None, 9 * 60, None)
        self.addCleanup(ProgramBook(self.store).set_rta_defaults, pid, None, None, None)
        page, problems = self.watched()
        self.sign_in(page, "rta1", "Staff-pass-123")
        with mock.patch("webapp.app.operating_span", return_value=15 * 60):
            page.goto(self.base + "/day?" + urllib.parse.urlencode(
                {"program": self.key, "date": "2026-10-14", "tz": "Africa/Cairo", "start": "09:00"}))
            self.assertEqual(page.locator("svg.tl-track").first.get_attribute("viewBox"), "540 0 900 30")
            self.assertEqual(page.locator(".tl-ticks span").count(), 8)          # every 2 hours across 15 hours
            cols = page.locator(".tl").first.get_attribute("class")
            self.assertIn("cols-15", cols)                                    # 15 hours of hourly intervals (this program's)
            expect(page.locator(".achv-strip").first).to_have_attribute("data-span", "900")
            self.assertGreater(page.locator("svg.tl-track rect.brk").count(), 0)
        self.assertEqual(problems, [])

    def test_the_hour_labels_sit_where_their_hours_are_on_a_short_window(self):
        # Phase AY (owner: "the hours timeline does not match the intervals below"): the labels were laid out for 24 hours
        from webapp.programs import ProgramBook
        pid = self.pid
        ProgramBook(self.store).set_rta_defaults(pid, None, 9 * 60, None)
        self.addCleanup(ProgramBook(self.store).set_rta_defaults, pid, None, None, None)
        page, problems = self.watched()
        self.sign_in(page, "rta1", "Staff-pass-123")
        with mock.patch("webapp.app.operating_span", return_value=15 * 60):
            page.goto(self.base + "/day?" + urllib.parse.urlencode(
                {"program": self.key, "date": "2026-10-14", "tz": "Africa/Cairo", "start": "09:00"}))
            box = page.locator(".tl-ticks").first.bounding_box()
            labels = page.locator(".tl-ticks span")
            for i in (1, 4, 7):  # 11:00, 17:00, 23:00: 2, 8 and 14 hours into a 15-hour window
                at = labels.nth(i).bounding_box()["x"] - box["x"]
                self.assertAlmostEqual(at / box["width"], i * 120 / 900, delta=0.01, msg=f"label {i}")
            track = page.locator("svg.tl-track").first
            self.assertEqual(track.evaluate("e => e.style.backgroundSize.split(' ')[0]"), "6.6667%")  # an hour line each 60 of 900 minutes
        self.assertEqual(problems, [])


class TheFittedDayInTheBrowser(unittest.TestCase):
    """Phase AV (found by the owner on the live site): with "Day starts at" 13:00 the RTA fits the window to the last
    shift (16 hours), and the interval rows were drawn stacked in one column because the style rules only knew 24, 48,
    72, 96, 144 and 288 cells. Every cell count lays out as a row of columns. Made-up data, Wednesday 14 Oct 2026."""

    @classmethod
    def setUpClass(cls):
        from webapp.tests.test_as_pages import _Noon
        from webapp.tests.test_as_requests import _Fixture
        from webapp.programs import ProgramBook
        _Fixture.setUpClass.__func__(cls)
        cls._fixture = _Fixture
        ProgramBook(cls.store).set_rta_defaults(cls.pid, None, 13 * 60, None)  # "Day starts at" 13:00, as on the live site
        cls.clock = mock.patch("webapp.app.datetime", _Noon)
        cls.clock.start()
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        launch = {"headless": True}
        if os.path.exists(CHROMIUM):
            launch["executable_path"] = CHROMIUM
        try:
            cls.browser = cls.pw.chromium.launch(**launch)
        except Exception as exc:  # pragma: no cover
            cls.clock.stop()
            cls.pw.stop()
            cls.server.shutdown()
            raise unittest.SkipTest(f"Chromium could not start: {exc}")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.clock.stop()
        cls.pw.stop()
        cls.server.shutdown()
        cls._fixture.tearDownClass.__func__(cls)

    def rows(self, hours, start="13:00", view=None):
        page = self.browser.new_page(viewport={"width": 1280, "height": 900})
        self.addCleanup(page.close)
        page.goto(self.base + "/login")
        page.get_by_label("Username").fill("rta1")
        page.get_by_label("Password").fill("Staff-pass-123")
        page.get_by_role("button", name="Sign in").click()
        page.wait_for_load_state()
        query = {"program": self.key, "date": "2026-10-14", "start": start, "tz": "Africa/Cairo"}
        if view:
            query["view"] = view
        with mock.patch("webapp.app.operating_span", return_value=hours * 60), \
                mock.patch("webapp.attendance.operating_span", return_value=hours * 60):
            page.goto(self.base + "/day?" + urllib.parse.urlencode(query))
        return page

    def test_the_interval_rows_run_across_for_any_window_length(self):
        for hours in (16, 15, 10, 7):
            page = self.rows(hours)
            cells = page.locator(".tl-cells").first.locator(".tc")
            n = cells.count()
            self.assertGreater(n, 6, hours)
            first, second, last = cells.nth(0).bounding_box(), cells.nth(1).bounding_box(), cells.nth(n - 1).bounding_box()
            self.assertAlmostEqual(first["y"], second["y"], delta=2, msg=f"{hours} h: the second cell is below the first")
            self.assertGreater(second["x"], first["x"], hours)
            self.assertAlmostEqual(first["y"], last["y"], delta=2, msg=f"{hours} h: the last cell is on another row")
            self.assertLess(page.locator(".tl-cells").first.bounding_box()["height"], 60, hours)

    def test_the_figures_under_the_timeline_are_12_pixels_on_the_usual_layouts(self):
        # Phase AY (owner: "on the floor now, plus/minus is not very readable"): 9 px before; the narrow 15 minute layouts keep the small size
        page = self.rows(16)
        size = page.locator(".tl-num .tl-cells .tc").nth(1).evaluate("e => parseFloat(getComputedStyle(e).fontSize)")
        self.assertGreaterEqual(size, 12)
        self.assertGreaterEqual(page.locator(".tl-num").first.bounding_box()["height"], 26)

    def test_the_target_strip_runs_across_too(self):
        page = self.rows(16, view="board")
        strip = page.locator(".achv-strip").first
        if strip.count() == 0:
            self.skipTest("this day has no target strip")
        items = strip.locator("i")
        n = items.count()
        self.assertGreater(n, 6)
        self.assertAlmostEqual(items.nth(0).bounding_box()["y"], items.nth(n - 1).bounding_box()["y"], delta=2)


class TheScrollingInTheBrowser(unittest.TestCase):
    """Phase BC (owner, 2026-10-26: "in the scrolling parts I'm not able to scroll the page itself if the scroll ended in that part", "make sure the
    full list option is available in channel as well and schedule", "if something is written very big such as the warning for the 29th should be
    wrapped"): the page takes over when a panel has reached its end; every scrolling panel on the Schedules, Channels and Week pages can be shown as
    a whole list; a clock-change warning in a shift cell wraps."""

    setUpClass = classmethod(ThePhaseVInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(ThePhaseVInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in

    def pages(self):
        q = self.key.replace(" ", "+")
        v = self.version["id"]
        return (f"/runs/{self.run_id}/schedules", f"/setup/channels?program={q}", f"/schedules/{v}/channels?day=Thu", f"/schedules/{v}/week")

    def test_the_page_scrolls_on_when_a_panel_has_reached_its_end(self):
        page = self.page(width=1280, height=800)
        self.sign_in(page)
        page.goto(self.base + self.pages()[0])
        page.wait_for_load_state("load")
        # a real scrolling panel of this site, filled to be taller than its box, with the page made tall below it
        page.evaluate("""() => {
            const box = document.querySelector('.panel-scroll');
            const filler = document.createElement('div'); filler.style.height = '3000px'; box.appendChild(filler);
            const tail = document.createElement('div'); tail.style.height = '4000px'; document.querySelector('main').appendChild(tail);
            box.scrollIntoView({block: 'center'}); box.scrollTop = box.scrollHeight;
        }""")
        before = page.evaluate("window.scrollY")
        spot = page.locator(".panel-scroll").first.bounding_box()
        page.mouse.move(spot["x"] + spot["width"] / 2, spot["y"] + spot["height"] / 2)
        page.mouse.wheel(0, 600)
        page.wait_for_timeout(400)
        self.assertGreater(page.evaluate("window.scrollY"), before)  # the wheel carried on to the page

    def test_no_scrolling_panel_traps_the_wheel(self):
        page = self.page(width=1280, height=800)
        self.sign_in(page)
        page.goto(self.base + self.pages()[0])
        got = page.evaluate("""() => Array.from(document.querySelectorAll('.panel-scroll')).map(e => getComputedStyle(e).overscrollBehaviorY)""")
        self.assertTrue(got)
        self.assertEqual(set(got), {"auto"})

    def test_the_rta_list_does_not_trap_the_wheel_either(self):
        page = self.page(width=1280, height=800)
        self.sign_in(page)
        page.goto(f"{self.base}/day?program={self.key.replace(' ', '+')}&date=2026-10-14")
        got = page.evaluate("""() => Array.from(document.querySelectorAll('.tl-scroll, .rb-scroll')).map(e => getComputedStyle(e).overscrollBehaviorY)""")
        self.assertTrue(got)
        self.assertEqual(set(got), {"auto"})

    def test_every_scrolling_panel_can_be_shown_as_a_whole_list(self):
        for path in self.pages():
            page = self.page(width=1280, height=800)
            self.sign_in(page)
            page.goto(self.base + path)
            page.wait_for_load_state("load")
            bar = page.locator("[data-list-mode]")
            expect(bar).to_be_visible()
            expect(bar.get_by_role("button", name="Scrolling panels")).to_have_attribute("aria-pressed", "true")
            bar.get_by_role("button", name="Whole lists").click()
            modes = page.evaluate("Array.from(document.querySelectorAll('.panel-scroll')).map(e => [e.getAttribute('data-mode'), getComputedStyle(e).maxHeight])")
            self.assertTrue(modes, path)
            for mode, height in modes:
                self.assertEqual((mode, height), ("whole", "none"), path)
            page.reload()
            expect(page.locator("[data-list-mode]").get_by_role("button", name="Whole lists")).to_have_attribute("aria-pressed", "true")
            page.close()

    def test_a_clock_change_warning_in_a_shift_cell_stays_short(self):
        # re-pinned (same phase): the cell holds a two-word label (the full words are in its tip and once under the table, see
        # test_bc_schedule_notes), so the day's column stays as narrow as its neighbours
        page = self.page(width=1280, height=800)
        self.sign_in(page)
        page.goto(self.base + self.pages()[0])
        widths = page.evaluate("""() => {
            const cells = document.querySelectorAll('.edgrid tbody tr:first-child td');
            const before = cells[1].getBoundingClientRect().width;
            const note = document.createElement('span'); note.className = 'ed-warn'; note.textContent = 'Clocks change';
            note.title = '29 Oct 2026 23:00 occurs twice in Africa/Cairo because the clocks change. The workbook does not identify the occurrence.';
            cells[1].querySelector('button').appendChild(note);
            return [before, cells[1].getBoundingClientRect().width];
        }""")
        self.assertLess(widths[1], 200)
        self.assertLessEqual(widths[1], widths[0] + 30)

    def test_the_two_channel_ticks_are_alternatives(self):
        page = self.page(width=1280, height=800)
        self.sign_in(page)
        page.goto(self.base + self.pages()[2])
        fixed, balanced = page.locator("input[name=consistent]"), page.locator("input[name=balanced]")
        fixed.check()
        self.assertTrue(fixed.is_checked())
        balanced.check()
        self.assertTrue(balanced.is_checked())
        self.assertFalse(fixed.is_checked())  # ticking one clears the other
        fixed.check()
        self.assertFalse(balanced.is_checked())

    def test_the_interval_board_can_be_shown_as_a_whole_list_too(self):
        # owner, 2026-10-29: "intervals doesn't have the full view, it has only the scrolling one"
        page = self.page(width=1280, height=800)
        self.sign_in(page)
        page.goto(f"{self.base}/day?program={self.key.replace(' ', '+')}&date=2026-10-14&view=board")
        page.wait_for_load_state("load")
        board = page.locator(".rb-scroll.panel-scroll")
        expect(board).to_have_count(1)
        bar = page.locator("[data-list-mode]")
        expect(bar).to_be_visible()
        expect(board).to_have_attribute("data-mode", "scroll")
        bar.get_by_role("button", name="Whole lists").click()
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.rb-scroll.panel-scroll')).maxHeight"), "none")
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.rb-scroll.panel-scroll')).overflowY"), "visible")



class TheEveryScreenSizeInTheBrowser(unittest.TestCase):
    """Phase BG (owner, 2026-11-03: "all visuals are perfect"): a crawl of every page at 1440, 768 and 360 px found the account part of the top bar
    running 91 px past the edge at 768 px, a 194 px sticky top bar on a phone, and links under the 24 px target size."""

    setUpClass = classmethod(ThePhaseVInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(ThePhaseVInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in

    def pages(self):
        q = self.key.replace(" ", "+")
        return ("/", f"/day?program={q}&date=2026-10-14", f"/runs/{self.run_id}/schedules", "/me", "/admin/users", "/programs")

    def test_no_page_scrolls_sideways_at_a_tablet_or_a_phone_width(self):
        for width in (900, 768, 360):
            page = self.page(width=width, height=900)
            self.sign_in(page)
            for path in self.pages():
                page.goto(self.base + path)
                page.wait_for_load_state("load")
                over = page.evaluate("document.scrollingElement.scrollWidth - window.innerWidth")
                self.assertLessEqual(over, 1, (width, path, over))
            page.close()

    def test_the_top_bar_scrolls_away_when_the_menu_folds_and_stays_on_a_desk(self):
        page = self.page(width=768, height=800)
        self.sign_in(page)
        page.goto(self.base + "/")
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('header.top')).position"), "static")
        page.close()
        page = self.page(width=1280, height=800)
        self.sign_in(page)
        page.goto(self.base + "/")
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('header.top')).position"), "sticky")
        page.close()

    def test_the_brand_and_the_day_links_meet_the_minimum_target_size(self):
        page = self.page(width=360, height=900)
        self.sign_in(page)
        page.goto(self.base + self.pages()[1])
        page.wait_for_load_state("load")
        small = page.evaluate("""() => [...document.querySelectorAll('a.brand, .daynav a')].map(e => e.getBoundingClientRect()).filter(r => r.height < 24 - 0.5).length""")
        self.assertEqual(small, 0)
        page.close()

    def test_ticks_and_their_words_are_a_24_px_target(self):
        # the label around a tick box or radio button is what a thumb hits; a tick alone in a table cell is made 24 px
        page = self.page(width=360, height=900)
        self.sign_in(page)
        q = self.key.replace(" ", "+")
        for path in ("/admin/users", f"/incidents?program={q}", f"/shrinkage?program={q}", "/exports", f"/day?program={q}&date=2026-10-14"):
            page.goto(self.base + path)
            page.wait_for_load_state("load")
            small = page.evaluate("""() => [...document.querySelectorAll('input[type=checkbox], input[type=radio]')].filter(e => {
                const r = e.getBoundingClientRect(); if (!(r.width > 0 && r.height > 0)) return false;
                const l = e.closest('label'); const t = (l || e).getBoundingClientRect();
                return t.height < 24 - 0.5 || t.width < 24 - 0.5; }).length""")
            self.assertEqual(small, 0, path)
        page.close()


class TheVolumesInTheBrowser(unittest.TestCase):
    """Phase BI (owner, 2026-11-03: "add a view the same as the input sheet, days and intervals, so it is easy to copy and paste"): the volumes pages in a
    real browser: the grid is the input sheet's layout, the Copy button puts exactly that on the clipboard (tab separated, header first), and no tab
    scrolls the page sideways on a tablet or a phone."""

    setUpClass = classmethod(ThePhaseVInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(ThePhaseVInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in

    def seed(self):
        from datetime import date, timedelta
        from webapp.programs import ProgramBook
        vb = self.app.extensions["volumes"]
        step = vb.step(self.key)
        today = date.today()
        sunday = today - timedelta(days=(today.weekday() + 1) % 7)
        rows = []
        for w in range(1, 9):
            for k in range(7):
                day = sunday - timedelta(weeks=w) + timedelta(days=k)
                for h in range(8, 20):
                    for sub in range(60 // step):
                        rows.append((day.isoformat(), h * 60 + sub * step, 10 + (h % 5) * 3, 300.0))
        self.store.replace_volume_rows(self.key, "Phone", rows, 1)
        program_id = ProgramBook(self.store).unit(self.key)["program"]["id"]
        ProgramBook(self.store).set_measure(program_id, "sl")
        self.addCleanup(lambda: (self.store.delete_volume_days(self.key, "Phone", "2000-01-01", "2100-01-01"),
                                 ProgramBook(self.store).set_measure(program_id, "interval")))
        return vb

    def url(self, tab="forecast", **extra):
        from urllib.parse import urlencode
        return f"{self.base}/volumes?" + urlencode({"program": self.key, "tab": tab, **extra})

    def test_the_copy_button_puts_the_input_sheet_layout_on_the_clipboard(self):
        self.seed()
        ctx = self.browser.new_context(viewport={"width": 1280, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        self.sign_in(page)
        page.goto(self.url())
        page.fill("#total", "12,600")
        page.get_by_role("button", name="Work it out").click()
        page.wait_for_load_state("load")
        expect(page.locator("#tbl-calls")).to_be_visible()
        page.locator("[data-copy-table='#tbl-calls']").click()
        expect(page.locator("[data-copy-note]").first).to_contain_text("Copied")
        text = page.evaluate("navigator.clipboard.readText()")
        lines = text.split("\n")
        self.assertEqual(lines[0], "\t".join(["Interval", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]))
        slots = 1440 // self.app.extensions["volumes"].step(self.key)
        self.assertEqual(len(lines), 1 + slots)
        self.assertTrue(all(len(line.split("\t")) == 8 for line in lines))
        self.assertEqual(lines[1].split("\t")[0], "00:00")
        total = sum(int(v) for line in lines[1:] for v in line.split("\t")[1:] if v)
        self.assertEqual(total, 12600)

    def test_a_grid_opens_at_its_first_hour_with_volume_and_zeros_are_dimmed(self):
        self.seed()
        page = self.page(width=1280, height=900)
        self.sign_in(page)
        page.goto(self.url())
        page.fill("#total", "12,600")
        page.get_by_role("button", name="Work it out").click()
        page.wait_for_load_state("load")
        top = page.evaluate("document.querySelector('#tbl-calls').parentNode.scrollTop")
        self.assertGreater(top, 0)
        first_live = page.evaluate("""() => { const t = document.querySelector('#tbl-calls'); const box = t.parentNode;
            const rows = [...t.querySelectorAll('tbody tr')]; const live = rows.find(r => [...r.querySelectorAll('td')].some(c => c.textContent.trim() !== '0'));
            return [live.getBoundingClientRect().top - box.getBoundingClientRect().top, live.querySelector('th').textContent]; }""")
        self.assertLess(first_live[0], 120)          # the first open hour is at the top of the panel, not out of sight
        self.assertEqual(first_live[1], "08:00")
        self.assertGreater(page.locator("#tbl-calls td.zero").count(), 10)

    def test_the_suggestion_button_fills_the_box(self):
        self.seed()
        page = self.page(width=1280, height=900)
        self.sign_in(page)
        page.goto(self.url())
        # Phase BM: each method in the table of methods has its own "Use this number" that fills the same box, so the suggestion's button is named
        page.get_by_role("button", name="Use the suggestion").click()
        self.assertRegex(page.input_value("#total"), r"^\d[\d,]*$")

    def test_no_tab_scrolls_the_page_sideways_on_a_tablet_or_a_phone(self):
        self.seed()
        for width in (768, 360):
            page = self.page(width=width, height=900)
            self.sign_in(page)
            for tab in ("actuals", "forecast", "how", "settings"):
                page.goto(self.url(tab))
                page.wait_for_load_state("load")
                self.assertLessEqual(page.evaluate("document.scrollingElement.scrollWidth - window.innerWidth"), 1, (width, tab))
            page.close()

    def test_every_control_has_a_focus_ring_and_a_24_px_target_on_a_phone(self):
        self.seed()
        page = self.page(width=360, height=900)
        self.sign_in(page)
        page.goto(self.url())
        small = page.evaluate("""() => [...document.querySelectorAll('main a[href], main button, main select, main input:not([type=hidden])')].filter(e => {
            const r = e.getBoundingClientRect(); if (!(r.width > 0 && r.height > 0)) return false; const l = e.closest('label');
            const t = (l && e.tagName === 'INPUT' && (e.type === 'checkbox' || e.type === 'radio') ? l : e).getBoundingClientRect();
            return (t.height < 24 - 0.5) && !(e.tagName === 'A' && getComputedStyle(e).display === 'inline'); }).length""")
        self.assertEqual(small, 0)
        page.close()

    # Phase BJ (owner, 2026-11-04: "entry is manual on site per interval"): the grid to type a week into.
    def _entry_page(self, width=1280, height=900):
        self.seed()
        page = self.page(width=width, height=height)
        self.sign_in(page)
        page.goto(self.url("actuals"))
        page.wait_for_load_state("load")
        form = page.locator("form[data-entry-form]")
        form.locator("select[name=week]").select_option(index=form.locator("select[name=week] option").count() - 2)   # last week: this week still has days to come
        return page, form

    def _paste(self, page, text):
        page.evaluate("""(text) => { const el = document.activeElement; const dt = new DataTransfer(); dt.setData('text', text);
            el.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true})); }""", text)
        return page.evaluate("""() => [...document.querySelectorAll('table[data-entry-grid="offered"] input')].filter(b => b.value !== '').map(b => [Number(b.dataset.i), Number(b.dataset.d), b.value])""")

    def test_the_typed_grid_is_built_in_the_programs_interval(self):
        page, form = self._entry_page()
        slots = 1440 // self.app.extensions["volumes"].step(self.key)
        self.assertEqual(form.locator('table[data-entry-grid="offered"] input').count(), 7 * slots)
        self.assertEqual(form.locator('table[data-entry-grid="aht"] input').count(), 7 * slots)

    def test_a_block_with_its_header_and_times_goes_where_they_say(self):
        page, form = self._entry_page()
        step = self.app.extensions["volumes"].step(self.key)
        form.locator('table[data-entry-grid="offered"] input[data-i="0"][data-d="6"]').focus()          # pasted anywhere: the labels decide
        got = self._paste(page, "Interval\tSun\tMon\n09:00\t1,5\t2\n10:00\t3\t4")
        self.assertEqual(got, [[540 // step, 0, "15"], [540 // step, 1, "2"], [600 // step, 0, "3"], [600 // step, 1, "4"]])
        expect(form.locator("[data-entry-note]")).to_contain_text("4 cells filled")

    def test_a_bare_block_goes_down_and_across_from_its_cell(self):
        page, form = self._entry_page()
        form.locator('table[data-entry-grid="offered"] input[data-i="18"][data-d="3"]').focus()
        self.assertEqual(self._paste(page, "5\t6\n7\t8"), [[18, 3, "5"], [18, 4, "6"], [19, 3, "7"], [19, 4, "8"]])

    def test_numbers_that_do_not_fit_the_grid_are_left_out_and_said(self):
        page, form = self._entry_page()
        form.locator('table[data-entry-grid="offered"] input[data-i="0"][data-d="0"]').focus()
        got = self._paste(page, "Interval\tSun\tMon\n09:07\t1\t2\n09:00\t3\t4")
        step = self.app.extensions["volumes"].step(self.key)
        self.assertEqual(got, [[540 // step, 0, "3"], [540 // step, 1, "4"]])
        expect(form.locator("[data-entry-note]")).to_contain_text("2 pasted numbers did not fit")

    def test_enter_and_the_arrow_keys_move_down_the_column(self):
        page, form = self._entry_page()
        box = form.locator('table[data-entry-grid="offered"] input[data-i="10"][data-d="3"]')
        box.focus()
        page.keyboard.type("5")
        page.keyboard.press("Enter")
        page.keyboard.type("6")
        page.keyboard.press("ArrowUp")
        self.assertEqual(page.evaluate("[document.activeElement.dataset.i, document.activeElement.dataset.d]"), ["10", "3"])
        page.keyboard.press("ArrowDown")
        page.keyboard.press("ArrowDown")
        self.assertEqual(page.evaluate("[document.activeElement.dataset.i, document.activeElement.dataset.d]"), ["12", "3"])

    def test_a_typed_week_is_checked_and_then_saved(self):
        page, form = self._entry_page()
        week_iso = form.locator("select[name=week]").input_value()
        self.addCleanup(lambda: self.store.delete_volume_days(self.key, "Phone", "2000-01-01", "2100-01-01"))
        step = self.app.extensions["volumes"].step(self.key)
        per_hour = 60 // step
        for hour, value, aht in ((9, "40", "300"), (10, "55", "320")):
            form.locator('table[data-entry-grid="offered"] input[data-i="%d"][data-d="2"]' % (hour * per_hour)).fill(value)
        form.locator("details summary").click()
        form.locator('table[data-entry-grid="aht"] input[data-i="%d"][data-d="2"]' % (9 * per_hour)).fill("300")
        form.get_by_role("button", name="Check").click()
        page.wait_for_load_state("load")
        expect(page.get_by_text("The table is good")).to_be_visible()
        page.get_by_role("button", name="Save", exact=True).click()
        page.wait_for_load_state("load")
        from datetime import date, timedelta
        week = date.fromisoformat(week_iso)
        tuesday = next((week + timedelta(days=k)).isoformat() for k in range(7) if ((week + timedelta(days=k)).weekday() + 1) % 7 == 2)
        held = {r["minute"]: (r["offered"], r["aht"]) for r in self.store.volume_rows(self.key, "Phone", tuesday, tuesday)}
        self.assertEqual((held[9 * 60], held[10 * 60]), ((40, 300.0), (55, None)))             # the typed day replaced the seeded one as a whole

    def test_a_mistake_is_refused_in_words_and_nothing_is_kept(self):
        page, form = self._entry_page()
        form.locator('table[data-entry-grid="offered"] input[data-i="3"][data-d="2"]').fill("lots")
        before = len(self.store.volume_days(self.key, "Phone"))
        form.get_by_role("button", name="Check").click()
        page.wait_for_load_state("load")
        expect(page.get_by_text("Nothing was saved")).to_be_visible()
        self.assertEqual(len(self.store.volume_days(self.key, "Phone")), before)

    def test_leaving_a_grid_with_typed_numbers_asks_first_and_an_empty_or_sent_one_does_not(self):
        asks = "() => { const e = new Event('beforeunload', {cancelable: true}); window.dispatchEvent(e); return e.defaultPrevented; }"
        page, form = self._entry_page()
        self.assertFalse(page.evaluate(asks))                                        # nothing typed: no question
        form.locator('table[data-entry-grid="offered"] input[data-i="18"][data-d="2"]').click()
        page.keyboard.type("12")
        self.assertTrue(page.evaluate(asks))                                         # typed, not sent: the browser is asked to confirm
        form.get_by_role("button", name="Clear the grid").click()
        self.assertFalse(page.evaluate(asks))                                        # cleared: nothing to lose
        form.locator('table[data-entry-grid="offered"] input[data-i="18"][data-d="3"]').focus()
        self._paste(page, "5\t6")
        self.assertTrue(page.evaluate(asks))                                         # a paste counts as typing
        form.get_by_role("button", name="Check").click()
        page.wait_for_load_state("load")
        expect(page.get_by_text("The table is good")).to_be_visible()                # sending it for the check is not leaving: the answer came
        self.assertFalse(page.evaluate(asks))
        page.close()

    def test_the_arrow_keys_cross_a_cell_only_from_its_edge_and_a_skip_link_leaves_the_grid(self):
        page, form = self._entry_page()
        box = form.locator('table[data-entry-grid="offered"] input[data-i="18"][data-d="2"]')
        box.focus()
        page.keyboard.type("123")
        page.keyboard.press("ArrowLeft")                                              # inside the number: the caret moves, the cell stays
        self.assertEqual(page.evaluate("[document.activeElement.dataset.i, document.activeElement.dataset.d]"), ["18", "2"])
        page.keyboard.press("ArrowRight")
        page.keyboard.press("ArrowRight")                                             # at the end of the text: on to the next day
        self.assertEqual(page.evaluate("[document.activeElement.dataset.i, document.activeElement.dataset.d]"), ["18", "3"])
        page.keyboard.press("ArrowLeft")                                              # that cell is empty, so its edge is here
        self.assertEqual(page.evaluate("[document.activeElement.dataset.i, document.activeElement.dataset.d]"), ["18", "2"])
        form.locator("a.skip-in").focus()
        page.keyboard.press("Enter")
        page.keyboard.press("Tab")
        self.assertEqual(page.evaluate("document.activeElement.textContent.trim()"), "Check")

    def test_numbers_typed_in_new_york_time_are_checked_as_moved_and_the_forecast_can_be_shown_in_either_zone(self):
        page, form = self._entry_page()
        form.locator("select[name=source_tz]").select_option("America/New_York")
        step = self.app.extensions["volumes"].step(self.key)
        form.locator('table[data-entry-grid="offered"] input[data-i="%d"][data-d="2"]' % (9 * 60 // step)).fill("55")
        form.get_by_role("button", name="Check").click()
        page.wait_for_load_state("load")
        expect(page.get_by_text("Read in New York time and kept in Cairo time")).to_be_visible()
        expect(page.get_by_text("The table is good")).to_be_visible()
        page.goto(self.url("forecast"))
        page.fill("#total", "1000")
        page.locator("select[name=show_tz]").select_option("America/New_York")
        page.get_by_role("button", name="Work it out").click()
        page.wait_for_load_state("load")
        expect(page.get_by_text("Shown in New York time")).to_be_visible()
        rows = page.evaluate("""() => [...document.querySelectorAll('#tbl-calls tbody td')].map(td => parseInt(td.textContent, 10) || 0).reduce((a, b) => a + b, 0)""")
        self.assertEqual(rows, 1000)

    def test_clear_empties_the_grid_and_an_empty_grid_says_so(self):
        page, form = self._entry_page()
        form.locator('table[data-entry-grid="offered"] input[data-i="3"][data-d="2"]').fill("7")
        form.get_by_role("button", name="Clear the grid").click()
        self.assertEqual(page.evaluate("[...document.querySelectorAll('table[data-entry-grid] input')].filter(b => b.value !== '').length"), 0)
        form.get_by_role("button", name="Check").click()
        page.wait_for_load_state("load")
        expect(page.get_by_text("no numbers")).to_be_visible()

    def test_the_typed_grid_works_on_a_phone_without_widening_the_page(self):
        for width in (360, 320):
            page, form = self._entry_page(width=width)
            self.assertLessEqual(page.evaluate("document.scrollingElement.scrollWidth - window.innerWidth"), 1, width)
            small = page.evaluate("""() => [...document.querySelectorAll('input[data-d]')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.height < 23.5; }).length""")
            self.assertEqual(small, 0, width)
            page.close()

    # Phase BJ: the questions about the week.
    def _forecast_page(self, width, height=900):
        self.seed()
        self.addCleanup(lambda: self.store.set_volume_drivers(self.key, {}, 1))
        page = self.page(width=width, height=height)
        self.sign_in(page)
        page.goto(self.url("forecast"))
        page.wait_for_load_state("load")
        return page

    def test_the_questions_open_without_widening_the_page_and_every_control_is_big_enough(self):
        for width in (1280, 768, 360, 320):
            page = self._forecast_page(width)
            page.evaluate("document.querySelectorAll('main details').forEach(d => { d.open = true; })")
            self.assertLessEqual(page.evaluate("document.scrollingElement.scrollWidth - window.innerWidth"), 1, width)
            small = page.evaluate("""() => [...document.querySelectorAll('main a[href], main button, main select, main input:not([type=hidden])')].filter(e => {
                const r = e.getBoundingClientRect(); if (!(r.width > 0 && r.height > 0)) return false; const l = e.closest('label');
                const t = (l && e.tagName === 'INPUT' && (e.type === 'checkbox' || e.type === 'radio') ? l : e).getBoundingClientRect();
                return (t.height < 24 - 0.5) && !(e.tagName === 'A' && getComputedStyle(e).display === 'inline'); }).map(e => e.outerHTML.slice(0, 80))""")
            self.assertEqual(small, [], width)
            page.close()

    def test_an_event_added_in_the_browser_shows_up_as_a_step_of_the_suggestion(self):
        page = self._forecast_page(1280)
        page.get_by_text("Help with the number (optional)").click()
        page.get_by_text("Promotions, launches, outages and holidays").click()
        form = page.locator("form[aria-label='Add a promotion or event']")
        week = page.locator("form[aria-label='Choose the week and type the calls'] select[name=week]").input_value()
        from datetime import date, timedelta
        start = date.fromisoformat(week) + timedelta(days=2)
        form.locator("input[name=name]").fill("Spring sale")
        form.locator("input[name=start]").fill(start.isoformat())
        form.locator("input[name=end]").fill((start + timedelta(days=2)).isoformat())
        form.locator("input[name=change]").fill("30")
        form.get_by_role("button", name="Add the event").click()
        page.wait_for_load_state("load")
        expect(page.get_by_text("Added the promotion Spring sale.")).to_be_visible()
        expect(page.locator("#wf-h")).to_be_visible()
        expect(page.locator("section[aria-labelledby=wf-h]")).to_contain_text("Spring sale (+30%)")
        expect(page.locator("section[aria-labelledby=wf-h]")).to_contain_text("Tue, Wed, Thu")

    def test_a_wrong_answer_is_refused_in_words_and_keeps_what_was_typed(self):
        page = self._forecast_page(1280)
        page.get_by_text("Help with the number (optional)").click()
        page.get_by_text("Promotions, launches, outages and holidays").click()
        form = page.locator("form[aria-label='Add a promotion or event']")
        form.locator("input[name=name]").fill("Spring sale")
        form.locator("input[name=change]").fill("900")
        form.get_by_role("button", name="Add the event").click()
        page.wait_for_load_state("load")
        expect(page.get_by_text("is in percent, more than -100")).to_be_visible()
        self.assertEqual(page.locator("form[aria-label='Add a promotion or event'] input[name=name]").input_value(), "Spring sale")

    def test_the_agents_definitions_copy_to_the_clipboard_and_the_workbook_downloads(self):
        self.seed()
        ctx = self.browser.new_context(viewport={"width": 1280, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
        self.addCleanup(ctx.close)
        page = ctx.new_page()
        self.sign_in(page)
        page.goto(self.url("forecast"))
        page.fill("#total", "8000")
        page.get_by_role("button", name="Work it out").click()
        page.wait_for_load_state("load")
        page.get_by_text("Use =AGENTS() in your own Excel").click()
        page.get_by_role("button", name="Copy the definitions").click()
        expect(page.get_by_text("Copied: paste it into Refers to.")).to_be_visible()
        text = page.evaluate("navigator.clipboard.readText()")
        self.assertIn("AGENTS\n=LAMBDA(calls, aht, interval, target, secs, maxocc", text)
        self.assertIn("SERVICELEVEL\n=LAMBDA(", text)
        with page.expect_download() as got:
            page.get_by_role("link", name="Download with live =AGENTS formulas (Excel)").click()
        self.assertTrue(got.value.suggested_filename.startswith("Volumes_Phone_formulas_"))

    def test_weeks_of_history_can_be_changed_and_a_week_left_out(self):
        page = self._forecast_page(1280)
        page.fill("input[name=hist_weeks]", "4")
        page.fill("#total", "8000")
        page.get_by_role("button", name="Work it out").click()
        page.wait_for_load_state("load")
        expect(page.get_by_text("Weeks behind the pattern (4 used")).to_be_visible()
        page.get_by_text("Weeks behind the pattern").click()
        page.locator("input[name=skip]").first.check()
        page.get_by_role("button", name="Work it out").click()
        page.wait_for_load_state("load")
        expect(page.get_by_text("left out by you")).to_be_visible()


BL_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_bl" / "screens"


class TheBlScreensInTheBrowser(unittest.TestCase):
    """Phase BL (owner, 2026-11-07): the new volumes screens in a real browser, on a desktop and on a phone: the hours worked and the sites on the
    Settings tab, a holiday that closes a day in the event form, and the months ahead at its three levels. Each is used by typing and clicking, none
    scrolls the page sideways, and the controls are a 24 px target."""

    setUpClass = classmethod(ThePhaseVInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(ThePhaseVInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    seed = TheVolumesInTheBrowser.seed
    url = TheVolumesInTheBrowser.url

    def sideways(self, page):
        return page.evaluate("document.documentElement.scrollWidth - window.innerWidth")

    def small_targets(self, page, selector):
        return page.evaluate("""(sel) => [...document.querySelectorAll(sel)].map(e => e.getBoundingClientRect())
                                  .filter(r => r.width > 0 && r.height > 0 && r.height < 24 - 0.5).length""", selector)

    def clean_up(self):
        vb = self.app.extensions["volumes"]
        self.store.set_volume_settings(self.key, {}, 1)
        self.store.set_volume_drivers(self.key, {}, 1)
        vb.store.set_volume_settings(self.key, {}, 1)

    def test_hours_and_sites_are_typed_on_the_settings_tab(self):
        self.seed()
        self.addCleanup(self.clean_up)
        BL_SCREENS.mkdir(parents=True, exist_ok=True)
        for width, name in ((1280, "desktop"), (390, "phone")):
            page = self.page(width=width, height=900)
            self.sign_in(page)
            page.goto(self.url("settings"))
            page.get_by_label("Phone Mon opens").fill("09:00")
            page.get_by_label("Phone Mon closes").fill("21:00")
            page.get_by_label("Phone Sun closed").check()
            page.get_by_role("button", name="Save the settings").click()
            expect(page.locator("p.flash").first).to_contain_text("Saved the settings")
            expect(page.get_by_label("Phone Mon opens")).to_have_value("09:00")
            expect(page.get_by_label("Phone Sun closed")).to_be_checked()
            if name == "desktop":
                page.get_by_label("Site name").fill("Internal")
                page.get_by_role("button", name="Add the site").click()
                page.get_by_label("Site name").fill("Sutherland")
                page.get_by_role("button", name="Add the site").click()
                expect(page.locator("p.flash").first).to_contain_text("Added the site Sutherland")
                rule = page.locator("form[aria-label='Add a rule']")
                rule.get_by_label("Channel").select_option("Email")
                for day in ("Mon", "Tue", "Wed", "Thu", "Fri"):
                    rule.get_by_label(day, exact=True).check()
                rule.get_by_label("From").fill("00:00")
                rule.get_by_label("To").fill("24:00")
                rule.get_by_label("Internal").fill("60")
                rule.get_by_label("Sutherland").fill("40")
                rule.get_by_role("button", name="Add the rule").click()
                expect(page.locator("p.flash").first).to_contain_text("Added the rule")
                expect(page.get_by_role("cell", name="Internal 60%, Sutherland 40%")).to_be_visible()
                expect(page.get_by_text("has no rule, so it goes to Internal").first).to_be_visible()
            self.assertLessEqual(self.sideways(page), 1, name)
            self.assertEqual(self.small_targets(page, "button, a.button"), 0, name)
            page.screenshot(path=str(BL_SCREENS / f"settings_hours_sites_{name}.png"), full_page=True)
            page.close()

    def test_a_holiday_that_closes_a_day_is_added_in_the_event_form(self):
        self.seed()
        self.addCleanup(self.clean_up)
        page = self.page(width=1280, height=900)
        self.sign_in(page)
        page.goto(self.url("forecast"))
        form = page.locator("form[aria-label='Add a promotion or event']")
        if not form.is_visible():
            if not page.get_by_text("Promotions, launches, outages and holidays").is_visible():
                page.get_by_text("Help with the number (optional)").click()
            page.get_by_text("Promotions, launches, outages and holidays").click()
        form.get_by_label("Kind").select_option("Holiday")
        form.get_by_label("Name").fill("Founders day")
        form.get_by_label("Worked").select_option("closed")
        form.get_by_role("button", name="Add the event").click()
        expect(page.locator("p.flash").first).to_contain_text("Added the holiday Founders day")
        expect(page.get_by_role("cell", name="Closed").first).to_be_visible()
        self.assertLessEqual(self.sideways(page), 1)
        BL_SCREENS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(BL_SCREENS / "holiday_closed_desktop.png"), full_page=True)

    def test_the_months_ahead_at_its_three_levels_on_a_desktop_and_a_phone(self):
        self.seed()
        self.addCleanup(self.clean_up)
        BL_SCREENS.mkdir(parents=True, exist_ok=True)
        for width, name in ((1280, "desktop"), (390, "phone")):
            page = self.page(width=width, height=900)
            self.sign_in(page)
            page.goto(self.url("outlook"))
            expect(page.get_by_role("heading", name="Phone: the months ahead")).to_be_visible()
            expect(page.get_by_text("26 weeks").first).to_be_visible()        # eight weeks of history: the trend alone, and it says so
            expect(page.get_by_role("columnheader", name="Expected")).to_be_visible()
            self.assertLessEqual(self.sideways(page), 1, f"year {name}")
            page.screenshot(path=str(BL_SCREENS / f"months_year_{name}.png"), full_page=True)
            level = page.locator("p[aria-label='Level']")
            level.get_by_role("link", name="Weeks", exact=True).click()
            expect(page.get_by_role("link", name="Open this week").first).to_be_visible()
            self.assertLessEqual(self.sideways(page), 1, f"weeks {name}")
            page.screenshot(path=str(BL_SCREENS / f"months_weeks_{name}.png"), full_page=True)
            page.locator("p[aria-label='Level']").get_by_role("link", name="Days", exact=True).click()
            expect(page.get_by_role("columnheader", name="Events and holidays")).to_be_visible()
            self.assertLessEqual(self.sideways(page), 1, f"days {name}")
            self.assertEqual(self.small_targets(page, ".chan a.button"), 0, name)
            page.screenshot(path=str(BL_SCREENS / f"months_days_{name}.png"), full_page=True)
            page.get_by_role("link", name="Open this week in the forecast").click()
            page.wait_for_load_state("load")
            self.assertRegex(page.locator("#total").input_value(), r"^[\d,]+$")
            page.close()


BM_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_bm" / "screens"


class TheBmScreensInTheBrowser(unittest.TestCase):
    """Phase BM (owner, 2026-11-10): the forecast section rebuilt, in a real browser on a desktop and on a phone: the three numbered steps, the
    interval picked with a click and with the keyboard, the page read in another time zone, the table of methods with a number to take, and the
    Staffing page. Nothing scrolls the page sideways and every control is a 24 px target."""

    setUpClass = classmethod(ThePhaseVInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(ThePhaseVInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    seed = TheVolumesInTheBrowser.seed
    url = TheVolumesInTheBrowser.url
    sideways = TheBlScreensInTheBrowser.sideways
    small_targets = TheBlScreensInTheBrowser.small_targets

    def test_the_three_steps_the_interval_and_the_zone(self):
        vb = self.seed()
        BM_SCREENS.mkdir(parents=True, exist_ok=True)
        coarse = vb.every_choices(self.key)[-1]
        for width, name in ((1280, "desktop"), (390, "phone")):
            page = self.page(width=width, height=900)
            self.sign_in(page)
            page.goto(self.url("forecast"))
            nav = page.get_by_role("navigation", name="Volumes")
            for label in ("1. Data", "2. Forecast", "3. Staffing"):
                expect(nav.get_by_role("link", name=label)).to_be_visible()
            page.locator("#total").fill("7000")
            page.get_by_role("button", name="Work it out").click()
            expect(page.locator("#fc-summary")).to_contain_text("7,000 contacts, not saved yet")
            self.assertLessEqual(self.sideways(page), 1, name)
            self.assertEqual(self.small_targets(page, "button, a.button"), 0, name)
            page.wait_for_timeout(600)   # let the page change finish, so the picture is of this page only
            page.screenshot(path=str(BM_SCREENS / f"forecast_{name}.png"), full_page=True)
            if coarse != vb.step(self.key):
                group = page.get_by_role("group", name="Interval")
                link = group.get_by_role("link", name=f"{coarse} minutes")
                if name == "desktop":
                    link.click()
                else:
                    link.focus()
                    page.keyboard.press("Enter")
                expect(page.get_by_text(f"Shown every {coarse} minutes")).to_be_visible()
                expect(page.locator("#total")).to_have_value(re.compile(r"^7,?000$"))     # the number typed came along
                self.assertEqual(page.locator("#tbl-calls tbody tr").count(), 1440 // coarse)
            page.get_by_label("Show times in").select_option("America/New_York")
            page.get_by_role("button", name="Work it out").click()
            expect(page.get_by_text("Shown in New York time").first).to_be_visible()
            self.assertLessEqual(self.sideways(page), 1, name)
            page.wait_for_timeout(600)   # let the page change finish, so the picture is of this page only
            page.screenshot(path=str(BM_SCREENS / f"forecast_hour_new_york_{name}.png"), full_page=True)
            page.close()

    def test_a_methods_number_is_taken_with_one_press(self):
        self.seed()
        page = self.page(width=1280, height=900)
        self.sign_in(page)
        page.goto(self.url("forecast"))
        if not page.get_by_role("heading", name="How well each method did on your own weeks").is_visible():
            page.get_by_text("Help with the number (optional)").click()
        expect(page.get_by_role("heading", name="How well each method did on your own weeks")).to_be_visible()
        row = page.get_by_role("row").filter(has=page.get_by_role("rowheader", name=re.compile(r"^Last week")))
        said = row.get_by_role("cell").nth(0).inner_text().strip()
        row.get_by_role("button").click()
        expect(page.locator("#total")).to_have_value(said)
        page.wait_for_timeout(600)
        page.screenshot(path=str(BM_SCREENS / "methods_desktop.png"), full_page=True)
        page.close()

    def test_the_staffing_page(self):
        self.seed()
        for width, name in ((1280, "desktop"), (390, "phone")):
            page = self.page(width=width, height=900)
            self.sign_in(page)
            page.goto(self.url("staffing"))
            expect(page.get_by_text("There is no forecast for this week yet")).to_be_visible()
            page.get_by_role("link", name="Type the week's contacts on the Forecast tab").click()
            page.locator("#total").fill("7000")
            page.get_by_role("button", name="Save this forecast").click()
            page.get_by_role("navigation", name="Volumes").get_by_role("link", name="3. Staffing").click()
            expect(page.get_by_role("heading", name="People needed on the floor, like FT Wise")).to_be_visible()
            expect(page.get_by_role("link", name="Download the requirement tabs (Excel)")).to_be_visible()
            self.assertEqual(page.locator("#tbl-calls").count(), 0)
            self.assertLessEqual(self.sideways(page), 1, name)
            self.assertEqual(self.small_targets(page, "button, a.button"), 0, name)
            page.wait_for_timeout(600)   # let the page change finish, so the picture is of this page only
            page.screenshot(path=str(BM_SCREENS / f"staffing_{name}.png"), full_page=True)
            page.goto(self.url("forecast"))
            page.get_by_role("button", name="Remove the saved one").click()
            page.close()


BS_SCREENS = Path(__file__).resolve().parents[2] / "evidence" / "phase_bs" / "screens"


class TheBsCapacityInTheBrowser(unittest.TestCase):
    """Phase BS (owner, 2026-11-18: "then add capacity plan"): the Capacity tab in a real browser on a desktop and on a phone: the figures typed and
    saved, the week-by-week table and the suggested class, a short week named in words, nothing scrolling the page sideways."""

    setUpClass = classmethod(ThePhaseVInTheBrowser.setUpClass.__func__)
    tearDownClass = classmethod(ThePhaseVInTheBrowser.tearDownClass.__func__)
    page = InTheBrowser.page
    sign_in = InTheBrowser.sign_in
    seed = TheVolumesInTheBrowser.seed
    url = TheVolumesInTheBrowser.url
    sideways = TheBlScreensInTheBrowser.sideways
    small_targets = TheBlScreensInTheBrowser.small_targets

    def test_the_capacity_tab(self):
        self.seed()
        self.addCleanup(lambda: self.store.set_volume_settings(self.key, {}, 1))
        BS_SCREENS.mkdir(parents=True, exist_ok=True)
        for width, name in ((1280, "desktop"), (390, "phone")):
            page = self.page(width=width, height=900)
            self.sign_in(page)
            page.goto(self.url("capacity"))
            expect(page.get_by_role("heading", name="Volumes: capacity plan")).to_be_visible()
            page.get_by_label("Head count today").fill("2")
            page.get_by_label("Attrition, % a month").fill("3")
            page.get_by_role("button", name="Save and work it out").click()
            expect(page.get_by_role("heading", name="The plan, week by week")).to_be_visible()
            expect(page.get_by_role("status").filter(has_text="Short from the week of")).to_contain_text("Start a class of")
            expect(page.get_by_text(re.compile(r"^short \d")).first).to_be_visible()
            expect(page.get_by_role("link", name="Download the plan (Excel)")).to_be_visible()
            self.assertLessEqual(self.sideways(page), 1, name)
            self.assertEqual(self.small_targets(page, "button, a.button"), 0, name)
            page.wait_for_timeout(600)   # let the page change finish, so the picture is of this page only
            page.screenshot(path=str(BS_SCREENS / f"capacity_{name}.png"), full_page=True)
            page.close()
