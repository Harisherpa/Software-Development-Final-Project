# Prompt Log — Experiment 1: Rainfall Monitoring & Alert System

## Student Info

- **Name**: [Your Name]
- **Date**: 2026-04-14 → 2026-06-29
- **Tool Used**: Claude Code (VSCode Extension)

---

## Prompt 1: Project Setup & API Integration

**What I asked:**

> Read the Experiment1 document and guide me on how to do this experiment using Claude Code. Show me the steps that I need to follow in order to succeed in the experiment.

**What Claude produced:**

- Read the experiment specification document (`Experiment1_Rainfall_Alert.docx`)
- Created a step-by-step plan for the experiment
- Generated the initial `weather_monitor.py` skeleton with stubs for `fetch_weather()`, `check_alert()`, and `log_alert()`
- Implemented `fetch_weather()` calling the OpenWeatherMap `/data/2.5/weather` endpoint, extracting `rain.1h` for rainfall, handling HTTP errors (401, 404, other), network errors, and timeouts

**Issues found:**

- None at this stage; the API function worked on first run

**How I fixed it:**

- No corrections needed

---

## Prompt 2: Alert Logic

**What I asked:**

> (Included in the same initial generation)

**What Claude produced:**

- `check_alert(rainfall)` → returns `(level, color_hex, message)` with three tiers:
  - Green: rainfall < 10 mm/h (Normal)
  - Yellow: 10 ≤ rainfall < 20 mm/h (Moderate warning)
  - Red: rainfall ≥ 20 mm/h (Heavy alert)
- `log_alert(rainfall, level, city)` → appends alerts to `alert_log.txt` with ISO timestamp

**Issues found:**

- None

**How I fixed it:**

- No corrections needed

---

## Prompt 3: Streamlit Dashboard (Single City)

**What I asked:**

> (Included in the same initial generation)

**What Claude produced:**

- Streamlit dashboard (`weather_monitor.py`) with:
  - Color-coded alert banner based on alert level
  - Metrics: rainfall, temperature, humidity
  - Sidebar for city name and API key input
  - Historical data chart using pandas DataFrame
  - Auto-refresh toggle

**Issues found:**

- None critical; app ran correctly on port 8501

**How I fixed it:**

- No corrections needed

---

## Prompt 4: Multi-City Extension

**What I asked:**

> Extend the dashboard to show multiple cities side by side in panels.

**What Claude produced:**

- Created `weather_monitor_multi.py` — a new Streamlit app showing 3 cities in side-by-side columns
- Each column shows its own alert banner, metrics, and weather description
- Launched on port 8502

**Issues found:**

- None

**How I fixed it:**

- No corrections needed

---

## Prompt 5: Interactive Map Visualization

**What I asked:**

> Add an interactive map showing the rainfall data for the cities using Folium.

**What Claude produced:**

- Created `weather_monitor_map.py` — Streamlit app with Folium map integration
- `build_rainfall_map()` function:
  - Centers map on average coordinates of selected cities
  - Auto-adjusts zoom based on geographic spread of cities
  - `CircleMarker` per city: color = alert level, fixed radius
  - Popup with full weather details on click
  - City name labels with color-matching text shadow
  - Legend overlay (Green/Yellow/Red thresholds)
- City detail cards below the map
- Comparison table (`st.dataframe`) with all metrics
- Launched on port 8503

**Issues found:**

- `streamlit_folium` library needed to be installed separately (`pip install streamlit-folium folium`)

**How I fixed it:**

- Installed missing packages

---

## Prompt 6: Server Launch & Port Management

**What I asked:**

> The web pages at localhost:8501, 8502, 8503 are not opening. Help me fix the problem.

**What Claude produced:**

- Diagnosed that the Streamlit servers were not running (no Python/Streamlit processes active)
- Used `Start-Process` in PowerShell to launch all three apps as background processes:
  - `weather_monitor.py` → port 8501
  - `weather_monitor_multi.py` → port 8502
  - `weather_monitor_map.py` → port 8503
- Verified with `netstat` that all three ports were in LISTENING state

**Issues found:**

- Background process syntax `&` does not work in PowerShell 5.1 (only in bash)

**How I fixed it:**

- Used `Start-Process python -ArgumentList "..."` instead

---

## Prompt 7: Integration into Final Project

**What I asked:**

> Integrate the work done in weather_monitor_map.py into the weather_monitor.py in the Final Project folder (Experiment1_Rainfall_Alert). Use a new port (8504) for the updated version.

**What Claude produced:**

- Merged all four parts into a single `weather_monitor.py` in `Experiment1_Rainfall_Alert/`:
  - Part 1: `fetch_weather()` — API call with lat/lon, local time, full error handling
  - Part 2: `check_alert()` and `log_alert()` — three-tier alert system
  - Part 3: `build_rainfall_map()` — Folium interactive map with auto-zoom, circle markers, popups, legend
  - Part 4: Streamlit dashboard — map section + city cards + comparison table
- Updated page title and icon to differentiate from the older prototype
- Assigned port 8504 for this version to avoid conflicts with previous apps

**Issues found:**

- None

**How I fixed it:**

- No corrections needed

---

## Prompt 8: Dashboard Enhancements — Table, Forecast, Email

**What I asked:**

> Remove Lat/Lon from the comparison table and add Local Time. Remove the threshold caption. Add a 24h rainfall prediction section. Add email subscription in the sidebar.

**What Claude produced:**

- Data Comparison Table: removed Lat/Lon columns, added Local Time column
- Removed redundant threshold caption (info already shown in map legend)
- Added `fetch_forecast()` using OpenWeatherMap `/data/2.5/forecast` endpoint (8 slots × 3h = 24h)
- Added 24h forecast section with Plotly line chart (axes labelled: Time UTC / Rainfall mm/h) and data table
- Added `send_welcome_email()` and `send_alert_email()` via Gmail SMTP SSL
- Sidebar: replaced 3-field email section with single email input + Subscribe button
- Subscribe button sends confirmation email on click; alert emails sent on Refresh for rainfall > 0 mm/h
- Email sender credentials (`SENDER_EMAIL`, `SENDER_APP_PASSWORD`) hardcoded as placeholders

**Issues found:**

- `api_key` variable undefined after removing the sidebar API key input field — references to the removed variable remained in `fetch_weather()` and `fetch_forecast()` calls
- PowerShell background syntax `&` failed again during server restart

**How I fixed it:**

- Replaced all `api_key` variable references with the `API_KEY` constant
- Fixed function signature mismatch (`API_KEY` parameter vs `api_key` body) in both fetch functions
- Used `Start-Process` for server restart

---

## Prompt 9: UI & Visualization Refinements

**What I asked:**

> Replace the running-man loading icon with a rain-themed spinner. Fix the forecast chart gaps. Label the chart axes. Remove API Key field from sidebar. Fix circle markers to fixed size. Update alert log to record all levels.

**What Claude produced:**

- CSS injection to hide Streamlit's default `stStatusWidget` running-man indicator
- `st.spinner("🌧️ Fetching rainfall data...")` wrapping the Refresh loop
- `st.spinner("📧 Sending confirmation...")` wrapping the Subscribe email call
- Forecast chart: switched from `st.line_chart` to `plotly.express.line` with labelled X axis (Time UTC) and Y axis (Rainfall mm/h), hover tooltip unified across cities
- Fixed NaN gap issue: DataFrame built with positional index (0–7) instead of UTC strings; time labels kept separately for the table display
- Removed Settings header and API Key input from sidebar; all calls now use `API_KEY` constant directly
- Map circle markers: fixed radius = 8 for all cities (removed scaling by rainfall); removed "Circle size = rainfall intensity" from legend
- `log_alert()` updated to record Green, Yellow, and Red levels on every Refresh (previously only Red)
- Updated `alert_log.txt` header comment to reflect correct format: `[timestamp] | alert_level | City | rainfall (mm/h)`

**Issues found:**

- After removing the API key sidebar input, `api_key` variable was undefined in two fetch calls
- `fetch_weather` and `fetch_forecast` had mismatched parameter casing (`API_KEY` vs `api_key`)

**How I fixed it:**

- Standardised parameter name to `api_key` (lowercase) in both function signatures
- All call sites pass the `API_KEY` constant

---

## Summary of AI Interactions

| # | Topic | Outcome |
| --- | --- | --- |
| 1 | Project setup & API integration | ✅ `fetch_weather()` with error handling |
| 2 | Alert logic | ✅ 3-tier `check_alert()` + `log_alert()` |
| 3 | Single-city Streamlit dashboard | ✅ Running on port 8501 |
| 4 | Multi-city panels | ✅ Running on port 8502 |
| 5 | Folium map visualization | ✅ Running on port 8503 |
| 6 | Server launch & port debugging | ✅ All servers verified with netstat |
| 7 | Integration into Final Project | ✅ Unified app on port 8504 |
| 8 | Dashboard enhancements (table, forecast, email) | ✅ Subscribe system + 24h forecast |
| 9 | UI & visualization refinements | ✅ Spinner, chart axes, fixed circles, full alert log |

- **Total prompts used**: 9
- **Errors found in AI code**: 3 (`api_key` undefined after sidebar removal × 2 occurrences; parameter casing mismatch in fetch functions)
- **Key corrections made**: Standardised `api_key` parameter naming; used `API_KEY` constant throughout; fixed positional index in forecast DataFrame to eliminate chart gaps
- **Lessons learned**: Removing a UI input that feeds a variable requires tracing all downstream usages. Streamlit's `st.line_chart` does not support axis labels — Plotly is needed for labelled axes. DataFrame `pd.concat` on mismatched string indices produces NaN gaps; positional indexing avoids this.
