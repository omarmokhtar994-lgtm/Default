# Handoff: carrying on in a new chat

© 2026 Omar Mokhtar. All rights reserved.

Written Thu 15 Oct 2026, 13:11 Egypt time, at the end of Phase AI; brought up to date at 18:30, end of Phase AJ, at 23:00, end of Phase AK, on Fri 16 Oct, 00:10, end of Phase AL, at 03:05, end of Phase AM, and on Fri 16 Oct, about 19:50, end of Phase AN. A new chat reads `CLAUDE.md` (it loads by itself)
and then this file. Together they hold the rules, the owner's ways of working, where the work stands and how to
check it. What they cannot hold is the chat itself: when something here is not enough, the record is in git
(`git log`), the plans (`docs/superpowers/plans/`) and each phase's evidence (`evidence/phase_*/`).

## The owner and how they work

- Omar Mokhtar, the owner. Runs workforce planning and real-time (RTA) for call-centre programs (for example SAKS,
  NMG Tier 2). Sends requests as a numbered list, often typed fast on a phone: read for meaning, not spelling.
- Chat replies in caveman style (terse fragments, no filler, every technical fact kept). Code, commits, docs and
  evidence in plain normal prose, sentence case.
- Prefers efficiency: no check-ins between tasks, no "should I continue?". When the owner says go ahead, carry the
  whole phase through to the package without stopping ("Don't stop until u finish").
- Wants a final, working result: hunt for bugs before calling it done, and say plainly what was not done.
- Ask only about decisions that are the owner's (samples, behaviour changes, new dependencies, anything visual). Take
  the sensible default for the rest and record it as a ruling with what it costs if wrong.
- Times in Egypt time (Africa/Cairo). The container's clock is UTC.

## Skills at each step (owner, 2026-10-15)

Load each with the Skill tool at the step it covers; following it from memory does not count.

- Every fix and feature: systematic-debugging for any bug (root cause first); test-driven-development (a failing test
  first); verification-before-completion (evidence before saying anything is done).
- Each phase: writing-plans, then executing-plans, inline. subagent-driven-development and requesting-code-review only
  when the owner asks.
- Engine (CP-SAT): cpsat-engine-modeling with TDD for any engine change or diagnosis.
- Tests and Python: python-testing-patterns; property-based-testing (Hypothesis is a new dependency: ask first);
  python-error-handling and python-anti-patterns on changed code only; python-performance-optimization before long
  full-CPU runs.
- Website design: frontend-design, ui-ux-pro-max, and the account's design-taste-frontend, impeccable and design-md.
  New libraries and visual changes go to the owner as samples first.
- Website review before shipping: web-interface-guidelines on changed files; better-interface, better-accessibility,
  better-colors, better-layout, better-typography, better-ui, better-writing; web-quality-audit, accessibility,
  best-practices, performance, core-web-vitals. interface-review only on /interface-review.
- Browser checks: webapp-testing (Playwright screens) and playwright-cli.
- Security: security-and-hardening for sign-in, sessions, uploads, group links, secrets or outbound posts.
- Server logs: observability-and-instrumentation (a metrics stack is a new dependency: ask).
- Records: documentation-and-adrs in the repo's own layout (plans, evidence); changelog-generator for release notes.
- External reviews (for example ChatGPT): receiving-code-review.
- Motion only if an approved sample needs it: gsap-*, lenis, react-bits (ideas only, ported to plain CSS and JS).
- Other: graphify only on /graphify; find-skills to look for new skills; img2threejs only if asked.
- Style: caveman for chat replies; the Karpathy guidelines in CLAUDE.md for code.
- Plugins (owner, 2026-10-15): Superpowers (the superpowers:* process skills: brainstorming, writing and executing
  plans, TDD, systematic debugging, verification, finishing a branch); Headroom (headroom:peek and headroom:headroom
  to read large files and logs, such as app.py or the suite logs, in parts); burn (burn:burn, the session's cost,
  when asked or at the end of a phase); claude-code-setup (claude-code-setup:claude-automation-recommender, hooks and
  automation suggestions, which go to the owner before anything is set); security: the claude-security / Security
  Guidance plugin is not installed in these sessions, so security-review (on the branch's changes) and
  security-and-hardening stand in for it.

## Safety rules the owner set (still in force)

- The server's private key stays with the owner. Never ask for it, never send it, never put it in the repository or
  chat. Do not go looking for key, address or password details in old chats or files.
- Notification secrets (SMTP passwords, bot tokens, Teams and Slack links) live only on the server, never in the
  repository or chat. Passwords never on command lines, never stored or logged.
- Real employee names never in fixtures, samples or screens: made-up "Associate NN" names only.
- This session cannot reach the owner's Oracle server or Cloud Shell. The owner installs every package themselves.

## The project

- **Engine** (`engine/`, release RC9.2.2): an OR-Tools CP-SAT scheduler that builds a week's schedule from an input
  workbook. Untouched since the website phases began; protected files and folders are listed in `CLAUDE.md`.
- **Team Scheduler website** (`webapp/`): Flask, Jinja, SQLite (`store.py`), vanilla JS (`static/app.js`), one
  stylesheet (`static/app.css`), served by waitress behind Caddy on an Oracle Cloud Always Free server. Design rules:
  `webapp/DESIGN.md` (v4 "shift desk", three looks, Graphite night by default).
- Website rules: strict CSP (no inline script, style or event handlers); sentence-case copy; the line
  `© 2026 Omar Mokhtar. All rights reserved.` in the first 4 lines of every website file; CSRF on every POST.
- Pages: Home, RTA (`/day`: Timeline, Interval board, Adherence, Find a time, Overtime and VTO, Channels, Rescue the
  day, Fix breaks, Change several breaks), Overview, Wallboard, Handover, Weeks, Schedules, Runs, Leave and swaps,
  Analysis, Programs, Exports, Team, People, Departments and people, Notifications, Coaching, My week (associates).
- Branch: the session's designated branch (Phase AJ: `ccr-90ec94cc-a37tqk`, started from `claude/handoff-document-m6egz2`); no pull request unless asked.

## How a phase runs

1. The owner sends a list. Write `evidence/phase_xx/REQUESTS.md`: each item in their words, what it is read to
   mean, and the questions only the owner can answer. Send the questions; wait for answers.
2. Samples first for anything visual or a new library (`evidence/phase_xx/samples`).
3. Plan in `docs/superpowers/plans/YYYY-MM-DD-phase-xx-build.md`; "Rulings while building" at its end.
4. Build test first (a failing test, then the code). Never edit an old test to pass; re-pin only when the owner
   changed the contract, and say why in the test.
5. Checks, all on the final commit: the website suite, the browser tests, every page at 360 and 1440 px in both
   looks, the route sweep, the interface checklist, the release gate. Record them in `evidence/phase_xx/CHECKS.md`.
6. Package, split into parts, send them, and report in caveman style: what changed, rulings with their cost, what
   is known and left, Egypt times, screens.

## Phases BD to BG (owner, 2026-10-29 to 2026-11-03): preferences in the engine, attacks on the website, every screen size

- **BD:** a separate OFF named in an associate's Preference (or Fixed Request) is accepted for that person even when Separate OFF Days is No (`separate_off_in_preference`).
- **BE:** shift Preferences were only a Stage 1 cost. `preference_swap_polish` swaps same-day shifts between associates of one language and shift length when both get closer
  to their Preference, with every guarded measure no worse. It is published as `<id>_PREFERENCE_CANDIDATE.xlsx` beside the recommended schedule (F-35: never in its place); the
  runner validates it independently and offers it only when coverage is no worse. Shipped workbooks and the GDI week have no shift Preferences, so it does nothing there.
  The website keeps it as the version "Tool, closer to preferences" (offered, never in use by itself; Phase BG). Rule: `evidence/phase_be/REQUESTS.md`.
- **BF/BG:** `webapp/tests/test_bf_attacks.py`, `test_bg_security.py` and `evidence/phase_bg/` (crawl of every page at 1440, 768, 360 px in both looks; Tab walk; raw HTTP attacks).
  Fixed: unreadable-XML upload crash, username hints at sign-in, locked-account timing, Cross-Origin-Resource-Policy, `__Host-` session cookie, Clear-Site-Data at sign-out,
  upgrade-insecure-requests, Trusted Types, common-password refusal, `no-store` on every non-static answer, top bar overflow at 768 px, sticky top bar below 900 px, 24 px targets.
  Findings and what is left for the owner: `evidence/phase_bf/FINDINGS.md`, `evidence/phase_bg/FINDINGS.md`.
- **BH:** a finished run (DONE or REVIEW) no longer keeps the engine's `debug/` and `packages/` folders; the download zip is made without them; older runs are slimmed once at start
  (`RunQueue.slim_results`, `slim_finished_runs`). Failed and stopped runs keep everything. About 60 % less on a five-minute run. Rule and measurement: `evidence/phase_bh/REQUESTS.md`.
- **BI:** volumes (Insights, Volumes): actuals per channel (paste or upload, input-sheet layout or one row per interval), forecast of a week from a typed total, people needed with Erlang for
  service-level and volume-weighted programs, OTF (offered over forecast) and trends, every grid in the input sheet's layout with Copy for Excel. Engine untouched; the requirement workbook feeds the
  existing FT Wise and channel tabs. Plan, samples, checks: `docs/superpowers/plans/2026-11-03-phase-bi-volumes-forecast-erlang.md`, `evidence/phase_bi/`.
- **BJ (2026-11-04):** volumes read the same N whole weeks for every weekday (six by default, 3 to 26; a week with a hole is left out as a whole and an older clean week steps in), a saved forecast keeps its own grid, the planner
  is asked what the history cannot know (promotions and events, AI and automation with periods and moves between channels, year-over-year growth, last year) and sees each answer as a step of the suggestion, actuals can be typed per
  interval or filled in a downloaded draft, and the Erlang staffing is one Excel formula (`=AGENTS`) with a workbook of live formulas. Engine untouched. Plan with rulings and checks:
  `docs/superpowers/plans/2026-11-04-phase-bj-volumes-drivers-excel.md`, `evidence/phase_bj/CHECKS.md`.
  Owner ruling after delivery: the last N weeks set only the pattern; the week's total is always typed by the planner (the suggestion is shown, never used unless they press Use).
  Time zones (owner, 2026-11-04): volumes are kept in the program's zone (Settings); actuals say which zone they are in and are moved on checking; the forecast and its Excel downloads can be shown in another zone. `webapp/volumes_zone.py`; limits in the plan.
- **Lesson:** timed solver checks (QUICK, 300 s) fail when the machine is busy. `NMG_EN_AND_SP` failed twice while a browser crawl ran and passed twice alone, on the old and the new engine alike. Run engine checks alone.
- **Lesson:** a worker restart kills background jobs; keep a foreground wait loop going and use the resumable `/tmp/chain3.sh`-style scripts (markers per unit).

## Phase BC (owner, 2026-10-26: channel rotation, wheel, whole lists, clock-change words)

Read `evidence/phase_bc/REQUESTS.md` (the measured cause, the pre-registered rule, the sweep and its misses stated plainly). **Channel planner:** with the
consistency tick on, `DAY_MIX` (8) and `DAY_SLACK` (4) in `webapp/channel_plan.py` charge a person with two or more channels for every quarter hour on one
channel past an equal share of the day plus an hour, so "keep one channel" means a couple of hours on one, then another, not one channel all day. Cost,
measured: changes per person-day 1.8 to 2.4 (tick off 2.6). `score_day()` also returns `stretch_minutes` and `longest_minutes`; `tools/channel_scenarios.py`
reports `avg_stretch_h` and `longest_h`; `evidence/phase_bc/stretches.py` shows the day-to-day picture. **Page:** the scrolling panels no longer set
`overscroll-behavior: contain` (the wheel carries on to the page at a panel's end); the Schedules, Channels (both pages) and Week pages have a
"Scrolling panels / Whole lists" switch (`list_mode()` in `_macros.html`, key `ts-list-mode`, the RTA keeps its own `ts-tl-mode`); a clock-change
warning in a shift cell is the label "Clocks change" (full words in its tip and once under the table, `shift_text()`). Tests: `test_bc_channel_rotation.py`,
`test_bc_schedule_notes.py`, `TheScrollingInTheBrowser` in `test_ui_playwright.py`. **Two ticks (owner, 2026-10-26):** `consistent` = Fixed (Channel Setup row "Keep each person on the same channel through the day", page tick "Keep each person on one channel as much as possible"; the Phase AY tick as it was) and `balanced` = Balanced (row "Balance each person's channels through the day", page tick "Balance channels: a couple of hours on one, then another"); both ticked means Balanced. Balanced adds three measured terms in `channel_plan.py`: `DAY_MIX` 8 (a channel's share of the day plus an hour), `BREAK_CHANGE` 0 (a change at a break or lunch is free, because a break is where a person moves) and `STRETCH_LIMIT` 12 / `STRETCH_OVER` 20 (for people with exactly two channels, a stretch past 3 hours costs). Each came from a pre-registered sweep with its misses stated in `evidence/phase_bc/REQUESTS.md`; `evidence/phase_bc/gdi_direct.py` replays the owner's GDI plan file (`channel_plan_GDI_170.xlsx` with the GDI input workbook) through the planner. **Owner's server report (2026-10-29):** the safety gate failed on the server on `docs/ENGINE_MAP.md`: the builder writes `MANIFEST.json` into the package root after the gate inside the build, and the map listed root-level JSON files that name the hash, so the installed copy's map no longer matched (reproduced by unzipping the built zip and running `tests_staged/test_rc9_2_58_engine_map.py`; the map now reads the code folders only). **Always, before sending a package: unzip it into a new folder and run the staged map test there (and `python3.12 tools/engine_map.py --check`), because the gate inside the build runs before the manifest exists.** The Interval board has the "Scrolling panels / Whole lists" switch too (`list_mode()` in `day.html`), and the note on the Find a time, Overtime and Channels tabs ("work on the schedule's day ... show the 24 hours from 13:00 instead") is a calm note (`notice calm`), not an amber warning. Package builder now leaves screenshots under `evidence/` out
(17.9 MB instead of 162 MB).

## Phase BB (owner, 2026-10-25: "build it ... with 0 risk"; depth on the dashboards)

Sample: `evidence/phase_bb/dash3d`. Built: `webapp/charts.py` draws a lit top and a darker side (`polygon.face-top`, `polygon.face-side`, same `data-series`)
beside each column and horizontal bar; the front `rect.bar` keeps its exact size (the value), faces have no tip and no pointer, charts of more than 24
bars or bars thinner than 10 stay flat, and the number moves above the top face. Line charts, heat tables and sparklines stay flat (depth would make
exact values harder to read). CSS (block "Phase BB" at the end of `app.css`, paint only: fills and shadows): `.tiles`, `.ins-tiles`, `.shr-tile` and
`.pcard` get a raised edge, `.stagebar li` a lit top and a darker underside. The saved chart (PNG, SVG) turns the mixed colours (`color(srgb ...)`) into
plain rgb in `plain()` of `app.js`, found by `test_ax_downloads`. Tests: `test_bb_chart_depth.py` (18), one browser test in `test_ax_downloads.py`.
Screens: `evidence/phase_bb/shots`. Lesson: `pkill -f` or `pgrep -f` with a pattern that is also in your own command line kills your shell (exit 144);
use `fuser -k PORT/tcp`. The solver-timed tests (`test_channel_plan`, `test_ay_channel_scenarios`) can fail when three suites run at once and pass alone.

## Phase BA (owner, 2026-10-25: the three looks, long lists, icons, wallboard; build on branch `ccr-90ec94cc-a37tqk`)

Read `evidence/phase_ba/REQUESTS.md`, the plan `docs/superpowers/plans/2026-10-25-phase-ba-build.md`, its ledger `evidence/phase_ba/LEDGER.md`
(each task, rulings and what was re-pinned and why) and `webapp/DESIGN.md` v5. The samples that led to it are `evidence/phase_az/prototype`
(six looks; the owner kept three), with the suggestions for every page in `evidence/phase_az/SUGGESTIONS.md`.

- **Looks:** Tide (`light`), Night watch (`dark`, the default), Drafting table (`draft`); an old `ocean` cookie is ignored. Tokens per look in
  `app.css`; a `.sheet` wrapper in `base.html` (a plain pass-through except in Drafting table); channel colours per look.
- **Long content:** one rule, in DESIGN.md v5. `scroll panel-scroll` for scanned or compared tables; `ctx._paged` pages of 20 for lists that
  grow. People is paged (`people_page`). The RTA list has the scroll or whole-list switch (`ts-tl-mode` in `localStorage`).
- **Icons:** Shrinkage, Incidents, Settings, Sign out and the look control draw icons (`tools/build_icons_css.py`, from Phosphor core `main`;
  only additions to `icons.css`).
- **Wallboard:** `wall_extra` in `webapp/day.py` and the new sections; it uses the whole screen width.
- **Floating note:** `liveWatch` builds a `float-note live-bar` at the bottom of the window.
- **Checks:** `evidence/phase_ba/audit.py` (31 pages x 3 looks x 1440 and 390 px; 0 findings), `contrast.py`, `inventory.py`, `looks_shoot.py`.
  Review server and screens: `evidence/phase_ai/tools/review_server.py`, then the scripts above with its JSON.
- **Known and left:** Home's New run form is still long on the page (it is a form, not a list); the People rows are tall because each holds its
  forms (20 per page); Archivo is not yet subset (about 65 KB could go); a Playwright test for every page's scroll panel is the audit script, not a unit test.

## Phases AX and AY (owner feedback, 2026-10-22 and 2026-10-23; sent as patches, then one full package)

- **AX**: Replan the day's breaks (RTA, `how=fresh`, only from now, the chosen day and "Day starts at"); LOB view with tick
  boxes; Shrinkage by weekday and interval; downloads of charts and tables; adherence follows the RTA schedule (a moved
  break costs nothing, a missed tick counts); Incidents counts by type with durations. **One break-rule model** for every
  tool that places breaks (`webapp/break_plan.py`): intervals first, then the usual shape (first break 120 to 210 min after the
  start, lunch 120 to 180 min after it, the last ends 60 min before the end), then the workbook's break rules (min gap hard,
  max gap soft), then fewest moves. Manual picks only warn. Associate "My day" after midnight shows the running shift, today,
  tomorrow. Breaks outside the shift: Plan channels never keeps one, Fix and Replan bring them inside. The upload guard
  finds a card typed as a number. Breaks of one shift are spread over the quarter hours where the spare cover is at least
  `AMPLE` (3 h) within `SPREAD_REACH` (120 min) of the even-spaced time. Documented in `docs/howto/RTA.md`.
- **AY, split view / late policy / VTO**: `/day/split` (`day_split`; panes are `/day?embed=1`, `body.embed`, `_keep_embed` url default, frame headers only for the embedded day); `DayBook.set_status(late_kind, am_note)` + `_late_policy` (`LATE_MAX_MINUTES`, `LATE_MAX_COUNT`, `attendance.late_kind`, `/day/attendance-check`); VTO removed (`NO_VTO`) and `convert_vto_to_early_leave` run at start-up; bilingual counts by need (`day.spread_languages`).
- **AY, counts and window**: `DayBook.plan_extra_breaks` (form fields `shorts`, `lunches`; stand-in person via `rules["extra_slots"]`, `break_plan.slots_of`), breaks may sit in overtime; every day-page POST (`DAY_WRITES`, checked in `before_request`) limited by role: 1 day back, supervisor 7, admin none (`_still_editable`, `_back_limit`); today is the viewer's zone from the `pc_tz` cookie set in app.js (`app.config["TODAY"]` stands in for it in tests); pages default to `_pc_zone()` (same cookie) when no `tz` is asked or kept, and the Playwright test files set `TZ=Africa/Cairo` so the browser's zone is Egypt; Timeline hour labels and lines placed by JS from `data-span`.
- **AY, call-in breaks**: `DayBook.plan_call_in_breaks` (route `/day/call-in/breaks`, button "Plan their breaks") places a typed-times call-in's breaks with `break_plan.suggest`, others' breaks fixed; tests `test_ay_callin_breaks`.
- **AY**: open pages ask `/live/stamp` every 30 s (plus up to 5 s) whether what they show changed
  (`webapp/live.py`, `liveWatch` in `static/app.js`): My day, My week and Overview reload; the RTA day and Requests show a
  bar. The stamp is a digest of what the page shows (per person for associates), never the write counter.
  **Runner**: the longest a run may take is `(search budget + GRACE_SECONDS) * rounds`, `GRACE_SECONDS = 3000`
  (`packages/rc9_2_2_production/runners/rc921_runner.py`; was 1800). A real Quick run (2 seeds side by side, WHOLE_SHIFT) was
  killed at 5400 s with both seeds valid (slowest seed 5146 s). **Input check**: the line about when a shift is inside a
  language window names the Shift Rule the workbook sets. **Rescue on timeout**: when the cap stops a portfolio, the runner
  runs `RUN_PORTFOLIO.py --collect-only` on the seed folders; a seed counts only if its `UNIVERSAL_RUN_STATUS.json` has
  `top_level_copies` (the engine's last write), and every rule for a winner is unchanged; the record carries
  `rescued_after_timeout` and the run page says so (`webapp/runs.py: rescue_note`); with no finished seed the timeout stands.
  **Day off cancelled (call in)**: a call-in that breaks the rest gap is kept with a warning, as overtime is
  (owner, 2026-10-23, from a screenshot: "it should show warnings but still apply it"); `add_activity(..., "Called in",
  dry_run=True)` used to keep the record, and now returns it with `warning`. Swaps still list a rest problem with "Offer
  with the warning". **Cover from outside the roster** can be removed with a "Delete cover" button (tab Overtime and VTO) and a "Remove" button on the
  Interval board entry (`day_cover_cancel` keeps the board when `view=board`). **Group posts** longer than one Slack message go as "(1 of N)" messages instead of being cut with "open the RTA" (owner, 2026-10-23: associates cannot open the tool); `Notifier._attempt` keeps `parts_done` in the post body so a retry resumes. **Limit on breaks at once** (`concurrency_mode` in the break rules, from Break Concurrency Gate Mode): Fail = first in `suggest` and a hard constraint in `channel_plan`; Warn (default, and rules kept without it) and Off = the intervals and the usual shape decide (owner, 2026-10-23: "ignore the cap"); the validator still says an excess as a yellow warning in Warn. Pre-registered rule and result: `evidence/phase_ay/REQUESTS.md`. **RTA edits** (owner, 2026-10-23): last night's overtime, call-in and cover are listed and deletable from the next day's Overtime and VTO tab (`prev_on`, `outside.prev`); a booked session or one booked activity can change start and end (`edit_session`, `edit_activity`). Open: bilingual counting (equal split or real allocation: the owner has not chosen), whether WHOLE_SHIFT is what lengthens the stages after the search (test: the same workbook with the row set to START). The gate runs once after a full package install (15 to 30 min before the first run); patches do not
  change `MANIFEST.json`, so they do not trigger it. Evidence: `evidence/phase_ay/CHECKS.md`.
  **Channel planner (owner, 2026-10-23, patch AY7)**: a Channel Setup row "Keep each person on the same channel through
  the day" (Yes/No, off by default) and a tick on the Plan channels page (overrides the row for that Suggest) cost every change
  of channel, also across a break, and stretches under 2 hours; the fair spread ("Spread channels fairly over the week")
  now charges the range and the distance from the middle among people with the same channels and language, this day
  included. The break-moving stage keeps the first stage's spread (ENVELOPE) instead of pricing it again. Measure with
  `tools/channel_scenarios.py [--move-breaks]`; rules, weights, results and the known limit (a few breaks past the normal
  maximum gap on a tight team) are in `evidence/phase_ay/REQUESTS.md`. Tick on whenever fairness is on: fairness alone
  changes channels more often than before. AY7 is cumulative: it holds AY5 and AY6 too.

## Where things stand (end of Phase AU; package AP to AU, not yet built)

- **AP** (merged LOBs): `webapp/merge.py`, `merged_day.py`, `channel_hours.py`, `daily_views.py`. A View pick (this LOB or
  all LOBs of the program) on the RTA, Week and Schedules; hours per channel per day and week (RTA, Schedules, Exports);
  a daily-views workbook per associate from the RTA. Edits on the merged page go to the person's LOB in a
  before_request hook (`merge=1` plus `associate`).
- **AQ** (engine, owner-approved): Instructions row `Language Working Window Shift Rule`, `START` (default) or
  `WHOLE_SHIFT`; engine, independent validator and clean-room checker read it; recorded in the contract hash only when
  WHOLE_SHIFT; the web workbooks carry the row. Pre-registered A/B in `evidence/phase_aq/REQUESTS.md`; the arms were
  killed twice by container restarts and rerun with a 1500 s budget (a recorded deviation). Engine identity refreshed
  with `tools/refresh_engine_identity.py`.
- **AR** (walls and people): `webapp/tests/test_ar_walls.py` crawls every GET and POST route as people without a
  program (found and fixed four leaks); delete a person (`Store.delete_user`, soft); bulk users
  (`webapp/bulk_users.py`, `/admin/users/bulk`); blank password made up and shown once.
- **AS** (requests): `webapp/change_requests.py` (`ChangeBook`): an associate asks to move a break on the running day
  (past 00:00 for night shifts), a team manager asks for coaching, the RTA decides on the Requests page with the impact,
  the nearest times, a comment, billable correction. Buffer words High (one above the need) / Moderate / Low; off-queue
  warning over 30%; billable follows the program's Coverage measure (Programs setup; `ProgramBook.day_measure`).
- **AT** (security): `webapp/tests/test_at_security.py` (25 tests): every route per role against the permission matrix,
  forged and edited cookies, cookies after a password change or delete, form tampering, CSRF on every POST, `next`
  redirects, security headers, escaping, exports scoped to the program. Fixed: the exports person filter named a person
  of another program; the key file is created 0600; CSP gains base-uri, form-action, object-src; `no-store`.
  Owner said yes (2026-10-21) to both open items. Sign-in: an account already locked for 15 minutes after 5 wrong
  passwords (`Store.authenticate`); `webapp/throttle.py` now also holds an address after 40 wrong sign-ins in 15
  minutes (in memory, 429). Dependency audit: `pip install pip-audit` into the web venv, then
  `pip-audit -r deploy/requirements.txt` (2026-10-21: no known vulnerabilities); not added to the requirements.
- **AU** (owner feedback on AR/AS/AT screens): break changes and coaching are decided on the RTA tab "Requests"
  (`_change_requests.html`, shared with the Requests page; `back` returns to the tab); an associate has two tabs, Today
  (`/me/breaks`: the day card, breaks, change for today and tomorrow, `ChangeBook.tomorrow_shift`) and Weeks (`/me`: the
  week with its breaks, leave, swaps); landing is Today. A team manager cancels own coaching request. Group posts keep only
  the latest change to one break and add "Breaks now: ..." (`notify.latest_changes`, `Notifier._finals`). Suggest builds
  the usual shape (first break 2 to 3.5 h, lunch 2 to 3 h after, last before the last hour) and holds it while an interval
  stays safe in the autopilot's sense (target plus 10 minutes): `evidence/phase_au/BREAKS_RULE.md` has the rule and arms
  (engine break stage untouched). Pages offer only what the role may use (Home's New schedule, auto-breaks form;
  `TheOffersMatchTheRole`). Sign-in: `webapp/throttle.py` holds an address after 40 wrong sign-ins in 15 minutes.
  Leftovers finished: answers to requests reach the asker in the site (menu count and a banner, `change_requests.seen`)
  and the LOB's group (kind `request`, `ChangeBook._tell_the_group`; on by default, added once to LOBs that post
  breaks); the Requests tab works in the all-LOBs view; people list download and switch several off or on
  (`bulk_users.people_workbook`, `/admin/users/switch`); sign-in history events and an admin list of held addresses
  with release; "Sign out other devices" on Settings (`users.sessions_from`, `session["at"]`); `tools/audit_dependencies.py`
  runs pip-audit (manual step before a release, needs internet). Still not done: the engine's own break stage does not
  follow the break shape (needs a pre-registered A/B); the password-on-create symptom needs the owner's exact message.
- **AU second walk** (owner: "fix the rest"): `ChangeBook.overlaps`, `stale_note`, `expire_overdue`, `_tell_the_group_asked`,
  urgency order, per-program rules (`ProgramBook.request_settings`, program setup "Break change requests"); leave and
  swap answers (in-site `seen` columns, group posts, `LeaveBook`/`SwapBook.decide` wrappers); the associate is told when
  someone else changes their breaks (`users.day_seen_at`, `break_changes_for`); temporary passwords expire in 7 days
  (`users.temp_until`); `webapp/zipcheck.py` refuses zip bombs on every upload; renamed LOBs keep requests and leavers
  have none waiting; a new password must differ. Accessibility check tool: `evidence/phase_au/tools/a11y.py` (0 problems).
  Deliberately not done: the replan and rescue tools do not use the break shape (they only move a break to lift the floor,
  so they never undo the shape without a floor reason); showing associates a converted zone (the pages name the zone and the
  gap instead; converting needs the owner's choice of which zone they should see); two-factor sign-in (owner: skip).
  How-to pages: `docs/howto/`.
- **Program defaults** (owner, 2026-10-21: "LOBs and defaults should hold all default settings"): `programs.rta` JSON
  (`ProgramBook.rta_defaults`/`set_rta_defaults`: target, operating day start, shrinkage mapping) with fallbacks in the
  store (`rta_default`, `get_day_start`, `get_shrinkage_map`) and `DayBook.target_for` (week's own, then the program's, then
  the workbook's); `DayBook.page(measure=None)` takes the program's measure, so pages that name none (Weeks, Overview,
  wallboard, coach, exports, handover) follow it; a new run's coverage option starts from it. The RTA still opens on the
  calendar day (owner, 2026-10-15). Operating hours (owner, 2026-10-21: only the start; the end is the last shift's, else 24 hours):
  `attendance.operating_span`, `window_view(length=)`, `view["span"]`; used when the start picked is the operating day's. Tests:
  `test_au_defaults.py`, `test_au_hours.py`.
- Release gate 2026-10-21: 1551 tests (floor raised from 1537). `evidence/phase_aq/CHECKS.md` has the A/B result.
- Rules learned: a container restart kills background runs started with nohup; keep the session active while a long
  run goes. Check `git status` for rewritten old screenshots before every commit.

## Earlier: end of Phase AO

- Phase AO is complete and pushed (branch `ccr-90ec94cc-a37tqk`): overtime after 00:00, name and team manager lists by
  program, swap offers with warnings, a full-week swap, My week with a week picker and the RTA's aux, leave for weeks
  with no schedule (applied after the run), the 11-hour break row in the web workbooks
  (`evidence/phase_ao/`, plan `docs/superpowers/plans/2026-10-20-phase-ao-build.md`).
- Engine findings (no engine change): a blank Language Working Window means OFF; a Coverage Split row with group `UK`
  works (`evidence/phase_ao/ENGINE_LANGUAGE_WINDOW.md`).
- Expected on Phase AO: suite halves 616 (1 skipped) and 677 OK; browser tests 79 OK; GATE PASS with 1537 tests
  (2 skipped); page review 0 problems; sweep 0 exceptions and 0 server errors.
- Next: Phase AP (merge LOBs of one program in RTA, Week and Schedules; hours per channel; per-associate daily
  download). Sample first.

## Earlier: end of Phase AN


- Phase AN is complete and pushed (branch `ccr-90ec94cc-a37tqk`). It brings in ChatGPT's reviewed work, checked by
  Claude over three rounds, with the owner's decisions A yes, B Fix channels as in AM, C short manual blocks warn,
  D no draft lock (`evidence/phase_an/REQUESTS.md`, plan `docs/superpowers/plans/2026-10-16-phase-an-build.md`):
  - times in another zone convert on each day's own clock rules; a repeated or missing source hour is refused;
  - the RTA reads "now" in the schedule's zone and falls back to it on a clock-change night;
  - Plan channels counts demand with no staff, overnight and outside cover; Sunday uses the week before;
  - channel solves run in a child process (`webapp/channel_solver.py`);
  - Fix channels applies all or nothing; Go-to search follows permissions.
- Not taken from ChatGPT: the rewrite of the gate's `tests_staged/test_rc9_2_19_joint_solve_isolation.py` (its sandbox
  had a different `/proc`) and its `/proc` helper. Gate tests are not edited to suit a sandbox.
- The first AN package (sha256 `c656f559...`) gave a 500 on Home on the owner's server: a schedule whose "Next Sunday"
  finding held only steps between quarter hours (no `interval`) crashed `results._finding`. It was an AM bug (Home
  reads the schedule's own checks since AM) met first on real data. Fixed in c9671ba (`test_an_next_sunday`).
- Package `RC9_2_2_PRODUCTION_PACKAGE.zip`, 2745 files, 93.70 MB, sha256
  `67ccb39fd1671ce1ec67e70e50d583f14b54c1cc2e4ff9a897d3edc223568acb`, sent as AN2_part_0 to AN2_part_3. It contains AK
  to AM too. Installing it is the owner's step.
- Expected on Phase AN: suite halves 669 and 589 (1 skipped) OK (1258 in all); browser tests 77 OK; GATE PASS with 1537 tests
  (2 skipped); page review 0 problems; sweep 0 exceptions and 0 server errors.

## Earlier: end of Phase AM

- Phase AM is complete and pushed (branch `ccr-90ec94cc-a37tqk`):
  - Fix channels on the RTA's Channels tab (`DayBook.channel_fix_plan` / `apply_channel_fix`; `plan_day` gained
    `carry_in` and `keep`).
  - Download in the zone picked (`versions.zoned_copy`).
  - A Version pick on Weeks (`DayBook.page(version_id=)`).
  - Home and the run page read the version in use, else the engine's figures, else the version shown
    (`_run_figures`).
  - A finished run's outcome is stamped before its status.
  - Requests and answers: `evidence/phase_am/REQUESTS.md`; checks: `evidence/phase_am/CHECKS.md`; plan and rulings:
    `docs/superpowers/plans/2026-10-16-phase-am-build.md`.
- Package `RC9_2_2_PRODUCTION_PACKAGE.zip`, 2729 files, 93.66 MB, sha256
  `0aabe9d44f8003b92ebed8073bbe08d0e421cc9d17d2fdf7123f68435c4d0a79`, sent as AM_part_0 to AM_part_3.
  - It contains AK and AL.
  - Installing it is the owner's step.
- Check tools: `evidence/phase_am/tools/` (`am_screens.py` and `am_audit.py` stop the clock with
  `mock.patch("webapp.app.datetime", _Clock)`).
- Expected on Phase AM:
  - Suite halves: 624 and 559 tests OK (1 skipped). Browser tests: 77 OK.
  - GATE PASS with 1537 tests (2 skipped).
  - Page review: 0 problems. Sweep: 0 exceptions and 0 server errors.

## Earlier: end of Phase AL

- Phase AL is complete and pushed (branch `ccr-90ec94cc-a37tqk`): Email deep green `#2F7D5B` with a white E; the
  engine's MORE_CONSISTENT_CANDIDATE kept as "Tool, more consistent" (offered, never set in use by itself; finished
  runs get it once at start); a Fairness section on Plan channels (`webapp/channel_fair.py`). Requests, root cause and
  answers: `evidence/phase_al/REQUESTS.md`; checks: `evidence/phase_al/CHECKS.md`; release notes:
  `evidence/phase_al/RELEASE_NOTES.md`; plan and rulings: `docs/superpowers/plans/2026-10-15-phase-al-build.md`.
- Package `RC9_2_2_PRODUCTION_PACKAGE.zip`, 2693 files, 92.21 MB, sha256
  `4281a5eeb81a5626adc7c79543cf64733d41c63eb6e7af0801666f6a07cc1a8a`, sent as AL_part_0 to AL_part_3. The AK package
  was sent before it; installing either is the owner's step (AL contains AK).
- Next for fairness (owner's answers): the planner may weigh it later, the week first and the day where the week
  cannot, and coverage always wins. The view came first, as asked.
- Check tools: `evidence/phase_al/tools/`. Expected on Phase AL: 618 and 539 tests OK (1 skipped), 77 browser tests
  OK, GATE PASS with 1537 tests (2 skipped), page review 0 problems, sweep 0 exceptions and 0 server errors.

## Phase AV (owner, 2026-10-22): bulk coaching, missed breaks, exports, Incidents page
- `activities.session` groups people booked together (`DayBook.book_session`, `sessions`, `move_session`, `cancel_session`,
  `session_start`); routes `/day/book` (typed `at`), `/day/session/move`, `/day/session/cancel`; tab "Booked sessions".
- `incidents` table (missed break ticked on `move_break(missed=True)` / `apply_bulk`), journaled, undone and purged with
  the day (`DAY_ROW_KEYS`, `DAY_TABLES`, `delete_day_before`).
- Exports: Attendance has Minutes (Late, Left early); new kinds `incidents`, `sessions`, `break_requests`, `swaps`,
  `absence`, `incident_summary`. The `absence` and `incident_summary` exports pass no leave book, so an approved public
  holiday request is not applied there.
- `webapp/insights.py` (fact row per person and day from `DayBook.page`; sums per associate, LOB, program, weekday,
  repeats), `insights_page.py` (tiles, charts), `/incidents`, `templates/insights.html`. Absenteeism counts are chosen on
  the page (`abs=`): RTA and client = unplanned + sick, Sutherland = unplanned. Planned leave has a count, no duration.
- Setting `heavy_weeks` (`app_settings` table, LOBs and defaults page): the most weeks Incidents, Shrinkage and Exports allow
  people who are not admins, supervisors or RTAs (`rta_change`); default 13, recommended 6; the exempt are capped only by the 13 months kept.
- Bio break is an aux (`day.BIO`); `webapp/upload_guard.py` refuses and deletes uploads with other tabs, card numbers, street
  addresses, bank numbers, macros or outside links (phone numbers and emails are not looked for); Shrinkage page `/shrinkage`.
- Screens: `evidence/phase_av/tools/screens.py`. Package (AP to AV): `792da06b92ad38fb5024c4ae217c14f059d2a18050a60662e21f40ead22ef606`, sent as AV_part_0 to AV_part_4; gate passed (1551 tests, 2 skipped).
- Day cache (`DayBook.page`): see `evidence/phase_av/LOAD.md`; run the website tests with `SCHEDULER_VERIFY_PAGES=1` to rebuild a day on every hit and compare it (it found four real faults: channel needs files, viewing zone, writes inside an open change, write timing). Install note: `pip install -r deploy/requirements.txt` (defusedxml).

## Earlier: end of Phase AK

- Phase AK is complete and pushed (branch `ccr-90ec94cc-a37tqk`): channel colours D with letters on the Timeline,
  Times in on a schedule, Fix breaks / Rescue / Change several breaks on the 24 hours from "Day starts at", the Team
  manager role with associates assigned and approvals by team manager, and the Roles page (what each role may see and
  do). Requests and answers: `evidence/phase_ak/REQUESTS.md`; checks: `evidence/phase_ak/CHECKS.md`; release notes:
  `evidence/phase_ak/RELEASE_NOTES.md`; rulings at the end of `docs/superpowers/plans/2026-10-15-phase-ak-build.md`
  and in the ledger.
- Package `RC9_2_2_PRODUCTION_PACKAGE.zip`, 2663 files, 88.89 MB, sha256
  `708aa29419e5a543e0694aa066e752804e99ffe8202b47203f31c62d027d1afd`, sent as AK_part_0 to AK_part_3; installing it
  is the owner's step.
- Open for the owner: the C letter (white on Chat `#C2549F`) measures 4.15:1, under 4.5:1; `#B04A90` would give
  4.97:1.
- Check tools for a fresh container: `evidence/phase_ak/tools/` (replace phase_ai with phase_ak in the commands
  below; `route_sweep.py` takes the output path). Expected on Phase AK: 614 and 530 tests OK (1 skipped), 77
  browser tests OK, GATE PASS with 1537 tests (2 skipped), page review 0 problems, sweep 0 exceptions and 0 server
  errors.

### Phase AK decisions to remember

- `webapp/permissions.py` holds the catalogue (14 keys), the endpoint map and `allowed()`; `before_request` checks
  every mapped endpoint; admins always pass; a `manager_required` route missing from the map is admin-only. The role
  grid is read once per request (`g`), stored in `role_permissions`.
- `webapp/approvals.py`: an associate's team manager approves first; backups are admins and supervisors with
  `approve_tm`; an associate with no team manager is approved by any team manager of the program. Swaps keep
  `tm_a_id` and `tm_b_id` per side.
- `webapp/window_tools.py`: the three RTA tools run on the window view rebased to minute 0; moves carry
  `name|idx|minute|date`; people whose shift began before the window are not moved.
- Schedules in another zone are shown only; changes happen in the schedule's own zone.

## Earlier: end of Phase AJ

- Phase AI is installed on the server (owner, 2026-10-15).
- Phase AJ is complete and pushed (branch `ccr-90ec94cc-a37tqk`, from the handoff branch): overtime up to 4 hours,
  cover from outside the roster (a TM or support member counted in the intervals), channel colours after midnight.
  Requests, root causes and answers: `evidence/phase_aj/REQUESTS.md`; checks: `evidence/phase_aj/CHECKS.md`; rulings
  at the end of `docs/superpowers/plans/2026-10-15-phase-aj-build.md`.
- The first AJ package (sha256 `d2c474ae...`, items 1 to 3) is installed (owner, 2026-10-15). The second
  (items 4 and 5: cover language, overtime warns instead of refusing on the rest gap) is
  `RC9_2_2_PRODUCTION_PACKAGE.zip`, 2604 files, 79.64 MB, sha256
  `7fdba96a3eca83af0451fc0954211f18fba42ca855287b61eb1210ad4e585a30`, sent as AJ2_part_0 to AJ2_part_3; installing it is
  the owner's step. In Cloud Shell `$SERVER` is lost when the shell restarts: it is set again from history (`!114`
  on 2026-10-15), never asked for.
- Check tools for a fresh container: `evidence/phase_aj/tools/` (replace phase_ai with phase_aj in the commands
  below). Expected on Phase AJ: 502 and 581 tests OK (1 skipped), 77 browser tests OK, GATE PASS with 1537 tests
  (2 skipped), page review 0 problems, sweep 0 exceptions and 0 server errors.

### Phase AJ decisions to remember

- `OVERTIME_MAX` is 240 minutes, the longest "+ Add" length (owner, 2026-10-15). Overtime breaking the rest gap is
  kept with a warning (`_rest(..., refuse=False)`); call-ins still refuse; offers still keep the gap.
- Cover takes a language (`outside_cover.language`, `DayBook.cover_languages`).
- Cover from outside the roster: table `outside_cover`, `DayBook.add_cover` / `cancel_cover` / `covers`,
  `day_view(cover=...)` adds them to every 5 minutes (cell key `outside`), `page(cover=False)` leaves them out (the
  export's tick). Group posts go under the "overtime" kind.
- `channel_day._timelines` keeps last night's stretches after midnight in `runs` (the words in `timelines` stay with
  the day the shift starts).

## Earlier: end of Phase AI


- Phase AI is complete and pushed (last code commit 1a8e849, results 71e9b5c). The owner's 12 items are in
  `evidence/phase_ai/REQUESTS.md`; what was built, the checks and the rulings are in `evidence/phase_ai/CHECKS.md`
  and at the end of `docs/superpowers/plans/2026-10-15-phase-ai-build.md`.
- Package: `RC9_2_2_PRODUCTION_PACKAGE.zip`, 2689 files, 75.24 MB, sha256
  `cda2507cd5d4c5aebbda648563c803cc6870be31d25fce9efd2dd182c2354ea0`, sent as AI_part_0 to AI_part_2 (`dist/` is
  not in git; rebuild it with the command below if needed).
- **Installing it is the owner's step** (ask whether it is done). The key and the server are already set up in the
  owner's Oracle Cloud Shell (agreed 2026-10-14): never ask for them again. Their earlier `scp` and `ssh` commands
  are in Cloud Shell's history (`history | grep -E "scp |ssh "`); point there. The owner was given these steps: upload the three
  parts; `cat AI_part_0 AI_part_1 AI_part_2 > RC9_2_2_PRODUCTION_PACKAGE.zip`; check `sha256sum`; copy it to the
  server and sign in as in `deploy/ORACLE_SETUP_GUIDE.md` step 3; run
  `sudo bash /opt/scheduler/package/deploy/update.sh ~/RC9_2_2_PRODUCTION_PACKAGE.zip`; answer n to the safety gate
  if Cloud Shell may time out (the first run does it). If it prints `UPDATE STOPPED`, ask for that text only.
- Known and left as they are (owner told): a row holding two shifts in the RTA's 24 hours has one attendance box
  (it marks the first shift); four unused imports older than Phase AI (`BreakRefused` in app.py, `Any` and
  `Optional` in channel_people.py, `DAYS` in exports.py); the coaching workbook download took 1.7 s in the sweep.
- Older agreed backlog: `docs/NEXT_PACKAGE_BACKLOG.md` (most of it built in later phases; check before reusing).

### Phase AI decisions to remember

- The RTA's zone ("Times in") and day start ("Day starts at") are kept per program in the sign-in session; a new
  sign-in starts from Cairo at midnight. `window=operating` starts the day at the program's operating start.
- Timeline, Interval board and Adherence show the 24 hours from the start picked; the other RTA tools work on the
  schedule's day with every time in the zone picked.
- Every time is shown and typed in the zone picked; the server reads a form's times in the zone the form was shown
  in (its hidden `tz`), never the session's. Saved records, the change log, undo and group posts stay in the
  schedule's own time.
- Exam leave: an RTA status and a leave kind; approved leave still writes "Leave" on the schedule, and shrinkage
  counts it by kind (client shrinkage only).
- Runs are seen by program; other programs' runs show only as running or waiting. Long lists show 20 per page.

### Main code of Phase AI

- `webapp/clock.py`: `SHOWN` (minutes the page shows times ahead of the schedule), `shown()`, `moved_text()`,
  `to_schedule()`.
- `webapp/day.py`: `window_view()` (the 24 hours from a start, from the days that hold them), `hover_tips()` keyed
  per shift as (name, offset, start) and (name, offset).
- `webapp/app.py`: `_rta_choice`, `_own_zone`, `_typed`, `_say`, `_shown_data`, `_refused` for the zone; `_paged`
  with `webapp/paging.py` for pages of 20.
- `webapp/attendance.py`: `plain_hm` for internal times that are parsed again (never shifted).

## Running the checks in a fresh container

The scratch tools of earlier chats are gone with their containers; the ones used for Phase AI are kept in
`evidence/phase_ai/tools/`. From the repository root:

```bash
python3 -m venv /tmp/webvenv
/tmp/webvenv/bin/pip install -r deploy/requirements.txt pyflakes playwright==1.63.0
export PY=/tmp/webvenv/bin/python   # Chromium is at /opt/pw-browsers/chromium; do not run playwright install

# website suite in two halves at once (about 15 minutes), and the browser tests (about 11 minutes)
bash evidence/phase_ai/tools/suite_half.sh 0 2 /tmp/half0.log &
bash evidence/phase_ai/tools/suite_half.sh 1 2 /tmp/half1.log &
bash evidence/phase_ai/tools/browser_tests.sh /tmp/browser.log & wait
# then, alone: the modules that run the channel solver on a clock (webapp/tests/solver_modules.txt), one at a time (about 25 minutes);
# beside other work they get half the processors and their measured limits fail (2026-11-09, evidence/phase_bl/channel_solver_ab.md)
bash evidence/phase_ai/tools/solver_serial.sh /tmp/solver.log
# the browser tests rewrite older phases' screenshots: put them back
git status --short | grep "evidence/" | grep -v phase_ai | awk '{print $2}' | xargs -r git checkout --

# release gate (engine; about 15 minutes) and the package (runs the gate again inside it)
PYTHON=$PY bash run_tests.sh
PATH=/tmp/webvenv/bin:$PATH PYTHON=$PY $PY tools/build_production_package.py
cd dist && split -b 26000000 -d -a 1 RC9_2_2_PRODUCTION_PACKAGE.zip XX_part_

# a review server with made-up data on 127.0.0.1:8767, then every page at 360 and 1440 px, and the route sweep
$PY evidence/phase_ai/tools/review_server.py /tmp/server.json &
$PY evidence/phase_ai/tools/page_review.py /tmp/server.json /tmp/screens
$PY evidence/phase_ai/tools/route_sweep.py /tmp/sweep.json
```

Expected on the Phase AI commit: 552 and 502 tests OK (1 skipped), 77 browser tests OK, GATE PASS with 1537 tests
(2 skipped), page review 0 problems, sweep 0 exceptions and 0 server errors (its 2 "leaks" are by design, and its
"None" hits are the word None written on purpose; see `evidence/phase_ai/CHECKS.md`).

Lessons: never put `unittest webapp.tests` in a `pkill` or `pgrep` pattern (it matches your own shell); tests that
read the real clock break when their date passes, so stop the clock with `mock.patch` as `test_channel_day` does.

## Phase history (each has a plan in docs/superpowers/plans and evidence in evidence/phase_*)

- A to D, E to H: engine fixes, audits, benchmarks and the production package (RC9.x).
- I to Q: the website: runs, results, control-room design, analytics, weeks, versions, exports, programs and LOBs.
- R: picked programs, + Add on the RTA, ready-schedule upload, a week's breaks. S: owner fixes. T: aux with who and
  why. U: departments and people. V: channels (Phone, Chat, Email) with a CP-SAT planner. W: floor fixes, interval
  target. X, Y, XY: website review and colours. Z: a week's schedules, channel needs, today's achievement.
- AA: overtime before or after, delete a schedule, schedules by week. AB: Teams and Slack group posts. AC: deep
  review fixes. AD: cancel a break, undo, held posts, change several breaks, rescue the day. AE: Slack Workflow text.
- AF: shrinkage in and out of office, day-off cancellations, rest of the week, time zones and the operating day.
- AG: v4 redesign, associates' accounts, leave requests and approval, shift swaps, My week.
- AH: one rule for an interval's standing by the week's target, hours needed table, 10-minute cushion.
- AI: the 12 items above.
- AJ: overtime up to 4 hours, cover from outside the roster, channel colours after midnight.
- AK: channel colours D, Times in on a schedule, RTA tools on the day's 24 hours, team managers, Roles.
- AL: Email deep green, the engine's more consistent schedule as a version, a channel fairness view.
- AM: Fix channels on the RTA, download in the zone picked, a Version pick on Weeks, percentages for before-breaks runs.
- AN: ChatGPT's reviewed fixes: time-zone dates and clock-change safety, channel coverage, solver in a child process, Go-to permissions.
- AP to AS: merged LOBs and channel hours; WHOLE_SHIFT language window; program walls, delete user, bulk users; break change and coaching requests.
- AO: My week picker, week swap, swap warnings, leave for later weeks, name lists by program, overtime after 00:00.
- BL: an 8.5 hour shift and part-timers in the engine; hours worked, sites, email by day, holidays that close a day and the months ahead on the Volumes pages.

## Phase BL (owner, 2026-11-07): 8.5 hour shift, part-timers, hours worked, sites, email by day, holidays, months ahead

Plan: `docs/superpowers/plans/2026-11-07-phase-bl-shifts-parttime-sites-forecast.md`. Evidence: `evidence/phase_bl/` (the A/B for the engine columns, screenshots). How to use it: `docs/howto/SCHEDULE_COLUMNS_AND_VOLUMES.md`.

**Engine** (`engine/_tools/l632_universal_scheduler.py`; identity and map refreshed with `tools/refresh_engine_identity.py`): optional Schedule columns `Shift Length`, `Employment Type`, `Off Days`, `Breaks Per Day` (a bare `Type` or `Breaks` column is not ours: a real roster may already have one) read into `Associate`; `shift_length_allows` is checked in Stage 1, the joint refinement, the consistency polish and swaps, the finished-schedule check and the contract; `required_off_days` and `add_weekly_off_rule` take the sheet's count; capacity estimates use `associate_workdays`; `_apply_associate_break_counts` turns a row's `Breaks` into the break set of its shift length. The independent validator and the clean-room check (`tools/clean_room_check.py`) check the length, the off days and the break count; a shift length a Part time row names is reserved for part-timers (`Shift.part_time_only`). With the columns blank the Stage 1 model hash is identical on all nine ready inputs.

**Website**: `webapp/open_hours.py` (hours and minimum cover), `webapp/sites.py` (sites and share rules), `webapp/outlook.py` (the months-ahead model), the new methods in `webapp/volumes.py` (`open_hours`, `sites`, `for_site`, `outlook`, `set_outlook_index`), events with Hours (`webapp/drivers.py`), email day totals (`webapp/volumes_io.py`), and the Settings, Forecast and Months ahead screens (`webapp/routes/volumes.py`, `webapp/templates/volumes.html`). Tests: `webapp/tests/test_bl_*.py` and `TheBlScreensInTheBrowser` in `test_ui_playwright.py`.

**Rulings the owner can overturn** are in the plan and in the final report of the phase: an 8.5 hour associate has the break set of a 9 hour one; email work is spread evenly over open intervals only when hours are set; each site is its own forecast and requirement workbook (filed by LOB, no run tag); time no site rule covers goes to the first site; `Breaks` is per shift length, not per person; with 56 weeks of history or more the trend is the median change from the same week a year earlier.

**Not done**: a holiday's volume change is not suggested from last year; a part-time `Employment Type` only reserves that row's `Shift Length` for part-timers (the other rules come from `Shift Length`, `Off Days` and `Breaks`); daylight-saving days are not tested for hours worked (the hours are in the program's own zone, as the grids are).

**Phase BL audit (owner, 2026-11-08: "make sure every old thing is 100% as before and every new thing works, 0 failures").** What was added after the delivery of the first package:
- *Old against new.* `evidence/phase_bl/ab_functions.py` runs every function the phase touched (parsed fields, the input contract, the three capacity diagnostics, who may work which shift, off days owed, break sets, every break pattern) on all 32 workbooks in the repository with the engine from before the phase and the one after: identical. `ab_model_hash.py` does the same for the Stage 1 model. Protected workbooks and `engine/regression_assets` are byte-identical to before.
- *Headers.* Only `Employment Type` and `Breaks Per Day` count; a roster that already has a column called `Type` or `Breaks` is read exactly as before.
- *Gate.* `tests_staged/test_rc9_2_71_schedule_columns.py` is in the release gate: the columns, the refusals by name, the shift-length rule, the part-time reservation, off days, break counts, and a check that the engine and the clean-room check (`tools/clean_room_check.py`, no shared code) agree on random columns. `webapp/tests/test_bl_fuzz.py` fuzzes the new web modules against brute-force models with fixed seeds; `test_bl_gaps.py` covers a clock-change week, Chat and Email, interval-compliance programs, settings saved before the phase and the largest inputs; `test_bl_website_readers.py` the ready-schedule upload and the break rules the website reads.
- *Channel planner.* `test_channel_plan` failed intermittently before Phase BL too: the planner stops FEASIBLE at its wall-clock limit and the objective it reached swung from 54 to 300 between identical runs. `PLACING` (`webapp/channel_plan.py`) uses large-neighbourhood search only, and only for a solve that has breaks to place (typed breaks keep `KEPT` exactly: `test_bc_channel_rotation` and `test_bc_two_ticks` compare them). Measured in `evidence/phase_bl/channel_solver_ab.md`; if it finds no plan the old settings get their try.

## Phases BR and BS (owner, 2026-11-18: "Develop current forecast first to be perfect then add capacity plan")
Plan: `docs/superpowers/plans/2026-11-18-phase-br-forecast-accuracy-capacity.md`. How-tos: `docs/howto/CAPACITY_PLAN.md`, the BR section of
`docs/howto/FORECAST_INTERVAL_ZONES_METHODS.md`.
- **BR, measured first** (`evidence/phase_br/RULES.md`, written before the runs; `accuracy.py` on made-up histories with a known truth, two seed sets):
  R1, the interval shape: pooled counts beat the median of day shares on every history (14.7 to 12.6 % interval error at 1,500 contacts a week);
  shipped in `forecast.build_profile` (`test_br_forecast_accuracy.py`). R2, handle time per interval: not met (worse on flat handle times, no gain at
  1,500 a week); not shipped. The day mix is unchanged.
- **BR, screens reviewed** (`evidence/phase_br/REVIEW.md`, `screens.py`): one defect, the Staffing tab's heading was empty; fixed.
- **BS, capacity**: `webapp/capacity.py` (pure: checked figures, people needed against available, the suggested class), `VolumeBook.capacity`
  (Months ahead -> interval shape -> the Staffing tab's own people-needed rule -> floor hours), tab `capacity`, `POST /volumes/capacity`
  (volumes_edit), `GET /volumes/capacity.xlsx` (volumes_view); figures kept in the volume settings under `capacity` per channel.
  Tests: `test_bs_capacity.py`, `TheBsCapacityInTheBrowser`; screens `evidence/phase_bs/screens/`. `route_map.json` regenerated (two routes added);
  `test_bm_page`'s tab order re-pinned with the reason (Capacity added).
- **Rulings the owner can overturn**: head count is required (the roster count is a hint only); attrition has no default from history (the site
  holds no leaver records); shrinkage is added once, from the channel's Settings; the needed range follows the Months-ahead range of contacts;
  one interval shape for every week ahead; intraday reforecast is not in these phases.
- Not touched: the engine, the protected workbooks, `engine/regression_assets`. Pre-existing and left: `webapp/routes/volumes.py` imports
  `datetime.datetime` without using it.

## Phase BQ (owner, 2026-11-18): the site keeps working under a flood of requests

- **Guard (`webapp/flood.py`, installed first among the request checks):** 600 requests a minute per signed-in person, 1200 per address not signed in
  (the site's own files not counted: an office shares one address), past that 429 with Retry-After; people not signed in hold at most 4 of the 8
  threads at once, past that 503 at once, so staff always get a thread. Settings `SCHEDULER_LIMIT_PER_USER`, `SCHEDULER_LIMIT_PER_ADDRESS`,
  `SCHEDULER_LIMIT_ANON_BUSY` (1 to 7) in the service's own-settings lines; a bad value stops the start with a message. On by default from `serve.py`;
  apps built in tests have no `LIMITS` and no guard. One refusal log line per key per minute.
- **Visitor's address (a production defect found while measuring):** waitress dropped `X-Forwarded-For`, so every visitor was 127.0.0.1 and 40 wrong
  passwords from anyone held sign-in for everyone for 15 minutes. `serve.PROXY` now believes that one header from Caddy on 127.0.0.1 only.
- **Caddy:** global timeouts in `deploy/Caddyfile.template` (headers 10 s, body 10 min, idle 2 min). `update.sh` does not rewrite the Caddyfile: on the
  existing server the block is added by hand, then `caddy validate` and a reload.
- **Measured:** `evidence/phase_bq/FLOOD_AB.md` (rule written first). 200 bots from 200 addresses: staff p95 8.3 s without the guard, 0.44 s with it.
  Limit: a person signing in during such a flood can wait about 16 s for a free thread.

## Phase BP (owner, 2026-11-12): shift Preferences with a coverage allowance; three navigation items

- **Engine:** `preference_swap_polish` also moves one person to the asked shift: free moves first, then moves inside `PREFERENCE_COVERAGE_ALLOWANCE` (0.02, the
  owner's maximum) of each coverage count of the selected schedule; no gap count may rise. The selected schedule is never rewritten; the result is
  `PREFERENCE_CANDIDATE`, and its audit record says the cost and which measure refused each move. Rule and A/B: `evidence/phase_bp`.
- **Runner:** `preference_coverage_verdict` re-checks the allowance on the independent validator's numbers (never above 2%); the outcome text says the cost.
- **Website:** the version "Tool, closer to preferences" says what it costs. A run that just finished puts it in use by itself when no version of that week
  is in use and it costs no coverage (owner: "yes", then "go with 1"); a version that costs anything stays offered; it never replaces a version a person chose, and versions added to old runs at start stay offered only.
- **Open (measured, not fixed):** when a run is short of time the schedule comes from the `deterministic_target_baseline` skeleton, which weighs Preferences
  least (144 of 180 honoured against 177); the preference step got 1 s at the end of a 300 s run. See `evidence/phase_bp/PREFERENCE_AB.md`.
- **Navigation:** account menu in the top bar (`details.acct`), the menu link People reads Accounts, and People, Weeks and Schedules start with links to
  their own sections (made in `app.js` from the headings on the page).

## Phase BN and BO (owner, 2026-11-12): four looks, regrouped menu, better break tools

- **Looks (BN-1):** Atelier (light, was Tide), Lacquer (dark, default, was Night watch), Drafting table, Platinum (new, cookie `graphite`). `light` and `dark`
  cookies keep their meaning. Tokens in `webapp/static/app.css`, contrast in `evidence/phase_ba/contrast.py` (0 failures), design notes in `webapp/DESIGN.md` v6.
  Look tests were re-pinned with the reason in each (test_ag_look, test_markup_xy, test_runs).
- **Menu (BN-2):** groups are Today, Plan (Weeks, Schedules, Volumes), Requests (Leave and swaps, Coaching), Reports, People, Admin. Labels and URLs are
  unchanged. Not built from the sample (`evidence/phase_bn/nav`): the account menu and in-page jump tabs; renaming People to Accounts was left out so no page
  label changes. Built later the same day (see Phase BP).
- **Break tools (BO):** Fix rest of the day asks the exact solver first with the worst interval lifted (`rescue.solve(lift_worst=True)`, `DayBook._fix_exact`), A/B in
  `evidence/phase_bo/FIX_EXACT_AB.md`; channel planning: measured, no change (`CHANNEL_SPEED.md`). The preview shows which search made the proposal (BN-3).

## Security review and hardening (owner, 2026-11-11)
Verdicts, the deployed patch's identity, the read-only-code design and what is still open: `docs/security/SECURITY_STATUS_2026-11-11.md`; outbound access:
`docs/security/EGRESS_DESIGN.md`. In this release: the deployed 10-file website patch (ported byte for byte, plus its gaps closed), code owned by root and
read-only to the website (`deploy/seal_package.sh`, `rollback.sh`, the service file, `install.sh`/`update.sh`/`apply_patch.sh`), an Unlock button for locked
accounts (admins any; supervisors their own programs; IP release stays admin), a one-hour idle sign-out, passwords last 30 days (forced change after, a reminder in the last 7; `PASSWORD_MAX_DAYS` in `webapp/store.py`), `run_tests.sh` without a fixed `/tmp` name.
**After the first update that installs this release, run `sudo bash /opt/scheduler/package/deploy/seal_package.sh /opt/scheduler/package` once**
(the old installed `update.sh` hands the code back to the website account); then `--check`. Local proof: `python tools/readonly_check.py --gate` as root.
Not done and listed there: MFA, forced change of old weak passwords, egress, SSH source range, patches, backups, independent test.

## Phase BM (owner, 2026-11-10): the forecast section rebuilt
The owner's screens showed a number on the hour and 0 on the half hour, no way to look at 60 minutes, and the zone fixed. Plan:
`docs/superpowers/plans/2026-11-10-phase-bm-forecast-rebuild.md`; how-to: `docs/howto/FORECAST_INTERVAL_ZONES_METHODS.md`.
- **Hourly history** (`webapp/volumes_grain.py`): hourly rows and zero-half-hour days are shared over the program's intervals at upload; held days are
  fixed from the Data tab (`/volumes/actuals/spread-hourly`). Two older tests that pinned "coarser rows are refused" were re-pinned with the reason.
  **The owner's own history is hourly: after installing, open Data and press the button for each channel.**
- **Every 30 or 60 minutes** (`Volumes.view_every`, `report_every`, the `every` parameter). The requirement tabs do not follow it.
- **Zones** (`volumes_zone.stitch`, `shift_hours`): the forecast in another zone takes its edge hours from the saved neighbouring weeks; the report
  from the real neighbouring days; hours worked can be typed in another zone. Storage is unchanged (the program's zone), not moved to UTC.
- **Methods** (`webapp/forecast_methods.py`): five methods back-tested on the program's own weeks, shown as a table with "Use this number". Both
  pre-registered rules for taking the best one automatically failed (`evidence/phase_bm/methods.md`), so the suggestion is still the trend.
- **Three steps**: tabs "1. Data", "2. Forecast", "3. Staffing" (new, `tab=staffing`), then Months ahead, How we did, Settings.
- Lesson: test runs leave an app folder in `/tmp` each (`tmpXXXXXXXX` with `scheduler.db`); 48,000 of them filled the disk and every test failed
  with "database or disk is full". Run tests with `TMPDIR` set to a folder you delete afterwards.

## Phase CD (owner, 2026-12-08): the forecast, from research to two measured changes
- Research: `research_notes/Forecast methods research/methods.md` (Taylor 2008, Ibrahim et al. 2016, Koole & Li 2023, M4/M5, vendor docs). Rules
  pre-registered and committed alone (972fd8d, then R1b in bc6ee02); harness `evidence/phase_cd/accuracy.py`, `accuracy_r1b.py`; runs in the same folder.
- Shipped: R3 (`forecast_methods.predict("combined")`, the suggestion's method in `VolumeBook._history_base` on `_clean_series`) and R1b
  (`forecast._shape_of`, `smooth`, `QUIET = 100`). Not shipped: R1 (all-day smoothing), R2 (12/24-week window), R4 (rest-of-day update: an owner
  decision if wanted despite the normal-day cost).
- Re-pinned with the reason: six `"trend"` method checks in `test_bj_volumes_book` and `test_bm_methods`, the pooled shape in `test_br_forecast_accuracy`.
  Tests: `test_cd_forecast.py`.

## Phase CC (owner, 2026-12-08): headcount week over week
- "Something to track HC changes WoW and to be captured also"; then "fancy easy use and tracking things accurately with emp id or names". Plan:
  `docs/superpowers/plans/2026-12-08-phase-cc-headcount-week-over-week.md`; how-to: `docs/howto/HEADCOUNT.md`.
- `webapp/headcount.py`: `roster` (Emp ID, language, TL, working/leave/off), `compare` (Emp ID first, then folded name; same Emp ID under a new name is
  `renamed`), `rows` (a missing week compares across the gap), `monthly_attrition` (spanned weeks), `HeadcountBook` (weeks from `DayBook.version`, team
  manager from `team_of`, reasons in `hc_moves`, a QUIET table). Routes `headcount_page`, `headcount_reason`, `headcount_xlsx` (`schedules_view`,
  `schedules_change`); menu link under Plan; route map regenerated; the Capacity tab shows the measured rate as a hint only.
- Tests: `test_cc_headcount.py`, `ThePhaseAAInTheBrowser.test_phase_cc_headcount` (screens `evidence/phase_cc/screens/`).

## Phase CB (owner, 2026-12-07): Rescue the day proposed nothing on an operating day from 12:00
- Root cause: `rescue.solve` moved only offset-0 shifts; on a page from the operating day's start (`rebase`, Phase AK) every shift that began before the
  start is offset -1, so no break of the morning's people could move (last night's shifts on a page from midnight likewise). `solve(earlier=True)`, used
  by Rescue only, moves their breaks at or after the page's start; moves carry their shift's date (`rescue_plan.dated`); `defaults_for` reads the rules
  of that shift (`_rule_people(offset=-1)`); `apply_rescue` keys breaks by (name, idx, date). Fix rest of the day's exact search is unchanged.
- Measured in `evidence/phase_cb/RESCUE_WINDOW.md`: never worse, better in 6 of 9 made-up days. Tests: `test_cb_rescue_window.py`.
- Same limit, not changed (owner not asked): Fix rest of the day's breaks, Replan the day's breaks and Change several breaks still leave shifts that
  began before the page's start alone.

## Phase CA (owner, 2026-11-23): "Not checked" until the RTA marks attendance
- "associates by default on present which maybe missed by the RTA ... can we name the default like present default and they change it to present
  manually?" A shift with no attendance record has `marked: False` in the day view (`day.py`, the lane segment). The Timeline's and the person dialog's
  attendance boxes show a disabled "Not checked" option, selected, with an amber edge (`select.att.unchecked`); picking Present saves a record (as
  before) and the edge goes. They still count on the floor exactly as before (the floor's numbers do not change). The shift-start and team manager
  chips add "N not checked" (`unchecked` in `shift_groups` / `team_groups`). The first label, "Present (not checked)", was cut off in the box.
- Owner, same day: "only today and future days and thing before today not checked should be present". `checking = on >= today` (the page's day
  against the program's own clock) in `routes/day.py`; on an earlier day the boxes show Present and the chips count nobody not checked.
- Re-pinned with the reason: `ThePhaseXYInTheBrowser.present_lane` marks the first people Present before its keyboard tests (they start from a checked
  Present). Tests: `test_ca_present_unchecked.py`, `ThePhaseAAInTheBrowser.test_phase_ca_present_not_checked`.
- Patch work after the 2026-11-19 package: build patches against the installed package `7f684958...` (kept as `INSTALLED_BASE_7f684958.zip` in the
  session scratchpad; `dist/` is rebuilt by the full chain).

## Phase BZ (owner, 2026-11-23): the team manager from the schedule's TL column
- "Why not taken from the schedule uploaded already?" The Schedule tab's TL column was already read (`versions.read_week`, "tl") and shown on the
  Schedules page, but BX looked only at accounts. `DayBook.team_of(program, on)` now adds the TL of the schedule in use that day for everyone the account
  and the sheet leave out (order: account, sheet, TL); a TL that is a team manager account joins it. Missed in BX because the search looked for
  "team manager"/"team leader", not "TL".
- Re-pinned with the reason (the made-up schedule's TL is "Team Lead 001" for everyone): four assertions in `test_bx_team_manager_filter` and two in
  `test_bw_days_off_tab`. Tests: `test_bz_team_from_schedule.py`. The sheet box now says it is optional and corrects the TL column.

## Phase BY (owner, 2026-11-23): the roster name to team manager sheet
- After BX's filter showed nothing on the server (no associate accounts linked), the owner chose "Yes build the roster name to team manager sheet".
  `webapp/team_sheet.py` reads two columns, Roster name and Team manager (.xlsx or .csv, with the people sheet's safe reader and card-number check;
  two team managers for one name, missing headings, empty, names over 80 characters are refused in words) and writes it back. Kept per LOB as JSON in
  `app_settings` under `team_sheet:<LOB key>` (`DayBook.team_sheet` / `set_team_sheet`). A LOB renamed later loses its sheet (upload it again).
- `DayBook.team_of`: an account's team manager comes first (approvals use it); the sheet fills the rest; a sheet name that is an active team manager
  account of the program (display name or username, any case) joins that account's id, else its key is `n:<name>`.
- On the Timeline, under the filter: "Team managers sheet" (download for `rta_view`; upload, replace and remove for `setup`). Routes `day_team_sheet`
  (POST /day/teams) and `day_team_sheet_xlsx`; audit labels `team_sheet_saved` / `team_sheet_removed`; route map regenerated (two routes added).
  Tests: `test_by_team_sheet.py`, `ThePhaseAAInTheBrowser.test_phase_by_team_managers_sheet`.

## Phase BX (owner, 2026-11-23): filter by team manager, and the team manager beside each name
- "Add a small filter same as the one per shift start with team manager, and add team manager name next to associates in smaller text just for reference
  and easier search." `DayBook.team_of(program)`: roster name -> the team manager on the associate's account (an active associate account with that
  roster name that can open the program, as `SwapBook.account` finds it; an active team manager, `approvals.team_manager_of`). `day.team_groups` groups
  the Timeline's people like `shift_groups`, then "No team manager" (`tm=none`); `tm=<user id>` filters, and with `shift=` shows the people in both;
  each bar's links keep the other filter. No bar when nobody has a team manager.
- The name sits under the associate's name in small text (`.tl-tm`) on the Timeline and the Days off tab. Tests: `test_bx_team_manager_filter.py`,
  `ThePhaseAAInTheBrowser.test_phase_bx_team_manager_filter` (screens `evidence/phase_bx/screens/`).

## Phase BW (owner, 2026-11-23): the RTA's Days off tab
- "Add a tab in RTA for all available off days for that day in order to cancel any of them if needed." `view=daysoff` (one LOB; hidden when LOBs are
  merged) lists `DayBook.days_off_panel`: everyone off and not called in, their span the day before and after (`neighbours`), who is already called in,
  and the Shift Library. Each row posts to `/day/add` as "Day off cancelled"; `day_add` now takes a Shift Library `shift` when no From and To are typed
  (typed times win; neither is refused in words). Same checks and rest-gap warning as + Add. Undo stays under Activities on the Overtime tab.
- Styles `.do-t`/`.do-form` in `app.css` (a card per person under 720 px). Tests: `test_bw_days_off_tab.py`,
  `ThePhaseAAInTheBrowser.test_phase_bw_days_off_tab` (screens `evidence/phase_bw/screens/`).

## Phase BV (owner, 2026-11-23): overtime of any length, with a warning over 4 hours
- "The website is not accepting OT more than 4 hours make it unlimited with warnings." `DayBook.add_activity` places overtime by the shift edge it
  touches (`_touching` in `webapp/attendance.py`), any length under a day; over `OVERTIME_MAX` (still 240) adds "would work N hours of overtime, more
  than 4" beside the rest-gap warning (preview and page). Refused: overtime into the person's own previous or next shift (new), and before a shift that
  would start the day before (unchanged). + Add offers 5 to 16 h for Overtime only (`OT_LENGTHS`, `data-ot-only`). The automatic offers still stop at 4 h.
- Re-pinned with the reason: `test_aj_overtime`, `test_aj_rest`, `test_attendance` (each pinned the refusal). Tests: `test_bv_overtime_unlimited.py`,
  `ThePhaseAAInTheBrowser.test_phase_bv_overtime_lengths_past_four_hours` (screen `evidence/phase_bv/screens/overtime_six_hours.png`).

## Phase BU (owner, 2026-11-19): alerts by email ("1": the owner's Gmail sends to itself with an app password)
- `deploy/mail_alert.py` (stdlib smtplib, STARTTLS on 587, `smtp.gmail.com` by default): `send()` returns None when `ALERT_EMAIL` is unset, False with
  a reason (never the password; a refused sign-in shows only its code) when it cannot send. `disk_alert.py` emails the same words as the group post
  (a failed email is not remembered, so it is tried again); `db_backup.py` emails a failed night.
- The password is `/etc/scheduler/smtp-password` (root 600, made empty by `setup_timers.sh`, never overwritten), handed to both services by systemd
  `LoadCredential`; the owner types it with `read -rs` (`deploy/disk_alert_setup.md`). Tests: `test_bu_email_alert.py`. The owner's address goes
  only in the server's `/etc/scheduler/disk-alert.env`, never in the repository.

## Phase BT (owner, 2026-11-19): nightly database copy and the disk alert on timers
- `deploy/db_backup.py` (SQLite backup API, `integrity_check`, gzip, 600 files in a 700 folder, newest `KEEP`=14 kept; fail-closed: missing or damaged
  database or too little free space writes nothing and deletes no older copy) run by `scheduler-backup.timer` at 23:30 UTC as root, writing only
  `/var/backups/scheduler`. Owner: "no off-server copy", so the copies are on the same disk.
- `disk-alert.timer` every 15 minutes runs the existing `deploy/disk_alert.py` as `scheduler`; the group is `ALERT_UNIT` in `/etc/scheduler/disk-alert.env`
  (made once, never overwritten, a LOB name never a link). The owner has not named a LOB yet, so it logs to the journal only until they do.
- `deploy/setup_timers.sh` puts both in place; `install.sh` and `update.sh` call it. `deploy/disk_alert_setup.md` (the note `disk_alert.py` always
  pointed to, which did not exist) says how to check, restore and name the group. Tests: `test_bt_backup_timers.py`.

## Installed (2026-12-07): patch CB_RESCUE_EARLY_SHIFTS
Patch sha256 `f52d618c9887d8fde816c21eb87ec01d73f0b5394d2dd61064593ec3b639f020` (from c54ae0e, made against the installed package `7f684958...`
with `--after` BT, BU, BV, BW_BX, BY, BZ_CA and CA2) applied with `apply_patch.sh` at 23:16 server time: 37 files matched, SEALED, the website
answered. It carries everything since the 2026-11-19 package (BY, BZ_CA and CA2 included). Backup of the replaced files:
`/opt/scheduler/patch-backups/CB_RESCUE_EARLY_SHIFTS-20261207-231635`.

## Installed (2026-11-23): patch BW_BX_DAYSOFF_TEAMS
Patch sha256 `c2ab138e5f4ff12d8c31ad4cc690d20674b9536b15e5cf04ac1e80904f158b0d` (from c9e1dad, `--after` BT, BU and BV) applied with `apply_patch.sh` at
17:56 server time: 27 files matched, SEALED, the website answered. Backup of the replaced files: `/opt/scheduler/patch-backups/BW_BX_DAYSOFF_TEAMS-20261123-175642`.

## Installed (2026-11-23): patch BV_OVERTIME_ANY_LENGTH
Patch sha256 `0453d5197ec26d7b00496b156c44ce05fff62740d2379724d6e782ec29c158f5` (from 46b6eef, `--after` BT and BU) applied with `apply_patch.sh` at 17:22
server time: 23 files matched, SEALED, the website answered. Backup of the replaced files: `/opt/scheduler/patch-backups/BV_OVERTIME_ANY_LENGTH-20261123-172249`.

## Installed (2026-11-19, evening): patch BU_EMAIL_ALERT (BT and BU together)
Patch sha256 `bcf1af3ed3f5854a9a34bd49f7225430d926a465f80c0787d61cda5b64d2e75c` (from 56b61b7, made against the installed package with
`--after BT_BACKUP_ALERT.zip`) applied with `apply_patch.sh`, then `setup_timers.sh`. The owner set `ALERT_EMAIL`/`SMTP_USER` in
`/etc/scheduler/disk-alert.env` and wrote the Gmail app password into `/etc/scheduler/smtp-password` themselves (piped over ssh with history off;
600 root, 19 bytes). The `disk_alert.py --test` run under systemd-run with `LoadCredential` reported "email sent" and the owner received it.
No LOB is named in `ALERT_UNIT` (email only).

## Installed (2026-11-19)
The owner installed RC9.2.2 with phases BQ, BR and BS (sha256 `7f684958dbfd38bccd038f9868f03fa6076e2a87abfebfe5bc663c28a47b12df`, built from
6ce2222) on the server (`84.13.140.126`, reached from Oracle Cloud Shell with the key file named in its history). Steps, all from Cloud Shell over ssh:
database copied to `/root/backups/scheduler-2026-11-19.db` (17:03 server clock, website running); the **new** `update.sh` run from the unzipped zip
(the installed one predated sealing): SEALED, runtime check PASS (ortools 9.15.6755 exact, `cp_sat_smoke` OPTIMAL), service writes only
`/var/lib/scheduler`; safety gate on the server: GATE PASS, 84 suites, 1642 tests (3 skipped there, 2 locally); Caddyfile re-rendered from the
template (the diff added only the Phase BQ timeouts block), validated and reloaded at 19:26 Egypt time (`/etc/caddy/Caddyfile.before-bq` kept);
then `seal_package.sh --check` SEALED, both services active, `/login` 200. Not checked: whether a `scheduler.db-wal` file existed at backup time.

## Installed (2026-11-09)
The owner installed the audited package (sha256 `75e973f4b4f5d4a7dfb1564cedcd6223875514cd7014b28e49664410c044e8cf`, built from 5470611) with
`deploy/update.sh`; the website reported `active`. The server's address comes from Cloud Shell's history (the address in
`deploy/ORACLE_SETUP_GUIDE.md` is an example: it timed out).

## Rotation tests made stable (audit, 2026-11-08)
`webapp/tests/test_bc_channel_rotation.py` used to compare one planner run against one run, and the two sides overlap, so it failed about 1 run in 6
with nothing wrong. Both comparisons now use the mean of 8 runs per side (the module takes about 4 minutes); the claim and limits are unchanged.
Measurement, mutation check and the rejected deterministic solve: `evidence/phase_bl/channel_solver_ab.md`. The channel planner's placing of blank breaks also missed the normal maximum gap in 3 of 20 runs at 12 s; by the owner's decision
(2026-11-08) it gets 25 s and missed none of 20 (same file). There is no known timing-sensitive test left;
a failure of this module is real until shown otherwise.

## Phase AZ (owner, 2026-10-24: "make sure all our code, engine and website, is fully organized")

**Website, done.** `create_app` in `webapp/app.py` was one function of 5,107 lines (119 routes, 122 helpers, 293 shared names). The routes now live in `webapp/routes/<area>.py` (19 areas, registered in the old order by `webapp/routes/__init__.py`); `app.py` keeps the stores, the request hooks and the helpers the areas share (about 630 lines). Each area has `register(app, ctx)`; `ctx` holds the shared helpers (read as `ctx._name`), and the clock, `operating_span`, `plan_day` and `__file__` are read as `A.name` (the app module) so tests that replace them still work. Endpoint names, addresses, hooks and filters are unchanged: `webapp/tests/test_az_route_map.py` pins them (`route_map.json`; rewrite it with `--write` only when a route is added or removed on purpose). To add a route, put it in the area it belongs to. Tests that read the source for a handler or a pattern read `app.py` and `webapp/routes/` together.
**Not done, for the owner to decide:** the engine (`engine/_tools/l632_universal_scheduler.py`, 26,468 lines, `run_case` alone 3,929) and the copies under `candidates/` and `experiments/` (about 44,000 lines): restructuring it risks the results the protected baselines pin. Smaller next steps for the website: the `day` area is 1,458 lines; `store.py`, `attendance.py` and `day.py` are each 1,800 to 2,500 lines; module-level helpers that the areas import from `app.py` could move to their own modules.

**Engine map (owner, 2026-10-25; Phase AZ).** `docs/ENGINE_MAP.md` is written from the engine by `tools/engine_map.py` (stages of `run_case`, functions by job with callers, what the wrapper, validator, tools and website use, the six process-wide switches, the files that pin the engine's hash, and a symptom-to-place table). It holds line numbers and the engine's sha256, so `tests_staged/test_rc9_2_58_engine_map.py` fails after any engine edit until `python3 tools/engine_map.py --write` is run; `tools/refresh_engine_identity.py` does that too. `testing/` is a sandbox copy of the engine and its gate (see `testing/FINDINGS.md`): the gate passes there (79 suites, 1,574 tests); the main engine was not changed.
