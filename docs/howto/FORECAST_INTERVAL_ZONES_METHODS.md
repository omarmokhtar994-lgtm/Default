# The forecast: interval, time zones, hourly history and the methods (Phase BM)

The Volumes page reads as three steps: **1. Data** (what really came in), **2. Forecast** (the week's contacts, from your number), **3. Staffing**
(the people needed and the files the schedule reads). Months ahead, How we did and Settings follow.

## Hourly history
- A file whose rows are an hour apart is taken: each hour is shared evenly over the program's intervals, and the check says so.
- A 30-minute sheet with a number on the hour and zero on every half hour is read the same way (at least six hours of volume in the day).
- Days already held like that are listed on the Data tab ("N Phone days look hourly"). One press shares them; every day's total stays the same.
- A real half-hourly day is left alone: one non-zero half hour is enough to keep it as it is.

## Every 30 or 60 minutes
- Forecast, Staffing and How we did have an "Every" picker: the program's own interval, and 30 and 60 minutes where they are coarser.
- Contacts are added up; people needed is the larger of the intervals inside (the hour must cover its busier half); the service level is weighted
  by the contacts. The downloads follow the choice.
- The requirement tabs for the schedule stay at the program's interval.

## Time zones
- Volumes are kept in the program's zone (Settings, "The volumes are kept in"). Every tab says which zone it shows.
- "Show times in" on Forecast, Staffing and How we did reads the page in another zone. It changes nothing that is kept and needs no right to edit.
- A forecast in another zone takes the hours past the week's edge from the forecasts saved for the weeks before and after; where none is saved, this
  week's own pattern stands in, and the page says which.
- How we did in another zone reads the real days either side of the week. Its staffing lines stay in the program's zone, like the schedule.
- Data: "Times in" on each upload and on the typed grid moves the numbers into the program's zone when they are saved.
- Hours worked: "Hours typed in" on Settings moves the hours into the program's zone by today's difference between the two zones. Check them again
  after the clocks change. If two days' hours would land on one weekday, type them in the program's zone.
- The requirement tabs are always in the program's zone. Months ahead works in days and weeks and stays in the program's zone.

## How well each method did
- Under "Help with the number" the forecast shows a table: five ways to work out the week from the history (the trend, the last four weeks, last
  week, the same week last year grown, and the middle of the others), what each says for this week, and its average miss on your own last weeks
  (each week worked out from the weeks before it only).
- "Use this number" puts a method's number into the box. Nothing is used unless you take it; the total is yours.
- The suggestion itself stays the trend. Two rules for taking the best method automatically were written down first and tested on made-up
  histories; both failed (`evidence/phase_bm/methods.md`), so the site shows the evidence and leaves the choice to you.
- Unusual weeks (far from the line through the others) are left out of the test and named under the table.

## The shape of each day (Phase BR, 2026-11-18)
- Each weekday's spread over the intervals is now its contacts added up over the weeks behind the pattern, over that weekday's total. Before, it was
  the middle (median) of each interval's share of the day, which runs low where an interval has few contacts.
- Measured on made-up histories with a known truth before the change (`evidence/phase_br/RULES.md`, R1): the error per interval fell from 14.7 to
  12.6 % at 1,500 contacts a week and from 6.4 to 5.6 % at 7,000, and was lower on every history tried.
- A handle time per interval was tested too (R2) and did not meet its rule: one handle time for the week stays. Where handle time really changes
  over the day it would help; that needs its own rule first.
- The share of the week each day gets is unchanged.

## Phase CD (2026-12-08): two changes that met their rules

Four candidates from the research notes (`research_notes/Forecast methods research/methods.md`) were tested on made-up histories against rules written
before any run (`evidence/phase_cd/RULES.md`, results in the same folder). Two ship:

- **The suggested week total is now the average of the methods** (trend, recent weeks, last week, and the same week last year when a year of history
  exists), shown as "The average of the methods" in the steps and as the "combined" row of the methods table. It beat the trend alone on 5 of 5
  made-up series 1 and 2 weeks ahead and on 4 of 5 four weeks ahead, on both seed sets (error down 0.3 to 3 points). Choosing the year-over-year rate
  still overrides it, and the trend is still used when the history is too short for the combination.
- **A quiet weekday's interval shape is smoothed**: when it averages under 100 contacts per open interval per week, each interval becomes the
  weighted mean of itself and its open neighbours (1, 2, 1); closed intervals stay closed. Busier weekdays keep the pooled shape. On fresh seeds it
  lowered interval error on 5 of 7 histories (about 12.5% to 8.3% at 1,500 contacts a week, about 8% to 4.9% with 15-minute intervals) and was never
  higher.

Not shipped, each for its stated rule: smoothing every weekday (worse at high volume), reading the pattern from 12 or 24 weeks (worse when the pattern
changes), and updating the rest of the day from the morning's actuals (much better on surprise days, but up to 2.8 points worse on normal days, past
the 0.5 allowed).
