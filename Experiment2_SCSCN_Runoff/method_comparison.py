"""
Optional Extension: Compare SCS-CN with Rational Method

These methods produce fundamentally different outputs:
  - SCS-CN   -> runoff depth (mm), for a given total rainfall depth P
  - Rational -> peak flow (m^3/s), for a given rainfall intensity i

The comparison is conceptual: both methods encode land-use / soil characteristics
(via CN or C) and both show non-uniform runoff response to changing conditions,
but they are not numerically comparable.
"""

import os
import sys
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

# Import the SCS-CN formula from the main module (do not rewrite it).
sys.path.insert(0, os.path.dirname(__file__))
from scscn_runoff import calculate_runoff


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# CN-to-C lookup (SCS standard approximate mapping)
CN_TO_C = {60: 0.15, 70: 0.30, 80: 0.50, 90: 0.70, 95: 0.85, 100: 1.0}

# Curve Numbers used in the comparison (skipping 95 to keep both plots aligned)
CN_LIST = [60, 70, 80, 90, 100]
C_LIST  = [CN_TO_C[cn] for cn in CN_LIST]

AREA_KM2 = 1.0   # fixed catchment area for Rational Method


# ---------------------------------------------------------------------------
# Rational Method
# ---------------------------------------------------------------------------

def rational_method_peak_flow(C: float, i_mm_h: float, A_km2: float = AREA_KM2) -> float:
    """Return peak flow (m^3/s) using the Rational Method: Q = C * i * A / 3.6

    Unit derivation:
        i [mm/h] / 1000 -> [m/h]
        A [km^2] * 1e6  -> [m^2]
        product / 3600  -> [m^3/s]
        combined factor: / 3.6
    """
    return C * i_mm_h * A_km2 / 3.6


# ---------------------------------------------------------------------------
# Figure
# ---------------------------------------------------------------------------

def generate_figure(out_path: str) -> None:
    rainfall_range  = np.linspace(0, 150, 300)   # mm  for SCS-CN
    intensity_range = np.linspace(0, 150, 300)   # mm/h for Rational

    colors = ["#2196F3", "#4CAF50", "#FF9800", "#E91E63", "#9C27B0"]

    fig, (ax_scs, ax_rat) = plt.subplots(1, 2, figsize=(13, 6))
    fig.suptitle(
        "SCS-CN vs Rational Method — Two Approaches to Runoff Estimation",
        fontsize=13, fontweight="bold", y=1.01,
    )

    # ---- Left: SCS-CN -------------------------------------------------------
    for cn, color in zip(CN_LIST, colors):
        q_values = [calculate_runoff(p, cn) for p in rainfall_range]
        ax_scs.plot(rainfall_range, q_values, color=color, linewidth=2,
                    label=f"CN = {cn}")

    ax_scs.set_xlabel("Rainfall depth P (mm)", fontsize=11)
    ax_scs.set_ylabel("Runoff depth Q (mm)", fontsize=11)
    ax_scs.set_title("SCS-CN Method\n(Output: Runoff Depth, mm)", fontsize=11)
    ax_scs.set_xlim(0, 150)
    ax_scs.set_ylim(0)
    ax_scs.legend(title="Curve Number", fontsize=9)
    ax_scs.grid(True, alpha=0.3)
    ax_scs.annotate(
        "Non-linear\nThreshold at Ia = 0.2 S",
        xy=(30, 70), fontsize=9, color="#333333",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#FFF9C4", alpha=0.85),
    )

    # ---- Right: Rational Method ---------------------------------------------
    for cn, C, color in zip(CN_LIST, C_LIST, colors):
        q_peak = [rational_method_peak_flow(C, i) for i in intensity_range]
        ax_rat.plot(intensity_range, q_peak, color=color, linewidth=2,
                    label=f"C = {C:.2f}  (CN ≈ {cn})")

    ax_rat.set_xlabel("Rainfall intensity i (mm/h)", fontsize=11)
    ax_rat.set_ylabel("Peak flow Q_peak (m³/s)", fontsize=11)
    ax_rat.set_title(f"Rational Method\n(Output: Peak Flow, m³/s,  A = {AREA_KM2} km²)",
                     fontsize=11)
    ax_rat.set_xlim(0, 150)
    ax_rat.set_ylim(0)
    ax_rat.legend(title="Runoff coefficient C", fontsize=9)
    ax_rat.grid(True, alpha=0.3)
    ax_rat.annotate(
        "Linear — no threshold",
        xy=(30, ax_rat.get_ylim()[1] * 0.45 if ax_rat.get_ylim()[1] > 0 else 10),
        fontsize=9, color="#333333",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#E3F2FD", alpha=0.85),
        xycoords="data",
    )

    # ---- Shared note --------------------------------------------------------
    note = (
        "Note: These methods produce different physical quantities\n"
        "(runoff depth mm  vs  peak flow m³/s) — direct numerical\n"
        "comparison is not meaningful. The comparison is conceptual:\n"
        "both show how land use (CN / C) governs runoff response."
    )
    fig.text(
        0.5, -0.04, note, ha="center", va="top", fontsize=9,
        color="#555555",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="#F5F5F5",
                  edgecolor="#BDBDBD", alpha=0.9),
    )

    plt.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Summary table
# ---------------------------------------------------------------------------

COMPARISON_TABLE = [
    ("Output",               "Runoff depth (mm)",                  "Peak flow (m³/s)"),
    ("Input",                "Total rainfall depth P (mm)",        "Rainfall intensity i (mm/h)"),
    ("Land-use parameter",   "Curve Number CN (0–100)",            "Runoff coefficient C (0–1)"),
    ("Linearity",            "Non-linear (quadratic above Ia)",    "Linear (Q = C·i·A)"),
    ("Threshold",            "Yes — initial abstraction Ia=0.2S", "None"),
    ("Soil/AMC sensitivity", "Yes (CN adjustable for AMC)",        "No"),
    ("Best for",             "Event-based depth / volume",         "Peak discharge estimation"),
    ("Limitations",          "Needs calibrated CN; not time-based","Uniform intensity assumed;\nignores storage & timing"),
]

def print_summary_table() -> None:
    col_w = [22, 38, 38]
    sep   = "+" + "+".join("-" * (w + 2) for w in col_w) + "+"
    hdr   = ("| {:^{}} | {:^{}} | {:^{}} |".format(
             "Attribute", col_w[0],
             "SCS-CN Method", col_w[1],
             "Rational Method", col_w[2]))

    print()
    print("=" * (sum(col_w) + 10))
    print("  METHOD COMPARISON SUMMARY: SCS-CN  vs  Rational Method")
    print("=" * (sum(col_w) + 10))
    print(sep)
    print(hdr)
    print(sep.replace("-", "="))

    for attr, scs, rat in COMPARISON_TABLE:
        # handle multi-line cells gracefully
        scs_lines = scs.split("\n")
        rat_lines = rat.split("\n")
        n_lines   = max(len(scs_lines), len(rat_lines))
        scs_lines += [""] * (n_lines - len(scs_lines))
        rat_lines += [""] * (n_lines - len(rat_lines))
        attr_lines = [attr] + [""] * (n_lines - 1)

        for a, s, r in zip(attr_lines, scs_lines, rat_lines):
            print("| {:<{}} | {:<{}} | {:<{}} |".format(
                a, col_w[0], s, col_w[1], r, col_w[2]))
        print(sep)

    print()
    print("Key takeaway:")
    print("  SCS-CN captures the non-linear, threshold-driven nature of infiltration.")
    print("  The Rational Method is simpler but assumes linearity and ignores storage.")
    print("  Neither method replaces the other — choose based on your design objective.")
    print()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    out_path = os.path.join(os.path.dirname(__file__), "Results", "method_comparison.png")

    print("Generating method_comparison.png ...")
    generate_figure(out_path)
    print(f"Saved: {out_path}")

    print_summary_table()


if __name__ == "__main__":
    main()
