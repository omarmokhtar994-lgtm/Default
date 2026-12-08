# Headcount week over week (Phase CC) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Headcount page per LOB that tracks headcount week over week from the schedules in use, captures a reason for every join and leave, and gives the Capacity plan a measured attrition rate as a hint.

**Architecture:** Pure counting in `webapp/headcount.py` (a week's roster from its schedule, week-to-week comparison, monthly attrition); `HeadcountBook` reads each week's schedule through `DayBook.version` (the same week the RTA shows) and keeps reasons in a new `hc_moves` table; a new route area `headcount` renders the page and an Excel download.

**Tech Stack:** Flask, Jinja, SQLite, openpyxl; no new dependency.

**Spec:** the owner's request of 2026-12-08: "Something to track HC changes WoW and to be captured also"; defaults stated in the chat the same day (source: schedules in use; joined/left by name; leave all week is not a leaver; reasons captured; measured attrition as a hint only).

## Global Constraints
- Strict CSP: no inline script, style or event handlers. Sentence-case copy. `© 2026 Omar Mokhtar. All rights reserved.` in the first 4 lines of every new file. Made-up "Associate NN" names in tests and screens.
- Nothing is invented: a week with no schedule is "no schedule", never zero; the Capacity plan's head count and attrition are never filled in from here (hint only, Phase BS ruling).
- Rights: viewing uses `schedules_view`; saving a reason uses `schedules_change`. The page opens only for programs the person has (as every program page).
- `hc_moves` joins `QUIET_TABLES` (no RTA day is built from it).

## Review Focus
1. A week with no schedule between two weeks that have one: the later week compares with the last week that had one and says so; nobody is a leaver because of the gap.
2. A person on leave all week (every non-off day "Leave"): counted as on leave, still in headcount, not a leaver.
3. A name that returns after weeks away: a joiner again (reason "Return"), not a duplicate.
4. A reason saved for a name not joined/left that week, or an unknown reason, is refused in words.
5. Merged LOBs or a program the person lacks: 403 as other program pages.

---

### Task 1: Counting (`webapp/headcount.py`)
**Interfaces — Produces:** `REASONS_JOINED = ("New hire", "Transfer in", "Return", "Other")`; `REASONS_LEFT = ("Resigned", "Terminated", "Transfer out", "Long leave", "Other")`; `roster(week: dict) -> Dict[str, Dict[str, str]]` (name -> {"language", "tl", "state": "working"|"leave"|"off"}); `compare(prev, cur) -> {"joined": [...], "left": [...]}` sorted; `rows(weeks: List[Tuple[date, Optional[dict]]]) -> List[dict]` with keys week, hc, working, on_leave, joined, left, net, attrition (left / previous hc x 100, None for the first), compared_with (the week compared to), by_language, by_tl; `monthly_attrition(rows, last=12) -> Optional[float]` = sum(left) / mean(previous hc) x 4.345 / weeks counted x 100, None under 2 compared weeks.
- [ ] Tests `TheCounting` in `webapp/tests/test_cc_headcount.py`: a made-up week list covering a join, a leave, leave all week, a gap week, a return; exact counts; attrition arithmetic by hand.
- [ ] Watch them fail; implement; pass; commit.

### Task 2: `HeadcountBook` and `hc_moves`
**Interfaces — Produces:** `HeadcountBook(store, days)`; `.weeks(program, last=12) -> List[dict]` (Task 1 rows plus "reasons": {(kind, name): {reason, note, by, at}} and "tm": team_of per week); `.set_reason(program, week_start, name, kind, reason, note, user_id)` (ValueError for a name not joined/left that week, unknown reason, note over 200 characters); table `hc_moves(program, week_start, associate, kind, reason, note, user_id, at, primary key(program, week_start, associate, kind))`.
- [ ] Tests `TheBook` on the made-up SAKS week (`_Overtime` fixture) with a second week uploaded with two names removed and one added.
- [ ] Watch fail; implement; pass; commit.

### Task 3: The page, download and menu
**Interfaces — Consumes:** Task 2. **Produces:** `GET /headcount` (`headcount_page`, `schedules_view`), `POST /headcount/reason` (`headcount_reason`, `schedules_change`), `GET /headcount.xlsx` (`headcount_xlsx`, `schedules_view`); menu link "Headcount" under Plan; `route_map.json` regenerated (three routes).
- Page: tiles (headcount this week, net change, joined and left over the weeks shown, measured attrition a month), the weekly table, a per-week detail (joined and left with a reason picker), breakdown by language and team manager. A team manager sees, never edits.
- [ ] Route tests `ThePage` (200, the h1 "Headcount", the counts, the reason saved and shown, the 403s, the xlsx rows equal the table); browser test `ThePhaseAAInTheBrowser.test_phase_cc_headcount` with desktop and phone screens under `evidence/phase_cc/screens/`.
- [ ] Watch fail; implement; pass; commit.

### Task 4: Capacity plan hint and docs
- [ ] Test in `test_cc_headcount.py`: the Capacity tab shows "Measured attrition from Headcount: X% a month over N weeks" next to the attrition box when Headcount has 2+ compared weeks, and never fills the box.
- [ ] Implement; `docs/howto/HEADCOUNT.md`; HANDOFF section; commit; full RTA/volumes test modules; patch.
