# Findings (synthetic data — method demonstration)

- Top 3 DTCs by cost ['P0266', 'P0263', 'P0269'] = 61% of warranty spend.
- Anomaly detector flagged 15 DTC-months at z>2.5 (see anomalies.csv).
- 2023 cohort injector drift at 120-180k mi: 361/1,000 vs 85/1,000 other cohorts (4.3x) -> cohort-specific durability issue, not fleet-wide wear-out.
- P2201 NOx sensor: winter months average 185 events vs 72 in summer (2.6x) -> environmental/seasonal, investigate cold-start condensation before part redesign.
- P0087 rail-pressure events: 59% occur on vehicles that previously had injector drift, while only 45% of the fleet ever had injector drift -> cascade/secondary fault; fixing injector drift should pull P0087 down with it.
- P2463 DPF soot: 499/1,000 idle-heavy vehicles vs 193/1,000 long-haul -> duty-cycle/regen-strategy issue, not hardware alone.
- Derate rate by system: aftertreatment 55%, air 23%, egr 28%, electrical 24%, fuel_injection 25% -> aftertreatment faults hurt uptime most; prioritize by derate-weighted cost, not count.
