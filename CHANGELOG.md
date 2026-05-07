# Changelog

## [1.2.0] — 2026-05-07

### Türkiye mekanikleri çerçevesi

- `docs/turkey_mechanics.md` — yeni: 13 bölümlük kapsamlı referans doküman. TCMB bağımsızlık barometresi, carry trade mekanikleri, KKM mirası, swap hariç net rezerv, ENAG/TÜİK enflasyon ikiliği, seçim döngüsü ekonomisi, sektörel siyasi bağımlılık haritası, piyasa mikro yapısı, tarihsel çapa referansları
- SKILL.md'ye "TÜRKİYE MEKANİKLERİ" bölümü — siyaset→piyasa aktarım zinciri, 6 mekanizma refleks kontrol listesi, sektörel bağımlılık özeti, script çıktılarını Türkiye merceğiyle okuma kılavuzu
- Skill artık her Türkiye analizinde otomatik olarak siyasi risk kanallarını, carry kırılganlığını, rezerv durumunu ve seçim takvimini tarar

## [1.1.0] — 2026-05-07

### Kantitatif analiz motoru

- `scripts/portfolio_analytics.py` — yeni: risk metrikleri (Sharpe, Sortino, max drawdown, Calmar, vol), benchmark karşılaştırması (BIST-100 alfa, tracking error, information ratio), korelasyon analizi (Pearson + HHI konsantrasyon), performans attribution (asset class + FX), stres testi (kur şoku, BIST çöküşü, faiz artışı, stagflasyon, custom), rebalancing sinyali (drift detection), maliyet takibi (brüt vs net)
- `scripts/portfolio_chart.py` — genişletildi: drawdown grafiği, rolling getiri karşılaştırması (benchmark ile), varlık sınıfı dağılımı (hedef vs gerçek bar chart), korelasyon heatmap. `--chart` arg ile seçim, `--chart all` ile hepsi
- Snapshot şeması genişletildi: `asset_class`, `sektor`, `costs` (komisyon/stopaj/diğer), `target_allocation`, `rebalance_threshold_pct`, `bist100_level`, `bist100_change_pct`
- SKILL.md'ye kantitatif analiz bölümü, güncellenmiş öz-denetim listesi, genişletilmiş snapshot akışı
- README ve CHANGELOG güncellemeleri

## [1.0.0] — 2026-05-07

### İlk yayın

- Çekirdek skill prompt'u (persona, metodoloji, yasaklar, öz-denetim)
- Portföy snapshot sistemi (YAML frontmatter + serbest analiz)
- Diff/denetim akışı ve verdict matrisi (doğru/yanlış gerekçe × sonuç)
- Predictions kalibrasyon defteri
- Veri kaynakları: TEFAS (Chrome MCP + script), TCMB EVDS (API script), KAP, WebSearch
- `scripts/portfolio_chart.py` — P&L grafiği, pozisyon dağılımı, lineer projeksiyon, ±2σ risk bandı
- `scripts/evds_fetch.py` — TCMB EVDS veri çekme aracı
- `scripts/tefas_fund.py` — TEFAS fon verisi çekme (API fallback)
- Test suite (`tests/`)
- Örnek dosyalar (`examples/`)
- Dokümantasyon: README, DESIGN, sources referansı
