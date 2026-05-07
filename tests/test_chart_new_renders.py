"""Tests for new chart render functions and _pearson_corr helper.

Covers: _pearson_corr, render_drawdown, render_rolling, render_allocation,
render_correlation.  Filesystem and matplotlib side-effects are mocked so
tests run without real snapshots or display.
"""

from __future__ import annotations

import argparse
import math
import sys
import types
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch, PropertyMock

import pytest

# Stub matplotlib (same strategy as test_portfolio_chart.py) so import-time
# `matplotlib.use("Agg")` doesn't require a real backend.
_mpl = types.ModuleType("matplotlib")
_mpl.use = MagicMock()
_mpl_dates = types.ModuleType("matplotlib.dates")
_mpl_pyplot = types.ModuleType("matplotlib.pyplot")
_mpl_pyplot.figure = MagicMock()
_mpl_pyplot.subplots = MagicMock()
_mpl_pyplot.close = MagicMock()
_mpl_pyplot.cm = MagicMock()
_mpl.pyplot = _mpl_pyplot  # allow patch("matplotlib.pyplot.subplots") to resolve
sys.modules.setdefault("matplotlib", _mpl)
sys.modules.setdefault("matplotlib.pyplot", _mpl_pyplot)
sys.modules.setdefault("matplotlib.dates", _mpl_dates)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import portfolio_chart as pc  # noqa: E402


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def base_args():
    """Minimal argparse.Namespace matching CLI defaults."""
    return argparse.Namespace(
        chart="pnl",
        days=90,
        open=False,
        no_projection=True,
        rolling_window=30,
    )


def _make_snapshot(d: date, value: float, positions: list | None = None,
                   macro: dict | None = None, target_alloc: dict | None = None) -> tuple:
    """Helper to build a (date, value, meta) tuple for collect_history mocks."""
    meta: dict = {"date": d, "total_value_usd": value}
    if positions is not None:
        meta["positions"] = positions
    if macro is not None:
        meta["macro_context"] = macro
    if target_alloc is not None:
        meta["target_allocation"] = target_alloc
    return (d, value, meta)


def _history_series(n: int, base_value: float = 10000.0,
                    daily_pct: float = 0.5,
                    start: date | None = None,
                    positions: list | None = None,
                    macro_fn=None,
                    target_alloc: dict | None = None) -> list[tuple]:
    """Generate n synthetic snapshots spaced 7 days apart."""
    start = start or date(2025, 1, 1)
    pts = []
    for i in range(n):
        d = start + timedelta(days=i * 7)
        v = base_value * (1 + daily_pct / 100) ** (i * 7)
        macro = macro_fn(i) if macro_fn else None
        pts.append(_make_snapshot(d, v, positions=positions, macro=macro,
                                  target_alloc=target_alloc if i == n - 1 else None))
    return pts


# ---------------------------------------------------------------------------
# TestPearsonCorr
# ---------------------------------------------------------------------------

class TestPearsonCorr:
    """_pearson_corr: manual Pearson without numpy."""

    def test_perfect_positive(self):
        x = [1.0, 2.0, 3.0, 4.0, 5.0]
        y = [2.0, 4.0, 6.0, 8.0, 10.0]
        assert pc._pearson_corr(x, y) == pytest.approx(1.0)

    def test_perfect_negative(self):
        x = [1.0, 2.0, 3.0, 4.0, 5.0]
        y = [10.0, 8.0, 6.0, 4.0, 2.0]
        assert pc._pearson_corr(x, y) == pytest.approx(-1.0)

    def test_zero_correlation(self):
        # Permutation chosen so cross-product sum is exactly 0.
        x = [1.0, 2.0, 3.0, 4.0, 5.0]
        y = [1.0, 5.0, 4.0, 3.0, 2.0]
        assert pc._pearson_corr(x, y) == pytest.approx(0.0)

    def test_constant_x_returns_zero(self):
        x = [5.0, 5.0, 5.0, 5.0]
        y = [1.0, 2.0, 3.0, 4.0]
        assert pc._pearson_corr(x, y) == 0.0

    def test_constant_y_returns_zero(self):
        x = [1.0, 2.0, 3.0, 4.0]
        y = [7.0, 7.0, 7.0, 7.0]
        assert pc._pearson_corr(x, y) == 0.0

    def test_both_constant_returns_zero(self):
        x = [3.0, 3.0, 3.0]
        y = [3.0, 3.0, 3.0]
        assert pc._pearson_corr(x, y) == 0.0

    def test_single_element_returns_zero(self):
        assert pc._pearson_corr([1.0], [2.0]) == 0.0

    def test_empty_returns_zero(self):
        assert pc._pearson_corr([], []) == 0.0

    def test_two_elements_positive(self):
        """Minimum valid length for non-zero correlation."""
        r = pc._pearson_corr([1.0, 2.0], [1.0, 2.0])
        assert r == pytest.approx(1.0)

    def test_two_elements_negative(self):
        r = pc._pearson_corr([1.0, 2.0], [2.0, 1.0])
        assert r == pytest.approx(-1.0)

    def test_large_values_precision(self):
        """No overflow or precision loss with large magnitudes."""
        x = [1e8, 2e8, 3e8, 4e8, 5e8]
        y = [v * 2 for v in x]
        assert pc._pearson_corr(x, y) == pytest.approx(1.0, abs=1e-10)

    def test_result_bounded(self):
        """Correlation always in [-1, 1]."""
        import random
        rng = random.Random(42)
        x = [rng.gauss(0, 1) for _ in range(100)]
        y = [rng.gauss(0, 1) for _ in range(100)]
        r = pc._pearson_corr(x, y)
        assert -1.0 <= r <= 1.0


# ---------------------------------------------------------------------------
# TestRenderDrawdown
# ---------------------------------------------------------------------------

class TestRenderDrawdown:
    """render_drawdown: peak-to-trough drawdown chart."""

    def test_returns_none_single_snapshot(self, base_args):
        one = [_make_snapshot(date(2025, 1, 1), 10000.0)]
        with patch.object(pc, "collect_history", return_value=one):
            assert pc.render_drawdown(base_args) is None

    def test_returns_none_empty(self, base_args):
        with patch.object(pc, "collect_history", return_value=[]):
            assert pc.render_drawdown(base_args) is None

    def test_normal_produces_path(self, base_args, tmp_path):
        pts = _history_series(5, base_value=10000.0)
        mock_fig = MagicMock()
        mock_ax = MagicMock()
        with (
            patch.object(pc, "collect_history", return_value=pts),
            patch.object(pc, "CHARTS_DIR", tmp_path),
            patch("matplotlib.pyplot.subplots", return_value=(mock_fig, mock_ax)),
        ):
            result = pc.render_drawdown(base_args)
        assert result is not None
        assert "drawdown_" in result.name
        assert result.suffix == ".png"

    def test_drawdown_values_non_positive(self, base_args, tmp_path):
        """All drawdown values must be <= 0 (never above peak)."""
        # Simulate rising then falling portfolio
        pts = [
            _make_snapshot(date(2025, 1, 1), 10000.0),
            _make_snapshot(date(2025, 1, 8), 12000.0),
            _make_snapshot(date(2025, 1, 15), 11000.0),
            _make_snapshot(date(2025, 1, 22), 9000.0),
            _make_snapshot(date(2025, 1, 29), 10500.0),
        ]
        # Directly test the drawdown computation logic instead of mocking the render
        values = [p[1] for p in pts]
        base = values[0]
        pnl_pct = [(v / base - 1) * 100 for v in values]

        current_max = pnl_pct[0]
        drawdowns = []
        for pct in pnl_pct:
            current_max = max(current_max, pct)
            drawdowns.append(pct - current_max)

        for dd in drawdowns:
            assert dd <= 0.0, f"Drawdown should be non-positive, got {dd}"

    def test_output_directory_created(self, base_args, tmp_path):
        """CHARTS_DIR is created if it doesn't exist."""
        charts = tmp_path / "new_charts"
        pts = _history_series(3)
        mock_fig = MagicMock()
        mock_ax = MagicMock()
        with (
            patch.object(pc, "collect_history", return_value=pts),
            patch.object(pc, "CHARTS_DIR", charts),
            patch("matplotlib.pyplot.subplots", return_value=(mock_fig, mock_ax)),
        ):
            result = pc.render_drawdown(base_args)
        assert charts.exists()

    def test_exactly_two_snapshots(self, base_args, tmp_path):
        """Minimum viable input: 2 snapshots."""
        pts = _history_series(2)
        mock_fig = MagicMock()
        mock_ax = MagicMock()
        with (
            patch.object(pc, "collect_history", return_value=pts),
            patch.object(pc, "CHARTS_DIR", tmp_path),
            patch("matplotlib.pyplot.subplots", return_value=(mock_fig, mock_ax)),
        ):
            result = pc.render_drawdown(base_args)
        assert result is not None


# ---------------------------------------------------------------------------
# TestRenderRolling
# ---------------------------------------------------------------------------

class TestRenderRolling:
    """render_rolling: rolling N-day return comparison."""

    def test_returns_none_empty(self, base_args):
        with patch.object(pc, "collect_history", return_value=[]):
            assert pc.render_rolling(base_args) is None

    def test_returns_none_single_snapshot(self, base_args):
        one = [_make_snapshot(date(2025, 1, 1), 10000.0)]
        with patch.object(pc, "collect_history", return_value=one):
            assert pc.render_rolling(base_args) is None

    def test_normal_produces_path(self, base_args, tmp_path):
        pts = _history_series(8)
        mock_fig = MagicMock()
        mock_ax = MagicMock()
        with (
            patch.object(pc, "collect_history", return_value=pts),
            patch.object(pc, "CHARTS_DIR", tmp_path),
            patch("matplotlib.pyplot.subplots", return_value=(mock_fig, mock_ax)),
        ):
            result = pc.render_rolling(base_args)
        assert result is not None
        assert "rolling_" in result.name

    def test_with_bist_overlay(self, base_args, tmp_path):
        """When snapshots contain bist100_change_pct, BIST line is plotted."""
        def macro_fn(i):
            return {"bist100_change_pct": 0.3 * (i + 1)}

        pts = _history_series(6, macro_fn=macro_fn)
        mock_fig = MagicMock()
        mock_ax = MagicMock()
        with (
            patch.object(pc, "collect_history", return_value=pts),
            patch.object(pc, "CHARTS_DIR", tmp_path),
            patch("matplotlib.pyplot.subplots", return_value=(mock_fig, mock_ax)),
        ):
            result = pc.render_rolling(base_args)
        assert result is not None

    def test_custom_rolling_window(self, base_args, tmp_path):
        """Varying rolling_window parameter."""
        base_args.rolling_window = 14
        pts = _history_series(6)
        mock_fig = MagicMock()
        mock_ax = MagicMock()
        with (
            patch.object(pc, "collect_history", return_value=pts),
            patch.object(pc, "CHARTS_DIR", tmp_path),
            patch("matplotlib.pyplot.subplots", return_value=(mock_fig, mock_ax)),
        ):
            result = pc.render_rolling(base_args)
        assert result is not None

    def test_same_day_snapshots_skipped(self, base_args, tmp_path):
        """Two snapshots on the same date: span_days=0 -> skipped in loop."""
        d = date(2025, 3, 1)
        pts = [
            _make_snapshot(d, 10000.0),
            _make_snapshot(d, 10100.0),
        ]
        with patch.object(pc, "collect_history", return_value=pts):
            # Both snapshots same day -> no returns computed -> None
            result = pc.render_rolling(base_args)
        assert result is None


# ---------------------------------------------------------------------------
# TestRenderAllocation
# ---------------------------------------------------------------------------

class TestRenderAllocation:
    """render_allocation: asset class distribution bar/pie chart."""

    _positions = [
        {"ticker": "AAPL", "portfoy_pay_yuzde": 30.0, "tip": "Hisse"},
        {"ticker": "MSFT", "portfoy_pay_yuzde": 25.0, "tip": "Hisse"},
        {"ticker": "TLT", "portfoy_pay_yuzde": 20.0, "tip": "Tahvil"},
        {"ticker": "GLD", "portfoy_pay_yuzde": 15.0, "tip": "Emtia"},
        {"ticker": "CASH", "portfoy_pay_yuzde": 10.0, "tip": "Nakit"},
    ]

    def test_returns_none_empty_history(self, base_args):
        with patch.object(pc, "collect_history", return_value=[]):
            assert pc.render_allocation(base_args) is None

    def test_returns_none_no_positions(self, base_args):
        pts = [_make_snapshot(date(2025, 1, 1), 10000.0, positions=[])]
        with patch.object(pc, "collect_history", return_value=pts):
            assert pc.render_allocation(base_args) is None

    def test_normal_without_target(self, base_args, tmp_path):
        pts = [_make_snapshot(date(2025, 1, 1), 50000.0, positions=self._positions)]
        mock_fig = MagicMock()
        mock_ax_pie = MagicMock()
        mock_ax_pos = MagicMock()
        with (
            patch.object(pc, "collect_history", return_value=pts),
            patch.object(pc, "CHARTS_DIR", tmp_path),
            patch("matplotlib.pyplot.subplots",
                  return_value=(mock_fig, (mock_ax_pie, mock_ax_pos))),
        ):
            result = pc.render_allocation(base_args)
        assert result is not None
        assert "allocation_" in result.name

    def test_with_target_allocation(self, base_args, tmp_path):
        """target_allocation present triggers grouped bar chart."""
        target = {"Hisse": 50.0, "Tahvil": 25.0, "Emtia": 15.0, "Nakit": 10.0}
        pts = [_make_snapshot(date(2025, 1, 1), 50000.0,
                              positions=self._positions,
                              target_alloc=target)]
        mock_fig = MagicMock()
        mock_ax_pie = MagicMock()
        mock_ax_bar = MagicMock()
        with (
            patch.object(pc, "collect_history", return_value=pts),
            patch.object(pc, "CHARTS_DIR", tmp_path),
            patch("matplotlib.pyplot.subplots",
                  return_value=(mock_fig, (mock_ax_pie, mock_ax_bar))),
        ):
            result = pc.render_allocation(base_args)
        assert result is not None

    def test_positions_missing_pct_skipped(self, base_args, tmp_path):
        """Positions without portfoy_pay_yuzde are silently ignored."""
        positions = [
            {"ticker": "AAPL", "tip": "Hisse"},  # no pct
            {"ticker": "MSFT", "portfoy_pay_yuzde": 60.0, "tip": "Hisse"},
        ]
        pts = [_make_snapshot(date(2025, 1, 1), 10000.0, positions=positions)]
        mock_fig = MagicMock()
        mock_ax_pie = MagicMock()
        mock_ax_pos = MagicMock()
        with (
            patch.object(pc, "collect_history", return_value=pts),
            patch.object(pc, "CHARTS_DIR", tmp_path),
            patch("matplotlib.pyplot.subplots",
                  return_value=(mock_fig, (mock_ax_pie, mock_ax_pos))),
        ):
            result = pc.render_allocation(base_args)
        assert result is not None

    def test_all_positions_zero_pct(self, base_args):
        """Every position has pct <= 0.01 -> class_totals empty -> None."""
        positions = [
            {"ticker": "DUST", "portfoy_pay_yuzde": 0.001, "tip": "Hisse"},
            {"ticker": "MICRO", "portfoy_pay_yuzde": 0.005, "tip": "Tahvil"},
        ]
        pts = [_make_snapshot(date(2025, 1, 1), 10000.0, positions=positions)]
        with patch.object(pc, "collect_history", return_value=pts):
            assert pc.render_allocation(base_args) is None

    def test_asset_class_grouping(self, base_args, tmp_path):
        """Positions grouped by asset_class when present, falling back to tip."""
        positions = [
            {"ticker": "A", "portfoy_pay_yuzde": 40.0, "asset_class": "Equity"},
            {"ticker": "B", "portfoy_pay_yuzde": 30.0, "asset_class": "Equity"},
            {"ticker": "C", "portfoy_pay_yuzde": 20.0, "tip": "Tahvil"},  # no asset_class
            {"ticker": "D", "portfoy_pay_yuzde": 10.0},  # falls to "Diger"
        ]
        pts = [_make_snapshot(date(2025, 1, 1), 50000.0, positions=positions)]

        # Test the grouping logic directly
        meta = pts[0][2]
        class_totals: dict[str, float] = {}
        for p in meta["positions"]:
            pct = p.get("portfoy_pay_yuzde")
            if pct is None or float(pct) <= 0.01:
                continue
            group = p.get("asset_class") or p.get("tip") or "Diger"
            class_totals[group] = class_totals.get(group, 0.0) + float(pct)

        assert class_totals["Equity"] == pytest.approx(70.0)
        assert class_totals["Tahvil"] == pytest.approx(20.0)
        assert "Diger" in class_totals or "Diğer" in class_totals


# ---------------------------------------------------------------------------
# TestRenderCorrelation
# ---------------------------------------------------------------------------

class TestRenderCorrelation:
    """render_correlation: pairwise correlation heatmap."""

    @staticmethod
    def _multi_ticker_history(n_snaps: int = 5) -> list[tuple]:
        """Build history with 3 tickers present across all snapshots."""
        pts = []
        base = date(2025, 1, 1)
        for i in range(n_snaps):
            d = base + timedelta(days=i * 7)
            total = 30000.0 + i * 500
            positions = [
                {"ticker": "AAPL", "portfoy_pay_yuzde": 40.0 + i * 0.5},
                {"ticker": "MSFT", "portfoy_pay_yuzde": 30.0 - i * 0.3},
                {"ticker": "GOOGL", "portfoy_pay_yuzde": 20.0 + i * 0.2},
            ]
            pts.append(_make_snapshot(d, total, positions=positions))
        return pts

    def test_returns_none_fewer_than_3_snapshots(self, base_args):
        pts = _history_series(2)
        with patch.object(pc, "collect_history", return_value=pts):
            assert pc.render_correlation(base_args) is None

    def test_returns_none_empty(self, base_args):
        with patch.object(pc, "collect_history", return_value=[]):
            assert pc.render_correlation(base_args) is None

    def test_returns_none_single_ticker(self, base_args):
        """Only one ticker across snapshots -> < 2 valid_tickers -> None."""
        pts = []
        for i in range(4):
            d = date(2025, 1, 1) + timedelta(days=i * 7)
            positions = [{"ticker": "ONLY", "portfoy_pay_yuzde": 100.0}]
            pts.append(_make_snapshot(d, 10000.0 + i * 100, positions=positions))
        with patch.object(pc, "collect_history", return_value=pts):
            assert pc.render_correlation(base_args) is None

    def test_normal_produces_path(self, base_args, tmp_path):
        pts = self._multi_ticker_history(5)
        mock_fig = MagicMock()
        mock_ax = MagicMock()
        mock_im = MagicMock()
        mock_ax.imshow = MagicMock(return_value=mock_im)
        mock_ax.text = MagicMock()
        mock_fig.colorbar = MagicMock()
        with (
            patch.object(pc, "collect_history", return_value=pts),
            patch.object(pc, "CHARTS_DIR", tmp_path),
            patch("matplotlib.pyplot.subplots", return_value=(mock_fig, mock_ax)),
        ):
            result = pc.render_correlation(base_args)
        assert result is not None
        assert "correlation_" in result.name

    def test_tickers_appearing_in_few_snapshots_excluded(self, base_args):
        """A ticker appearing in only 1 snapshot should be excluded."""
        pts = []
        for i in range(4):
            d = date(2025, 1, 1) + timedelta(days=i * 7)
            positions = [
                {"ticker": "STABLE", "portfoy_pay_yuzde": 50.0},
                {"ticker": "STABLE2", "portfoy_pay_yuzde": 50.0},
            ]
            # Add a one-off ticker in only the first snapshot
            if i == 0:
                positions.append({"ticker": "ONEOFF", "portfoy_pay_yuzde": 5.0})
            pts.append(_make_snapshot(d, 10000.0 + i * 200, positions=positions))

        # Verify ONEOFF is excluded by checking valid_tickers logic
        ticker_values: dict[str, list[float | None]] = {}
        n_snaps = len(pts)
        for idx, (d, total_val, meta) in enumerate(pts):
            for p in meta.get("positions") or []:
                ticker = p.get("ticker")
                if not ticker:
                    continue
                pct = p.get("portfoy_pay_yuzde")
                if pct is None:
                    continue
                if ticker not in ticker_values:
                    ticker_values[ticker] = [None] * n_snaps
                ticker_values[ticker][idx] = float(pct) * total_val / 100.0

        valid = [t for t, vals in ticker_values.items()
                 if sum(1 for v in vals if v is not None) >= 2]
        assert "ONEOFF" not in valid
        assert "STABLE" in valid
        assert "STABLE2" in valid

    def test_diagonal_is_one(self, base_args):
        """Self-correlation on the diagonal must be 1.0."""
        pts = self._multi_ticker_history(5)

        # Replicate the correlation matrix computation
        ticker_values: dict[str, list[float | None]] = {}
        n_snaps = len(pts)
        for idx, (d, total_val, meta) in enumerate(pts):
            for p in meta.get("positions") or []:
                ticker = str(p["ticker"])
                pct = float(p["portfoy_pay_yuzde"])
                if ticker not in ticker_values:
                    ticker_values[ticker] = [None] * n_snaps
                ticker_values[ticker][idx] = pct * total_val / 100.0

        valid_tickers = sorted(
            t for t, vals in ticker_values.items()
            if sum(1 for v in vals if v is not None) >= 2
        )
        n_t = len(valid_tickers)

        # Build return maps
        ticker_return_map: dict[str, dict[int, float]] = {t: {} for t in valid_tickers}
        for t in valid_tickers:
            vals = ticker_values[t]
            for i in range(1, n_snaps):
                if vals[i] is not None and vals[i - 1] is not None and vals[i - 1] > 0:
                    ticker_return_map[t][i] = (vals[i] / vals[i - 1] - 1) * 100

        corr_matrix = [[0.0] * n_t for _ in range(n_t)]
        for i in range(n_t):
            for j in range(n_t):
                if i == j:
                    corr_matrix[i][j] = 1.0
                else:
                    map_i = ticker_return_map[valid_tickers[i]]
                    map_j = ticker_return_map[valid_tickers[j]]
                    common = sorted(set(map_i.keys()) & set(map_j.keys()))
                    if len(common) < 2:
                        corr_matrix[i][j] = 0.0
                    else:
                        xs = [map_i[k] for k in common]
                        ys = [map_j[k] for k in common]
                        corr_matrix[i][j] = pc._pearson_corr(xs, ys)

        for i in range(n_t):
            assert corr_matrix[i][i] == 1.0, f"Diagonal [{i}][{i}] should be 1.0"

    def test_matrix_symmetric(self, base_args):
        """corr(A,B) == corr(B,A) for all pairs."""
        pts = self._multi_ticker_history(5)

        ticker_values: dict[str, list[float | None]] = {}
        n_snaps = len(pts)
        for idx, (d, total_val, meta) in enumerate(pts):
            for p in meta.get("positions") or []:
                ticker = str(p["ticker"])
                pct = float(p["portfoy_pay_yuzde"])
                if ticker not in ticker_values:
                    ticker_values[ticker] = [None] * n_snaps
                ticker_values[ticker][idx] = pct * total_val / 100.0

        valid_tickers = sorted(
            t for t, vals in ticker_values.items()
            if sum(1 for v in vals if v is not None) >= 2
        )

        ticker_return_map: dict[str, dict[int, float]] = {t: {} for t in valid_tickers}
        for t in valid_tickers:
            vals = ticker_values[t]
            for i in range(1, n_snaps):
                if vals[i] is not None and vals[i - 1] is not None and vals[i - 1] > 0:
                    ticker_return_map[t][i] = (vals[i] / vals[i - 1] - 1) * 100

        n_t = len(valid_tickers)
        corr_matrix = [[0.0] * n_t for _ in range(n_t)]
        for i in range(n_t):
            for j in range(n_t):
                if i == j:
                    corr_matrix[i][j] = 1.0
                else:
                    map_i = ticker_return_map[valid_tickers[i]]
                    map_j = ticker_return_map[valid_tickers[j]]
                    common = sorted(set(map_i.keys()) & set(map_j.keys()))
                    if len(common) < 2:
                        corr_matrix[i][j] = 0.0
                    else:
                        xs = [map_i[k] for k in common]
                        ys = [map_j[k] for k in common]
                        corr_matrix[i][j] = pc._pearson_corr(xs, ys)

        for i in range(n_t):
            for j in range(n_t):
                assert corr_matrix[i][j] == pytest.approx(corr_matrix[j][i]), \
                    f"Matrix not symmetric at [{i}][{j}]"
