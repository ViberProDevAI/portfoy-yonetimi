"""Tests for tefas_fund.py v2 API — pure logic only, network mocked."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import tefas_fund as tf  # noqa: E402


# ===================================================================
# summarize_history  (price_data, info_data, code)
# ===================================================================

class TestSummarizeHistory:
    """summarize_history produces markdown summary from v2 API data."""

    def test_header(self, tefas_price_history_valid, tefas_fund_info_valid):
        result = tf.summarize_history(tefas_price_history_valid, tefas_fund_info_valid, "TI4")
        assert "TI4" in result
        assert "TEFAS" in result

    def test_price_change(self, tefas_price_history_valid, tefas_fund_info_valid):
        result = tf.summarize_history(tefas_price_history_valid, tefas_fund_info_valid, "TI4")
        assert "1.200000" in result
        assert "1.218000" in result

    def test_aum(self, tefas_price_history_valid, tefas_fund_info_valid):
        result = tf.summarize_history(tefas_price_history_valid, tefas_fund_info_valid, "TI4")
        assert "AUM:" in result
        assert "mlr TL" in result

    def test_holders(self, tefas_price_history_valid, tefas_fund_info_valid):
        result = tf.summarize_history(tefas_price_history_valid, tefas_fund_info_valid, "TI4")
        assert "atirimci" in result

    def test_observation_count(self, tefas_price_history_valid, tefas_fund_info_valid):
        result = tf.summarize_history(tefas_price_history_valid, tefas_fund_info_valid, "TI4")
        assert "7 gozlem" in result

    def test_empty_data(self, tefas_price_history_empty):
        result = tf.summarize_history(tefas_price_history_empty, None, "TI4")
        assert "veri yok" in result.lower() or "HATA" in result

    def test_none_result_list(self):
        result = tf.summarize_history({"resultList": None}, None, "XYZ")
        assert "veri yok" in result.lower() or "HATA" in result

    def test_single_row_no_volatility(self, tefas_price_history_single):
        result = tf.summarize_history(tefas_price_history_single, None, "AAK")
        assert "volatilite" not in result.lower()
        assert "drawdown" not in result.lower()

    def test_volatility_with_enough_data(self, tefas_price_history_valid, tefas_fund_info_valid):
        result = tf.summarize_history(tefas_price_history_valid, tefas_fund_info_valid, "TI4")
        assert "volatilite" in result.lower()

    def test_max_drawdown_present(self, tefas_price_history_valid, tefas_fund_info_valid):
        result = tf.summarize_history(tefas_price_history_valid, tefas_fund_info_valid, "TI4")
        assert "drawdown" in result.lower()

    def test_max_drawdown_negative(self, tefas_price_history_valid, tefas_fund_info_valid):
        result = tf.summarize_history(tefas_price_history_valid, tefas_fund_info_valid, "TI4")
        for line in result.splitlines():
            if "drawdown" in line.lower():
                assert "-" in line

    def test_data_sorted_by_date(self):
        price_data = {
            "resultList": [
                {"fonKodu": "TST", "tarih": "2025-04-10", "fiyat": 3.0},
                {"fonKodu": "TST", "tarih": "2025-04-01", "fiyat": 2.0},
                {"fonKodu": "TST", "tarih": "2025-04-05", "fiyat": 2.5},
            ]
        }
        result = tf.summarize_history(price_data, None, "TST")
        assert "2.000000" in result
        assert "3.000000" in result
        assert "+50.00%" in result

    def test_no_info_data(self, tefas_price_history_valid):
        """Works when info_data is None — just skips AUM/holder lines."""
        result = tf.summarize_history(tefas_price_history_valid, None, "TI4")
        assert "TI4" in result
        assert "1.200000" in result
        assert "AUM" not in result

    def test_category_shown(self, tefas_price_history_valid, tefas_fund_info_valid):
        result = tf.summarize_history(tefas_price_history_valid, tefas_fund_info_valid, "TI4")
        assert "Kategori" in result


# ===================================================================
# summarize_allocation  (allocations: list[dict], code)
# ===================================================================

class TestSummarizeAllocation:
    """summarize_allocation formats v2 allocation data."""

    def test_valid_allocation(self, tefas_allocation_valid):
        result = tf.summarize_allocation(tefas_allocation_valid, "TI4")
        assert "TI4" in result
        assert "dagilimi" in result.lower() or "Portfoy" in result
        assert "Hisse" in result

    def test_sorted_descending(self, tefas_allocation_valid):
        result = tf.summarize_allocation(tefas_allocation_valid, "TI4")
        lines = [l for l in result.splitlines() if l.startswith("- ")]
        assert "Hisse" in lines[0]

    def test_empty_allocation(self, tefas_allocation_empty):
        result = tf.summarize_allocation(tefas_allocation_empty, "TI4")
        assert "bulunamadi" in result.lower() or "HATA" in result

    def test_all_zero(self, tefas_allocation_all_zero):
        result = tf.summarize_allocation(tefas_allocation_all_zero, "ZERO")
        assert "%0.00" in result
        assert "Toplam" in result

    def test_total_present(self, tefas_allocation_valid):
        result = tf.summarize_allocation(tefas_allocation_valid, "TI4")
        assert "Toplam" in result

    def test_total_sums(self, tefas_allocation_valid):
        result = tf.summarize_allocation(tefas_allocation_valid, "TI4")
        assert "%98.5" in result


# ===================================================================
# _days_to_period
# ===================================================================

class TestDaysToPeriod:
    """_days_to_period maps arbitrary day counts to valid API periods."""

    def test_short_period(self):
        assert tf._days_to_period(7) == 1
        assert tf._days_to_period(30) == 1

    def test_medium_period(self):
        assert tf._days_to_period(60) == 3
        assert tf._days_to_period(90) == 3

    def test_long_period(self):
        assert tf._days_to_period(180) == 6
        assert tf._days_to_period(365) == 36

    def test_very_long(self):
        assert tf._days_to_period(1500) == 60
        assert tf._days_to_period(9999) == 60

    def test_zero_or_negative(self):
        assert tf._days_to_period(0) == 1
        assert tf._days_to_period(-5) == 1


# ===================================================================
# fetch_history backward compatibility wrapper
# ===================================================================

class TestFetchHistoryCompat:
    """fetch_history wraps new API into old format for portfolio_analytics."""

    def test_converts_to_old_format(self, monkeypatch):
        fake_price = {
            "resultList": [
                {"fonKodu": "T", "tarih": "2025-01-01", "fiyat": 1.5},
            ]
        }
        fake_info = {
            "resultList": [
                {"portBuyukluk": 2_000_000_000, "yatirimciSayi": 5000}
            ]
        }
        monkeypatch.setattr(tf, "fetch_price_history", lambda c, d: fake_price)
        monkeypatch.setattr(tf, "fetch_fund_info", lambda c: fake_info)

        result = tf.fetch_history("T", 30)
        assert "data" in result
        row = result["data"][0]
        assert row["TARIH"] == "2025-01-01"
        assert row["FIYAT"] == 1.5
        assert row["PORTFOYBUYUKLUK"] == 2_000_000_000
        assert row["KISISAYISI"] == 5000
