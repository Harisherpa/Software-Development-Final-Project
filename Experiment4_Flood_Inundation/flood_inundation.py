# flood_inundation.py
# Experiment 4: Flood Inundation Analysis (DEM-based)
#
# A synthetic Digital Elevation Model (DEM) is generated, then flooded at
# rising water levels under two models:
#   - Bathtub:       a cell floods if its elevation is below the water level.
#   - Flood routing: a cell floods only if it is below the water level AND
#                    connected to the north-edge water source (an advancing
#                    flood front; isolated basins stay dry).
# Buildings act as barriers. Flood extent, inundation depth, flooded-area curve,
# a rising-water GIF, and flood volume are produced for each model into its own
# output sub-folder, and physical correctness is validated.
#
# Libraries: numpy + matplotlib only. Python 3.10+.

import os

import numpy as np
import matplotlib

matplotlib.use("Agg")  # non-interactive backend — safe for headless runs
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Patch

# --- Module-level constants -------------------------------------------------
# Anchor all outputs to this script's own folder, so files land in
# Experiment4_Flood_Inundation/ no matter which directory the script is run from.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GRID_SIZE = 100          # DEM is GRID_SIZE x GRID_SIZE
ELEV_MIN = 30.0          # lowest allowed elevation (m)
ELEV_MAX = 80.0          # highest allowed elevation (m)
SEED = 42                # reproducible terrain
DEM_PATH = os.path.join(BASE_DIR, "dem_data.npy")

# Buildings act as flood barriers: cells under a footprint never flood.
N_BUILDINGS = 20         # number of building footprints
BUILDING_SIZE = (2, 5)   # side length range in cells (height/width drawn separately)
BUILDING_SEED = 7        # reproducible building layout (separate from terrain SEED)

# Overlay colors reused across all visualizations.
FLOOD_COLOR = (0.0, 0.3, 0.9)   # blue
BUILDING_COLOR = (0.9, 0.2, 0.2)  # red

# Spatial resolution: each DEM cell represents CELL_SIZE_M x CELL_SIZE_M metres
# (USGS SRTM-like). Used to convert inundation depth into a water volume.
CELL_SIZE_M = 30.0
CELL_AREA_M2 = CELL_SIZE_M ** 2  # 900 m^2 per cell

# Output sub-folders for the two flooding models.
BATHTUB_DIR = os.path.join(BASE_DIR, "results_bathtub")
ROUTING_DIR = os.path.join(BASE_DIR, "results_routing")


def _gaussian_smooth_2d(arr: np.ndarray, sigma: float = 3.0) -> np.ndarray:
    """Smooth a 2-D array with a separable Gaussian kernel (pure numpy).

    A 2-D Gaussian blur factorises into two 1-D convolutions (rows then
    columns), so no scipy is needed.
    """
    radius = int(3 * sigma)
    x = np.arange(-radius, radius + 1)
    kernel = np.exp(-(x ** 2) / (2.0 * sigma ** 2))
    kernel /= kernel.sum()

    # Convolve every row, then every column, with edge padding via 'same'.
    smoothed = np.apply_along_axis(
        lambda row: np.convolve(row, kernel, mode="same"), axis=1, arr=arr
    )
    smoothed = np.apply_along_axis(
        lambda col: np.convolve(col, kernel, mode="same"), axis=0, arr=smoothed
    )
    return smoothed


def load_or_generate_dem(filepath: str = DEM_PATH) -> np.ndarray:
    """Load a DEM from disk, or generate and save a synthetic one.

    The synthetic terrain combines a SW-to-NE slope gradient with smoothed
    Gaussian noise to mimic a natural hillside, then is clipped to the
    [ELEV_MIN, ELEV_MAX] range and stretched so its extremes hit those bounds
    exactly (so the physical-validation edge cases are well defined).
    """
    if filepath and os.path.exists(filepath):
        return np.load(filepath)

    rng = np.random.default_rng(SEED)

    # Slope gradient: rises from 30 m (top rows) toward ~70 m (bottom rows),
    # broadcast across all columns. This guarantees low-lying cells exist.
    gradient = np.linspace(ELEV_MIN, 70.0, GRID_SIZE)[:, np.newaxis]
    gradient = np.broadcast_to(gradient, (GRID_SIZE, GRID_SIZE))

    # Smoothed noise (+-~5 m) to create ridges and basins.
    raw_noise = rng.normal(0.0, 5.0, size=(GRID_SIZE, GRID_SIZE))
    smooth_noise = _gaussian_smooth_2d(raw_noise, sigma=3.0)
    # Re-scale the smoothed noise back to a meaningful amplitude (smoothing
    # shrinks the standard deviation).
    smooth_noise *= 5.0 / smooth_noise.std()

    dem = gradient + smooth_noise

    # Stretch to fill [ELEV_MIN, ELEV_MAX] exactly, then clip for safety.
    dem = (dem - dem.min()) / (dem.max() - dem.min())
    dem = ELEV_MIN + dem * (ELEV_MAX - ELEV_MIN)
    dem = np.clip(dem, ELEV_MIN, ELEV_MAX)

    np.save(filepath, dem)
    return dem


def generate_buildings(shape, n: int = N_BUILDINGS,
                       size_range=BUILDING_SIZE, seed: int = BUILDING_SEED):
    """Place ``n`` random rectangular building footprints on a grid of ``shape``.

    Returns a boolean mask (True where a building sits). Footprints are
    axis-aligned rectangles whose height and width are drawn independently from
    ``size_range`` (inclusive), so most buildings are oblong rather than square
    (some may still come out square by chance) for a more realistic look. A
    dedicated RNG seed keeps the layout reproducible and independent of the
    terrain generation.
    """
    rng = np.random.default_rng(seed)
    buildings = np.zeros(shape, dtype=bool)
    rows, cols = shape
    for _ in range(n):
        h = int(rng.integers(size_range[0], size_range[1] + 1))  # height (rows)
        w = int(rng.integers(size_range[0], size_range[1] + 1))  # width (cols)
        r = int(rng.integers(0, rows - h))
        c = int(rng.integers(0, cols - w))
        buildings[r:r + h, c:c + w] = True
    return buildings


def calculate_flood(dem: np.ndarray, water_level: float, buildings=None):
    """Calculate flood inundation for a given water level.

    A cell floods if its elevation is below ``water_level``. If a ``buildings``
    mask is supplied, cells under a building footprint act as barriers and never
    flood, regardless of water level.

    Returns:
        flooded_mask: boolean array (True where flooded)
        depth_array:  float array (water_level - elevation where flooded, else 0)
        percentage:   float (flooded cells / total cells * 100)
    """
    flooded_mask = dem < water_level
    if buildings is not None:
        flooded_mask &= ~buildings
    depth_array = np.where(flooded_mask, water_level - dem, 0.0)
    percentage = flooded_mask.sum() / flooded_mask.size * 100.0
    return flooded_mask, depth_array, percentage


def calculate_flood_routing(dem: np.ndarray, water_level: float, buildings=None):
    """Connected ('flood routing') inundation: water enters from the north edge.

    Unlike the bathtub model (``calculate_flood``), a cell floods only if it is
    below ``water_level`` **and** connected — via 4-directional adjacency through
    other below-level, non-building cells — to a flooded cell on the north edge
    (row 0). Water therefore spreads inland from the top like an advancing flood
    front; isolated low-lying basins behind higher ground stay dry.

    Returns the same triple as ``calculate_flood``:
        flooded_mask, depth_array, percentage.
    """
    # Cells the water is physically allowed to occupy.
    passable = dem < water_level
    if buildings is not None:
        passable &= ~buildings

    rows, cols = dem.shape
    flooded_mask = np.zeros_like(passable, dtype=bool)

    # Seeds: passable cells on the north edge (row 0).
    stack = [(0, c) for c in range(cols) if passable[0, c]]
    for r, c in stack:
        flooded_mask[r, c] = True

    # Iterative flood-fill (4-connectivity) to avoid deep recursion.
    while stack:
        r, c = stack.pop()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols \
                    and passable[nr, nc] and not flooded_mask[nr, nc]:
                flooded_mask[nr, nc] = True
                stack.append((nr, nc))

    depth_array = np.where(flooded_mask, water_level - dem, 0.0)
    percentage = flooded_mask.sum() / flooded_mask.size * 100.0
    return flooded_mask, depth_array, percentage


def calculate_flood_volume(depth_array: np.ndarray,
                           cell_area: float = CELL_AREA_M2) -> float:
    """Total water volume (m^3) = sum of inundation depths x cell area.

    For display the result is divided by 1e6 and labelled hm³ (cubic hectometre,
    the SI-correct unit for one million m³: 1 hm³ = (100 m)³ = 1e6 m³).
    """
    return float(depth_array.sum() * cell_area)


def visualize_flood(dem: np.ndarray, water_level: float, output_path: str,
                    buildings=None, flood_fn=calculate_flood,
                    model_name: str = "Bathtub") -> None:
    """Render a 1x3 figure: DEM, flood overlay, and inundation depth.

    Subplot 1: original DEM (grayscale).
    Subplot 2: flood extent (blue) with building barriers (red) over the DEM.
    Subplot 3: inundation depth heatmap (Blues colormap).

    ``flood_fn`` selects the flooding model (``calculate_flood`` for the bathtub
    model, ``calculate_flood_routing`` for the connected model); ``model_name``
    only labels the title.
    """
    mask, depth, pct = flood_fn(dem, water_level, buildings)
    volume = calculate_flood_volume(depth)

    fig, axes = plt.subplots(1, 3, figsize=(15, 5))

    # --- Subplot 1: DEM elevation (grayscale) ---
    im0 = axes[0].imshow(dem, cmap="gray", origin="upper")
    axes[0].set_title("Digital Elevation Model")
    axes[0].set_xlabel("X (cells)")
    axes[0].set_ylabel("Y (cells)")
    cbar0 = fig.colorbar(im0, ax=axes[0], fraction=0.046, pad=0.04)
    cbar0.set_label("Elevation (m)")

    # --- Subplot 2: flood extent overlay (+ building barriers) ---
    axes[1].imshow(dem, cmap="gray", origin="upper")
    overlay = np.zeros((*dem.shape, 4))      # transparent RGBA
    overlay[mask] = [*FLOOD_COLOR, 0.55]     # semi-transparent blue
    if buildings is not None:
        overlay[buildings] = [*BUILDING_COLOR, 0.9]  # near-opaque red barriers
    axes[1].imshow(overlay, origin="upper")
    axes[1].set_title(f"Flood Extent ({pct:.1f}% flooded)")
    axes[1].set_xlabel("X (cells)")
    axes[1].set_ylabel("Y (cells)")
    legend_handles = [Patch(color=FLOOD_COLOR, label="Flooded")]
    if buildings is not None:
        legend_handles.append(Patch(color=BUILDING_COLOR, label="Buildings"))
    axes[1].legend(handles=legend_handles, loc="lower right", framealpha=0.9)

    # --- Subplot 3: inundation depth ---
    # Mask dry cells so they render as background, not depth 0.
    depth_display = np.ma.masked_where(~mask, depth)
    im2 = axes[2].imshow(depth_display, cmap="Blues", origin="upper")
    axes[2].set_title("Inundation Depth")
    axes[2].set_xlabel("X (cells)")
    axes[2].set_ylabel("Y (cells)")
    cbar2 = fig.colorbar(im2, ax=axes[2], fraction=0.046, pad=0.04)
    cbar2.set_label("Depth (m)")

    fig.suptitle(
        f"Flood Inundation ({model_name}) - Water Level {water_level:.0f} m  "
        f"({pct:.1f}% flooded, {volume / 1e6:.1f} hm³)",
        fontsize=14, fontweight="bold",
    )
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def simulate_rising_water(dem: np.ndarray, levels, output_path: str,
                          buildings=None, flood_fn=calculate_flood,
                          model_name: str = "Bathtub") -> list:
    """Simulate rising water levels; plot the curve and return percentages.

    ``flood_fn`` selects the flooding model; ``output_path`` is where the curve
    PNG is written; ``model_name`` labels the plot title.
    """
    percentages = [flood_fn(dem, float(lv), buildings)[2] for lv in levels]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(levels, percentages, marker="o", color="steelblue")
    ax.set_xlabel("Water Level (m)")
    ax.set_ylabel("Flooded Area (%)")
    ax.set_title(f"Rising Water Simulation ({model_name}): "
                 f"Water Level vs. Flooded Area")
    ax.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)

    return percentages


def animate_rising_water(dem: np.ndarray, levels, output_path: str,
                         buildings=None, flood_fn=calculate_flood,
                         model_name: str = "Bathtub") -> None:
    """Render an animated GIF of the flood extent as the water level rises.

    The DEM is drawn once as a grayscale background, with building barriers (if
    any) painted red once. A blue flood overlay and the title are redrawn for
    each level in ``levels``. ``flood_fn`` selects the flooding model so the
    animation matches the corresponding rising-water simulation.
    """
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.imshow(dem, cmap="gray", origin="upper")        # static background
    if buildings is not None:                          # static red barriers
        building_layer = np.zeros((*dem.shape, 4))
        building_layer[buildings] = [*BUILDING_COLOR, 0.9]
        ax.imshow(building_layer, origin="upper")
    flood_img = ax.imshow(np.zeros((*dem.shape, 4)), origin="upper")  # per-frame
    ax.set_xlabel("X (cells)")
    ax.set_ylabel("Y (cells)")
    title = ax.set_title("")

    def update(i):
        level = float(levels[i])
        mask, _, pct = flood_fn(dem, level, buildings)
        rgba = np.zeros((*dem.shape, 4))
        rgba[mask] = [*FLOOD_COLOR, 0.6]               # same blue as visualize_flood
        flood_img.set_data(rgba)
        title.set_text(f"Rising Water ({model_name}) - "
                       f"{level:.1f} m  ({pct:.1f}% flooded)")
        return flood_img, title

    anim = FuncAnimation(fig, update, frames=len(levels), interval=200, blit=False)
    anim.save(output_path, writer=PillowWriter(fps=5))
    plt.close(fig)


def validate_results(dem: np.ndarray, results: list, buildings=None,
                     flood_fn=calculate_flood, model_name: str = "Bathtub") -> bool:
    """Check the physical correctness of the simulation for a given model.

    Args:
        dem:       elevation array.
        results:   list of (water_level, percentage) pairs from the same model.
        buildings: optional barrier mask.
        flood_fn:  flooding model under test (bathtub or routing).
        model_name: label for the printed header.

    Checks are model-aware: depth/ceiling references come from the cells the
    model actually floods, so both bathtub and routing validate correctly.
    Prints PASS/FAIL for each of five checks and returns True if all pass.
    """
    failures: list[str] = []

    def check(label: str, cond: bool) -> None:
        print(f"  [{'PASS' if cond else 'FAIL'}] {label}")
        if not cond:
            failures.append(label)

    levels = [r[0] for r in results]
    pcts = [r[1] for r in results]

    # Lowest *floodable* elevation (a building may sit on the global minimum).
    floodable = dem if buildings is None else dem[~buildings]
    flood_min = float(floodable.min())

    print(f"\n=== Physical Validation ({model_name}) ===")

    # Check 1 - flooded area is monotonically non-decreasing.
    check(
        "Flooded area non-decreasing with water level",
        all(pcts[i] <= pcts[i + 1] for i in range(len(pcts) - 1)),
    )

    # Check 2 - max depth == water_level - (lowest elevation the model floods).
    # For bathtub that is the lowest floodable cell; for routing it is the lowest
    # cell actually reached by the flood front.
    mid_level = levels[len(levels) // 2]
    mask_mid, depth_mid, _ = flood_fn(dem, mid_level, buildings)
    if mask_mid.any():
        expected_max_depth = mid_level - float(dem[mask_mid].min())
        check(
            f"Max depth == water_level - min flooded elev. at {mid_level:.1f} m",
            np.isclose(depth_mid.max(), expected_max_depth, atol=1e-9),
        )
    else:
        check(f"Max depth check at {mid_level:.1f} m (no cells flooded)", True)

    # Check 3 - every percentage lies within [0, 100].
    check(
        "All percentages within [0, 100]",
        all(0.0 <= p <= 100.0 for p in pcts),
    )

    # Check 4 - percentage == 0 when water_level == lowest floodable elevation.
    _, _, pct_below = flood_fn(dem, flood_min, buildings)
    check(
        "Percentage == 0 when water_level == min floodable elevation",
        pct_below == 0.0,
    )

    # Check 5 - flooded set is a subset of the bathtub model and never exceeds
    # the bathtub ceiling (for bathtub this reduces to '== ceiling'; for routing
    # it confirms connectivity only ever removes cells, never adds them).
    high_level = float(dem.max()) + 0.001
    bath_mask, _, bath_pct = calculate_flood(dem, high_level, buildings)
    model_mask, _, model_pct = flood_fn(dem, high_level, buildings)
    subset_ok = bool((model_mask & ~bath_mask).sum() == 0) and model_pct <= bath_pct + 1e-9
    check(
        f"Flooded area within physical ceiling ({bath_pct:.1f}%) "
        f"when water_level > dem.max()  [model: {model_pct:.1f}%]",
        subset_ok,
    )

    if failures:
        print(f"\n{len(failures)} check(s) FAILED: {', '.join(failures)}")
    else:
        print("\nAll 5 checks passed.")
    return len(failures) == 0


def main() -> None:
    dem = load_or_generate_dem(DEM_PATH)
    print(f"DEM loaded: shape={dem.shape}, "
          f"min={dem.min():.1f}m, max={dem.max():.1f}m")

    # Building footprints act as flood barriers; reused across every output.
    buildings = generate_buildings(dem.shape)
    print(f"Buildings placed: {N_BUILDINGS} footprints, "
          f"{buildings.sum()} cells ({buildings.mean() * 100:.1f}% of grid)")

    levels = np.arange(40.0, 50.5, 0.5)

    # Run both flooding models; each writes its outputs to its own sub-folder.
    run_model(dem, buildings, levels, calculate_flood,
              "Bathtub", BATHTUB_DIR)
    run_model(dem, buildings, levels, calculate_flood_routing,
              "Flood Routing", ROUTING_DIR)

    print("\nAll outputs saved under results_bathtub/ and results_routing/. "
          "Experiment 4 complete.")


def run_model(dem, buildings, levels, flood_fn, model_name, out_dir) -> None:
    """Generate every deliverable for one flooding model into ``out_dir``."""
    os.makedirs(out_dir, exist_ok=True)
    print(f"\n========== Model: {model_name} ==========")

    # Part 3 - static flood maps at the two target water levels (+ volumes).
    for lv in (40.0, 50.0):
        visualize_flood(dem, lv, os.path.join(out_dir, f"flood_extent_{int(lv)}m.png"),
                        buildings, flood_fn, model_name)
        _, depth, pct = flood_fn(dem, lv, buildings)
        vol = calculate_flood_volume(depth)
        print(f"  {lv:.0f} m: {pct:5.1f}% flooded | "
              f"volume = {vol:,.0f} m3 ({vol / 1e6:.1f} hm3)")

    # Part 4 - dynamic rising-water simulation + curve.
    percentages = simulate_rising_water(
        dem, levels, os.path.join(out_dir, "flood_curve.png"),
        buildings, flood_fn, model_name)

    # Part 4b - animated GIF.
    animate_rising_water(dem, levels, os.path.join(out_dir, "flood_rising.gif"),
                         buildings, flood_fn, model_name)

    # Part 5 - physical validation.
    results = list(zip(levels, percentages))
    validate_results(dem, results, buildings, flood_fn, model_name)

    # Explicit monotonic assertion required by the spec.
    assert all(
        percentages[i] <= percentages[i + 1]
        for i in range(len(percentages) - 1)
    ), f"{model_name}: flood percentages not monotonically non-decreasing"
    print("Monotonic assertion: PASS")


if __name__ == "__main__":
    main()
