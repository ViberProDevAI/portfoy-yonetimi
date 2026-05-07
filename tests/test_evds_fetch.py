"""Tests for evds_fetch.py — pure logic only, network mocked."""

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import evds_fetch as evds  # noqa: E402


# ===================================================================
# summarize
# ===================================================================

class TestSummarize:
    """summarize() turns raw EVDS JSON into a markdown table."""

    def test_valid_data(self, evds_response_valid):
        result = evds.summarize(evds_response_valid, "TP.DK.USD.A.YTL")
        assert "TP.DK.USD.A.YTL" in result
        assert "TCMB EVDS" in result
        assert "5 gözlem" in result  # 5 items
        assert "35.1234" in result   # first value appears in table
        assert "35.6800" in result   # last value appears in table
        # Change summary should be present (>= 2 numeric items)
        assert "Değişim:" in result

    def test_first_last_change_calculation(self, evds_response_valid):
        result = evds.summarize(evds_response_valid, "TP.DK.USD.A.YTL")
        # first=35.1234, last=35.6800 -> change = (35.68/35.1234 - 1)*100 ~ +1.58%
        assert "+1.58%" in result or "+1.5" in result

    def test_empty_items(self, evds_response_empty):
        result = evds.summarize(evds_response_empty, "TP.DK.USD.A.YTL")
        assert "veri yok" in result

    def test_single_item(self, evds_response_single):
        result = evds.summarize(evds_response_single, "TP.PY.P01")
        assert "1 gözlem" in result
        assert "42.5000" in result
        # With only 1 numeric value, no change line is inserted
        assert "Değişim:" not in result

    def test_non_numeric_value_shown_as_empty(self, evds_response_non_numeric):
        result = evds.summarize(evds_response_non_numeric, "TP.AB.A1")
        assert "(boş)" in result

    def test_table_header_present(self, evds_response_valid):
        result = evds.summarize(evds_response_valid, "X")
        assert "| Tarih | Değer |" in result
        assert "|---|---|" in result

    def test_at_most_30_rows(self):
        """When items > 30, only the last 30 appear in the table."""
        items = [
            {"Tarih": f"{i:02d}-01-2025", "SER": f"{10.0 + i:.4f}"}
            for i in range(1, 41)
        ]
        data = {"items": items}
        result = evds.summarize(data, "SER")
        # Count table data rows (lines starting with "| " and containing a date)
        table_rows = [
            line for line in result.splitlines()
            if line.startswith("|") and "-01-2025" in line
        ]
        assert len(table_rows) == 30


# ===================================================================
# URL construction
# ===================================================================

class TestURLConstruction:
    """Verify the URL template produces correct date format and series encoding."""

    def test_date_format_dd_mm_yyyy(self):
        """EVDS expects DD-MM-YYYY, not YYYY-MM-DD."""
        url = evds.EVDS_BASE.format(
            series="TP.DK.USD.A.YTL",
            start="15-03-2025",
            end="14-04-2025",
            freq=5,
        )
        assert "startDate=15-03-2025" in url
        assert "endDate=14-04-2025" in url

    def test_series_in_url(self):
        url = evds.EVDS_BASE.format(
            series="TP.DK.USD.A.YTL",
            start="01-01-2025",
            end="31-01-2025",
            freq=5,
        )
        assert "series=TP.DK.USD.A.YTL" in url

    def test_frequency_in_url(self):
        url = evds.EVDS_BASE.format(
            series="TP.AB.A1",
            start="01-01-2025",
            end="31-01-2025",
            freq=12,
        )
        assert "frequency=12" in url

    def test_comma_separated_series(self):
        """Multiple series are comma-separated."""
        url = evds.EVDS_BASE.format(
            series="TP.AB.A1,TP.AB.B1",
            start="01-01-2025",
            end="31-01-2025",
            freq=12,
        )
        assert "TP.AB.A1,TP.AB.B1" in url


# ===================================================================
# Missing API key
# ===================================================================

class TestMissingAPIKey:
    """fetch() should raise RuntimeError when EVDS_API_KEY is unset."""

    def test_raises_without_api_key(self):
        with patch.dict("os.environ", {}, clear=True):
            with pytest.raises(RuntimeError, match="EVDS_API_KEY"):
                evds.fetch("TP.DK.USD.A.YTL", 30)

    def test_raises_with_empty_api_key(self):
        with patch.dict("os.environ", {"EVDS_API_KEY": ""}):
            with pytest.raises(RuntimeError, match="EVDS_API_KEY"):
                evds.fetch("TP.DK.USD.A.YTL", 30)
