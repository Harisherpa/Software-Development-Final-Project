"""
interactive_plot.py
Experiment 2 optional extension: Interactive SCS-CN runoff explorer.

Controls:
  - Slider: Rainfall P (0–150 mm)
  - Slider: Curve Number CN (1–100)
  - Radio buttons: AMC class (I / II / III)

Left panel  — bar chart of P, Ia, S, Q with numeric labels
Right panel — full rainfall-runoff curve for current CN + current-point marker
"""

import sys
import os

# Allow running from any directory
sys.path.insert(0, os.path.dirname(__file__))

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.widgets import Slider, RadioButtons

from scscn_runoff import calculate_runoff, adjust_cn_for_amc

# ── initial parameter values ────────────────────────────────────────────────
INIT_P  = 50.0
INIT_CN = 80.0
INIT_AMC = "II"

P_MAX  = 150.0
CN_MIN = 1.0
CN_MAX = 100.0

AMC_LABELS = ("I (dry)", "II (normal)", "III (wet)")
AMC_KEYS   = ("I", "II", "III")

# ── colour palette ───────────────────────────────────────────────────────────
C_P  = "#4C72B0"   # total rainfall
C_IA = "#DD8452"   # initial abstraction
C_S  = "#55A868"   # storage / retention
C_Q  = "#C44E52"   # runoff
C_CURVE = "#4C72B0"
C_MARKER = "#C44E52"
C_REF  = "#AAAAAA"


def _compute(P: float, CN_II: float, amc: str) -> dict:
    """Return all derived quantities for the current slider state."""
    CN_adj = adjust_cn_for_amc(CN_II, amc)
    if CN_adj >= 100:
        S  = 0.0
        Ia = 0.0
    else:
        S  = (25400.0 / CN_adj) - 254.0
        Ia = 0.2 * S
    Q = calculate_runoff(P, CN_adj)
    return dict(P=P, CN_II=CN_II, CN_adj=CN_adj, S=S, Ia=Ia, Q=Q)


def _make_curve(CN_II: float, amc: str) -> tuple[np.ndarray, np.ndarray]:
    """Full rainfall-runoff curve for P in [0, P_MAX]."""
    ps = np.linspace(0, P_MAX, 300)
    CN_adj = adjust_cn_for_amc(CN_II, amc)
    qs = np.array([calculate_runoff(p, CN_adj) for p in ps])
    return ps, qs


# ── figure layout ────────────────────────────────────────────────────────────
fig = plt.figure(figsize=(13, 7))
fig.patch.set_facecolor("#F5F5F5")
fig.suptitle("SCS-CN Runoff Explorer", fontsize=14, fontweight="bold", y=0.97)

# axes positions: [left, bottom, width, height]
ax_left  = fig.add_axes([0.06, 0.28, 0.38, 0.60])
ax_right = fig.add_axes([0.56, 0.28, 0.40, 0.60])

# widget axes
ax_slider_p  = fig.add_axes([0.12, 0.14, 0.35, 0.030])
ax_slider_cn = fig.add_axes([0.12, 0.08, 0.35, 0.030])
ax_radio     = fig.add_axes([0.60, 0.04, 0.18, 0.16])

ax_left.set_facecolor("#FFFFFF")
ax_right.set_facecolor("#FFFFFF")

# ── widgets ──────────────────────────────────────────────────────────────────
slider_p  = Slider(ax_slider_p,  "Rainfall P (mm)",   0,      P_MAX,  valinit=INIT_P,  valstep=0.5,  color=C_P)
slider_cn = Slider(ax_slider_cn, "Curve Number CN",   CN_MIN, CN_MAX, valinit=INIT_CN, valstep=1.0,  color=C_S)

# Style the slider track edges to match their fill colour
for sl, col in ((slider_p, C_P), (slider_cn, C_S)):
    sl.poly.set_edgecolor(col)

# activecolor = bright fill for the selected radio circle
radio = RadioButtons(ax_radio, AMC_LABELS, active=1, activecolor="#E84040")

ax_radio.set_title("AMC class", fontsize=9, pad=4)

# Short description of each AMC class, placed just right of the radio box
fig.text(0.795, 0.175, "I  = dry soil before storm",  fontsize=7.5, va="top", color="#555555")
fig.text(0.795, 0.135, "II = average conditions",     fontsize=7.5, va="top", color="#555555")
fig.text(0.795, 0.095, "III = wet soil before storm", fontsize=7.5, va="top", color="#555555")

# Explanation of AMC effect on CN




# ── drawing helpers ───────────────────────────────────────────────────────────

def _draw_left(ax, d: dict) -> None:
    ax.cla()
    ax.set_facecolor("#FFFFFF")

    labels  = ["P\n(Rainfall)", "Ia\n(Init. Abs.)", "S\n(Retention)", "Q\n(Runoff)"]
    values  = [d["P"], d["Ia"], d["S"], d["Q"]]
    colors  = [C_P, C_IA, C_S, C_Q]
    x       = np.arange(len(labels))

    bars = ax.bar(x, values, color=colors, width=0.55, edgecolor="white", linewidth=0.8)

    # value labels on bars
    for bar, val in zip(bars, values):
        ypos = bar.get_height() + 0.5
        ax.text(bar.get_x() + bar.get_width() / 2, ypos,
                f"{val:.1f} mm", ha="center", va="bottom", fontsize=9, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylabel("Depth (mm)", fontsize=9)
    ax.set_ylim(0, max(max(values) * 1.25, 10))
    ax.set_title(
        f"Runoff Breakdown\nCN_II={d['CN_II']:.0f}  →  CN_adj={d['CN_adj']:.1f}",
        fontsize=10
    )
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.spines[["top", "right"]].set_visible(False)

    # legend patch for Q/P ratio
    if d["P"] > 0:
        ratio = d["Q"] / d["P"] * 100
        ax.text(0.97, 0.96, f"Q/P = {ratio:.1f}%",
                transform=ax.transAxes, ha="right", va="top",
                fontsize=9, color=C_Q,
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=C_Q, alpha=0.8))


def _draw_right(ax, d: dict, amc: str) -> None:
    ax.cla()
    ax.set_facecolor("#FFFFFF")

    ps, qs = _make_curve(d["CN_II"], amc)

    # Q = P reference line
    ax.plot([0, P_MAX], [0, P_MAX], "--", color=C_REF, linewidth=1.2,
            label="Q = P (100% runoff)")

    # rainfall-runoff curve
    ax.plot(ps, qs, color=C_CURVE, linewidth=2.0,
            label=f"SCS-CN curve (CN_adj={d['CN_adj']:.1f})")

    # current point marker
    ax.plot(d["P"], d["Q"], "o", color=C_MARKER, markersize=10, zorder=5,
            label=f"Current point: P={d['P']:.1f} mm, Q={d['Q']:.1f} mm")

    # annotate the marker
    ax.annotate(
        f"  P={d['P']:.1f} mm\n  Q={d['Q']:.1f} mm",
        xy=(d["P"], d["Q"]),
        xytext=(d["P"] + 6, d["Q"] + 4),
        fontsize=8, color=C_MARKER,
        arrowprops=dict(arrowstyle="->", color=C_MARKER, lw=0.8),
    )

    ax.set_xlim(0, P_MAX)
    ax.set_ylim(0, P_MAX)
    ax.set_xlabel("Rainfall P (mm)", fontsize=9)
    ax.set_ylabel("Runoff Q (mm)", fontsize=9)
    ax.set_title("Rainfall–Runoff Curve", fontsize=10)
    ax.legend(fontsize=8, loc="upper left")
    ax.grid(linestyle="--", alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)


# ── initial draw ─────────────────────────────────────────────────────────────
_state = _compute(INIT_P, INIT_CN, INIT_AMC)
_draw_left(ax_left, _state)
_draw_right(ax_right, _state, INIT_AMC)


# ── update callback ───────────────────────────────────────────────────────────
def _get_amc() -> str:
    idx = radio.value_selected
    return AMC_KEYS[AMC_LABELS.index(idx)]


def _update(_=None) -> None:
    P    = slider_p.val
    CN   = slider_cn.val
    amc  = _get_amc()
    d    = _compute(P, CN, amc)
    _draw_left(ax_left, d)
    _draw_right(ax_right, d, amc)
    fig.canvas.draw_idle()


slider_p.on_changed(_update)
slider_cn.on_changed(_update)
radio.on_clicked(_update)

plt.show()
