# Prompt Log — Experiment 2: SCS-CN Runoff Calculation

This document records all AI (Claude Code) interactions during development.

---

## Prompt 1: Understanding and Planning

**What I asked:**
> Read experiment2_spec.txt. Summarize the key requirements (formula, boundary conditions,
> expected output for P=50/CN=80, deliverables), look at existing placeholder files,
> and propose a step-by-step plan for all 4 parts. Do NOT write code yet.

**What Claude produced:**
- Correct summary of the SCS-CN formula and all four boundary conditions
- Confirmed all placeholder files were present with stub functions
- Proposed a clear 4-part implementation plan matching the experiment structure

**Issues found:**
None — the plan was accurate and complete.

**How I fixed it:**
No corrections needed. Approved the plan and moved to Part 1.

---

## Prompt 2: Formula Implementation (Part 1)

**What I asked:**
> Implement calculate_runoff(P, CN) in scscn_runoff.py following the approved plan.

**What Claude produced:**
```python
def calculate_runoff(P: float, CN: float) -> float:
    if CN <= 0:
        return 0.0
    if CN >= 100:
        return float(P)
    S = (25400.0 / CN) - 254.0
    Ia = 0.2 * S
    if P <= Ia:
        return 0.0
    Q = (P - Ia) ** 2 / (P - Ia + S)
    return float(min(Q, P))
```

**Issues found:**
None — output for P=50, CN=80 matched spec (13.8 mm) on first run.

**How I fixed it:**
No corrections needed.

---

## Prompt 3: Boundary Condition Testing (Part 2)

**What I asked:**
> Fill in all 6 test stubs in test_scscn.py with assert statements covering:
> P=0, P<Ia, P=Ia, normal case, CN=100, and Q<=P sweep.

**What Claude produced:**
Six complete test functions using `assert` with descriptive failure messages.
`test_runoff_never_exceeds_rainfall` sweeps all combinations of
CN in [60,70,80,90,95,100] and P in range(0, 201, 5) — 246 pairs total.

**Issues found:**
None — all 6 tests passed immediately.

**How I fixed it:**
No corrections needed.

---

## Prompt 4: Sensitivity Analysis (Part 3)

**What I asked:**
> Implement sensitivity_analysis.py: fix P=50mm, compute Q for CN=[60,70,80,90,95,100],
> create a CN vs Q line plot and a Rainfall vs Runoff comparison plot, save as runoff_comparison.png.

**What Claude produced:**
Two-panel matplotlib figure saved as runoff_comparison.png.
- Left panel: CN vs Q at fixed P=50mm with annotated Q values
- Right panel: Rainfall (0-100mm) vs Runoff curves for each CN, with Q=P reference line

**Issues found:**
`plt.show()` caused a blocking call in the terminal environment.
The script initially used the default interactive backend.

**How I fixed it:**
Added `matplotlib.use("Agg")` before other matplotlib imports and removed `plt.show()`.
The PNG was saved correctly after this change.

---

## Prompt 5: Validation & Documentation (Part 4)

**What I asked:**
> Add a validation block to scscn_runoff.py __main__ that programmatically checks all
> physical constraints, then fill in prompt_log.md.

**What Claude produced:**
An 8-check validation block covering:
1. Reference value (P=50, CN=80 -> Q~13.8mm)
2. Zero rainfall always gives Q=0 (all CN 1-100)
3. P < Ia gives Q=0
4. P = Ia gives Q=0
5. CN=100 gives Q=P
6. CN=0 gives Q=0
7. Q<=P across 246 (P, CN) combinations
8. Higher CN monotonically produces more runoff

**Issues found:**
`UnicodeEncodeError` on Windows — the label string contained `≈` (U+2248),
which the cp1252 console codec cannot encode.

**How I fixed it:**
Replaced `≈` with `~` in the f-string label. All 8 checks then passed.

---

## Summary of AI Errors and Corrections (Original Implementation)

| # | Error | Root Cause | Fix |
|---|---|---|---|
| 1 | `plt.show()` blocked script | Default interactive matplotlib backend | Added `matplotlib.use("Agg")` |
| 2 | `UnicodeEncodeError` for `≈` | Windows cp1252 console cannot encode U+2248 | Replaced `≈` with `~` in print string |

All formula logic, boundary conditions, and test assertions were correct on the first attempt.
The two errors were environmental (display backend, console encoding), not algorithmic.

---

## Extension Session: Antecedent Moisture Condition (AMC) Adjustment

**Session title:** Add AMC adjustments to SCS runoff model

**What I asked:**
> Add the optional extension "Antecedent Moisture Condition (AMC) adjustments" to the
> Experiment 2 implementation. Specifically:
> 1. Add `adjust_cn_for_amc(CN, amc_class)` to `scscn_runoff.py` using the SCS formulas.
> 2. Add 4 AMC test cases to `test_scscn.py`.
> 3. Add an AMC comparison plot to `sensitivity_analysis.py`, saved as `amc_comparison.png`.
> 4. Update `README.md` to document the AMC extension.

---

## Prompt 6: AMC Function (Extension Part 1)

**What I asked:**
> Add `adjust_cn_for_amc(CN, amc_class)` to `scscn_runoff.py` that converts a CN value
> (assumed AMC II) to AMC I or AMC III using the SCS formulas:
> CN_I = 4.2 × CN_II / (10 - 0.058 × CN_II)
> CN_III = 23 × CN_II / (10 + 0.13 × CN_II)
> Return CN unchanged for AMC II. Accept string aliases "dry"/"I", "normal"/"II", "wet"/"III".

**What Claude produced:**
```python
def adjust_cn_for_amc(CN: float, amc_class: str) -> float:
    amc = amc_class.strip().upper()
    if amc in ("I", "DRY"):
        denom = 10.0 - 0.058 * CN
        if denom <= 0:
            return 0.0
        adjusted = 4.2 * CN / denom
    elif amc in ("III", "WET"):
        adjusted = 23.0 * CN / (10.0 + 0.13 * CN)
    elif amc in ("II", "NORMAL"):
        return float(CN)
    else:
        raise ValueError(...)
    return float(max(0.0, min(100.0, adjusted)))
```

**Issues found:**
None — correct on first attempt.

**How I fixed it:**
No corrections needed.

---

## Prompt 7: AMC Tests (Extension Part 2)

**What I asked:**
> Add test cases for `adjust_cn_for_amc` to `test_scscn.py`:
> AMC II returns CN unchanged, AMC I returns a lower CN, AMC III returns a higher CN,
> and CN stays within 0-100 for all inputs.

**What Claude produced:**
Four new test functions added to `test_scscn.py` (total tests: 6 → 10):
- `test_amc_ii_unchanged` — checks both `"II"` and `"normal"` aliases across CN [50,70,80,90]
- `test_amc_i_lower_cn` — asserts strict inequality CN_I < CN_II for same inputs
- `test_amc_iii_higher_cn` — asserts strict inequality CN_III > CN_II for same inputs
- `test_amc_cn_range` — sweeps CN 0–100 (step 10) for all three classes, asserts result in [0,100]

All 10 tests passed immediately (`pytest -v`).

**Issues found:**
None.

**How I fixed it:**
No corrections needed.

---

## Prompt 8: AMC Comparison Plot (Extension Part 3)

**What I asked:**
> Add a new section to `sensitivity_analysis.py` that generates a grouped bar chart
> comparing runoff for P=50mm across all three AMC conditions for CN=[60,70,80,90].
> Save as `amc_comparison.png`.

**What Claude produced:**
A grouped bar chart with three bar groups per CN value (AMC I / II / III, colour-coded
blue / green / red), value labels above each bar, and a printed table to stdout:

```
AMC comparison (P = 50 mm):
  CN_II   AMC I (dry)   AMC II (normal)   AMC III (wet)
     60      0.00 mm        1.40 mm         11.43 mm
     70      0.00 mm        5.81 mm         18.70 mm
     80      2.28 mm       13.80 mm         27.44 mm
     90     12.88 mm       27.11 mm         37.79 mm
```

Notable physical insight: AMC I produces zero runoff at CN=60 and CN=70 because
the dry-soil CN_I values are low enough that 50mm falls entirely within the initial
abstraction threshold (Ia). AMC III roughly doubles or triples runoff compared to
normal conditions.

**Issues found:**
None — `amc_comparison.png` generated correctly on first run.

**How I fixed it:**
No corrections needed.

---

## Prompt 9: README Update (Extension Part 4)

**What I asked:**
> Update `README.md` to document the AMC extension: add a section with the formulas,
> a usage example, the accepted argument values, and update the file structure table
> and test count.

**What Claude produced:**
- New "Optional Extension: Antecedent Moisture Condition (AMC) Adjustment" section
  inserted before "Quick Start", containing the two SCS formulas, an argument table,
  and a Python usage example showing AMC I / II / III runoff values for CN=80, P=50mm.
- File structure table updated to include `amc_comparison.png`.
- Test count updated from 6 to 10, with a description of the four new AMC tests.

**Issues found:**
None.

**How I fixed it:**
No corrections needed.

---

## Summary of AI Errors and Corrections (Extension Session)

No errors were introduced during the extension session. All four parts (function,
tests, plot, documentation) were implemented correctly on the first attempt and all
10 tests passed without any fixes required.

---

## Extension Session: Compare SCS-CN with Rational Method

**Session title:** Add "Compare SCS-CN with Rational Method" optional extension

**What I asked:**
> Add the optional extension "Compare SCS-CN with Rational Method" to Experiment 2.
> Create a new file `method_comparison.py` that:
> 1. Implements the Rational Method: Q_peak = C × i × A, where C is the runoff
>    coefficient mapped from CN (lookup: CN60→0.15, CN70→0.30, CN80→0.50,
>    CN90→0.70, CN95→0.85, CN100→1.0), i is rainfall intensity (mm/h), and A = 1 km².
> 2. Makes clear that SCS-CN outputs runoff depth (mm) and the Rational Method outputs
>    peak flow (m³/s) — different physical quantities; do not equate them.
> 3. Generates `method_comparison.png` with two subplots: SCS-CN curves (left) and
>    Rational Method curves (right), with annotations and a note box on non-comparability.
> 4. Prints a summary table of assumptions, strengths, and limitations.
> 5. Updates README.md to document the extension.
> Import `calculate_runoff` from `scscn_runoff.py` — do not rewrite the formula.

---

## Prompt 10: Rational Method Extension (full implementation)

**What I asked:**
Same as the session description above — the entire extension was requested in one prompt.

**What Claude produced:**
- `method_comparison.py` (new file):
  - `CN_TO_C` lookup dict and `CN_LIST = [60, 70, 80, 90, 100]`
  - `rational_method_peak_flow(C, i_mm_h, A_km2=1.0) -> float` using the unit-correct
    factor `/3.6` (mm/h × km² → m³/s)
  - `generate_figure(out_path)`: two-subplot figure with colour-matched curves, axis labels
    specifying units, inline annotations ("Non-linear / Threshold at Ia = 0.2S" and
    "Linear — no threshold"), and a shared note box below both panels explaining the
    outputs are not directly comparable
  - `print_summary_table()`: 8-row ASCII table covering output type, input type,
    land-use parameter, linearity, threshold, AMC sensitivity, best use case, and
    limitations
  - `main()` entry point: generates figure, prints table, reports saved path
- `method_comparison.png` saved to the experiment folder
- `README.md` updated: new "Optional Extension: Compare SCS-CN with Rational Method"
  section appended (run instructions, output table, paragraph on non-comparability),
  and `method_comparison.py` / `method_comparison.png` added to the file structure table

**Issues found:**
Two issues, both minor:

1. **Wrong conversion factor in the planning document.** During the planning phase the
   factor was written as `/360` instead of the correct `/3.6`. The correct derivation is:
   Q [m³/s] = C × i [mm/h] / 1000 [m/h] × A [km²] × 10⁶ [m²] / 3600 [s/h]
             = C × i × A / 3.6
   The error was caught and corrected before any code was written, so the implementation
   file always used `/3.6`.

2. **Windows console encoding for superscript characters.** The printed table contains
   "m³/s" and similar strings. The Windows cp1252 console rendered the `³` glyph as a
   garbled character in terminal output, the same root cause as the `≈` issue in Prompt 5.
   This is a display-only artefact — the source file is valid UTF-8 and the PNG renders
   the strings correctly. No code change was made; the issue is cosmetic and expected on
   this platform.

**How I fixed it:**
- Conversion factor: self-corrected during implementation before writing the file.
- Console encoding: no fix applied — same accepted limitation as documented in Prompt 5.
  The strings are correct in the source and in the figure; only the terminal misrenders them.

---

## Summary of AI Errors and Corrections (Rational Method Extension Session)

| # | Error | Root Cause | Fix |
|---|---|---|---|
| 1 | Conversion factor written as `/360` in plan | Arithmetic slip during unit derivation | Corrected to `/3.6` before writing code; no incorrect code was ever saved |
| 2 | `³` garbled in terminal output | Windows cp1252 console cannot render U+00B3 | No fix needed — display-only issue; source file and PNG are correct UTF-8 |

The formula logic, figure layout, summary table content, and README additions were all
correct on the first attempt. Neither error affected the saved files or the output figure.

---

## Extension Session: Time-Area Method for Watershed Routing

**Session title:** Add "Time-Area Method for Watershed Routing" optional extension

**What I asked:**
> Add the optional extension "Time-Area Method for Watershed Routing" to Experiment 2.
> Create a new file `time_area_routing.py` that:
> 1. Explains the concept (travel-time bands / isochrones convert runoff depth to hydrograph).
> 2. Defines a synthetic 5-band time-area histogram for a 1 km² catchment.
> 3. Uses `calculate_runoff` from `scscn_runoff.py` for a 50 mm / 1 h event.
> 4. Convolves runoff with the histogram to produce an outlet hydrograph.
> 5. Generates `time_area_routing.png` with 3 subplots:
>    top-left (time-area histogram), top-right (rainfall hyetograph),
>    bottom full-width (hydrograph for CN=60 rural vs CN=90 urban).
> 6. Prints a summary (runoff depth, peak flow, time to peak, total volume)
>    and a volume conservation check.
> 7. Updates README.md and prompt_log.md.

---

## Prompt 11: Time-Area Routing (full implementation)

**What I asked:**
Same as the session description above — the entire extension was requested in one prompt.

**What Claude produced:**
- `time_area_routing.py` (new file):
  - `TRAVEL_TIME_BANDS`: 5-element list defining the synthetic isochrone histogram
    (areas 0.10, 0.20, 0.35, 0.25, 0.10 km² summing to 1.0 km²)
  - `route_hydrograph(runoff_depth_mm, area_km2, dt_h)`: converts a runoff depth to a
    discharge hydrograph using the time-area convolution; unit conversion `/ 3.6`
    (mm/h × km² → m³/s) derived and verified
  - `hydrograph_stats(Q, dt_h)`: computes peak flow, time to peak, and total volume
    using the rectangular rule (constant flow per band for one full time step)
  - Two CN scenarios (CN=60 rural, CN=90 urban) with hydrographs and summary stats
  - `time_area_routing.png`: 3-panel figure using `matplotlib.gridspec` — top-left bar
    chart, top-right rainfall bar, bottom full-width dual hydrograph with peak annotations
  - Volume conservation check printed to stdout
- `README.md` updated: new "Optional Extension: Time-Area Method" section (concept,
  catchment table, unit table, expected output, key findings), file structure updated
- `prompt_log.md` updated with this entry

**Issues found:**
Two bugs, both caught and fixed before the final script was saved:

1. **Deprecated `np.trapz`** — the first run produced a `DeprecationWarning`:
   `trapz` is deprecated; use `trapezoid` instead.
   Additionally, trapezoidal integration is physically wrong here: each time-area band
   delivers *constant* discharge for a full hour (a step function), so the correct
   integration is the rectangular rule: `sum(Q) × dt × 3600`.

2. **Volume mismatch with trapezoidal rule** — the trapezoid rule under-counted volume
   because it linearly interpolates between band flows rather than treating each as a
   constant pulse. With the rectangular rule, the check confirmed exact conservation:
   hydrograph volume = runoff depth × catchment area (within floating-point precision).

**How they were fixed:**
- Replaced `np.trapz(Q, dx=dt_h * 3600.0)` with `Q.sum() * dt_h * 3600.0` in
  `hydrograph_stats`. This simultaneously removed the deprecation warning and made
  the volume physically correct. Both volume checks then printed `[OK]`.

---

## Summary of AI Errors and Corrections (Time-Area Routing Extension Session)

| # | Error | Root Cause | Fix |
|---|---|---|---|
| 1 | `np.trapz` DeprecationWarning | NumPy deprecated `trapz` in favour of `trapezoid` | Switched to rectangular rule `Q.sum() * dt * 3600` — correct for step-function hydrograph |
| 2 | Volume mismatch (~5%) in conservation check | Trapezoidal rule interpolates between steps; each band delivers constant flow for 1 h | Same fix as above; rectangular rule gives exact volume conservation |

The figure layout, unit conversions, SCS-CN integration, and dual-CN comparison were
all correct on the first attempt. Both errors were in the post-processing step only.

---

## Fix Session: Annotation Overlap and Multi-Step Storm

**Session title:** Fix red annotation overlap and replace single-pulse rain with 5-hour storm

**What I asked:**
> Fix two issues in `time_area_routing.py`:
> 1. The red (CN=90) peak annotation overlaps with the bottom subplot title. Move only
>    the red label inside the plot, positioned just to the left of the red peak point.
>    Do NOT move the blue label.
> 2. Replace the single 50 mm / 1 h event with a 5-hour storm: 5 / 10 / 20 / 10 / 5 mm/h
>    (total 50 mm). Update the convolution to handle multi-step rainfall via superimposed
>    time-shifted sub-hydrographs. Verify that peak flow and volume still make physical
>    sense and update the summary printout.
> Update prompt_log.md with this change.

---

## Prompt 12: Annotation fix and multi-step storm (full implementation)

**What I asked:**
Same as session description above.

**What Claude produced:**

- Replaced `RAINFALL_P_MM = 50.0` / `STORM_DT_H = 1.0` with:
  `RAINFALL_STEPS_MM = [5, 10, 20, 10, 5]`, `TOTAL_RAINFALL_MM = 50`, `N_STORM_STEPS = 5`

- New function `compute_incremental_runoff(rainfall_steps_mm, CN)`:
  Applies SCS-CN to **cumulative** rainfall at each step, then differences to obtain
  incremental runoff per hour. This is the physically correct approach — applying SCS-CN
  step-by-step would re-trigger the initial abstraction `Ia` every hour and severely
  under-count total runoff (CN=60: 0 mm vs correct 1.40 mm; CN=90: 6.0 mm vs correct 27.1 mm).
  The cumulative approach guarantees `sum(increments) == calculate_runoff(total_P, CN)`.

- New function `route_multi_step_hydrograph(runoff_increments_mm, area_km2, dt_h)`:
  Loops over each storm step j; for each band i, adds `intensity_j * A_i / 3.6` to
  output index `j + i + 1`. Output length = `N_STORM_STEPS + N_BANDS = 10`.

- Hyetograph subplot (ax2): replaced single bar with 5 bars using the same x-tick labels
  as the time-area histogram, giving visual symmetry between the two top panels.

- Figure suptitle updated to reflect the 5-step storm description.

- Red annotation repositioned to `xytext = (pk_t - 1.5, pk_q * 0.75)` — left of and
  below the peak, with an arrow pointing to it. Blue annotation unchanged.

- Summary printout header updated to show the per-hour storm breakdown.

**Issues found:**
None — no errors or deprecation warnings on first run. Volume checks `[OK]` for both scenarios.

**Final output:**

```
=== Time-Area Routing: Summary ===
Storm: 5 / 10 / 20 / 10 / 5 mm/h  (total 50 mm over 5 h)
Catchment A = 1.0 km2  |  5 travel-time bands  |  dt = 1 h

Scenario                        Runoff depth       Peak flow  Time to peak  Total volume
----------------------------------------------------------------------------------------
CN = 60  (rural / woods)             1.40 mm    0.1170 m3/s             7 h       1403.4 m3
CN = 90  (urban)                    27.11 mm    1.9486 m3/s             5 h      27107.7 m3

Volume check (runoff depth x catchment area -> expected volume):
  CN = 60  (rural / woods): hydrograph volume = 1403.4 m3, expected = 1403.4 m3  [OK]
  CN = 90  (urban): hydrograph volume = 27107.7 m3, expected = 27107.7 m3  [OK]
```

**Key physical observations after fix:**
- Peak flows are lower than the single-pulse case (storm energy spread over 5 h reduces
  instantaneous intensity per band).
- Peak times now differ by scenario: CN=60 peaks at t=7h, CN=90 at t=5h. The urban
  catchment generates most of its runoff earlier (hours 3–4 when the heavy rain exceeds
  Ia) so it peaks sooner. The rural catchment barely exceeds Ia and generates runoff
  mostly in hours 4–5, shifting its peak later.
- Total volumes are identical to the original single-pulse run (1403.4 m3 and 27107.7 m3)
  because the cumulative SCS-CN approach conserves the total runoff depth.

**How I fixed it:**
No fixes needed — all changes were correct on the first attempt.

---

## Summary of AI Errors and Corrections (Annotation + Multi-Step Storm Fix Session)

No errors. All changes — annotation repositioning, storm constant replacement, two new
functions, hyetograph subplot, suptitle, summary printout — were correct on first attempt.
