# Phase CD: rules for changing the forecast (pre-registered 2026-12-08, before any run)

Owner, 2026-12-08: "develop the forecast search well and start working on that". Candidates come from the research notes
(`research_notes/Forecast methods research/methods.md`): a smoothed interval shape (Koole & Li 2023), a longer pattern window (Taylor 2008's
24-week seasonal mean), an equal-weight combination of the weekly methods (M4: 12 of the top 17 were combinations), and updating the rest of the day
from the morning's actuals (Shen & Huang 2008; Weinberg et al. 2007). Each is a behaviour change, so each ships only if it meets its rule here. The
harness is `evidence/phase_cd/accuracy.py` (made-up histories with a known truth, as Phase BR's), run on two seed sets: 1 to 5 and 101 to 105.
Every figure is the mean over a seed set's five seeds.

## R1: smoothing the interval shape
**Today (`P`).** Each weekday's interval shape is pooled: its contacts summed over the chosen weeks, over the weekday's total (Phase BR).
**Candidates.** `S3`: `P` smoothed with weights 1, 2, 1 over each interval and its two neighbours; `S5`: weights 1, 2, 3, 2, 1. Only open intervals
(a pooled share above zero) take part: a closed interval stays zero and is never a neighbour; then the day is renormalised.
**Histories.** Phase BR's five (30-minute intervals, six chosen weeks, levels 1,500 / 7,000 / 35,000 / 200,000 contacts a week, and "drift 7,000"),
plus two sharp ones at 7,000: "step and spike" (the day opens at 08:00 at its full rate, and 13:00 to 13:30 is 60% above its neighbours every week),
and "15-minute" (the same day shape in 15-minute intervals).
**Score.** Interval WAPE of the forecast week against the known expected counts, given the true week total (so only the shape is scored).
**Rule.** Adopt a candidate only if, on both seed sets, its WAPE is lower than `P`'s on at least 5 of the 7 histories and never more than 0.5 points
higher on any. If both pass, the one with the lower mean WAPE over all histories and both seed sets. Otherwise `P` stays.

## R2: how many weeks the pattern is read from
**Today.** The shape and day mix come from the 6 most recent clean weeks.
**Candidates.** 12 weeks; 24 weeks.
**Histories.** 7,000 and 35,000 contacts a week with a stable shape; "drift 7,000" (the evening peak grows 2% a week); "level shift" (7,000, the whole
volume 30% higher from 3 weeks before the target, the shape unchanged); "shape shift" (7,000, from 4 weeks before the target the evening peak is 40%
larger). Thirty weeks of history each.
**Score.** Interval WAPE as R1, given the true week total.
**Rule.** Adopt a candidate only if, on both seed sets, its WAPE is lower than 6 weeks' on at least 3 of the 5 histories and no more than 0.5 points
higher on "drift 7,000" and on "shape shift". If both pass, the lower mean. Otherwise 6 weeks stay.

## R3: the weekly total
**Today.** The suggested total is the trend (Theil-Sen over the last 6 weeks, `forecast.suggest_total`); the back-test table offers the others.
**Candidate `C`.** The equal-weight mean of the methods that can run for that week: trend, recent, last week, and seasonal when a year of history exists.
**Series.** Sixty made-up weeks each: "flat" (7,000 a week, 6% noise), "growth" (from 5,000, +1% a week, 6% noise), "seasonal" (7,000 with a yearly
swing of ±20%, 6% noise), "level shift" (7,000 then 9,100 from week 45, 6% noise) and "noisy" (7,000, 15% noise).
**Score.** Weekly WAPE over the last 12 weeks of each series, each forecast made 1, 2 and 4 weeks ahead from the weeks before (rolling origin).
**Rule.** Adopt `C` as the suggested total only if, on both seed sets and at each of the three horizons, its WAPE is lower than the trend's on at
least 4 of the 5 series and never more than 1 point higher on any. Otherwise the trend stays.

## R4: updating the rest of today from the morning's actuals
**Today.** No update: the day's forecast stands until the day is over.
**Candidate `U`.** At a time `t`, every interval after `t` is multiplied by a factor f = 1 + w × (A / F − 1), where A is the actual contacts so far,
F the forecast so far, and w = A / (A + 200).
**Histories.** The four levels with a "surprise" day (the true day's volume is the forecast times a factor drawn from a normal distribution with mean 1
and spread 0.15; the shape is as forecast), and the same four with no surprise (the control). Times: 10:00, 12:00 and 14:00. Forty days per
seed.
**Score.** WAPE of the intervals after `t` against the true expected counts.
**Rule.** Build the update into the website only if, on both seed sets, `U` is lower than no update at all three times on every surprise history,
and no more than 0.5 points higher on any control. Otherwise it is not built.

## R1b: smoothing only where volume is low (pre-registered 2026-12-08, after R1's result and before R1b's run)
R1 found `S3` better at low volume and worse at high volume. Koole & Li (2023) put the noise floor of an interval at about √(2/(πλ)) for λ contacts,
so smoothing should only pay where λ is small.
**Candidate `G`.** For each weekday, `S3` when that weekday's mean contacts per open interval per chosen week is below 100, else `P`.
**Histories and score.** R1's seven, R1's score.
**Seeds.** Fresh: 201 to 205 and 301 to 305 (no earlier run used them).
**Rule.** R1's: lower than `P` on at least 5 of the 7 histories and never more than 0.5 points higher on any, on both seed sets. Otherwise `P` stays.
