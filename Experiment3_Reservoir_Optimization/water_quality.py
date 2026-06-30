"""
Experiment 3 — Extension 3: Water Quality Constraints
Dissolved oxygen (DO) constraint raises Q_min on drought peak days (4–5).
Generates: water_quality_analysis.txt

Run:  python Experiment3_Reservoir_Optimization/water_quality.py
"""

import os
import sys

from scipy.optimize import minimize

# Make reservoir_optimize importable regardless of working directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from reservoir_optimize import (
    INFLOW, DT, V_MIN, V_MAX, Q_ECO, Q_MAX, HYDRO_FACTOR,
    compute_storage, objective, revenue, _make_storage_constraints, DAYS,
)

BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Results")

DO_Q_MIN = 15.0    # m³/s minimum release on drought peak days
DO_DAYS  = (3, 4)  # zero-based day indices where DO constraint is active


def _run_base_opt():
    """Run the standard revenue optimisation (no side effects, no I/O)."""
    result = minimize(
        objective,
        x0=list(INFLOW),
        method='SLSQP',
        bounds=[(Q_ECO, Q_MAX)] * DAYS,
        constraints=_make_storage_constraints(),
        options={'ftol': 1e-9, 'maxiter': 1000},
    )
    return result.x, revenue(result.x)


def water_quality_optimization():
    """Apply DO-based Q_min increase on Days 4–5 (drought peak)."""
    # --- Baseline ---
    base_releases, base_rev = _run_base_opt()

    # --- Water-quality constrained run ---
    wq_bounds = [(Q_ECO, Q_MAX)] * DAYS
    for d in DO_DAYS:
        wq_bounds[d] = (DO_Q_MIN, Q_MAX)

    wq_result = minimize(
        objective,
        x0=list(INFLOW),
        method='SLSQP',
        bounds=wq_bounds,
        constraints=_make_storage_constraints(),
        options={'ftol': 1e-9, 'maxiter': 1000},
    )
    if not wq_result.success:
        print(f"[WARNING] WQ optimiser: {wq_result.message}")

    wq_releases  = wq_result.x
    wq_rev       = revenue(wq_releases)

    base_storage = compute_storage(base_releases)
    wq_storage   = compute_storage(wq_releases)

    cost  = base_rev - wq_rev
    pct   = cost / base_rev * 100
    do_ok = all(wq_releases[d] >= DO_Q_MIN - 1e-6 for d in DO_DAYS)

    # --- Report ---
    lines = []
    lines.append("=" * 65)
    lines.append("WATER QUALITY ANALYSIS — Extension 3")
    lines.append("Dissolved Oxygen (DO) Constraint Assessment")
    lines.append("=" * 65)

    lines.append("\n--- Constraint Description ---")
    lines.append("During the drought peak (Days 4–5), elevated water temperatures")
    lines.append("deplete dissolved oxygen. To protect downstream aquatic life,")
    lines.append("minimum release is raised from 10 m³/s to 15 m³/s on those days:")
    lines.append(f"  Standard Q_min        : {Q_ECO:.1f} m³/s  (Days 1, 2, 3, 6, 7)")
    lines.append(f"  DO-constrained Q_min  : {DO_Q_MIN:.1f} m³/s  (Days 4, 5 — drought peak)")

    lines.append("\n--- Daily Release Comparison ---")
    lines.append(f"  {'Day':>3}  {'Inflow':>8}  {'Base (m³/s)':>12}  {'WQ (m³/s)':>11}  {'Diff':>8}")
    lines.append("  " + "-" * 52)
    for t in range(DAYS):
        diff   = wq_releases[t] - base_releases[t]
        marker = "  <-- DO active" if t in DO_DAYS else ""
        lines.append(f"  {t+1:>3}  {INFLOW[t]:>8.1f}  {base_releases[t]:>12.4f}  "
                     f"{wq_releases[t]:>11.4f}  {diff:>+8.4f}{marker}")

    lines.append("\n--- End-of-Day Storage Trajectories ---")
    lines.append(f"  {'Day':>3}  {'Base (m³)':>14}  {'WQ (m³)':>12}")
    lines.append("  " + "-" * 34)
    for t in range(DAYS):
        lines.append(f"  {t+1:>3}  {base_storage[t]:>14,.0f}  {wq_storage[t]:>12,.0f}")

    lines.append("\n--- Revenue Comparison ---")
    lines.append(f"  Base optimisation revenue     : ${base_rev:>10,.2f}")
    lines.append(f"  WQ-constrained revenue        : ${wq_rev:>10,.2f}")
    lines.append(f"  Cost of compliance            : ${cost:>10,.2f}  ({pct:.2f}% reduction)")

    lines.append("\n--- DO Constraint Satisfaction ---")
    lines.append(f"  Overall: {'PASS' if do_ok else 'FAIL'}")
    for d in DO_DAYS:
        ok = wq_releases[d] >= DO_Q_MIN - 1e-6
        lines.append(f"    Day {d+1}: {wq_releases[d]:.4f} m³/s  (required >= {DO_Q_MIN} m³/s)  "
                     f"[{'PASS' if ok else 'FAIL'}]")

    lines.append("\n--- Interpretation ---")
    if cost < 1.0:
        lines.append("  The DO constraint has negligible cost. The base solution")
        lines.append(f"  already releases >= {DO_Q_MIN} m³/s on drought-peak days,")
        lines.append("  leaving no binding tightening to apply.")
    elif cost < 500:
        lines.append(f"  Low compliance cost (${cost:.2f}). The strategy is largely")
        lines.append("  unchanged; releasing 15 m³/s instead of 10 on Days 4–5")
        lines.append("  has only a small revenue impact.")
    else:
        lines.append(f"  Compliance costs ${cost:,.2f} ({pct:.2f}%), reflecting the")
        lines.append("  value of water held back for later high-price generation.")

    lines.append("\n" + "=" * 65)

    report = "\n".join(lines)
    print("\n" + report)

    txt_path = os.path.join(BASE_DIR, "water_quality_analysis.txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(report + "\n")
    print(f"\nWater quality report saved -> {txt_path}")

    return base_releases, wq_releases


if __name__ == "__main__":
    water_quality_optimization()
