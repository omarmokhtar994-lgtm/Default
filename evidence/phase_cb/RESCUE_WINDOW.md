# Phase CB: Rescue the day proposed nothing (owner, 2026-12-07)

Report: "Check on rescue button and how it operates because it's not functioning well". Answers: it proposes nothing; SAKS Tier 1, today
(its operating day starts at 12:00, as the owner's screenshot shows).

## Root cause
`rescue.solve` moved only the breaks of shifts with offset 0 on the page. On a page that starts at the operating day's start
(`window_tools.rebase`, Phase AK), a shift that began before the start keeps offset -1 ("they are not moved"), and on a page from midnight
so does last night's shift. Their breaks still ahead could not move. With a 12:00 start that is everyone who came in during the morning.
Reproduced on the made-up week (nine of 26 sick, page from 10:00): the page from midnight found 8 moves and lifted an interval to the target;
the page from 10:00 found none, because the moves it needed were two afternoon breaks of a person on shift since 08:00.

## Fix
`rescue.solve(..., earlier=True)` (Rescue the day only) also moves the breaks of offset -1 shifts that start at or after the page's start
(never one before it, never one already started), each move carrying its shift's date. `defaults_for` weighs those breaks against their own
shift's rules. `apply_rescue` finds each break by its shift's date as well, since one person can have two shifts on the page with the same break
numbers. Fix rest of the day's exact search, which calls the same solver, is unchanged (`earlier` off).

## Measured (`measure.py`, output in `measure_output.txt`)
Made-up week, Wednesday 14 Oct 2026, k people sick, nothing started. Intervals at the target after Rescue, before and after the fix:

| sick | day starts | at target now | before | after |
|---|---|---|---|---|
| 6 | 00:00 | 18 | 19 | 20 |
| 6 | 10:00 | 24 | 24 | 24 |
| 6 | 12:00 | 24 | 24 | 24 |
| 9 | 00:00 | 15 | 16 | 17 |
| 9 | 10:00 | 21 | 21 | 22 |
| 9 | 12:00 | 23 | 23 | 24 |
| 12 | 00:00 | 11 | 13 | 14 |
| 12 | 10:00 | 17 | 19 | 19 |
| 12 | 12:00 | 19 | 19 | 21 |

Never worse; better in 6 of 9. Every proposal is still recounted by the page itself before it is offered (`rescue_plan`), and the rules
(gaps, languages, channels, 50% floor, at most 3 given up) are unchanged. Tests: `webapp/tests/test_cb_rescue_window.py`.
