#!/usr/bin/env python3
"""Portföy grafik üretici — P&L, drawdown, rolling getiri, allocation, korelasyon.

Snapshot dosyalarından (~/portfoy/snapshots/*.md) tarihli P&L serisini
çıkarır, mevcut pozisyon dağılımını pie grafik olarak çizer, son N
noktanın eğimini ileriye projeksiyon olarak uzatır ve tarihsel
volatiliteden ±2σ risk bandı ekler. Ek grafik tipleri: drawdown analizi,
rolling getiri karşılaştırması, varlık sınıfı dağılımı, korelasyon matrisi.

Çıktı: ~/portfoy/charts/<tip>_<YYYY-MM-DD>.png

Kullanım:
    python3 portfolio_chart.py                        # varsayılan P&L
    python3 portfolio_chart.py --chart drawdown       # drawdown analizi
    python3 portfolio_chart.py --chart rolling         # rolling getiri
    python3 portfolio_chart.py --chart allocation      # varlık sınıfı
    python3 portfolio_chart.py --chart correlation     # korelasyon matrisi
    python3 portfolio_chart.py --chart all             # tüm grafikler
    python3 portfolio_chart.py --days 90               # projeksiyon süresi
    python3 portfolio_chart.py --rolling-window 30     # rolling pencere
    python3 portfolio_chart.py --open                  # macOS'ta otomatik aç
    python3 portfolio_chart.py --no-projection         # sadece geçmiş

Bağımlılıklar: matplotlib, pyyaml (pip install matplotlib pyyaml).
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import glob
import statistics
import subprocess
from datetime import datetime, date, timedelta
from pathlib import Path

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
except ImportError:
    print("❌ matplotlib gerekli: pip3 install matplotlib", file=sys.stderr)
    sys.exit(1)

try:
    import yaml
except ImportError:
    print("❌ pyyaml gerekli: pip3 install pyyaml", file=sys.stderr)
    sys.exit(1)


PORTFOY_DIR = Path.home() / "portfoy"
SNAPSHOTS_DIR = PORTFOY_DIR / "snapshots"
CHARTS_DIR = PORTFOY_DIR / "charts"


def parse_snapshot(path: Path) -> dict | None:
    """YAML frontmatter'ı parse et."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None
    try:
        return yaml.safe_load(parts[1])
    except yaml.YAMLError as e:
        print(f"⚠ {path.name} YAML parse hatası: {e}", file=sys.stderr)
        return None


def collect_history() -> list[tuple[date, float, dict]]:
    """Tüm snapshot'lardan (date, total_value_usd, meta) listesi döndür."""
    if not SNAPSHOTS_DIR.exists():
        return []
    points = []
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


def project_linear(values_pct: list[float], dates: list[date], days: int) -> tuple[list[date], list[float], list[float], list[float]]:
    """Lineer projeksiyon + ±2σ band.
    Son 5 noktanın eğiminden ileriye çiz; eğer 5 yoksa elde olanı kullan."""
    n = min(5, len(values_pct))
    recent_pct = values_pct[-n:]
    recent_dates = dates[-n:]
    span_days = (recent_dates[-1] - recent_dates[0]).days
    if span_days < 1:
        avg_daily = 0.0
    else:
        avg_daily = (recent_pct[-1] - recent_pct[0]) / span_days

    future_dates = [dates[-1] + timedelta(days=d) for d in range(1, days + 1)]
    future_mid = [values_pct[-1] + avg_daily * d for d in range(1, days + 1)]

    # Tarihsel günlük getiri standart sapması (band için)
    if len(values_pct) >= 3:
        deltas = []
        for i in range(1, len(values_pct)):
            dd = (dates[i] - dates[i-1]).days
            if dd > 0:
                deltas.append((values_pct[i] - values_pct[i-1]) / dd)
        if len(deltas) >= 2:
            stdev = statistics.stdev(deltas)
        else:
            stdev = 0.0
    else:
        stdev = 0.0

    # Band sqrt(t) ile genişler
    upper = [m + 2 * stdev * (i ** 0.5) for i, m in enumerate(future_mid, 1)]
    lower = [m - 2 * stdev * (i ** 0.5) for i, m in enumerate(future_mid, 1)]

    return future_dates, future_mid, upper, lower


def position_breakdown(meta: dict) -> list[tuple[str, float]]:
    """Anlık pozisyonların payını döndür: [(ticker, pct)]."""
    out = []
    positions = meta.get("positions") or []
    for p in positions:
        ticker = p.get("ticker") or "?"
        pct = p.get("portfoy_pay_yuzde")
        if pct is None:
            continue
        try:
            pct = float(pct)
        except (TypeError, ValueError):
            continue
        if pct > 0.01:
            out.append((str(ticker), pct))
    return out


def render(args):
    points = collect_history()
    if not points:
        print(f"⚠ {SNAPSHOTS_DIR}'de snapshot yok. Önce bir portföy snapshot'ı oluştur.", file=sys.stderr)
        return None

    dates = [p[0] for p in points]
    values = [p[1] for p in points]
    base = values[0]
    pnl_pct = [(v / base - 1) * 100 for v in values]

    last_meta = points[-1][2]
    has_positions = bool(position_breakdown(last_meta))
    single_snapshot = len(points) < 2

    fig = plt.figure(figsize=(13, 7), constrained_layout=True)

    if single_snapshot:
        # Tek snapshot: sadece pie chart (P&L çizgisi anlamsız)
        if has_positions:
            ax_pie = fig.add_subplot(1, 1, 1)
            ax_pnl = None
        else:
            print(f"⚠ Tek snapshot ve pozisyon ağırlığı yok — grafik üretilemiyor.", file=sys.stderr)
            plt.close(fig)
            return None
    elif has_positions:
        gs = fig.add_gridspec(1, 2, width_ratios=[3, 1])
        ax_pnl = fig.add_subplot(gs[0, 0])
        ax_pie = fig.add_subplot(gs[0, 1])
    else:
        # Pozisyon yok ama 2+ snapshot var: sadece P&L
        ax_pnl = fig.add_subplot(1, 1, 1)
        ax_pie = None

    # P&L grafik (2+ snapshot gerekli)
    if ax_pnl is not None:
        ax_pnl.plot(dates, pnl_pct, marker="o", color="#1f77b4", linewidth=2.2, markersize=6, label="Gerçekleşen P&L (%)")
        ax_pnl.axhline(0, color="gray", linewidth=0.6, linestyle="--", alpha=0.7)
        ax_pnl.set_title(f"Portföy P&L — başlangıç {dates[0]} (${base:,.0f})", fontsize=13, fontweight="bold")
        ax_pnl.set_xlabel("Tarih")
        ax_pnl.set_ylabel("Toplam P&L (%)")
        ax_pnl.grid(True, alpha=0.25)

        if not args.no_projection:
            future_dates, future_mid, upper, lower = project_linear(pnl_pct, dates, args.days)
            ax_pnl.plot(future_dates, future_mid, "--", color="#ff7f0e", linewidth=1.8, label=f"Lineer projeksiyon ({args.days}g)")
            ax_pnl.fill_between(future_dates, lower, upper, alpha=0.15, color="#ff7f0e", label="±2σ tarihsel band")
            ax_pnl.axvline(dates[-1], color="gray", linewidth=0.5, linestyle=":", alpha=0.5)

        ax_pnl.legend(loc="upper left", fontsize=9)
        fig.autofmt_xdate()

    # Pie chart
    if ax_pie is not None:
        positions = position_breakdown(last_meta)
        positions.sort(key=lambda x: x[1], reverse=True)
        labels = [p[0] for p in positions]
        sizes = [p[1] for p in positions]
        colors = plt.cm.tab20.colors[:len(labels)]
        ax_pie.pie(sizes, labels=labels, colors=colors, autopct="%1.1f%%", startangle=90, textprops={"fontsize": 9})
        title_prefix = "Portföy Snapshot" if single_snapshot else "Pozisyon Dağılımı"
        ax_pie.set_title(f"{title_prefix} — {dates[-1]} (${values[-1]:,.0f})", fontsize=11)

    # Çıktı
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    today_str = date.today().strftime("%Y-%m-%d")
    out_path = CHARTS_DIR / f"pnl_{today_str}.png"
    fig.savefig(out_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return out_path


def render_drawdown(args) -> Path | None:
    """Drawdown grafiği: running max'ten sapma yüzdesi."""
    points = collect_history()
    if len(points) < 2:
        print("⚠ Drawdown için en az 2 snapshot gerekli.", file=sys.stderr)
        return None

    dates = [p[0] for p in points]
    values = [p[1] for p in points]
    base = values[0]
    pnl_pct = [(v / base - 1) * 100 for v in values]

    # Running max ve drawdown hesapla
    running_max: list[float] = []
    drawdown: list[float] = []
    current_max = pnl_pct[0]
    for pct in pnl_pct:
        current_max = max(current_max, pct)
        running_max.append(current_max)
        dd = pct - current_max  # her zaman <= 0
        drawdown.append(dd)

    # Maksimum drawdown noktası
    max_dd = min(drawdown)
    max_dd_idx = drawdown.index(max_dd)

    fig, ax = plt.subplots(figsize=(13, 6), constrained_layout=True)
    ax.fill_between(dates, drawdown, 0, alpha=0.35, color="#d62728", label="Drawdown")
    ax.plot(dates, drawdown, color="#d62728", linewidth=1.8)
    ax.axhline(0, color="gray", linewidth=0.6, linestyle="--", alpha=0.7)

    # Maks drawdown noktasını işaretle
    ax.annotate(
        f"Maks DD: {max_dd:.2f}%",
        xy=(dates[max_dd_idx], max_dd),
        xytext=(20, -25),
        textcoords="offset points",
        fontsize=9,
        fontweight="bold",
        color="#d62728",
        arrowprops=dict(arrowstyle="->", color="#d62728", lw=1.5),
    )

    ax.set_title("Portföy Drawdown — Tepe-Dip Analizi", fontsize=13, fontweight="bold")
    ax.set_xlabel("Tarih")
    ax.set_ylabel("Drawdown (%)")
    ax.grid(True, alpha=0.25)
    ax.legend(loc="lower left", fontsize=9)
    fig.autofmt_xdate()

    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    today_str = date.today().strftime("%Y-%m-%d")
    out_path = CHARTS_DIR / f"drawdown_{today_str}.png"
    fig.savefig(out_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return out_path


def render_rolling(args) -> Path | None:
    """Rolling N-gün getiri karşılaştırması (portföy vs BIST-100)."""
    points = collect_history()
    window = args.rolling_window
    if len(points) < 2:
        print("⚠ Rolling getiri için en az 2 snapshot gerekli.", file=sys.stderr)
        return None

    dates = [p[0] for p in points]
    values = [p[1] for p in points]

    # Snapshot arası getiri hesapla (inter-snapshot returns)
    # Her snapshot çifti için getiri yüzdesini hesapla
    returns_dates: list[date] = []
    port_returns: list[float] = []
    bist_returns: list[float] = []
    has_bist = False

    for i in range(1, len(points)):
        span_days = (dates[i] - dates[i - 1]).days
        if span_days < 1:
            continue
        ret = (values[i] / values[i - 1] - 1) * 100
        returns_dates.append(dates[i])
        port_returns.append(ret)

        # BIST-100 verisi varsa çek
        macro = points[i][2].get("macro_context") or {}
        bist_chg = macro.get("bist100_change_pct")
        if bist_chg is not None:
            try:
                bist_returns.append(float(bist_chg))
                has_bist = True
            except (TypeError, ValueError):
                bist_returns.append(0.0)
        else:
            bist_returns.append(0.0)

    if len(returns_dates) < 1:
        print("⚠ Rolling getiri hesaplamak için yeterli snapshot arası getiri yok.", file=sys.stderr)
        return None

    # Rolling ortalama (sparse snapshot bazlı — "window" gün penceresi)
    # Gerçek rolling: her noktada, o noktadan geriye window gün içindeki getirilerin ortalaması
    def rolling_avg(ret_dates: list[date], ret_values: list[float], win_days: int) -> tuple[list[date], list[float]]:
        r_dates: list[date] = []
        r_vals: list[float] = []
        for i, d in enumerate(ret_dates):
            cutoff = d - timedelta(days=win_days)
            window_vals = [
                ret_values[j]
                for j in range(i + 1)
                if ret_dates[j] > cutoff
            ]
            if window_vals:
                r_dates.append(d)
                r_vals.append(sum(window_vals) / len(window_vals))
        return r_dates, r_vals

    roll_dates, roll_port = rolling_avg(returns_dates, port_returns, window)

    fig, ax = plt.subplots(figsize=(13, 6), constrained_layout=True)
    ax.plot(roll_dates, roll_port, color="#1f77b4", linewidth=2.2, marker="o", markersize=5, label=f"Portföy (rolling {window}g)")

    if has_bist and any(b != 0.0 for b in bist_returns):
        roll_bist_dates, roll_bist = rolling_avg(returns_dates, bist_returns, window)
        ax.plot(roll_bist_dates, roll_bist, color="#d62728", linewidth=1.8, linestyle="--", marker="s", markersize=4, label=f"BIST-100 (rolling {window}g)")

    ax.axhline(0, color="gray", linewidth=0.6, linestyle="--", alpha=0.7)
    ax.set_title("Rolling Getiri Karşılaştırması", fontsize=13, fontweight="bold")
    ax.set_xlabel("Tarih")
    ax.set_ylabel("Getiri (%)")
    ax.grid(True, alpha=0.25)
    ax.legend(loc="upper left", fontsize=9)
    fig.autofmt_xdate()

    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    today_str = date.today().strftime("%Y-%m-%d")
    out_path = CHARTS_DIR / f"rolling_{today_str}.png"
    fig.savefig(out_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return out_path


def render_allocation(args) -> Path | None:
    """Varlık sınıfı dağılımı — asset class veya tip bazlı gruplama."""
    points = collect_history()
    if not points:
        print(f"⚠ {SNAPSHOTS_DIR}'de snapshot yok.", file=sys.stderr)
        return None

    last_meta = points[-1][2]
    positions = last_meta.get("positions") or []
    if not positions:
        print("⚠ Son snapshot'ta pozisyon bilgisi yok.", file=sys.stderr)
        return None

    # Pozisyonları asset_class veya tip'e göre grupla
    class_totals: dict[str, float] = {}
    for p in positions:
        pct = p.get("portfoy_pay_yuzde")
        if pct is None:
            continue
        try:
            pct = float(pct)
        except (TypeError, ValueError):
            continue
        if pct <= 0.01:
            continue
        # asset_class varsa kullan, yoksa tip'e düş
        group = p.get("asset_class") or p.get("tip") or "Diğer"
        class_totals[group] = class_totals.get(group, 0.0) + pct

    if not class_totals:
        print("⚠ Pozisyonlarda ağırlık bilgisi yok.", file=sys.stderr)
        return None

    # target_allocation var mı kontrol et
    target_alloc = last_meta.get("target_allocation")  # dict: {class: pct}

    last_date = points[-1][0]
    last_value = points[-1][1]

    if target_alloc and isinstance(target_alloc, dict):
        # İki subplot: sol pie (gerçek), sağ grouped bar (hedef vs gerçek)
        fig, (ax_pie, ax_bar) = plt.subplots(1, 2, figsize=(14, 6), constrained_layout=True)

        # Sol: gerçek dağılım pie
        sorted_classes = sorted(class_totals.items(), key=lambda x: x[1], reverse=True)
        labels = [c[0] for c in sorted_classes]
        sizes = [c[1] for c in sorted_classes]
        colors = plt.cm.tab20.colors[:len(labels)]
        ax_pie.pie(sizes, labels=labels, colors=colors, autopct="%1.1f%%", startangle=90, textprops={"fontsize": 9})
        ax_pie.set_title(f"Gerçek Dağılım — {last_date}", fontsize=11)

        # Sağ: grouped bar (hedef vs gerçek)
        all_classes = sorted(set(list(class_totals.keys()) + list(target_alloc.keys())))
        actual_vals = [class_totals.get(c, 0.0) for c in all_classes]
        target_vals = []
        for c in all_classes:
            tv = target_alloc.get(c, 0.0)
            try:
                target_vals.append(float(tv))
            except (TypeError, ValueError):
                target_vals.append(0.0)

        x_pos = list(range(len(all_classes)))
        bar_w = 0.35
        bars_actual = ax_bar.bar([x - bar_w / 2 for x in x_pos], actual_vals, bar_w, label="Gerçek", color="#1f77b4")
        bars_target = ax_bar.bar([x + bar_w / 2 for x in x_pos], target_vals, bar_w, label="Hedef", color="#ff7f0e", alpha=0.7)
        ax_bar.set_xticks(x_pos)
        ax_bar.set_xticklabels(all_classes, fontsize=8, rotation=30, ha="right")
        ax_bar.set_ylabel("Ağırlık (%)")
        ax_bar.set_title("Hedef vs Gerçek Dağılım", fontsize=11)
        ax_bar.legend(fontsize=9)
        ax_bar.grid(True, alpha=0.25, axis="y")

    else:
        # İki subplot: sol asset class pie, sağ pozisyon bazlı pie (mevcut davranış)
        fig, (ax_pie, ax_pos) = plt.subplots(1, 2, figsize=(14, 6), constrained_layout=True)

        # Sol: varlık sınıfı pie
        sorted_classes = sorted(class_totals.items(), key=lambda x: x[1], reverse=True)
        labels = [c[0] for c in sorted_classes]
        sizes = [c[1] for c in sorted_classes]
        colors = plt.cm.tab20.colors[:len(labels)]
        ax_pie.pie(sizes, labels=labels, colors=colors, autopct="%1.1f%%", startangle=90, textprops={"fontsize": 9})
        ax_pie.set_title(f"Varlık Sınıfı Dağılımı — {last_date}", fontsize=11)

        # Sağ: pozisyon bazlı pie (mevcut render davranışı)
        pos_breakdown = position_breakdown(last_meta)
        if pos_breakdown:
            pos_breakdown.sort(key=lambda x: x[1], reverse=True)
            plabels = [p[0] for p in pos_breakdown]
            psizes = [p[1] for p in pos_breakdown]
            pcolors = plt.cm.tab20.colors[:len(plabels)]
            ax_pos.pie(psizes, labels=plabels, colors=pcolors, autopct="%1.1f%%", startangle=90, textprops={"fontsize": 9})
            ax_pos.set_title(f"Pozisyon Dağılımı — ${last_value:,.0f}", fontsize=11)
        else:
            ax_pos.text(0.5, 0.5, "Pozisyon verisi yok", ha="center", va="center", fontsize=12, color="gray")
            ax_pos.set_title("Pozisyon Dağılımı", fontsize=11)

    fig.suptitle("Varlık Sınıfı Dağılımı", fontsize=13, fontweight="bold")

    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    today_str = date.today().strftime("%Y-%m-%d")
    out_path = CHARTS_DIR / f"allocation_{today_str}.png"
    fig.savefig(out_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return out_path


def _pearson_corr(x: list[float], y: list[float]) -> float:
    """Pearson korelasyon katsayısı. Sabit seri (stdev=0) için 0 döner."""
    n = len(x)
    if n < 2:
        return 0.0
    mx = sum(x) / n
    my = sum(y) / n
    num = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y))
    den_x = sum((xi - mx) ** 2 for xi in x)
    den_y = sum((yi - my) ** 2 for yi in y)
    den = math.sqrt(den_x * den_y)
    if den < 1e-15:
        return 0.0
    return num / den


def render_correlation(args) -> Path | None:
    """Pozisyon korelasyon matrisi — pairwise Pearson, imshow heatmap."""
    points = collect_history()
    if len(points) < 3:
        print("⚠ Korelasyon matrisi için en az 3 snapshot gerekli.", file=sys.stderr)
        return None

    # Her snapshot'taki pozisyonların değerini topla: {ticker: [values_by_snapshot]}
    # Getiri hesaplamak için her snapshot'ta her pozisyonun portfoy_pay_yuzde'sini al
    ticker_values: dict[str, list[float | None]] = {}
    n_snaps = len(points)

    for i, (d, total_val, meta) in enumerate(points):
        positions = meta.get("positions") or []
        seen_tickers: set[str] = set()
        for p in positions:
            ticker = p.get("ticker")
            if not ticker:
                continue
            ticker = str(ticker)
            pct = p.get("portfoy_pay_yuzde")
            if pct is None:
                continue
            try:
                pct = float(pct)
            except (TypeError, ValueError):
                continue
            if ticker not in ticker_values:
                ticker_values[ticker] = [None] * n_snaps
            ticker_values[ticker][i] = pct * total_val / 100.0  # yaklaşık pozisyon değeri
            seen_tickers.add(ticker)

    # 2+ snapshot'ta görünen pozisyonları filtrele
    valid_tickers: list[str] = []
    for ticker, vals in ticker_values.items():
        present_count = sum(1 for v in vals if v is not None)
        if present_count >= 2:
            valid_tickers.append(ticker)

    if len(valid_tickers) < 2:
        print("⚠ Korelasyon matrisi için en az 2 pozisyon (her biri 2+ snapshot'ta) gerekli.", file=sys.stderr)
        return None

    valid_tickers.sort()

    # Her pozisyon için inter-snapshot getiri serisi hesapla
    # Sadece her iki ardışık snapshot'ta da mevcut olan noktalar
    ticker_returns: dict[str, list[float]] = {t: [] for t in valid_tickers}
    # Ortak snapshot çifti indekslerini bul (tüm tickerlar için aynı indeks setini kullan)
    # Her ticker çifti için ortak getiri noktalarını bul
    # Strateji: her ticker için tüm geçerli getiri noktalarını sakla, çiftler için kesişim al
    ticker_return_map: dict[str, dict[int, float]] = {t: {} for t in valid_tickers}
    for t in valid_tickers:
        vals = ticker_values[t]
        for i in range(1, n_snaps):
            if vals[i] is not None and vals[i - 1] is not None and vals[i - 1] > 0:
                ret = (vals[i] / vals[i - 1] - 1) * 100
                ticker_return_map[t][i] = ret

    # Korelasyon matrisi
    n_t = len(valid_tickers)
    corr_matrix: list[list[float]] = [[0.0] * n_t for _ in range(n_t)]

    for i in range(n_t):
        for j in range(n_t):
            if i == j:
                corr_matrix[i][j] = 1.0
                continue
            map_i = ticker_return_map[valid_tickers[i]]
            map_j = ticker_return_map[valid_tickers[j]]
            common_indices = sorted(set(map_i.keys()) & set(map_j.keys()))
            if len(common_indices) < 2:
                corr_matrix[i][j] = 0.0
                continue
            xs = [map_i[k] for k in common_indices]
            ys = [map_j[k] for k in common_indices]
            corr_matrix[i][j] = _pearson_corr(xs, ys)

    # Heatmap çiz
    fig, ax = plt.subplots(figsize=(max(6, n_t * 0.9 + 2), max(5, n_t * 0.8 + 2)), constrained_layout=True)

    im = ax.imshow(corr_matrix, cmap="RdBu_r", vmin=-1, vmax=1, aspect="equal")

    # Değerleri hücrelere yaz
    for i in range(n_t):
        for j in range(n_t):
            val = corr_matrix[i][j]
            text_color = "white" if abs(val) > 0.6 else "black"
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=8, color=text_color)

    ax.set_xticks(list(range(n_t)))
    ax.set_yticks(list(range(n_t)))
    ax.set_xticklabels(valid_tickers, fontsize=8, rotation=45, ha="right")
    ax.set_yticklabels(valid_tickers, fontsize=8)
    ax.set_title("Pozisyon Korelasyon Matrisi", fontsize=13, fontweight="bold")

    cbar = fig.colorbar(im, ax=ax, shrink=0.8)
    cbar.set_label("Pearson Korelasyon", fontsize=9)

    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    today_str = date.today().strftime("%Y-%m-%d")
    out_path = CHARTS_DIR / f"correlation_{today_str}.png"
    fig.savefig(out_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return out_path


# -- Chart dispatch tablosu --
CHART_RENDERERS: dict[str, callable] = {
    "pnl": render,
    "drawdown": render_drawdown,
    "rolling": render_rolling,
    "allocation": render_allocation,
    "correlation": render_correlation,
}


def main():
    p = argparse.ArgumentParser(description="Portföy grafik üretici")
    p.add_argument("--days", type=int, default=90, help="Projeksiyon süresi (default 90 gün)")
    p.add_argument("--no-projection", action="store_true", help="Sadece geçmiş, projeksiyon yok")
    p.add_argument("--open", action="store_true", help="macOS'ta üretilen PNG'yi otomatik aç")
    p.add_argument(
        "--chart",
        choices=["pnl", "drawdown", "rolling", "allocation", "correlation", "all"],
        default="pnl",
        help="Grafik tipi (default: pnl)",
    )
    p.add_argument("--rolling-window", type=int, default=30, help="Rolling getiri pencere süresi (gün, default 30)")
    args = p.parse_args()

    if args.chart == "all":
        charts_to_render = ["pnl", "drawdown", "rolling", "allocation", "correlation"]
    else:
        charts_to_render = [args.chart]

    generated: list[Path] = []
    for chart_type in charts_to_render:
        renderer = CHART_RENDERERS[chart_type]
        out_path = renderer(args)
        if out_path is not None:
            generated.append(out_path)
            print(out_path)

    if not generated:
        print("⚠ Hiçbir grafik üretilemedi.", file=sys.stderr)
        sys.exit(1)

    if args.open and sys.platform == "darwin":
        for gpath in generated:
            try:
                subprocess.run(["open", str(gpath)], check=False)
            except OSError as e:
                print(f"⚠ Otomatik açma başarısız ({gpath.name}): {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
