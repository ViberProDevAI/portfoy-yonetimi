#!/usr/bin/env python3
"""Portfoy kantitatif analiz motoru.

Snapshot dosyalarindan (~/portfoy/snapshots/*.md) risk, benchmark,
korelasyon, atribusyon, stres testi, rebalance sinyali ve maliyet
raporlari uretir.

Kullanim:
    python3 portfolio_analytics.py --report risk
    python3 portfolio_analytics.py --report benchmark
    python3 portfolio_analytics.py --report correlation
    python3 portfolio_analytics.py --report attribution
    python3 portfolio_analytics.py --report stress
    python3 portfolio_analytics.py --report stress --stress-params "equity_tr:-30,fx:+15"
    python3 portfolio_analytics.py --report rebalance
    python3 portfolio_analytics.py --report costs
    python3 portfolio_analytics.py --report full
    python3 portfolio_analytics.py --report risk --risk-free-rate 0.45

Bagimliliklar: pyyaml (pip install pyyaml).
"""

from __future__ import annotations

import argparse
import math
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    import yaml
except ImportError:
    print("pyyaml gerekli: pip3 install pyyaml", file=sys.stderr)
    sys.exit(1)


# ---------------------------------------------------------------------------
# Sabitler
# ---------------------------------------------------------------------------

PORTFOY_DIR = Path.home() / "portfoy"
SNAPSHOTS_DIR = PORTFOY_DIR / "snapshots"

# asset_class esleme: snapshot'lardaki 'tip' alanlarindan kanonize
_TIP_TO_CLASS: Dict[str, str] = {
    "hisse_abd": "equity_us",
    "hisse_bist": "equity_tr",
    "fon_hisse": "equity_tr",
    "fon_serbest": "equity_tr",
    "fon_degisken": "equity_tr",
    "fon_para_piyasasi": "money_market",
    "fon_tahvil": "fixed_income",
    "tahvil": "fixed_income",
    "nakit": "money_market",
    "altin": "commodity",
    "kripto": "commodity",
    "fx": "fx",
}

_CLASS_LABELS: Dict[str, str] = {
    "equity_tr": "TR Hisse / Fon",
    "equity_us": "ABD Hisse",
    "fixed_income": "Sabit Getiri",
    "money_market": "Para Piyasasi",
    "commodity": "Emtia",
    "fx": "Doviz",
}

STRESS_SCENARIOS: Dict[str, Dict[str, float]] = {
    "kur_soku_10": {"_kur_degisim": 0.10},
    "kur_soku_20": {"_kur_degisim": 0.20},
    "bist_cokusu_15": {"equity_tr": -0.15},
    "bist_cokusu_30": {"equity_tr": -0.30},
    "faiz_artisi": {"fixed_income": 0.02, "money_market": 0.01, "equity_tr": -0.10},
    "stagflasyon": {"equity_tr": -0.20, "equity_us": -0.10, "_kur_degisim": 0.15, "fixed_income": -0.05},
}

# TL bazli pozisyon siniflari (kur degisiminden etkilenir)
_TL_CLASSES = {"equity_tr", "fixed_income", "money_market"}

STRESS_LABELS: Dict[str, str] = {
    "kur_soku_10": "Kur Soku (USD/TRY +%10)",
    "kur_soku_20": "Kur Soku (USD/TRY +%20)",
    "bist_cokusu_15": "BIST Cokusu (-%15)",
    "bist_cokusu_30": "BIST Cokusu (-%30)",
    "faiz_artisi": "Faiz Artisi (+200bp)",
    "stagflasyon": "Stagflasyon Senaryosu",
}


# ---------------------------------------------------------------------------
# Snapshot okuma (portfolio_chart.py ile ayni kalip)
# ---------------------------------------------------------------------------

def parse_snapshot(path: Path) -> dict | None:
    """YAML frontmatter'i parse et."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None
    try:
        return yaml.safe_load(parts[1])
    except yaml.YAMLError as e:
        print(f"UYARI: {path.name} YAML parse hatasi: {e}", file=sys.stderr)
        return None


def collect_snapshots() -> list[tuple[date, float, dict]]:
    """Tum snapshot'lardan (date, total_value_usd, meta) listesi dondur.

    Tarihe gore sirali.
    """
    if not SNAPSHOTS_DIR.exists():
        return []
    points: list[tuple[date, float, dict]] = []
    for f in sorted(SNAPSHOTS_DIR.glob("*.md")):
        meta = parse_snapshot(f)
        if not meta:
            continue
        d = meta.get("date")
        if isinstance(d, str):
            try:
                d = datetime.strptime(d, "%Y-%m-%d").date()
            except ValueError:
                continue
        if not isinstance(d, date):
            continue
        v = meta.get("total_value_usd")
        if v is None:
            v = meta.get("total_value")
        if v is None:
            continue
        try:
            v = float(v)
        except (TypeError, ValueError):
            continue
        points.append((d, v, meta))
    points.sort(key=lambda p: p[0])
    return points


# ---------------------------------------------------------------------------
# Matematik yardimcilari (numpy/pandas yok)
# ---------------------------------------------------------------------------

def _mean(xs: list[float]) -> float:
    if not xs:
        return 0.0
    return sum(xs) / len(xs)


def _variance(xs: list[float], ddof: int = 1) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    m = _mean(xs)
    return sum((x - m) ** 2 for x in xs) / (n - ddof)


def _stdev(xs: list[float], ddof: int = 1) -> float:
    return math.sqrt(_variance(xs, ddof))


def _covariance(xs: list[float], ys: list[float]) -> float:
    n = min(len(xs), len(ys))
    if n < 2:
        return 0.0
    mx, my = _mean(xs[:n]), _mean(ys[:n])
    return sum((xs[i] - mx) * (ys[i] - my) for i in range(n)) / (n - 1)


def _pearson(xs: list[float], ys: list[float]) -> float:
    sx, sy = _stdev(xs), _stdev(ys)
    if sx < 1e-12 or sy < 1e-12:
        return 0.0
    return _covariance(xs, ys) / (sx * sy)


def _inter_snapshot_returns(points: list[tuple[date, float, dict]]) -> list[float]:
    """Ardisik snapshot'lar arasi yuzde getiri."""
    returns: list[float] = []
    for i in range(1, len(points)):
        prev_v = points[i - 1][1]
        cur_v = points[i][1]
        if prev_v > 0:
            returns.append((cur_v - prev_v) / prev_v)
    return returns


def _avg_days_between(points: list[tuple[date, float, dict]]) -> float:
    if len(points) < 2:
        return 7.0  # varsayilan
    total_days = (points[-1][0] - points[0][0]).days
    return max(total_days / (len(points) - 1), 1.0)


def _classify_position(pos: dict) -> str:
    """Pozisyon tipini asset_class'a esle."""
    tip = pos.get("tip", "").lower().strip()
    explicit = pos.get("asset_class", "").lower().strip()
    if explicit and explicit in _CLASS_LABELS:
        return explicit
    return _TIP_TO_CLASS.get(tip, "equity_tr")


def _pos_value_usd(pos: dict, usd_try: float) -> float:
    """Pozisyonun USD degerini dondur."""
    v = pos.get("deger_usd")
    if v is not None:
        try:
            return float(v)
        except (TypeError, ValueError):
            pass
    v_tl = pos.get("deger_tl")
    if v_tl is not None and usd_try > 0:
        try:
            return float(v_tl) / usd_try
        except (TypeError, ValueError):
            pass
    return 0.0


def _get_usd_try(meta: dict) -> float:
    """Snapshot'tan USD/TRY kurunu cikar."""
    mc = meta.get("macro_context") or {}
    kur = mc.get("usd_try")
    if kur is not None:
        try:
            return float(kur)
        except (TypeError, ValueError):
            pass
    # implied kur
    kur = mc.get("usd_try_implied")
    if kur is not None:
        try:
            return float(kur)
        except (TypeError, ValueError):
            pass
    # total_value_tl_implied / total_value_usd
    tl = meta.get("total_value_tl_implied")
    usd = meta.get("total_value_usd")
    if tl and usd:
        try:
            return float(tl) / float(usd)
        except (TypeError, ValueError, ZeroDivisionError):
            pass
    return 45.0  # fallback


def _get_risk_free_rate(points: list[tuple[date, float, dict]], override: float | None) -> float:
    """Risksiz faiz oranini dondur (ondalik, ornegin 0.37)."""
    if override is not None:
        return override
    if points:
        last_meta = points[-1][2]
        mc = last_meta.get("macro_context") or {}
        pr = mc.get("policy_rate")
        if pr is not None:
            try:
                return float(pr) / 100.0
            except (TypeError, ValueError):
                pass
    return 0.40  # fallback %40


# ---------------------------------------------------------------------------
# Cikti formatlama
# ---------------------------------------------------------------------------

def _sep(char: str = "-", width: int = 60) -> str:
    return char * width


def _pct(val: float, decimals: int = 2) -> str:
    return f"%{val * 100:.{decimals}f}"


def _usd(val: float) -> str:
    return f"${val:,.2f}"


def _header(title: str) -> str:
    lines = [
        "",
        _sep("="),
        f"  {title}",
        _sep("="),
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 1. Risk Metrikleri
# ---------------------------------------------------------------------------

def report_risk(points: list[tuple[date, float, dict]], risk_free: float | None) -> str:
    out: list[str] = [_header("RISK METRIKLERI")]

    if len(points) < 2:
        out.append("\nYetersiz veri: risk metrikleri icin en az 2 snapshot gerekli.")
        out.append(f"Mevcut snapshot sayisi: {len(points)}")
        return "\n".join(out)

    first_d, first_v, _ = points[0]
    last_d, last_v, _ = points[-1]
    total_days = (last_d - first_d).days
    if total_days < 1:
        out.append("\nSnapshot'lar arasi sure yetersiz.")
        return "\n".join(out)

    # Toplam getiri
    total_return = (last_v - first_v) / first_v
    years = total_days / 365.25
    ann_return = (1 + total_return) ** (1 / years) - 1 if years > 0 else 0.0

    # Araliklardan volatilite
    returns = _inter_snapshot_returns(points)
    avg_days = _avg_days_between(points)
    annualization_factor = math.sqrt(252.0 / avg_days) if avg_days > 0 else 1.0

    ret_stdev = _stdev(returns) if len(returns) >= 2 else 0.0
    ann_vol = ret_stdev * annualization_factor

    # Risksiz oran
    rf = _get_risk_free_rate(points, risk_free)

    # Sharpe
    sharpe = (ann_return - rf) / ann_vol if ann_vol > 1e-9 else 0.0

    # Sortino (sadece negatif getiri sapması)
    neg_returns = [r for r in returns if r < 0]
    if len(neg_returns) >= 2:
        downside_dev = _stdev(neg_returns) * annualization_factor
    elif neg_returns:
        downside_dev = abs(neg_returns[0]) * annualization_factor
    else:
        downside_dev = 0.0
    sortino = (ann_return - rf) / downside_dev if downside_dev > 1e-9 else 0.0

    # Max drawdown
    peak = points[0][1]
    max_dd = 0.0
    dd_peak_date = points[0][0]
    dd_trough_date = points[0][0]
    temp_peak_date = points[0][0]
    for d, v, _ in points:
        if v > peak:
            peak = v
            temp_peak_date = d
        dd = (v - peak) / peak
        if dd < max_dd:
            max_dd = dd
            dd_peak_date = temp_peak_date
            dd_trough_date = d

    # Calmar
    calmar = ann_return / abs(max_dd) if abs(max_dd) > 1e-9 else 0.0

    # Rapor ciktisi
    out.append(f"\nDonem       : {first_d} — {last_d} ({total_days} gun)")
    out.append(f"Baslangic   : {_usd(first_v)}")
    out.append(f"Son deger   : {_usd(last_v)}")
    out.append(f"Snapshot    : {len(points)} adet (ort. {avg_days:.0f} gun arayla)")
    out.append("")
    out.append(f"Toplam getiri       : {_pct(total_return)}")
    out.append(f"Yillik getiri       : {_pct(ann_return)}")
    out.append(f"Yillik volatilite   : {_pct(ann_vol)}")
    out.append(f"Risksiz faiz (Rf)   : {_pct(rf)}")
    out.append(f"Sharpe orani        : {sharpe:.3f}")
    out.append(f"Sortino orani       : {sortino:.3f}")
    out.append(f"Max drawdown        : {_pct(max_dd)}")
    if abs(max_dd) > 1e-9:
        out.append(f"  Tepe tarih        : {dd_peak_date}")
        out.append(f"  Dip tarih         : {dd_trough_date}")
    out.append(f"Calmar orani        : {calmar:.3f}")

    # Yorum
    out.append("")
    out.append(_sep("-", 40))
    if ann_vol > 0.30:
        out.append("Volatilite yuksek — aktif risk yonetimi gerekli.")
    elif ann_vol > 0.15:
        out.append("Volatilite orta seviyede.")
    else:
        out.append("Volatilite dusuk.")

    if sharpe < 0:
        out.append("Sharpe negatif: portfoy risksiz getirinin altinda.")
    elif sharpe < 0.5:
        out.append("Sharpe dusuk: risk-getiri dengesi zayif.")
    else:
        out.append("Sharpe pozitif: risk basi getiri makul.")

    return "\n".join(out)


# ---------------------------------------------------------------------------
# 2. Benchmark Karsilastirmasi
# ---------------------------------------------------------------------------

def report_benchmark(points: list[tuple[date, float, dict]]) -> str:
    out: list[str] = [_header("BENCHMARK KARSILASTIRMASI")]

    if len(points) < 2:
        out.append("\nYetersiz veri: benchmark analizi icin en az 2 snapshot gerekli.")
        return "\n".join(out)

    # Portfoy kumlatif getiri
    base_v = points[0][1]
    portfolio_cum: list[float] = [(v / base_v - 1) for _, v, _ in points]

    # Benchmark (bist100_change_pct) kumlatif
    has_benchmark = False
    bench_cum: list[float] = [0.0]  # ilk snapshot = 0
    for i in range(1, len(points)):
        meta = points[i][2]
        mc = meta.get("macro_context") or {}
        bist_chg = mc.get("bist100_change_pct")
        if bist_chg is not None:
            has_benchmark = True
            try:
                chg = float(bist_chg) / 100.0
            except (TypeError, ValueError):
                chg = 0.0
            bench_cum.append(bench_cum[-1] + chg)
        else:
            bench_cum.append(bench_cum[-1])

    if not has_benchmark:
        out.append("\nBenchmark verisi eksik: snapshot'larda bist100_change_pct alani bulunamadi.")
        out.append("Sadece portfoy getirisi raporlanacak.")
        out.append("")

    # Tablo
    show_table = len(points) >= 3
    if show_table:
        out.append("")
        hdr = f"{'Tarih':>12}  {'Portfoy':>10}  {'BIST100':>10}  {'Alpha':>10}"
        out.append(hdr)
        out.append(_sep("-", len(hdr)))
        for i, (d, _, _) in enumerate(points):
            p_str = _pct(portfolio_cum[i])
            b_str = _pct(bench_cum[i]) if has_benchmark else "N/A"
            a_str = _pct(portfolio_cum[i] - bench_cum[i]) if has_benchmark else "N/A"
            out.append(f"{str(d):>12}  {p_str:>10}  {b_str:>10}  {a_str:>10}")

    # Sonuc metrikleri
    total_port = portfolio_cum[-1]
    total_bench = bench_cum[-1]

    out.append("")
    out.append(f"Portfoy toplam getiri  : {_pct(total_port)}")
    if has_benchmark:
        out.append(f"BIST100 toplam getiri  : {_pct(total_bench)}")
        alpha = total_port - total_bench
        out.append(f"Alpha (fazla getiri)   : {_pct(alpha)}")

        # Tracking error ve information ratio
        if len(points) >= 3:
            port_rets = _inter_snapshot_returns(points)
            # benchmark donusel getirileri
            bench_rets: list[float] = []
            for i in range(1, len(bench_cum)):
                if abs(1 + bench_cum[i - 1]) > 1e-9:
                    bench_rets.append((bench_cum[i] - bench_cum[i - 1]))
                else:
                    bench_rets.append(0.0)

            active_rets = [p - b for p, b in zip(port_rets, bench_rets)]
            avg_days = _avg_days_between(points)
            ann_factor = math.sqrt(252.0 / avg_days) if avg_days > 0 else 1.0
            te = _stdev(active_rets) * ann_factor if len(active_rets) >= 2 else 0.0
            ir = _mean(active_rets) * (252.0 / avg_days) / te if te > 1e-9 else 0.0

            out.append(f"Tracking error (yillik): {_pct(te)}")
            out.append(f"Information ratio      : {ir:.3f}")
    else:
        out.append("Benchmark metrikleri (alpha, TE, IR) hesaplanamadi — veri eksik.")

    return "\n".join(out)


# ---------------------------------------------------------------------------
# 3. Korelasyon Analizi
# ---------------------------------------------------------------------------

def report_correlation(points: list[tuple[date, float, dict]]) -> str:
    out: list[str] = [_header("KORELASYON ANALIZI")]

    if len(points) < 2:
        out.append("\nYetersiz veri: korelasyon icin en az 2 ardisik snapshot gerekli.")
        return "\n".join(out)

    # Her pozisyon icin snapshot bazli kar_zarar_pct serisi olustur
    ticker_series: Dict[str, list[tuple[int, float]]] = {}  # ticker -> [(snapshot_idx, kz_pct)]
    for i, (_, _, meta) in enumerate(points):
        for pos in (meta.get("positions") or []):
            ticker = pos.get("ticker", "?")
            kz = pos.get("kar_zarar_pct")
            if kz is None:
                continue
            try:
                kz = float(kz)
            except (TypeError, ValueError):
                continue
            if ticker not in ticker_series:
                ticker_series[ticker] = []
            ticker_series[ticker].append((i, kz))

    # Ardisik snapshot'larda gorunen tickerlar icin inter-snapshot degisim
    ticker_returns: Dict[str, list[tuple[int, float]]] = {}
    for ticker, series in ticker_series.items():
        rets: list[tuple[int, float]] = []
        for j in range(1, len(series)):
            idx_prev, kz_prev = series[j - 1]
            idx_cur, kz_cur = series[j]
            if idx_cur == idx_prev + 1:  # ardisik
                rets.append((idx_cur, kz_cur - kz_prev))
        if rets:
            ticker_returns[ticker] = rets

    # Korelasyon hesapla (en az 2 ortak donem olan ciftler)
    tickers = sorted(ticker_returns.keys())
    if len(tickers) < 2:
        out.append("\nYeterli ortak veri noktasi olan pozisyon cifti bulunamadi.")
    else:
        # Korelasyon matrisi
        out.append("\nPearson Korelasyon Matrisi:")
        out.append("")

        # Baslik satiri
        col_w = max(len(t) for t in tickers) + 2
        col_w = max(col_w, 8)
        header = " " * col_w + "".join(f"{t:>{col_w}}" for t in tickers)
        out.append(header)
        out.append(_sep("-", len(header)))

        high_corr_pairs: list[tuple[str, str, float]] = []

        for t1 in tickers:
            row = f"{t1:<{col_w}}"
            for t2 in tickers:
                if t1 == t2:
                    row += f"{'1.00':>{col_w}}"
                    continue
                # Ortak donemler
                r1 = {idx: val for idx, val in ticker_returns[t1]}
                r2 = {idx: val for idx, val in ticker_returns[t2]}
                common_idx = sorted(set(r1.keys()) & set(r2.keys()))
                if len(common_idx) < 2:
                    row += f"{'N/A':>{col_w}}"
                    continue
                v1 = [r1[idx] for idx in common_idx]
                v2 = [r2[idx] for idx in common_idx]
                corr = _pearson(v1, v2)
                row += f"{corr:>{col_w}.2f}"
                if t1 < t2 and abs(corr) > 0.7:
                    high_corr_pairs.append((t1, t2, corr))
            out.append(row)

        if high_corr_pairs:
            out.append("")
            out.append("YUKSEK KORELASYON UYARISI (|r| > 0.70):")
            for t1, t2, corr in high_corr_pairs:
                direction = "pozitif" if corr > 0 else "negatif"
                out.append(f"  {t1} — {t2}: r = {corr:.2f} ({direction})")
            out.append("  Bu ciftler birlikte hareket ediyor; cesitlendirme faydasi dusuk.")

    # HHI (konsantrasyon)
    out.append("")
    out.append(_sep("-", 40))
    out.append("KONSANTRASYON (HHI):")
    last_meta = points[-1][2]
    weights: list[float] = []
    for pos in (last_meta.get("positions") or []):
        w = pos.get("portfoy_pay_yuzde")
        if w is not None:
            try:
                weights.append(float(w))
            except (TypeError, ValueError):
                pass
    if weights:
        # HHI: 0-10000 olcegi (yuzde kare toplami)
        hhi = sum(w * w for w in weights)
        out.append(f"  HHI = {hhi:.0f}")
        if hhi > 2500:
            out.append("  Yuksek konsantrasyon: HHI > 2500. Tek bir pozisyon portfoyu domine ediyor.")
        elif hhi > 1500:
            out.append("  Orta konsantrasyon: HHI 1500-2500.")
        else:
            out.append("  Dusuk konsantrasyon: HHI < 1500. Agirliklar dengeli.")
    else:
        out.append("  Pozisyon agirlik verisi bulunamadi.")

    return "\n".join(out)


# ---------------------------------------------------------------------------
# 4. Performans Atribusyonu
# ---------------------------------------------------------------------------

def report_attribution(points: list[tuple[date, float, dict]]) -> str:
    out: list[str] = [_header("PERFORMANS ATRIBUSYONU")]

    if len(points) < 2:
        out.append("\nYetersiz veri: atribusyon icin en az 2 snapshot gerekli.")
        return "\n".join(out)

    last_meta = points[-1][2]
    usd_try = _get_usd_try(last_meta)

    # Son snapshot pozisyonlari asset_class gruplarina ayir
    class_data: Dict[str, dict] = {}  # class -> {weight, weighted_return, positions}
    positions = last_meta.get("positions") or []
    for pos in positions:
        ac = _classify_position(pos)
        val_usd = _pos_value_usd(pos, usd_try)
        w = pos.get("portfoy_pay_yuzde", 0)
        kz = pos.get("kar_zarar_pct", 0)
        try:
            w = float(w)
            kz = float(kz)
        except (TypeError, ValueError):
            w, kz = 0.0, 0.0

        if ac not in class_data:
            class_data[ac] = {"weight": 0.0, "weighted_return": 0.0, "positions": []}
        class_data[ac]["weight"] += w
        class_data[ac]["weighted_return"] += w * (kz / 100.0)
        class_data[ac]["positions"].append({
            "ticker": pos.get("ticker", "?"),
            "weight": w,
            "return": kz,
            "value_usd": val_usd,
        })

    # Tablo
    out.append("\nVarlik Sinifi Bazinda Atribusyon:")
    out.append("")
    hdr = f"{'Sinif':<20} {'Agirlik':>10} {'Katki':>12} {'Pozisyonlar':<30}"
    out.append(hdr)
    out.append(_sep("-", len(hdr)))

    total_contribution = 0.0
    rows: list[tuple[str, float, float, str]] = []
    for ac in sorted(class_data.keys()):
        cd = class_data[ac]
        label = _CLASS_LABELS.get(ac, ac)
        tickers = ", ".join(p["ticker"] for p in cd["positions"])
        contrib = cd["weighted_return"]
        total_contribution += contrib
        rows.append((label, cd["weight"], contrib, tickers))

    # Katkiya gore sirala (en cok katki yukarida)
    rows.sort(key=lambda r: r[2], reverse=True)
    for label, weight, contrib, tickers in rows:
        out.append(f"{label:<20} {_pct(weight / 100):>10} {_pct(contrib / 100):>12} {tickers:<30}")

    out.append(_sep("-", 72))
    out.append(f"{'TOPLAM':<20} {'':>10} {_pct(total_contribution / 100):>12}")

    # En cok katki / en cok surukleme
    if rows:
        best = rows[0]
        worst = rows[-1]
        out.append("")
        out.append(f"En yuksek katki : {best[0]} ({_pct(best[2] / 100)})")
        out.append(f"En dusuk katki  : {worst[0]} ({_pct(worst[2] / 100)})")

    # Para birimi atribusyonu
    out.append("")
    out.append("PARA BIRIMI DAGALIMI:")
    ce = last_meta.get("currency_exposure") or {}
    tl_pct = ce.get("tl_pct")
    usd_pct = ce.get("usd_pct")
    if tl_pct is not None and usd_pct is not None:
        out.append(f"  TL  : %{tl_pct}")
        out.append(f"  USD : %{usd_pct}")
        if float(tl_pct) > 70:
            out.append(f"  UYARI: TL agirligi %{tl_pct} — kur riskine acik.")
    else:
        # Manuel hesapla
        tl_w = sum(
            float(p.get("portfoy_pay_yuzde", 0))
            for p in positions
            if p.get("deger_tl") is not None and p.get("deger_usd") is None
        )
        usd_w = sum(
            float(p.get("portfoy_pay_yuzde", 0))
            for p in positions
            if p.get("deger_usd") is not None and float(p.get("deger_usd", 0)) > 0
        )
        out.append(f"  TL tahmini  : {_pct(tl_w / 100)}")
        out.append(f"  USD tahmini : {_pct(usd_w / 100)}")

    return "\n".join(out)


# ---------------------------------------------------------------------------
# 5. Stres Testi
# ---------------------------------------------------------------------------

def _parse_stress_params(param_str: str) -> Dict[str, float]:
    """'equity_tr:-20,fx:+10' formatini parse et."""
    result: Dict[str, float] = {}
    for pair in param_str.split(","):
        pair = pair.strip()
        if ":" not in pair:
            continue
        key, val = pair.split(":", 1)
        key = key.strip().lower()
        try:
            result[key] = float(val) / 100.0
        except ValueError:
            print(f"UYARI: '{pair}' parse edilemedi, atlaniyor.", file=sys.stderr)
    return result


def report_stress(
    points: list[tuple[date, float, dict]],
    custom_params: str | None = None,
) -> str:
    out: list[str] = [_header("STRES TESTI")]

    if not points:
        out.append("\nSnapshot bulunamadi.")
        return "\n".join(out)

    last_meta = points[-1][2]
    last_date = points[-1][0]
    total_usd = points[-1][1]
    usd_try = _get_usd_try(last_meta)
    positions = last_meta.get("positions") or []

    out.append(f"\nBaz deger: {_usd(total_usd)} ({last_date})")
    out.append("")

    scenarios = dict(STRESS_SCENARIOS)
    labels = dict(STRESS_LABELS)
    if custom_params:
        custom = _parse_stress_params(custom_params)
        if custom:
            scenarios["ozel_senaryo"] = custom
            desc_parts = [f"{k} {v:+.0%}" for k, v in custom.items()]
            labels["ozel_senaryo"] = f"Ozel Senaryo ({', '.join(desc_parts)})"

    for scenario_key, shocks in scenarios.items():
        scenario_label = labels.get(scenario_key, scenario_key)
        new_total = 0.0
        pos_impacts: list[tuple[str, float, float, float]] = []
        kur_degisim = shocks.get("_kur_degisim", 0.0)

        for pos in positions:
            ac = _classify_position(pos)
            val_usd = _pos_value_usd(pos, usd_try)
            is_tl = pos.get("deger_tl") is not None and ac in _TL_CLASSES

            # Varlik sinifina ozel sok
            asset_shock = shocks.get(ac, 0.0)

            if is_tl and abs(kur_degisim) > 1e-9:
                # TL pozisyon: TL degeri sabit, ama USD/TRY artinca
                # USD cinsinden degeri duser. Formul:
                #   yeni_usd = tl_deger / (usd_try * (1 + kur_degisim))
                #   = eski_usd / (1 + kur_degisim)
                # Uzerine varlik sinifi soku da ekle:
                new_val = val_usd * (1 + asset_shock) / (1 + kur_degisim)
            elif not is_tl and abs(kur_degisim) > 1e-9:
                # USD pozisyon: kur sokunda deger sabit (zaten USD bazli)
                new_val = val_usd * (1 + asset_shock)
            else:
                new_val = val_usd * (1 + asset_shock)

            impact = new_val - val_usd
            new_total += new_val
            if abs(impact) > 0.01:
                pos_impacts.append((
                    pos.get("ticker", "?"),
                    val_usd,
                    new_val,
                    impact,
                ))

        change = new_total - total_usd
        change_pct = change / total_usd if total_usd > 0 else 0.0

        out.append(f"{scenario_label}")
        out.append(f"  Yeni deger  : {_usd(new_total)}")
        out.append(f"  Degisim     : {_usd(change)} ({_pct(change_pct)})")
        if pos_impacts:
            pos_impacts.sort(key=lambda x: x[3])
            out.append(f"  En cok etkilenen:")
            for ticker, old_v, new_v, imp in pos_impacts[:3]:
                out.append(f"    {ticker}: {_usd(old_v)} -> {_usd(new_v)} ({_usd(imp)})")
        out.append("")

    return "\n".join(out)


# ---------------------------------------------------------------------------
# 6. Rebalance Sinyali
# ---------------------------------------------------------------------------

def report_rebalance(
    points: list[tuple[date, float, dict]],
    threshold: float = 5.0,
) -> str:
    out: list[str] = [_header("REBALANCE SINYALI")]

    if not points:
        out.append("\nSnapshot bulunamadi.")
        return "\n".join(out)

    last_meta = points[-1][2]
    usd_try = _get_usd_try(last_meta)

    # Hedef dagilim
    target_alloc = last_meta.get("target_allocation")
    if not target_alloc:
        out.append("\nHedef dagilim (target_allocation) snapshot'ta tanimlanmamis.")
        out.append("Varsayilan dengeli dagilim kullanilacak.")
        out.append("")
        target_alloc = {}  # bos birak, mevcut dagilim goster

    # Mevcut dagilim: asset_class bazinda topla
    positions = last_meta.get("positions") or []
    actual: Dict[str, float] = {}
    for pos in positions:
        ac = _classify_position(pos)
        w = pos.get("portfoy_pay_yuzde", 0)
        try:
            w = float(w)
        except (TypeError, ValueError):
            w = 0.0
        actual[ac] = actual.get(ac, 0.0) + w

    all_classes = sorted(set(list(actual.keys()) + list(target_alloc.keys())))

    out.append(f"\nEsik degeri: %{threshold:.1f}")
    out.append("")
    hdr = f"{'Sinif':<20} {'Hedef':>8} {'Gercek':>8} {'Sapma':>8} {'Sinyal':>12}"
    out.append(hdr)
    out.append(_sep("-", len(hdr)))

    alerts: list[tuple[str, float, float]] = []
    for ac in all_classes:
        label = _CLASS_LABELS.get(ac, ac)
        target_w = target_alloc.get(ac, 0.0)
        actual_w = actual.get(ac, 0.0)
        try:
            target_w = float(target_w)
        except (TypeError, ValueError):
            target_w = 0.0
        drift = actual_w - target_w
        signal = ""
        if target_alloc and abs(drift) > threshold:
            signal = "AZALT" if drift > 0 else "ARTIR"
            alerts.append((label, drift, target_w))
        out.append(f"{label:<20} {target_w:>7.1f}% {actual_w:>7.1f}% {drift:>+7.1f}% {signal:>12}")

    if alerts:
        out.append("")
        out.append("ONERILEN ISLEMLER:")
        for label, drift, target in alerts:
            if drift > 0:
                out.append(f"  {label}: %{abs(drift):.1f} azalt (hedef %{target:.1f})")
            else:
                out.append(f"  {label}: %{abs(drift):.1f} artir (hedef %{target:.1f})")
    elif not target_alloc:
        out.append("")
        out.append("Hedef dagilim tanimlanmadigi icin sapma hesabi yapilamadi.")
        out.append("Snapshot'a target_allocation alani ekleyerek aktif hale getirin.")
    else:
        out.append("")
        out.append("Tum siniflar esik degerinin altinda. Rebalance gerekli degil.")

    return "\n".join(out)


# ---------------------------------------------------------------------------
# 7. Maliyet Ozeti
# ---------------------------------------------------------------------------

def report_costs(points: list[tuple[date, float, dict]]) -> str:
    out: list[str] = [_header("MALIYET OZETI")]

    if not points:
        out.append("\nSnapshot bulunamadi.")
        return "\n".join(out)

    last_meta = points[-1][2]
    total_usd = points[-1][1]
    usd_try = _get_usd_try(last_meta)
    positions = last_meta.get("positions") or []

    total_komisyon = 0.0
    total_stopaj = 0.0
    total_diger = 0.0
    pos_costs: list[tuple[str, float, float, float]] = []
    has_any_cost = False

    for pos in positions:
        costs = pos.get("costs") or {}
        kom = costs.get("komisyon_tl", 0)
        sto = costs.get("stopaj_tl", 0)
        dig = costs.get("diger_tl", 0)
        try:
            kom, sto, dig = float(kom), float(sto), float(dig)
        except (TypeError, ValueError):
            kom, sto, dig = 0.0, 0.0, 0.0

        if kom > 0 or sto > 0 or dig > 0:
            has_any_cost = True
        total_komisyon += kom
        total_stopaj += sto
        total_diger += dig
        pos_total = kom + sto + dig
        if pos_total > 0:
            pos_costs.append((pos.get("ticker", "?"), kom, sto, dig))

    total_cost_tl = total_komisyon + total_stopaj + total_diger
    total_cost_usd = total_cost_tl / usd_try if usd_try > 0 else 0
    cost_pct = (total_cost_usd / total_usd * 100) if total_usd > 0 else 0

    if not has_any_cost:
        out.append("\nMaliyet verisi (costs.komisyon_tl, costs.stopaj_tl, costs.diger_tl)")
        out.append("snapshot'larda bulunamadi.")
        out.append("")
        out.append("Maliyet takibi icin pozisyonlara su formatta ekleyin:")
        out.append("  costs:")
        out.append("    komisyon_tl: 150.00")
        out.append("    stopaj_tl: 80.00")
        out.append("    diger_tl: 0")
        return "\n".join(out)

    out.append(f"\nToplam maliyet (TL) : {total_cost_tl:,.2f} TL")
    out.append(f"Toplam maliyet (USD): {_usd(total_cost_usd)}")
    out.append(f"Portfoy degeri      : {_usd(total_usd)}")
    out.append(f"Maliyet / Portfoy   : %{cost_pct:.3f}")
    out.append("")
    out.append("Kalem bazinda:")
    out.append(f"  Komisyon : {total_komisyon:,.2f} TL")
    out.append(f"  Stopaj   : {total_stopaj:,.2f} TL")
    out.append(f"  Diger    : {total_diger:,.2f} TL")

    if pos_costs:
        out.append("")
        out.append("Pozisyon bazinda maliyet:")
        hdr = f"  {'Ticker':<10} {'Komisyon':>12} {'Stopaj':>12} {'Diger':>12} {'Toplam':>12}"
        out.append(hdr)
        out.append("  " + _sep("-", len(hdr) - 2))
        for ticker, kom, sto, dig in sorted(pos_costs, key=lambda x: -(x[1] + x[2] + x[3])):
            tot = kom + sto + dig
            out.append(f"  {ticker:<10} {kom:>11,.2f} {sto:>11,.2f} {dig:>11,.2f} {tot:>11,.2f}")

    # Brut vs net getiri
    if len(points) >= 2:
        first_v = points[0][1]
        gross_ret = (total_usd - first_v) / first_v
        net_ret = (total_usd - total_cost_usd - first_v) / first_v
        out.append("")
        out.append(f"Brut getiri : {_pct(gross_ret)}")
        out.append(f"Net getiri  : {_pct(net_ret)}")
        out.append(f"Fark        : {_pct(gross_ret - net_ret)}")

    return "\n".join(out)


# ---------------------------------------------------------------------------
# 8. Tam Rapor
# ---------------------------------------------------------------------------

def report_full(
    points: list[tuple[date, float, dict]],
    risk_free: float | None,
    custom_stress: str | None,
    rebalance_threshold: float,
) -> str:
    sections = [
        report_risk(points, risk_free),
        report_benchmark(points),
        report_correlation(points),
        report_attribution(points),
        report_stress(points, custom_stress),
        report_rebalance(points, rebalance_threshold),
        report_costs(points),
    ]
    return "\n".join(sections)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Portfoy kantitatif analiz motoru",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Rapor turleri:\n"
            "  risk         Risk metrikleri (Sharpe, Sortino, MaxDD, Calmar)\n"
            "  benchmark    BIST100 benchmark karsilastirmasi\n"
            "  correlation  Pozisyon korelasyonu ve HHI konsantrasyon\n"
            "  attribution  Varlik sinifi bazinda performans atribusyonu\n"
            "  stress       Parametrik stres testi senaryolari\n"
            "  rebalance    Hedef dagilim sapma analizi\n"
            "  costs        Maliyet ozeti ve brut/net getiri\n"
            "  full         Tum raporlar tek seferde\n"
        ),
    )
    parser.add_argument(
        "--report",
        required=True,
        choices=["risk", "benchmark", "correlation", "attribution",
                 "stress", "rebalance", "costs", "full"],
        help="Rapor turu",
    )
    parser.add_argument(
        "--risk-free-rate",
        type=float,
        default=None,
        help="Risksiz faiz orani (ondalik, ornegin 0.37). Belirtilmezse son snapshot'taki policy_rate kullanilir.",
    )
    parser.add_argument(
        "--stress-params",
        type=str,
        default=None,
        help='Ozel stres senaryosu: "equity_tr:-20,fx:+10"',
    )
    parser.add_argument(
        "--rebalance-threshold",
        type=float,
        default=5.0,
        help="Rebalance sapma esigi (yuzde, varsayilan 5)",
    )

    args = parser.parse_args()

    points = collect_snapshots()
    if not points:
        print(f"HATA: {SNAPSHOTS_DIR} dizininde snapshot bulunamadi.", file=sys.stderr)
        sys.exit(1)

    report_map = {
        "risk": lambda: report_risk(points, args.risk_free_rate),
        "benchmark": lambda: report_benchmark(points),
        "correlation": lambda: report_correlation(points),
        "attribution": lambda: report_attribution(points),
        "stress": lambda: report_stress(points, args.stress_params),
        "rebalance": lambda: report_rebalance(points, args.rebalance_threshold),
        "costs": lambda: report_costs(points),
        "full": lambda: report_full(
            points, args.risk_free_rate, args.stress_params, args.rebalance_threshold
        ),
    }

    output = report_map[args.report]()
    print(output)


if __name__ == "__main__":
    main()
