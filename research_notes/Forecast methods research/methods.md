# Contact-centre volume forecasting methods: measured accuracy evidence for Team Scheduler

Scope note: researched 2026-12-08. Sources fetched in full this session: Taylor (2008) full text, Ibrahim et al. (2016) full text, Koole & Li (2023) full text, vendor help pages (Genesys, Verint, Calabrio), Call Centre Helper / Peopleware article. Other sources were read at abstract or search-excerpt level only, and are marked that way. Older studies are flagged with their year. Where a figure was not found, it says "not found".

## 1. Published accuracy comparisons of methods for call/contact volume

### Takeaway
The best-measured call-centre comparison (Taylor 2008, half-hourly bank data) found that double-seasonal Holt-Winters and seasonal ARMA win only up to about 2 to 3 days ahead. Beyond about a week, a plain "seasonal mean" (the average of the same half-hour of the week over a moving window) was the best method overall. Simple averages failed only where the seasonal amplitude or the trend drifted. Fixed-effects models (day-of-week × interval means) are "difficult to beat" for point forecasts 2 or more weeks ahead (Ibrahim et al. 2016). Mixed-effects and ML models help mainly at short lead times. In the M4 competition, combinations dominated. M5 was won by LightGBM, but on retail data with many exogenous features. No published call-centre head-to-head of TBATS, Prophet or Theta was found this session.

### Cited Findings
**Taylor (2008), Management Science 54(2):253–265. 2008 study, UK retail bank, 5 half-hourly series plus an Israeli bank series**
- Methods compared: seasonal random walk (S1); seasonal mean, i.e. the mean of the same half-hour of the week over a 24-week moving window (S2); seasonal ARMA (S3); periodic AR (S4); exponential smoothing for double seasonality, i.e. Taylor's intraday + intraweek Holt-Winters (S5); dynamic harmonic regression (S6). Also deseasonalised random walk, mean, median, simple ES and robust ES (D1–D5). Lead times ran from one half-hour to 14 days. Metrics were MAE, RMSE and MAPE. Initial estimation sample: 24 weeks. — [Taylor 2008 PDF](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf)
- Abstract: "strong potential for the use of seasonal ARIMA modeling and the extension of Holt-Winters for predicting up to about two to three days ahead and that, for longer lead times, a simplistic historical average is difficult to beat." — [Taylor 2008 PDF](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf)
- Table 6, half-hourly MAPE (%) for the UK Central Telephony series, by horizon in days (1-2 / 3-4 / 5-6 / 7-8 / 9-10 / 11-12 / 13-14 / all):
  - Seasonal mean S2: 9.7 / 9.8 / 9.8 / 9.7 / 9.7 / 9.6 / 9.2 / **9.6**
  - Seasonal ARMA S3: 8.5 / 9.5 / 9.8 / 10.1 / 10.7 / 10.6 / 10.4 / 10.0
  - Double-seasonal ES S5: **8.0** / 9.1 / 10.1 / 10.7 / 11.5 / 12.0 / 11.9 / 10.5
  - DHR S6: 11.0 … 11.0
  - Seasonal random walk S1: 11.4 … 12.1
  - Deseasonalised mean D2: 9.7 overall; deseasonalised median D3: 9.8; simple ES D4: 12.8
  - Source: [Taylor 2008 PDF](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf)
- Table 5, MAE for the same series: S2 = 107 overall, the best. S5 = 90 at 1–2 days (the best there) but 144–148 at 11–14 days. S2 "outperformed all others at all lead times beyond six days ahead." — [Taylor 2008 PDF](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf)
- Counter-example, the Channel 4 series, whose seasonal magnitude changed over the sample. Table 8 MAE: seasonal mean S2 = 2.9 against 1.5 for SARMA and double-seasonal ES. Taylor warns of "the danger of using simplistic historical averages for series for which the magnitude of the seasonality changes substantially… A similar comment can be made for series with trend." — [Taylor 2008 PDF](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf)
- Israeli bank: SARMA and double-seasonal ES beat the simple benchmarks "only up to a lead time of two days." — [Taylor 2008 PDF](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf)
- Taylor notes that the "average size of the percentage error [is] greater than 8% for prediction beyond a day-ahead" at half-hour level. He suggests combining competing methods by weighted average as an alternative to selecting one. — [Taylor 2008 PDF](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf)
- DHR "performed poorly for the early lead times, but… was more competitive beyond about a week ahead". Its state-space/Kalman complexity is an obstacle. — [Taylor 2008 PDF](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf)

**Ibrahim, Ye, L'Ecuyer & Shen (2016), IJF 32(3):865–874, literature survey and case study**
- "Ibrahim and L'Ecuyer (2013) and Taylor (2008) have shown that it is difficult to beat fixed-effect models in terms of the accuracy of long-term point forecasting (e.g., two weeks or more). Nevertheless, for short-term forecasting, one can exploit interday and intraday dependencies." The fixed-effects model is Y = α_day + β_interval + θ_day×interval + noise. — [Ibrahim et al. 2016 PDF](https://roubaibrahim.com/CallCenterForecastingSurvey.pdf)
- Case study setup: Canadian call centre, 2 call types, 200 consecutive workdays, models fitted on **6 weeks** of history. Models: MU (Gans et al. 2015 multiplicative), ME (Aldor-Noiman et al. 2009 mixed effects), and BME1/BME2 (Ibrahim & L'Ecuyer 2013 bivariate mixed effects). Metric: interval-level RMSE plus 95% PI coverage. — [Ibrahim et al. 2016 PDF](https://roubaibrahim.com/CallCenterForecastingSurvey.pdf)
- Case-study RMSE results (MU / ME / BME1 / BME2):

  | Call type | 1 day | 1 week | 2 weeks |
  | --- | --- | --- | --- |
  | A | 23.51 / **21.76** / 22.59 / 22.69 | 30.63 / **29.59** / 31.37 / 31.10 | 37.64 / 37.51 / 38.04 / **37.07** |
  | B | 16.80 / **16.31** / 16.46 / 16.49 | 18.55 / **17.95** / 17.99 / 18.12 | 21.05 / **20.55** / 20.81 / 20.75 |

  "ME produces the most accurate point forecasts in most scenarios." Gaps between models are small: about 1–7% at 1 day, falling toward about 1–2% at 2 weeks. — [Ibrahim et al. 2016 PDF](https://roubaibrahim.com/CallCenterForecastingSurvey.pdf)
- The survey also cites Taylor (2012), Management Science 58(3):534–549. That paper's Poisson-count Holt-Winters with a gamma-distributed stochastic rate "outperformed the basic Holt–Winters" model for density forecasting. — [Ibrahim et al. 2016 PDF](https://roubaibrahim.com/CallCenterForecastingSurvey.pdf)
- Early transfer-function studies, cited by the survey: Andrews & Cunningham (1995, L.L. Bean), ARIMA with transfer functions for advertising and holidays; Bianchi, Jarrett & Hanumara (1998), ARIMA with interventions beat Holt-Winters for telemarketing. Both are older studies. — [Ibrahim et al. 2016 PDF](https://roubaibrahim.com/CallCenterForecastingSurvey.pdf)

**Koole & Li (2023), "A practice-oriented overview of call center workforce planning", Stochastic Systems**
- "There is no consensus on which method is preferable in the most common situations." Many papers ignore intrayear seasonality and events. — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
- Recommended robust approach: Hyndman (2013)-style smoothing plus "a separate regression for events using dummy variables". Alternatively, "a linear regression model with a polynomial for the trend and dummy variables for the seasonal components and the different types of events works quite well". Because call-centre actuals are multiplicative, "it is advisable to use Poisson regression, that is, to execute the regression on the logs of the actuals." — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
- The typical practitioner method is "last year × this year's growth", ĥ_t = h_{t−y}·h_{t−w}/h_{t−y−w}, adapted for events. "Some scheduling tools offer forecasting functionality but rarely more advanced than this." — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
- Ratio forecasts (volume driven by sales) are questionable because of collinearity with trend. "Testing it is the only way to find out, and often, it is indeed not the case [that it helps]." — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)

**Barrow (2016/2017), "Forecasting intraday call arrivals using the seasonal moving average method", Journal of Business Research (abstract and summary level only)**
- Data: bank call centres in the US, UK and Israel. The seasonal moving average (SMA) generally beats more complex methods at long horizons but is weaker at short and medium horizons. The choice of averaging-window length "significantly impacts" accuracy. A hybrid of SMA and a neural network improved short-term accuracy without losing long-term accuracy. Numeric error figures: not extracted this session. — [Barrow, Coventry repository PDF](https://pure.coventry.ac.uk/ws/portalfiles/portal/13278513/Forecasting_intraday_call_arrivals_using_the_seasonal_moving_average_method.pdf)

**Albrecht, Rausch & Derra (2021), Journal of Business Research 123:267–278 (abstract only)**
- Data: online retailer, two queues (customer support and complaints), half-hourly observations over 174.5 weeks. Common time-series models were compared with ML models using cross-validation with an **expanding rolling window**. "The random forest (RF) algorithm yields the best prediction performances." Error figures and the list of baseline models: not found (paywalled). — [IDEAS/RePEc abstract](https://ideas.repec.org/a/eee/jbrese/v123y2021icp267-278.html)

**M4 and M5 competitions (general forecasting, not call-centre data)**
- M4 (Makridakis, Spiliotis & Assimakopoulos 2020, IJF 36(1):54–74): 100,000 series, 61 methods. "Out of the 17 most accurate methods, 12 were 'combinations' of mostly statistical approaches." The winner (Smyl, a hybrid ES-RNN) scored sMAPE 11.374, MASE 1.536 and OWA 0.821, about 9.4% better on sMAPE than the Comb benchmark. Second place (Montero-Manso et al., a feature-weighted combination) scored OWA 0.838. — [M4 paper, ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0169207019301128); [Wikipedia summary of M4 findings](https://en.wikipedia.org/wiki/Makridakis_Competitions)
- M4's Comb benchmark is the simple average of SES, Holt and damped-trend ES (per the M4 paper; composition not re-read this session). — [M4 paper](https://www.sciencedirect.com/science/article/pii/S0169207019301128)
- M5 (Makridakis et al. 2022, IJF 38(4):1346–1364): 42,840 Walmart hierarchical sales series. "Most of the methods utilized LightGBM", for its handling of many exogenous and categorical features. — [M5 paper](https://www.sciencedirect.com/science/article/pii/S0169207021001874)

**Hierarchical and temporal reconciliation**
- Athanasopoulos, Hyndman, Kourentzes & Petropoulos (2017, EJOR): "forecasting with temporal hierarchies increases accuracy over conventional forecasting, particularly under increased modelling uncertainty". Not call-centre data. — [MPRA abstract](https://mpra.ub.uni-muenchen.de/66362/); [Hyndman PDF](https://robjhyndman.com/papers/temporalhierarchies.pdf)
- Koole & Li (2023) list hierarchical forecasting of call volumes as an open research topic. "Combining similar types to lines can sometimes improve the forecast (Ibrahim and L'Ecuyer 2013)." — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)

### Inferences
- Team Scheduler's two splits are essentially the fixed-effects / seasonal-mean family: weekday shares from medians, and a pooled interval shape. That family is the long-horizon winner in Taylor (2008) and Ibrahim et al. (2016). The literature therefore does not argue for replacing it for horizons of 1 week or more. It argues for (a) a trend/level-adaptive component where seasonality or level drifts (Taylor's Channel 4 warning), and (b) short-horizon (≤2–3 days) dynamic methods or intraday updating.
- The existing Theil-Sen 6-week trend default is a reasonable answer to Taylor's "series with trend" caveat. Whether it beats a plain multi-week mean at 2+ weeks ahead is exactly what Taylor's tables suggest could go either way. It is a good candidate for the pre-registered A/B.
- Combination (for example, an equal-weight mean of the 4–5 existing weekly methods) is supported by M4 and suggested by Taylor (2008). It is cheaper than selection and implementable in numpy. Back-test selection on short histories is noisy (10 weeks gives very few holdout points).

### Gaps
- No call-centre study fetched this session measures TBATS, Prophet, Theta or LightGBM against the seasonal mean with published numbers. Prophet appears only as a vendor option (Verint, Q4). Not found.
- MinT (Wickramasuriya, Athanasopoulos & Hyndman 2019) applied to call-centre weekly / daily / interval hierarchies: no call-centre application found.
- Albrecht et al. (2021) and Barrow (2016/17) numeric error tables: not extracted (paywall or summary-only access).
- Ibrahim & L'Ecuyer (2013), MSOM 15(1):72–85: cited via the survey only; its own tables were not read.

## 2. Intraday forecasting: fixed proportions vs dynamic intraday updating

### Takeaway
The academic consensus is that updating the rest of the day from the morning's actuals "can reduce forecasting errors substantially" (Shen & Huang 2008; Weinberg et al. 2007). Practitioners rarely do it. Koole & Li (2023) say the forecast "is rarely updated after the agent schedule is made although that would likely result in increased accuracy". Separately, plain averaged intraday profiles overfit, and smoothing across neighbouring intervals gives "much better results". Exact percentage gains for updating were not extracted.

### Cited Findings
- Koole & Li (2023): "After determining daily volumes, they have to be drilled down to the intraday volume… they take the average of the profiles… However, this method leads to considerable overfitting; the average profile often shows quite some variability. Much better results are obtained by using the fact that you expect neighboring intervals not to vary that much and by fitting a polynomial or a smoothing spline." They cite Soyer & Tarimcilar 2008, Channouf & L'Ecuyer 2012 and Bakker et al. 2019. — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
- Koole & Li (2023): "Reforecasting using the most recent actuals is crucial when evaluating schedule changes", citing Shen & Huang. Gans et al. (2015) use two-stage scheduling with agents added or removed "based on updated forecasts at midday". — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
- Shen & Huang (2008), MSOM 10(3):391–410, a 2008 study. SVD reduces the intraday profiles to a few factors, followed by time-series forecasting of the factor scores. Dynamic intraday updating uses penalized least squares, shrinking toward the interday forecast. Computation is fast. — [INFORMS abstract](https://pubsonline.informs.org/doi/10.1287/msom.1070.0179)
- Shen & Huang (2008, AoAS, arXiv 0807.4071): "Such updating can reduce forecasting errors substantially [Weinberg, Brown and Stroud (2007), Shen and Huang (2008)]". The comparisons update at 10:00 and 12:00. A simple benchmark used there is the ratio R = Σ actual so far / Σ forecast so far, applied to scale the rest of the day (labelled "HPA updating" in the paper). — [arXiv 0807.4071](https://arxiv.org/pdf/0807.4071)
- Weinberg, Brown & Stroud (2007), JASA 102:1185–1198: Bayesian model that updates a day's forecast with in-day observations. It needs Gibbs / Metropolis-Hastings sampling, so "long computation times". — [Ibrahim et al. 2016 PDF](https://roubaibrahim.com/CallCenterForecastingSurvey.pdf)
- Taylor (2008): the double-seasonal ES and SARMA advantage is largest at lead times under a day (Table 6: MAPE 8.0 vs 9.7 at 1–2 days for the seasonal mean). That is consistent with recent actuals carrying information. — [Taylor 2008 PDF](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf)
- Practitioner write-up of an intraday reforecast system (Medium, not peer-reviewed): exists; contents not verified. — [Medium](https://medium.com/@abasit963/how-i-built-an-intraday-reforecast-system-for-workforce-management-wfm-2a91587da673)

### Inferences
- Simple numpy formulas the tool could test, with no library needed:
  1. Ratio update: rest-of-day forecast × R, where R = (actual to time t)/(forecast to time t). Shrink it toward 1 with weight w = n_t/(n_t + k), so that early-morning noise does not swing the day; k is tuned in back-test. This is the Shen & Huang "ratio" benchmark idea.
  2. Penalized LS update: choose the day-level multiplier minimising Σ(actual − m·profile)² + ω(m − 1)². The closed form is m = (Σ a·p + ω)/(Σ p² + ω).
  3. Profile smoothing: replace the raw pooled interval shape by a smoothed one, for example a centred 3-interval moving average or a cubic polynomial / penalized spline via `numpy.polyfit`, renormalised to sum to 1.
- The pooled interval shape (summed over the chosen weeks) is already less noisy than averaging day-by-day profiles. It is still unsmoothed across neighbouring intervals, so (3) applies directly.

### Gaps
- Exact percentage error reductions from intraday updating (Shen & Huang 2008 tables; Weinberg et al. 2007) were not extracted. Not found this session.
- No published numbers were found for the accuracy gain of spline-smoothed versus raw averaged intraday profiles. Koole & Li give a qualitative claim only; Bakker et al. 2019 was not read.

## 3. Special days: holidays, Ramadan, Eid, Egyptian holidays, Black/White Friday, billing cycles, campaigns

### Takeaway
Academic evidence supports explicit event coding: regression dummies on log volume, or outlier encoding in an ANN, rather than ignoring anomalous days. Vendors model special days as named events whose effect equals the average of past occurrences of the same event. Ramadan-specific evidence was found only in vendor marketing (intraday curve shifts around iftar and suhoor); no peer-reviewed measurement was found.

### Cited Findings
- Barrow & Kourentzes (2018), EJOR 264(3):967–977. Call arrival data "typically contain a large number of anomalous days, driven by the occurrence of holidays, special events, promotional activities and system failures". Using intraday data from a European entertainment company's call centre, they evaluate established statistical methods and ANNs with several ways of encoding outlying periods. ANNs "are capable of modelling complex outliers using relatively simple outlier modelling approaches." Numeric errors: not extracted. — [IDEAS/RePEc abstract](https://ideas.repec.org/a/eee/ejores/v264y2018i3p967-977.html)
- Koole & Li (2023): the day-level forecast should include "events such as holidays, marketing actions, and IT problems". Forecasts must be explainable ("There is a marketing campaign with an expected impact of 3,500, but the base level is 1,500 lower because of the holidays"). Overdispersion "might well be largely explained by adding more features, such as events". Decomposition needs multiple passes, because outliers can only be found once seasonality is known, and seasonality is best estimated with outliers removed. — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
- Koole & Li (2023): the weather affects volume (in the Netherlands, the first nice day lowers calls), which is only usable short-term. — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
- Studies that model events as covariates, cited in the surveys: Aldor-Noiman et al. (2009), Antipov & Meade (2002, financial call centre, advertising and calendar effects), Soyer & Tarimcilar (2008, Bayesian ad-campaign effects). Mixed models beat fixed-effects there. A Calgary Stampede special-day model beat double-seasonal ARIMA (survey description). — [Ibrahim et al. 2016 PDF](https://roubaibrahim.com/CallCenterForecastingSurvey.pdf); [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
- Calabrio (vendor docs): special events serve to exclude unrepresentative days from the base history, and to forecast future dates of the same type. "The forecast will be an average of the volume for the historical dates that belong to the same special event and the same skill." Future dates must be added manually. — [Calabrio help](https://help.calabrio.com/doc/Content/user-guides/forecasts/special-event.htm)
- Genesys Cloud Automatic Best Method: automated "outlier and calendar effect identification". A product manager describes detection of "random pulses, temporal changes, and level shifts" (community thread, summary). — [Genesys FAQ](https://help.mypurecloud.com/faqs/what-method-should-i-choose-when-i-create-a-short-term-forecast/); [Genesys community](https://community.genesys.com/discussion/increase-forecasting-trending)
- Verint's proprietary Strategic Forecasting algorithm uses "past and future special events". Prophet, also offered, includes "holiday effects". — [Verint help](https://wfo.mt5.verintcloudservices.com/OnlineHelp/en_US/wfm/wfm_ForeSch_create_long_term_forecast.htm)
- Assembled: seasonal models take a holiday list, and manual adjustments cover events "the model can't know about". — [Assembled support](https://support.assembled.com/hc/en-us/articles/50027454492813-Early-access-Forecast-management-improvements)
- Peopleware: keep "a note of exceptions that you know will recur in the future, such as billing runs, advertising campaigns, or public holidays" (search excerpt). — [Peopleware](https://www.peopleware.com/what-is-workforce-management/forecasting)
- Ramadan (vendor and marketing sources only). QuNeva: "Ramadan intraday shaping shifts the forecasted call-volume curve around iftar and suhoor instead of a flat daily shape, keeping the same daily total"; "Ramadan overlays" (search excerpt). Extensya (Gulf BPO) says it forecasts Ramadan spikes with WFM (search excerpt). — [QuNeva about](https://quneva.com/about); [QuNeva features](https://quneva.com/features); [Extensya](https://www.extensya.com/optimize-call-center-during-ramadan/)

### Inferences
- For Egypt and the Gulf, Ramadan moves about 11 days earlier each Gregorian year. Week-of-year factors (the existing months-ahead outlook) and "same week last year" will therefore misplace it. A Hijri-calendar day-type (Ramadan weekday shares, a Ramadan interval shape, Eid day factors) is the logical fix. It is analogous to Calabrio's "average of past occurrences of the same event", applied to shares and shapes, not only totals. This is an inference; no measured evidence was found.
- The tool's "leave unusual weeks out" already matches the exclusion half of the Calabrio and Koole practice. The missing half is reusing those excluded days as a library for future dates of the same event type.
- An event factor as log-ratio (actual / baseline forecast) averaged over past occurrences is a numpy-only implementation of Koole & Li's "regression on logs with dummies".

### Gaps
- No peer-reviewed measurement found of Ramadan, Eid, Egyptian public holiday, White Friday or billing-cycle effects on contact volume or intraday shape. Not found.
- No accuracy figures found comparing event-factor approaches against no event handling for call centres. Barrow & Kourentzes' numbers were not extracted.

## 4. Forecast accuracy metrics and what "good" looks like

### Takeaway
Practitioners mostly quote interval-level MAPE with targets of ≤5% (centres with 100+ agents) or ≤10% (smaller centres). Koole & Li recommend WAPE and point out a hard Poisson floor: the minimal achievable APE per interval ≈ √(2/(πλ)). At 100 contacts per interval that floor is already about 8%, so a 5% interval target is impossible below about 255 contacts per interval. Research results at half-hour level in a large bank were about 8–12% MAPE (Taylor 2008).

### Cited Findings
- Peopleware's WFM evangelist, via Call Centre Helper (2023, modified 2025): use MAPE at 15-minute intervals, averaged across the day. "If you've got a centre with at least 100 agents in, you should be aiming for within 5%… 10% is a reasonable target for a smaller centre." Daily or weekly totals hide "compensating errors". Snapshot the forecast at schedule-creation time ("Forecast Versions" in injixo). — [Call Centre Helper](https://www.callcentrehelper.com/methods-to-calculate-forecast-accuracy-230366.htm)
- Verint blog: "Industry-standard forecast accuracy benchmark is plus or minus 5%"; "measure forecast accuracy weekly by interval, not just by day" (search excerpt). — [Verint blog](https://www.verint.com/blog/call-center-forecasting-methods-techniques/)
- Decagon glossary: "Well-run WFM operations typically achieve 90-95% accuracy at the daily level" (search excerpt; vendor glossary, unsourced). — [Decagon](https://decagon.ai/glossary/what-is-forecast-accuracy)
- Koole & Li (2023): "The weighted absolute percentage error (WAPE) is a good candidate because it is less prone to outliers in small volumes than the mean absolute percentage error and the WAPE is linear in the intraday management costs (Ding and Koole 2022)." The minimal APE under Poisson arrivals is E|N_λ − λ|/λ ≈ √(2/(λπ)), and the volume-weighted average of these gives the minimal WAPE. "Managers sometimes require a WAPE that is lower than this minimal WAPE, which is impossible." — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
- Koole & Li (2023): forecast offered volume net of retrials. "In practice, taking the average between the offered and handled numbers of calls often works well, corresponding to 50% retrials." — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
- Research metrics in use: MAE, RMSE and MAPE by lead-time bucket (Taylor 2008); RMSE plus 95% PI coverage (Ibrahim et al. 2016); sMAPE, MASE and OWA in M4. — [Taylor 2008](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf); [Ibrahim et al. 2016](https://roubaibrahim.com/CallCenterForecastingSurvey.pdf); [M4](https://www.sciencedirect.com/science/article/pii/S0169207019301128)
- Measured levels: half-hourly MAPE of 8.0–12.8% for the UK bank's main series across methods and horizons. Above 8% beyond a day ahead. — [Taylor 2008](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf)
- MASE (FPP3): error scaled by the in-sample MAE of the seasonal naive forecast; a value below 1 beats seasonal naive. Standard definition, not re-fetched this session. — [FPP3 §5.8](https://otexts.com/fpp3/accuracy.html)

### Inferences
- Worked Poisson floor, √(2/π)/√λ ≈ 0.798/√λ, my own arithmetic from the Koole & Li formula: λ = 25 per interval gives about 16%; λ = 100 about 8.0%; λ = 400 about 4.0%. The volume needed for a 5% floor is about 255 per interval. Team Scheduler should show this floor next to measured interval WAPE so that targets are realistic. With 15-minute data the floor is higher than with 60-minute data.
- Suggested scoring set: WAPE at week, day and interval level; signed bias, i.e. Σ(F − A)/ΣA per level; MASE against seasonal naive ("same interval last week"); and the Poisson-floor ratio, WAPE / minimal WAPE. A tracking signal (cumulative error / MAD) is standard but was not sourced this session.
- The 5%/10% interval-MAPE "targets" conflict with Taylor's measured ~8–10% at half-hour level for a large centre. Treat the practitioner figures as aspirational rules of thumb and pin targets to the Poisson floor instead.

### Gaps
- ICMI or SWPP published benchmark documents with accuracy standards: not found. The ±5% figures trace to vendor and practitioner articles only.
- Tracking-signal thresholds for contact-centre forecasts: not found.

## 5. Handle-time (AHT) forecasting

### Takeaway
Evidence is thin. Koole & Li say AHT should be forecast with the same methods as volume. They note that handling times "fluctuate during a day", for example agents speed up when busy, and that learning curves lower AHT over tenure. No study was found that measures interval-level versus single-value AHT forecast accuracy.

### Cited Findings
- Koole & Li (2023): "Note that handling times also show fluctuations during a day. Aktekin (2014) and Tan and Netessine (2014) observe that the time of the day affects agent handling times. For example, they may speed up their service when the call center is busy." — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
- Koole & Li (2023): "the AHT needs to be forecasted as well". Gans et al. (2010) and Ibrahim et al. (2016a) show agent heterogeneity and learning; Ding et al. (2020) fit exponential-in-time curves to individual agents' AHT. COVID-era work from home lengthened handling times, so adaptive models are needed. — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
- Peopleware (via Call Centre Helper): AHT is "just as important when working out your workload, just as important as volume". — [Call Centre Helper](https://www.callcentrehelper.com/methods-to-calculate-forecast-accuracy-230366.htm)
- Genesys ABM: "For volume and AHT, this method uses all historical data". AHT is forecast with the same engine. — [Genesys FAQ](https://help.mypurecloud.com/faqs/what-method-should-i-choose-when-i-create-a-short-term-forecast/)

### Inferences
- A low-risk numpy improvement: a volume-weighted AHT profile by weekday × interval (pooled like the volume shape and smoothed), scaled to the weekly AHT level. Score it by workload error (volume × AHT) WAPE per interval, not AHT error alone.

### Gaps
- No measured accuracy comparison found of interval-level versus daily or weekly single-value AHT. Not found.

## 6. What leading WFM tools offer in forecasting (from their docs)

### Takeaway
Vendors converge on automatic best-method selection by back-test over a menu of statistical models (ARIMA, decomposition, weighted moving averages, Prophet). Most add equal-weight ensembles, outlier and calendar-effect detection, named special events, holiday lists, manual what-if adjustments and forecast snapshots. None publishes measured accuracy figures in the docs fetched.

### Cited Findings
- **Genesys Cloud WFM**, four short-term methods:
  - Automatic Best Method: automated history cleanup; "outlier and calendar effect identification"; seasonality and trend detection; "best-of-best modeling to select from 20+ methodologies including ARIMA, WM, Decomp"; and "if a custom model based on multiple methodologies that are equally weighted produces a better result than a single model, the forecast is classified as ensemble". Forecasts run 1 to 6 weeks. It works with as little as one week of history but uses up to 90 days for daily arrival patterns and "a full season or multiple seasons" for seasonality.
  - Weighted Historical Index: user-weighted weeks averaged by day.
  - Weighted Historical Index with Source Data Import.
  - Import Forecast.
  - Source: [Genesys Cloud FAQ](https://help.mypurecloud.com/faqs/what-method-should-i-choose-when-i-create-a-short-term-forecast/)
- **Verint WFM, Long Term Forecast** (up to 36 months; needs ≥12 months of history):
  - Algorithms: Prophet ("additive model where non-linear trends are fit with yearly, weekly, and daily seasonality, plus holiday effects") and Verint's proprietary "Strategic Forecasting" ("advanced regression logic… daily level… past trends, seasonality, and past and future special events").
  - Automatic selection picks the algorithm "based on how closely the forecast it generates matches the past performance of your queue". Automatic mode needs 12 months plus the forecast length of history.
  - A weighting value blends the long-term forecast into the tactical forecast. Requires the "Da Vinci Forecasting Enterprise" licence.
  - Source: [Verint help](https://wfo.mt5.verintcloudservices.com/OnlineHelp/en_US/wfm/wfm_ForeSch_create_long_term_forecast.htm)
- **Calabrio**: special events, with the forecast equal to the average of the same event's past dates per skill. Events are also used to exclude dates from the base. — [Calabrio help](https://help.calabrio.com/doc/Content/user-guides/forecasts/special-event.htm)
- **Assembled**:
  - Compare candidate models on past performance per channel or queue; models refresh nightly.
  - Selection strategies aimed at avoiding under- or over-staffing.
  - Holiday lists for seasonal models; manual adjustments and total-volume overrides for known events.
  - Source (summary-level): [Assembled support](https://support.assembled.com/hc/en-us/articles/50027454492813-Early-access-Forecast-management-improvements)
- **NICE CXone WFM**: a white paper describes "True to Interval" forecasting, data cleaning, model selection and what-if scenarios. Algorithm names were not given in the summary fetched. — [NICE resource](https://www.nice.com/resources/the-secret-sauce-to-get-the-most-out-of-cxone-workforce-management-forecasting)
- **Peopleware (formerly injixo)**: mentions moving averages and neural networks; keeps notes of recurring exceptions (billing runs, campaigns, holidays); forecast snapshots ("Forecast Versions"). — [Peopleware](https://www.peopleware.com/what-is-workforce-management/forecasting); [Call Centre Helper](https://www.callcentrehelper.com/methods-to-calculate-forecast-accuracy-230366.htm)
- **Zendesk WFM** (search excerpt): admins select a forecasting algorithm, adjust volume for upcoming events (worked example "96 * 0.1 = 9.6 tickets") and exclude outliers. — [Zendesk](https://support.zendesk.com/hc/en-us/articles/6443407875354-Setting-up-WFM-forecasting)

### Inferences
- Team Scheduler already has the core vendor pattern: a menu of methods with back-test selection per program, plus exclusion of unusual weeks. The documented gaps relative to vendors are:
  - an equal-weight ensemble option (Genesys);
  - a named special-event library reused for future dates (Calabrio, Verint);
  - a holiday calendar (Assembled; Prophet in Verint);
  - forecast snapshots to measure accuracy honestly against what was scheduled (Peopleware).

### Gaps
- Vendor-published accuracy numbers (for example "X% improvement from ABM") were not found in the fetched docs.
- NICE and Peopleware algorithm specifics were not found in primary docs this session.

## 7. Strongest-evidence candidate improvements (plain numpy) and how to score them

### Takeaway
Five candidates, ranked by evidence strength for 10–60 weeks of interval data. Scoring should use rolling-origin back-tests: weekly origins, horizons from 1 day to 6 weeks, and WAPE and bias at week, day and interval level. Each candidate should be compared to the current default (Theil-Sen) and to seasonal naive, alongside the Poisson floor.

### Cited Findings
1. **Smoothed intraday shape** (spline, polynomial or moving average across neighbouring intervals). Koole & Li report "much better results" than averaged profiles, citing Soyer & Tarimcilar 2008, Channouf & L'Ecuyer 2012 and Bakker et al. 2019. — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
2. **Intraday reforecast of the rest of the day** (ratio or penalized-LS update). Academic evidence says it "can reduce forecasting errors substantially". It is rarely used in practice. — [arXiv 0807.4071](https://arxiv.org/pdf/0807.4071); [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008)
3. **Combination of the existing weekly methods** instead of picking one. Supporting evidence: M4, where 12 of the top 17 were combinations; Taylor's suggestion; Genesys' equal-weighted ensemble. — [M4](https://www.sciencedirect.com/science/article/pii/S0169207019301128); [Wikipedia M4 summary](https://en.wikipedia.org/wiki/Makridakis_Competitions); [Taylor 2008](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf); [Genesys](https://help.mypurecloud.com/faqs/what-method-should-i-choose-when-i-create-a-short-term-forecast/)
4. **Longer seasonal-mean window as a candidate weekly / day-level method.** Taylor used a 24-week seasonal mean, which won beyond 6 days ahead. Barrow found the window length matters significantly. — [Taylor 2008](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf); [Barrow](https://pure.coventry.ac.uk/ws/portalfiles/portal/13278513/Forecasting_intraday_call_arrivals_using_the_seasonal_moving_average_method.pdf)
5. **Event and day-type factors** (log-ratio event multipliers averaged over past occurrences; Ramadan/Eid day-types on a Hijri calendar). Supporting evidence: Koole & Li's recommendation of regression on logs with event dummies; Barrow & Kourentzes on special days; vendor practice (Calabrio, Verint, Assembled). No Ramadan-specific measurement exists. — [Koole & Li 2023](https://pubsonline.informs.org/doi/10.1287/stsy.2021.0008); [Barrow & Kourentzes 2018](https://ideas.repec.org/a/eee/ejores/v264y2018i3p967-977.html); [Calabrio](https://help.calabrio.com/doc/Content/user-guides/forecasts/special-event.htm)
- Optional short-horizon method: double-seasonal Holt-Winters (Taylor 2003; JORS 54:799–805) for 1–3 days ahead only. It was the best at 1–2 days (MAPE 8.0 vs 9.7) and the worst-but-one beyond 10 days. — [Taylor 2008](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf)
- Validation design precedent: cross-validation with an expanding rolling window (Albrecht et al. 2021). Lead-time buckets of 1–2 days up to 13–14 days (Taylor 2008). One-day, one-week and two-week horizons (Ibrahim et al. 2016). — [Albrecht et al.](https://ideas.repec.org/a/eee/jbrese/v123y2021icp267-278.html); [Taylor 2008](https://users.ox.ac.uk/~mast0315/CallCenterFcstComparison.pdf); [Ibrahim et al. 2016](https://roubaibrahim.com/CallCenterForecastingSurvey.pdf)

### Inferences
Proposed scoring per candidate, for pre-registration:
- **Holdout design**
  - Rolling origin: each origin is a week boundary, with an expanding training window and a minimum of 8 weeks of training data.
  - Score every origin in the last N weeks, with N ≥ 12 where history allows.
  - Exclude weeks flagged unusual from scoring only if they are also excluded in the baseline. Report them separately.
- **Horizons**: weekly totals at h = 1, 2, 4 and 6 weeks ahead (the scheduling lead time); day and interval at the same origins; intraday updates at fixed clock times (for example 10:00 and 12:00 local) over the remainder of the day.
- **Isolating each layer**:
  1. Weekly-total methods: score weekly WAPE and bias.
  2. Day split: give it the actual weekly total and score daily WAPE.
  3. Interval shape: give it the actual daily total and score interval WAPE.
  - This attributes the error to the right layer and makes A/B tests of shape smoothing and weekday shares independent of the weekly method.
- **Metrics**: WAPE (primary, per Koole & Li); signed bias %; MASE against seasonal naive; and the Poisson-floor ratio WAPE/WAPE_min, where WAPE_min = Σλ·√(2/(πλ))/Σλ over the scored intervals.
- **Decision rule**: adopt a candidate only if its median over programs of the WAPE difference against the current default is negative at the pre-registered horizon, for example h = 2 weeks for weekly methods. A paired test across origins (for example a sign test) should be stated in advance. This is a suggested rule, not sourced.
- **Data length**: with 10 weeks of history, only about 2 scored origins exist at h = 2 after 8 training weeks. Combination (3) and smoothing (1) carry the lowest overfitting risk there. Holt-Winters and event factors need more history: Ramadan factors need at least one past Ramadan in the history.

### Gaps
- No call-centre study quantifies the gain of combining weekly-level methods. The M4 evidence is from general series.
- No source quantifies the minimum history needed per method for call-centre data. Verint requires ≥12 months for its long-term algorithms, and Genesys says seasonality detection needs "a full season or multiple seasons".
