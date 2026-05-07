# Portfoy Snapshot Ornegi

Bu dosya portfoy snapshot formatini gosteren bir ornektir. Gercek veri degildir.

---

```yaml
---
snapshot_date: 2026-01-15
total_value_usd: 50000
total_value_try: 1750000
fx_rate_usdtry: 35.00

positions:
  - ticker: THYAO
    type: bist_stock
    weight_pct: 40
    entry_price: 285.00
    current_price: 312.50
    quantity: 2240
    value_try: 700000
    unrealized_pnl_pct: 9.65
    rationale: >
      Yolcu trafiği toparlanması devam ediyor. 2025 Q4 yolcu sayısı yıllık %14 arttı.
      Yakıt maliyetlerindeki gerileme marjları destekliyor. Forward P/E 5.2x ile
      sektör ortalaması 7.8x'in altında işlem görüyor.
    invalidation_trigger: >
      USD/TRY 38 üzerine çıkarsa yakıt maliyeti baskısı artar. Yolcu büyümesi %5'in
      altına düşerse veya Q1 2026 EBITDA marjı %22'nin altında gelirse pozisyon
      küçültülecek.

  - ticker: TI4
    type: tefas_fund
    fund_name: "TEB Portfoy Borsa Istanbul 30 Endeks Fonu"
    weight_pct: 35
    nav_entry: 4.8500
    nav_current: 5.1200
    units: 119731
    value_try: 612600
    unrealized_pnl_pct: 5.57
    rationale: >
      BIST-30 endeksine pasif maruziyet. Bireysel hisse riskini dağıtmak için
      çekirdek pozisyon olarak tutuluyor. TER %0.42 ile kategorisinde rekabetçi.
    invalidation_trigger: >
      BIST-30 200 günlük hareketli ortalamanın %10'dan fazla altına kırarsa
      pozisyonun yarısı tasfiye edilecek. VIX eşdeğeri (VBIST) 35 üzerine
      çıkarsa hedge değerlendirilecek.

  - ticker: TP2
    type: para_piyasasi_fund
    fund_name: "Tacirler Portfoy Para Piyasası Fonu"
    weight_pct: 25
    nav_entry: 1.2340
    nav_current: 1.2890
    units: 339023
    value_try: 437100
    unrealized_pnl_pct: 4.46
    rationale: >
      Nakit yönetimi ve likidite tamponu. Politika faizi %42.5 seviyesinde;
      para piyasası fonları yıllık ~%40 net getiri sağlıyor. Fırsat maliyeti
      düşük tutularak piyasa düzeltmelerinde alım gücü korunuyor.
    invalidation_trigger: >
      TCMB faiz indirimi döngüsü hızlanırsa (3 ardışık toplantıda 250+ baz
      puan indirim) kısa vadeli tahvil fonuna geçiş değerlendirilecek.

macro_context:
  tcmb_policy_rate: 42.50
  cpi_yoy: 38.2
  usdtry: 35.00
  bist100: 10450
  vbist: 22.4
  us_10y_yield: 4.15
  global_risk_sentiment: "nötr"
  next_tcmb_meeting: 2026-01-23
---
```

## Analiz

Portfoy toplam 1.750.000 TL (~50.000 USD) değerinde. Ağırlık dağılımı %40 tekil hisse, %35 endeks fonu, %25 para piyasası şeklinde kurgulandı. Bu dağılım sıkılaştırma döngüsünün son çeyreğine uygun bir defansif-büyüme dengesi yansıtıyor. THYAO pozisyonu sektörel toparlanma teziyle taşınırken, TI4 üzerinden BIST-30'a geniş maruziyet korunuyor.

Para piyasası ağırlığı (%25) mevcut faiz ortamında fırsat maliyetini minimize ederken, olası düzeltmelerde alım gücü sağlıyor. TCMB'nin 23 Ocak toplantısında faiz kararı kritik: 250 baz puanlık indirim sinyali gelirse para piyasasından kısa vadeli tahvile rotasyon planlanıyor. Makro tarafta enflasyonun %38.2 seviyesindeki seyri ve kurdaki görece istikrar (35.00) mevcut pozisyonlamayı destekliyor. Risk göstergesi VBIST 22.4 ile tarihsel ortalamanın altında; bu durum agresif hedge gerektirmiyor.
