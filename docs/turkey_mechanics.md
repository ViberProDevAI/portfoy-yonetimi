# Türkiye Mekanikleri — Referans Doküman

> Bu doküman Türkiye'nin standart makro çerçeveyle açıklanamayan iç dinamiklerini,
> siyaset→piyasa aktarım kanallarını ve piyasa mikro yapısını tanımlar.
> Skill prompt'undaki (SKILL.md) kısa çerçeve bölümü bu dokümanın özetidir;
> derin analiz gerektiren durumlarda bu dosya okunur.
>
> Son güncelleme: 2026-05-07. Rakamlar bayatlar — her analizde EVDS/WebSearch
> ile teyit et.

---

## 1. ANA TEZ: SİYASET = EKONOMİ

Türkiye'de faizi piyasa değil Saray belirler, carry trade'i global fon akışı değil siyasi
istikrar algısı yönetir, şirket değerlemesi bilançodan çok ihale yakınlığından beslenir.
Standart EM çerçevesi ("faiz yükselir → enflasyon düşer → kur stabilize olur") Türkiye'de
doğrusal çalışmaz çünkü siyasi müdahale zincirin her halkasında devreye girebilir.

**Temel aktarım zinciri:**
```
Erdoğan kararı/söylemi
  → TCMB politikası (bağımsızlık derecesine göre)
    → Faiz/likidite
      → Carry trade akışı (giriş veya çıkış)
        → TL kuru
          → Enflasyon (ithalat kanalı)
            → Reel gelir / tüketim
              → BIST + tahvil fiyatlaması
```
Bu zincir iki yönde de işler: ortodoks politika → zincir yukarı yönlü çalışır (carry girişi,
TL güçlenir, CDS daralır). Siyasi şok → zincir ters döner (çıkış, TL çöker, CDS patlar).
Mart 2025 İmamoğlu tutuklaması bir hafta içinde BIST -%15, lira -%12.7, $16B çıkış,
$25B rezerv yakımı — tek bir siyasi olay ayların birikimini sildi.

---

## 2. TCMB BAĞIMSIZLIĞI (VEYA YOKLUĞU)

### Başkan devir tablosu (2019-2026)

| Başkan | Görev | Neden ayrıldı |
|---|---|---|
| Murat Çetinkaya | 2016-Tem 2019 | Faizi yeterince hızlı indirmedi |
| Murat Uysal | Tem 2019-Kas 2020 | İndirimlerine rağmen lira zayıfladı |
| Naci Ağbal | Kas 2020-Mar 2021 | 875bp artış yaptı; 200bp'lık son artıştan 2 gün sonra gece yarısı görevden alındı |
| Şahap Kavcıoğlu | Mar 2021-Haz 2023 | Heterodoks deneyi yürüttü; seçim sonrası değiştirildi |
| Hafize Gaye Erkan | Haz 2023-Şub 2024 | %8.5'ten %42.5'e çıkardı; medya baskısı gerekçesiyle istifa |
| Fatih Karahan | Şub 2024-devam | %50'ye çıkardı, Ara 2025'te %38'e indirdi |

### Erdoğan doktrini: "Faiz sebep, enflasyon sonuç"
17 Kasım 2021'de AKP grup toplantısında formüle edildi. Mantık: düşük faiz → düşük
girdi maliyeti → düşük fiyat. Ortodoks teoriyi tersine çevirir. Her uygulandığında
(Eyl-Ara 2021: %19→%14) enflasyon hızlandı, lira çöktü.

### Ağbal episodu (Kas 2020 - Mar 2021)
Ağbal kümülatif 875bp artırdı, politika faizini %19'a getirdi. Sonuç: $10B portföy
girişi, lira %18 değerlendi. 18 Mart 2021'de beklentinin iki katı 200bp artırdı.
İki gün sonra cumartesi gece yarısı 02:00'de Cumhurbaşkanlığı kararnamesiyle görevden
alındı. Pazartesi: lira %16 çöktü (7.21→8.40), BIST %9 intraday düştü, işlemler
askıya alındı. Bu tek olay yatırımcı güvenini diğer tüm olaylardan fazla sarstı.

### Ortodoks dönüş (Haz 2023-devam)
Mayıs 2023 seçimlerinden sonra Mehmet Şimşek maliye bakanı, Erkan başkan olarak
atandı. Faiz %8.5'ten ilk ay %17.5'e, ardından kademeli olarak Mar 2024'te %50'ye
çıktı. CDS 700+'dan 300 altına indi, Türkiye Kas 2023'te $2.5B eurobond ihraç etti.

**Sürdürülebilirlik sorusu:** Erdoğan 5 yılda 4 başkan attı. Ortodoksi bir TİCARET,
yapısal bir dönüşüm değil — aksi kanıtlanana kadar. Yandaş medya Şimşek'i açıkça
eleştirmeye başladı (Mayıs 2025). İzlenecek sinyal: başkan değişikliği, Şimşek
istifası/görevden alınması, enflasyon düşüşünden hızlı faiz indirimi.

---

## 3. CARRY TRADE MEKANİKLERİ

### Nasıl çalışır
Düşük faizli para biriminde borçlan (JPY %0.75, USD ~%5, EUR ~%3.5) → TL'ye çevir →
kısa vadeli TL enstrümanlara park et (DİBS, mevduat, TLREF bağlı notlar, %35-50 getiri)
→ vade sonunda geri çevir. Kâr = faiz farkı − kur kaybı.

### Neden kırılgan
Ani kur hareketi aylarca biriken carry'yi saatler içinde siler. Ağustos 2018'de lira bir
ayda %40 kaybetti. Mart 2021'de bir gecede %16. Matematik: TL'de yıllık %50 kazanıyorsun
ama lira bir haftada %15 kaybederse yıllık getirin silindi.

### Tarihsel patlamalar
- **Ağu 2018 (Brunson krizi):** ABD çelik/alüminyum tarifelerini ikiye katladı. Lira
  ~4.8'den 7+'ya (haftalarda -%40). Enflasyon %24.5. Carry pozisyonları yok oldu.
- **Mar 2021 (Ağbal görevden alma):** Bir gecede %16 lira düşüşü, 4 aylık carry birikimi
  silindi.
- **Ara 2021 (Heterodoks deney):** Kavcıoğlu enflasyon yükselirken %19'dan %14'e
  indirdi. Lira 2021'de %44 kaybetti. KKM acil çözüm olarak icat edildi.

### Mevcut durum (2025-2026)
Politika faizi %38 (Ara 2025), 2026 sonu beklentisi ~%30 (JPMorgan). TÜFE %32 (Nis
2026). Reel getiri TÜFE'ye göre +%6, ENAG'a göre (-%16) derinden negatif. Carry
pozisyonları tahminen $50-60B. Japon bireysel yatırımcılar önemli katılımcı (900,000+
lira-yen kontratı). Şimşek aşırı carry girişine karşı önlem sinyali verdi.

**Kritik eşik:** Carry pozisyon büyüklüğü ($50-60B) vs swap hariç net rezerv ($66B).
Pozisyonlar rezervi aşarsa ani çözülme sistemik risk yaratır.

---

## 4. KKM (KUR KORUMALI MEVDUAT)

20 Aralık 2021'de heterodoks krizin dibinde tanıtıldı. TL mevduat sahiplerine garanti:
lira, mevduat faizinden fazla değer kaybederse TCMB/Hazine farkı öder.

**Mekanizma:** Devlet her mevduat sahibine lira üzerine put opsiyonu yazıyor. Özel
FX riskini egemen mali riske dönüştürür.

**Zirve bakiye:** 2023 ortasında $140B'ı aştı — herhangi bir EM egemen bilançosundaki
en büyük koşullu yükümlülüklerden biri.

**Toplam mali maliyet:** Başlangıçtan sonlandırmaya ~2.6 trilyon TL ($59B).

**Çözülme:** $140B zirveden Ağu 2025'te $12B altına indi. Kurumsal KKM açma/yenileme
15 Şub 2025'te durduruldu. Şema Ağustos 2025'te resmen sonlandırıldı.

**Portföy etkisi:** KKM'nin başarılı çözülmesi egemen kredi için net pozitif, ama
baskı altında böyle araçlar icat etme emsali kurumsal yatırımcılar için kalıcı
kırmızı bayrak.

---

## 5. NET REZERVLER — GERÇEK YANGIN SÖNDÜRME KAPASİTESİ

### Üç katman
1. **Brüt rezerv:** Manşet rakam. TCMB'nin elindeki her şeyi içerir. Ara 2026'da
   $197.5B. Etkileyici görünür ama yanıltıcıdır.
2. **Net rezerv:** Brüt − kısa vadeli FX yükümlülükleri. Yerel bankalara borçlu olunan
   miktarı (FX zorunlu karşılıklar vb.) çıkarır.
3. **Swap hariç net rezerv:** Gerçek rakam. Yerel bankalarla swap anlaşmalarıyla
   borçlanılan FX'i de çıkarır. Bu gerçek müdahale kapasitesidir.

### Neden swap hariç önemli
TCMB yerel bankalardan swap hatlarıyla sistematik FX borçlandı (USD alır, TL teminat
verir). FX defterde gözükür ama geri ödenecektir. Swap hariç net rezerv derinden
negatife gitti.

### Tarihsel dipler (2023 seçim öncesi)
- Mahfi Eğilmez tahmini: -$39.6B
- Eski TCMB başkanı Durmuş Yılmaz: -$55B
- Goldman Sachs: -$60B

Negatif net rezerv = TCMB elindekinden fazla FX borçlu. Gerçek müdahale kapasitesi sıfır.

### Toparlanma
Swap hariç net rezerv 2025 sonunda $66B'a yükseldi — diplerden $120B+ salınım.
Bu ortodoks dönüşün en önemli makro iyileşmesi.

### Arka kapı müdahalesi
Ortodoks dönüş öncesi kamu bankaları (Halkbank, Ziraat, Vakıfbank) TCMB adına piyasada
USD sattı — doğrudan müdahale olarak görünmeden rezervleri eritti. 2019-2020'de bu
kanaldan tahminen $128B FX satıldı. TCMB ayrıca 2023 H1'de 102 ton altın sattı.

**İzlenecek sinyal:** Haftalık TCMB rezerv verisi (Perşembe yayınlanır). Swap hariç
nette sürekli düşüş = arka kapı müdahalesi veya sermaye kaçışı sinyali.

---

## 6. ENFLASYON DİNAMİKLERİ — TÜRKİYE'YE ÖZGÜ

### Neden yapışkan
- **Gıda (%25 CPI ağırlığı):** Net gıda ithalatçısı. Kuraklık kırılganlığı yüksek.
  Nis 2026: gıda enflasyonu %34.5.
- **Enerji:** Net ithalatçı. FX geçişkenliği doğrudan — zayıf lira anında yakıt,
  doğalgaz, elektrik maliyetini artırır.
- **Kira:** Gecikmeli endeksleme. Oca 2026'da %56.6. Kira yenilemeler önceki yıl
  TÜFE'sini referans alır → 12 aylık geri besleme döngüsü.
- **Yönetilen fiyatlar:** Hükümetin belirlediği fiyatlar (tütün, alkol, toplu taşıma,
  elektrik tarifeleri) periyodik artırılır, toplu etki yaratır. Nis 2025: elektrik +%25,
  doğalgaz +%25.

### TÜIK güvenilirlik sorunu
Eski TÜIK başkanı Birol Aydemir (2011-2016) TÜIK'in enflasyonu %31 eksik raporladığını
ve üst yönetimin yüksek maliyetli kalemleri çıkarma talimatı verdiğini açıkça ifade etti.
Mayıs 2022'de TÜIK bireysel kalem fiyatlarını yayınlamayı durdurdu — harici doğrulama
imkansızlaştı.

### ENAG (Enflasyon Araştırma Grubu)
Büyük veri metodolojisi (TÜIK'in sabit sepetine karşı günlük milyonlarca online fiyat
tarıyor). Fark devasa:
- Ara 2024: TÜIK %44, ENAG %87 (~2x)
- Şub 2026: TÜIK %31.5, ENAG %54.1

Bu fark reel getiri hesaplamasını, ücret müzakerelerini ve dezenflasyon anlatısının
güvenilirliğini temelden etkiler.

### Aktarım mekanizması
Ders kitabından daha yavaş ve dağınık. Kredi kanalı baskın (faiz artışı → kredi büyümesi
yavaşlar → talep düşer). Ama geçişkenlik zayıflatılır: dolarizasyon (birçok işlem FX
fiyatlı), kayıt dışı ekonomi (büyük nakit/bankasız segment), geriye dönük endeksleme
(kira, ücret), yönetilen fiyat zamanlaması. Faiz artışlarının TÜFE'ye tam aktarımı
12-18 ay (ders kitabı EM'de 6-9 ay).

---

## 7. SEÇİM DÖNGÜSÜ EKONOMİSİ

### Kalıp
Seçim öncesi: mali musluklar açılır (asgari ücret artışı, ucuz kredi, enerji sübvansiyonu,
transfer ödemeleri). Seçim sonrası: kemer sıkma, faiz artışı, yönetilen fiyat düzeltmesi.

### 2023 — Ders kitabı vakası
**Seçim öncesi:** Asgari ücret kümülatif %100+ artış. KKM devasa mali maliyetle
sürdürüldü. Hanelere bedava doğalgaz. Kamu bankaları piyasa altı faizle kredi pompaladı.
TCMB faizi %8.5'te tutuldu (enflasyon %40+). Lira seçim öncesi kamu bankalarının arka
kapı FX satışıyla yapay stabilize edildi.

**Seçim sonrası (Haz 2023):** Şimşek atandı. TCMB faizi aylar içinde %8.5→%45. KDV
artırıldı, yakıt vergileri yükseltildi. CDS 700+'dan 300 altına.

### Mart 2024 yerel seçimler — Kısıt testi
Ortodoks program yumuşatılamadı. Bedava gaz yok, masif ücret artışı yok. Sonuç: AKP
tarihi yenilgi — İstanbul, Ankara ve birçok büyük şehri kaybetti. Ortodoksinin ekonomik
acısı doğrudan oya dönüştü.

### Mart 2025 — Siyaset her şeyi ezer
İmamoğlu tutuklanması 2008'den bu yana en kötü piyasa çöküşünü tetikledi. BIST -%15,
lira -%12.7 (rekor 42/USD), ~$16B çıkış, TCMB $25B rezerv yaktı. Tek bir siyasi olay
ayların rezerv birikimini ve güvenilirlik inşasını yok etti.

---

## 8. REJİM YAKINI vs BAĞIMSIZ ŞİRKETLER

### Devlet bankaları vs özel bankalar
Ziraat, Halkbank, Vakıfbank yarı-mali politika araçları olarak işlev görür:
- Hükümet talimatıyla piyasa altı faizle kredi verir
- TCMB vekili olarak lira savunması için FX satar
- Devlet tahvili ihracını absorbe eder

Seçim öncesi dönemlerde kamu bankası kredi büyümesi özel bankaları 20-30 puan aşabilir.
Türkiye Varlık Fonu zarar telafisi için 3 kamu bankasına ~$3B enjekte etti.

**Portföy etkisi:** Özel bankalar (AKBNK, GARAN, YKBNK) ortodoks-dönüş oyunudur.
Kamu bankaları yapısal olarak indirimli işlem görür — politika aracıdır, saf ticari
kuruluş değil. Ortodoks politika güvenilir olduğunda özel bankaları ağırlıkla tut;
kamu bankalarını her zaman göreceli olarak az tut.

### Düzenleme riski
Türkiye'de düzenleme bir gecede değişebilir:
- Açığa satış: Şub 2023'te tamamen yasaklandı, Oca 2025'te BIST-50 için kısmen
  açıldı, Mar 2025'te tekrar yasaklandı, Ağu 2025'te açıldı. Stres dönemlerinde
  açılan/kapanan bir toggle.
- FX alım kısıtlamaları: FX geliri olmayan şirketler $5M altında FX kredi alamaz.
- İhracat repatriyasyonu: FX ihracat gelirlerinin %40'ı TCMB'ye satılmak zorunda
  (Nis 2022'den beri).
- Anayasa Mahkemesi 2025 sonunda döviz kontrollerinin yasal temelini iptal etti —
  sonuçları hâlâ belirsiz.

---

## 9. YABANCI AKIŞ DİNAMİKLERİ

### Tarihsel seyir
BIST'te yabancı payı: %65-70 (2013 öncesi) → %28-30 (2022) → %37.23 (Ara 2024,
29,402 yabancı yatırımcı). TL tahvillerde yabancı payı: %20+ (2013) → ~%7 (2024-2025).

### MSCI EM ağırlığı çöküşü
Türkiye'nin MSCI EM ağırlığı ~%1.5-2'den ~%0.5'e düştü (Yunanistan, Katar, Kuveyt'in
altında). Pasif EM fon akışları Türkiye'yi neredeyse hiç etkilemiyor — piyasa aktif
tahsis kararlarına bağımlı.

### BlackRock sinyali
BlackRock'ın Frontiers Investment Trust'ı Türkiye'ye ~%10 pozisyon aldı (3. en büyük,
Suudi Arabistan ve BAE'den sonra). Gerekçe: yavaşlayan enflasyon ve istikrarlı faiz
indirimleri. 5 yılda akranlarının %98'ini geçen bir fonun Türkiye'yi 3. en büyük
bahsi yapması geniş kurumsal tahsis için dönüm noktası sinyali.

### "Para duvarı" tezi
BIST küçük bir piyasa. EM tahsis yapıcıları döndüğünde piyasa %20-30 hızla hareket
eder. Çıkışlarda da orantısız hasar — Mart 2025'te günlerde $16B çekildi.

### Giriş tetikleyicileri
Ortodoks politika güvenilirliği, pozitif reel faiz, CDS daralması, MSCI ağırlık artışı,
jeopolitik sakinlik, sell-side yükseltmeleri.

### Çıkış tetikleyicileri
Siyasi kriz (Mart 2025 tipi), erken algılanan faiz indirimi, yaptırım riski, net
rezerv bozulması.

### Net hata ve noksan — gizli akış
Türkiye'nin ödemeler dengesi verisinde kalıcı kayıt dışı çıkışlar: 2024'te $12.7B,
2025'te yıllıklaştırılmış $16-18B. Yurtiçi sermaye kaçışı ve kayıt dışı FX
işlemlerini temsil eder — rezervler üzerinde yapısal baskı.

---

## 10. PİYASA MİKRO YAPISI

### BIST yapısı
- Bankacılık hisseleri baskın. BIST-Banka/BIST-Sinai oranı 0.76'dan (2023 sonu)
  1.11'e (2024 sonu) yükseldi.
- Düşük serbest dolaşım: Birçok şirket çok düşük free float'a sahip (QNB Finansbank
  %0.12 kadar düşük). Düşük free float = yüksek volatilite, ince emir defterleri.
- Devre kesici: BIST-100'de %6 düşüşte piyasa geneli durdurma (hisse, türev, repo).
  Açığa satışta uptick kuralı %2 düşüşte aktifleşir.
- Takas: T+2, Takasbank (merkezi karşı taraf) ve MKK (merkezi saklama) üzerinden.

### Tahvil piyasası
- DİBS türleri: sabit kuponlu TL (2-10yr), değişken faizli (TLREF bağlı), TÜFE
  endeksli (anapara TÜFE'ye göre ayarlanır), sukuk (kira sertifikası).
- CDS 5Y: 2025 sonunda 210bp altına düştü (2018 krizinde 800+ bp zirve).
  CDS iyileşmesi ile yabancı tahvil sahipliği (%7) arasındaki fark normalleşme
  potansiyeli gösteriyor.
- Kredi notları: B1 (Moody's, Tem 2025 yükseltme), BB- (S&P stabil), BB-/pozitif
  (Fitch, Oca 2026). Hepsi yatırım yapılabilir seviyenin altında.

### FX piyasası mekanikleri
- TCMB müdahale araç seti: doğrudan ihale, kamu bankaları üzerinden arka kapı satışı,
  FX mevduat zorunlu karşılık oranları (FX vadesiz %30, TL karşılığı %2.5),
  FX kredi büyüme sınırı (aylık %0.5'e düşürüldü Mar 2025).
- De facto sermaye kontrolleri: Resmi kontrol yok ama makro-ihtiyati kısıtlamalar ağı
  benzer işlev görür. FX geliri olmayan şirketler $5M altında FX kredi alamaz. TL
  cinsinden yurt içi sözleşmeler zorunlu (taşınır mal istisnası Mar 2025'te geri geldi).
- Altın manipülasyonu: Ağu 2023'te altın ithalat kotası → işlenmemiş altın ithalatı
  $34B'dan $17B'a düştü, ama mücevher ithalatı $1.6B'dan $6.4B'a 4 katına çıktı.
  Altın ticaret açığı $20.3B (2023) → $11.8B (2024) → 2025'te tekrar $25.2B'a döndü.

### TEFAS ve fon piyasası
- Toplam AUM: 7.3 trilyon TL (Kas 2025). Emeklilik dahil 10 trilyon TL. 5.4 milyon
  hane, 2,100+ fon.
- Takasbank işletmesinde (2015'ten beri). Herhangi bir banka/aracı kurumdan herhangi
  bir fon alınabilir — bankanın kendi fonlarını kendi kanalından satma tekelini kırdı.
- Katılım fonları (şeriat uyumlu) büyüyen segment, sektör %15 bankacılık pazar payı
  hedefliyor.

### Stopaj (vergi) oranları — net getiriyi doğrudan etkiler

| Enstrüman | Stopaj |
|---|---|
| BIST hisse sermaye kazancı | %0 (beyan gerekmez) |
| Hisse ağırlıklı fonlar (%80+) | %0 |
| Devlet tahvili/bono (22.12.2021 sonrası) | %0 (30.06.2026'ya kadar uzatıldı) |
| Genel yatırım fonları | %17.5 (Tem 2025 artışı) |
| TL mevduat 6 aya kadar | %17.5 |
| TL mevduat 6-12 ay | %18 |
| TL mevduat 12 ay+ | %18 |
| Temettü | %15 |
| Girişim sermayesi/GYO (2+ yıl) | %0 |

### TMS 29 enflasyon muhasebesi
Türkiye 2021'den beri hiperenflasyonist sınıflandırmasında. Koşullar: cari yılda
ÜFE >%10 VE son 3 yılda >%100. Tüm BIST şirketleri (bankalar 2024'e kadar ertelenmiş)
parasal olmayan bilanço kalemlerini yeniden beyan etmek zorunda. Raporlanan kârları,
NAV'ı ve F/K oranlarını temelden değiştirir. 2024 proxy sezonunu aylarca geciktirdi.

---

## 11. SEKTÖREL SİYASİ BAĞIMLILIK HARİTASI

### Bankalar
**Aktarım kanalı:** TCMB faiz politikası NIM'i doğrudan yönetir; CDS = ülke riski
vekili; düzenleme riski (zorunlu karşılık, FX pozisyon limitleri bir gecede değişir).
**Dinamik:** Faiz yükselirken NIM önce daralır (mevduat maliyeti kredi getirisinden
hızlı yeniden fiyatlanır), sonra genişler (kredi defterleri döner). İndirme döngüsünde
tersi.
**İzle:** Haftalık TCMB verisi, PPK kararları, CDS spreadi.
**Pozisyonlama:** Ortodoks dönemde özel bankalar; kamu bankalarını göreceli az tut.

### Enerji
**Aktarım:** FX maliyet + TL gelir = doğal kısa pozisyon. Elektriğin %75'i dolar
endeksliydi. EPDK yönetilen fiyatlar belirler, gerçek maliyetlerin gerisinde kalır.
Siyasi isteksizlik hane tarifesi artırmakta.
**İzle:** EPDK tarife kararları, FX kuru, doğalgaz ithalat maliyeti.
**Pozisyonlama:** FX stabilize olmadıkça yapısal kısa; sözleşmeli kapasite olan
üreticilerde kısmen korunma.

### İnşaat / Gayrimenkul
**Aktarım:** Kamu ihaleleri, deprem sonrası yeniden inşa (450,000+ birim hedef),
kentsel dönüşüm kanunu, kredi kanalı (yeniden inşa için faizsiz kredi). İhale
yoğunlaşması yüksek.
**İzle:** Kamu ihale duyuruları, TOKİ konut başlangıçları, kredi büyüme verisi.
**Pozisyonlama:** Mali genişlemeyle yükselir, kemer sıkmayla düşer. Döngüsel.

### Savunma
**Aktarım:** Hükümet bütçesi tahsisi ve ihracat büyümesi gelir görünürlüğü sağlar.
2025'te $30B askeri harcama. İhracat $250M (2005) → $7.15B (2024). CAATSA yaptırımları
tedarik zincirlerini yurt içine yönlendirdi — ASELSAN 9 ayda %196.6. Ama PKK'nın Mayıs
2025'te dağılma açıklaması hisseleri düşürdü — barış temettüsü riski var.
**İzle:** Savunma bütçe tahsisi, ihracat sözleşme duyuruları, jeopolitik gerilim.
**Pozisyonlama:** Yapısal uzun; yurt içi ekonomik döngülere karşı bağışık.

### Perakende / Tüketici
**Aktarım:** Asgari ücret döngüsü (iş gücünün ~%40'ı asgari ücrette). 2025: 22,104 TL
net; 2026: 28,076 TL (+%27). Tüketici kredisi erişimi TCMB makro-ihtiyati kurallarıyla
kontrol edilir. Enflasyon geçiş kabiliyeti marjı belirler.
**İzle:** Asgari ücret duyurusu, tüketici güveni, kredi kartı harcama verisi.
**Pozisyonlama:** BIM tipi indirimli perakende enflasyondan fayda görür; isteğe bağlı
perakende faiz artışlarından zarar görür.

### Telekom
**Aktarım:** BTK lisans rejimi, yüksek vergi yükü (%55-60 mobilde), oligopol yapısı
(Turkcell + Türk Telekom = mobil %70).
**İzle:** BTK tarife kararları, frekans ihaleleri, abone verisi.
**Pozisyonlama:** Defansif; TL gelir/TL maliyet uyumu; stabil dönemlerde temettü
getirisi oyunu.

### Çelik / Sanayi
**Aktarım:** İhracat odaklılık doğal FX hedge sağlar (lira değer kaybı = dolar
cinsinden düşük maliyet). Anti-damping koruması (Çin/Rus çeliğe %6-43 tarife).
Enerji maliyet maruziyeti.
**İzle:** Global çelik fiyatları, FX kuru, anti-damping kararları, CBAM (AB Karbon
Sınır Düzenleme Mekanizması) uyum maliyetleri.

---

## 12. KRİTİK İZLEME LİSTESİ

| Gösterge | Kaynak | Sıklık | Neden önemli |
|---|---|---|---|
| TCMB swap hariç net rezerv | TCMB | Haftalık (Prş) | Türkiye'nin en önemli tek rakamı |
| CDS 5Y spreadi | Piyasa | Sürekli | Ülke riskinin en hızlı anlık ölçüsü |
| Net hata ve noksan | TCMB/TÜIK | Aylık | Yurt içi sermaye kaçışı göstergesi |
| MKK yabancı saklama verisi | MKK | Haftalık | Yabancı akış yönü |
| Kamu vs özel banka kredi büyüme farkı | BDDK | Aylık | Politika kredisi aktivasyonu |
| TÜIK TÜFE + ENAG karşılaştırması | TÜIK/ENAG | Aylık (ayın 3'ü) | Reel getiri ve dezenflasyon güvenilirliği |
| Asgari ücret duyurusu | Komisyon | Yıllık (Ara) | Enflasyon ve mali sinyal |
| TCMB başkan görev süresi | Cumhurbaşkanlığı | — | Değişirse ortodoksi muhtemelen biter |
| Şimşek'in durumu | Hükümet | — | İstifa/görevden alma = ekonomi politikası rejim değişikliği |
| PPK takvimi | TCMB | 8x/yıl | Faiz kararı + forward guidance |
| EPDK tarife kararları | EPDK | Üç aylık | Enerji fiyatları TÜFE'yi doğrudan besler |
| Rating ajans incelemeleri | S&P/Fitch/Moody's | Yarı yıllık | IG yükseltme patikası akışları yönlendirir |
| MSCI rebalancing | MSCI | Üç aylık (Şub/May/Ağu/Kas) | %0.5 EM ağırlığında ekleme/çıkarmalar hisseleri sert hareket ettirir |

---

## 13. TARİHSEL ÇAPA REFERANSLARI

Bu olaylar analiz sırasında karşılaştırma noktası olarak kullanılabilir — ama sadece
mevcut analizin parçası olduğunda (SKILL.md ısıtma kuralı geçerli).

- **2001 krizi + Derviş programı:** Bankacılık reformu, TCMB bağımsızlığı, IMF $20B.
  Enflasyon 1990'ların %70 ortalamasından 2003'te %12'ye. Fark: Derviş hayatta kalmak
  isteyen koalisyondan tam siyasi destek aldı; Şimşek, 5 yılda 4 başkan atan Erdoğan
  altında çalışıyor.
- **2013 Gezi/taper tantrum:** Yabancı payı zirve noktası ve çıkışın başlangıcı.
- **Ağu 2018 Brunson krizi:** Carry blowup şablonu.
- **Mar 2021 Ağbal görevden alma:** Güvenilirlik yıkımı şablonu.
- **Ara 2021 heterodoks deney:** KKM'nin doğuşu, "faiz sebep" politikasının sonuçları.
- **Haz 2023 ortodoks dönüş:** Şimşek + faiz artışı döngüsü şablonu.
- **Mar 2025 İmamoğlu tutuklaması:** Siyasi tail risk'in somutlaştığı en yakın örnek.
