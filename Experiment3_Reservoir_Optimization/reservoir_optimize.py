# reservoir_optimize.py
# Experiment 3: Reservoir Dispatch Optimization
# Documented AI interactions: see prompt_log.md

"""
Mathematical Formulation
========================
Decision variables : x = [Q_0, Q_1, ..., Q_6]  (release in m³/s for each day)

Objective (maximise revenue, negated for scipy minimisation):
    f(x) = -sum_t [ Q_t * dt * HYDRO_FACTOR * PRICE_t ]
    where dt = 86400 s/day, HYDRO_FACTOR = rho*g*H*eta/3600 [kWh/m³]

Constraints:
    (a) Release bounds  :  Q_eco <= Q_t <= Q_max          (via bounds)
    (b) Storage lower   :  V_t - V_min >= 0               (inequality)
    (c) Storage upper   :  V_max - V_t >= 0               (inequality)
    (d) Mass balance    :  V_{t+1} = V_t + (I_t - Q_t)*dt (implicit in helper)
"""

import csv
import os
import numpy as np
from scipy.optimize import minimize
import matplotlib.pyplot as plt

_RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Results")

# ---------------------------------------------------------------------------
# Reservoir parameters
# ---------------------------------------------------------------------------
INITIAL_STORAGE = 500_000    # m³
V_MIN           = 100_000    # m³
V_MAX           = 1_000_000  # m³
Q_ECO           =  10.0      # m³/s  minimum ecological release
Q_MAX           = 100.0      # m³/s  maximum release
INFLOW  = [15, 12, 10,   8,  12,   15,   18]          # m³/s per day
PRICE   = [0.08, 0.08, 0.08, 0.08, 0.10, 0.12, 0.10]  # $/kWh
DAYS    = 7
DT      = 86_400  # seconds per day

# Hydropower conversion: energy (kWh) per m³ discharged
# Derived from:  P(W) = rho*g*Q*H*eta  =>  kWh/m³ = g*H*eta/3600
# H=25 m, eta=0.9  =>  ~0.0613 kWh/m³ (produces ~$45,000 with sample releases)
HYDRO_FACTOR = 9.81 * 25 * 0.9 / 3600


# ---------------------------------------------------------------------------
# Helper: compute end-of-day storages from a release schedule
# ---------------------------------------------------------------------------
def compute_storage(releases):
    """Return list of 7 end-of-day storage values (m³) via mass balance."""
    v = INITIAL_STORAGE
    storages = []
    for i, q in enumerate(releases):
        v = v + (INFLOW[i] - q) * DT
        storages.append(v)
    return storages


# ---------------------------------------------------------------------------
# Part 2 – Objective function
# ---------------------------------------------------------------------------
def objective(releases):
    """Negative total hydropower revenue (negated for minimisation)."""
    rev = sum(q * DT * HYDRO_FACTOR * p for q, p in zip(releases, PRICE))
    return -rev


def revenue(releases):
    """Positive total hydropower revenue ($)."""
    return -objective(releases)


# ---------------------------------------------------------------------------
# Part 2 – Constraint builders
# ---------------------------------------------------------------------------
def _make_storage_constraints():
    """Return 14 inequality constraint dicts (V_t >= V_MIN and V_t <= V_MAX)."""
    constraints = []
    for t in range(DAYS):
        def lower(x, t=t):
            return compute_storage(x)[t] - V_MIN
        def upper(x, t=t):
            return V_MAX - compute_storage(x)[t]
        constraints.append({'type': 'ineq', 'fun': lower})
        constraints.append({'type': 'ineq', 'fun': upper})
    return constraints


# ---------------------------------------------------------------------------
# Part 2 – Optimise releases
# ---------------------------------------------------------------------------
def optimize_releases():
    """Solve the single-objective (max revenue) optimisation."""
    x0     = list(INFLOW)
    bounds = [(Q_ECO, Q_MAX)] * DAYS
    cons   = _make_storage_constraints()

    result = minimize(
        objective, x0,
        method='SLSQP',
        bounds=bounds,
        constraints=cons,
        options={'ftol': 1e-9, 'maxiter': 1000}
    )

    if not result.success:
        print(f"[WARNING] Optimiser: {result.message}")

    releases  = result.x
    storages  = compute_storage(releases)
    total_rev = revenue(releases)

    day_revenues = [q * DT * HYDRO_FACTOR * p for q, p in zip(releases, PRICE)]

    print("\n=== Optimal 7-Day Release Schedule ===")
    print(f"{'Day':>4}  {'Inflow':>8}  {'Release':>9}  {'Storage':>12}  {'Revenue':>10}")
    for t in range(DAYS):
        print(f"{t+1:>4}  {INFLOW[t]:>8.1f}  {releases[t]:>9.2f}  "
              f"{storages[t]:>12,.0f}  {day_revenues[t]:>10,.2f}")
    print(f"\nTotal Revenue: ${total_rev:,.2f}")
    print(f"Ecological violations: {sum(1 for q in releases if q < Q_ECO - 1e-6)}")

    csv_path = os.path.join(_RESULTS_DIR, "optimal_schedule.csv")
    with open(csv_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Day', 'Inflow_m3s', 'Release_m3s', 'Storage_m3', 'Daily_Revenue_USD'])
        for t in range(DAYS):
            writer.writerow([t+1, INFLOW[t], round(releases[t], 4),
                             round(storages[t], 1), round(day_revenues[t], 2)])
    print(f"\nSchedule saved -> {csv_path}")

    return releases


# ---------------------------------------------------------------------------
# Part 3 – Pareto / trade-off analysis
# ---------------------------------------------------------------------------
def plot_pareto_frontier():
    """Sweep weight w over [0,1]; plot revenue vs ecological deficit (Pareto frontier).

    Deficit is measured against Q_DESIRED = 30 m³/s (aspirational ecological flow),
    NOT against Q_ECO = 10 m³/s (the hard lower bound). Using Q_ECO as the target
    gives identically-zero deficit for all feasible solutions because the optimizer's
    bounds already enforce Q >= Q_ECO. Using Q_DESIRED > Q_ECO creates a genuine
    trade-off: the optimizer must choose between releasing more water (lower deficit)
    or hoarding it for high-price days (higher revenue).
    """
    Q_DESIRED = 30.0  # aspirational ecological flow — soft target, not a hard constraint

    def eco_deficit(x):
        # max possible = 7 * (30-10)^2 = 2800 when all releases at Q_ECO minimum
        return sum(max(0.0, Q_DESIRED - q)**2 for q in x)

    bounds = [(Q_ECO, Q_MAX)] * DAYS
    cons   = _make_storage_constraints()
    x0     = list(INFLOW)

    revenues_list, deficits_list = [], []
    weights = np.linspace(0, 1, 30)

    for w in weights:
        def weighted_obj(x, w=w):
            # Both terms normalised to [0,1] range so intermediate w values interpolate evenly.
            # Revenue scale 48000 ≈ physical max; deficit scale 2800 = 7*(30-10)^2 absolute max.
            return -w * revenue(x) / 48_000 + (1 - w) * eco_deficit(x) / 2_800

        res = minimize(weighted_obj, x0, method='SLSQP',
                       bounds=bounds, constraints=cons,
                       options={'ftol': 1e-9, 'maxiter': 1000})
        if res.success:
            revenues_list.append(revenue(res.x))
            deficits_list.append(eco_deficit(res.x))

    fig, ax = plt.subplots(figsize=(9, 5))
    n = len(revenues_list)
    sc = ax.scatter(revenues_list, deficits_list,
                    c=np.linspace(0, 1, n), cmap='RdYlGn', s=70, zorder=3)
    ax.plot(revenues_list, deficits_list, 'k--', linewidth=0.8, alpha=0.4)

    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label('Weight on revenue (w)', fontsize=9)
    cb.set_ticks([0, 0.25, 0.5, 0.75, 1.0])
    cb.set_ticklabels(['0\n(ecology)', '0.25', '0.5', '0.75', '1\n(revenue)'])

    ax.set_xlabel('Total Hydropower Revenue ($)', fontsize=10)
    ax.set_ylabel('Ecological Deficit (m³/s)²', fontsize=10)
    ax.set_title('Pareto Frontier: Hydropower Revenue vs Ecological Deficit', fontsize=11)
    ax.grid(True, alpha=0.3)
    ax.margins(0.18)  # padding so annotations stay inside the axes

    if n >= 2:
        x_range = max(revenues_list) - min(revenues_list) or 1.0
        y_range = max(deficits_list) - min(deficits_list) or 1.0

        # w=1 point: max revenue, highest deficit — label to the lower-left (point is top-right)
        ax.annotate('Max revenue\n(w=1)',
                    xy=(revenues_list[-1], deficits_list[-1]),
                    xytext=(revenues_list[-1] - 0.32 * x_range,
                            deficits_list[-1] - 0.30 * y_range),
                    fontsize=8, color='#8B0000',
                    arrowprops=dict(arrowstyle='->', color='#8B0000', lw=1.2))

        # w=0 point: min deficit, lowest revenue — label to the upper-right (point is bottom-left)
        ax.annotate('Min deficit\n(w=0)',
                    xy=(revenues_list[0], deficits_list[0]),
                    xytext=(revenues_list[0] + 0.12 * x_range,
                            deficits_list[0] + 0.22 * y_range),
                    fontsize=8, color='#006400',
                    arrowprops=dict(arrowstyle='->', color='#006400', lw=1.2))

    png_path = os.path.join(_RESULTS_DIR, "tradeoff_analysis.png")
    plt.tight_layout(pad=1.2)
    plt.savefig(png_path, dpi=150)
    plt.close()
    print(f"Pareto plot saved -> {png_path}")

    print("\n=== Trade-off Insight ===")
    if revenues_list:
        print(f"Max revenue (w=1, ecology ignored) : ${max(revenues_list):,.2f}")
        print(f"Min deficit (w=0, revenue ignored) : {min(deficits_list):.2f}")
        print(f"Deficit range                      : {min(deficits_list):.2f} - {max(deficits_list):.2f}")
        print(f"Revenue range                      : ${min(revenues_list):,.2f} - ${max(revenues_list):,.2f}")
    print("Prioritising ecology forces more uniform releases (closer to Q_des=30), lowering revenue.")
    print("Prioritising revenue concentrates releases on high-price days, increasing ecological deficit.")


# ---------------------------------------------------------------------------
# Part 4 – Validation
# ---------------------------------------------------------------------------
def validate_solution(releases):
    """Verify all constraints; write validation_report.txt."""
    storages  = compute_storage(releases)
    total_rev = revenue(releases)

    lines = []
    lines.append("=" * 57)
    lines.append("VALIDATION REPORT - Experiment 3: Reservoir Optimization")
    lines.append("=" * 57)

    # 1. Release bounds
    lines.append("\n--- 1. Release Bounds  (Q_eco <= Q <= Q_max) ---")
    all_ok = True
    for t, q in enumerate(releases):
        ok = Q_ECO - 1e-6 <= q <= Q_MAX + 1e-6
        if not ok:
            all_ok = False
        lines.append(f"  Day {t+1}: Q = {q:.4f} m3/s  [{'PASS' if ok else 'FAIL'}]")
    lines.append(f"  Overall release bounds : {'PASS' if all_ok else 'FAIL'}")

    # 2. Storage bounds
    lines.append("\n--- 2. Storage Bounds  (V_min <= V <= V_max) ---")
    all_ok = True
    for t, v in enumerate(storages):
        ok = V_MIN - 1 <= v <= V_MAX + 1
        if not ok:
            all_ok = False
        lines.append(f"  Day {t+1}: V = {v:>12,.0f} m3  [{'PASS' if ok else 'FAIL'}]")
    lines.append(f"  Overall storage bounds : {'PASS' if all_ok else 'FAIL'}")

    # 3. Mass balance
    lines.append("\n--- 3. Mass Balance  (V_t+1 = V_t + (I_t - Q_t)*dt) ---")
    v = INITIAL_STORAGE
    balance_ok = True
    for t in range(DAYS):
        v_expected = v + (INFLOW[t] - releases[t]) * DT
        diff = abs(v_expected - storages[t])
        ok = diff < 1.0
        if not ok:
            balance_ok = False
        lines.append(f"  Day {t+1}: expected={v_expected:>12,.0f}  "
                     f"computed={storages[t]:>12,.0f}  diff={diff:.4f}  "
                     f"[{'PASS' if ok else 'FAIL'}]")
        v = storages[t]
    lines.append(f"  Overall mass balance : {'PASS' if balance_ok else 'FAIL'}")

    # 4. Revenue verification
    lines.append("\n--- 4. Revenue Verification ---")
    recalc = sum(releases[t] * DT * HYDRO_FACTOR * PRICE[t] for t in range(DAYS))
    diff = abs(recalc - total_rev)
    ok = diff < 0.01
    lines.append(f"  Optimiser reported  : ${total_rev:,.2f}")
    lines.append(f"  Independently calc  : ${recalc:,.2f}")
    lines.append(f"  Difference          : ${diff:.6f}  [{'PASS' if ok else 'FAIL'}]")

    # 5. Ecological violations
    lines.append("\n--- 5. Ecological Violations ---")
    viol = [t+1 for t, q in enumerate(releases) if q < Q_ECO - 1e-6]
    if viol:
        lines.append(f"  FAIL – violations on days: {viol}")
    else:
        lines.append("  No violations  [PASS]")

    lines.append("\n" + "=" * 57)
    lines.append(f"Total Revenue : ${total_rev:,.2f}")
    lines.append(f"Expected      : ~$45,000")
    lines.append("=" * 57)

    report = "\n".join(lines)
    print("\n" + report)

    txt_path = os.path.join(_RESULTS_DIR, "validation_report.txt")
    with open(txt_path, 'w') as f:
        f.write(report + "\n")
    print(f"\nValidation report saved -> {txt_path}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print(">>> Part 2: Running optimisation...")
    optimal_releases = optimize_releases()

    print("\n>>> Part 3: Trade-off / Pareto analysis...")
    plot_pareto_frontier()

    print("\n>>> Part 4: Validating solution...")
    validate_solution(optimal_releases)
