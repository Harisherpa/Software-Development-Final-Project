# Prompt Log - Experiment 4: Flood Inundation Analysis

This document records all AI (Claude) interactions during development.
**Model used throughout:** Claude (Sonnet 4.6 for planning, Opus 4.8 for implementation), via Claude Code.

---

## Prompt 1: Full Implementation Planning

**What I asked:**
> Plan the full implementation of Experiment 4: Flood Inundation Analysis (DEM-based) without writing any code yet. Build a Python flood inundation system using a synthetic DEM: generate a 100x100 DEM (30-80 m) combining a slope gradient with Gaussian noise; implement calculate_flood (mask, depth, percentage); visualize 40 m and 50 m flood maps as 1x3 subplots; run a dynamic simulation from 40-50 m in 0.5 m steps with a flooded-percentage curve; add validate_results with 5 physical checks. numpy + matplotlib only. Plan implementation order, edge cases, the terrain construction, and validation structure.

**Model:** Claude Sonnet 4.6 (planning), Claude Code

**Output summary:**
A dependency-ordered plan: `load_or_generate_dem` -> `calculate_flood` -> `visualize_flood` -> `simulate_rising_water` -> `validate_results` -> `main`. Identified the terrain recipe (slope gradient + separable-Gaussian-smoothed noise, clipped and stretched to [30, 80]) and seven concrete pitfalls (float `np.arange` overshoot, strict `<` breaking the 100%-flood check, matplotlib figure leaks, RGBA overlay transparency, DEM clipping, guaranteeing low-lying cells, and `matplotlib.use("Agg")` ordering).

**Corrections made:**
None at planning stage. The plan was approved and used as the implementation blueprint.

---

## Prompt 2: Part 1 - DEM Generation

**What I asked:**
> Implement `load_or_generate_dem(filepath)`: if the file exists, load it; otherwise generate a 100x100 synthetic DEM combining a SW-to-NE slope gradient (30 m -> ~70 m) with Gaussian noise smoothed via a pure-numpy separable Gaussian kernel (no scipy), stretch/clip to [30, 80], save to dem_data.npy, and use a fixed seed for reproducibility.

**Model:** Claude Opus 4.8, Claude Code

**Output summary:**
Generated `_gaussian_smooth_2d` (separable 1-D convolutions over rows then columns) and `load_or_generate_dem`. The noise is re-scaled after smoothing (smoothing shrinks std), the array is min-max stretched so its extremes hit 30 and 80 exactly, then clipped, then saved with `np.save`. Uses `np.random.default_rng(42)`.

**Corrections made:**
Added an explicit re-scale of the smoothed noise back to ~5 m amplitude, because Gaussian smoothing collapses the standard deviation and would otherwise leave the terrain nearly flat. Stretched the final DEM to fill [30, 80] exactly so validation checks 4 and 5 (behaviour at dem.min()/dem.max()) have well-defined endpoints.

---

## Prompt 3: Part 2 - Flood Calculation

**What I asked:**
> Implement `calculate_flood(dem, water_level)` returning (flooded_mask, depth_array, percentage): mask is elevation < water_level; depth is water_level - elevation where flooded else 0; percentage is flooded cells / total * 100.

**Model:** Claude Opus 4.8, Claude Code

**Output summary:**
Three-line vectorised implementation using `dem < water_level`, `np.where`, and `mask.sum() / mask.size * 100`.

**Corrections made:**
None. Noted that strict `<` means a water level equal to dem.max() leaves the peak cell dry (<100%); this is handled in validation by testing just above the max rather than at it.

---

## Prompt 4: Part 3 - Visualization

**What I asked:**
> Implement `visualize_flood(dem, water_level, output_path)` as a 1x3 figure: (1) DEM grayscale/terrain with colorbar, (2) flood extent as a blue overlay on the DEM, (3) inundation depth heatmap (Blues) with colorbar. Add titles, axis labels, a suptitle, save at dpi=150.

**Model:** Claude Opus 4.8, Claude Code

**Output summary:**
Built the 1x3 figure. Subplot 1 uses `terrain`; subplot 2 draws the DEM in gray then an RGBA overlay (`[0, 0.3, 0.9, 0.55]`) on flooded cells; subplot 3 uses a masked array so dry cells stay background instead of rendering as depth 0. Each map has titles, axis labels, and colorbars where applicable; `plt.close(fig)` after saving.

**Corrections made:**
Used `np.ma.masked_where(~mask, depth)` for the depth subplot so dry land does not display as the lowest Blues shade (which would visually exaggerate the flood). Added `plt.close(fig)` to avoid matplotlib's "too many open figures" warning across the two calls.

---

## Prompt 5: Part 4 - Dynamic Simulation

**What I asked:**
> Implement `simulate_rising_water(dem, levels)`: compute flooded percentage at each level, plot water level (x) vs. flooded percentage (y) with markers, grid, labels and title, save flood_curve.png, and return the percentages. Drive it with levels from 40 to 50 m in 0.5 m steps.

**Model:** Claude Opus 4.8, Claude Code

**Output summary:**
List-comprehension over levels calling `calculate_flood(...)[2]`, then a line+marker plot saved to flood_curve.png. `main` builds the levels with `np.arange(40.0, 50.5, 0.5)`.

**Corrections made:**
Used `50.5` (not `51`) as the `np.arange` stop so the sequence ends exactly at 50.0 and does not overshoot due to floating-point step accumulation.

---

## Prompt 6: Part 5 - Physical Validation

**What I asked:**
> Implement `validate_results(dem, results)` where results is a list of (water_level, percentage) pairs. Check: (1) flooded area monotonic non-decreasing; (2) max depth == water_level - dem.min() at a level; (3) all percentages in [0, 100]; (4) percentage == 0 at water_level <= dem.min(); (5) percentage == 100 at water_level >= dem.max(). Print PASS/FAIL per check.

**Model:** Claude Opus 4.8, Claude Code

**Output summary:**
Adopted the `check(label, condition)` PASS/FAIL pattern reused from Experiments 2 and 3. Tests max-depth at the middle sampled level, and probes the dem.min()/dem.max() endpoints directly with `calculate_flood`. Returns True iff all five pass. `main` also keeps an explicit `assert` on monotonicity per the spec.

**Corrections made:**
Check 5 tests at `dem.max() + 0.001` rather than exactly `dem.max()`, because the strict `<` flood condition leaves cells equal to the maximum dry, which would make an at-the-max test report <100%. Used `np.isclose(..., atol=1e-9)` for the float comparisons in checks 2 and 5.

---

## Prompt 7: Animated GIF of Rising Water Levels

**What I asked:**
> Create an animated GIF of rising water levels.

**Model:** Claude Opus 4.8, Claude Code

**Output summary:**
Added `animate_rising_water(dem, levels, output_path)` using `matplotlib.animation.FuncAnimation` and `PillowWriter`. The DEM is drawn once as a grayscale background; each frame redraws a blue flood overlay (same color as `visualize_flood`) and a title showing the current water level and flooded %. Reuses `calculate_flood` per frame and the same `levels = np.arange(40.0, 50.5, 0.5)` already used by `simulate_rising_water`, so the GIF matches the curve. Saved as `flood_rising.gif` at 5 fps, anchored to `BASE_DIR`. Verified matplotlib 3.10.0 ships `PillowWriter` and Pillow 11.1.0 is present, so no library outside numpy + matplotlib is added.

**Corrections made:**
None. Used `blit=False` (per-frame work on a 100x100 grid is trivial, so blitting is unnecessary) and reused the existing `levels` array rather than rebuilding it, keeping the animation and `flood_curve.png` in lockstep.

---

## Prompt 8: Buildings as Barriers + Grayscale DEM + Legend

**What I asked:**
> Use grayscale for subplot 1. Add randomly-placed buildings to the map. The buildings should act as barriers to flooding (PDF optional extension). Put a legend inside the flood-extent subplot showing Flooded and Buildings. (~20 medium buildings, 2-4 cells.)

**Model:** Claude Opus 4.8, Claude Code

**Output summary:**
Implemented the "building footprints as barriers to flooding" optional extension and polished the visualization to match a reference figure:
- New `generate_buildings(shape, n, size_range, seed)` places ~20 reproducible rectangular footprints (height and width drawn independently from 2-5 cells, so most are oblong rather than square) using a dedicated RNG seed (`BUILDING_SEED=7`), independent of the terrain seed.
- `calculate_flood` gained an optional `buildings` parameter: a cell floods only if `dem < water_level` **and** not under a building (`flooded_mask &= ~buildings`). Default `None` keeps full backward compatibility.
- `visualize_flood` subplot 1 switched from `terrain` to **grayscale** (`cmap="gray"`), matching the PDF wording. Subplot 2 now paints building footprints near-opaque red over the blue flood overlay, with a `matplotlib.patches.Patch` proxy legend ("Flooded" / "Buildings") in the lower-right.
- `simulate_rising_water` and `animate_rising_water` thread the same `buildings` mask through their `calculate_flood` calls; the GIF draws a static red building layer once before animating.
- `validate_results` made barrier-aware: check 2 uses the lowest *floodable* elevation `dem[~buildings].min()`, and check 5's ceiling is `(~buildings).sum()/size*100` instead of a flat 100% (buildings cap the maximum floodable area). Checks 1, 3, 4 unchanged in spirit.
- `main` generates one `buildings` array and reuses it across all outputs for consistency, and prints a "Buildings placed: …" summary line.

**Corrections made:**
- **Check 2 edge case:** the global minimum DEM cell can fall under a building, which would make "max depth == water_level - dem.min()" fail. Fixed by comparing against the lowest *floodable* cell (`dem[~buildings].min()`).
- **Check 5 ceiling:** with barriers, flooded % can never reach 100%; updated the expected value (and its label) to the non-building ceiling so the check stays physically correct and passes.
- Centralized the blue/red colors as `FLOOD_COLOR` / `BUILDING_COLOR` constants so the static maps, the GIF, and the legend stay visually identical.

---

## Prompt 9: Flood Routing Model + Flood Volume + Per-Model Output Folders

**What I asked:**
> Implement flood routing in the code; implement the flood volume calculation; create a folder inside Experiment 4 for the bathtub simulation PNG outputs and another for the flood routing PNG outputs; inside each folder I expect flood_curve, flood_extent_40m, flood_extent_50m, flood_rising.gif. (Routing source: north edge. Cell size: 30 m × 30 m.)

**Model:** Claude Opus 4.8, Claude Code

**Background:** The user noticed isolated flooded patches in the GIF and correctly inferred the existing model is a "bathtub" model (`dem < water_level`, purely local, no spatial connectivity) — consistent with rainfall / uniform rise, not a propagating wave. They asked to add the connected ("flood routing") model alongside it for comparison.

**Output summary:**
- **`calculate_flood_routing(dem, water_level, buildings)`** — connected model. Water enters from passable cells on the north edge (row 0) and spreads via an iterative 4-connectivity flood-fill through other below-level, non-building cells. Isolated basins behind higher ground stay dry. Returns the same `(mask, depth, percentage)` triple as `calculate_flood`, so it is a drop-in model.
- **`calculate_flood_volume(depth_array, cell_area)`** — total water volume in m³ = `depth.sum() * cell_area`, with `CELL_SIZE_M = 30` → `CELL_AREA_M2 = 900` (USGS SRTM-like). Volumes are printed per level and shown in the figure suptitle in hm³ (cubic hectometre = 1e6 m³, the SI-correct unit for one million m³; initially labelled "Mm³", corrected because Mm³ literally means (10^6 m)³ = 1e18 m³).
- **Refactor for two models:** `visualize_flood`, `simulate_rising_water`, `animate_rising_water`, and `validate_results` now take a `flood_fn` (model selector, default `calculate_flood`) and a `model_name` label; the output functions take an explicit `output_path`. A new `run_model(...)` helper generates every deliverable for one model into its own folder.
- **Output folders:** `results_bathtub/` and `results_routing/`, each containing `flood_extent_40m.png`, `flood_extent_50m.png`, `flood_curve.png`, `flood_rising.gif` (created with `os.makedirs(..., exist_ok=True)`).

**Corrections made:**
- **Model-aware validation:** for routing, the lowest cell may not be connected to the north source, so check 2 now references `dem[flooded_mask].min()` (lowest cell the model *actually* floods) instead of the global floodable minimum. Check 5 was reframed as a **subset/ceiling** test — the model's flooded set must be a subset of the bathtub set and never exceed the bathtub ceiling — which holds for both models (for bathtub it reduces to equality). This keeps all 5 checks physically meaningful for routing, where flooded % legitimately never reaches the bathtub ceiling.
- Guarded the max-depth check against the "no cells flooded" case to avoid calling `.min()` on an empty selection.

---

## Error Summary

| # | Issue | Root Cause | Fix |
|---|-------|-----------|-----|
| 1 | Terrain nearly flat after smoothing | Gaussian smoothing collapses noise std | Re-scale smoothed noise to ~5 m amplitude |
| 2 | 100%-flood check could fail at the peak | Strict `<` leaves cells == dem.max() dry | Test validation check 5 just above the max |
| 3 | Risk of `np.arange` overshooting 50 m | Float step accumulation | Stop at 50.5, not 51 |
| 4 | Depth map exaggerated flood visually | Dry cells rendered as Blues depth 0 | Mask dry cells with `np.ma.masked_where` |

All issues were caught during implementation/review; the script runs end-to-end with all five validation checks passing.
