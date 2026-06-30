# Smart Water Lab — AI-Augmented Software Engineering

This repository contains four water-resources engineering experiments developed for the
**Software Development** course. Each experiment translates a hydrological or water-management
problem into working Python software — from live API integration and alerting, to
hydrological modeling, mathematical optimization, and DEM-based spatial flood analysis —
using an AI assistant (Claude) as a development partner.

Every experiment is self-contained: it has its own source code, its own `requirements.txt`,
its own `README.md`, a `prompt_log.md` documenting the AI-assisted development, and a
folder with the generated results.

---

## About Me

| | |
|---|---|
| **University** | Xi'an Jiaotong University (XJTU) |
| **Course** | Software Development |
| **Major** | Computer Science & Technology |
| **Name** | Riccardo Kusumasaktya Patriadi |
| **Student ID** | 3125999079 |

---

## The Four Experiments

| # | Title | Objective | Method | Main Result |
|---|-------|-----------|--------|-------------|
| 1 | [Rainfall Alert System](Experiment1_Rainfall_Alert/) | Monitor rainfall in real time and alert on heavy rain | OpenWeatherMap API + threshold logic + Streamlit dashboard (map, 24h forecast, email) | Live multi-city dashboard with Green/Yellow/Red alerts |
| 2 | [SCS-CN Runoff Calculation](Experiment2_SCSCN_Runoff/) | Estimate direct runoff from rainfall | SCS-CN method + boundary conditions + sensitivity/AMC analysis | Validated model (P=50, CN=80 → Q≈13.8 mm), 10/10 tests pass |
| 3 | [Reservoir Optimization](Experiment3_Reservoir_Optimization/) | Schedule 7-day reservoir releases during drought | Multi-objective optimization (`scipy` SLSQP) + Pareto frontier | Optimal schedule yielding **$48,455** revenue, 0 ecological violations |
| 4 | [Flood Inundation Analysis](Experiment4_Flood_Inundation/) | Map flood extent over terrain | DEM spatial analysis — bathtub vs. connectivity routing | Flood extent maps, depth heatmaps, and rising-water animations |

---

## Repository Structure

```
Software Development Final Project/
├── README.md                          ← this file
├── .gitignore
│
├── Experiment1_Rainfall_Alert/
│   ├── weather_monitor.py             Streamlit app (API, alerts, map, forecast, email)
│   ├── alert_log.txt                  Logged alerts
│   ├── screenshots/                   Dashboard screenshots
│   ├── requirements.txt
│   ├── prompt_log.md
│   └── README.md
│
├── Experiment2_SCSCN_Runoff/
│   ├── scscn_runoff.py                Core SCS-CN implementation + validation
│   ├── test_scscn.py                  Boundary-condition test suite
│   ├── sensitivity_analysis.py        CN sensitivity + AMC comparison plots
│   ├── interactive_plot.py            Interactive explorer (extension)
│   ├── method_comparison.py           SCS-CN vs Rational Method (extension)
│   ├── time_area_routing.py           Watershed routing hydrograph (extension)
│   ├── Results/                       Generated figures (PNG)
│   ├── requirements.txt
│   ├── prompt_log.md
│   └── README.md
│
├── Experiment3_Reservoir_Optimization/
│   ├── reservoir_optimize.py          Core optimization (Parts 1–4)
│   ├── algorithm_comparison.py        SLSQP vs L-BFGS-B (extension)
│   ├── water_quality.py               Dissolved-oxygen constraint (extension)
│   ├── uncertainty_analysis.py        Monte Carlo uncertainty (extension)
│   ├── rolling_horizon.py             Receding-horizon control (extension)
│   ├── Results/                       Figures, CSV schedule, text reports
│   ├── requirements.txt
│   ├── prompt_log.md
│   └── README.md
│
└── Experiment4_Flood_Inundation/
    ├── flood_inundation.py            Bathtub + routing flood models
    ├── dem_data.npy                   Input DEM (100×100 elevation grid)
    ├── results_bathtub/               Bathtub-model outputs
    ├── results_routing/               Routing-model outputs
    ├── requirements.txt
    ├── prompt_log.md
    └── README.md
```

---

## How to Run

Each experiment has its own dependencies. The recommended flow is to enter the experiment
folder, install its requirements, and run its scripts. (Using a virtual environment is
optional but recommended.)

### Experiment 1 — Rainfall Alert System
```bash
cd Experiment1_Rainfall_Alert
pip install -r requirements.txt
```
This experiment needs a **free OpenWeatherMap API key**. The code reads it from the
`OWM_API_KEY` environment variable:
```bash
# Windows (PowerShell)
$env:OWM_API_KEY = "your_api_key_here"
# Windows (cmd)
set OWM_API_KEY=your_api_key_here
# Linux / macOS
export OWM_API_KEY="your_api_key_here"
```
Then launch the dashboard:
```bash
streamlit run weather_monitor.py --server.port 8504
```
Open <http://localhost:8504> in your browser. (Email alerts are optional — see the
experiment README for the one-time Gmail App Password setup.)

### Experiment 2 — SCS-CN Runoff
```bash
cd Experiment2_SCSCN_Runoff
pip install -r requirements.txt
python scscn_runoff.py        # core model + physical validation
python test_scscn.py          # boundary-condition tests
python sensitivity_analysis.py  # generates plots into Results/
```

### Experiment 3 — Reservoir Optimization
```bash
cd Experiment3_Reservoir_Optimization
pip install -r requirements.txt
python reservoir_optimize.py  # optimal schedule, Pareto plot, validation report
```

### Experiment 4 — Flood Inundation
```bash
cd Experiment4_Flood_Inundation
pip install -r requirements.txt
python flood_inundation.py    # generates results_bathtub/ and results_routing/
```

See each experiment's `README.md` for the full list of scripts, optional extensions, and
the results they produce.

---

## About the Prompt Logs

Every experiment includes a `prompt_log.md` documenting the AI-assisted development: what
was asked, what was generated, which errors appeared, and how they were corrected. These
logs are a core deliverable of the course, demonstrating effective and transparent use of
AI as an engineering partner.

---

## Course

Software Development — Smart Water Lab Series, Xi'an Jiaotong University.
