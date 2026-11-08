"""Regression tests for P0-01 (R4 audit): parse_minor must be decimal-exact (ROUND_HALF_UP) and
fail-closed.

Each case pins behaviour the legacy ``float()`` + ``round()`` implementation got wrong:
  * 2.675   -> float("2.675") is 2.674999... and round() banker's-rounds -> 267 (must be 268);
  * 0.005   -> round(0.5) banker's-rounds to 0 (ROUND_HALF_UP -> 1);
  * -100.50 -> must stay exactly -10050 (no sign/precision drift);
  * NaN / Infinity / malformed strings -> fail closed (None).

The final two tests prove the rewrite does NOT shift any value already produced by the frozen
fixtures (which only contain exactly-representable amounts such as "250.00").
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import jcommon  # noqa: E402


def test_half_up_at_exact_half():
    # 2.675 * 10^2 = 267.5 -> ROUND_HALF_UP -> 268 (legacy float+banker's gave 267).
    assert jcommon.parse_minor("2.675", 2) == 268
    assert jcommon.parse_minor(2.675, 2) == 268  # float input: repr is exact under str()


def test_half_up_rounds_away_from_zero():
    assert jcommon.parse_minor("0.005", 2) == 1
    assert jcommon.parse_minor(0.005, 2) == 1


def test_negative_amount_is_exact():
    assert jcommon.parse_minor("-100.50", 2) == -10050


def test_nan_fails_closed():
    assert jcommon.parse_minor("NaN", 2) is None
    assert jcommon.parse_minor(float("nan"), 2) is None


def test_infinity_fails_closed():
    for bad in ("Infinity", "-Infinity", "inf", float("inf"), float("-inf")):
        assert jcommon.parse_minor(bad, 2) is None


def test_invalid_strings_fail_closed():
    for bad in ("abc", "", "   ", "12.34.56", "$25.00", "1e999999999"):
        assert jcommon.parse_minor(bad, 2) is None


def test_scale_variants_are_exact():
    assert jcommon.parse_minor("2.675", 3) == 2675
    assert jcommon.parse_minor("0.005", 3) == 5


def test_fixture_values_unchanged():
    assert jcommon.parse_minor("250.00", 2) == 25000
    assert jcommon.parse_minor(250.0, 2) == 25000
    assert jcommon.parse_minor("350.00", 2) == 35000
    assert jcommon.parse_minor("0.00", 2) == 0