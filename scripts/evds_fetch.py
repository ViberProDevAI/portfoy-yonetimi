#!/usr/bin/env python3
"""TCMB EVDS data fetcher.

Requires EVDS_API_KEY environment variable.
Get a free API key at: https://evds2.tcmb.gov.tr/

Usage:
    export EVDS_API_KEY=<your-key>
    python3 evds_fetch.py --series TP.DK.USD.A.YTL --days 30
    python3 evds_fetch.py --series TP.PY.P01 --days 90
    python3 evds_fetch.py --series TP.AB.A1,TP.AB.B1 --days 365 --freq 8

Common series:
    TP.DK.USD.A.YTL       USD/TRY satış kuru
    TP.DK.EUR.A.YTL       EUR/TRY satış kuru
    TP.AB.A1              TÜFE (genel)
    TP.AB.B1              Çekirdek enflasyon (C endeksi)
    TP.PY.P01             TCMB politika faizi
    TP.MK.NETREZ.AL.USD   Net rezerv USD
    TP.PR.ARZ16           Para arzı M2

Frequency codes:
    1   günlük
    5   iş günü
    8   haftalık
    9   ayda 2 kez
    12  aylık (default)
    13  3 aylık
    14  6 aylık
    15  yıllık
"""

import argparse
import json
import os
import ssl
import sys
from datetime import datetime, timedelta
import urllib.request
import urllib.error
import urllib.parse

EVDS_BASE = "https://evds2.tcmb.gov.tr/service/evds/series={series}&startDate={start}&endDate={end}&type=json&aggregationTypes=avg&formulas=0&frequency={freq}"


def _make_ssl_context():
    """SSL context: certifi > sistem default. FINANSCI_SSL_INSECURE=1 son çare."""
    if os.environ.get("FINANSCI_SSL_INSECURE") == "1":
        print("⚠ SSL doğrulama devre dışı — yalnızca geçici hata ayıklama için kullanın. "
              "Kalıcı çözüm: pip3 install --upgrade certifi", file=sys.stderr)
        return ssl._create_unverified_context()
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def fetch(series: str, days: int, frequency: int = 5) -> dict:
    api_key = os.environ.get("EVDS_API_KEY")
    if not api_key:
        raise RuntimeError(
            "EVDS_API_KEY env var not set.\n"
            "Get a free key: https://evds2.tcmb.gov.tr/index.php?/evds/login\n"
            "Then: export EVDS_API_KEY=<your-key>"
        )
    end = datetime.now()
    start = end - timedelta(days=days)
    url = EVDS_BASE.format(
        series=urllib.parse.quote(series, safe=",-"),
        start=start.strftime("%d-%m-%Y"),
        end=end.strftime("%d-%m-%Y"),
        freq=frequency,
    )
    req = urllib.request.Request(url, headers={"key": api_key})
    try:
        with urllib.request.urlopen(req, timeout=20, context=_make_ssl_context()) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.URLError as e:
        msg = str(getattr(e, "reason", e))
        if "SSL" in msg or "certificate" in msg.lower():
            raise RuntimeError(
                f"SSL doğrulama hatası: {msg}\n\n"
                "Çözüm: pip3 install --upgrade certifi  (veya: export FINANSCI_SSL_INSECURE=1)"
            )
        raise
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        raise RuntimeError(f"Beklenmedik EVDS yanıtı: {raw[:200]}")


def summarize(data: dict, series: str) -> str:
    items = data.get("items", [])
    if not items:
        return f"❌ {series} için veri yok. Seri kodu doğru mu, tarih aralığı geçerli mi?"
    out = [f"# {series} — TCMB EVDS"]
    out.append("")
    out.append(f"_{len(items)} gözlem_")
    out.append("")
    out.append("| Tarih | Değer |")
    out.append("|---|---|")
    # En son 30 gözlem
    for item in items[-30:]:
        date = item.get("Tarih", "?")
        # series key'i seri adına bağlı; ilk numerik alanı bul
        val = None
        for k, v in item.items():
            if k == "Tarih" or k == "UNIXTIME":
                continue
            try:
                val = float(v)
                break
            except (TypeError, ValueError):
                continue
        if val is not None:
            out.append(f"| {date} | {val:.4f} |")
        else:
            out.append(f"| {date} | (boş) |")

    # First/last/change özeti
    nums = []
    for item in items:
        for k, v in item.items():
            if k in ("Tarih", "UNIXTIME"):
                continue
            try:
                nums.append(float(v))
                break
            except (TypeError, ValueError):
                continue
    if len(nums) >= 2:
        first, last = nums[0], nums[-1]
        change_pct = (last / first - 1) * 100 if first else 0
        out.insert(2, f"- İlk: {first:.4f} | Son: {last:.4f} | Değişim: {change_pct:+.2f}%")

    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description="TCMB EVDS veri çekme aracı")
    p.add_argument("--series", required=True, help="Seri kodu(ları), virgülle ayrılmış")
    p.add_argument("--days", type=int, default=30, help="Son N gün (default 30)")
    p.add_argument("--freq", type=int, default=5, help="1=günlük 5=iş günü 8=haftalık 12=aylık")
    p.add_argument("--json", action="store_true", help="Ham JSON çıktı")
    args = p.parse_args()

    try:
        data = fetch(args.series, args.days, args.freq)
        if args.json:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print(summarize(data, args.series))
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8")[:300]
        except Exception:
            pass
        print(f"❌ HTTP hatası: {e.code} {e.reason}\n{body}", file=sys.stderr)
        sys.exit(2)
    except urllib.error.URLError as e:
        print(f"❌ Bağlantı hatası: {e.reason}", file=sys.stderr)
        sys.exit(2)
    except Exception as e:
        print(f"❌ Hata: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
