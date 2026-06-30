# Experiment 4 — Flood Inundation Analysis (DEM-based)

## Overview

A spatial flood-inundation analysis driven by a **Digital Elevation Model (DEM)**. The
project identifies flooded areas as the water level rises, builds flood-extent and
depth maps, plots flooded-area curves, and produces rising-water animations. Crucially, it
implements **two flood models** and compares them — a simple *bathtub* model and a more
realistic *connectivity routing* model.

## Method — Two Flood Models

**Terrain:** a 100×100 DEM (elevations 30–80 m, each cell = 30 m × 30 m), with ~20
randomly placed buildings acting as flood barriers (those cells never flood). The DEM is
loaded from `dem_data.npy` (regenerated deterministically with seed 42 if missing).

A cell's flood state and depth:
```
flooded  if  elevation < water_level  AND  not under a building  AND  (model connectivity)
depth    =   max(0, water_level - elevation)
flooded% =   flooded cells / total cells × 100
volume   =   Σ depth × cell_area (900 m²)
```

| Model | Function | Logic | Physical meaning |
|-------|----------|-------|------------------|
| **Bathtub** | `calculate_flood()` | A cell floods whenever its elevation is below the water level, regardless of surroundings | Uniform water rise (e.g. rainfall) — all low areas fill at once |
| **Routing** | `calculate_flood_routing()` | Water enters from the north edge and spreads via 4-directional connectivity through below-level cells; isolated basins stay dry | A flood front advancing inland (e.g. storm surge / river overflow) |

Because routing requires a connected path to each cell, it floods **fewer** cells than the
bathtub model at the same water level — so its flooded-area curve sits below the bathtub's.

## Features Implemented

- Both flood models (bathtub + connectivity routing), run over water levels 40–50 m.
- 3-panel static maps (terrain / flood extent / depth heatmap) at 40 m and 50 m.
- Flooded-area-vs-water-level curve and an animated rising-water GIF, per model.
- Flood-volume calculation and **5 physical validation checks** (monotonicity, depth,
  bounds, dry condition, ceiling) for each model.

## Results

Each model writes its outputs to its own folder — [results_bathtub/](results_bathtub/)
and [results_routing/](results_routing/). Both contain the same four files:

| File | Shows |
|------|-------|
| `flood_extent_40m.png` | 3-panel map at 40 m: DEM (grayscale), flood extent (blue + red buildings), depth heatmap |
| `flood_extent_50m.png` | Same 3-panel layout at 50 m water level |
| `flood_curve.png` | Flooded area % vs. water level (40–50 m) |
| `flood_rising.gif` | Animated rising-water sequence across the level range |

**Key finding:** at 40 m the bathtub model floods ~10.4% of the area vs. ~9.8% for routing;
the gap widens as the level rises, because routing cannot reach basins isolated behind
higher ground. Both models pass all 5 physical validation checks.

## How to Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the analysis
```bash
python flood_inundation.py
```
This runs both models and (re)populates `results_bathtub/` and `results_routing/` with all
maps, curves, and animations. The console prints DEM stats, per-level flooded percentages,
and the validation results.

## File Structure

```
Experiment4_Flood_Inundation/
├── flood_inundation.py    Bathtub + routing flood models, maps, curves, animations
├── dem_data.npy           Input DEM (100×100 elevation grid)
├── results_bathtub/       Bathtub-model outputs (maps, curve, GIF)
├── results_routing/       Routing-model outputs (maps, curve, GIF)
├── requirements.txt       Python dependencies
├── prompt_log.md          AI interaction log (course deliverable)
└── README.md              This file
```

## Dependencies

`numpy`, `matplotlib` (see [requirements.txt](requirements.txt)). Python 3.10+. The GIFs
are rendered with matplotlib's `FuncAnimation` + `PillowWriter`; no extra packages needed.
