# Faz 4 notu: Transformer tabanlı kazanç (önce veri v2)

- **Tarih:** 4–6 Aralık 2026
- **Plandaki yeri:** `PLAN.md`, "Faz 4 — Transformer tabanlı kazanç"
- **Git etiketi:** `faz-4`
- **Sonuç:** Bitti ölçütü sağlandı.
  - Önce veri düzeltildi. Yeni sürüm v2'de geçen süre, dönüşün ne zaman geleceğini ele vermiyor. v2'de yeniden eğitilen GRU, Test-E'nin geç dönüşünde artık geride kalmıyor. Dönüş zamanı taramasındaki yayılımı %51–77'den %1,5–2,6'ya indi.
  - Transformer'lı filtre üç tohumla eğitildi. Doğrulamada genel RMSE 168,2–169,7 m. Bu, 7 modlu IMM'den (182 m) 12–13 m, "KF, best q"dan (232 m) 63–64 m daha iyi. GRU'nun (167,4–167,8 m) ise 1–2 m gerisinde.
  - Test-E'de transformer 148–149 m, GRU 145–147 m, IMM 164 m. Dönüşte sırasıyla 182–183, 181–183 ve 203 m.
  - İki ağın kazancı da dönüş başlayınca yükseliyor. Transformer dönüşte en yeni adıma daha çok bakıyor.

## Ne yapıldı

### Veri v2 (karar 16 ve 17)

- **Sebep:** Faz 3'te GRU, v1'in zamanlama kuralını öğrendi. v1'de ilk dönüş 30. ile 60. saniye arasında geliyordu; ilk 60 saniyede dönmeyen iz hiç dönmüyordu. Dönüş zamanı taraması bunu gösterdi.
- **Tasarım (4 Aralık'ta onaylandı):** Hafızasız zamanlama. Düz bölümlerin ve dönüşlerin süresi üstel dağılımdan çekiliyor: düz bölüm ortalama 65 s, dönüş ortalama 35 s. Üstel dağılım hafızası olmayan tek dağılımdır: Uçak ne kadar süredir düz uçarsa uçsun, sonraki anda dönmeye başlama olasılığı aynıdır.
- İz, uçuşun rastgele bir anında başlıyor; izlerin yaklaşık %35'i bir dönüşün ortasında başlıyor. Hiç dönmeyen iz türü kalktı. Test-E aynen kaldı.
- Tohumlar 201–207; ayarlar `configs/datasets_v2.yaml` dosyasında. v1 olduğu gibi duruyor.
- **Kod:**
  - `simulation/maneuvers.py`: `MemorylessManeuverGenerator`. v1 ile v2 üreteci ortak bir sınıftan türüyor; yalnızca sürelerin nasıl çekildiği farklı.
  - `datasets/timing.py`: Bölümlerin zamanlaması ve "tehlike oranı". Tehlike oranı, bir bölümün belli bir süre sürdükten sonra bitme olasılığıdır; hafızasız veride geçen süreye bağlı olmamalı.
  - `datasets/checks.py`: v2'ye özel kontrol (`check_turn_timing`). Üç şeyi denetliyor: dönüşte başlayan izlerin payı, ortalama süreler ve iki saatte de (bölümün ve izin başından) tehlike oranının sabitliği.
- **Üretim ve kontrol:** 9 set üretildi; 82 kontrolün hepsi geçti. Veri kartında "Sürüm v2" bölümü var. v1'in denetimi de yeni kodla yeniden geçti.

### Klasik yöntemler v2'de yeniden ayarlandı

- `results/runs/2026-12-04_tuning_v2`: 811 ayar denendi. En iyi q yine σa 11,6 (doğrulamada genel RMSE 232,3 m). En iyi IMM yine 7 modlu (181,6 m).
- IMM'in üç ayarı ızgaranın ucunda: CV gürültüsü 0,002, CT gürültüsü 0,5 m/s², düz uçuşta ortalama kalış 160 s. Uçtan bir adım içeride CV'de fark yok; CT gürültüsünde +0,24 m, kalış süresinde +0,9 m (`imm_neighbours.csv`). Izgara genişletilmedi; sınırlama olarak raporlanır.
- Taban tablosu (`results/runs/2026-12-04_baselines_v2`), genel RMSE:
  - Doğrulama: "KF, best q" 232 m, 7 modlu IMM 182 m.
  - Test-E: "KF, best q" 221 m, 7 modlu IMM 164 m. Dönüşte sırasıyla 232 ve 203 m.

### GRU v2'de yeniden arandı ve eğitildi

- **Arama** (`results/runs/2026-12-04_search_gru_v2_30k`): Faz 3'ün 8 ayarı, birer tohumla, v2'nin 30.000 eğitim iziyle. 4 Aralık 11:06–17:20 arasında koştu.
  - Seçilen ayar yine h128_l1: 128 gizli birim, 1 katman. Doğrulama RMSE'si 167,4 m. Ötekiler 167,7–173,9 m.
  - Ezberleme seçilen ayarda 6,5 m; bu, sekiz ayarın en yükseği. Seçim kuralı (en düşük doğrulama RMSE'si) korundu.
- **Üç tohum** (`results/runs/2026-12-04_gru_v2_30k_seed1..3`):
  - Doğrulama RMSE'si 167,4, 167,5 ve 167,8 m. Ezberleme 6,5, 5,6 ve 7,1 m.
  - 1. tohum, aramadaki h128_l1 eğitimini bit bit tekrar ediyor: 65 epoğun hepsi ve 10 ağırlık tensörünün hepsi aynı.
  - Faz 3'ün kararlılık ölçütü burada da geçiyor. Her tohum "KF, best q"yu geçiyor, hiçbiri ıraksamadı. Tohumlar arasındaki fark (0,4 m), ortalama kazançtan (64,7 m) çok küçük.
- **Dönüş zamanı taraması** (`results/runs/2026-12-04_gru_v2_turn_start_sweep`):
  - Başarı ölçütü eğitimden önce yazılmıştı: Her tohumda en kötü dönüş RMSE'si, en iyisinden en çok %5 fazla olmalı. Sonuç: %2,6, %2,6 ve %1,5; ölçüt geçti.
  - Karşılaştırma için: Kalman filtresinde %1,3, IMM'de %2,1. Faz 3'ün GRU'larında (v1) %51–77.

### Transformer ağı

- **`learned/networks.py`, `TransformerGainNetwork`:**
  - Ağın belleği bir pencere: son L adımın öznitelikleri. Her adımın öznitelikleri doğrusal bir katmanla gömülüp pencereye en yeni giriş olarak ekleniyor; pencere dolunca en eskisi çıkıyor. İzin başında pencere kısa; bu, eksik adımları maskelemekle aynı şey.
  - Her girişe yaşı kodlanıyor (sinüs kodlaması; en yeni adımın yaşı 0).
  - Kodlayıcı katmanları önce normalleştirme yapıyor, sonra kendine dikkat ve ileri besleme ağı uyguluyor. Kendine dikkat, her girişin penceredeki öteki girişlere ne kadar bakacağını öğrenen işlemdir.
  - En yeni girişin çıktısından, tek gizli katmanlı bir çıkışla ΔK üretiliyor. Son katman sıfırla başlıyor; yani eğitimin başında K = K₀.
  - Pencere yalnızca geçmiş adımları tutuyor; ağ nedensel.
- **Dikkat ağırlıkları:** Dikkat, torch'un birleşik çekirdeğinde (`scaled_dot_product_attention`) hesaplanıyor; bu, burada %15–30 daha hızlı. Analiz için aynı hesap açık yazılmış hâliyle de koşuyor; ağırlıklar ancak böyle okunabiliyor. Testler iki yolun aynı sonucu verdiğini denetliyor.
- **`learned/attention.py`:** `AttentionRecorder`, eğitilmiş ağı bir filtre içinde koşturup her adımda dikkat ağırlıklarını yaşa göre saklıyor.
- **Ortak filtre:** `LearnedGainFilter.with_network` aynı filtreyi başka bir ağla kuruyor. Bu yeni filtre F, H, K₀ ve öznitelikleri kopyalamıyor, paylaşıyor. Yeni kazançlar `LearnedGainEstimator.estimate_with_gains` ile okunuyor.

### Arama ayarları ve hesap bütçesi

- **`configs/search_transformer_v2.yaml`:** GRU'nunkiyle aynı bütçe, 8 ayar.
  - Pencere L ∈ {8, 16, 32}, model boyutu d ∈ {32, 64}, katman ∈ {1, 2}; buna iki ek öğrenme hızı eklendi.
  - Aynı anda işlemcide 3, GPU'da 4 eğitim koşuyor. `experiments/search.py` artık cihaz başına ayrı bir sıra tutuyor.
- **Hesap bütçesi** (`results/runs/2026-12-04_compute_budget_transformer`):
  - 64 izlik bir parti, 2 katmanlı d = 64 ağda GPU'da 0,98 s, 3 işlemci iş parçacığında 1,08 s sürdü. Dört eğitim GPU'yu paylaşınca 1,30–1,41 s.
  - 1 katmanlı ağlar işlemcide daha hızlı. Aramada L = 16 ve 32'deki dört 2 katmanlı d = 64 ayarı GPU'da koştu; L8_d64_l2 ve ötekiler işlemcide.
- **Cihaz sonucu değiştirmiyor:** Eğitim doğrulama RMSE'sini GPU'da, değerlendirme işlemcide hesaplıyor. Üç tohumda ikisinin farkı en çok 2·10⁻⁶ m. Cihaz yalnızca süreyi ve son basamaklardaki yuvarlamayı değiştiriyor.

### Öğrenme kontrolleri (transformer)

- **Ayarlar** (`configs/learning_checks_transformer.yaml`): Faz 3'ün 1, 2, 3 ve 6. kontrolleri, aynı geçme kurallarıyla, eğitimin yapılacağı cihazda (GPU). Veri v1'in ilk 10.000 eğitim izi. Sebep: 3. kontrol dönüşsüz izlerle eğitiyor ve v2'de dönüşsüz iz yalnızca yaklaşık %0,6.
- **Sonuçlar** (`results/runs/2026-12-04_learning_checks_transformer`; dördü de geçti):
  - Kontrol 1: ΔK = 0 iken, K₀'lı Kalman filtresinden en büyük konum farkı 0,0085 m (izin 0,1 m).
  - Kontrol 2: 16 iz ezberlendi: 232,1 m'den 11,4 m'ye indi, yani başlangıcın %5'i (gereken en çok %50). GRU'da 49,1 m (%21) idi.
  - Kontrol 3: Dönüşsüz izlerde 98,5 m. Düşük q'lu Kalman filtresi 116,2 m, K₀ 215,3 m. Ağ, ikisi arasındaki açığın %118'ini kapatıyor (gereken %80).
  - Kontrol 6: GPU'da aynı tohum iki kez aynı kaybı ve aynı ağırlıkları verdi; 2. tohum farklı sonuç verdi.
- **Ayar:** Kontroller L = 16 ile yapıldı; arama sonra L = 32'yi seçti. Kontroller kaydedildikleri ayarda kalıyor, böylece aynı komut kaydı yeniden üretiyor (`training_changes` ile sabitlendi; test denetliyor).

### Analiz kodu

- **Dönüş zamanı taraması** (`experiments/turn_sweep.py`, `scripts/sweep_turn_start.py`): Faz 3'te paket dışında bir betikle yapılan tarama pakete taşındı.
  - Test-E'nin dönüşü 40, 60, ..., 140 s'de başlatılıyor; her başlangıçta 300 deneme yapılıyor ve hepsi Test-E gibi ölçülüyor.
  - "Yayılım", en kötü dönüş RMSE'sinin en iyisine oranı eksi 1'dir.
  - Ayar dosyasında bir ölçüt bölümü varsa, ölçütün geçip geçmediği de yazılıyor. Paket, Faz 3'ün kaydındaki "KF, best q" sayılarını aynen veriyor; test bunu denetliyor.
- **Kazanç ve dikkat analizi** (`experiments/gain_analysis.py`, `visualization/gains.py`, `scripts/analyze_gain.py`):
  - Test-E'de her adımın kazancı izleniyor. Kazancın her 2 × 2 bloğu hedefin çerçevesinde yazılıyor: iz boyunca ve ize dik ("yanal"). Böylece sayılar uçağın yönüne bağlı kalmıyor.
  - Transformer'da dikkat ağırlıkları yaşa göre toplanıyor.
  - Ayar dosyasında `sweep` bölümü varsa aynı analiz dönüş kaydırılarak da yapılıyor.
- **Faz 3'ün GRU'su (v1) için analiz** (`results/runs/2026-12-04_gain_analysis_gru_v1`): Dönüş yokken bile yanal kazanç, izin 36.–40. saniyesinden 64. saniyesine kadar yükseliyor, sonra düşüyor. En düşük değer 118.–120. saniyede, yani Test-E'nin dönüşü başlarken. v1 GRU'sunun kazancı, dönüşü verideki zamanlamaya göre "bekliyordu".

### Kararlar

- **Karar 18, depo adı:** GitHub'da `transformer-kalman-gain`. README başlığı, açıklama ve konu etiketleri değişti; paket ve klasör adı aynı kaldı.
- **Karar 19, veriyi büyütme:**
  - Faz 5'te RQ3'e 60.000 iz eklenecek. Bir yöntemin 60.000 izlik modelleri doğrulamada daha iyiyse ana tablolarda onlar kullanılacak.
  - Faz 6'da, öğrenilen filtreler gerçek rotalarda belirgin kötüleşirse gerçek rotalarla ince ayar yapılacak.
- **Karar 20, üst sınır referansı (Faz 5'te):** Gerçek manevra çizelgesini bilen bir Kalman filtresi. Ulaşılabilecek en düşük hatayı gösterir; her yöntem için bu sınıra olan açığın ne kadarını kapattığı da verilecek.
- **Karar 21, isteğe bağlı ekler çıkarıldı:** 1D CNN ile kazanç ve ROS 2 + RViz demosu yapılmayacak. Faz 7 yalnızca menzil + açı ölçümü. Bu, sapmalar tablosuna da yazıldı.

## Ne çıktı

### Transformer araması (30.000 iz, v2)

`results/runs/2026-12-04_search_transformer_v2_30k`. 4 Aralık 21:09'dan 5 Aralık 12:46'ya kadar sürdü (15 saat 37 dakika). Uyku yok: hiçbir epok, kendi ayarının ortanca epok süresinin 1,4 katını geçmedi.

| Ayar | Doğrulama RMSE'si (m) | Ezberleme (m) | Parametre | Süre (dk), cihaz |
|---|---|---|---|---|
| **L32_d64_l2 (seçilen)** | **169,3** | 5,1 | 105.608 | 850, GPU |
| L16_d64_l2, öğrenme hızı 3e-3 | 170,7 | 5,5 | 105.608 | 903, GPU |
| L16_d64_l2 | 171,4 | 5,6 | 105.608 | 769, GPU |
| L16_d64_l2, öğrenme hızı 3e-4 | 172,1 | 4,1 | 105.608 | 935, GPU |
| L16_d32_l2 | 172,3 | 3,0 | 27.208 | 693, işlemci |
| L8_d64_l2 | 172,3 | 6,0 | 105.608 | 509, işlemci |
| L16_d64_l1 | 173,5 | 3,8 | 55.624 | 386, işlemci |
| L16_d32_l1 | 175,7 | 2,6 | 14.504 | 418, işlemci |

- Seçilen ayar planın başlangıç ayarından (L = 16) yalnızca pencerede farklı: L = 32, yani son 64 saniye. Öğrenme hızı (1e-3) ve cihaz (GPU) zaten başlangıçtakiydi. `configs/train_transformer_v2.yaml` buna göre ayarlandı.
- Pencere parametre sayısını değiştirmiyor: L = 8, 16 ve 32'de d = 64, 2 katmanlı ağın 105.608 parametresi var. GRU'da bu sayı 118.280; transformer %11 daha küçük. Plandaki "yakın parametre sayısı" koşulu sağlanıyor; test, farkın %15'in altında olduğunu denetliyor.
- **Pencerenin etkisi:** d = 64, 2 katmanda L = 8, 16 ve 32 için 172,3, 171,4 ve 169,3 m. Daha uzun pencere biraz daha iyi. Faz 5'teki pencere analizi bu kayıtları kullanacak.

### Üç tohum

`results/runs/2026-12-05_transformer_v2_30k_seed1..3`. Eğitimler 5 Aralık 12:51'de, aynı anda GPU'da başladı. Her biri ayrı bir Terminal sekmesinde koştu, böylece Claude oturumundan bağımsızdı. Eğitimin commit'i `11b2858`.

| Tohum | En iyi doğrulama RMSE'si | En iyi epok / toplam | Ezberleme | Süre |
|---|---|---|---|---|
| 1 | 169,3 m | 59 / 71 | 5,1 m | 656 dk |
| 2 | 168,2 m | 59 / 75 | 4,9 m | 682 dk |
| 3 | 169,7 m | 43 / 63 | 4,9 m | 611 dk |

- Üçü GPU'yu paylaşırken bir epok 560–585 s sürdü. Öteki iki tohum bitince 2. tohumun epoğu yaklaşık 400 s'ye indi.
- 1. tohum, aramadaki L32_d64_l2 eğitimini bit bit tekrar ediyor: 71 epoğun süre dışındaki bütün sütunları ve 32 ağırlık tensörünün hepsi aynı. Model dosyalarının özetleri farklı, çünkü dosyada koşu adı ve commit de var.
- Ezberleme 4,9–5,1 m; GRU v2'nin tohumlarında 5,6–7,1 m. Transformer eğitim izlerini biraz daha az ezberliyor.

### Klasik yöntemlerle ve GRU ile karşılaştırma

`results/runs/2026-12-06_compare_transformer_v2` (commit `55c1c12`; 40 s).

**Doğrulama seti** (1.000 iz). Konum RMSE'si metre cinsinden. Tohum grupları için ortalama ve köşeli parantez içinde en küçük–en büyük değer verildi.

| Yöntem | Genel | Düz | Dönüş | Dönüş sonrası | µs/adım |
|---|---|---|---|---|---|
| KF, best q | 232 | 215 | 255 | 225 | 27 |
| IMM, 7 mod | 182 | 141 | 208 | 199 | 530 |
| GRU (3 tohum) | 167,6 [167,4; 167,8] | 129,0 | 193,4 | 182,3 | 214–264 |
| Transformer (3 tohum) | 169,1 [168,2; 169,7] | 131,5 | 194,5 | 183,2 | 542–600 |

**Eşli farklar.** Eşli fark, iki yöntemin aynı izlerdeki RMSE farkıdır: transformer eksi öteki. Köşeli parantez içinde %95 bootstrap aralığı var.

- "KF, best q"ya göre: genel −63,0, −64,1 ve −62,6 m. Bütün aralıklar sıfırın altında, her evrede de.
- IMM'e göre: genel −12,4, −13,4 ve −11,9 m. Dönüşte −13,1, −14,5 ve −11,9 m. Hepsi anlamlı.
- Aynı tohumlu GRU'ya göre: genel +1,9 [+1,4; +2,4], +0,7 [+0,2; +1,2] ve +1,9 [+1,4; +2,3] m. Transformer düz uçuşta 2,4–2,6 m geride. Dönüşte 2. tohum fark göstermiyor (−0,5 m, anlamsız); ötekiler 1,8 ve 2,1 m geride.

**Test-E** (300 deneme; dönüş 120.–180. saniye):

| Yöntem | Genel | Dönüş öncesi | Dönüşte | Dönüş sonrası | Tepe hata |
|---|---|---|---|---|---|
| KF, best q | 221 | 218 | 232 | 216 | 250 |
| IMM, 7 mod | 164 | 122 | 203 | 159 | 302 |
| GRU (3 tohum) | 145,7 [145,1; 146,9] | 122,1 | 181,6 | 132,6 | 282,5 |
| Transformer (3 tohum) | 148,4 [147,6; 149,0] | 122,7 | 182,6 | 138,2 | 279,2 |

- IMM'e göre transformer dönüşte 19,7–21,1 m, dönüş sonrasında 19,4–21,0 m daha iyi. Dönüş öncesinde fark anlamlı değil.
- GRU'ya göre en belirgin fark dönüş sonrasında: transformer 3,6–7,5 m geride. Dönüşte fark −1,1 ile +2,2 m arasında.
- Toparlanma bütün yöntemlerde 2 s. Faz 3'teki eşik (326,7 m) burada hep sağlanıyor.

### Dönüş zamanı taraması

`results/runs/2026-12-06_transformer_v2_turn_start_sweep` (commit `f021d0e`; 84 s). Bu taramada ölçüt yok. %5 sınırı 4 Aralık'ta yalnızca GRU tohumları için yazılmıştı (karar 17). Transformer'ın yayılımı yanında raporlanıyor, sınırla denetlenmiyor.

| Yöntem | Dönüşteki RMSE, 40–140 s (m) | Yayılım | En kötüsü |
|---|---|---|---|
| KF, best q | 230–233 | %1,3 | 100 s |
| IMM, 7 mod | 199–203 | %2,1 | 140 s |
| GRU, 3 tohum | 180–186 | %1,5–2,6 | 40 s |
| Transformer, 3 tohum | 181–188 | %2,7–3,6 | 40 s |

- Transformer'ın dönüşteki hatası da dönüşün ne zaman geldiğine neredeyse bağlı değil. v1 verisinin kısayolu v2'de iki ağda da yok.
- En kötü değer iki ağda da 40. saniyedeki dönüşte. Ağ bu kadar erken bir dönüşte yalnızca 20 s'lik oturma süresinden sonraki birkaç adımı görüyor.
- Dönüş sonrasında transformer her başlangıç zamanında GRU'dan 2–6 m geride. Bu, Test-E'deki farkla aynı yönde.

### Kazanç ve dikkat analizi

`results/runs/2026-12-06_gain_analysis_v2` (commit `55c1c12`; 26 s). Test-E'de 300 denemenin ortalaması alındı. K₀'ın hız kazancı 0,0685 1/s, konum kazancı 0,455.

| | Yanal hız kazancı (1/s): dönüş öncesi → dönüşte → sonrası | Yanal konum kazancı: dönüş öncesi → dönüşte → sonrası |
|---|---|---|
| GRU (3 tohum) | 0,0042 → 0,0397 → 0,0137 | 0,191 → 0,330 → 0,254 |
| Transformer (3 tohum) | 0,0059 → 0,0377 → 0,0162 | 0,190 → 0,345 → 0,273 |

- **Dönüş başlayınca kazanç yükseliyor (raporun ana şekli, `gain_over_time.png`):** Düz uçuşta iki ağ da kazancı K₀'ın çok altına indiriyor. Bu sayede ölçüm gürültüsü süzülüyor. Dönüşte yanal hız kazancı, dönüş öncesindeki ortalamasının GRU'da yaklaşık 9, transformer'da yaklaşık 6 katına çıkıyor; dönüş bitince yeniden iniyor.
- **Dönüş sonrası:** Transformer'ın kazancı dönüşten sonra GRU'nunkinden biraz yüksek kalıyor (konumda 0,273'e karşı 0,254). Yüksek kazanç ölçüm gürültüsünü daha az süzer. Transformer'ın dönüş sonrasındaki 4–6 m'lik geriliğinin olası açıklaması bu.
- **Dönüş kaydırılınca:** Dönüşteki yanal hız kazancı, dönüş hangi saniyede başlarsa başlasın aynı: GRU'da 0,039–0,040, transformer'da 0,037–0,038. Dönüşten önceki kazanç, düz uçuş uzadıkça düşüyor: dönüş 40. saniyedeyse 0,021–0,022, 140. saniyedeyse 0,008–0,009. Bu, filtrenin uzun düz uçuşta tahminine daha çok güvenmesidir, zamanlama kuralı değildir. v1'in GRU'sunda görülen "60. saniyede dönüşü beklemek" deseni v2'de yok.
- **Dikkat (`attention.png`):** Son katmanda en yeni adımın kendine verdiği ağırlık dönüş öncesinde 0,035–0,044. Dönüşte bu ağırlık 0,144–0,207'ye çıkıyor. Yani ağ, dönüş sırasında en son ölçüme daha çok bakıyor; düz uçuşta ise geçmiş adımlara yayılıyor. Okunan adımların ortalama yaşı ilk katmanda dönüş öncesi 7,6–8,9 adım, dönüşte 6,0–6,8 adım.
- **Tohumlar arasındaki fark:** 1. ve 3. tohum yaklaşık 2 ve 13–16 adım önceye bakıyor; 2. tohumun dikkati daha düz dağılmış. Ağın neye baktığı tohuma göre değişiyor, ama dönüşteki davranış (en yeni adıma kayma) üçünde de aynı.

## Bitti ölçütlerinin kontrolü

| Ölçüt | Durum | Nasıl denetlendi |
|---|---|---|
| Veri v2 kontrollerden geçti | Sağlandı | 82 kontrolün 82'si (`results/data/v2/checks.json`). v2'ye özel zamanlama kontrolü de bunların içinde |
| Klasik yöntemler v2'de yeniden ayarlandı | Sağlandı | `results/runs/2026-12-04_tuning_v2`; seçilenler `configs/baselines_v2.yaml` |
| GRU yeniden eğitildi | Sağlandı | Arama ve üç tohum v2'de. Dönüş zamanı ölçütü (%5, eğitimden önce yazıldı) üç tohumda geçti: %2,6, %2,6, %1,5 |
| Transformer'lı filtre üç tohumda eğitildi | Sağlandı | Üç eğitim hatasız bitti. GRU'nun ölçütündeki denetimler burada da raporlandı (`configs/compare_transformer_v2.yaml`'da, tohumlar bitmeden yazıldı): (1) Her tohum doğrulamada "KF, best q"yu geçiyor; eşli farkın aralığı sıfırın altında (yukarıda). (2) Hiçbiri ıraksamadı: Kayıp ve gradyan hep sonlu. Tam iz aşamasında hiçbir epoğun doğrulama RMSE'si o ana kadarki en iyi değeri %2'den fazla aşmadı (en çok 1,013, 1,010 ve 1,009 katı). (3) Tohumlar arasındaki fark 1,49 m; "KF, best q"ya göre ortalama kazanç 63,2 m |
| Doğrulama seti, Test-E ve dönüş zamanı taraması sonuçları tabloda | Sağlandı | `results/runs/2026-12-06_compare_transformer_v2` ve `..._transformer_v2_turn_start_sweep`; yukarıdaki tablolar |

Plandaki işler tek tek:

| Plandaki madde | Durum ve yeri |
|---|---|
| 1. Yeni veri tasarımı, önce proje sahibinin onayı | Yapıldı. 4 Aralık'ta onaylandı (karar 17) |
| 2. v2 setleri, Faz 1'in kontrolleri ve v2'ye özel kontroller; veri kartı | Yapıldı. 82/82; veri kartında "Sürüm v2" |
| 3. Kalman filtresi ve IMM v2'de yeniden ayarlandı | Yapıldı. `results/runs/2026-12-04_tuning_v2` |
| 4. GRU araması ve üç tohum v2'de | Yapıldı. Yukarıda, "GRU v2'de yeniden arandı ve eğitildi" |
| 5. Her öğrenilen model dönüş zamanı taramasıyla da ölçüldü; GRU için %5 ölçütü | Yapıldı. GRU v2 ve transformer taramaları; ölçüt geçti |
| Aynı filtre, öznitelikler, eğitim kodu ve veri; yalnızca ağ değişiyor | Yapıldı. `train_transformer_v2.yaml`'ın eğitim bölümü GRU'nunkiyle aynı; test denetliyor |
| Girdi: son L adımın öznitelikleri; izin başında eksik adımlar maskeli | Yapıldı. Pencere izin başında kısa (maskelemeyle aynı) |
| Ağ: gömme + konum kodlaması, 2 katman, 2–4 başlık, model boyutu 32–64; son adımdan ΔK; nedensel | Yapıldı. Konum kodlaması girişin yaşına göre; 4 başlık; seçilen ayar 2 katman, d = 64 |
| Adil karşılaştırma: yakın parametre sayısı, aynı arama bütçesi | Yapıldı. 105.608 ve 118.280 parametre; ikisinde de 8 ayar, birer tohum |
| Küçük arama: L ∈ {8, 16, 32}, d ∈ {32, 64}, katman ∈ {1, 2} | Yapıldı. 6 ayar bu ızgaradan, 2 ayar öğrenme hızı |
| Eğitim ve test aynı kod yolu | Yapıldı. Kodlayıcı katmanı açık yazıldı (torch.nn'in çıkarım kısayolu kullanılmıyor) |
| Analiz: kazancın zaman içindeki değişimi; dikkat ağırlıkları | Yapıldı. `results/runs/2026-12-06_gain_analysis_v2` |
| Çıktılar: ağ, seçilmiş ayarlar, ilk karşılaştırma tablosu, kazanç ve dikkat şekilleri | Yapıldı. Yukarıda |

**Testler:** 428 testin hepsi geçiyor; bu bilgisayarda yaklaşık 85 s sürüyor (Faz 3 sonunda 305 testti; üçü aşağıdaki deneme sırasında eklendi). Test kapsamı %100: Paketteki 4.533 çalıştırılabilir satırın ve 920 dalın hepsi testler sırasında en az bir kez çalışıyor.

**Testler hatayı yakalıyor mu?** Kod 106 yerden bilerek ve geçici olarak bozuldu: Faz 2'nin 29 ve Faz 3'ün 43 hatası yeniden, bu fazın kodu için 34 yeni hata. Her bozulmadan sonra testler koşuldu, ardından kod eski hâline getirildi. Deneme, deponun ayrı bir kopyasında, commit `1d31e6e` üzerinde yapıldı; çalışma klasörüne dokunulmadı. Testler ilk başarısızlıkta durduruldu (`pytest -x`); tabloda her hata için başarısız olan ilk test var.

- İlk denemede 106 hatanın 100'ü yakalandı.
- Önceki fazların hatalarından ikisi uygulanamadı, çünkü bozdukları satır o zamandan beri değişti. GRU'nun son katmanını sıfırlayan satır artık iki ağda var. Kontrol 3'ün payındaki değişkenin adı değişti (ağ türünden geliyor, 1. madde). İkisi aynı hata olarak bugünkü koda uyarlandı.
- Önceki fazların uygulanabilen 70 hatasının hepsi yine yakalandı.
- Bu fazın 34 hatasından 4'ü kaçtı. Onlar için test eklendi (aşağıda, 7. madde).
- Kaçan dördü ve uyarlanan ikisi, yeni testlerle yeniden denendi; altısı da yakalandı. Sonuç: 106'nın 106'sı.

| Bu fazın kodunda bilerek yapılan hata | Yakalayan ilk test |
|---|---|
| Dikkat ölçeği 1/√d_baş yerine 1 | `test_transformer_gain`: dikkat, torch'un çok başlı dikkatiyle aynı (ilk denemede kaçtı) |
| Açık yazılmış dikkatte ölçek yok | `test_gain_analysis`: kaydedici ağın çıktılarını ve yaşa göre ağırlıkları veriyor |
| Pencere en yeni yerine en eski girişleri tutuyor | `test_transformer_gain`: yeni ağ sıfır veriyor ve son adımların penceresini tutuyor |
| En eski yaşların kodlaması en yeni girişlere ekleniyor | `test_transformer_gain`: iz başındaki kısa pencere maskelemeyle aynı |
| Yaş kodlaması yok | `test_transformer_gain`: aynı test |
| Yaşlar ters sırada (en yeni giriş en yaşlı) | `test_transformer_gain`: uzun pencere, kısası dolana kadar bir şey değiştirmiyor |
| Kodlamanın tek sütunlarında da sinüs | `test_transformer_gain`: yaş kodlaması en eski girişle başlıyor |
| Her katman yalnızca en yeni girişi hesaplıyor | `test_gain_analysis`: kaydedici testi |
| Dikkatin çevresinde artık bağlantı (girişin eklenmesi) yok | `test_transformer_gain`: iz başındaki kısa pencere maskelemeyle aynı |
| Transformer'ın belleği bir sıfır girişle başlıyor | `test_gain_analysis`: kaydedici testi |
| Transformer'ın son katmanı sıfırla başlamıyor | `test_learned_filter`: kontrol 1 (transformer) |
| Dikkatli adım yalnızca son katmanın ağırlıklarını veriyor | `test_gain_analysis`: kaydedici testi |
| Kaydedici, bir katmanın en eski sorgusunu tutuyor | `test_gain_analysis`: kaydedici testi (ilk denemede kaçtı) |
| Yaşa göre ağırlıklar ters çevrilmiyor (en eski önde) | `test_gain_analysis`: kaydedici testi |
| v2 izleri hiç dönüşte başlamıyor | `test_checks`: v2 verisinde her kontrol geçiyor |
| v2'de dönüşler düz bölümler kadar sürüyor | `test_checks`: aynı test |
| Dönüş payı yerine düz uçuş payı | `test_checks`: aynı test |
| Düz bölümler ve dönüşler sıra değiştirmiyor | `test_checks`: v1 verisinde her kontrol geçiyor |
| Bacak, bittiği anda başlıyor | `test_checks`: v2 verisinde her kontrol geçiyor |
| İzin sonunda kesilen bacak bitmiş sayılıyor | `test_checks`: aynı test |
| Bacak saati izin başından sayıyor | `test_checks`: aynı test |
| Bitişler bir bölme geç sayılıyor | `test_checks`: aynı test |
| Risk altındaki süre sıfırın altına inebiliyor (kırpılmıyor) | `test_checks`: aynı test |
| Zamanlama kontrolü: dönüşte başlayan izlerin payı denetlenmiyor | `test_checks`: zamanlama kontrolü her parçayı ayrı denetliyor (ilk denemede kaçtı) |
| Zamanlama kontrolü: bölme başına bitme oranı denetlenmiyor | `test_checks`: aynı test (ilk denemede kaçtı) |
| Zamanlama kontrolü: ortalama süre, biten bacak başına değil bütün bacakların ortalaması | `test_checks`: v2 verisinde her kontrol geçiyor |
| Yayılım, en iyi bölü en kötü | `test_turn_sweep`: yayılım, en kötü RMSE bölü en iyisi |
| Yayılım ölçütü iki kat gevşek | `test_turn_sweep`: aynı test |
| Kaydırılan dönüşte kalan süre dönüşü hesaba katmıyor | `test_turn_sweep`: kaydırılan dönüş, dönüşü ve iz uzunluğunu koruyor |
| En iyi başlangıç anı, RMSE'si en yüksek olan | `test_turn_sweep`: yayılım testi |
| Hedefin çerçevesi Rᵀ B R yerine R B Rᵀ | `test_gain_analysis`: parçalar, kazancın hedefin çerçevesindeki hâli |
| Hedefin çerçevesi ters yönde dönüyor | `test_gain_analysis`: aynı test |
| Grup kazancı yalnızca ilk üyenin | `test_gain_analysis`: analiz koşusu kaydını yazıyor |
| Arama, her ayarı işlemci havuzuna koyuyor | `test_training_pipeline`: arama ayarları cihaza göre havuzlara ayırıyor |

**Temiz kopyada yeniden üretim:** Depo, commit `1d31e6e`'den boş bir klasöre klonlandı ve README'deki adımlarla kuruldu. Kurulum yaklaşık 5 dakika sürdü. Sürümler: Python 3.12.10, PyTorch 2.15.0 (CUDA 13.2), numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, FilterPy 1.4.5. O kopyada:

- Veri sıfırdan üretildi (v1 20 s, v2 14 s). 18 dosyanın 18'i, çalışma klasöründeki manifestle aynı SHA-256 özetini verdi.
- 425 testin hepsi geçti (95 s).
- Altı model dosyası (GRU v2 ve transformer, üçer tohum) kopyaya taşındı. Karşılaştırma, dönüş zamanı taraması ve kazanç analizi yeniden koşuldu (toplam yaklaşık 2,5 dakika). Üç `metrics.json` dosyasındaki 14.949 değerden yalnızca çalışma süreleri ve koşu bilgileri (zaman, commit) farklı.
- Eğitimler temiz kopyada yeniden yapılmadı (bir transformer eğitimi 10–11,5 saat sürüyor). Aynı tohumun aynı eğitimi verdiğini 1. tohum gösteriyor: Aramadaki eğitimle bit bit aynı ağırlıklar. Transformer'ın öğrenme kontrolleri de (76 dakika) yeniden koşulmadı; ayarlarının kayıttaki ayarla aynı olduğunu bir test denetliyor.

**Kod düzeni:** Pakette, testlerde ve betiklerde kullanılmayan import ve 100 karakteri aşan satır yok.

## Kontrolde bulunanlar ve yapılan düzeltmeler

Faz sırasında bulunanlar:

1. **Kontrol 3'teki yöntemin adı sabitti:** Kodda "GRU, trained without turns" diye yazılmıştı; transformer kaydına da öyle geçti. Ad artık ağ türünden geliyor. GRU'nun adı aynı kaldığı için Faz 3 kayıtları değişmiyor. Kontroller yeniden koşuldu (76 dakika); epok süreleri, commit ve oluşturma zamanı dışındaki bütün sayılar ilk koşuyla aynı çıktı.
2. **Öğrenme kontrolleri, aramanın seçtiği pencereyle kayıttan sapacaktı:** Kontroller modeli `train_transformer_v2.yaml`'dan alıyor. O dosya L = 32'ye geçince kontroller kaydedildikleri L = 16'dan ayrılacaktı. Faz 3'teki düzeltmeyle aynı yol izlendi: `learning_checks_transformer.yaml` pencereyi 16'da sabitliyor. Kayıtla karşılaştıran test iki kontrol kaydı için de koşuyor.
3. **Oturum kapanınca arama durdu:** Transformer araması ilk kez 4 Aralık 19:54'te başladı. 21:07'de Claude oturumu kapanınca durdu, çünkü arka plandaki işler oturumla birlikte biter; geride kayıt kalmadı. 21:09'da Terminal panelinde, oturumdan bağımsız olarak baştan başlatıldı. Tohumlar sabit olduğu için sonuç değişmez; kaybedilen yalnızca yaklaşık 75 dakikalık makine süresi. Sonraki uzun eğitimler hep Terminal sekmelerinde koştu.
4. **Bilgisayar uyudu:** GRU v2'nin üç tohumu 10. epoktayken bilgisayar yaklaşık 35 dakika uyku kipine girdi (4 Aralık, yaklaşık 17:43–18:18). O epok 2.240 s sürdü, ötekiler 89–125 s. Durma kuralı epoğa bağlı olduğu için sonuçlar değişmiyor; yalnızca eğitim süreleri bu 35 dakikayı da içeriyor. Sonraki eğitimlerde bilgisayar uyanık tutuldu.

Kapanış kontrollerinde bulunanlar:

5. **Karşılaştırma şekilde durdu:** İlk karşılaştırma ayarında 9 yöntem vardı. Şekiller bir yöntemi bir renkle çiziyor ve renk paleti 8 renkten oluşuyor, bu yüzden koşu şekillere gelince durdu. "KF, fixed gain K0" bu karşılaştırmadan çıkarıldı (commit `55c1c12`). K₀ aynı setlerde `results/runs/2026-12-04_compare_gru_v2` içinde ölçülü ve deterministik olduğu için orada aynı sonucu veriyor. Ayar testi artık yöntem sayısını da denetliyor.
6. **Kapsam %99'du:** Hiçbir test, ölçütsüz bir dönüş zamanı taramasını (transformer'ınki böyle), transformer'sız ve taramasız bir kazanç analizini, tarama ayarlarının hata denetimlerini ya da kazanç şekillerinin seçeneksiz çizimini koşmuyordu. Bunlar için testler eklendi. Kazanç analizinde hep doğru olan bir koşul kaldırıldı: yalnızca öğrenilen kazançlar analiz edildiği için her yöntemin bir model dosyası var. Kapsam %100 oldu (commit `1d31e6e`).
7. **Dört hatayı testler yakalamıyordu (bozma denemesi):**
   - **Dikkat ölçeği:** Eski testler, kodun iki yolunu (birleşik çekirdek ve açık yazılmış dikkat) birbiriyle ve kodun kendi ölçeğini kullanan bir başvuruyla karşılaştırıyordu. Ölçek yanlış olsa da hepsi aynı yanlışı yapıyordu. Yeni test, kodlayıcı katmanını aynı ağırlıklarla torch'un kendi çok başlı dikkatiyle (`nn.MultiheadAttention`) karşılaştırıyor; ölçeği ve başlıklara bölmeyi bağımsız bir kod denetliyor.
   - **Kaydedicinin ilk katmanı:** Test yalnızca son katmana bakıyordu. Son katman tek sorgu hesapladığı için orada en yeni ile en eski sorgu aynı. Test artık ilk katmanı da, o katmanın tek başına koştuğu bir kopyayla karşılaştırıyor.
   - **Zamanlama kontrolünün iki parçası:** v1 verisi kontrolü birden çok yerden bozduğu için, tek bir parçanın silinmesi sonucu değiştirmiyordu. Yeni test iki yapay set kuruyor; her biri yalnızca bir parçayı bozuyor. Hafızasız bacaklar ama her iz düz başlıyor: yalnızca pay denetimi kalıyor. Ortalamalar doğru ama bacaklar ancak sürelerinin yarısından sonra bitebiliyor: yalnızca bitme oranı denetimi kalıyor. Bir üçüncü test, hafızasız bacaklarla kontrolün geçtiğini gösteriyor.
   - Kodda hata çıkmadı; yalnızca testler eksikti.

## Sonraki fazlar için notlar

- **Faz 5, şekillerde yöntem sayısı:** RQ1 tablosunda yarışan yöntemler; düşük, yüksek ve en iyi q'lu Kalman filtresi, IMM, GRU'nun ve transformer'ın üçer tohumu ve üst sınır referansı olacak. Toplam 8'den fazla. Bir şekil en çok 8 renk taşıyor (5. madde). Şekillerde tohum grupları tek çizgi olarak çizilmeli (ortalama, istenirse en küçük–en büyük bandıyla) ya da şekiller bölünmeli. Kazanç analizi grupları zaten böyle çiziyor. Hangisi seçilirse analiz planında, test setlerine bakmadan yazılmalı.
- **Faz 5, süreler:** Transformer'ın 30.000 izlik bir eğitimi, üçü GPU'yu paylaşırken 10–11,5 saat sürdü. 60.000 izlik bir eğitim yaklaşık iki katı sürer. GRU v2'nin bir eğitimi işlemcide, üçü aynı anda koşarken, uyku hariç yaklaşık 105–110 dakika sürdü. GRU'lar işlemcide, transformer'lar GPU'da aynı anda koşabilir.
- **Faz 5, pencere uzunluğu:** Arama kayıtlarında d = 64, 2 katmanda L = 8, 16 ve 32 var (172,3, 171,4 ve 169,3 m). Plandaki "L'nin etkisi" analizi bunları kullanabilir; yeni eğitim gerekmez.
- **Faz 5, çalışma süresi:** Bu fazın karşılaştırma ve tarama koşularında, işlemcide, adım başına süreler şöyle: transformer 451–652 µs, GRU 198–397 µs, IMM 489–722 µs, Kalman filtresi 27–77 µs. Faz 2'de görüldüğü gibi bu sayılar koşudan koşuya %35'e kadar değişiyor; yalnızca kaba bir gösterge.
- **Rapor için:** Transformer, IMM'i her ölçütte geçiyor (RQ1). Ama GRU'yu geçmiyor: doğrulamada 1–2 m, Test-E'de 1–4 m geride. Fark en çok dönüş sonrasında. Kazanç analizi buna bir açıklama öneriyor: transformer dönüşten sonra kazancını daha yavaş indiriyor. Bu, raporda "farkın nereden geldiği" analizi olarak yer alabilir.
