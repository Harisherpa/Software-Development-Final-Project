# Experiment 1 — Rainfall Forecasting & Alert System

## Overview

A real-time rainfall monitoring system for urban flood awareness. It integrates the
**OpenWeatherMap API**, applies **threshold-based alert logic**, and presents everything
through an interactive **Streamlit** web dashboard with a map, a 24-hour forecast, and
optional email notifications.

The problem: short-term rainfall (0–6 hours ahead) is critical for urban flood management,
but raw weather data is not actionable. This system turns live rainfall readings into clear
Green / Yellow / Red alerts across multiple cities.

## Method — Alert Logic

Rainfall intensity is classified using the standard meteorological warning thresholds:

| Level | Rainfall (mm/h) | Meaning |
|-------|-----------------|---------|
| 🟢 Green (Normal) | < 10 | No action needed |
| 🟡 Yellow (Moderate) | 10 – 20 | Warning |
| 🔴 Red (Heavy) | ≥ 20 | Alert |

Current rainfall comes from the OpenWeatherMap `/weather` endpoint; the 24-hour forecast
comes from the `/forecast` endpoint (8 slots × 3 h), with 3-hour totals converted to mm/h.

## Features Implemented

- **Live API integration** — current weather + 24h forecast for multiple cities, with
  robust handling of invalid keys, missing cities, and network/timeout errors.
- **Threshold alerting** — Green/Yellow/Red classification with color coding.
- **Alert logging** — every reading is appended to `alert_log.txt` with a timestamp.
- **Interactive map** — Folium map with circle markers scaled and colored by alert level.
- **24-hour forecast** — Plotly line chart and a comparison table across cities.
- **Email notifications (optional)** — Gmail SMTP welcome + alert emails on rainfall > 0.

## Results

Screenshots of the running dashboard are in [screenshots/](screenshots/):

| File | Shows |
|------|-------|
| [screenshots/webpagescreen.png](screenshots/webpagescreen.png) | Full dashboard: map + per-city alert cards |
| [screenshots/citiescomparison.png](screenshots/citiescomparison.png) | Comparison table (rainfall / temp / humidity / alert level) |
| [screenshots/rainfallpredictionplot.png](screenshots/rainfallpredictionplot.png) | 24-hour rainfall forecast line chart |
| [screenshots/rainfallpredictiontable.png](screenshots/rainfallpredictiontable.png) | 24-hour forecast table |

[alert_log.txt](alert_log.txt) holds the timestamped log of recorded alerts.

## How to Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Set your OpenWeatherMap API key
Get a free key at <https://openweathermap.org/api>. The code reads it from the
`OWM_API_KEY` environment variable (never hard-code it):
```bash
# Windows (PowerShell)
$env:OWM_API_KEY = "your_api_key_here"
# Windows (cmd)
set OWM_API_KEY=your_api_key_here
# Linux / macOS
export OWM_API_KEY="your_api_key_here"
```

### 3. Launch the dashboard
```bash
streamlit run weather_monitor.py --server.port 8504
```
Open <http://localhost:8504> in your browser.

### 4. (Optional) Enable email alerts
Email alerts are sent from a Gmail account configured in `weather_monitor.py`:
```python
SENDER_EMAIL = "your_gmail@gmail.com"
SENDER_APP_PASSWORD = "xxxx xxxx xxxx xxxx"   # Gmail App Password, NOT your login password
```
The App Password is generated at **myaccount.google.com → Security → 2-Step Verification →
App passwords** (16 characters). When a user subscribes in the sidebar they get a welcome
email; whenever a monitored city reports rainfall > 0 mm/h, an alert email is sent.

> **Security note:** never commit real credentials. The API key is read from an environment
> variable, and the email fields ship as placeholders — keep them that way in the repository.

## File Structure

```
Experiment1_Rainfall_Alert/
├── weather_monitor.py    Main Streamlit app (API, alerts, map, forecast, email)
├── alert_log.txt         Timestamped alert log
├── screenshots/          Dashboard screenshots (4 PNG)
├── requirements.txt      Python dependencies
├── prompt_log.md         AI interaction log (course deliverable)
└── README.md             This file
```

## Dependencies

`requests`, `pandas`, `streamlit`, `folium`, `streamlit-folium`, `plotly` (see
[requirements.txt](requirements.txt)). Python 3.10+.
