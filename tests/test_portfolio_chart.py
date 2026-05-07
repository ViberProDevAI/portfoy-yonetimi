"""Tests for portfolio_chart.py — pure logic only, matplotlib mocked."""

import sys
import types
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Stub matplotlib before importing the module under test so the import-time
# `matplotlib.use("Agg")` and `import matplotlib.pyplot` don't need a real
# display or the full library installed in CI.
_mpl = types.ModuleType("matplotlib")
_mpl.use = MagicMock()
_mpl_dates = types.ModuleType("matplotlib.dates")
_mpl_pyplot = types.ModuleType("matplotlib.pyplot")
_mpl_pyplot.figure = MagicMock()
_mpl_pyplot.close = MagicMock()
_mpl_pyplot.cm = MagicMock()
sys.modules.setdefault("matplotlib", _mpl)
sys.modules.setdefault("matplotlib.pyplot", _mpl_pyplot)
sys.modules.setdefault("matplotlib.dates", _mpl_dates)

# Now import the module under test
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import portfolio_chart as pc  # noqa: E402


# ===================================================================
# parse_snapshot
# ===================================================================

class TestParseSnapshot:
    """parse_snapshot reads YAML frontmatter from a markdown file."""

    def test_valid_yaml(self, tmp_path, snapshot_yaml_valid):
        f = tmp_path / "snap.md"
        f.write_text(snapshot_yaml_valid, encoding="utf-8")
        result = pc.parse_snapshot(f)
        assert result is not None
        assert result["date"] == date(2025, 3, 15)
        assert result["total_value_usd"] == 48500.0
        assert len(result["positions"]) == 3

    def test_no_frontmatter_returns_none(self, tmp_path, snapshot_yaml_no_frontmatter):
        f = tmp_path / "no_fm.md"
        f.write_text(snapshot_yaml_no_frontmatter, encoding="utf-8")
        assert pc.parse_snapshot(f) is None

    def test_invalid_yaml_returns_none(self, tmp_path, snapshot_yaml_invalid):
        f = tmp_path / "bad.md"
        f.write_text(snapshot_yaml_invalid, encoding="utf-8")
        assert pc.parse_snapshot(f) is None

    def test_missing_fields_still_parses(self, tmp_path, snapshot_yaml_missing_fields):
        """parse_snapshot returns whatever YAML contains -- field checks are
        done later in collect_history."""
        f = tmp_path / "sparse.md"
        f.write_text(snapshot_yaml_missing_fields, encoding="utf-8")
        result = pc.parse_snapshot(f)
        assert result is not None
        assert "date" not in result
        assert result["note"] == "sadece bir not"

    def test_single_separator_returns_none(self, tmp_path):
        """Only one '---' means split produces fewer than 3 parts."""
        f = tmp_path / "one_sep.md"
        f.write_text("---\ndate: 2025-01-01\n", encoding="utf-8")
        assert pc.parse_snapshot(f) is None


# ===================================================================
# collect_history
# ===================================================================

class TestCollectHistory:
    """collect_history globs snapshot dir, parses, filters, sorts."""

    def test_empty_dir(self, tmp_path):
        with patch.object(pc, "SNAPSHOTS_DIR", tmp_path):
            assert pc.collect_history() == []

    def test_nonexistent_dir(self, tmp_path):
        with patch.object(pc, "SNAPSHOTS_DIR", tmp_path / "nope"):
            assert pc.collect_history() == []

    def test_single_snapshot(self, tmp_path, snapshot_yaml_valid):
        (tmp_path / "2025-03-15.md").write_text(snapshot_yaml_valid, encoding="utf-8")
        with patch.object(pc, "SNAPSHOTS_DIR", tmp_path):
            result = pc.collect_history()
        assert len(result) == 1
        assert result[0][0] == date(2025, 3, 15)
        assert result[0][1] == 48500.0

    def test_multiple_snapshots_sorted(self, tmp_path):
        older = (
            "---\ndate: 2025-01-01\ntotal_value_usd: 40000\n---\n"
        )
        newer = (
            "---\ndate: 2025-04-01\ntotal_value_usd: 50000\n---\n"
        )
        # Write in reverse filename order to confirm sorting by date
        (tmp_path / "b.md").write_text(newer, encoding="utf-8")
        (tmp_path / "a.md").write_text(older, encoding="utf-8")
        with patch.object(pc, "SNAPSHOTS_DIR", tmp_path):
            result = pc.collect_history()
        assert len(result) == 2
        assert result[0][0] < result[1][0], "Should be sorted ascending by date"

    def test_skips_snapshot_without_value(self, tmp_path, snapshot_yaml_missing_fields):
        (tmp_path / "sparse.md").write_text(snapshot_yaml_missing_fields, encoding="utf-8")
        with patch.object(pc, "SNAPSHOTS_DIR", tmp_path):
            assert pc.collect_history() == []

    def test_total_value_fallback(self, tmp_path, snapshot_yaml_total_value_alt):
        """Falls back to 'total_value' when 'total_value_usd' is absent."""
        (tmp_path / "alt.md").write_text(snapshot_yaml_total_value_alt, encoding="utf-8")
        with patch.object(pc, "SNAPSHOTS_DIR", tmp_path):
            result = pc.collect_history()
        assert len(result) == 1
        assert result[0][1] == 42000.0

    def test_skips_invalid_date_format(self, tmp_path):
        bad_date = "---\ndate: 'not-a-date'\ntotal_value_usd: 1000\n---\n"
        (tmp_path / "bad.md").write_text(bad_date, encoding="utf-8")
        with patch.object(pc, "SNAPSHOTS_DIR", tmp_path):
            assert pc.collect_history() == []


# ===================================================================
# project_linear
# ===================================================================

class TestProjectLinear:
    """project_linear computes linear extrapolation with +/-2sigma bands."""

    def test_basic_projection(self):
        dates = [date(2025, 1, 1), date(2025, 1, 11), date(2025, 1, 21)]
        pcts = [0.0, 5.0, 10.0]
        days = 10
        future_dates, mid, upper, lower = pc.project_linear(pcts, dates, days)

        assert len(future_dates) == days
        assert len(mid) == days
        assert len(upper) == days
        assert len(lower) == days

        # First future date is one day after the last historical date
        assert future_dates[0] == date(2025, 1, 22)

        # Slope = (10.0 - 0.0) / 20 days = 0.5 per day (uses last 5-or-fewer points)
        # With 3 points, n=3, recent = last 3, span = 20 days, slope = 0.5/day
        # mid[0] = 10.0 + 0.5 * 1 = 10.5
        assert mid[0] == pytest.approx(10.5, abs=0.01)

    def test_single_point_no_crash(self):
        """Single data point: span_days=0 -> avg_daily=0 -> flat projection."""
        dates = [date(2025, 6, 1)]
        pcts = [5.0]
        future_dates, mid, upper, lower = pc.project_linear(pcts, dates, 5)

        assert len(mid) == 5
        # Flat line since no slope
        for m in mid:
            assert m == pytest.approx(5.0)
        # No stdev either, so bands equal mid
        assert upper == mid
        assert lower == mid

    def test_same_day_points_division_by_zero(self):
        """All points on the same date -> span_days=0 -> avg_daily forced to 0."""
        d = date(2025, 1, 1)
        dates = [d, d, d]
        pcts = [0.0, 2.0, 4.0]
        future_dates, mid, upper, lower = pc.project_linear(pcts, dates, 3)

        # avg_daily = 0 due to zero span
        for m in mid:
            assert m == pytest.approx(4.0)

    def test_projection_length_matches_days_param(self):
        dates = [date(2025, 1, 1), date(2025, 1, 2)]
        pcts = [0.0, 1.0]
        for days in (1, 30, 180):
            future_dates, mid, _, _ = pc.project_linear(pcts, dates, days)
            assert len(future_dates) == days
            assert len(mid) == days

    def test_bands_widen_over_time(self):
        """When there is stdev, upper-lower gap should grow with sqrt(t)."""
        dates = [date(2025, 1, d) for d in range(1, 11)]
        # Zigzag returns to produce nonzero stdev
        pcts = [0.0, 2.0, 1.0, 3.0, 2.0, 4.0, 3.0, 5.0, 4.0, 6.0]
        _, mid, upper, lower = pc.project_linear(pcts, dates, 30)

        gap_first = upper[0] - lower[0]
        gap_last = upper[-1] - lower[-1]
        assert gap_last > gap_first, "Risk bands should widen over time"


# ===================================================================
# position_breakdown
# ===================================================================

class TestPositionBreakdown:
    """position_breakdown extracts (ticker, pct) from meta dict."""

    def test_normal_positions(self):
        meta = {
            "positions": [
                {"ticker": "AAPL", "portfoy_pay_yuzde": 35.0},
                {"ticker": "MSFT", "portfoy_pay_yuzde": 25.0},
                {"ticker": "GOOGL", "portfoy_pay_yuzde": 15.0},
            ]
        }
        result = pc.position_breakdown(meta)
        assert len(result) == 3
        tickers = [t for t, _ in result]
        assert "AAPL" in tickers
        assert "MSFT" in tickers

    def test_missing_pct_skipped(self):
        meta = {
            "positions": [
                {"ticker": "AAPL", "portfoy_pay_yuzde": 35.0},
                {"ticker": "MSFT"},  # no pct
            ]
        }
        result = pc.position_breakdown(meta)
        assert len(result) == 1
        assert result[0][0] == "AAPL"

    def test_empty_positions(self):
        assert pc.position_breakdown({"positions": []}) == []

    def test_no_positions_key(self):
        assert pc.position_breakdown({}) == []

    def test_none_positions(self):
        assert pc.position_breakdown({"positions": None}) == []

    def test_tiny_pct_filtered(self):
        """Positions with pct <= 0.01 are excluded."""
        meta = {
            "positions": [
                {"ticker": "DUST", "portfoy_pay_yuzde": 0.005},
                {"ticker": "BIG", "portfoy_pay_yuzde": 50.0},
            ]
        }
        result = pc.position_breakdown(meta)
        assert len(result) == 1
        assert result[0][0] == "BIG"

    def test_invalid_pct_type_skipped(self):
        meta = {
            "positions": [
                {"ticker": "BAD", "portfoy_pay_yuzde": "not_a_number"},
                {"ticker": "OK", "portfoy_pay_yuzde": 10.0},
            ]
        }
        result = pc.position_breakdown(meta)
        assert len(result) == 1
        assert result[0][0] == "OK"

    def test_missing_ticker_uses_placeholder(self):
        meta = {
            "positions": [
                {"portfoy_pay_yuzde": 20.0},
            ]
        }
        result = pc.position_breakdown(meta)
        assert len(result) == 1
        assert result[0][0] == "?"
