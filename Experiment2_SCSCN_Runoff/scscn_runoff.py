# scscn_runoff.py
# Experiment 2: SCS-CN Runoff Calculation

import numpy as np


def calculate_runoff(P: float, CN: float) -> float:
    """
    Calculate runoff depth using the SCS-CN method.

    Parameters:
        P:  Rainfall depth (mm), must be >= 0
        CN: Curve Number (0-100)

    Returns:
        Q: Runoff depth (mm)

    Formula:
        S  = (25400 / CN) - 254
        Ia = 0.2 * S
        Q  = (P - Ia)^2 / (P - Ia + S)  if P > Ia, else 0
    """
    if CN <= 0:
        return 0.0

    if CN >= 100:
        # Fully impervious: all rainfall becomes runoff
        return float(P)

    S: float = (25400.0 / CN) - 254.0
    Ia: float = 0.2 * S

    if P <= Ia:
        return 0.0

    Q: float = (P - Ia) ** 2 / (P - Ia + S)

    # Physical constraint: runoff cannot exceed rainfall
    return float(min(Q, P))


def adjust_cn_for_amc(CN: float, amc_class: str) -> float:
    """
    Adjust a CN value (assumed AMC II / normal conditions) for Antecedent
    Moisture Condition (AMC).

    Parameters:
        CN:        Curve Number under AMC II (normal), range 0-100
        amc_class: "I" or "dry"  -> dry antecedent conditions
                   "II" or "normal" -> normal (no adjustment)
                   "III" or "wet"   -> wet antecedent conditions

    Returns:
        Adjusted CN, clamped to [0, 100]

    Conversion formulas (SCS standard):
        CN_I   = 4.2  * CN_II / (10 - 0.058 * CN_II)
        CN_III = 23   * CN_II / (10 + 0.13  * CN_II)
    """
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
        raise ValueError(f"Unknown AMC class '{amc_class}'. Use 'I', 'II', 'III', 'dry', 'normal', or 'wet'.")

    return float(max(0.0, min(100.0, adjusted)))


if __name__ == "__main__":
    import sys

    failures: list[str] = []

    def check(label: str, condition: bool) -> None:
        status = "PASS" if condition else "FAIL"
        print(f"  [{status}] {label}")
        if not condition:
            failures.append(label)

    print("=== SCS-CN Physical Validation ===\n")

    # 1. Reference value from spec
    Q_ref = calculate_runoff(50, 80)
    check(f"P=50, CN=80 -> Q~13.8mm  (got {Q_ref:.3f}mm)", abs(Q_ref - 13.806) < 0.01)

    # 2. Zero rainfall always produces zero runoff
    check("P=0, any CN -> Q=0", all(calculate_runoff(0, cn) == 0 for cn in range(1, 101)))

    # 3. P < Ia produces no runoff (CN=80: Ia=12.7mm)
    S80 = (25400 / 80) - 254
    Ia80 = 0.2 * S80
    check(f"P<Ia (P={Ia80-1:.1f}mm, CN=80) -> Q=0", calculate_runoff(Ia80 - 1, 80) == 0)

    # 4. P = Ia produces no runoff
    check(f"P=Ia ({Ia80:.1f}mm, CN=80) -> Q=0", calculate_runoff(Ia80, 80) == 0)

    # 5. CN=100 (fully impervious): Q must equal P
    check("CN=100 -> Q=P for P=0,10,50,100", all(
        calculate_runoff(p, 100) == float(p) for p in [0, 10, 50, 100]
    ))

    # 6. CN=0 (full infiltration): Q must be 0
    check("CN=0 -> Q=0", calculate_runoff(100, 0) == 0)

    # 7. Q <= P for all combinations (sweep)
    cn_sweep = [60, 70, 80, 90, 95, 100]
    p_sweep = range(0, 201, 5)
    violations = [
        (p, cn) for cn in cn_sweep for p in p_sweep
        if calculate_runoff(p, cn) > p + 1e-9
    ]
    check(f"Q<=P holds across {len(cn_sweep)*len(list(p_sweep))} (P,CN) combinations",
          len(violations) == 0)

    # 8. Higher CN produces more (or equal) runoff at same P
    P_test = 50.0
    q_series = [calculate_runoff(P_test, cn) for cn in cn_sweep]
    check("Higher CN -> more runoff (monotonically non-decreasing)",
          all(q_series[i] <= q_series[i + 1] for i in range(len(q_series) - 1)))

    print(f"\nResult: {len(cn_sweep)*len(list(p_sweep))} combinations checked.")
    if failures:
        print(f"\n{len(failures)} constraint(s) FAILED:")
        for f in failures:
            print(f"  - {f}")
        sys.exit(1)
    else:
        print("All physical constraints satisfied.")
