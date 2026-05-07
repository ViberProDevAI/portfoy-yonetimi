#!/usr/bin/env python3
"""TEFAS fund data fetcher — v2 API.

2026 itibarıyla eski /api/DB/BindHistory* uçları kaldırıldı.
Yeni API: /api/funds/ altında JSON POST endpointleri.

Kullanılabilir endpointler:
  - fonFiyatBilgiGetir : Fiyat geçmişi (periyod: 1,3,6,12,36,60 ay)
  - fonBilgiGetir      : Anlık fon bilgisi (AUM, yatırımcı, kategori)
  - fonGetiriBazliBilgiGetir : Tüm fonları listeleme (getiri bazlı)

Portföy dağılımı (composition) artık API ile sunulmuyor;
FonAnaliz.aspx sayfasından HTML scraping ile çekiliyor.

Usage:
    python3 tefas_fund.py --code TI4 --days 30
    python3 tefas_fund.py --code TI4 --days 90 --json
    python3 tefas_fund.py --code TI4 --info
    python3 tefas_fund.py --code TI4 --composition
    python3 tefas_fund.py --code TI4 --composition --json
"""

import argparse
import json
import os
import ssl
import sys
from datetime import datetime, timedelta
import urllib.request
import urllib.error

# --- Yeni TEFAS API uçları (Mayıs 2026 itibarıyla çalışıyor) ---
TEFAS_BASE = "https://www.tefas.gov.tr"
TEFAS_PRICE_HISTORY = f"{TEFAS_BASE}/api/funds/fonFiyatBilgiGetir"
TEFAS_FUND_INFO = f"{TEFAS_BASE}/api/funds/fonBilgiGetir"
TEFAS_FUND_LIST = f"{TEFAS_BASE}/api/funds/fonGetiriBazliBilgiGetir"
TEFAS_PAGE = f"{TEFAS_BASE}/FonAnaliz.aspx"

# Geçerli periyod değerleri (ay): 1, 3, 6, 12, 36, 60
VALID_PERIODS = {1, 3, 6, 12, 36, 60}

HEADERS_JSON = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Safari/605.1.15",
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json",
    "Origin": TEFAS_BASE,
    "Referer": f"{TEFAS_BASE}/FonAnaliz.aspx",
}



def _make_ssl_context():
    """SSL context: certifi > sistem default. FINANSCI_SSL_INSECURE=1 son çare."""
    if os.environ.get("FINANSCI_SSL_INSECURE") == "1":
        print("SSL dogrulama devre disi — yalnizca gecici hata ayiklama icin. "
              "Kalici cozum: pip3 install --upgrade certifi", file=sys.stderr)
        return ssl._create_unverified_context()
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def _post_json(url: str, payload: dict) -> dict:
    """JSON POST istegi gonder, yaniti dict olarak don."""
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=HEADERS_JSON, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30, context=_make_ssl_context()) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as e:
        msg = str(getattr(e, "reason", e))
        if "SSL" in msg or "certificate" in msg.lower():
            raise RuntimeError(
                f"SSL dogrulama hatasi: {msg}\n\n"
                "Cozum secenekleri:\n"
                "  1) pip3 install --upgrade certifi\n"
                "  2) macOS Python.org install ise: "
                "'/Applications/Python 3.X/Install Certificates.command'\n"
                "  3) Gecici bypass: export FINANSCI_SSL_INSECURE=1"
            )
        raise


def _days_to_period(days: int) -> int:
    """Gun sayisini API'nin kabul ettigi ay periyoduna cevir.

    API sadece {1, 3, 6, 12, 36, 60} ay kabul ediyor.
    Verilen gun sayisina en yakin ust periyodu secer.
    """
    months = max(1, days / 30)
    for p in sorted(VALID_PERIODS):
        if months <= p:
            return p
    return 60


# ── Veri cekme fonksiyonlari ──────────────────────────────────────


def fetch_price_history(code: str, days: int) -> dict:
    """Fon fiyat gecmisini cek.

    Yani API periyod bazli calisir (1/3/6/12/36/60 ay).
    Donus: {"resultList": [{"fonKodu", "fonUnvan", "tarih", "fiyat", ...}, ...]}
    """
    period = _days_to_period(days)
    payload = {
        "fonKodu": code.upper(),
        "dil": "TR",
        "periyod": period,
    }
    return _post_json(TEFAS_PRICE_HISTORY, payload)


def fetch_fund_info(code: str) -> dict:
    """Anlik fon bilgisi cek (AUM, yatirimci sayisi, kategori vb).

    Donus: {"resultList": [{"fonKodu", "sonFiyat", "gunlukGetiri",
            "portBuyukluk", "yatirimciSayi", "fonKategori", ...}]}
    """
    payload = {"fonKodu": code.upper(), "dil": "TR"}
    return _post_json(TEFAS_FUND_INFO, payload)


def fetch_allocation_html(code: str) -> list[dict]:
    """Portfoy dagilimini cek.

    SINIRLILIK: TEFAS yeni API'da portfoy dagilimi endpointi sunmuyor
    (eski BindHistoryAllocation kaldirildi). Sayfa ise F5/TSPD bot
    korumasinin arkasinda oldugundan urllib ile ham HTML cekilemiyor.

    Bu fonksiyon Chrome MCP (browser otomasyonu) veya tefas-crawler
    gibi headless browser kullanan bir arac olmadan calisMAZ.

    Gecici cozum: Claude Code ortaminda WebFetch veya Chrome MCP
    araclariyla FonAnaliz.aspx sayfasi render edilip "Fon Varlik Dagilimi"
    bolumu okunabilir.

    Donus: [{"varlik": "Hisse Senedi", "oran": 11.38}, ...]
    """
    # API endpointi mevcut degil, HTML bot-korumasinin arkasinda.
    # Bu fonksiyon bos liste doner, caller uygun hata mesaji gosterir.
    print(
        f"UYARI: {code} portfoy dagilimi API uzerinden alinamiyor.\n"
        "TEFAS yeni API'da allocation endpointi yok.\n"
        "Sayfa bot korumasinin arkasinda (F5/TSPD challenge).\n"
        "Chrome MCP veya WebFetch ile browser uzerinden cekilmeli.",
        file=sys.stderr,
    )
    return []


# ── Ozet formatlamalari ───────────────────────────────────────────


def summarize_history(price_data: dict, info_data: dict, code: str) -> str:
    """Fiyat gecmisi + anlik bilgiyi birlestirip ozet uret."""
    rows = price_data.get("resultList") or []
    if not rows:
        return f"HATA: {code} icin fiyat verisi yok. Fon kodu dogru mu?"

    rows = sorted(rows, key=lambda r: r.get("tarih", ""))
    first = rows[0]
    last = rows[-1]

    first_p = float(first.get("fiyat", 0))
    last_p = float(last.get("fiyat", 0))
    pct = (last_p / first_p - 1) * 100 if first_p else 0.0

    out = [
        f"# {code} — TEFAS ozeti",
        "",
        f"- Aralik: {first['tarih']} -> {last['tarih']} ({len(rows)} gozlem)",
        f"- Fiyat: {first_p:.6f} -> {last_p:.6f} TL  ({pct:+.2f}%)",
    ]

    # Anlik bilgi (AUM, yatirimci) varsa ekle
    info_rows = (info_data or {}).get("resultList") or []
    if info_rows:
        info = info_rows[0]
        aum = float(info.get("portBuyukluk", 0))
        holders = int(info.get("yatirimciSayi", 0))
        daily_ret = float(info.get("gunlukGetiri", 0))
        category = info.get("fonKategori", "?")
        market_share = float(info.get("pazarPayi", 0))

        out.append(f"- AUM: {aum/1e9:.2f} mlr TL")
        out.append(f"- Yatirimci sayisi: {holders:,}")
        out.append(f"- Gunluk getiri: {daily_ret:+.4f}%")
        out.append(f"- Kategori: {category} (pazar payi: %{market_share:.2f})")

    # Volatilite
    if len(rows) > 5:
        prices = [float(r.get("fiyat", 0)) for r in rows if float(r.get("fiyat", 0)) > 0]
        if len(prices) >= 2:
            returns = [(prices[i] / prices[i - 1] - 1) for i in range(1, len(prices))]
            mean_r = sum(returns) / len(returns)
            var = sum((r - mean_r) ** 2 for r in returns) / len(returns)
            std = var ** 0.5
            ann_vol = std * (252 ** 0.5) * 100
            out.append(f"- Yilliklandirilmis volatilite (basit): {ann_vol:.1f}%")

            peak = prices[0]
            max_dd = 0.0
            for p in prices:
                if p > peak:
                    peak = p
                dd = (p / peak - 1) * 100
                if dd < max_dd:
                    max_dd = dd
            out.append(f"- Max drawdown: {max_dd:.2f}%")

    return "\n".join(out)


def summarize_allocation(allocations: list[dict], code: str) -> str:
    """Portfoy dagilimini formatla."""
    if not allocations:
        return (
            f"HATA: {code} icin portfoy dagilimi bulunamadi.\n"
            "Olasi nedenler: fon kodu hatali, sayfa yapisi degismis, "
            "veya fon artik TEFAS'ta listelenmiyor."
        )
    out = [f"# {code} — Portfoy dagilimi", ""]
    total = 0.0
    for item in allocations:
        out.append(f"- {item['varlik']}: %{item['oran']:.2f}")
        total += item["oran"]
    out.append("")
    out.append(f"_Toplam: %{total:.1f}_")
    return "\n".join(out)


# ── Eski API uyumlulugu ───────────────────────────────────────────


def fetch_history(code: str, days: int) -> dict:
    """Eski arayuz uyumlulugu: fetch_price_history cagir,
    sonucu eski formata cevir (data[] + FIYAT/TARIH/PORTFOYBUYUKLUK).
    """
    price_data = fetch_price_history(code, days)
    info_data = fetch_fund_info(code)

    rows = price_data.get("resultList") or []
    info_rows = (info_data or {}).get("resultList") or []
    info = info_rows[0] if info_rows else {}

    # Eski formata donustur
    converted = []
    for r in rows:
        converted.append({
            "TARIH": r.get("tarih", ""),
            "FIYAT": r.get("fiyat", 0),
            "PORTFOYBUYUKLUK": info.get("portBuyukluk", 0),
            "KISISAYISI": info.get("yatirimciSayi", 0),
        })
    return {"data": converted}


def fetch_allocation(code: str, days: int = 30) -> dict:
    """Eski arayuz uyumlulugu: HTML scraping ile portfoy dagilimi cek,
    sonucu eski formata cevir.
    """
    allocations = fetch_allocation_html(code)
    if not allocations:
        return {"data": []}

    # Varlik isimlerini eski field adlarina esleme
    name_to_field = {
        "Hisse Senedi": "HISSE",
        "Hisse": "HISSE",
        "Doviz": "DOVIZ",
        "Devlet Tahvili": "DEVTAH",
        "Hazine Bonosu": "HZBONO",
        "Ozel Sektor Tahvili": "OZSEKBNO",
        "Eurobond": "EUROBONDS",
        "Mevduat": "MEVDUAT",
        "Repo": "REPO",
        "Ters-Repo": "TERSREPO",
        "Ters Repo": "TERSREPO",
        "Kiymetli Maden": "KIYMETLIMADEN",
        "Yabanci Hisse": "YABANCIHISSE",
        "Fon Katilma Payi": "FONKATILMA",
        "Yatirim Fonlari Katilma Paylari": "FONKATILMA",
    }

    row = {"TARIH": datetime.now().strftime("%d.%m.%Y")}
    for item in allocations:
        field = name_to_field.get(item["varlik"])
        if field:
            row[field] = item["oran"]
    return {"data": [row]}


# ── CLI ───────────────────────────────────────────────────────────


def main():
    p = argparse.ArgumentParser(description="TEFAS fon veri cekme araci (v2 API)")
    p.add_argument("--code", required=True, help="Fon kodu (orn: TI4, IPJ)")
    p.add_argument("--days", type=int, default=30, help="Son N gun (default 30)")
    p.add_argument("--composition", action="store_true", help="Portfoy dagilimi")
    p.add_argument("--info", action="store_true", help="Anlik fon bilgisi (AUM, yatirimci)")
    p.add_argument("--json", action="store_true", help="Ham JSON cikti")
    args = p.parse_args()

    try:
        if args.info:
            data = fetch_fund_info(args.code)
            if args.json:
                print(json.dumps(data, indent=2, ensure_ascii=False))
            else:
                rows = data.get("resultList") or []
                if rows:
                    r = rows[0]
                    lines = [
                        f"# {args.code} — Anlik bilgi",
                        "",
                        f"- Unvan: {r.get('fonUnvan', '?')}",
                        f"- Son fiyat: {r.get('sonFiyat', 0):.6f} TL",
                        f"- Gunluk getiri: {r.get('gunlukGetiri', 0):+.4f}%",
                        f"- AUM: {float(r.get('portBuyukluk', 0))/1e9:.2f} mlr TL",
                        f"- Yatirimci: {r.get('yatirimciSayi', 0):,}",
                        f"- Kategori: {r.get('fonKategori', '?')}",
                        f"- Kategori sirasi: {r.get('kategoriDerece', '?')}/{r.get('kategoriFonSay', '?')}",
                        f"- Pazar payi: %{r.get('pazarPayi', 0):.2f}",
                    ]
                    print("\n".join(lines))
                else:
                    print(f"HATA: {args.code} icin bilgi bulunamadi.", file=sys.stderr)
                    sys.exit(2)

        elif args.composition:
            allocations = fetch_allocation_html(args.code)
            if args.json:
                print(json.dumps(allocations, indent=2, ensure_ascii=False))
            else:
                print(summarize_allocation(allocations, args.code))

        else:
            price_data = fetch_price_history(args.code, args.days)
            info_data = None
            try:
                info_data = fetch_fund_info(args.code)
            except Exception:
                pass  # info opsiyonel, fiyat verisi yeterli
            if args.json:
                combined = {
                    "price_history": price_data,
                    "fund_info": info_data,
                }
                print(json.dumps(combined, indent=2, ensure_ascii=False))
            else:
                print(summarize_history(price_data, info_data, args.code))

    except urllib.error.HTTPError as e:
        print(f"HTTP hatasi: {e.code} {e.reason}", file=sys.stderr)
        sys.exit(2)
    except urllib.error.URLError as e:
        print(f"Baglanti hatasi: {e.reason}", file=sys.stderr)
        sys.exit(2)
    except RuntimeError as e:
        print(f"Hata: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Beklenmeyen hata: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
