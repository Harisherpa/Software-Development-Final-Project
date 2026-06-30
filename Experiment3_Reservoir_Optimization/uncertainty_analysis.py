# uncertainty_analysis.py
# Experiment 3 — Optional Extension: Monte Carlo Uncertainty Analysis

import contextlib
import io
import os
import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import linprog

from reservoir_optimize import (
    INFLOW, PRICE, DAYS, DT, HYDRO_FACTOR,
    Q_ECO, Q_MAX, V_MIN, V_MAX, INITIAL_STORAGE,
    optimize_releases, revenue,
)

np.random.seed(42)

N_SCENARIOS  = 500
PERTURBATION = 0.20        # ±20% uniform perturbation
BASE_INFLOW  = np.array(INFLOW, dtype=float)
OUTDIR       = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Results")


# ---------------------------------------------------------------------------
# Local helpers — inflow-parameterised (constraints depend on inflow via mass balance)
# ---------------------------------------------------------------------------

def _compute_storage_for(releases, inflow):
    v = INITIAL_STORAGE
    storages = []
    for i, q in enumerate(releases):
        v += (inflow[i] - q) * DT
        storages.append(v)
    return storages


def run_scenario(inflow_scenario):
    """Solve the revenue-maximisation LP for one perturbed inflow scenario.

    The mathematical problem is identical to optimize_releases() — linear
    objective, linear storage constraints, box constraints — but we use
    scipy.optimize.linprog (HiGHS) instead of SLSQP.  SLSQP fails on
    LP-degenerate vertices (multiple active constraints simultaneously), which
    is common when high inflows push storage to V_MAX on several days.
    linprog handles LP degeneracy reliably and gives the same optimal solution.

    Returns (revenue, releases, storages) on success, None on failure.
    """
    # Objective: minimise -revenue = c^T x
    c = np.array([-DT * HYDRO_FACTOR * PRICE[t] for t in range(DAYS)])

    # Storage constraints as A_ub @ x <= b_ub
    # storage[t] = V0 + DT * sum_{i<=t}(inflow[i] - x[i])  must stay in [V_MIN, V_MAX]
    cumsum_inflow = np.cumsum(inflow_scenario)
    A_rows, b_vals = [], []
    for t in range(DAYS):
        # V_MIN: sum_{i<=t} x[i] <= (V0-Vmin)/DT + cumsum_inflow[t]
        row = np.zeros(DAYS); row[:t + 1] = 1.0
        A_rows.append(row)
        b_vals.append((INITIAL_STORAGE - V_MIN) / DT + cumsum_inflow[t])

        # V_MAX: -sum_{i<=t} x[i] <= (Vmax-V0)/DT - cumsum_inflow[t]
        row = np.zeros(DAYS); row[:t + 1] = -1.0
        A_rows.append(row)
        b_vals.append((V_MAX - INITIAL_STORAGE) / DT - cumsum_inflow[t])

    result = linprog(
        c,
        A_ub=np.array(A_rows),
        b_ub=np.array(b_vals),
        bounds=[(Q_ECO, Q_MAX)] * DAYS,
        method='highs',
    )
    if result.status != 0:
        return None

    releases = result.x
    storages = _compute_storage_for(releases, inflow_scenario)
    return revenue(releases), releases, storages


# ---------------------------------------------------------------------------
# Deterministic baseline (stdout suppressed to keep console clean)
# ---------------------------------------------------------------------------

print("Computing deterministic baseline...")
with contextlib.redirect_stdout(io.StringIO()):
    det_releases = optimize_releases()
det_revenue  = revenue(det_releases)
det_storages = _compute_storage_for(det_releases, BASE_INFLOW)
print(f"  Deterministic revenue: ${det_revenue:,.2f}")

# ---------------------------------------------------------------------------
# Monte Carlo loop
# ---------------------------------------------------------------------------

print(f"Running {N_SCENARIOS} Monte Carlo scenarios (seed=42, ±{int(PERTURBATION*100)}%)...")
revenues_list = []
releases_list = []
storages_list = []
n_failures    = 0

for _ in range(N_SCENARIOS):
    perturbed = BASE_INFLOW * np.random.uniform(
        1 - PERTURBATION, 1 + PERTURBATION, size=DAYS
    )
    result = run_scenario(perturbed)
    if result is None:
        n_failures += 1
        continue
    rev, rels, stors = result
    revenues_list.append(rev)
    releases_list.append(rels)
    storages_list.append(stors)

n_ok         = len(revenues_list)
revenues_arr = np.array(revenues_list)
releases_arr = np.array(releases_list)   # (n_ok, 7)
storages_arr = np.array(storages_list)   # (n_ok, 7)
print(f"  Successful: {n_ok}   Failed: {n_failures}")

# ---------------------------------------------------------------------------
# Derived statistics
# ---------------------------------------------------------------------------

days        = np.arange(1, DAYS + 1)
mean_rev    = revenues_arr.mean()
std_rev     = revenues_arr.std()
min_rev     = revenues_arr.min()
max_rev     = revenues_arr.max()
med_rev     = np.median(revenues_arr)
within_5pct = np.mean(np.abs(revenues_arr - det_revenue) / det_revenue <= 0.05) * 100

mean_rels = releases_arr.mean(axis=0)
p5_rels   = np.percentile(releases_arr,  5, axis=0)
p95_rels  = np.percentile(releases_arr, 95, axis=0)

mean_stors = storages_arr.mean(axis=0)
p5_stors   = np.percentile(storages_arr,  5, axis=0)
p95_stors  = np.percentile(storages_arr, 95, axis=0)

# ---------------------------------------------------------------------------
# 2×2 Figure
# ---------------------------------------------------------------------------

fig, axes = plt.subplots(2, 2, figsize=(13, 9))
fig.suptitle(
    "Monte Carlo Uncertainty Analysis — Reservoir Dispatch (±20% Inflow, 500 Scenarios)",
    fontsize=12, fontweight='bold',
)

# Top-left — Revenue histogram
ax = axes[0, 0]
ax.hist(revenues_arr, bins=30, color='steelblue', edgecolor='white', alpha=0.8)
ax.axvline(
    det_revenue, color='red', linestyle='--', linewidth=1.8,
    label=f'Deterministic\n${det_revenue:,.0f}',
)
ax.set_xlabel('Total Revenue ($)')
ax.set_ylabel('Scenario Count')
ax.set_title('Revenue Distribution')
ax.legend(fontsize=8)
ax.grid(True, alpha=0.3)

# Top-right — Release confidence bands
ax = axes[0, 1]
ax.fill_between(days, p5_rels, p95_rels, alpha=0.25, color='steelblue', label='5th–95th pct')
ax.plot(days, mean_rels, 'b-o', markersize=4, linewidth=1.8, label='Mean')
ax.plot(days, det_releases, 'o--', color='darkorange', markersize=4, linewidth=1.6,
        label='Deterministic')
ax.set_xlabel('Day')
ax.set_ylabel('Release (m³/s)')
ax.set_title('Release Schedule — Confidence Bands')
ax.set_xticks(days)
ax.legend(fontsize=8)
ax.grid(True, alpha=0.3)

# Bottom-left — Storage confidence bands
ax = axes[1, 0]
ax.fill_between(days, p5_stors, p95_stors, alpha=0.25, color='steelblue', label='5th–95th pct')
ax.plot(days, mean_stors, 'b-o', markersize=4, linewidth=1.8, label='Mean')
ax.plot(days, det_storages, 'o--', color='darkorange', markersize=4, linewidth=1.6,
        label='Deterministic')
ax.set_xlabel('Day')
ax.set_ylabel('Storage (m³)')
ax.set_title('Storage Trajectory — Confidence Bands')
ax.set_xticks(days)
ax.yaxis.set_major_formatter(
    plt.FuncFormatter(lambda x, _: f'{x/1_000_000:.2f}M')
)
ax.legend(fontsize=8)
ax.grid(True, alpha=0.3)

# Bottom-right — Summary text box
ax = axes[1, 1]
ax.axis('off')
summary_text = (
    "SUMMARY STATISTICS\n"
    "─────────────────────────────────\n"
    f"Successful scenarios  {n_ok:>5} / {N_SCENARIOS}\n"
    f"Failed scenarios      {n_failures:>5}\n"
    "\n"
    f"Mean revenue    ${mean_rev:>12,.2f}\n"
    f"Std deviation   ${std_rev:>12,.2f}\n"
    f"Minimum         ${min_rev:>12,.2f}\n"
    f"Maximum         ${max_rev:>12,.2f}\n"
    f"Median          ${med_rev:>12,.2f}\n"
    "\n"
    f"Deterministic   ${det_revenue:>12,.2f}\n"
    f"Within ±5%     {within_5pct:>11.1f}%\n"
    f"CoV (std/mean) {std_rev/mean_rev*100:>10.2f}%\n"
)
ax.text(
    0.05, 0.95, summary_text,
    transform=ax.transAxes, fontsize=9.5,
    verticalalignment='top', fontfamily='monospace',
    bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.85),
)

plt.tight_layout()
png_path = os.path.join(OUTDIR, "uncertainty_analysis.png")
plt.savefig(png_path, dpi=150)
plt.close()
print(f"Plot saved  -> {png_path}")

# ---------------------------------------------------------------------------
# Text report
# ---------------------------------------------------------------------------

if within_5pct >= 80:
    robustness_verdict = f"ROBUST — {within_5pct:.1f}% of scenarios fall within ±5% of the deterministic revenue."
    robustness_detail = (
        "   The deterministic SLSQP solution is highly robust to ±20% inflow forecast\n"
        "   errors. This is expected: hydropower revenue depends on release decisions, not\n"
        "   inflow directly. The optimizer adapts storage-constraint feasibility to each\n"
        "   scenario and converges to near-identical release schedules in most cases."
    )
elif within_5pct >= 50:
    robustness_verdict = f"MODERATELY ROBUST — {within_5pct:.1f}% of scenarios fall within ±5%."
    robustness_detail = (
        "   The deterministic solution has moderate sensitivity to inflow uncertainty.\n"
        "   Operational decisions should account for forecast error; consider scenario-based\n"
        "   planning or stochastic optimization for high-stakes releases."
    )
else:
    robustness_verdict = f"SENSITIVE — only {within_5pct:.1f}% of scenarios fall within ±5%."
    robustness_detail = (
        "   The deterministic solution is sensitive to inflow forecast errors.\n"
        "   Robust or stochastic optimization is strongly recommended before deployment."
    )

report_sections = [
    "=" * 62,
    "UNCERTAINTY ANALYSIS REPORT",
    "Experiment 3: Reservoir Dispatch — Optional Extension",
    "=" * 62,
    "",
    "1. METHODOLOGY",
    "   Technique      : Monte Carlo Simulation",
    f"   Scenarios      : {N_SCENARIOS}",
    f"   Perturbation   : ±{int(PERTURBATION*100)}% uniform on each day's inflow independently",
    "   Model          : I_t' = I_t × U(0.80, 1.20)  for t = 1..7",
    f"   Base inflow    : {[int(v) for v in BASE_INFLOW]} m³/s",
    "   Optimizer      : linprog / HiGHS LP solver (mathematically equivalent to SLSQP",
    "                    for this linear program; SLSQP fails on LP-degenerate vertices)",
    "   Random seed    : 42 (fully reproducible)",
    "",
    "2. SUMMARY STATISTICS",
    f"   Successful scenarios : {n_ok} / {N_SCENARIOS}",
    f"   Failed scenarios     : {n_failures}",
    f"   Mean revenue         : ${mean_rev:,.2f}",
    f"   Std deviation        : ${std_rev:,.2f}",
    f"   Minimum revenue      : ${min_rev:,.2f}",
    f"   Maximum revenue      : ${max_rev:,.2f}",
    f"   Median revenue       : ${med_rev:,.2f}",
    f"   Coeff of Variation   : {std_rev/mean_rev*100:.2f}%",
    "",
    "3. DETERMINISTIC COMPARISON",
    f"   Deterministic revenue : ${det_revenue:,.2f}",
    f"   Scenarios within ±5%  : {within_5pct:.1f}%",
    "",
    "4. ROBUSTNESS ASSESSMENT",
    f"   {robustness_verdict}",
    "",
    robustness_detail,
]

if n_failures > 0:
    report_sections += [
        "",
        "5. FAILED / INFEASIBLE SCENARIOS",
        f"   Count : {n_failures} out of {N_SCENARIOS} scenarios failed to converge.",
        "   Cause : Extreme inflow perturbations can shift the mass-balance trajectory",
        "           outside the feasible storage window [V_min, V_max], making the",
        "           constraint set infeasible or ill-conditioned for SLSQP.",
        "   Action: Failed scenarios are excluded from all statistics above.",
    ]

report_sections.append("\n" + "=" * 62)
report = "\n".join(report_sections)

txt_path = os.path.join(OUTDIR, "uncertainty_report.txt")
with open(txt_path, 'w', encoding='utf-8') as f:
    f.write(report + "\n")
print(f"Report saved -> {txt_path}")
print()
print(report)
