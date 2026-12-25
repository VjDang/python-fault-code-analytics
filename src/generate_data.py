"""Generate a realistic SYNTHETIC heavy-duty diesel fleet fault-code dataset.

No real fleet, warranty, or employer data is used. Patterns are planted so the
analysis has something true to find:
1. Injector quantity drift (P0263/P0266/P0269) rises in the 2023 build cohort
   after ~120k miles -> a durability / supplier-lot story.
2. NOx sensor drift (P2201) spikes in winter months -> environmental, not a
   part-quality escape.
3. Rail pressure deviation (P0087) co-occurs with injector drift -> cascade,
   not an independent failure mode.
4. DPF soot load (P2463) correlates with idle-heavy duty cycle.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)

N_VEHICLES = 4000
START = pd.Timestamp("2024-01-01")
END = pd.Timestamp("2026-12-01")

cohorts = rng.choice([2021, 2022, 2023, 2024], N_VEHICLES, p=[.2, .3, .3, .2])
duty = rng.choice(["long_haul", "regional", "vocational_idle_heavy"], N_VEHICLES, p=[.45, .35, .20])
vehicles = pd.DataFrame({
    "vehicle_id": [f"V{i:05d}" for i in range(N_VEHICLES)],
    "build_year": cohorts,
    "engine": rng.choice(["13L", "15L"], N_VEHICLES, p=[.6, .4]),
    "duty_cycle": duty,
    "region": rng.choice(["midwest", "south", "northeast", "west"], N_VEHICLES),
    "in_service_date": START - pd.to_timedelta(rng.integers(0, 900, N_VEHICLES), unit="D"),
})

# Base monthly hazard per vehicle for each fault (probability of an event in a month)
FAULTS = {
    # dtc: (system, base_monthly_rate, warranty_cost_usd)
    "P0263": ("fuel_injection", 0.004, 1850),   # cyl 1 contribution/balance
    "P0266": ("fuel_injection", 0.004, 1850),
    "P0269": ("fuel_injection", 0.003, 1850),
    "P0087": ("fuel_injection", 0.003, 950),    # rail pressure too low
    "P2201": ("aftertreatment", 0.006, 720),    # NOx sensor range/performance
    "P2463": ("aftertreatment", 0.005, 640),    # DPF soot accumulation
    "P20EE": ("aftertreatment", 0.004, 880),    # SCR NOx efficiency
    "P0401": ("egr", 0.003, 540),               # EGR flow insufficient
    "P0101": ("air", 0.002, 310),               # MAF range/performance
    "U0100": ("electrical", 0.0015, 420),       # lost comm ECM
}

rows = []
months = pd.date_range(START, END, freq="MS")
for _, v in vehicles.iterrows():
    miles_per_month = {"long_haul": 9500, "regional": 5500, "vocational_idle_heavy": 3200}[v.duty_cycle]
    age_months_at_start = (START - v.in_service_date).days / 30.44
    odometer = age_months_at_start * miles_per_month * rng.uniform(0.85, 1.15)
    injector_drifted = False
    for m in months:
        odometer += miles_per_month * rng.uniform(0.85, 1.15)
        for dtc, (system, base, cost) in FAULTS.items():
            rate = base
            # Planted pattern 1: 2023 cohort injector drift after 120k miles
            if dtc in ("P0263", "P0266", "P0269") and v.build_year == 2023 and odometer > 120_000:
                rate *= 4.5
            # Planted pattern 2: NOx sensor winter spike
            if dtc == "P2201" and m.month in (12, 1, 2):
                rate *= 2.6
            # Planted pattern 3: rail pressure cascade after injector drift
            if dtc == "P0087" and injector_drifted:
                rate *= 5.0
            # Planted pattern 4: DPF + idle-heavy duty
            if dtc == "P2463" and v.duty_cycle == "vocational_idle_heavy":
                rate *= 3.2
            if dtc == "P20EE" and odometer > 200_000:
                rate *= 2.0
            if rng.random() < rate:
                if dtc in ("P0263", "P0266", "P0269"):
                    injector_drifted = True
                rows.append({
                    "vehicle_id": v.vehicle_id,
                    "event_date": m + pd.Timedelta(days=int(rng.integers(0, 28))),
                    "dtc": dtc,
                    "system": system,
                    "build_year": v.build_year,
                    "engine": v.engine,
                    "duty_cycle": v.duty_cycle,
                    "region": v.region,
                    "odometer_miles": int(odometer),
                    "warranty_cost_usd": int(cost * rng.uniform(0.8, 1.35)),
                    "derate": bool(rng.random() < (0.55 if system == "aftertreatment" else 0.25)),
                })

events = pd.DataFrame(rows).sort_values("event_date")
vehicles.to_csv("data/vehicles.csv", index=False)
events.to_csv("data/fault_events.csv", index=False)
print(f"vehicles={len(vehicles)} events={len(events)}")
print(events.dtc.value_counts().to_string())
