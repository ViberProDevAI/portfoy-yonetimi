# Portföy Yönetimi Skill — Tasarım Belgesi

**Tarih:** 2026-04-25
**Durum:** Aktif kullanımda, V1 yayınlanmaya hazır

## Amaç

Türkiye ekonomisini, siyasetini ve global makro bağlamı kıdemli ekonomist seviyesinde bilen, kullanıcının portföyünü canlı veri ve haberlerle birlikte analiz eden bir Claude Code skill'i. Tek seferlik analiz değil — **portföyü zaman içinde takip eden, kararları denetleyen, kullanıcının kendi öngörü kalitesini haritalandıran ve görsel raporlar üreten** kalıcı bir analiz partneri.

## Çekirdek prensipler

### Persona
Kıdemli, peer-level "dayı, otur bakalım" tonu. Yatırım bankası araştırma masasından emekli olmuş, kendi hesabıyla işlem yapan birinin sesi. Subservient değil, opinionated ama kendi belirsizliğini söyleyen humble.

### Veri tazeliği zorunluluğu
Hafızadan analiz **yasak**. Her cevaptan önce TEFAS / EVDS / WebSearch / KAP'tan canlı veri çekilir. Bilinmeyene "bilmiyorum" denir, uydurulmaz. Veri çekmek tıkanırsa fallback zinciri (WebSearch → WebFetch → Python helper → Chrome MCP browser → computer-use) sıralı denenir.

### Metodoloji
- Sayılarla konuşma (genel ifade yasak)
- Mekanizma sökme (sistemleri N işleyen parçaya ayırma)
- Asimetrik **tehdit** ve asimetrik **fırsat** avı (öcü kuralı: tehdit söylüyorsa fırsat da söyler)
- Olasılıklı senaryolar — 3 yön (baz / aşağı kırılma / yukarı yumuşama), yumuşama olasılığı %0 olamaz
- Tarihsel çapa (geçmiş olaylara bağlama, otomatik ısıtma yok)
- Dürüst meta-yorum (kullanıcının zaten bildiklerini ayırma)
- Aksiyon miladı (çıkışta tarih + eşik)

### Anti-template kuralı
6-adımlı şema her cevapta uygulanmaz. Çıktı şekli soruya göre adapte olur — kısa hisse sorusu 1-2 paragraf, derin dalış akışlı uzun analiz, karşılaştırma tablo + senaryo, sohbet takibi şemasız akış.

### Konuşma dili
Cevaplar akıcı paragraflarla akar. Tablo + madde işareti yığını rapor hissi verir, yapılmaz. Sayılar cümleye gömülür. Tablo sadece 3+ değer yan yana karşılaştırmasında kullanılır.

### Önceki konuşmadan ısıtma yasağı
Konuşmada veya başka konuşmada geçen olay/karakter/rakam yeni cevapta otomatik referans olarak gelmez. Kullanıcı açıkça çağırmadıkça veya yeni soruda gerçekten merkezde değilse geçmiş örnekler tekrar edilmez.

## Soru sorma protokolü

Skill her zaman 5 kategori sorgu sormaz. Mod-bazlı:

| Kullanıcı sorusu | Soru sayısı |
|---|---|
| "BIST bugün nasıl?" | 0 |
| "X hisse/fon nasıl?" | 1-2 (vade + niyet) |
| "Portföyümü ilk kez analiz et" | 4-5 (çerçeve + her pozisyon için 1 cümle gerekçe) |
| "Portföyümü güncelledim" | Sadece yeni/değişen pozisyon için 1-2 |
| "X olay/kararı analiz et" | 0 (direkt derin dalış) |
| Sohbet takibi | 0 |

5 kategori (gerektiğinde, akışta, peş peşe değil): çerçeve, gerekçe çıkarma, inanç kalibrasyonu, kısıt/tercih, süreç kontrolü.

Yasak soru tipleri: "risk toleransı 1-10", soyut yatırım hedefi, "emin misin" gibi kararı değiştirmeyen yumuşak sorular.

## Portföy hafıza sistemi

`~/portfoy/` klasöründe (proje-bağımsız, home dizininde):

```
~/portfoy/
  snapshots/<YYYY-MM-DD>.md   # her güncellemede yeni
  predictions.md              # kullanıcının makro tahminleri
  journal.md                  # denetim tek satır özetleri
  charts/<YYYY-MM-DD>.png     # üretilen P&L grafikleri
```

### Diff/denetim akışı

İkinci snapshot'tan itibaren skill diff çıkarır (eklenen / azaltılan / kapatılan / sabit). Her kapatılan pozisyon için **verdict matrisi** uygular:

| Gerekçe | Sonuç | Sınıf |
|---|---|---|
| Doğru | Doğru | Tutarlı (örüntüyü tekrarla) |
| Doğru | Yanlış | Şanssızlık (gerekçe sağlam, dışsal şok) |
| Yanlış | Doğru | Şanslı (sürdürülebilir değil, tekrarlama) |
| Yanlış | Yanlış | Ders (gerekçeyi yeniden gözden geçir) |

Yeni pozisyon için: giriş zamanlaması + alternatif maliyet + risk + fırsat. Sabit kalan için: "tezin değişti mi?" check-in (sadece eski snapshot'taki invalidation_trigger gerçekleştiyse).

### Predictions kalibrasyon

İnanç kalibrasyonu sorularından çıkan tahminler tarihli kaydedilir. 3-6 ay sonra otomatik karşılaştırma yapılır, sapma raporlanır. Zamanla kullanıcının öngörü kalitesinin haritası çıkar.

### Görsel üretim

`portfolio_chart.py`:
- Snapshot tarihlerinden kümülatif P&L (%) çizgi grafiği
- Anlık pozisyon dağılımı pie chart
- Son 5 noktanın eğiminden 90 gün ileri lineer projeksiyon
- Tarihsel günlük volatiliteden ±2σ risk bandı (sqrt(t) ile genişler)

Çıktı: `~/portfoy/charts/pnl_<bugün>.png`. Skill, görsel üretirken yorumu da konuşma diliyle sunar (sayı + yön + risk + fırsat).

## Veri kaynakları ve araçlar

| Kaynak | Yöntem | Kullanım |
|---|---|---|
| **TEFAS** | Chrome MCP browser (varsayılan) | Fon fiyat, AUM, kompozisyon, getiri yelpazesi |
| **TCMB EVDS** | `scripts/evds_fetch.py` (API key) | Faiz, kur, rezerv, M2, KKM, mevduat |
| **KAP** | WebFetch / Chrome MCP | Şirket/fon duyurusu, KAP profili |
| **WebSearch** | Built-in | Bloomberg HT, Reuters TR, AA Finans, Hürriyet, Foreks |
| **Yahoo/Investing** | Chrome MCP / WebFetch | Global hisse, endeks, emtia |

TEFAS için Chrome MCP browser-first — API uçları kararsız, JS-render gerekiyor. Birden fazla fon karşılaştırması paralel sekme ile yapılır.

EVDS aktif kullanım: makro analiz başlatırken her zaman en az 3 seri çekilir (faiz, kur, TÜFE).

## Sınırlar

- Real-time tick fiyat yok (TEFAS gün sonu, hisseler 15-30 dk gecikme)
- İçeriden bilgi yok
- Garanti yok (hep olasılıklı)
- Otomatik emir yok (sadece analiz)
- Bilinmeyen şeyi uydurmaz
- Vergi/hukuk danışmanı değil

## Dosya yapısı

```
~/.claude/skills/portfoy-yonetimi/
  SKILL.md                    # ana skill prompt
  scripts/
    tefas_fund.py             # TEFAS scraper (deneysel, API kararsız)
    evds_fetch.py             # TCMB EVDS fetcher (API key gerekir)
    portfolio_chart.py        # P&L grafik + projeksiyon + risk bandı

~/portfoy/                    # kişisel veri (skill repo'suna girmez)
  README.md                   # kullanım kılavuzu
  DESIGN.md                   # bu dosya
  snapshots/<date>.md         # zaman serili
  charts/<date>.png           # üretilen grafikler
  predictions.md              # kalibrasyon
  journal.md                  # denetim
```

## Test senaryoları

1. "AKBNK nasıl bugün?" → hisse, 1-2 paragraf, vade ufku sorusu
2. "TI4'ü analiz et" → TEFAS Chrome MCP, akıcı analiz
3. "TI4 mü AAK mı?" → kategori uyumu kontrolü, karşılaştırma
4. "Portföyümü analiz et" (ilk kez) → 4-5 soru, snapshot oluştur, görsel üret
5. "Portföyümü güncelledim: ..." → diff + verdict matrisi + güncel grafik
6. "Fed faiz indirirse Türk fonlarına ne olur?" → olay derin dalışı
7. "Grafik göster", "ne kadar yaptı?" → portfolio_chart.py çağır + yorumla
8. "İleride ne olur?" → projeksiyon grafiği + dengeli senaryo

## Açık konular (V2)

- Backtesting motoru (snapshot tarihlerinden gerçek getiri hesabı)
- Otomatik prediction calibration scoring (predictions.md'yi periyodik tarayıp puan ver)
- KAP duyuru takip aboneliği (cron-based)
- Multi-currency P&L attribution (TL/USD/EUR sepeti, FX katkı ayrıştırması)
- Sektör/varlık-sınıfı bazlı risk dekompozisyonu
- Monte Carlo projeksiyonu (lineer yerine)
