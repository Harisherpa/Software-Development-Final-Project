"""
Experiment 3 — Extension: Rolling Horizon Optimization
Contrasts a 3-day receding window against the 7-day global optimum.
Generates: rolling_horizon.png, rolling_horizon_report.txt

Run:  python Experiment3_Reservoir_Optimization/rolling_horizon.py
"""

import contextlib
import io
import os
import sys

import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import linprog

# Make reservoir_optimize importable regardless of working directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from reservoir_optimize import (
    INFLOW, PRICE, DAYS, DT, HYDRO_FACTOR,
    Q_ECO, Q_MAX, V_MIN, V_MAX, INITIAL_STORAGE,
    optimize_releases, compute_storage, revenue,
)

BASE_DIR     = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Results")
WINDOW_WIDTH = 3


# ---------------------------------------------------------------------------
# Rolling horizon helper
# ---------------------------------------------------------------------------

def _optimize_window(day_start, v_current):
    """Solve the LP for a window starting at day_start with storage v_current.

    Window size is min(WINDOW_WIDTH, remaining days). Uses linprog/HiGHS to
    avoid SLSQP failure on LP-degenerate vertices (same reason as
    uncertainty_analysis.py). Returns the full window releases array or None.
    """
    W = min(WINDOW_WIDTH, DAYS - day_start)
    inflow_w = np.array(INFLOW[day_start:day_start + W], dtype=float)

    c = np.array([-DT * HYDRO_FACTOR * PRICE[day_start + k] for k in range(W)])

    cumsum_inflow = np.cumsum(inflow_w)
    A_rows, b_vals = [], []
    for k in range(W):
        # V_MIN: sum(x[0..k]) <= (v_current - V_MIN)/DT + cumsum_inflow[k]
        row = np.zeros(W); row[:k + 1] = 1.0
        A_rows.append(row)
        b_vals.append((v_current - V_MIN) / DT + cumsum_inflow[k])

        # V_MAX: -sum(x[0..k]) <= (V_MAX - v_current)/DT - cumsum_inflow[k]
        row = np.zeros(W); row[:k + 1] = -1.0
        A_rows.append(row)
        b_vals.append((V_MAX - v_current) / DT - cumsum_inflow[k])

    result = linprog(
        c,
        A_ub=np.array(A_rows),
        b_ub=np.array(b_vals),
        bounds=[(Q_ECO, Q_MAX)] * W,
        method='highs',
    )
    return result.x if result.status == 0 else None


# ---------------------------------------------------------------------------
# Global optimum (baseline)
# ---------------------------------------------------------------------------

print("Computing global optimum...")
with contextlib.redirect_stdout(io.StringIO()):
    global_releases = optimize_releases()
global_releases      = np.array(global_releases)
global_storages      = np.array(compute_storage(global_releases))
global_day_revenues  = np.array([global_releases[t] * DT * HYDRO_FACTOR * PRICE[t] for t in range(DAYS)])
global_total_revenue = revenue(global_releases)
print(f"  Global revenue: ${global_total_revenue:,.2f}")

# ---------------------------------------------------------------------------
# Rolling horizon loop
# ---------------------------------------------------------------------------

print(f"Running rolling horizon (W={WINDOW_WIDTH} days, step=1)...")
v_current   = float(INITIAL_STORAGE)
rh_releases = np.zeros(DAYS)
rh_storages = np.zeros(DAYS)

for t in range(DAYS):
    window_sol = _optimize_window(t, v_current)
    if window_sol is None:
        print(f"  [WARNING] Window LP failed at day {t + 1}; using Q_eco fallback")
        rh_releases[t] = Q_ECO
    else:
        rh_releases[t] = window_sol[0]
    v_current += (INFLOW[t] - rh_releases[t]) * DT
    rh_storages[t] = v_current

rh_day_revenues  = np.array([rh_releases[t] * DT * HYDRO_FACTOR * PRICE[t] for t in range(DAYS)])
rh_total_revenue = float(rh_day_revenues.sum())

rev_diff    = global_total_revenue - rh_total_revenue
rev_diff_pct = rev_diff / global_total_revenue * 100
print(f"  Rolling horizon revenue: ${rh_total_revenue:,.2f}")
print(f"  Gap vs global: ${rev_diff:,.2f} ({rev_diff_pct:.2f}%)")

# ---------------------------------------------------------------------------
# 2×2 Figure
# ---------------------------------------------------------------------------

days  = np.arange(1, DAYS + 1)
width = 0.35

fig, axes = plt.subplots(2, 2, figsize=(13, 9))
fig.suptitle(
    "Rolling Horizon vs Global Optimum — Reservoir Dispatch (W=3 days)",
    fontsize=12, fontweight='bold',
)

# Top-left — Release schedules (bar chart)
ax = axes[0, 0]
ax.bar(days - width / 2, global_releases, width, label='Global optimum',
       color='steelblue', alpha=0.85)
ax.bar(days + width / 2, rh_releases, width, label='Rolling horizon',
       color='darkorange', alpha=0.85)
ax.axhline(Q_ECO, color='red', linestyle='--', linewidth=1.0, alpha=0.7,
           label=f'Q_eco = {Q_ECO:.0f} m³/s')
ax.set_xlabel('Day')
ax.set_ylabel('Release (m³/s)')
ax.set_title('Release Schedules')
ax.set_xticks(days)
ax.legend(fontsize=8)
ax.grid(True, alpha=0.3)

# Top-right — Storage trajectories (line chart)
ax = axes[0, 1]
ax.plot(days, rh_storages,     's-', color='darkorange', linewidth=2, markersize=8, alpha=0.6, zorder=2, label='Rolling horizon')
ax.plot(days, global_storages, 'o-', color='steelblue',  linewidth=2, markersize=5, alpha=0.6, zorder=3, label='Global optimum')
ax.axhline(V_MIN, color='red',   linestyle='--', linewidth=1.0, alpha=0.7,
           label=f'V_min = {V_MIN/1e3:.0f}k m³')
ax.axhline(V_MAX, color='black', linestyle='--', linewidth=1.0, alpha=0.6,
           label=f'V_max = {V_MAX/1e6:.1f}M m³')
ax.set_xlabel('Day')
ax.set_ylabel('Storage (m³)')
ax.set_title('Storage Trajectories')
ax.set_xticks(days)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'{x / 1_000_000:.2f}M'))
ax.legend(fontsize=8)
ax.grid(True, alpha=0.3)

# Bottom-left — Daily revenue (bar chart)
ax = axes[1, 0]
ax.bar(days - width / 2, global_day_revenues, width, label='Global optimum',
       color='steelblue', alpha=0.85)
ax.bar(days + width / 2, rh_day_revenues, width, label='Rolling horizon',
       color='darkorange', alpha=0.85)
ax.set_xlabel('Day')
ax.set_ylabel('Revenue ($)')
ax.set_title('Daily Revenue')
ax.set_xticks(days)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'${x:,.0f}'))
ax.legend(fontsize=8)
ax.grid(True, alpha=0.3)

# Bottom-right — Summary text box
ax = axes[1, 1]
ax.axis('off')
if abs(rev_diff) < 1.0:
    verdict   = "Equivalent total revenue"
    note_line = ("W=3 captures Day 6 price spike:\n"
                 "window [3,4,5] sees prices\n"
                 "$0.08/$0.10/$0.12 at step t=3.")
else:
    verdict   = f"Global optimum is better by ${rev_diff:,.2f}"
    note_line = ("Perfect foresight: global optimizer\n"
                 "sees all 7 days simultaneously.")
summary_text = (
    "SUMMARY\n"
    + "-" * 38 + "\n"
    + f"Global optimum revenue  ${global_total_revenue:>12,.2f}\n"
    + f"Rolling horizon revenue ${rh_total_revenue:>12,.2f}\n"
    + f"Revenue gap             ${rev_diff:>12,.2f}\n"
    + f"Gap (%)                 {rev_diff_pct:>11.2f}%\n"
    + "\n"
    + f"Result: {verdict}\n"
    + "\n"
    + note_line
    + "\n\n"
    + "Rolling horizon is preferred when\n"
    + "inflow forecasts are uncertain and\n"
    + "updated daily with new observations."
)
ax.text(
    0.05, 0.95, summary_text,
    transform=ax.transAxes, fontsize=9.5,
    verticalalignment='top', fontfamily='monospace',
    bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.85),
)

plt.tight_layout()
png_path = os.path.join(BASE_DIR, "rolling_horizon.png")
plt.savefig(png_path, dpi=150)
plt.close()
print(f"Plot saved  -> {png_path}")

# ---------------------------------------------------------------------------
# Text report
# ---------------------------------------------------------------------------

sep = "=" * 62

if abs(rev_diff) < 1.0:
    section3_gap = f"   Gap                : ${rev_diff:,.2f}  ({rev_diff_pct:.2f}%) -- effectively zero"
    section4_header = "4. WHY THE REVENUE GAP IS ZERO FOR W=3"
    section4_body = [
        "   For this specific problem, W=3 is sufficient to achieve the global",
        "   optimum. The key price events are Days 5-6 ($0.10/$0.12/kWh). At",
        "   step t=3, the rolling horizon window covers days [3,4,5] with prices",
        "   [$0.08, $0.10, $0.12] -- it can already 'see' the price spike and",
        "   plan storage accordingly.",
        "",
        "   The day-by-day releases differ (Day 1/2 are swapped) but since both",
        "   days have the same price ($0.08/kWh), the swap is revenue-neutral.",
        "   Rolling horizon and global optimum converge to the same total.",
        "",
        "   A shorter window (W=1 or W=2) would be myopic to the Day 6 spike",
        "   and would produce a meaningful revenue gap.",
    ]
else:
    section3_gap = f"   Gap                : ${rev_diff:,.2f}  ({rev_diff_pct:.2f}%)"
    section4_header = "4. WHY GLOBAL OUTPERFORMS ROLLING HORIZON"
    section4_body = [
        "   The global optimizer has perfect foresight: it sees all 7 days of",
        "   inflow and electricity prices simultaneously before making any",
        "   decisions. This allows it to build up storage on low-price days",
        "   (Days 1-4, $0.08/kWh) and release on the high-price peak",
        "   (Day 6, $0.12/kWh) -- an anticipatory strategy.",
        "",
        "   Rolling horizon is myopic: the 3-day window on Day 1 cannot see",
        "   the Day 6 price spike. It makes locally reasonable decisions that",
        "   are globally sub-optimal. This is a fundamental property of",
        "   receding horizon control with non-stationary price signals.",
    ]

lines = [
    sep,
    "ROLLING HORIZON OPTIMIZATION REPORT",
    "Experiment 3: Reservoir Dispatch -- Optional Extension",
    sep,
    "",
    "1. METHODOLOGY",
    "   Technique     : Rolling Horizon (Receding Horizon Control)",
    f"   Window width  : {WINDOW_WIDTH} days",
    "   Advance step  : 1 day",
    "   Sub-problems  : 7 sequential LPs (one per day)",
    "   Optimizer     : linprog / HiGHS LP solver",
    "   At each step  : optimize releases for days [t, t+1, ..., t+W-1],",
    "                   execute only day-t release, update storage,",
    "                   shift window forward by 1 day.",
    "",
    "2. DAY-BY-DAY COMPARISON TABLE",
    f"   {'Day':>3}  {'Inflow':>7}  {'Glob.Rel':>9}  {'RH.Rel':>7}  "
    f"{'Glob.Stor':>12}  {'RH.Stor':>12}  {'Glob.Rev':>9}  {'RH.Rev':>9}",
    "   " + "-" * 80,
]
for t in range(DAYS):
    lines.append(
        f"   {t+1:>3}  {INFLOW[t]:>7.1f}  {global_releases[t]:>9.4f}  "
        f"{rh_releases[t]:>7.4f}  "
        f"{global_storages[t]:>12,.0f}  {rh_storages[t]:>12,.0f}  "
        f"{global_day_revenues[t]:>9,.2f}  {rh_day_revenues[t]:>9,.2f}"
    )

lines += [
    "",
    "3. TOTAL REVENUE COMPARISON",
    f"   Global optimum     : ${global_total_revenue:,.2f}",
    f"   Rolling horizon    : ${rh_total_revenue:,.2f}",
    section3_gap,
    "",
    section4_header,
] + section4_body + [
    "",
    "5. WHEN IS ROLLING HORIZON PREFERABLE IN PRACTICE?",
    "   - When inflow forecasts are uncertain and updated daily.",
    "     Perfect 7-day foresight is unrealistic; rolling horizon",
    "     re-optimizes each morning with the latest forecast data.",
    "   - Real-time operations: simpler to explain to dam operators",
    "     and more transparent -- each day's decision uses only",
    "     the most current information available.",
    "   - Good trade-off between solution quality and robustness",
    "     under forecast uncertainty.",
    "",
    sep,
]

report = "\n".join(lines)
print("\n" + report)

txt_path = os.path.join(BASE_DIR, "rolling_horizon_report.txt")
with open(txt_path, 'w', encoding='utf-8') as f:
    f.write(report + "\n")
print(f"\nReport saved -> {txt_path}")
