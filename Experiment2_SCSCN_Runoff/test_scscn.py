# test_scscn.py
# Experiment 2: Test suite for SCS-CN Runoff Calculation

from scscn_runoff import calculate_runoff, adjust_cn_for_amc


def test_zero_rainfall():
    """P = 0 -> Q must be 0."""
    assert calculate_runoff(0, 80) == 0.0, "Zero rainfall must produce zero runoff"


def test_below_initial_abstraction():
    """P < Ia -> Q must be 0.
    For CN=80: S=63.5, Ia=12.7mm. Use P=5mm (well below Ia).
    """
    assert calculate_runoff(5, 80) == 0.0, "Rainfall below Ia must produce zero runoff"


def test_at_initial_abstraction():
    """P = Ia -> Q must be 0.
    For CN=80: Ia = 0.2 * ((25400/80) - 254) = 12.7mm.
    """
    S = (25400 / 80) - 254      # 63.5
    Ia = 0.2 * S                # 12.7
    assert calculate_runoff(Ia, 80) == 0.0, "Rainfall equal to Ia must produce zero runoff"


def test_normal_case():
    """P=50mm, CN=80 -> Q ≈ 13.8mm (spec reference value)."""
    Q = calculate_runoff(50, 80)
    assert abs(Q - 13.806) < 0.01, f"Expected Q ≈ 13.8mm, got {Q:.3f}mm"


def test_max_cn():
    """CN=100 (fully impervious) -> Q must equal P."""
    for P in [0, 10, 50, 100]:
        Q = calculate_runoff(P, 100)
        assert Q == float(P), f"CN=100: expected Q={P}, got {Q}"


def test_runoff_never_exceeds_rainfall():
    """Q <= P must hold across a wide range of P and CN values."""
    cn_values = [60, 70, 80, 90, 95, 100]
    p_values = range(0, 201, 5)
    for cn in cn_values:
        for p in p_values:
            Q = calculate_runoff(p, cn)
            assert Q <= p + 1e-9, f"Q={Q:.3f} > P={p} for CN={cn}"


def test_amc_ii_unchanged():
    """AMC II (normal) must return CN unchanged."""
    for cn in [50, 70, 80, 90]:
        assert adjust_cn_for_amc(cn, "II") == float(cn), f"AMC II changed CN={cn}"
        assert adjust_cn_for_amc(cn, "normal") == float(cn), f"AMC 'normal' changed CN={cn}"


def test_amc_i_lower_cn():
    """AMC I (dry) must return a strictly lower CN than AMC II."""
    for cn in [50, 70, 80, 90]:
        cn_i = adjust_cn_for_amc(cn, "I")
        assert cn_i < cn, f"AMC I CN ({cn_i:.2f}) not lower than AMC II CN ({cn})"


def test_amc_iii_higher_cn():
    """AMC III (wet) must return a strictly higher CN than AMC II."""
    for cn in [50, 70, 80, 90]:
        cn_iii = adjust_cn_for_amc(cn, "III")
        assert cn_iii > cn, f"AMC III CN ({cn_iii:.2f}) not higher than AMC II CN ({cn})"


def test_amc_cn_range():
    """Adjusted CN must stay within [0, 100] for all AMC classes."""
    for cn in range(0, 101, 10):
        for amc in ("I", "II", "III"):
            result = adjust_cn_for_amc(cn, amc)
            assert 0.0 <= result <= 100.0, (
                f"AMC {amc}: adjusted CN={result:.2f} out of range for input CN={cn}"
            )


if __name__ == "__main__":
    test_zero_rainfall()
    test_below_initial_abstraction()
    test_at_initial_abstraction()
    test_normal_case()
    test_max_cn()
    test_runoff_never_exceeds_rainfall()
    test_amc_ii_unchanged()
    test_amc_i_lower_cn()
    test_amc_iii_higher_cn()
    test_amc_cn_range()
    print("All tests passed!")
