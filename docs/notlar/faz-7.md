# Faz 7 notu: Menzil + açı ölçümü

- **Tarih:** 11 Aralık 2026
- **Plandaki yeri:** `PLAN.md`, "Faz 7 — Menzil + açı ölçümü"; analiz planı `docs/analiz_plani_faz7.md` (test setlerinden ve eğitimlerin bitişinden önce commit'lendi, `0bfe639`)
- **Git etiketi:** `faz-7`
- **Sonuç:** Bitti ölçütü sağlandı. Önerinin 2. aşaması (radar menzil ve açı ölçüyor) sentetik v2 izlerinde yapıldı; ana koşu kilitli test setlerinde bir kez koşuldu (`results/runs/2026-12-11_final_v2_rb`).
  - **Birincil soru (Test-A):** Transformer, 7 modlu IMM'den (EKF'li) daha iyi: genel −13,7 m (%−8,9), dönüşte −12,0 m. GRU'dan ise biraz kötü: genel +1,7 m, dönüşte +2,0 m.
  - Genel RMSE, Test-A: GRU 138,5 m, transformer 140,2 m, 7 modlu IMM 153,8 m, en iyi q'lu Kalman filtresi (EKF) 220,2 m, üst sınır 82,4 m. Öğrenilen ikisi en iyi q'lu filtreyle üst sınır arasındaki açığın %58–59'unu kapatıyor, IMM %48'ini (1. aşamada %48'e karşı %37).
  - **Hızlı dönüşte (Test-B)** iki ağ da IMM'den çok daha iyi (182–185 m; IMM 421,6 m, en iyi q'lu filtre 256,2 m). **Gürültü değişince (Test-C)** IMM'den yine daha iyiler. **T = 4 s'de (Test-D)** ikisi de IMM'in (190,2 m) ve en iyi q'lu filtrenin (262,8 m) gerisinde: transformer 394,1 m, GRU 732,8 m ve bazı izlerde ıraksıyor.
  - **Radara yakınlık:** Öğrenilen filtreler her uzaklık grubunda IMM'den iyi, radara en yakın grupta da (0,6–45,5 km: 90–91 m, IMM 97 m). İlk tasarımın sorunu (aşağıda, karar 26) ana koşuda görülmüyor.

## Ne yapıldı

### Veri v2_rb

- `configs/datasets_v2_rb.yaml`: v2'nin aynı izleri, aynı tohumlar (201–207; Test-E 42). Yalnızca radar değişti: menzil σ = 100 m, açı σ = 0,2°. Radar orijinde; açı doğudan saat yönünün tersine, −180° ile +180° arası. Açı hatası, radara dik yönde 20 km'de yaklaşık 70 m, 150 km'de 520 m.
- Setler: `train_60k`, `validation`, Test-A, B, C (iki σ birlikte yarıya: `test_c_half`; iki katına: `test_c_double`), D ve E. 8 dosya, 573,2 MB. 9 Aralık'ta, commit `51056f2`'den üretildi.
- Veri kontrolü: 8 sette 72 kontrolün hepsi geçti (`results/data/v2_rb/checks.json`).
  - Gerçek yörüngeler v2 ile bayt bayt aynı (Test-C'de v2'nin `test_c_sigma125` ve `test_c_sigma500` setleriyle).
  - Ölçüm hataları beklenen dağılımda. `train_60k`'da 9 milyon örnekte standart sapma beklenenin 0,9999 katı; menzil ile açı hataları arasında ve art arda adımlar arasında korelasyon yok.
  - Her set ikinci üretimde bayt bayt aynı.

### Klasik yöntemler (EKF)

- Güncelleme adımı, ölçüm modelini tahmin edilen durumda doğrusallaştırıyor (EKF). Açı farkı −180° ile +180° arasına sarmalanıyor. Yoksa 180° sınırında fark 360° sıçrar.
- Başlatma: İlk iki ölçüm doğu–kuzey konumuna çevriliyor. Konum kovaryansı dönüşümün Jacobian'ıyla hesaplanıyor; hız 1. aşamadaki gibi iki nokta farkından.
- Ayar araması (`results/runs/2026-12-09_tuning_v2_rb`; 204 ayar, Faz 4'ün ızgaraları, yalnızca doğrulama):
  - Kalman filtresi (EKF): en iyi σa yine 11,6 m/s²; doğrulamada 219,5 m.
  - 7 modlu IMM (EKF'li): dönüş hızları 1,5, 3,0 ve 4,5 °/s; doğrulamada 154,7 m. Üç ayar ızgaranın ucunda: CV modu gürültüsü (0,002), CT modu gürültüsü (0,5) ve düz uçuşta kalış süresi (160 s). Faz 2, 4 ve 6'da da uçta ayarlar vardı. Kural gereği ızgara genişletilmedi.
  - Önerinin sabit ayarlı üçü (düşük ve yüksek q'lu filtre, 2 CV modlu IMM) aynı ayarlarla.
- Üst sınır (`results/runs/2026-12-09_upper_bound_v2_rb`): Süreç gürültüsü doğrulamada seçildi, σa = 0. Doğrulamada 81 m; ortalama NEES 3,98 (tutarlı bir filtrede 4).

### Öğrenilen filtreler

- Tahmin ve güncelleme yapısı 1. aşamanınki; ölçüm fonksiyonu h(x) yapıda kalıyor. İnovasyon menzil ve açı cinsinden, açı farkı sarmalanıyor. Güncellemeden önce yerel bir çerçeveye çevriliyor: radar yönünde menzil farkı, ona dik yönde açı farkı × tahmini menzil.
- K₀: Bu çerçevede her eksen için oturmuş Kalman kazancı (CV modeli, σa 11,6), tahmini menzile göre her adımda yeniden hesaplanıyor. Eğitimden önce filtre bu sabit kazançlı filtre: doğrulamada 220,0 m, en iyi q'lu EKF kadar (219,5 m).
- Öznitelikler ve ΔK'nın radara yakında azalması karar 26'dan (aşağıda).
- Ağ ayarları Faz 4'ünkiler; yeni arama yok. Parametre: GRU 118.408, transformer 105.672 (1. aşamadan 128 ve 64 fazla: tahmini menzil ek bir öznitelik). 60.000 iz, üçer tohum (karar 24). Eğitim kuralı 1. aşamanınki.

### İlk eğitimler ıraksadı (karar 26)

- İlk tasarımda ölçüm farkı ve inovasyon σ_menzil ve σ_açı'ya bölünüyordu. GRU'nun üç tohumu da ıraksadı: biri 27. epokta, ikisi ilk epokta. Transformer'lar 6. epoktaydı; aynı tasarımı kullandıkları için durduruldu.
- Patlayan eğitim parçaları radarın 0,4–2,4 km yakınından geçiyordu. Orada açı farkı σ_açı'ya bölününce öznitelik 846'ya çıkıyordu (öteki izlerde en çok 30). K₀ da orada kararlılık sınırına yakın; ağın küçük bir düzeltmesi filtreyi patlatıyordu. K₀ tek başına bu izlerde ıraksamıyor (en kötü 187 m).
- Proje sahibinin onayıyla iki değişiklik (karar 26):
  1. Ölçüm öznitelikleri metreye çevriliyor ve 1. aşamadaki gibi 250 m'ye bölünüyor.
  2. ΔK radara yakında azalıyor: ΔK × r̂²/(r̂² + r₀²), r₀ = 5 km. r₀ önceden seçildi, ayar araması yapılmadı. Düzeltmenin 5 km'de yarısı, 20 km'de %94'ü kalıyor.
- İlk epokta denendi: Yalnızca 1 ile üç tohumun ikisi yine ıraksadı; 1 ve 2 ile üçü de geçti. Veri, klasik yöntemler, ayarları ve analiz planı değişmedi. Altı eğitim baştan başladı.

### Eğitimler

| Model | En iyi doğrulama | Saklanan epok / son epok | Ezberleme | Süre |
|---|---|---|---|---|
| GRU, tohum 1 | 138,7 m | 30 / 50 | 5,5 m | 329 dk |
| GRU, tohum 2 | 138,4 m | 29 / 49 | 4,8 m | 295 dk |
| GRU, tohum 3 | 138,0 m | 33 / 53 | 5,1 m | 318 dk |
| Transformer, tohum 1 | 139,9 m | 56 / 70 | 4,8 m | 2.016 dk |
| Transformer, tohum 2 | 139,1 m | 49 / 69 | 3,4 m | 2.008 dk |
| Transformer, tohum 3 | 140,4 m | 52 / 70 | 4,0 m | 2.029 dk |

- GRU'lar işlemcide (3 iş parçacığı) art arda, transformer'lar GPU'da aynı anda üç eğitim olarak koştu. Bir transformer epoğu 28–42 dk sürdü.
- Hiçbir eğitim ıraksamadı.

### Koşular

Hepsi temiz commit'lerden, analiz planının sırasıyla:

1. **Doğrulama** (`results/runs/2026-12-11_validation_v2_rb`, commit `ca0557b`): Ana koşunun yöntemleri ve K₀. Seçim yapmıyor.
2. **Ana koşu** (`results/runs/2026-12-11_final_v2_rb`, commit `b9664c2`, `--final`, bir kez): Test-A, B, C (yarım, iki kat), D ve E.
3. **Radara yakınlık** (`results/runs/2026-12-11_closest_approach_v2_rb`, commit `6c8e5f9`, `--final`): Ana koşunun Test-A iz tablosunu okuyor; testi yeniden koşmuyor.

## Ne çıktı

### Doğrulama

Genel RMSE: GRU 138,4 m (138,0–138,7), transformer 139,8 m (139,1–140,4), 7 modlu IMM 154,7 m, en iyi q'lu EKF 219,5 m, K₀ 220,0 m, üst sınır 81 m. Eğitim, sabit kazançlı başlangıç filtresinin hatasını %36–37 düşürdü.

### Ana koşu (test setleri, bir kez)

Genel ve dönüş RMSE'si (m); öğrenilen yöntemlerde üç tohumun ortalaması, köşeli parantezde tohum aralığı (genel). Test-E'de dönüş yerine "dönüşte" penceresi.

| Yöntem | Test-A | Test-B | Test-C yarım | Test-C iki kat | Test-D | Test-E |
|---|---|---|---|---|---|---|
| Kalman filtresi (EKF), düşük q | 1.225,7 / 1.520,2 | 1.376,6 / 1.637,0 | 1.249,1 / 1.550,1 | 1.221,5 / 1.517,8 | 1.116,4 / 1.372,1 | 604,1 / 818,5 |
| Kalman filtresi (EKF), yüksek q | 246,7 / 313,7 | 340,2 / 468,3 | 199,7 / 286,5 | 381,9 / 425,9 | 264,8 / 302,7 | 129,6 / 154,3 |
| Kalman filtresi (EKF), en iyi q | 220,2 / 244,4 | 256,2 / 317,8 | 137,3 / 177,6 | 401,7 / 413,2 | 262,8 / 270,4 | 136,5 / 143,6 |
| IMM, 2 CV modu | 219,1 / 283,4 | 290,2 / 401,2 | 174,8 / 253,3 | 371,8 / 408,5 | 238,5 / 285,2 | 110,6 / 147,4 |
| IMM, 7 mod (EKF'li) | 153,8 / 170,6 | 421,6 / 610,6 | 100,6 / 124,2 | 340,6 / 346,8 | 190,2 / 202,9 | 80,5 / 94,8 |
| GRU | 138,5 / 156,6 [138,4–138,7] | 181,9 / 234,0 [179,8–184,6] | 87,6 / 109,5 [86,7–88,3] | 304,0 / 309,4 [300,2–307,8] | 732,8 / 585,3 [504,2–887,0] | 78,1 / 102,8 [77,8–78,6] |
| Transformer | 140,2 / 158,6 [139,9–140,6] | 185,1 / 236,4 [183,9–185,9] | 89,7 / 111,4 [89,1–90,4] | 305,1 / 311,3 [301,9–307,7] | 394,1 / 390,3 [354,8–416,9] | 81,1 / 104,0 [80,7–81,9] |
| *Üst sınır (yarışmaz)* | 82,4 / 76,7 | 79,2 / 72,1 | 41,3 / 38,9 | 155,7 / 150,1 | 111,8 / 103,2 | 43,8 / 44,6 |

- Adım başına çalışma süresi (Test-A, kaba gösterge): EKF 35 µs, 7 modlu IMM 526 µs, GRU 359–364 µs, transformer 616–718 µs.

### Karşılaştırmalar

Faz 5'in kuralı: eşleştirilmiş bootstrap, üç tohumun hepsi aynı yönde olmalı. Fark ilk yöntemin RMSE'si eksi ikincininki; genel / dönüş (Test-E'de dönüşte).

| Karşılaştırma | Test-A | Test-B | Test-C yarım | Test-C iki kat | Test-D | Test-E |
|---|---|---|---|---|---|---|
| Transformer – IMM (7 mod) | daha iyi −13,7 / daha iyi −12,0 | daha iyi −236,5 / daha iyi −374,2 | daha iyi −10,9 / daha iyi −12,8 | daha iyi −35,5 / daha iyi −35,6 | daha kötü +203,9 / daha kötü +187,4 | ayırt edilemez +0,6 / daha kötü +9,2 |
| Transformer – GRU | daha kötü +1,7 / daha kötü +2,0 | ayırt edilemez +3,2 / ayırt edilemez +2,5 | ayırt edilemez +2,1 / ayırt edilemez +1,8 | ayırt edilemez +1,1 / ayırt edilemez +1,9 | daha iyi −338,7 / daha iyi −195,0 | daha kötü +3,1 / ayırt edilemez +1,2 |
| GRU – IMM (7 mod) | daha iyi −15,3 / daha iyi −14,0 | daha iyi −239,6 / daha iyi −376,6 | daha iyi −13,0 / daha iyi −14,7 | daha iyi −36,6 / daha iyi −37,4 | daha kötü +542,5 / daha kötü +382,3 | daha iyi −2,4 / daha kötü +8,0 |
| Transformer – KF, en iyi q | daha iyi −80,0 / daha iyi −85,8 | daha iyi −71,1 / daha iyi −81,3 | daha iyi −47,6 / daha iyi −66,2 | daha iyi −96,5 / daha iyi −102,0 | daha kötü +131,3 / daha kötü +119,9 | daha iyi −55,4 / daha iyi −39,5 |
| GRU – KF, en iyi q | daha iyi −81,7 / daha iyi −87,8 | daha iyi −74,3 / daha iyi −83,8 | daha iyi −49,7 / daha iyi −68,1 | daha iyi −97,6 / daha iyi −103,8 | daha kötü +470,0 / daha kötü +314,8 | daha iyi −58,4 / daha iyi −40,7 |

- **Test-B:** IMM'in dönüş modları en çok 4,5 °/s. 5–8 °/s'lik dönüşlerde IMM, 1. aşamadakinden de kötü (421,6 m; 1. aşamada 355,8 m). İki ağ eğitimde görmedikleri bu dönüşlerde en iyi yarışan yöntemler.
- **Test-D (T = 4 s):** 500 izin kaçında iz RMSE'si 1 km'yi aşıyor: GRU 67, 71 ve 9 (tohuma göre; en kötü iz 13 km), transformer 0, 11 ve 2. İz ortancası GRU 356–445 m, transformer 292–319 m, IMM 172 m. 1. aşamada transformer'ın hiçbir izi 1 km'yi aşmıyordu, GRU'nunkiler 26–64 izde aşıyordu (en kötü iz 10³² m). Bu aşamada ağlar, eğitimde görmedikleri T'de 1. aşamadakinden daha kırılgan.
- **Test-E:** Bu senaryonun dönüşü radara 37–41 km uzakta; bu yüzden bütün yöntemlerin hatası Test-A'dakinden küçük. Transformer genelde IMM'den ayırt edilemez, dönüşte daha kötü (+9,2 m), dönüşten sonra daha iyi (−9,6 m).

### 1. aşamayla yan yana

Aynı izler, yalnızca radar farklı. Genel RMSE (m) ve oran (2. aşama / 1. aşama). Analiz planına göre betimleyici: aşamalar arasında bootstrap kuralı uygulanmaz.

| Yöntem | Test-A | Test-B | Test-C yarım | Test-C iki kat | Test-D | Test-E |
|---|---|---|---|---|---|---|
| KF, en iyi q | 233,1 → 220,2 (0,94) | 276,0 → 256,2 (0,93) | 140,6 → 137,3 (0,98) | 441,0 → 401,7 (0,91) | 284,3 → 262,8 (0,92) | 221,2 → 136,5 (0,62) |
| IMM, 7 mod | 181,2 → 153,8 (0,85) | 355,8 → 421,6 (1,18) | 112,7 → 100,6 (0,89) | 401,8 → 340,6 (0,85) | 224,6 → 190,2 (0,85) | 163,7 → 80,5 (0,49) |
| GRU | 165,5 → 138,5 (0,84) | 368,7 → 181,9 (0,49) | 103,0 → 87,6 (0,85) | 350,7 → 304,0 (0,87) | ıraksıyor → 732,8 | 144,7 → 78,1 (0,54) |
| Transformer | 166,1 → 140,2 (0,84) | 265,9 → 185,1 (0,70) | 103,6 → 89,7 (0,87) | 351,0 → 305,1 (0,87) | 291,9 → 394,1 (1,35) | 146,5 → 81,1 (0,55) |
| Üst sınır | 92,7 → 82,4 (0,89) | 90,6 → 79,2 (0,87) | 46,5 → 41,3 (0,89) | 178,8 → 155,7 (0,87) | 127,1 → 111,8 (0,88) | 76,5 → 43,8 (0,57) |

- Hataların çoğu 2. aşamada küçük. Konum radarının hatası eksen başına 250 m. Bu radarın radar yönündeki hatası her uzaklıkta 100 m; dik yöndeki hatası 72 km'ye kadar 250 m'den küçük, 150 km'de 520 m.
- Yöntemlerin sırası Test-A, C ve E'de değişmiyor: öğrenilen ikisi IMM'den iyi, IMM en iyi q'lu filtreden iyi. Değişenler:
  - Test-A'da transformer artık GRU'dan biraz kötü (+1,7 m); 1. aşamada ayırt edilemiyordu.
  - Test-B'de GRU, 1. aşamada IMM'in gerisindeydi (368,7 m); 2. aşamada en iyi yarışan yöntemlerden biri ve transformer'dan ayırt edilemiyor.
  - Test-D'de transformer, 1. aşamada en iyi q'lu filtreyle genelde ayırt edilemiyordu; 2. aşamada ondan da kötü.
- Tam tablo (bütün yöntemler, dönüş RMSE'si de) `results/runs/2026-12-11_final_v2_rb/tables/` ve `results/runs/2026-12-09_final_v2/tables/` CSV'lerinden üretildi.

### Radara yakınlık

`results/runs/2026-12-11_closest_approach_v2_rb`. Test-A, izin radara en yakın geçişine göre eşit sayılı 4 grup (her birinde 250 iz), genel RMSE (m):

| En yakın geçiş (km) | KF, en iyi q | IMM, 2 CV | IMM, 7 mod | GRU | Transformer | Üst sınır |
|---|---|---|---|---|---|---|
| 0,6–45,5 | 131 | 126 | 97 | 90 | 91 | 46 |
| 45,5–74,6 | 184 | 179 | 131 | 119 | 120 | 68 |
| 74,6–105,2 | 234 | 229 | 162 | 145 | 148 | 89 |
| 105,2–150,1 | 296 | 302 | 205 | 182 | 185 | 112 |

- Hata uzaklıkla büyüyor, çünkü açı hatasının metre karşılığı uzaklıkla büyüyor.
- Öğrenilen filtrelerin IMM'e göre fazla hatası uzaklıkla azalıyor: korelasyon GRU −0,38, transformer −0,37. Yani ağların üstünlüğü uzakta daha büyük; radara yakın grupta da IMM'den iyiler.
- Planın "bilinen risk" maddesi (radara yakın geçişte doğrusallaştırmanın bozulması) ilk eğitimlerde gerçekleşti, karar 26'dan sonra ana koşuda görülmüyor. En yakın grup 0,6–45,5 km'yi kapsıyor; 5 km'den yakın geçen birkaç iz bu grubun içinde ayrıca raporlanmadı (plan bunu istemiyor).

## Bitti ölçütlerinin kontrolü

| Ölçüt (PLAN.md, Faz 7) | Sonuç |
|---|---|
| Açı farkı sarmalanır; birim testi | Geçti. `tests/test_range_bearing.py`: her açının −π ile π arasına indirgenmesi, 180° sınırında küçük fark, EKF'nin 180° sınırında sıçramaması. |
| Veri: v2 ile aynı yörüngeler; ölçüm hataları beklenen dağılımda | Geçti. 8 sette 72 kontrolün hepsi geçti; yörüngeler bayt bayt aynı. |
| Klasik yöntemler EKF; en iyi q ve 7 modlu IMM doğrulamada yeniden arandı; önerinin üçü aynı ayarlarla; üst sınır aynı ölçümle | Geçti. `2026-12-09_tuning_v2_rb`, `2026-12-09_upper_bound_v2_rb`. |
| Başlatma: ilk iki ölçüm konuma çevrilir, kovaryans Jacobian'la | Geçti. Birim testleri: çevrilen konum ve kovaryansı, menzil ve açıdan iki nokta başlatma. |
| Öğrenilen filtreler: h(x) yapıda, yerel çerçeve, K₀ menzile göre; öznitelikler (karar 26) | Geçti. `learned/range_bearing.py`. |
| Birim testleri: açı sarmalama, eğitimden önce sabit kazançlı filtreye eşitlik, gradyan akışı, yığın ile tek tek aynı sonuç, radar etrafında döndürülen iz | Geçti. `tests/test_learned_range_bearing.py`; ayrıca düzeltmenin radara yakında azalması. |
| Öğrenilen filtreler yeniden eğitildi; 60.000 iz, üçer tohum | Geçti. Altı eğitim, hiçbiri ıraksamadı. |
| Değerlendirme `configs/evaluation_rb.yaml`; test setleri bir kez; tablo düzeni Faz 5'inki; 1. aşamayla yan yana | Geçti. Ana koşu bir kez, temiz commit'ten. Yöntemler, gruplar, kural karşılaştırmaları ve şekil ayarları Faz 5'in ana koşusuyla aynı (test: `test_the_range_bearing_main_run_is_the_phase_5_run_with_the_new_radar`). Yan yana tablo bu notta. |
| Bilinen risk: radara en yakın geçişe göre hata ayrıca raporlanır | Geçti. Yukarıda. |
| Testler | 554 testin hepsi geçiyor. |

## Kontrolde bulunanlar ve yapılan düzeltmeler

1. **İlk eğitimler ıraksadı:** İlk tasarımın öznitelikleri radarın dibinde çok büyüyordu. Karar 26 ile düzeltildi; ayrıntılar yukarıda. Iraksayan eğitimlerin kayıtları depoya girmedi; sebebi bu notta ve karar 26'da.
2. **Yan yana tabloda GRU'nun 1. aşama Test-D değeri:** Ortalama 10³⁰ m mertebesinde, oran anlamsız. Tabloda "ıraksıyor" yazıyor.
3. **Bir commit mesajında iki sayı:** Ana koşunun commit mesajında IMM 153,9 m ve üst sınır 82,3 m yazılmıştı (doğrusu 153,8 ve 82,4). Commit push edilmeden düzeltildi. Kayıtlar etkilenmedi.

## Sonraki fazlar için notlar

- **Karar 25:** Faz 6'ya ek. adsb.lol'dan ek eğitim günleri ve yeni bir gerçek test günü. İndirilecek dosyalar ve boyutları önce proje sahibinin onayına sunulur.
- **Rapor (Faz 8):**
  - 2. aşamada RQ1'in cevabı aynı: Transformer IMM'i geçiyor, GRU'yu geçmiyor (bu kez GRU biraz daha iyi).
  - RQ2: Hızlı dönüşte iki ağ da IMM'den çok iyi; T = 4 s'de ikisi de 1. aşamadakinden kırılgan. Transformer yine GRU'dan sağlam.
  - Karar 26 bir tasarım dersi olarak yazılır: Doğrusal olmayan ölçümde ağın girdileri ve düzeltmesi radarın dibinde sınırlanmazsa eğitim patlıyor.
  - IMM'in üç ayarı yine ızgara ucunda; bu bir sınırlama olarak yazılır.
