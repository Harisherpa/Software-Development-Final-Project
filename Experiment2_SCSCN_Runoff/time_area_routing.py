"""
Optional Extension: Time-Area Method for Watershed Routing

Concept
-------
The time-area method converts a runoff depth (from SCS-CN) into a discharge
hydrograph at the catchment outlet.  The catchment is divided into travel-time
bands (isochrones): areas close to the outlet contribute flow early, areas
farther away contribute flow later.  Convolving the runoff intensity pulse
with the time-area histogram gives the discharge hydrograph at the outlet.

Unit convention
---------------
  Rainfall / runoff depth   : mm
  Catchment area            : km2
  Travel time / time step   : hours
  Discharge                 : m3/s

Key conversion:
  Q [m3/s] = runoff_intensity [mm/h] x area [km2] / 3.6
  Derivation: mm/h / 1000 -> m/h; km2 x 1e6 -> m2; product / 3600 -> m3/s
              combined: / 3.6
"""

import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")   # non-interactive backend — safe for headless runs
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

sys.path.insert(0, os.path.dirname(__file__))
from scscn_runoff import calculate_runoff


# ---------------------------------------------------------------------------
# Catchment definition: 5 travel-time bands, total area = 1.0 km2
# ---------------------------------------------------------------------------

# Each entry: (display_label, area_km2)
# Ordered from closest to outlet (shortest travel time) to farthest.
TRAVEL_TIME_BANDS = [
    ("0-1 h",  0.10),
    ("1-2 h",  0.20),
    ("2-3 h",  0.35),   # largest fraction — most area at mid-distance
    ("3-4 h",  0.25),
    ("4-5 h",  0.10),
]

BAND_LABELS = [b[0] for b in TRAVEL_TIME_BANDS]
AREA_KM2    = np.array([b[1] for b in TRAVEL_TIME_BANDS])
N_BANDS     = len(TRAVEL_TIME_BANDS)
TOTAL_AREA  = float(AREA_KM2.sum())   # 1.0 km2

DT_H = 1.0   # time-step width (hours)

# ---------------------------------------------------------------------------
# Rainfall event: 5-hour storm, total 50 mm
# ---------------------------------------------------------------------------

RAINFALL_STEPS_MM = [5, 10, 20, 10, 5]          # hourly rainfall depths (mm)
TOTAL_RAINFALL_MM = sum(RAINFALL_STEPS_MM)       # 50 mm
N_STORM_STEPS     = len(RAINFALL_STEPS_MM)       # 5

# ---------------------------------------------------------------------------
# Scenarios: rural (CN=60) vs urban (CN=90)
# ---------------------------------------------------------------------------

SCENARIOS = [
    {"cn": 60, "label": "CN = 60  (rural / woods)", "color": "steelblue"},
    {"cn": 90, "label": "CN = 90  (urban)",          "color": "firebrick"},
]


# ---------------------------------------------------------------------------
# Core: time-area routing
# ---------------------------------------------------------------------------

def compute_incremental_runoff(rainfall_steps_mm: list, CN: float) -> np.ndarray:
    """
    Convert hourly rainfall depths into hourly incremental runoff depths using
    the cumulative SCS-CN approach.

    Applying SCS-CN to cumulative rainfall and differencing ensures that the
    initial abstraction Ia is consumed only once across the whole storm, which
    preserves the total runoff that the formula would produce for the full event.
    Step-by-step re-application would incorrectly re-trigger Ia each hour.

    Parameters
    ----------
    rainfall_steps_mm : list of float
        Rainfall depth in each time step (mm), e.g. [5, 10, 20, 10, 5].
    CN : float
        SCS Curve Number.

    Returns
    -------
    increments : ndarray
        Incremental runoff depth (mm) for each time step.
        sum(increments) == calculate_runoff(sum(rainfall_steps_mm), CN).
    """
    increments = []
    p_cum  = 0.0
    q_prev = 0.0
    for p in rainfall_steps_mm:
        p_cum += p
        q_cum  = calculate_runoff(p_cum, CN)
        increments.append(q_cum - q_prev)
        q_prev = q_cum
    return np.array(increments)


def route_multi_step_hydrograph(
    runoff_increments_mm: np.ndarray,
    area_km2: np.ndarray,
    dt_h: float = 1.0,
) -> np.ndarray:
    """
    Apply the time-area convolution for a multi-step storm.

    For each storm time step j with runoff increment q_j [mm]:
      - Runoff intensity = q_j / dt_h  [mm/h]
      - Band i (area A_i km2, travel time (i+1)*dt_h hours) contributes
        Q = intensity * A_i / 3.6  [m3/s] at output time step j + i + 1.
    Contributions from all storm steps are superimposed.

    Parameters
    ----------
    runoff_increments_mm : ndarray
        Incremental runoff depth per storm time step (mm).
    area_km2 : ndarray
        Area of each travel-time band (km2), index 0 = closest to outlet.
    dt_h : float
        Time-step width (hours).

    Returns
    -------
    Q : ndarray, length = len(runoff_increments_mm) + len(area_km2)
        Discharge hydrograph (m3/s).  Q[0] = 0 (no flow before t = dt_h).
    """
    n_storm = len(runoff_increments_mm)
    n_bands = len(area_km2)
    Q = np.zeros(n_storm + n_bands)
    for j, q_j in enumerate(runoff_increments_mm):
        if q_j <= 0.0:
            continue
        intensity_j = q_j / dt_h           # mm/h
        for i, a_i in enumerate(area_km2):
            Q[j + i + 1] += intensity_j * a_i / 3.6
    return Q


def hydrograph_stats(Q: np.ndarray, dt_h: float = 1.0) -> dict:
    """Compute summary statistics for a discharge hydrograph."""
    peak_flow_m3s   = float(Q.max())
    time_to_peak_h  = int(Q.argmax()) * dt_h
    # Each band delivers constant flow for one full time step -> rectangular rule
    volume_m3       = float(Q.sum() * dt_h * 3600.0)
    return {
        "peak_flow_m3s":  peak_flow_m3s,
        "time_to_peak_h": time_to_peak_h,
        "volume_m3":      volume_m3,
    }


# ---------------------------------------------------------------------------
# Compute hydrographs for each scenario
# ---------------------------------------------------------------------------

for sc in SCENARIOS:
    sc["runoff_increments"] = compute_incremental_runoff(RAINFALL_STEPS_MM, sc["cn"])
    sc["runoff_mm"]         = float(sc["runoff_increments"].sum())
    sc["hydrograph"]        = route_multi_step_hydrograph(sc["runoff_increments"], AREA_KM2, DT_H)
    sc["stats"]             = hydrograph_stats(sc["hydrograph"], DT_H)

# Time axis shared by all hydrographs
N_STEPS = N_STORM_STEPS + N_BANDS   # 10
time_h  = np.arange(N_STEPS) * DT_H


# ---------------------------------------------------------------------------
# Figure: 3 subplots (top-left, top-right, bottom full-width)
# ---------------------------------------------------------------------------

fig = plt.figure(figsize=(14, 9))
fig.suptitle(
    "Time-Area Method for Watershed Routing\n"
    f"Catchment: {TOTAL_AREA:.1f} km2  |  "
    f"Storm: {TOTAL_RAINFALL_MM:.0f} mm over {N_STORM_STEPS} h  "
    f"(5 / 10 / 20 / 10 / 5 mm/h)",
    fontsize=13, fontweight="bold"
)

gs = gridspec.GridSpec(2, 2, figure=fig, hspace=0.45, wspace=0.35)
ax1 = fig.add_subplot(gs[0, 0])   # top-left:  time-area histogram
ax2 = fig.add_subplot(gs[0, 1])   # top-right: rainfall hyetograph
ax3 = fig.add_subplot(gs[1, :])   # bottom (full width): outlet hydrograph

# ---- Subplot 1: Time-area histogram ----------------------------------------
band_centers = np.arange(N_BANDS) + 0.5   # midpoint of each 1-h band
bars = ax1.bar(
    band_centers, AREA_KM2, width=0.75,
    color="darkcyan", edgecolor="white", linewidth=0.8
)
for bar, area in zip(bars, AREA_KM2):
    ax1.text(
        bar.get_x() + bar.get_width() / 2.0,
        bar.get_height() + 0.007,
        f"{area:.2f} km2",
        ha="center", va="bottom", fontsize=8.5
    )
ax1.set_xticks(band_centers)
ax1.set_xticklabels(BAND_LABELS, fontsize=8.5, rotation=15)
ax1.set_xlabel("Travel-time band", fontsize=10)
ax1.set_ylabel("Area (km2)", fontsize=10)
ax1.set_title("Time-Area Histogram", fontsize=11, fontweight="bold")
ax1.set_ylim(0, AREA_KM2.max() * 1.35)
ax1.yaxis.grid(True, linestyle="--", alpha=0.5)
ax1.set_axisbelow(True)

# ---- Subplot 2: Rainfall hyetograph ----------------------------------------
storm_centers = np.arange(N_STORM_STEPS) + 0.5
bars2 = ax2.bar(
    storm_centers, RAINFALL_STEPS_MM, width=0.75,
    color="royalblue", edgecolor="white", linewidth=0.8
)
for bar, p in zip(bars2, RAINFALL_STEPS_MM):
    ax2.text(
        bar.get_x() + bar.get_width() / 2.0,
        bar.get_height() + 0.5,
        f"{p} mm", ha="center", va="bottom", fontsize=8.5
    )
ax2.set_xticks(storm_centers)
ax2.set_xticklabels(BAND_LABELS, fontsize=8.5, rotation=15)
ax2.set_xlabel("Time (h)", fontsize=10)
ax2.set_ylabel("Rainfall depth (mm)", fontsize=10)
ax2.set_title(
    f"Input Rainfall Hyetograph  (total {TOTAL_RAINFALL_MM:.0f} mm)",
    fontsize=11, fontweight="bold"
)
ax2.set_xlim(0, N_STORM_STEPS)
ax2.set_ylim(0, max(RAINFALL_STEPS_MM) * 1.35)
ax2.yaxis.grid(True, linestyle="--", alpha=0.5)
ax2.set_axisbelow(True)

# ---- Subplot 3: Outlet hydrograph — both CN scenarios ----------------------
for idx, sc in enumerate(SCENARIOS):
    Q   = sc["hydrograph"]
    st  = sc["stats"]
    ax3.plot(
        time_h, Q,
        color=sc["color"], linewidth=2.2,
        marker="o", markersize=6,
        label=f"{sc['label']}  (runoff = {sc['runoff_mm']:.1f} mm)"
    )
    pk_t = st["time_to_peak_h"]
    pk_q = st["peak_flow_m3s"]
    if idx == 0:
        # Blue (CN=60): annotate to the right and slightly above the peak
        ann_xy  = (pk_t + 0.35, pk_q + (pk_q * 0.18 if pk_q > 0.01 else 0.02))
    else:
        # Red (CN=90): annotate just to the left of the peak, below it — stays inside plot
        ann_xy  = (pk_t - 1.5, pk_q * 0.75)
    ax3.annotate(
        f"Peak {pk_q:.4f} m3/s\n@ t = {pk_t:.0f} h",
        xy=(pk_t, pk_q),
        xytext=ann_xy,
        fontsize=8.5, color=sc["color"],
        arrowprops=dict(arrowstyle="->", color=sc["color"], lw=1.2),
    )

ax3.set_xlabel("Time (hours)", fontsize=11)
ax3.set_ylabel("Discharge Q (m3/s)", fontsize=11)
ax3.set_title(
    "Outlet Hydrograph — Rural (CN=60) vs Urban (CN=90)\n"
    "Land use affects both peak flow magnitude and hydrograph volume",
    fontsize=11, fontweight="bold"
)
ax3.set_xlim(-0.2, N_STEPS + 0.2)
ax3.yaxis.grid(True, linestyle="--", alpha=0.5)
ax3.set_axisbelow(True)
ax3.legend(fontsize=10, loc="upper right")

out_path = os.path.join(os.path.dirname(__file__), "Results", "time_area_routing.png")
fig.savefig(out_path, dpi=150, bbox_inches="tight")
print(f"Saved: {out_path}")


# ---------------------------------------------------------------------------
# Summary printout
# ---------------------------------------------------------------------------

print()
print("=== Time-Area Routing: Summary ===")
print(f"Storm: {' / '.join(str(p) for p in RAINFALL_STEPS_MM)} mm/h  "
      f"(total {TOTAL_RAINFALL_MM:.0f} mm over {N_STORM_STEPS} h)")
print(f"Catchment A = {TOTAL_AREA:.1f} km2  |  {N_BANDS} travel-time bands  |  dt = {DT_H:.0f} h")
print()

col_w = [30, 14, 16, 14, 14]
header = (
    f"{'Scenario':<{col_w[0]}}"
    f"{'Runoff depth':>{col_w[1]}}"
    f"{'Peak flow':>{col_w[2]}}"
    f"{'Time to peak':>{col_w[3]}}"
    f"{'Total volume':>{col_w[4]}}"
)
print(header)
print("-" * len(header))

for sc in SCENARIOS:
    st = sc["stats"]
    print(
        f"{sc['label']:<{col_w[0]}}"
        f"{sc['runoff_mm']:>{col_w[1]-3}.2f} mm"
        f"  {st['peak_flow_m3s']:>{col_w[2]-8}.4f} m3/s"
        f"  {st['time_to_peak_h']:>{col_w[3]-2}.0f} h"
        f"  {st['volume_m3']:>{col_w[4]-3}.1f} m3"
    )

print()
# Physical check: total volume from hydrograph should equal runoff volume
print("Volume check (runoff depth x catchment area -> expected volume):")
for sc in SCENARIOS:
    st  = sc["stats"]
    expected_m3 = sc["runoff_mm"] / 1000.0 * TOTAL_AREA * 1e6   # mm->m, km2->m2
    deviation_pct = abs(st["volume_m3"] - expected_m3) / max(expected_m3, 1e-9) * 100
    status = "OK" if deviation_pct < 1.0 else "MISMATCH"
    print(
        f"  {sc['label']}: "
        f"hydrograph volume = {st['volume_m3']:.1f} m3, "
        f"expected = {expected_m3:.1f} m3  [{status}]"
    )
