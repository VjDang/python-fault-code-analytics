# Heavy-Duty Diesel Fault-Code Analytics (Python)

Warranty/fleet fault-code analysis the way an OBD & diagnostics engineer actually
needs it: not just "which DTC is most frequent," but **which faults cost money,
which derate trucks, which are cohort-specific durability escapes, which are
seasonal/environmental, and which are secondary cascades** that disappear when
you fix the root fault.

> **Data note:** fully synthetic dataset (4,000 vehicles, 2024–2026) generated
> by `src/generate_data.py` with planted patterns. No real fleet or employer
> data. The point is the method, which transfers directly to real warranty data.

## What it does
1. **Pareto by warranty cost** (not count) with cumulative share + derate rate per DTC
2. **Monthly rate per 1,000 vehicles** with rolling z-score anomaly detection per DTC
3. **Cohort × mileage-band analysis** to separate a build-cohort durability escape from fleet-wide wear-out
4. **Seasonality test** (winter vs summer) before blaming a sensor part design
5. **Co-occurrence / cascade analysis**: does rail-pressure fault follow injector drift on the same vehicle?
6. **Duty-cycle segmentation** for DPF soot faults
7. **Derate-weighted prioritization** by system — uptime impact, not just claim count

## Findings on the synthetic data
- Top 3 injector-drift DTCs = **61% of warranty spend**
- 2023 build cohort injector drift at 120–180k mi: **361/1,000 vs 85/1,000** other cohorts (4.3×) → cohort-specific, investigate supplier lot / calibration change, not a fleet recall logic
- NOx sensor P2201: **2.6× winter spike** → environmental (cold-start condensation hypothesis) before part redesign
- P0087 rail pressure: **59% occur after injector drift** on the same vehicle → secondary cascade
- DPF P2463: **499/1,000 idle-heavy vs 193/1,000 long-haul** → regen strategy / duty cycle
- Aftertreatment faults derate **55%** of the time vs ~25% fuel injection → prioritize by derate-weighted cost

## Charts
![Injector drift by cohort and mileage](output/injector_cohort_mileage.svg)
![Pareto by warranty cost](output/pareto_cost.svg)
![Monthly fault rates](output/monthly_rates.svg)

## Run it
```bash
pip install pandas numpy matplotlib
python3 src/generate_data.py   # writes data/vehicles.csv, data/fault_events.csv
python3 src/analyze.py         # writes output/ charts, CSVs, findings.md
```

## Stack
Python · pandas · NumPy · Matplotlib

## Author
Vijay Dangwal — Lead Engineer, Fuel Injection OBD/Controls, heavy-duty diesel
diagnostics & emissions. Warranty fault-code analytics background; this project
rebuilds that workflow in open Python tooling.
