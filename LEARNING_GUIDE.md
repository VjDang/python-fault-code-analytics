# Learning Guide — own this project in interviews

You must be able to explain every line. Work through in order; ~45 min each.

## Session 1 — pandas basics on real questions
- Load `data/fault_events.csv`; answer with code: top DTC by count vs by cost (why differ?), derate rate by system, events by build year.
- Concepts: DataFrame, groupby-agg, sort_values, boolean filtering, value_counts.
- Interview line: "I normalize by fleet size — events per 1,000 vehicles — because raw counts lie when cohorts differ in size."

## Session 2 — rates, time series, anomaly detection
- Rebuild monthly rate per 1,000; plot P2201 vs P0263; explain seasonality vs durability rise visually.
- Rolling mean/std, z-score, why shift(1) (no look-ahead), why z>2.5 threshold, false positives in winter.
- Interview line: "Anomaly detection on warranty data needs seasonal awareness or every January looks like a quality escape."

## Session 3 — cohort × mileage (the money analysis)
- Rebuild injector cohort/mileage table; explain exposure bias (older cohorts have more high-mileage vehicles), why rate-per-1,000-in-cohort still isn't perfect, what a proper survival/Weibull analysis would add.
- Interview line: "Separating cohort escape from wear-out decides containment vs redesign — that is a multi-million-dollar distinction."

## Session 4 — cascade / co-occurrence
- Rebuild P0087-after-injector logic; discuss correlation vs causation, what freeze-frame / time-between-faults data would strengthen it.
- Extension exercise: median days between injector drift and subsequent P0087.

## Session 5 — extend it (pick 2, these become YOUR additions)
1. Weibull survival fit for injector drift by cohort (scipy).
2. SQL version of the Pareto query (sqlite) — interviews ask SQL.
3. Streamlit dashboard: DTC picker, cohort filter, rate chart.
4. Cost forecast: project next-12-month warranty spend if 2023 cohort trend continues.
5. Repeat-fault analysis: same vehicle, same DTC within 90 days = ineffective repair rate.

## Honesty rules
- Always say synthetic data, planted patterns, method demonstration.
- Never claim employer data or production deployment.
- Your real claim: warranty fault-code analytics experience + this Python rebuild + UT Austin AI cert.
