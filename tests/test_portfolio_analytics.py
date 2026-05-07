"""Tests for scripts/portfolio_analytics.py — quantitative analytics engine.

Covers math helpers, position helpers, formatting, and all 7+1 report
functions with happy paths, edge cases, and insufficient-data scenarios.
"""

from __future__ import annotations

import math
import sys
from datetime import date
from pathlib import Path

import pytest

# Ensure the project root is on sys.path so `scripts.portfolio_analytics` resolves.
_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from scripts.portfolio_analytics import (
    _mean,
    _variance,
    _stdev,
    _covariance,
    _pearson,
    _inter_snapshot_returns,
    _avg_days_between,
    _classify_position,
    _pos_value_usd,
    _get_usd_try,
    _get_risk_free_rate,
    _pct,
    _usd,
    _header,
    _parse_stress_params,
    report_risk,
    report_benchmark,
    report_correlation,
    report_attribution,
    report_stress,
    report_rebalance,
    report_costs,
    report_full,
)


# ---------------------------------------------------------------------------
# Test data factory
# ---------------------------------------------------------------------------

def _make_points(*specs):
    """Build points list from (date_str, value, meta_overrides) tuples."""
    pts = []
    for date_str, value, meta in specs:
        d = date.fromisoformat(date_str)
        full_meta = {"date": date_str, "total_value_usd": value}
        full_meta.update(meta)
        pts.append((d, float(value), full_meta))
    return pts


def _rich_meta(
    positions=None,
    bist100_change_pct=None,
    usd_try=38.0,
    policy_rate=42.5,
    target_allocation=None,
    currency_exposure=None,
):
    """Build a meta dict with macro_context and optional extras."""
    mc = {"usd_try": usd_try, "policy_rate": policy_rate}
    if bist100_change_pct is not None:
        mc["bist100_change_pct"] = bist100_change_pct
    meta = {"macro_context": mc}
    if positions is not None:
        meta["positions"] = positions
    if target_allocation is not None:
        meta["target_allocation"] = target_allocation
    if currency_exposure is not None:
        meta["currency_exposure"] = currency_exposure
    return meta


# ---------------------------------------------------------------------------
# 1. Math helpers
# ---------------------------------------------------------------------------

class TestMathHelpers:

    def test_mean_normal(self):
        assert _mean([1.0, 2.0, 3.0, 4.0]) == pytest.approx(2.5)

    def test_mean_empty(self):
        assert _mean([]) == 0.0

    def test_mean_single(self):
        assert _mean([7.0]) == pytest.approx(7.0)

    def test_variance_sample(self):
        # [2, 4, 4, 4, 5, 5, 7, 9] has sample variance 4.571...
        xs = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
        assert _variance(xs) == pytest.approx(4.571428571, rel=1e-6)

    def test_variance_single_returns_zero(self):
        assert _variance([5.0]) == 0.0

    def test_variance_empty_returns_zero(self):
        assert _variance([]) == 0.0

    def test_variance_population(self):
        xs = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
        assert _variance(xs, ddof=0) == pytest.approx(4.0, rel=1e-6)

    def test_stdev_matches_sqrt_variance(self):
        xs = [10.0, 20.0, 30.0]
        assert _stdev(xs) == pytest.approx(math.sqrt(_variance(xs)))

    def test_stdev_empty(self):
        assert _stdev([]) == 0.0

    def test_covariance_positive(self):
        xs = [1.0, 2.0, 3.0, 4.0, 5.0]
        ys = [2.0, 4.0, 6.0, 8.0, 10.0]
        assert _covariance(xs, ys) == pytest.approx(5.0)

    def test_covariance_short_lists(self):
        assert _covariance([1.0], [2.0]) == 0.0

    def test_covariance_mismatched_lengths(self):
        # Uses min(len(xs), len(ys))
        xs = [1.0, 2.0, 3.0]
        ys = [1.0, 2.0]
        result = _covariance(xs, ys)
        assert result == pytest.approx(0.5)

    def test_pearson_perfect_positive(self):
        xs = [1.0, 2.0, 3.0, 4.0]
        ys = [10.0, 20.0, 30.0, 40.0]
        assert _pearson(xs, ys) == pytest.approx(1.0, abs=1e-9)

    def test_pearson_zero_stdev(self):
        xs = [5.0, 5.0, 5.0]
        ys = [1.0, 2.0, 3.0]
        assert _pearson(xs, ys) == 0.0

    def test_inter_snapshot_returns(self):
        pts = _make_points(
            ("2025-01-01", 100, {}),
            ("2025-01-08", 110, {}),
            ("2025-01-15", 99, {}),
        )
        rets = _inter_snapshot_returns(pts)
        assert len(rets) == 2
        assert rets[0] == pytest.approx(0.10)
        assert rets[1] == pytest.approx(-0.1, abs=1e-6)

    def test_inter_snapshot_returns_empty(self):
        assert _inter_snapshot_returns([]) == []

    def test_inter_snapshot_returns_single(self):
        pts = _make_points(("2025-01-01", 100, {}))
        assert _inter_snapshot_returns(pts) == []

    def test_avg_days_between_normal(self):
        pts = _make_points(
            ("2025-01-01", 100, {}),
            ("2025-01-08", 110, {}),
            ("2025-01-15", 120, {}),
        )
        assert _avg_days_between(pts) == pytest.approx(7.0)

    def test_avg_days_between_single(self):
        pts = _make_points(("2025-01-01", 100, {}))
        assert _avg_days_between(pts) == 7.0  # default


# ---------------------------------------------------------------------------
# 2. Position helpers
# ---------------------------------------------------------------------------

class TestPositionHelpers:

    # --- _classify_position ---

    def test_classify_hisse_abd(self):
        assert _classify_position({"tip": "hisse_abd"}) == "equity_us"

    def test_classify_hisse_bist(self):
        assert _classify_position({"tip": "hisse_bist"}) == "equity_tr"

    def test_classify_fon_para_piyasasi(self):
        assert _classify_position({"tip": "fon_para_piyasasi"}) == "money_market"

    def test_classify_altin(self):
        assert _classify_position({"tip": "altin"}) == "commodity"

    def test_classify_unknown_defaults_equity_tr(self):
        assert _classify_position({"tip": "unknown_type"}) == "equity_tr"

    def test_classify_explicit_asset_class_overrides(self):
        pos = {"tip": "hisse_abd", "asset_class": "commodity"}
        assert _classify_position(pos) == "commodity"

    def test_classify_invalid_explicit_ignored(self):
        pos = {"tip": "hisse_abd", "asset_class": "not_a_real_class"}
        assert _classify_position(pos) == "equity_us"

    def test_classify_empty_tip(self):
        assert _classify_position({}) == "equity_tr"

    # --- _pos_value_usd ---

    def test_pos_value_usd_from_deger_usd(self):
        pos = {"deger_usd": 500.0, "deger_tl": 19000.0}
        assert _pos_value_usd(pos, 38.0) == pytest.approx(500.0)

    def test_pos_value_usd_from_deger_tl(self):
        pos = {"deger_tl": 3800.0}
        assert _pos_value_usd(pos, 38.0) == pytest.approx(100.0)

    def test_pos_value_usd_no_value(self):
        assert _pos_value_usd({}, 38.0) == 0.0

    def test_pos_value_usd_invalid_deger_usd_falls_to_tl(self):
        pos = {"deger_usd": "abc", "deger_tl": 7600.0}
        assert _pos_value_usd(pos, 38.0) == pytest.approx(200.0)

    # --- _get_usd_try ---

    def test_get_usd_try_from_macro_context(self):
        meta = {"macro_context": {"usd_try": 36.5}}
        assert _get_usd_try(meta) == pytest.approx(36.5)

    def test_get_usd_try_implied(self):
        meta = {"macro_context": {"usd_try_implied": 37.0}}
        assert _get_usd_try(meta) == pytest.approx(37.0)

    def test_get_usd_try_from_total_values(self):
        meta = {"total_value_tl_implied": 3600.0, "total_value_usd": 100.0}
        assert _get_usd_try(meta) == pytest.approx(36.0)

    def test_get_usd_try_fallback(self):
        assert _get_usd_try({}) == 45.0

    def test_get_usd_try_none_macro_context(self):
        assert _get_usd_try({"macro_context": None}) == 45.0

    # --- _get_risk_free_rate ---

    def test_risk_free_rate_override(self):
        pts = _make_points(("2025-01-01", 100, _rich_meta(policy_rate=42.5)))
        assert _get_risk_free_rate(pts, 0.50) == 0.50

    def test_risk_free_rate_from_policy_rate(self):
        pts = _make_points(("2025-01-01", 100, _rich_meta(policy_rate=42.5)))
        assert _get_risk_free_rate(pts, None) == pytest.approx(0.425)

    def test_risk_free_rate_fallback(self):
        pts = _make_points(("2025-01-01", 100, {}))
        assert _get_risk_free_rate(pts, None) == 0.40

    def test_risk_free_rate_empty_points(self):
        assert _get_risk_free_rate([], None) == 0.40


# ---------------------------------------------------------------------------
# 3. Formatting helpers
# ---------------------------------------------------------------------------

class TestFormatting:

    def test_pct_positive(self):
        assert _pct(0.1234) == "%12.34"

    def test_pct_negative(self):
        assert _pct(-0.05) == "%-5.00"

    def test_pct_custom_decimals(self):
        assert _pct(0.12345, decimals=1) == "%12.3"

    def test_pct_zero(self):
        assert _pct(0.0) == "%0.00"

    def test_usd_format(self):
        assert _usd(12345.67) == "$12,345.67"

    def test_usd_small(self):
        assert _usd(0.5) == "$0.50"

    def test_header_contains_title(self):
        result = _header("TEST RAPORU")
        assert "TEST RAPORU" in result
        assert "=" in result

    def test_header_has_separator_lines(self):
        result = _header("X")
        lines = result.strip().split("\n")
        # Should have separator above and below the title
        assert any("=" * 10 in line for line in lines)


# ---------------------------------------------------------------------------
# 4. report_risk
# ---------------------------------------------------------------------------

class TestReportRisk:

    def test_insufficient_data_zero_points(self):
        result = report_risk([], 0.40)
        assert "Yetersiz veri" in result

    def test_insufficient_data_one_point(self):
        pts = _make_points(("2025-01-01", 100, {}))
        result = report_risk(pts, 0.40)
        assert "Yetersiz veri" in result

    def test_same_day_snapshots(self):
        pts = _make_points(
            ("2025-01-01", 100, {}),
            ("2025-01-01", 110, {}),
        )
        result = report_risk(pts, 0.40)
        assert "sure yetersiz" in result

    def test_happy_path_two_snapshots(self):
        pts = _make_points(
            ("2025-01-01", 1000, _rich_meta(policy_rate=42.5)),
            ("2025-04-01", 1100, _rich_meta(policy_rate=42.5)),
        )
        result = report_risk(pts, None)
        assert "Sharpe" in result
        assert "Sortino" in result
        assert "Max drawdown" in result
        assert "Calmar" in result
        assert "Yillik getiri" in result

    def test_happy_path_with_drawdown(self):
        pts = _make_points(
            ("2025-01-01", 1000, _rich_meta()),
            ("2025-02-01", 1200, _rich_meta()),
            ("2025-03-01", 900, _rich_meta()),
            ("2025-04-01", 1050, _rich_meta()),
        )
        result = report_risk(pts, 0.40)
        assert "Max drawdown" in result
        # Drawdown from 1200 to 900 = -25%
        assert "%-25.00" in result

    def test_risk_free_override_used(self):
        pts = _make_points(
            ("2025-01-01", 1000, _rich_meta()),
            ("2025-07-01", 1200, _rich_meta()),
        )
        result = report_risk(pts, 0.50)
        assert "%50.00" in result  # Rf line


# ---------------------------------------------------------------------------
# 5. report_benchmark
# ---------------------------------------------------------------------------

class TestReportBenchmark:

    def test_insufficient_data(self):
        pts = _make_points(("2025-01-01", 100, {}))
        result = report_benchmark(pts)
        assert "Yetersiz veri" in result

    def test_missing_benchmark_data(self):
        pts = _make_points(
            ("2025-01-01", 1000, _rich_meta()),
            ("2025-02-01", 1100, _rich_meta()),
        )
        result = report_benchmark(pts)
        assert "Benchmark verisi eksik" in result

    def test_happy_path_with_benchmark(self):
        pts = _make_points(
            ("2025-01-01", 1000, _rich_meta(bist100_change_pct=0)),
            ("2025-02-01", 1100, _rich_meta(bist100_change_pct=5.0)),
            ("2025-03-01", 1150, _rich_meta(bist100_change_pct=3.0)),
        )
        result = report_benchmark(pts)
        assert "Portfoy toplam getiri" in result
        assert "BIST100 toplam getiri" in result
        assert "Alpha" in result

    def test_three_snapshots_shows_table(self):
        pts = _make_points(
            ("2025-01-01", 1000, _rich_meta(bist100_change_pct=0)),
            ("2025-02-01", 1050, _rich_meta(bist100_change_pct=2.0)),
            ("2025-03-01", 1100, _rich_meta(bist100_change_pct=1.0)),
        )
        result = report_benchmark(pts)
        assert "Tarih" in result  # table header
        assert "Tracking error" in result


# ---------------------------------------------------------------------------
# 6. report_correlation
# ---------------------------------------------------------------------------

class TestReportCorrelation:

    def test_insufficient_data(self):
        pts = _make_points(("2025-01-01", 100, {}))
        result = report_correlation(pts)
        assert "Yetersiz veri" in result

    def test_no_ticker_pairs(self):
        pts = _make_points(
            ("2025-01-01", 100, _rich_meta(positions=[
                {"ticker": "AAPL", "kar_zarar_pct": 5.0},
            ])),
            ("2025-01-08", 110, _rich_meta(positions=[
                {"ticker": "AAPL", "kar_zarar_pct": 8.0},
            ])),
        )
        result = report_correlation(pts)
        assert "Yeterli ortak veri noktasi olan pozisyon cifti bulunamadi" in result

    def test_happy_path_with_pairs(self):
        pts = _make_points(
            ("2025-01-01", 100, _rich_meta(positions=[
                {"ticker": "AAPL", "kar_zarar_pct": 5.0, "portfoy_pay_yuzde": 50},
                {"ticker": "MSFT", "kar_zarar_pct": 3.0, "portfoy_pay_yuzde": 50},
            ])),
            ("2025-01-08", 110, _rich_meta(positions=[
                {"ticker": "AAPL", "kar_zarar_pct": 8.0, "portfoy_pay_yuzde": 50},
                {"ticker": "MSFT", "kar_zarar_pct": 6.0, "portfoy_pay_yuzde": 50},
            ])),
            ("2025-01-15", 115, _rich_meta(positions=[
                {"ticker": "AAPL", "kar_zarar_pct": 10.0, "portfoy_pay_yuzde": 50},
                {"ticker": "MSFT", "kar_zarar_pct": 9.0, "portfoy_pay_yuzde": 50},
            ])),
        )
        result = report_correlation(pts)
        assert "Pearson" in result
        assert "AAPL" in result
        assert "MSFT" in result

    def test_hhi_high_concentration(self):
        pts = _make_points(
            ("2025-01-01", 100, _rich_meta(positions=[
                {"ticker": "X", "portfoy_pay_yuzde": 90},
                {"ticker": "Y", "portfoy_pay_yuzde": 10},
            ])),
            ("2025-01-08", 110, _rich_meta(positions=[
                {"ticker": "X", "portfoy_pay_yuzde": 90},
                {"ticker": "Y", "portfoy_pay_yuzde": 10},
            ])),
        )
        result = report_correlation(pts)
        # HHI = 90^2 + 10^2 = 8200 -> "Yuksek konsantrasyon"
        assert "Yuksek konsantrasyon" in result

    def test_hhi_no_weights(self):
        pts = _make_points(
            ("2025-01-01", 100, _rich_meta(positions=[{"ticker": "X"}])),
            ("2025-01-08", 110, _rich_meta(positions=[{"ticker": "Y"}])),
        )
        result = report_correlation(pts)
        assert "agirlik verisi bulunamadi" in result


# ---------------------------------------------------------------------------
# 7. report_attribution
# ---------------------------------------------------------------------------

class TestReportAttribution:

    def test_insufficient_data(self):
        pts = _make_points(("2025-01-01", 100, {}))
        result = report_attribution(pts)
        assert "Yetersiz veri" in result

    def test_happy_path(self):
        positions = [
            {"ticker": "THYAO", "tip": "hisse_bist", "portfoy_pay_yuzde": 40,
             "kar_zarar_pct": 15, "deger_tl": 15200},
            {"ticker": "AAPL", "tip": "hisse_abd", "portfoy_pay_yuzde": 30,
             "kar_zarar_pct": 10, "deger_usd": 300},
            {"ticker": "ALTIN", "tip": "altin", "portfoy_pay_yuzde": 30,
             "kar_zarar_pct": 5, "deger_usd": 300},
        ]
        pts = _make_points(
            ("2025-01-01", 900, _rich_meta(positions=[])),
            ("2025-04-01", 1000, _rich_meta(positions=positions)),
        )
        result = report_attribution(pts)
        assert "TR Hisse" in result
        assert "ABD Hisse" in result
        assert "Emtia" in result
        assert "TOPLAM" in result

    def test_currency_exposure_from_meta(self):
        positions = [
            {"ticker": "X", "tip": "hisse_bist", "portfoy_pay_yuzde": 60,
             "kar_zarar_pct": 0, "deger_tl": 22800},
        ]
        ce = {"tl_pct": 75, "usd_pct": 25}
        pts = _make_points(
            ("2025-01-01", 900, _rich_meta()),
            ("2025-04-01", 1000, _rich_meta(
                positions=positions, currency_exposure=ce)),
        )
        result = report_attribution(pts)
        assert "TL" in result
        assert "USD" in result
        assert "UYARI" in result  # tl_pct > 70


# ---------------------------------------------------------------------------
# 8. report_stress
# ---------------------------------------------------------------------------

class TestReportStress:

    def test_no_points(self):
        result = report_stress([])
        assert "Snapshot bulunamadi" in result

    def test_happy_path_built_in_scenarios(self):
        positions = [
            {"ticker": "THYAO", "tip": "hisse_bist", "portfoy_pay_yuzde": 50,
             "deger_tl": 19000, "deger_usd": None},
            {"ticker": "AAPL", "tip": "hisse_abd", "portfoy_pay_yuzde": 50,
             "deger_usd": 500},
        ]
        pts = _make_points(
            ("2025-04-01", 1000, _rich_meta(positions=positions)),
        )
        result = report_stress(pts)
        assert "Kur Soku" in result
        assert "BIST Cokusu" in result
        assert "Stagflasyon" in result

    def test_custom_stress_params(self):
        positions = [
            {"ticker": "THYAO", "tip": "hisse_bist", "portfoy_pay_yuzde": 100,
             "deger_usd": 1000},
        ]
        pts = _make_points(
            ("2025-04-01", 1000, _rich_meta(positions=positions)),
        )
        result = report_stress(pts, custom_params="equity_tr:-25,fx:+10")
        assert "Ozel Senaryo" in result

    def test_parse_stress_params_basic(self):
        result = _parse_stress_params("equity_tr:-20,fx:+10")
        assert result == {"equity_tr": pytest.approx(-0.20), "fx": pytest.approx(0.10)}

    def test_parse_stress_params_empty(self):
        assert _parse_stress_params("") == {}

    def test_parse_stress_params_invalid_value(self, capsys):
        result = _parse_stress_params("equity_tr:abc")
        assert result == {}
        captured = capsys.readouterr()
        assert "parse edilemedi" in captured.err

    def test_currency_aware_tl_position(self):
        # TL position: when kur rises 20%, USD value should drop
        positions = [
            {"ticker": "THYAO", "tip": "hisse_bist", "portfoy_pay_yuzde": 100,
             "deger_tl": 38000, "deger_usd": None},
        ]
        pts = _make_points(
            ("2025-04-01", 1000, _rich_meta(positions=positions)),
        )
        result = report_stress(pts)
        # kur_soku_20 should reduce this TL-based position in USD terms
        assert "Kur Soku (USD/TRY +%20)" in result


# ---------------------------------------------------------------------------
# 9. report_rebalance
# ---------------------------------------------------------------------------

class TestReportRebalance:

    def test_no_points(self):
        result = report_rebalance([])
        assert "Snapshot bulunamadi" in result

    def test_no_target_allocation(self):
        positions = [
            {"ticker": "X", "tip": "hisse_bist", "portfoy_pay_yuzde": 100},
        ]
        pts = _make_points(
            ("2025-04-01", 1000, _rich_meta(positions=positions)),
        )
        result = report_rebalance(pts)
        assert "Hedef dagilim" in result
        assert "tanimlanmamis" in result

    def test_happy_path_drift_detected(self):
        positions = [
            {"ticker": "THYAO", "tip": "hisse_bist", "portfoy_pay_yuzde": 70},
            {"ticker": "AAPL", "tip": "hisse_abd", "portfoy_pay_yuzde": 30},
        ]
        target = {"equity_tr": 50.0, "equity_us": 50.0}
        pts = _make_points(
            ("2025-04-01", 1000, _rich_meta(
                positions=positions, target_allocation=target)),
        )
        result = report_rebalance(pts, threshold=5.0)
        # equity_tr 70 vs 50 -> +20 drift -> AZALT
        assert "AZALT" in result
        # equity_us 30 vs 50 -> -20 drift -> ARTIR
        assert "ARTIR" in result

    def test_no_drift_all_within_threshold(self):
        positions = [
            {"ticker": "THYAO", "tip": "hisse_bist", "portfoy_pay_yuzde": 52},
            {"ticker": "AAPL", "tip": "hisse_abd", "portfoy_pay_yuzde": 48},
        ]
        target = {"equity_tr": 50.0, "equity_us": 50.0}
        pts = _make_points(
            ("2025-04-01", 1000, _rich_meta(
                positions=positions, target_allocation=target)),
        )
        result = report_rebalance(pts, threshold=5.0)
        assert "Rebalance gerekli degil" in result

    def test_custom_threshold(self):
        positions = [
            {"ticker": "THYAO", "tip": "hisse_bist", "portfoy_pay_yuzde": 53},
            {"ticker": "AAPL", "tip": "hisse_abd", "portfoy_pay_yuzde": 47},
        ]
        target = {"equity_tr": 50.0, "equity_us": 50.0}
        pts = _make_points(
            ("2025-04-01", 1000, _rich_meta(
                positions=positions, target_allocation=target)),
        )
        # threshold=2 -> 3% drift triggers signal
        result = report_rebalance(pts, threshold=2.0)
        assert "AZALT" in result


# ---------------------------------------------------------------------------
# 10. report_costs
# ---------------------------------------------------------------------------

class TestReportCosts:

    def test_no_points(self):
        result = report_costs([])
        assert "Snapshot bulunamadi" in result

    def test_no_cost_data(self):
        positions = [{"ticker": "X", "tip": "hisse_bist"}]
        pts = _make_points(
            ("2025-04-01", 1000, _rich_meta(positions=positions)),
        )
        result = report_costs(pts)
        assert "Maliyet verisi" in result
        assert "bulunamadi" in result
        assert "komisyon_tl" in result  # format guidance

    def test_happy_path_with_costs(self):
        positions = [
            {"ticker": "THYAO", "tip": "hisse_bist",
             "costs": {"komisyon_tl": 150.0, "stopaj_tl": 80.0, "diger_tl": 0}},
            {"ticker": "AAPL", "tip": "hisse_abd",
             "costs": {"komisyon_tl": 50.0, "stopaj_tl": 20.0, "diger_tl": 10.0}},
        ]
        pts = _make_points(
            ("2025-01-01", 900, _rich_meta(positions=[])),
            ("2025-04-01", 1000, _rich_meta(positions=positions)),
        )
        result = report_costs(pts)
        assert "Toplam maliyet" in result
        assert "Komisyon" in result
        assert "Stopaj" in result
        assert "Brut getiri" in result
        assert "Net getiri" in result

    def test_costs_single_snapshot_no_brut_net(self):
        positions = [
            {"ticker": "X", "tip": "hisse_bist",
             "costs": {"komisyon_tl": 100.0, "stopaj_tl": 0, "diger_tl": 0}},
        ]
        pts = _make_points(
            ("2025-04-01", 1000, _rich_meta(positions=positions)),
        )
        result = report_costs(pts)
        assert "Toplam maliyet" in result
        # With only 1 snapshot, brut/net comparison not shown
        assert "Brut getiri" not in result


# ---------------------------------------------------------------------------
# 11. report_full
# ---------------------------------------------------------------------------

class TestReportFull:

    def test_full_report_contains_all_sections(self):
        positions = [
            {"ticker": "THYAO", "tip": "hisse_bist", "portfoy_pay_yuzde": 50,
             "kar_zarar_pct": 10, "deger_tl": 19000,
             "costs": {"komisyon_tl": 50, "stopaj_tl": 20, "diger_tl": 0}},
            {"ticker": "AAPL", "tip": "hisse_abd", "portfoy_pay_yuzde": 50,
             "kar_zarar_pct": 5, "deger_usd": 500,
             "costs": {"komisyon_tl": 30, "stopaj_tl": 10, "diger_tl": 0}},
        ]
        target = {"equity_tr": 50.0, "equity_us": 50.0}
        meta1 = _rich_meta(
            positions=[
                {"ticker": "THYAO", "tip": "hisse_bist", "portfoy_pay_yuzde": 50,
                 "kar_zarar_pct": 0, "deger_tl": 19000},
                {"ticker": "AAPL", "tip": "hisse_abd", "portfoy_pay_yuzde": 50,
                 "kar_zarar_pct": 0, "deger_usd": 450},
            ],
            bist100_change_pct=0,
        )
        meta2 = _rich_meta(
            positions=positions,
            bist100_change_pct=3.0,
            target_allocation=target,
        )
        pts = _make_points(
            ("2025-01-01", 900, meta1),
            ("2025-02-01", 950, meta1),
            ("2025-04-01", 1000, meta2),
        )
        result = report_full(pts, None, None, 5.0)
        assert "RISK METRIKLERI" in result
        assert "BENCHMARK" in result
        assert "KORELASYON" in result
        assert "ATRIBUSYON" in result
        assert "STRES TESTI" in result
        assert "REBALANCE" in result
        assert "MALIYET" in result

    def test_full_report_empty_points(self):
        result = report_full([], None, None, 5.0)
        assert "Yetersiz veri" in result
        assert "Snapshot bulunamadi" in result
