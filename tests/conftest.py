"""Shared fixtures for portfoy-yonetimi test suite."""

import pytest
from datetime import date


# ---------------------------------------------------------------------------
# portfolio_chart fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def snapshot_yaml_valid():
    """Valid YAML frontmatter with all expected fields."""
    return (
        "---\n"
        "date: 2025-03-15\n"
        "total_value_usd: 48500.0\n"
        "positions:\n"
        "  - ticker: AAPL\n"
        "    portfoy_pay_yuzde: 35.2\n"
        "  - ticker: MSFT\n"
        "    portfoy_pay_yuzde: 28.1\n"
        "  - ticker: GOOGL\n"
        "    portfoy_pay_yuzde: 20.0\n"
        "---\n"
        "# Snapshot notes\n"
        "Some markdown body text.\n"
    )


@pytest.fixture
def snapshot_yaml_missing_fields():
    """YAML frontmatter missing total_value_usd and date."""
    return (
        "---\n"
        "note: sadece bir not\n"
        "---\n"
        "Body.\n"
    )


@pytest.fixture
def snapshot_yaml_no_frontmatter():
    """Markdown without YAML frontmatter."""
    return "# Just a heading\nNo frontmatter here.\n"


@pytest.fixture
def snapshot_yaml_invalid():
    """Malformed YAML that will cause a parse error."""
    return (
        "---\n"
        "date: 2025-03-15\n"
        "  bad_indent: [unclosed\n"
        "---\n"
        "Body.\n"
    )


@pytest.fixture
def snapshot_yaml_total_value_alt():
    """Uses total_value instead of total_value_usd."""
    return (
        "---\n"
        "date: 2025-01-10\n"
        "total_value: 42000\n"
        "positions:\n"
        "  - ticker: BTC\n"
        "    portfoy_pay_yuzde: 60.0\n"
        "---\n"
    )


# ---------------------------------------------------------------------------
# EVDS fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def evds_response_valid():
    """Typical EVDS response with multiple items."""
    return {
        "items": [
            {"Tarih": "01-01-2025", "TP.DK.USD.A.YTL": "35.1234", "UNIXTIME": "1735689600"},
            {"Tarih": "02-01-2025", "TP.DK.USD.A.YTL": "35.2500", "UNIXTIME": "1735776000"},
            {"Tarih": "03-01-2025", "TP.DK.USD.A.YTL": "35.4000", "UNIXTIME": "1735862400"},
            {"Tarih": "06-01-2025", "TP.DK.USD.A.YTL": "35.5100", "UNIXTIME": "1736121600"},
            {"Tarih": "07-01-2025", "TP.DK.USD.A.YTL": "35.6800", "UNIXTIME": "1736208000"},
        ]
    }


@pytest.fixture
def evds_response_empty():
    """EVDS response with no items."""
    return {"items": []}


@pytest.fixture
def evds_response_single():
    """EVDS response with a single observation."""
    return {
        "items": [
            {"Tarih": "15-04-2025", "TP.PY.P01": "42.50", "UNIXTIME": "1744675200"},
        ]
    }


@pytest.fixture
def evds_response_non_numeric():
    """EVDS response where the value field is not a number."""
    return {
        "items": [
            {"Tarih": "01-01-2025", "TP.AB.A1": "N/A", "UNIXTIME": "1735689600"},
        ]
    }


# ---------------------------------------------------------------------------
# TEFAS fixtures — v2 API format (Mayıs 2026+)
# ---------------------------------------------------------------------------

@pytest.fixture
def tefas_price_history_valid():
    """Typical TEFAS v2 price history (fonFiyatBilgiGetir) with 7 rows."""
    return {
        "resultList": [
            {"fonKodu": "TI4", "fonUnvan": "Test Fon", "tarih": "2025-03-01", "fiyat": 1.200000},
            {"fonKodu": "TI4", "fonUnvan": "Test Fon", "tarih": "2025-03-02", "fiyat": 1.210000},
            {"fonKodu": "TI4", "fonUnvan": "Test Fon", "tarih": "2025-03-03", "fiyat": 1.195000},
            {"fonKodu": "TI4", "fonUnvan": "Test Fon", "tarih": "2025-03-04", "fiyat": 1.215000},
            {"fonKodu": "TI4", "fonUnvan": "Test Fon", "tarih": "2025-03-05", "fiyat": 1.225000},
            {"fonKodu": "TI4", "fonUnvan": "Test Fon", "tarih": "2025-03-06", "fiyat": 1.230000},
            {"fonKodu": "TI4", "fonUnvan": "Test Fon", "tarih": "2025-03-07", "fiyat": 1.218000},
        ]
    }


@pytest.fixture
def tefas_fund_info_valid():
    """Typical TEFAS v2 fund info (fonBilgiGetir)."""
    return {
        "resultList": [
            {
                "fonKodu": "TI4",
                "fonUnvan": "Test Fon",
                "sonFiyat": 1.218000,
                "gunlukGetiri": -0.9756,
                "portBuyukluk": 5_250_000_000,
                "yatirimciSayi": 122500,
                "fonKategori": "Değişken Fon",
                "kategoriDerece": 15,
                "kategoriFonSay": 171,
                "pazarPayi": 1.94,
            }
        ]
    }


@pytest.fixture
def tefas_price_history_empty():
    """Empty TEFAS v2 price history."""
    return {"resultList": []}


@pytest.fixture
def tefas_price_history_single():
    """TEFAS v2 price history with one row — not enough for volatility."""
    return {
        "resultList": [
            {"fonKodu": "AAK", "fonUnvan": "Test", "tarih": "2025-04-10", "fiyat": 2.500000},
        ]
    }


@pytest.fixture
def tefas_allocation_valid():
    """TEFAS v2 allocation (list[dict] with varlik/oran keys)."""
    return [
        {"varlik": "Hisse Senedi", "oran": 45.50},
        {"varlik": "Doviz", "oran": 12.30},
        {"varlik": "Devlet Tahvili", "oran": 20.10},
        {"varlik": "Ozel Sektor Tahvili", "oran": 5.50},
        {"varlik": "Eurobond", "oran": 3.20},
        {"varlik": "Kiymetli Maden", "oran": 8.40},
        {"varlik": "Mevduat", "oran": 2.00},
        {"varlik": "Repo", "oran": 1.50},
    ]


@pytest.fixture
def tefas_allocation_empty():
    """Empty TEFAS v2 allocation."""
    return []


@pytest.fixture
def tefas_allocation_all_zero():
    """TEFAS v2 allocation where every oran is zero."""
    return [
        {"varlik": "Hisse Senedi", "oran": 0.0},
        {"varlik": "Doviz", "oran": 0.0},
        {"varlik": "Devlet Tahvili", "oran": 0.0},
    ]
