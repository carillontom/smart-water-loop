# SMART-WATER LOOP – simulation code

**Semi expo – Group 15** · SEMI Tech Zoomers Challenge, “AI × Semiconductor – Sustainable Smart Factory”

SMART-WATER LOOP is a recipe-aware, sensor-verified system that diverts wet-clean rinse water at the tool drain, second by second: it recovers only water that is proven clean enough for its destination (cooling-tower make-up in Phase 1) and sends uncertain water to treatment.

This repository contains the **digital twin and analysis code** behind the numbers in our report and slides.

> **Important:** every result here comes from **synthetic data**. The rinse curves are generated from a physical model with parameters anchored on public sources; nothing is measured in a real fab. The code proves the *method and the logic*, not real-fab performance. The next step is a physical prototype and shadow mode with real sensor and recipe data.

---

## What the code does

| Step | Script | Output |
|---|---|---|
| 1. Simulate rinses, train the AI, evaluate all control strategies and 7 scenarios | `src/sim.py` | `results/results.json` |
| 2. Extra experiments: shorter safety margins, stage inference without tool data, litres per recipe | `src/experiments.py` | `results/sweep_margins.json`, `sweep_gate.json`, `per_recipe.json` |
| 3. Payback, net energy balance, opportunity score | `src/economics.py` | `results/payback.json`, `energy.json`, `opportunity.json` |
| 4. Figures for the report, mentor follow-up and slides | `src/figures_report.py`, `figures_mentor.py`, `figures_slides.py` | `figures/*.png` |

### Rinse model (`src/sim.py`)

A batch quick-dump rinse (25 wafers): initial overflow → 2–3 quick dumps with refill → final overflow.

```
V·dC/dt = Q(t)·(C_UPW − C) + R(t),   R(t) = a·C0·V/τ2 · e^(−t/τ2)     (fast decay + slow tail)
after each dump:  C ← C_UPW + f·(C − C_UPW)                          (film left on wafers/walls)
at the sensor:    C_drain(t) = C_tank(t − T_d)                         (transport delay)
```

Plus a short spike when overflow restarts, a CO₂ floor (0.1–1 µS/cm), a 2 s sensor lag and a 3 s valve delay. Recipes: SC1, HF, SC2, and post-solvent (IPA) rinses, which have low conductivity but organics.

### Control strategies compared

| Strategy | Description |
|---|---|
| `Timer` | Fixed time after the rinse starts (99th-percentile safe point + 20 s) |
| `EC only` | Recover whenever drain conductivity is below the limit |
| `Rules (no AI)` | Engineering rules with tool data: rinse-stage flag, hysteresis (enter < 0.8 × limit), 10 s stable time while flowing, 15 s block after flow restarts, solvent/data-loss rules, sensor-health checks, quick-dump qualification from the tool's tank EC, tank verification |
| `Proposed` | Same rules **AND** a gradient-boosting forecast (stays below the limit for the next 13 s, p > 0.95) |
| `… (inferred stage)` | Same as above without rinse-stage data from the tool (minimal data) |

Destination limits (start values from PUB Singapore 2022, to be calibrated per site): < 10 µS/cm high quality, 10–800 µS/cm cooling-tower make-up, > 800 µS/cm treatment.

### Scenarios

Normal (800 rinses), 10% sensor faults (800), sensor drift reading low, sensor stuck low, stale tool data, lost MES/EAP link, chemistry 5× above design (200 each). 10% of rinses are post-solvent.

---

## Key results (synthetic data)

| Metric, normal operation | Timer | EC only | Rules (no AI) | AI + rules | Minimal data |
|---|---|---|---|---|---|
| Recovered water, % of drained | 54.0 | 50.2 | 51.9 | 51.9 | 20.0 |
| of which < 10 µS/cm | 0.1 | 20.7 | 15.4 | 15.4 | 12.8 |
| Rinses with unsafe recovery, % | 0.1 | 94.5 | 0 | 0 | 0 |
| Worst case over 7 scenarios, % | 36.5 | 100 | 0 | 0 | 0 |

- About **46 of 89 L** recovered per batch (1.85 L/wafer).
- **Zero unsafe recoveries observed in 2,600 simulated rinses**, with or without the AI.
- **Honest finding:** on these smooth simulated curves the AI forecast adds nothing to well-designed rules; tool data (rinse-stage flag) is what raises recovery from 20% to 52%. The AI's measurable value is in learning shorter safe margins (`experiments.py margins`: 10 s/15 s → 1 s/5 s stays safe, high-quality detection 24 s → 6 s) and in catching hazards that under-specified rules miss.
- Net energy: **+1.14 kWh per m³ recovered** (range 0.49–4.26); about 74 MWh and 50 tCO₂e per year for 40 tanks at 96 batches/day.
- Payback, 40 tanks at 31,000 VND/m³: 12.9 years (96 batches/day), 6.3 years (144); best cluster (16 HF tanks, 144/day) about 5.9 years.

---

## Assumptions and where they come from

| Parameter | Value in the model | Basis | Confidence |
|---|---|---|---|
| Rinse sequence | Initial overflow > 30 L/min, dumps 2–5 s, refill ~45 s, final overflow 5–10 L/min | MicroTech Systems QDR guide (2018) | Fair |
| Wafers per batch | 25 | MicroTech Systems | Good |
| Rinse tank volume | 22.5 L | Derived (45 s × 30 L/min) | Low |
| Start conductivity | 300–20,000 µS/cm by chemistry | Mentor; TI wastewater 909–8,000 µS/cm (2018) | Fair |
| End-of-rinse floor | 0.1–1 µS/cm | UPW 0.055 µS/cm, ≈1 with CO₂ (Thermo Fisher) | Good |
| Transport delay | 3–12 s | Mentor guidance; not measured | Low |
| Slow tail | 0.2–1% of C0, τ 60–180 s | Chiang et al. (2017), qualitative | Medium |
| Sensor lag | 2 s | E+H CLS21E datasheet (t95 ≤ 2 s) | Good |
| Valve delay | 3 s | Assumption | Low |
| Batches per day per tank | 48 / 96 / 144 | No public data | Low – most important |
| Energy factors | Supply 0.40, wastewater 0.35/1.0/4.12 kWh/m³; grid 0.681 tCO₂e/MWh | Eawag (2011); Semiconductor Digest (2022); Viet Nam News (2025) | Low–Good |
| Prices | 1 USD ≈ 26,000 VND; water 31,000 VND/m³; electricity 2,204 VND/kWh | Instrumart list prices; VnExpress (2023); EVN (2025) | Medium |

### Known limitations

- Training and test data come from the same generator, so the AI only proves it learns the patterns we put in.
- The decision rules were tuned on this simulator until no unsafe recovery remained; the zero is partly by design.
- The seven fault scenarios were chosen by the team; real faults may differ.
- Results are single runs with fixed random seeds; no confidence intervals yet.

---

## How to run

Requires Python 3.10+ (tested with Python 3.13).

```bash
pip install -r requirements.txt
python src/sim.py            # ~1–2 min
python src/experiments.py    # a few minutes
python src/economics.py
python src/figures_report.py
python src/figures_mentor.py
python src/figures_slides.py
```

Random seeds are fixed (`sim.py`: 7; experiments: 11 and 5), so the outputs reproduce the numbers in the report. (Gradient boosting runs multi-threaded, so a few AI results can differ in the third or fourth decimal place between machines; all figures quoted to one decimal are unchanged.) Pre-computed results and figures are included in `results/` and `figures/`.

## Repository layout

```
src/        simulation, experiments, economics, figures
results/    JSON outputs used in the report
figures/    PNG figures used in the report and slides
```

## Team

Semi expo – Group 15. Mentor feedback from Pod 4 (November 2026) shaped the rinse model, the incremental AI test, the energy balance and the opportunity score.
