# sensitivity_analysis.py
# Experiment 2: Sensitivity analysis for SCS-CN method

import os
import matplotlib
matplotlib.use("Agg")  # non-interactive backend — safe for headless runs
import numpy as np
import matplotlib.pyplot as plt
from scscn_runoff import calculate_runoff, adjust_cn_for_amc

CN_VALUES = [60, 70, 80, 90, 95, 100]
FIXED_P = 50.0  # mm

# --- Plot 1: CN vs Q at fixed P=50mm ---
q_at_fixed_p = [calculate_runoff(FIXED_P, cn) for cn in CN_VALUES]

# --- Plot 2: Rainfall vs Runoff curves for each CN ---
p_range = np.linspace(0, 100, 300)
runoff_curves = {
    cn: np.array([calculate_runoff(float(p), cn) for p in p_range])
    for cn in CN_VALUES
}

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
fig.suptitle("SCS-CN Runoff Sensitivity Analysis", fontsize=14, fontweight="bold")

# Plot 1
ax1.plot(CN_VALUES, q_at_fixed_p, marker="o", color="steelblue", linewidth=2, markersize=7)
for cn, q in zip(CN_VALUES, q_at_fixed_p):
    ax1.annotate(f"{q:.1f}", (cn, q), textcoords="offset points", xytext=(0, 8),
                 ha="center", fontsize=9)
ax1.set_xlabel("Curve Number (CN)")
ax1.set_ylabel("Runoff Depth Q (mm)")
ax1.set_title(f"CN Sensitivity at Fixed P = {FIXED_P:.0f} mm")
ax1.set_xticks(CN_VALUES)
ax1.grid(True, linestyle="--", alpha=0.5)

# Plot 2
colors = plt.cm.plasma(np.linspace(0.1, 0.9, len(CN_VALUES)))
for cn, color in zip(CN_VALUES, colors):
    ax2.plot(p_range, runoff_curves[cn], label=f"CN = {cn}", color=color, linewidth=2)
ax2.plot(p_range, p_range, "k--", linewidth=1, alpha=0.4, label="Q = P (max)")
ax2.set_xlabel("Rainfall Depth P (mm)")
ax2.set_ylabel("Runoff Depth Q (mm)")
ax2.set_title("Rainfall vs Runoff for Different CN Values")
ax2.legend(loc="upper left", fontsize=9)
ax2.grid(True, linestyle="--", alpha=0.5)

plt.tight_layout()
output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Results", "runoff_comparison.png")
plt.savefig(output_path, dpi=150, bbox_inches="tight")
print(f"Saved: {output_path}")

# --- Observations ---
print("\nSensitivity observations:")
print(f"  Fixed P = {FIXED_P} mm")
for cn, q in zip(CN_VALUES, q_at_fixed_p):
    print(f"  CN={cn:3d} -> Q={q:5.2f} mm  ({q/FIXED_P*100:.1f}% of rainfall)")

print("\nKey findings:")
print("  1. Runoff increases non-linearly with CN; small CN changes at high CN")
print("     have a disproportionately large effect on Q.")
print("  2. At CN=60 (woods), less than 2% of 50mm rainfall becomes runoff.")
print("  3. At CN=100 (paved), 100% of rainfall becomes runoff with no abstraction.")
print("  4. The initial abstraction threshold (Ia) delays runoff onset for lower CN values.")

# ---------------------------------------------------------------------------
# AMC Comparison: P=50mm, CN_II in [60, 70, 80, 90], three moisture conditions
# ---------------------------------------------------------------------------
AMC_CN_VALUES = [60, 70, 80, 90]
AMC_P = 50.0
AMC_CONDITIONS = [
    ("I",   "dry",    "#4da6e8"),   # blue
    ("II",  "normal", "#2ca02c"),   # green
    ("III", "wet",    "#d62728"),   # red
]

x = np.arange(len(AMC_CN_VALUES))
bar_width = 0.25

fig_amc, ax_amc = plt.subplots(figsize=(9, 5))
fig_amc.suptitle("AMC Impact on Runoff (P = 50 mm)", fontsize=13, fontweight="bold")

for i, (amc_class, label, color) in enumerate(AMC_CONDITIONS):
    runoffs = [
        calculate_runoff(AMC_P, adjust_cn_for_amc(cn, amc_class))
        for cn in AMC_CN_VALUES
    ]
    bars = ax_amc.bar(x + i * bar_width, runoffs, bar_width,
                      label=f"AMC {amc_class} ({label})", color=color, alpha=0.85)
    for bar, val in zip(bars, runoffs):
        ax_amc.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3,
                    f"{val:.1f}", ha="center", va="bottom", fontsize=8)

ax_amc.set_xlabel("Base Curve Number (CN II)")
ax_amc.set_ylabel("Runoff Depth Q (mm)")
ax_amc.set_xticks(x + bar_width)
ax_amc.set_xticklabels([f"CN={cn}" for cn in AMC_CN_VALUES])
ax_amc.legend(loc="upper left")
ax_amc.grid(True, axis="y", linestyle="--", alpha=0.5)

plt.tight_layout()
amc_output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Results", "amc_comparison.png")
plt.savefig(amc_output_path, dpi=150, bbox_inches="tight")
print(f"\nSaved: {amc_output_path}")

print("\nAMC comparison (P = 50 mm):")
header = f"  {'CN_II':>5}  {'AMC I (dry)':>12}  {'AMC II (normal)':>16}  {'AMC III (wet)':>14}"
print(header)
for cn in AMC_CN_VALUES:
    cn1 = adjust_cn_for_amc(cn, "I")
    cn3 = adjust_cn_for_amc(cn, "III")
    q1  = calculate_runoff(AMC_P, cn1)
    q2  = calculate_runoff(AMC_P, cn)
    q3  = calculate_runoff(AMC_P, cn3)
    print(f"  {cn:>5}  {q1:>8.2f} mm    {q2:>8.2f} mm      {q3:>8.2f} mm")

