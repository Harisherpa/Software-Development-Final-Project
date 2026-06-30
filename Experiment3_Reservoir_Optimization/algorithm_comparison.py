"""
Experiment 3 — Extension 4: Algorithm Comparison
SLSQP (native constraints) vs L-BFGS-B (exterior penalty method).
Generates: algorithm_comparison.png

Run:  python Experiment3_Reservoir_Optimization/algorithm_comparison.py
"""

import os
import sys
import time

import numpy as np
from scipy.optimize import minimize
import matplotlib.pyplot as plt

# Make reservoir_optimize importable regardless of working directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from reservoir_optimize import (
    INFLOW, PRICE, DT, V_MIN, V_MAX, Q_ECO, Q_MAX, HYDRO_FACTOR,
    compute_storage, objective, revenue, _make_storage_constraints, DAYS,
)

BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Results")

PENALTY_WEIGHT = 1e8   # exterior-penalty coefficient for storage violations


def _penalized_objective(releases):
    """Revenue objective + quadratic penalty for storage-bound violations.

    L-BFGS-B only handles box bounds. Storage constraints (V_min <= V_t <= V_max)
    are enforced here via an exterior penalty: λ·Σ[max(0, V_min-V)² + max(0, V-V_max)²].
    λ=1e8 makes violations prohibitively costly while staying numerically stable.
    """
    base    = objective(releases)
    vols    = compute_storage(releases)
    penalty = sum(
        max(0.0, V_MIN - v) ** 2 + max(0.0, v - V_MAX) ** 2
        for v in vols
    )
    return base + PENALTY_WEIGHT * penalty


def compare_algorithms():
    """SLSQP (native constraints) vs L-BFGS-B (penalty method)."""
    x0     = list(INFLOW)
    bounds = [(Q_ECO, Q_MAX)] * DAYS
    cons   = _make_storage_constraints()

    # --- SLSQP ---
    t0 = time.perf_counter()
    slsqp = minimize(
        objective, x0, method='SLSQP',
        bounds=bounds, constraints=cons,
        options={'ftol': 1e-9, 'maxiter': 1000},
    )
    slsqp_ms = (time.perf_counter() - t0) * 1000

    # --- L-BFGS-B with penalty ---
    t0 = time.perf_counter()
    lbfgsb = minimize(
        _penalized_objective, x0, method='L-BFGS-B',
        bounds=bounds,
        options={'ftol': 1e-15, 'gtol': 1e-9, 'maxiter': 5000},
    )
    lbfgsb_ms = (time.perf_counter() - t0) * 1000

    slsqp_rel  = slsqp.x
    lbfgsb_rel = lbfgsb.x

    slsqp_rev  = revenue(slsqp_rel)
    lbfgsb_rev = revenue(lbfgsb_rel)

    slsqp_vol  = compute_storage(slsqp_rel)
    lbfgsb_vol = compute_storage(lbfgsb_rel)

    def _storage_ok(vols):
        return all(V_MIN - 1.0 <= v <= V_MAX + 1.0 for v in vols)

    slsqp_ok  = _storage_ok(slsqp_vol)
    lbfgsb_ok = _storage_ok(lbfgsb_vol)

    slsqp_day_rev  = [q * DT * HYDRO_FACTOR * p for q, p in zip(slsqp_rel,  PRICE)]
    lbfgsb_day_rev = [q * DT * HYDRO_FACTOR * p for q, p in zip(lbfgsb_rel, PRICE)]

    def _convergence_label(result, vols, rels):
        if result.success:
            return "Yes"
        sol_ok = (
            all(V_MIN - 1.0 <= v <= V_MAX + 1.0 for v in vols) and
            all(Q_ECO - 1e-6 <= q <= Q_MAX + 1e-6 for q in rels)
        )
        return "Yes" if sol_ok else "No"

    slsqp_conv  = _convergence_label(slsqp,  slsqp_vol,  slsqp_rel)
    lbfgsb_conv = _convergence_label(lbfgsb, lbfgsb_vol, lbfgsb_rel)

    # --- Print table ---
    print("\n" + "=" * 58)
    print("ALGORITHM COMPARISON -- Extension 4")
    print("SLSQP (native constraints) vs L-BFGS-B (penalty method)")
    print("=" * 58)
    print(f"{'Metric':<30} {'SLSQP':>12}  {'L-BFGS-B':>12}")
    print("-" * 58)
    print(f"{'Total Revenue ($)':<30} {slsqp_rev:>12,.2f}  {lbfgsb_rev:>12,.2f}")
    print(f"{'Execution Time (ms)':<30} {slsqp_ms:>12.2f}  {lbfgsb_ms:>12.2f}")
    print(f"{'Iterations':<30} {slsqp.nit:>12}  {lbfgsb.nit:>12}")
    print(f"{'Storage Constraints':<30} "
          f"{'SATISFIED' if slsqp_ok else 'VIOLATED':>12}  "
          f"{'SATISFIED' if lbfgsb_ok else 'VIOLATED':>12}")
    print(f"{'Converged':<30} {slsqp_conv:>12}  {lbfgsb_conv:>12}")
    print("=" * 58)
    print(f"  SLSQP message  : {slsqp.message}")
    print(f"  L-BFGS-B message: {lbfgsb.message}")
    print("\nNote: L-BFGS-B does not support general inequality constraints.")
    print(f"Storage bounds are enforced via an exterior quadratic penalty (lambda={PENALTY_WEIGHT:.0e}).")

    # --- Plot (2×2) ---
    days  = np.arange(1, DAYS + 1)
    width = 0.35

    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    fig.suptitle(
        "Algorithm Comparison: SLSQP vs L-BFGS-B\n"
        "Reservoir Release Optimization",
        fontsize=12, fontweight='bold',
    )

    # Top-left: release schedules
    ax = axes[0, 0]
    ax.bar(days - width / 2, slsqp_rel,  width, label='SLSQP',    color='steelblue',  alpha=0.85)
    ax.bar(days + width / 2, lbfgsb_rel, width, label='L-BFGS-B', color='darkorange', alpha=0.85)
    ax.axhline(Q_ECO, color='red',   linestyle='--', linewidth=1.0, alpha=0.7,
               label=f'Q_min = {Q_ECO:.0f} m³/s')
    ax.axhline(Q_MAX, color='black', linestyle=':',  linewidth=0.8, alpha=0.5,
               label=f'Q_max = {Q_MAX:.0f} m³/s')
    ax.set_xlabel('Day')
    ax.set_ylabel('Release (m³/s)')
    ax.set_title('Release Schedules')
    ax.set_xticks(days)
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.3)

    # Top-right: storage trajectories
    ax = axes[0, 1]
    ax.plot(days, slsqp_vol,  'o-', color='steelblue',  label='SLSQP',    linewidth=2)
    ax.plot(days, lbfgsb_vol, 's-', color='darkorange', label='L-BFGS-B', linewidth=2)
    ax.axhline(V_MIN, color='red',   linestyle='--', linewidth=1.0, alpha=0.7,
               label=f'V_min = {V_MIN/1e3:.0f}k m³')
    ax.axhline(V_MAX, color='black', linestyle='--', linewidth=1.0, alpha=0.7,
               label=f'V_max = {V_MAX/1e6:.1f}M m³')
    ax.set_xlabel('Day')
    ax.set_ylabel('Storage (m³)')
    ax.set_title('Storage Trajectories')
    ax.set_xticks(days)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'{x/1e6:.2f}M'))
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.3)

    # Bottom-left: daily revenue
    ax = axes[1, 0]
    ax.bar(days - width / 2, slsqp_day_rev,  width, label='SLSQP',    color='steelblue',  alpha=0.85)
    ax.bar(days + width / 2, lbfgsb_day_rev, width, label='L-BFGS-B', color='darkorange', alpha=0.85)
    ax.set_xlabel('Day')
    ax.set_ylabel('Revenue ($)')
    ax.set_title('Daily Revenue')
    ax.set_xticks(days)
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.3)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'${x:,.0f}'))

    # Bottom-right: summary table as text
    ax = axes[1, 1]
    ax.axis('off')
    summary = (
        f"{'Metric':<26} {'SLSQP':>10}  {'L-BFGS-B':>10}\n"
        + "-" * 50 + "\n"
        + f"{'Total Revenue ($)':<26} {slsqp_rev:>10,.2f}  {lbfgsb_rev:>10,.2f}\n"
        + f"{'Execution Time (ms)':<26} {slsqp_ms:>10.2f}  {lbfgsb_ms:>10.2f}\n"
        + f"{'Iterations':<26} {slsqp.nit:>10d}  {lbfgsb.nit:>10d}\n"
        + f"{'Storage Constraints':<26} {'SATISFIED' if slsqp_ok else 'VIOLATED':>10}  {'SATISFIED' if lbfgsb_ok else 'VIOLATED':>10}\n"
        + f"{'Converged':<26} {slsqp_conv:>10}  {lbfgsb_conv:>10}\n"
        + "\n"
        + "L-BFGS-B: storage constraints\n"
        + f"handled via exterior penalty\n"
        + f"(λ = {PENALTY_WEIGHT:.0e}), since the solver\n"
        + "only natively supports box bounds."
    )
    ax.text(
        0.05, 0.95, summary,
        transform=ax.transAxes, fontsize=9,
        verticalalignment='top', fontfamily='monospace',
        bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.85),
    )
    ax.set_title('Summary Table')

    plt.tight_layout()
    png_path = os.path.join(BASE_DIR, "algorithm_comparison.png")
    plt.savefig(png_path, dpi=150)
    plt.close()
    print(f"\nAlgorithm comparison plot saved -> {png_path}")


if __name__ == "__main__":
    compare_algorithms()
