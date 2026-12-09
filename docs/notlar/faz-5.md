# Faz 5 notu: Ana deneyler

- **Tarih:** 6–9 Aralık 2026
- **Plandaki yeri:** `PLAN.md`, "Faz 5 — Ana deneyler"; analiz planı `docs/analiz_plani.md`
- **Git etiketi:** `faz-5`
- **Sonuç:** Bitti ölçütü sağlandı. Bütün tablolar ve şekiller altı koşunun kayıtlarında. Tek komutla (`scripts/run_phase5.py --final`) yeniden üretiliyorlar; üç üretimin sayıları birebir aynı.
  - **RQ1:** Transformer, Test-A'da 7 modlu IMM'den daha iyi (birincil soru). Genel RMSE 166,1 m'ye karşı 181,2 m, fark −15,1 m (%−8,4). Dönüşte 190,7 m'ye karşı 207,1 m, fark −16,5 m (%−7,9). Üç tohumun hepsinde %95 aralığı sıfırın altında. GRU'dan ayırt edilemiyor: genelde +0,6 m, dönüşte −0,4 m.
  - **RQ2:** Hızlı dönüşte (Test-B) transformer en iyi yarışan yöntem. IMM'den 89,9 m, GRU'dan 102,8 m daha iyi. Gürültü değişince (Test-C) avantajını koruyor. Ölçüm aralığı 4 s olunca (Test-D) ise IMM'in gerisine düşüyor ama kararlı kalıyor. Bu ayarda GRU 500 izin 26–64'ünde ıraksıyor.
  - **RQ3:** İki öğrenilen yöntem de IMM'i genel RMSE'de 3.000 izle, dönüşte 10.000 izle geçiyor. Hata 60.000 izde de düşmeye devam ediyor.
  - **Ablasyon:** K₀'sız eğitilen transformer (K = ΔK), K₀ + ΔK ile ayırt edilemiyor; K₀ eğitimin başlangıcını değiştiriyor, sonucu değil.

## Ne yapıldı

### Analiz planı (6 Aralık)

- `docs/analiz_plani.md`, test setleri koşulmadan önce yazıldı ve commit'lendi (`45240bf`). İçinde: karşılaştırma kuralı, birincil soru, üst sınırın neleri bildiği, karar 19'un seçim kuralı ve "belirgin düşüş" tanımı, hata analizi etiketleri ve koşu sırası.
- **Karşılaştırma kuralı:** X ile Y aynı izlerde, eşleştirilmiş bootstrap'la karşılaştırılır (2.000 örneklem, tohum 642). "X daha iyi" demek için üç tohumda da farkın %95 aralığının sıfırın altında olması gerekir. "Daha kötü" için üçünde de sıfırın üstünde olması gerekir. Öteki durumlar "ayırt edilemez" sayılır. İki öğrenilen yöntemin tohumları numarasıyla eşlenir.
- Plandan sonuç görüldükten sonra hiçbir şey değişmedi. Test sonuçlarından sonra yalnızca bir şekil düzeltildi (aşağıda, 1. madde).

### Üst sınır referansı (karar 20)

- `filters/scheduled.py`: Her izin gerçek manevra çizelgesini bilen bir Kalman filtresi. Dönüşlerin başlama ve bitme anlarını, hızlarını ve setin gerçek ölçüm gürültüsünü biliyor. Dönüş iki ölçüm arasında başlıyor ya da bitiyorsa tahmin adımı aralığı parçalara bölüyor ve her parçayı kesin formülle ilerletiyor. Hız ve başlangıç konumunu bilmiyor; öteki yöntemler gibi ilk iki ölçümden başlıyor.
- Süreç gürültüsü doğrulamada 7 değerlik bir ızgarada arandı (`results/runs/2026-12-06_upper_bound_v2`). En iyisi 0: Doğrulamada genel RMSE 91,6 m. Bir test, ana koşunun bu değeri kullandığını denetliyor.
- **Açığın kapanan payı:** (RMSE_KF − RMSE_yöntem) / (RMSE_KF − RMSE_üst sınır). RMSE_KF, en iyi q'lu Kalman filtresinin RMSE'si. %0, Kalman filtresinden iyi olmamak; %100, üst sınıra ulaşmak demek.

### 27 eğitim

| Eğitim | Sayı | Ayar dosyası | Süre (bir eğitim) |
|---|---|---|---|
| RQ3: GRU ve transformer, 1.000, 3.000 ve 10.000 iz | 18 | `train_{gru,transformer}_v2_{1k,3k,10k}.yaml` | GRU 4–38 dk, transformer 18–206 dk |
| Karar 19: GRU ve transformer, 60.000 iz | 6 | `train_{gru,transformer}_v2_60k.yaml` | GRU 185–244 dk, transformer 22,2–26,2 saat |
| Ablasyon: transformer K = ΔK, 30.000 iz | 3 | `train_transformer_v2_direct.yaml` | 10,4–13,7 saat |

- Ağ, eğitim kuralı ve tohumlar (1, 2, 3) her boyutta aynı. 30.000 izlik modeller Faz 4'ün modelleri.
- 60.000 izlik set (`train_60k`, v2) Faz 1'in kontrollerinden geçti. İlk 30.000 izinin `train_30k` ile bayt bayt aynı olduğu da denetlendi (`491e68a`).
- GRU'lar işlemcide, transformer'lar GPU'da eğitildi. GPU'da aynı anda en çok üç eğitim koştu (aşağıda, 5. madde).
- **Kayıplar:** Eğitimlerin sonuçları bunlardan etkilenmedi; yalnızca süre kaybedildi.
  - **GPU belleği taştı (6 Aralık 18:20 – 7 Aralık 07:00):** GPU'da dört transformer eğitimi koşarken ablasyonun 3. tohumu ikinci aşamaya, yani tam izlerle eğitime geçti. Daha çok bellek istedi ve 6 GB'lık GPU belleği taştı. Dört eğitim de verisini sistem belleğinden çekmeye başladı ve yaklaşık 13 saat neredeyse ilerlemedi. Gece 23:35'teki kontrolde epokların ilerlemediğini fark etmedim. Sabah ablasyonun 3. tohumu durduruldu (yaklaşık 2 saatlik gerçek ilerlemesi vardı); öteki üçü hemen normal hıza döndü. Bu üç eğitim de aşağıdaki yeniden başlatmada kayboldu. Bu yüzden kayıtlı eğitim sürelerinin hiçbiri taşmadan etkilenmedi.
  - **Bilgisayar yeniden başlatıldı (7 Aralık ~11:09):** Kapanış normal yapılmıştı; zorunlu güncelleme yoktu. Eğitimler ara kayıt tutmadığı için çalışan üç eğitim kayboldu: transformer 60k tohum 1 (~59. epok) ve tohum 2 (~58. epok), ablasyon tohum 2 (~29. epok). Toplam yaklaşık 43 saatlik eğitim. 11:14'te üç kanal hâlinde baştan başlatıldı. Her kanalda önce bir transformer 60k, sonra bir ablasyon koştu. Tohumlar sabit olduğu için sonuç değişmez.
  - **Bilgisayar uyudu (7 Aralık 17:57–18:44):** Üç transformer 60k eğitiminin birer epoğu bu 47 dakikayı da içeriyor. Kayıtlı eğitim süreleri bu kadar şişik.
- **Ezberleme ve K₀'sız modeller:** Ezberleme ölçüsü, eğitimden önceki filtreyi taban alıyor (`docs/olcutler.md`). K₀'lı modellerde bu taban K₀'lı Kalman filtresi. K₀'sız modelde ise eğitimden önce K = 0: Filtre ölçümleri hiç kullanmıyor, hatası 52 km. Eğitim ve doğrulama setleri arasındaki fark o zaman rastgele (−234 m). Bu yüzden bu modellerin eğitim kaydındaki ezberleme değeri (237–239 m) anlamsız ve hiçbir tabloya girmiyor. Eğitimden sonraki farklar karşılaştırılabilir: K₀'sız 4,2 m, K₀'lı 3,8 m (tohum 2).

### Karar 19 ve karar 22

- Doğrulama koşusu (`results/runs/2026-12-09_select_size_v2`), test setlerinden önce. Üç tohumun ortalama genel RMSE'si:

| Yöntem | 30.000 iz | 60.000 iz | Seçim | Düşüş | Belirgin mi? |
|---|---|---|---|---|---|
| GRU | 167,56 m (yayılım 0,48) | 165,53 m (0,26) | 60.000 | 2,03 m (%1,21) | Evet |
| Transformer | 169,06 m (1,49) | 166,41 m (0,37) | 60.000 | 2,64 m (%1,56) | Evet |

- "Belirgin" demek, düşüşün hem %1'den büyük olması hem de iki boyuttaki tohum yayılımlarının büyüğünü aşması demek. Bu durumda kural gereği daha büyük bir set eğitilmeden önce proje sahibine soruldu.
- **Karar 22 (9 Aralık sabahı, proje sahibi):** 60.000 izde kalınıyor. Sebep: süre. Soru test setlerinden önce cevaplandı; test setleri cevap gelene kadar bekletildi. Raporda sınırlama olarak yazılır: Veri arttıkça hata hâlâ düşüyor.

### Koşular

Koşu sırası analiz planındaki gibi. Her koşunun bir ayar dosyası var. `scripts/run_phase5.py --final` altısını sırayla koşuyor (bu bilgisayarda 10–12 dakika):

| Adım | Koşu | Ayar | Setler |
|---|---|---|---|
| 1 | `2026-12-09_select_size_v2` | `configs/select_size_v2.yaml` | Doğrulama |
| 2 | `2026-12-09_final_v2` | `configs/final_v2.yaml` | Test-A, B, C125, C500, D, E |
| 3 | `2026-12-09_rq3_v2` | `configs/rq3_v2.yaml` | Doğrulama, Test-A |
| 4 | `2026-12-09_ablation_v2` | `configs/ablation_v2.yaml` | Doğrulama, Test-A, Test-E |
| 5 | `2026-12-09_v2_60k_turn_start_sweep` | `configs/sweep_v2_60k.yaml` | Test-E senaryosu, dönüş kaydırılarak |
| 6 | `2026-12-09_error_analysis_v2` | `configs/error_analysis_v2.yaml` | Test-A (ana koşunun kaydından) |

- Ana koşuda 12 yöntem var: düşük, yüksek ve en iyi q'lu Kalman filtresi; önerideki 2 CV modlu IMM; 7 modlu IMM; üst sınır; GRU ve transformer, 60.000 iz, üçer tohum. Şekillerde tohumlar tek çizgi: ortalama ve en küçük–en büyük bandı. Düşük q'lu Kalman filtresi rastgele setlerin şekillerinde çizilmiyor; tablolarda ve Test-E'nin şeklinde var.
- Ayar testleri (`tests/test_experiment_configs.py`) her koşunun yöntemlerini kaynağıyla karşılaştırıyor. Klasik yöntemler `baselines_v2.yaml` ile aynı. Öğrenilen modeller karar 19'un seçtiği boyutta. Üst sınırın q'su aramanın en iyisi. Hata analizinin eşikleri analiz planındaki değerler.

### Kod

- `filters/scheduled.py`: Üst sınır (bilinen manevralar).
- `experiments/evaluate.py`: Hüküm (verdict) kuralı; açığın kapanan payı; dönüş hızına göre dönüş RMSE'si (1 °/s'lik kutular).
- `experiments/views.py`: Şekillerin neyi gösterdiği: tohum grupları tek çizgi, gizlenen yöntemler, dönüş hızı ve koşul şekilleri.
- `experiments/data_need.py`: RQ3 raporu: boyut başına RMSE, ezberleme, eğitim süresi ve IMM'e karşı hüküm; cevap; iki şekil.
- `experiments/error_analysis.py` ve `scripts/analyze_errors.py`: En kötü izler, etiketler, örtüşme. Ana koşunun iz başına RMSE tablosunu okuyor; yöntemleri o izlerde yeniden koşturup sonucun aynı olduğunu denetliyor.
- `scripts/run_phase5.py`: Altı koşu, tek komut.
- 477 test geçiyor (Faz 4 sonunda 428).

## Ne çıktı

### RQ1: Test-A (birincil) ve Test-E

**Test-A** (1.000 iz; RMSE, metre; öğrenilen yöntemlerde üç tohumun ortalaması ve en küçük–en büyük):

| Yöntem | Genel | Düz | Dönüş | Dönüş sonrası | Açığın kapanan payı (genel / dönüş) | µs/adım | Parametre |
|---|---|---|---|---|---|---|---|
| KF, düşük q | 1.363 | 578 | 1.719 | 1.689 | %−805 / %−873 | 35 | — |
| KF, yüksek q | 259 | 189 | 330 | 242 | %−18 / %−44 | 28 | — |
| KF, en iyi q | 233 | 216 | 256 | 225 | %0 / %0 | 33 | — |
| IMM, 2 CV (öneri) | 231 | 155 | 298 | 228 | %1 / %−25 | 189 | — |
| IMM, CV + CT (7 mod) | 181 | 142 | 207 | 199 | %37 / %29 | 574 | — |
| GRU (60k) | 165,5 [165,4–165,7] | 128,3 | 191,1 | 180,6 | %48 / %39 | 330–346 | 118.280 |
| Transformer (60k) | 166,1 [166,0–166,3] | 130,2 | 190,7 | 181,2 | %48 / %39 | 790–860 | 105.608 |
| Üst sınır (yarışmaz) | 93 | 97 | 89 | 91 | %100 | 33 | — |

| Karşılaştırma (Test-A) | Genel | Dönüş |
|---|---|---|
| Transformer – IMM (7 mod) | Daha iyi: −15,1 m (%−8,4) | Daha iyi: −16,5 m (%−7,9) |
| Transformer – GRU | Ayırt edilemez: +0,6 m | Ayırt edilemez: −0,4 m |
| GRU – IMM (7 mod) | Daha iyi: −15,7 m (%−8,7) | Daha iyi: −16,0 m (%−7,7) |
| Transformer – KF, en iyi q | Daha iyi: −67,0 m (%−28,8) | Daha iyi: −65,7 m (%−25,6) |
| GRU – KF, en iyi q | Daha iyi: −67,6 m (%−29,0) | Daha iyi: −65,3 m (%−25,5) |

- Transformer düz uçuşta GRU'dan 1,9 m geride ("daha kötü"); dönüşte ve dönüş sonrasında ayırt edilemiyor. Genel RMSE'deki küçük fark düz uçuştan geliyor.
- Öğrenilen iki yöntem de Kalman filtresiyle üst sınır arasındaki açığın yaklaşık yarısını kapatıyor; IMM üçte birini.
- Çalışma süresi işlemcide ve kaba bir gösterge; koşudan koşuya değişiyor. Test-A'da üç üretimde (aşağıda, 3. madde) Kalman filtresi 23–33, IMM (7 mod) 464–574, GRU 174–346, transformer 381–860 µs/adım ölçüldü. Tablodaki kayıtlı üretim en yavaşı; bilgisayar prizdeydi, sebebi bilinmiyor. Oranlar daha kararlı: Transformer Kalman filtresinin 16–26, IMM (7 mod) 17–20 katı.

**Test-E** (ön simülasyonun senaryosu, 300 koşu; ikincil kanıt, çünkü geliştirme sırasında da kullanıldı):

| Yöntem | Genel | Dönüş öncesi | Dönüşte | Dönüş sonrası | Tepe hata (m) | Tepenin zamanı (dönüş başından) | Toparlanma |
|---|---|---|---|---|---|---|---|
| KF, düşük q | 932,5 | 112 | 1.226 | 1.009 | 1.777 | 60 s | 64 s |
| KF, en iyi q | 221 | 218 | 232 | 216 | 250 | 52 s | 2 s |
| IMM, CV + CT (7 mod) | 164 | 122 | 203 | 159 | 302 | 14 s | 2 s |
| GRU (60k) | 144,7 [144,1–145,4] | 120,5 | 179,6 | 132,8 | 276 [274–277] | 14 s | 2 s |
| Transformer (60k) | 146,5 [146,2–146,8] | 121,5 | 181,0 | 135,7 | 278 [276–281] | 14 s | 2 s |
| Üst sınır | 76,5 | 107 | 78 | 45 | 122 | Dönüşten önce | 2 s |

- Transformer IMM'den daha iyi (genel −17,2 m, %−10,5); GRU'dan ayırt edilemiyor (+1,9 m).
- Düşük q'lu Kalman filtresi önerideki Tablo 1'i tekrar ediyor: 112 / 1.226 / 1.009 m (öneride 111 / 1.226 / 1.009), tepe 1.777 m dönüşün 60. saniyesinde. Farklar Faz 2 notundakiyle aynı. Dönüş öncesindeki 1 m'lik fark başlatmadan: burada filtre ilk iki ölçümden, ön simülasyonda gerçek durumdan başlıyor. Toparlanma 64 s (öneride 78 s), çünkü eşik farklı: burada bütün yöntemler için ortak eşik 326,7 m (en iyi q'lu filtrenin dönüş öncesi RMSE'sinin 1,5 katı); öneride her filtrenin kendi düz uçuş RMSE'sinin 1,5 katı.

### RQ2: genelleme

Kural: Bütün filtreler gerçek T'yi biliyor. q, R (250 m) ve ağ ağırlıkları eğitimdeki gibi kaldı; K₀ aynı q ile yeni T için yeniden hesaplandı. Üst sınır gerçek σ'yı biliyor.

| Set | KF, en iyi q | IMM (7 mod) | GRU | Transformer | Üst sınır | Transformer – IMM | Transformer – GRU |
|---|---|---|---|---|---|---|---|
| Test-A (referans) | 233,1 / 256,4 | 181,2 / 207,1 | 165,5 / 191,1 | 166,1 / 190,7 | 92,7 / 88,7 | Daha iyi / daha iyi | Ayırt edilemez / ayırt edilemez |
| Test-B (5–8 °/s) | 276,0 / 345,2 | 355,8 / 511,6 | 368,7 [316,2–444,7] / 514,4 | 265,9 [263,9–267,0] / 368,0 | 90,6 / 83,7 | Daha iyi (−89,9 m) / daha iyi (−143,6 m) | Daha iyi / daha iyi |
| Test-C, σ = 125 m | 140,6 / 180,0 | 112,7 / 142,4 | 103,0 / 130,8 | 103,6 / 130,6 | 46,5 / 44,8 | Daha iyi (−9,1 m) / daha iyi (−11,8 m) | Ayırt edilemez / ayırt edilemez |
| Test-C, σ = 500 m | 441,0 / 452,0 | 401,8 / 408,5 | 350,7 / 360,3 | 351,0 / 361,1 | 178,8 / 175,5 | Daha iyi (−50,8 m) / daha iyi (−47,5 m) | Ayırt edilemez / ayırt edilemez |
| Test-D, T = 4 s | 284,3 / 296,2 | 224,6 / 250,7 | Iraksıyor | 291,9 [284,2–301,1] / 310,2 | 127,1 / 123,0 | Daha kötü (+67,4 m) / daha kötü (+59,5 m) | Daha iyi / daha iyi |

(Hücrelerde genel / dönüş RMSE'si, metre.)

- **Test-B, hızlı dönüş:** Eğitimde görülmeyen 5–8 °/s dönüşlerde IMM ve GRU, en iyi q'lu Kalman filtresinin de gerisine düşüyor. Transformer genelde Kalman filtresinden daha iyi (−10,1 m), dönüşte daha kötü (+22,8 m). Dönüş hızına göre dönüş RMSE'si (Test-B, 5–6 / 6–7 / 7–8 °/s): Kalman filtresi 330 / 352 / 356 m, IMM 354 / 519 / 658 m, GRU 290 / 486 / 732 m, transformer 257 / 369 / 476 m. Transformer hız arttıkça en yavaş bozulan öğrenilen yöntem. GRU'nun tohumları arasında fark büyük (316–445 m genel); 1. tohum 2 izde, 3. tohum 16 izde 1 km'nin üstüne çıkıyor. Eğitimde görülen 1–5 °/s'de (Test-A) öğrenilen yöntemlerin dönüş RMSE'si 184–196 m, IMM'inki 198–219 m.
- **Test-C, gürültü:** σ = 125 ve 500 m'de sıralama Test-A'daki gibi. σ = 500 m'de öğrenilen yöntemlerin IMM'e üstünlüğü büyüyor (%−12,7).
- **Test-D, T = 4 s:** Transformer kararlı ama IMM'in gerisinde ve en iyi q'lu Kalman filtresiyle genelde ayırt edilemiyor (+7,7 m). GRU ıraksıyor: 500 izin 26, 64 ve 42'sinde (tohuma göre) iz RMSE'si 1 km'yi aşıyor, en kötü izde 10³² m'ye çıkıyor. İz ortancası 369–454 m (transformer 278–288 m). Bunun kod hatası olmadığını iki şey gösteriyor: Öğrenilen filtrenin başka bir T'de koşması ve K₀'ın yeniden hesaplanması testlerle denetleniyor; transformer aynı filtre kodunu kullanıyor ve ıraksamıyor.
- **Okuma kuralı (analiz planı):** Transformer Test-A'da IMM'den "daha iyi", Test-D'de "daha kötü": Genelleme ölçüm aralığı değişince kırılıyor. Test-B ve Test-C'de kırılmıyor. GRU Test-D'de kırılıyor; Test-B'de IMM'le "ayırt edilemez".

### RQ3: veri ihtiyacı

Test-A, üç tohumun ortalaması (en küçük–en büyük); ezberleme ve süre eğitim kayıtlarından (`results/runs/2026-12-09_rq3_v2`):

| İz | GRU genel | GRU dönüş | Transformer genel | Transformer dönüş | Ezberleme GRU / transformer (m) | IMM'e karşı (genel / dönüş), GRU; transformer |
|---|---|---|---|---|---|---|
| 1.000 | 184,6 | 214,9 | 187,4 | 214,9 | 11,6 / 10,6 | Kötü / kötü; kötü / kötü |
| 3.000 | 177,8 | 207,0 | 179,6 | 209,5 | 9,1 / 10,0 | İyi / ayırt edilemez; iyi / kötü |
| 10.000 | 173,4 | 200,9 | 173,3 | 201,4 | 7,0 / 6,7 | İyi / iyi; iyi / iyi |
| 30.000 | 167,5 | 193,8 | 169,1 | 195,2 | 6,4 / 5,0 | İyi / iyi; iyi / iyi |
| 60.000 | 165,5 | 191,1 | 166,1 | 190,7 | 4,6 / 4,1 | İyi / iyi; iyi / iyi |

- **Cevap:** Üç tohumun da IMM'i Test-A'da genel RMSE'de geçtiği en küçük boyut iki yöntem için de 3.000 iz. Dönüş RMSE'sinde 10.000 iz.
- Hata 60.000 izde de düşüyor (30.000'den 60.000'e GRU −2,0 m, transformer −3,0 m). Ezberleme veri arttıkça azalıyor.
- Genel RMSE'de GRU 1.000, 3.000, 30.000 ve 60.000 izde, transformer 10.000 izde biraz önde; farklar 3 m'den küçük.
- Eğitim süreleri (bir eğitim, dakika, en küçük–en büyük): GRU 1.000 izde 4, 3.000'de 11–13, 10.000'de 33–38, 30.000'de 139–144, 60.000'de 185–244. Transformer 18–19, 51–62, 167–206, 611–682 ve 1.329–1.569. Transformer'ların 60.000 izlik süreleri 7 Aralık'taki uykuyu da içeriyor.

### Ablasyon: K₀ + ΔK ile K = ΔK

Transformer, 30.000 iz, üç tohum; ağ, veri ve eğitim aynı, yalnızca K₀ yok (`results/runs/2026-12-09_ablation_v2`):

| Set | K₀ + ΔK | ΔK tek başına | Hüküm (genel) |
|---|---|---|---|
| Doğrulama | 169,1 [168,2–169,7] | 168,9 [168,6–169,2] | Ayırt edilemez (−0,1 m) |
| Test-A | 169,1 [168,6–169,4] | 169,0 [168,7–169,2] | Ayırt edilemez (−0,1 m) |
| Test-E | 148,4 [147,6–149,0] | 149,0 [148,8–149,1] | Ayırt edilemez (+0,6 m) |

- Dört evrenin hepsinde, üç sette de "ayırt edilemez".
- Eğitim kayıtları: K₀'lı eğitim, en iyi q'lu Kalman filtresinin hatasından başlıyor (doğrulamada 232,3 m). K₀'sız eğitim 52.223 m'den başlıyor, çünkü başta K = 0 ve filtre ölçümleri kullanmıyor. En iyi epok K₀'lıda 43–59 (63–75 epokta durdu), K₀'sızda 57–75 (67–86 epokta). Süreler 10,2–11,4 saate karşı 10,4–13,7 saat; ama iki grup GPU'yu farklı sayıda eğitimle paylaştı, süre karşılaştırması kaba.
- **Yorum:** Bu veride K₀, eğitimin makul bir filtreden başlamasını sağlıyor ama sonucu değiştirmiyor. Karar 2'nin gerekçesi olan "kararlı eğitim" burada gerekmedi; K₀'sız eğitim de ıraksamadı.

### Pencere uzunluğu L

Yeni eğitim yapılmadı. Faz 4'teki arama (`results/runs/2026-12-04_search_transformer_v2_30k`; d = 64, 2 katman, tek tohum, doğrulama): L = 8: 172,3 m; L = 16: 171,4 m; L = 32: 169,3 m. Aynı ayarın üç tohumu arasındaki fark 1,5 m (168,2–169,7). L = 8 ile 32 arasındaki 3,0 m bu farktan büyük; 16 ile 32 arasındaki 2,1 m de. Pencere uzadıkça hata düşüyor, ama her ayar tek tohum. Faz 4'ün dikkat analizi, transformer'ın dönüşte en yeni adımlara daha çok baktığını gösteriyor.

### Dönüş zamanı taraması (60.000 izlik modeller)

Test-E'nin dönüşü 40–140 s'ye kaydırıldı (`results/runs/2026-12-09_v2_60k_turn_start_sweep`). Dönüş RMSE'sinin yayılımı (en kötü bölü en iyi, eksi 1):

- GRU: %3,3, %3,6, %2,7. %5 ölçütü (4 Aralık'ta yazıldı) geçti.
- Transformer: %3,0, %3,6, %3,1 (ölçütsüz).
- Karşılaştırma: Kalman filtresi %1,3, IMM %2,1. 30.000 izlik GRU'larda %1,5–2,6 idi.
- Öğrenilen yöntemlerin en kötü başlangıcı 40 s: İzin başına en yakın dönüş.

### Hata analizi

Test-A'da her yöntemin en kötü 10 izi (`results/runs/2026-12-09_error_analysis_v2`). Öğrenilen yöntemlerde doğrulamada ortanca olan tohum kullanıldı: GRU ve transformer için 1. tohum.

| Etiket | Bütün izler | KF, en iyi q | IMM | GRU | Transformer |
|---|---|---|---|---|---|
| Hızlı dönüş (≥ 4 °/s) | %58 | %90 | %80 | %80 | %100 |
| Yüksek ivme (≥ 1,5 g) | %29 | %100 | %50 | %20 | %20 |
| Art arda dönüş (≤ 20 s ara) | %50 | %50 | %80 | %80 | %80 |
| Kısa dönüş (≤ 10 s) | %51 | %30 | %60 | %50 | %70 |
| İz başında dönüş (t ≤ 40 s) | %64 | %50 | %80 | %100 | %100 |

- Öğrenilen yöntemlerin en kötü izlerinin hepsi, iz başında (ilk 40 s içinde) bir dönüş içeriyor. Muhtemel sebep: Dönüş, filtre ilk iki ölçümden başlayıp henüz oturmadan geliyor.
- Kalman filtresinin en kötü izlerinin hepsi yüksek ivmeli: Sabit kazanç sert dönüşte geride kalıyor.
- Örtüşme: GRU ile transformer en kötü 10 izin 8'ini paylaşıyor; IMM ile ikisi de 7'sini. Kalman filtresiyle öğrenilenler hiçbirini paylaşmıyor.
- Denetim: Yöntemler bu 23 izde yeniden koşuldu; ana koşunun iz RMSE'lerinden en büyük fark 0,005 m (izin verilen 0,05 m).

## Bitti ölçütlerinin kontrolü

| Ölçüt | Durum | Nasıl denetlendi |
|---|---|---|
| Bütün tablolar ve şekiller `results/` altında | Sağlandı | Altı koşunun klasörü: CSV tabloları, şekiller, `summary.md`, `metrics.json` |
| Tek komutla yeniden üretilebiliyor | Sağlandı | `scripts/run_phase5.py --final` altı koşuyu bu bilgisayarda 10–12 dakikada üretiyor. Koşular üç kez üretildi (aşağıda, 3. madde). Üç üretimin `metrics.json` dosyalarındaki 62.093 değerin hiçbiri farklı değil; çalışma süreleri ve koşu bilgileri karşılaştırmanın dışında |
| Sonuç günlüğü yazıldı | Sağlandı | `results/LOG.md`: her koşu için bir satır; 27 eğitim ve 6 koşu |

Plandaki işler tek tek:

| Plandaki madde | Durum ve yeri |
|---|---|
| RQ1: bütün yöntemler Test-A ve Test-E'de; evre RMSE'si, tepe hata, toparlanma, çalışma süresi; hizalanmış eğriler | Yapıldı. Ana koşu: `test_a_aligned_rmse.png`, `test_e_step_rmse.png`, tablolar |
| RQ2: Test-B, C, D; filtreler yeniden ayarlanmadı, ağlar yeniden eğitilmedi; dönüş hızına göre hata | Yapıldı. `turn_rate_rmse.png`, `condition_1_rmse.png` (σ), `condition_2_rmse.png` (T) |
| RQ3: 1.000–60.000 iz, üçer tohum, v2; test hatası ve ezberleme | Yapıldı. `rq3_rmse.png`, `rq3_memorization.png` |
| 60.000 izlik set Faz 1'in kontrollerinden geçti; ilk 30.000 iz aynı | Yapıldı (`491e68a`) |
| Ana tablolarda doğrulamada seçilen boyut; belirgin düşüşte sor | Yapıldı. 60.000 iz; soruldu, karar 22 |
| Üst sınır: q doğrulamada; ayrı satır; açığın kapanan payı | Yapıldı |
| Ek analiz: L'nin etkisi; K₀ + ΔK açık ve kapalı | Yapıldı. Yukarıda |
| Analiz planı test setlerinden önce | Yapıldı. `45240bf`, test setlerinin ilk koşusundan (9 Aralık) önce |
| Test-C ve Test-D kuralı | Yapıldı. K₀ T = 4 s için yeniden hesaplanıyor; testle denetleniyor |
| Hata analizi: en kötü 10 iz, etiketler | Yapıldı. Yukarıda |
| Çalışma süresi ve parametre sayısı aynı tabloda | Yapıldı. Ana koşunun tablosu; parametreler eğitim kayıtlarında |

**Testler:** 477 testin hepsi geçiyor (yaklaşık 100 s). Pakette, testlerde ve betiklerde kullanılmayan import ve 100 karakteri aşan satır yok.

**Bu fazda yapılmayanlar:** Önceki fazların kapanışında yapılan şu kontroller bu fazda yapılmadı:
- Test kapsamı ölçülmedi. Ölçüm aracı (pytest-cov) bu ortamda artık kurulu değil; kurmak bir indirme gerektiriyor.
- Bozma denemesi (kodu bilerek bozup testlerin yakalayıp yakalamadığına bakmak) yapılmadı. Sebep: süre.
- Temiz bir klonda yeniden üretim yapılmadı; Faz 8'in planında var.

Üçü de genel son kontrolde yapılabilir.

## Kontrolde bulunanlar ve yapılan düzeltmeler

1. **T'ye göre RMSE şekli okunmuyordu:** GRU Test-D'de ıraksadığı için şeklin ekseni 10³⁰ m'ye çıktı; öteki yöntemler sıfır çizgisinde kaldı. Hizalanmış eğri şekillerinde zaten olan "yakın plan" satırı koşul şekline de eklendi. Bir yöntemin en büyük değeri en küçük eğrininkinin 10 katını aşıyorsa ikinci satır o yöntem olmadan çiziliyor (commit `211a7e0`, testi var). Yalnızca çizim değişti. Ana koşu bu yüzden yeniden koşuldu; aşağıdaki 3. maddeyle birlikte.
2. **Betikler Windows konsolunda çöküyordu:** Ablasyon koşusunun özeti "Δ" harfi içeriyor. Konsol bu harfi basamayınca betik, kayıt yazıldıktan sonra hata verdi. Kayıt ve günlük satırı tamdı. Bütün betikler artık basamadığı harfin yerine "?" koyuyor.
3. **Koşular üç kez üretildi:** Sayılar üçünde de birebir aynı. Hiçbir ayar ve model değişmedi.
   - **İlk üretim (tek tek):** Doğrulama koşusu 9 Aralık 00:59'da; test setleri 07:04–08:06'da. 1. maddedeki şekil sorunu burada görüldü.
   - **İkinci üretim (tek komut, 08:08–08:18):** Düzeltmeden sonra. Koşu sürerken `PLAN.md`'ye karar 22'yi yazdım; son üç kayıt bu yüzden "uncommitted changes" işaretli çıktı.
   - **Üçüncü üretim (tek komut, 08:19–08:31):** `PLAN.md` değişikliği kenara alınarak. Altı kaydın hepsi temiz bir commit'ten (`211a7e0`). Depodaki kayıtlar bu üretim.
   - Test setleri böylece üç kez koşuldu. Analiz planındaki "bir kez" kuralının amacı, test sonucuna bakıp yöntem ya da ayar değiştirmemek; bu kural bozulmadı. İlk üretimden sonra yalnızca şekil çizimi ve konsol çıktısı değişti.
4. **Bilgisayar uyudu (9 Aralık 07:06–08:00):** İlk üretimin RQ3 koşusu bu uykunun içinden geçti. Ana koşu uykudan önce bitmişti (07:06). Depodaki kayıtları etkilemiyor: Onlar 08:19–08:31'de, prizdeyken koşuldu.
5. **GPU belleği kuralı:** 6 Aralık'taki taşmadan sonra GPU'da aynı anda en çok üç eğitim koşuldu; taşma bir daha olmadı.
6. **K₀'sız modellerin ezberleme değeri anlamsız:** Yukarıda, "27 eğitim". Tanım değişmedi; notta ve raporda açıklanıyor.

## Sonraki fazlar için notlar

- **Faz 6:** Gerçek rotalarda 60.000 izlik modeller (ana tablodakiler) kullanılır. Gerçek veride ölçüm aralığı T = 2 s'ye örneklenecek (plan); Test-D, T değişince öğrenilen kazancın bozulduğunu gösterdi, bu yüzden örnekleme aralığı eğitimdekiyle aynı tutulmalı.
- **Faz 6, "belirgin kötüleşme" eşiği:** Gerçek veriye bakmadan önce yazılacak (karar 19).
- **Faz 7:** Öğrenilen filtreler menzil + açı ölçümüyle yeniden eğitilecek. 60.000 izlik bir transformer eğitimi üçü GPU'yu paylaşırken 22–26 saat sürdü; 30.000 izle 10–11,5 saat. Süre kısaltılmak istenirse 30.000 iz bir seçenek; Faz 7'nin başında proje sahibine sorulur.
- **Rapor için:**
  - RQ1'in cevabı "evet, IMM'i geçiyor; GRU'yla aynı düzeyde".
  - RQ2'nin en güçlü bulgusu: Transformer, eğitimde görülmeyen hızlı dönüşte en iyi yarışan yöntem, ölçüm aralığı değişince de kararlı; GRU ıraksıyor. Ama T = 4 s'de IMM daha iyi.
  - Sınırlamalar: Veri arttıkça hata hâlâ düşüyor (karar 22). Test-E geliştirmede kullanıldı. Çok sayıda karşılaştırma için düzeltme yapılmadı. IMM'in üç ayarı ızgaranın ucunda (Faz 4 notu).
