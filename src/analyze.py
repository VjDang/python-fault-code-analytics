"""Fault-code analytics: Pareto, rates, cohort/mileage, seasonality,
co-occurrence, and anomaly detection on the synthetic fleet dataset.

Run generate_data.py first. Outputs charts + a findings summary in output/.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update({"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False})

events = pd.read_csv("data/fault_events.csv", parse_dates=["event_date"])
vehicles = pd.read_csv("data/vehicles.csv")
findings = []

# 1) Pareto by count and by warranty cost -------------------------------------
pareto = (events.groupby("dtc")
          .agg(events=("dtc", "size"), cost=("warranty_cost_usd", "sum"),
               derate_rate=("derate", "mean"))
          .sort_values("cost", ascending=False))
pareto["cost_share_pct"] = 100 * pareto.cost / pareto.cost.sum()
pareto["cum_cost_share_pct"] = pareto.cost_share_pct.cumsum()
pareto.to_csv("output/pareto_by_dtc.csv")

fig, ax = plt.subplots(figsize=(8, 4.2))
ax.bar(pareto.index, pareto.cost / 1000, color="#2563eb")
ax.set_ylabel("Warranty cost ($k)")
ax2 = ax.twinx()
ax2.plot(pareto.index, pareto.cum_cost_share_pct, color="#dc2626", marker="o")
ax2.set_ylabel("Cumulative % of cost")
ax.set_title("Pareto: warranty cost by DTC (synthetic data)")
fig.tight_layout(); fig.savefig("output/pareto_cost.png"); fig.savefig("output/pareto_cost.svg"); plt.close(fig)
top3 = pareto.index[:3].tolist()
findings.append(f"Top 3 DTCs by cost {top3} = {pareto.cum_cost_share_pct.iloc[2]:.0f}% of warranty spend.")

# 2) Event rate per 1,000 vehicles per month, with anomaly flags --------------
monthly = (events.set_index("event_date").groupby([pd.Grouper(freq="M"), "dtc"]).size()
           .unstack(fill_value=0))
rate = monthly / len(vehicles) * 1000
rate.to_csv("output/monthly_rate_per_1000.csv")

# Rolling z-score anomaly detection per DTC (trailing 12 months)
anoms = []
for dtc in rate.columns:
    s = rate[dtc]
    mu, sd = s.rolling(12, min_periods=6).mean().shift(1), s.rolling(12, min_periods=6).std().shift(1)
    z = (s - mu) / sd.replace(0, np.nan)
    for date, val in z[z > 2.5].items():
        anoms.append({"dtc": dtc, "month": date.strftime("%Y-%m"), "rate_per_1000": round(s[date], 2), "z": round(val, 1)})
anoms = pd.DataFrame(anoms)
anoms.to_csv("output/anomalies.csv", index=False)
findings.append(f"Anomaly detector flagged {len(anoms)} DTC-months at z>2.5 (see anomalies.csv).")

fig, ax = plt.subplots(figsize=(8, 4.2))
for dtc in ["P2201", "P0263", "P2463"]:
    ax.plot(rate.index, rate[dtc], label=dtc)
ax.legend(); ax.set_ylabel("Events / 1,000 vehicles / month")
ax.set_title("Monthly fault rate: seasonality vs durability rise")
fig.tight_layout(); fig.savefig("output/monthly_rates.png"); fig.savefig("output/monthly_rates.svg"); plt.close(fig)

# 3) Cohort x mileage: injector drift -----------------------------------------
inj = events[events.dtc.isin(["P0263", "P0266", "P0269"])].copy()
inj["mileage_band"] = pd.cut(inj.odometer_miles, [0, 60e3, 120e3, 180e3, 300e3, 1e9],
                             labels=["<60k", "60-120k", "120-180k", "180-300k", ">300k"])
fleet_by_cohort = vehicles.build_year.value_counts()
cohort = (inj.groupby(["build_year", "mileage_band"], observed=True).size().unstack(fill_value=0))
cohort_rate = cohort.div(fleet_by_cohort, axis=0) * 1000  # events per 1,000 vehicles in cohort
cohort_rate.round(1).to_csv("output/injector_cohort_mileage_rate.csv")

fig, ax = plt.subplots(figsize=(8, 4.2))
cohort_rate.T.plot(ax=ax, marker="o")
ax.set_ylabel("Injector-drift events / 1,000 vehicles (cumulative in band)")
ax.set_title("Injector drift by build cohort and mileage band")
fig.tight_layout(); fig.savefig("output/injector_cohort_mileage.png"); fig.savefig("output/injector_cohort_mileage.svg"); plt.close(fig)
r23 = cohort_rate.loc[2023, "120-180k"]; r_other = cohort_rate.drop(index=2023)["120-180k"].mean()
findings.append(f"2023 cohort injector drift at 120-180k mi: {r23:.0f}/1,000 vs {r_other:.0f}/1,000 other cohorts "
                f"({r23/r_other:.1f}x) -> cohort-specific durability issue, not fleet-wide wear-out.")

# 4) Seasonality: NOx sensor ---------------------------------------------------
nox = events[events.dtc == "P2201"].copy()
nox["month"] = nox.event_date.dt.month
season = nox.groupby("month").size()
winter = season.loc[[12, 1, 2]].mean(); summer = season.loc[[6, 7, 8]].mean()
findings.append(f"P2201 NOx sensor: winter months average {winter:.0f} events vs {summer:.0f} in summer "
                f"({winter/summer:.1f}x) -> environmental/seasonal, investigate cold-start condensation before part redesign.")

# 5) Co-occurrence: does P0087 follow injector drift on the same vehicle? -----
first_inj = inj.groupby("vehicle_id").event_date.min()
rail = events[events.dtc == "P0087"].copy()
rail["after_injector"] = [vid in first_inj and d > first_inj[vid]
                          for vid, d in zip(rail.vehicle_id, rail.event_date)]
share = rail.after_injector.mean() * 100
veh_with_inj = inj.vehicle_id.nunique() / len(vehicles) * 100
findings.append(f"P0087 rail-pressure events: {share:.0f}% occur on vehicles that previously had injector drift, "
                f"while only {veh_with_inj:.0f}% of the fleet ever had injector drift -> cascade/secondary fault; "
                "fixing injector drift should pull P0087 down with it.")

# 6) Duty cycle: DPF ------------------------------------------------------------
dpf = events[events.dtc == "P2463"]
by_duty = dpf.duty_cycle.value_counts() / vehicles.duty_cycle.value_counts() * 1000
findings.append(f"P2463 DPF soot: {by_duty['vocational_idle_heavy']:.0f}/1,000 idle-heavy vehicles vs "
                f"{by_duty['long_haul']:.0f}/1,000 long-haul -> duty-cycle/regen-strategy issue, not hardware alone.")

# 7) Derate impact ---------------------------------------------------------------
der = events.groupby("system").derate.mean() * 100
findings.append("Derate rate by system: " + ", ".join(f"{k} {v:.0f}%" for k, v in der.items()) +
                " -> aftertreatment faults hurt uptime most; prioritize by derate-weighted cost, not count.")

summary = "# Findings (synthetic data — method demonstration)\n\n" + "\n".join(f"- {f}" for f in findings) + "\n"
open("output/findings.md", "w").write(summary)
print(summary)
