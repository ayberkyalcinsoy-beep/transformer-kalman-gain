# Faz 2 notu: Klasik yöntemler ve değerlendirme altyapısı

- **Tarih:** 3 Aralık 2026
- **Plandaki yeri:** `PLAN.md`, "Faz 2 — Klasik yöntemler ve değerlendirme altyapısı"
- **Git etiketi:** `faz-2`
- **Sonuç:** Bitti ölçütü sağlandı. Doğrulama setinde ayarlı IMM'in (7 mod) genel RMSE'si 188 m; düşük q'lu Kalman filtresi 1.485 m, yüksek q'lu 260 m. İki fark da anlamlı: eşleştirilmiş farkların %95 güven aralığı sıfırı içermiyor. Taban tablosu ve ayar araması tek komutla üretiliyor; temiz bir kopyada aynı sonuçları verdi.

## Ne yapıldı

- **Koordineli dönüş (CT) modeli:** `models/motion.py` içindeki `CoordinatedTurn`. Dönüş hızı modelde sabit ve biliniyor; pozitif hız sola dönüş, simülatördeki gibi. Dönüş hızı sıfırken model sabit hız (CV) modelinin aynısı.
- **Filtreler (`filters/`):**
  - `base.py`: Kovaryans da veren tahminciler için `GaussianEstimator` arayüzü. Kalman filtresi ve IMM bundan türüyor; öğrenilen filtreler yalnızca `StateEstimator` arayüzünü uygulayacak.
  - `imm.py`: IMM artık birleşik kovaryansı ve her adımdaki mod olasılıklarını da veriyor. Tahmin hesabı değişmedi; Tablo 1 aynen çıkıyor.
  - `markov.py`: Mod geçiş olasılıkları, her modun ortalama kalış süresinden ve bir mod bitince hangi moda geçileceğinden hesaplanıyor (sürekli zamanlı Markov zinciri). Başlangıç mod olasılıkları zincirin durağan dağılımı; yani zincirin uzun vadede her modda geçirdiği zaman payı.
  - `initialization.py`: İki nokta başlatma ve belirsizliği (konum σ², hız 2σ²/T², ortak terim σ²/T).
  - `tracker.py`: Bir tahminciyi başlatma kuralıyla birleştiren `Tracker`. Bütün yöntemler bunun içinden koşuyor; böylece hepsi aynı şekilde başlıyor.
- **Değerlendirme (`evaluation/`):**
  - `bootstrap.py`: İzler üzerinde bootstrap, %95 güven aralıkları ve eşleştirilmiş farklar.
  - `curves.py`: Dönüşün başına ve sonuna hizalanmış RMSE eğrileri.
  - `runtime.py`: Adım başına çalışma süresi.
  - `consistency.py`: NEES.
  - `phases.py`: Evre etiketlerinden ölçüm maskeleri.
- **Deney akışı (`experiments/`):**
  - `evaluate.py`: Bir sette yöntemleri ölçer: rastgele setlerde evre RMSE'si, NEES ve hizalanmış eğriler; Test-E'de pencere RMSE'si, tepe hata ve toparlanma süresi.
  - `pipeline.py`: Bir deney ayar dosyasını uçtan uca koşar. Test-A, B, C ve D'yi yalnızca `--final` bayrağıyla açar. Her veri dosyasını, okumadan önce manifestteki SHA-256 özetiyle karşılaştırır.
  - `runs.py` ve `reporting.py`: Koşu kaydı (`results/runs/<tarih>_<ad>/`), sonuç günlüğü (`results/LOG.md`), CSV tabloları ve özet.
  - `tuning.py`: Doğrulama setinde ayar araması.
- **Şekiller:** `visualization/evaluation.py`; ortak renkler ve yazı biçimi `visualization/style.py` içinde. Veri kartı şekilleri de aynı stile geçti.
- **Komutlar:**
  - `scripts/tune_baselines.py`: Ayar araması (`configs/tuning.yaml`).
  - `scripts/evaluate.py`: Bir deney ayar dosyasındaki yöntemleri ölçer (`configs/baselines.yaml`).
- **Ayar dosyaları:** `configs/evaluation.yaml` (ölçüm ayarları), `configs/tuning.yaml` (arama ızgaraları), `configs/baselines.yaml` (taban tablosunun yöntemleri).
- **Ölçüt tanımları:** `docs/olcutler.md`, deneylerden önce yazıldı.
- **Testler:** 147 testten 247 teste çıkıldı. Yeni test dosyaları:
  - `test_filterpy_reference.py`: Kalman filtremiz ve IMM'imiz, aynı girdilerle FilterPy'ın sonucunu veriyor.
  - `test_coordinated_turn.py`, `test_markov.py`, `test_initialization.py`: CT modeli, mod geçiş zinciri, iki nokta başlatma ve `Tracker`.
  - `test_evaluation_tools.py`: Ölçütler, bootstrap, hizalanmış eğriler, çalışma süresi, NEES.
  - `test_evaluation_pipeline.py`: Küçük üretilmiş setlerle uçtan uca değerlendirme ve ayar araması. Kilitli test setleri, değişmiş ya da eksik veri dosyaları ve hatalı ayar dosyaları da deneniyor.
  - `test_reporting.py`: Özet tablolar, CSV dosyaları ve şekiller.
  - `test_tuning.py`, `test_runs.py`: Koordinat araması ve koşu kaydı.
  - `test_experiment_configs.py`: Depodaki ayar dosyaları kurulabiliyor; ayarlı yöntemler, ayar koşusunun seçtikleriyle aynı.
  - `test_imm.py` ve `test_factory.py` genişletildi. Modları aynı olan IMM, tek Kalman filtresiyle aynı tahmini ve kovaryansı veriyor; dönüşte dönüş modları öne geçiyor.
  - `test_manifest.py`'a bir test eklendi: bir koşunun çıktıları, sonraki koşuların kodunu "değişmiş" göstermiyor.

## Neden böyle yapıldı

- **CT modunda dönüş hızı sabit:** Dönüş hızını da tahmin eden bir model doğrusal olmaz ve EKF ister. Sabit hızlı CT modları doğrusal kalır, her mod bir Kalman filtresi olur; hız farkını süreç gürültüsü karşılar. Sola ve sağa dönüş için ayrı modlar var. Kaç farklı hız gerektiği aramayla seçildi.
- **Mod geçişi ortalama kalış süresinden:** Geçiş olasılıkları adım başına değil saniye cinsinden tanımlandı. Bunun iki faydası var:
  - Parametreler fiziksel anlamlı: "bir dönüş ortalama 20 s sürer" gibi.
  - Aynı zincir her ölçüm aralığında geçerli. T = 4 s'deki geçiş matrisi, T = 2 s'dekinin karesi; Test-D için (Faz 5) ayrı ayar gerekmiyor.
- **Başlangıç mod olasılıkları durağan dağılımdan:** Elle seçilecek bir sayı daha olmuyor. Etkisi zaten ilk birkaç adımla sınırlı ve bu adımlar oturma süresinde.
- **Koordinat araması:** IMM'in ızgarasında 3 modda 24.300, 5 modda 97.200, 7 modda 226.800 ayar var. Bir ayarın doğrulama setinde denenmesi ortalama 1,25 s sürdü (684 ayar, 14 dakika). Tam tarama 3 modda saatler, 7 modda günler alırdı. Koordinat aramasında ayarlar sırayla, biri değişirken ötekiler sabit tutularak taranır; hiçbir tek değişiklik sonucu iyileştirmeyene kadar sürer. Yerel bir en iyiye takılma riskine karşı her mod sayısı için üç ayrı başlangıç noktası denendi. Sonunda en iyi ayarın bütün tek değişiklikli komşuları da kaydedildi (`imm_neighbours.csv`): sonucun her ayara ne kadar duyarlı olduğu oradan görülüyor.
- **Bootstrap izler üzerinde:** Bir izin ardışık adımlarındaki hatalar birbirine bağlı; filtre bir hatayı birkaç adım taşır. Adımları bağımsız saymak, güven aralıklarını olduğundan dar gösterirdi. Bu yüzden yeniden örneklenen birim iz (Test-E'de koşu).
- **Aralık sınırları ara değersiz:** Güven aralığının sınırları bootstrap değerlerinin kendisinden seçiliyor, iki değer arasından ara değer hesaplanmıyor. Böylece "toparlanmadı" (sonsuz) çıkan örneklemler de hesaba girebiliyor.
- **Toparlanma eşiği bütün yöntemlerde aynı:** Eşik, doğrulamada en iyi q'lu Kalman filtresinin Test-E'deki dönüş öncesi RMSE'sinin 1,5 katı. Ön simülasyonda her filtre kendi eşiğini kullanıyordu; gürültülü bir filtre gevşek eşik alıyordu.
- **Test setleri kilitli, veri dosyaları denetleniyor:** Test setine yanlışlıkla bakılmasın ve yanlış veriyle sonuç üretilmesin diye.
- **Koşu kaydı:** Her koşu, kullandığı ayarları, kodun git commit'ini ve veri dosyalarının SHA-256 özetlerini yazıyor. Rapordaki her sayı bir koşuya bağlanabiliyor.

## Ne çıktı

Bu bölümdeki her sayı iki koşudan geliyor. İkisi de kaydedilmemiş değişiklik olmayan bir commit'le koşuldu:

- Ayar araması: `results/runs/2026-12-03_tuning_2` (commit `e6885e4`).
- Taban tablosu: `results/runs/2026-12-03_baselines_2` (commit `03d11db`).

RMSE'ler metre cinsinden. Köşeli parantezdeki aralık, %95 bootstrap güven aralığı.

### Ayar araması (doğrulama seti, 1.000 iz)

**Kalman filtresi:** Süreç gürültüsü, ivmenin standart sapması σa ile veriliyor; q bundan hesaplanıyor. σa için 0,1 ile 30 m/s² arasında 31 değer denendi. En iyisi 11,6 m/s²: genel RMSE 234,0 m; düzde 215,9, dönüşte 254,8, dönüş sonrasında 227,0 m.

**IMM:** Üç mod bankası arandı. Her bankada arama üç ayrı başlangıç noktasından yapıldı; üçü de aynı ayara vardı.

| Banka | CV gürültüsü σa | CT gürültüsü σa | Dönüş hızları | Ortalama kalış: CV / CT | Dönüş bitince |
|---|---|---|---|---|---|
| 3 mod | 0,002 m/s² | 2,0 m/s² | ±4,0 °/s | 80 s / 20 s | yalnızca CV'ye |
| 5 mod | 0,002 m/s² | 1,0 m/s² | ±2,5 ve ±4,5 °/s | 80 s / 20 s | yalnızca CV'ye |
| 7 mod | 0,002 m/s² | 1,0 m/s² | ±2,0, ±3,5 ve ±4,5 °/s | 80 s / 40 s | yalnızca CV'ye |

| Banka | Genel | Düz | Dönüş | Dönüş sonrası |
|---|---|---|---|---|
| 3 mod | 193,5 | 161,4 | 215,9 | 199,4 |
| 5 mod | 189,9 | 159,5 | 212,1 | 194,3 |
| 7 mod | 188,0 | 157,4 | 206,9 | 197,2 |

Toplam 684 ayar denendi: Kalman filtresi için 31, IMM için 653. Arama bu bilgisayarda 14 dakika sürdü. En düşük RMSE 7 modlu bankada; taban tablosuna üç banka da girdi.

Aramadan çıkanlar:

- **CV gürültüsü ızgaranın alt ucunda, ama orada bir düzlük var:**
  - İlk koşuda (`2026-12-03_tuning`) iki banka da ızgaranın o zamanki alt ucunu, 0,02'yi seçti. Izgara 0,002'ye kadar genişletildi ve yine en alttaki değer seçildi.
  - 7 modlu bankada 0,002 ile 0,1 arasındaki fark yalnızca 0,02 m (187,977 ve 187,998 m). Fark 0,5'te 0,5 m'ye, 1,0'da 1,8 m'ye çıkıyor.
  - Sebep: Simülasyondaki düz bölümler kusursuz doğrular. CV modunun gürültüsü küçüldükçe sonuç iyileşiyor, ama bir noktadan sonra değişmiyor.
  - Seçim kuralı (en düşük RMSE) değiştirilmedi. Gerçek uçuşlar kusursuz doğru olmadığı için Faz 6'ya bir not düşüldü.
- **Mod sayısı:** Dönüş hızı sayısını artırmanın kazancı küçülüyor: 3 moddan 5 moda geçmek 3,6 m, 5'ten 7'ye geçmek 1,9 m kazandırdı. Çalışma süresi ise mod sayısıyla artıyor. Bu yüzden 7 modda durulmasına karar verildi; 9 modlu banka denenmedi.
- **Duyarlılık:** `imm_neighbours.csv`, en iyi ayardan tek bir ayar değişince ne olduğunu gösteriyor. 7 modlu bankada:
  - CV'de ortalama kalış süresi, düz uçuş ile dönüş arasındaki dengeyi kuruyor. 80 s'den 160 s'ye çıkınca düzdeki hata 157'den 149 m'ye iniyor, dönüşteki hata 207'den 213 m'ye çıkıyor. 40 s'ye inince bunun tersi oluyor. 10 s'de genel RMSE 205 m.
  - Dönüş bitince her moda geçebilmek (`uniform`) genel RMSE'yi 193 m'ye çıkarıyor; dönüş sonrasındaki hata 197'den 212 m'ye yükseliyor. Dönüş modunun yalnızca CV'ye dönmesi daha iyi.
  - Bir dönüş hızını ızgarada bir adım kaydırmak genel RMSE'yi 0,1 ile 3,6 m arasında artırıyor.

### Taban tablosu: doğrulama seti (1.000 iz)

Komut: `scripts/evaluate.py --config configs/baselines.yaml`. NEES sütunu, oturma süresi dışındaki bütün adımların ortalaması. Çalışma süresi mikrosaniye/adım.

| Yöntem | Genel | Düz | Dönüş | Dönüş sonrası | NEES | µs/adım |
|---|---|---|---|---|---|---|
| KF, low q (σa 0,5) | 1.485 [1.451, 1.517] | 806 [778, 835] | 1.481 [1.445, 1.513] | 2.052 [2.009, 2.092] | 1.181 | 25 |
| KF, high q (σa 6,0) | 260 [257, 263] | 189 [188, 191] | 318 [314, 323] | 251 [247, 254] | 6,33 | 24 |
| KF, best q (σa 11,6) | 234 [233, 235] | 216 [215, 217] | 255 [253, 257] | 227 [225, 229] | 2,96 | 23 |
| IMM, 2 CV modes (proposal) | 237 [235, 240] | 162 [160, 164] | 295 [291, 298] | 232 [230, 235] | 6,42 | 102 |
| IMM, CV + CT (3 modes) | 194 [192, 195] | 161 [160, 163] | 216 [214, 218] | 199 [197, 201] | 3,97 | 155 |
| IMM, CV + CT (5 modes) | 190 [188, 191] | 159 [158, 161] | 212 [210, 214] | 194 [192, 196] | 4,08 | 287 |
| IMM, CV + CT (7 modes) | 188 [187, 189] | 157 [156, 159] | 207 [205, 209] | 197 [195, 199] | 4,12 | 519 |

Yöntem adları sonuç dosyalarındaki gibi bırakıldı. Eşleştirilmiş farklar, yani aynı izlerde birinci yöntemin RMSE'si eksi ikincininki:

| Karşılaştırma | Genel | Düz | Dönüş | Dönüş sonrası |
|---|---|---|---|---|
| 7 mod − KF, low q | −1.297 [−1.328, −1.265] | −649 [−677, −621] | −1.274 [−1.306, −1.239] | −1.855 [−1.895, −1.812] |
| 7 mod − KF, high q | −72 [−74, −69] | −32 [−33, −31] | −112 [−116, −107] | −53 [−56, −50] |
| 7 mod − KF, best q | −46 [−47, −45] | −59 [−60, −57] | −48 [−50, −46] | −30 [−31, −28] |
| 7 mod − IMM, 2 CV modes | −49 [−51, −47] | −5 [−6, −4] | −88 [−91, −85] | −35 [−37, −33] |
| 5 mod − 3 mod | −4 [−4, −3] | −2 [−2, −2] | −4 [−5, −3] | −5 [−6, −4] |
| 7 mod − 5 mod | −2 [−2, −2] | −2 [−2, −2] | −5 [−6, −5] | +3 [+2, +4] |
| KF, best q − KF, high q | −26 [−28, −24] | +27 [+26, +27] | −64 [−67, −61] | −24 [−26, −21] |

### Taban tablosu: Test-E (300 koşu)

Test-E, önerideki senaryo: 110 m/s, dönüş 120. ile 180. saniyeler arasında, 3 °/s. Pencereler: dönüş öncesi 60–120 s, dönüşte 120–180 s, dönüş sonrası 180–270 s. Tepe anı dönüşün başından, toparlanma dönüşün bitişinden sayılıyor. Toparlanma eşiği bütün yöntemler için 326,7 m: "KF, best q"nun dönüş öncesi RMSE'si olan 217,8 m'nin 1,5 katı.

| Yöntem | Genel | Dönüş öncesi | Dönüşte | Dönüş sonrası | Tepe hata | Tepe anı | Toparlanma | µs/adım |
|---|---|---|---|---|---|---|---|---|
| KF, low q | 932 [929, 936] | 112 [109, 116] | 1.226 [1.221, 1.232] | 1.009 [1.005, 1.014] | 1.777 [1.769, 1.787] | 60 s | 64 s [62, 64] | 25 |
| KF, high q | 212 [210, 214] | 189 [186, 192] | 254 [249, 259] | 194 [192, 197] | 279 [275, 296] | 52 s | 2 s | 24 |
| KF, best q | 221 [219, 223] | 218 [215, 221] | 232 [228, 236] | 216 [214, 219] | 250 [246, 267] | 52 s | 2 s | 30 |
| IMM, 2 CV modes (proposal) | 190 [188, 193] | 139 [136, 143] | 252 [247, 256] | 172 [169, 175] | 336 [321, 351] | 18 s | 2 s | 107 |
| IMM, CV + CT (3 modes) | 171 [169, 173] | 147 [143, 150] | 205 [201, 209] | 160 [157, 163] | 265 [252, 280] | 18 s | 2 s | 167 |
| IMM, CV + CT (5 modes) | 170 [168, 172] | 144 [141, 148] | 209 [205, 213] | 158 [155, 160] | 267 [254, 282] | 18 s | 2 s | 397 |
| IMM, CV + CT (7 modes) | 165 [163, 167] | 140 [136, 143] | 198 [194, 202] | 157 [154, 160] | 262 [251, 277] | 16 s | 2 s | 568 |

Toparlanmada "2 s" en küçük değer: eğri dönüş bitince zaten eşiğin altında. Bu satırların aralığı da [2, 2].

| Karşılaştırma | Genel | Dönüş öncesi | Dönüşte | Dönüş sonrası |
|---|---|---|---|---|
| 7 mod − KF, low q | −767 [−771, −764] | +27 [+25, +30] | −1.028 [−1.034, −1.023] | −852 [−857, −848] |
| 7 mod − KF, high q | −47 [−48, −45] | −50 [−52, −48] | −56 [−60, −52] | −37 [−39, −35] |
| 7 mod − KF, best q | −56 [−58, −55] | −78 [−81, −76] | −34 [−37, −31] | −59 [−61, −57] |
| 7 mod − IMM, 2 CV modes | −25 [−27, −24] | +0 [−1, +2], anlamsız | −54 [−57, −51] | −15 [−17, −13] |
| 5 mod − 3 mod | −0 [−1, +1], anlamsız | −3 [−3, −3] | +4 [+2, +6] | −2 [−4, −1] |
| 7 mod − 5 mod | −5 [−6, −4] | −4 [−5, −4] | −11 [−13, −9] | −1 [−2, +0], anlamsız |
| KF, best q − KF, high q | +10 [+9, +10] | +29 [+28, +29] | −22 [−24, −20] | +22 [+21, +23] |

"Anlamsız": aralık sıfırı içeriyor, yani fark şansla açıklanabilir.

### Tablo 1 ile karşılaştırma

Test-E, ön simülasyonun 300 koşusunu aynı gürültüyle tekrar ediyor. Yöntemler Faz 2'nin kurallarıyla koşulunca:

| | Tablo 1 (öneri) | Test-E (Faz 2) |
|---|---|---|
| KF, low q: dönüş öncesi / dönüşte / dönüş sonrası | 111 / 1.226 / 1.009 | 112 / 1.226 / 1.009 |
| KF, high q | 189 / 254 / 194 | 189 / 254 / 194 |
| IMM, 2 CV modes | 138 / 252 / 172 | 139 / 252 / 172 |
| KF, low q: tepe hata | 1.777 m, dönüşün sonunda | 1.777 m, dönüşün sonunda |
| KF, low q: toparlanma | 78 s | 64 s |

Farkların iki sebebi var:

- **Başlatma:** Tablo 1'de filtreler gerçek durumdan başlıyordu, Faz 2'de ilk iki ölçümden başlıyor. Fark yalnızca gürültüsü düşük, yani eski ölçümleri uzun süre hatırlayan iki filtrede görülüyor. Dönüş öncesi penceresinde 1,1 m, dönüşte ve sonrasında 0,1 m'nin altında. Yüksek q'lu Kalman filtresinin sayıları virgülden sonra üç haneye kadar aynı.
- **Toparlanma:** Tablo 1'de eşik her filtrenin kendi dönüş öncesi hatasının 1,5 katıydı; düşük q için 167 m. Eğrinin eşiğin altına ilk indiği an alınıyordu. Faz 2'de eşik bütün yöntemler için aynı (326,7 m) ve eğri art arda 3 adım altında kalmalı. Eşik yükseldiği için süre 78 s'den 64 s'ye indi.

Eski başlatmayla Tablo 1 hâlâ birebir çıkıyor: bunu `tests/test_preliminary_regression.py` her test koşusunda denetliyor.

### Gözlemler

1. **Dönüş modları dönüşte fark yaratıyor:** Doğrulamanın dönüş evresinde 7 modlu IMM 207 m. Önerideki 2 CV modlu IMM 295 m, yüksek q'lu Kalman filtresi 318 m. CT modu dönüşün eğrisini modelin içinde taşıyor; CV modları dönüşü yalnızca gürültü olarak görebiliyor.
2. **Düz uçuşta da kazanç var:** 7 modlu IMM düzde 157 m, en iyi q'lu Kalman filtresi 216 m. Tek modlu filtre, dönüşleri izleyebilmek için q'yu yüksek tutmak zorunda; bu da düz uçuşta gürültülü tahmin demek. IMM düz uçuşta neredeyse gürültüsüz CV moduna yaslanabiliyor. Projenin çıkış noktasındaki ikilem tam olarak bu (`CLAUDE.md`, "Problem ve amaç").
3. **En iyi q senaryoya bağlı:** Doğrulamada en iyi q'lu filtre, yüksek q'lu filtreden genelde 26 m iyi. Test-E'de ise 10 m kötü. Sebep, dönüşlerin sertliği:
   - Test-E'deki dönüş yumuşak: 110 m/s × 3 °/s ≈ 5,8 m/s², yani 0,6 g.
   - Doğrulama setindeki dönüşler 2 g'ye (19,6 m/s²) kadar çıkıyor; bu yüzden orada daha yüksek q seçildi.
4. **NEES:** NEES, filtrenin kendi hesapladığı belirsizlik ile gerçek hatasının uyumunu ölçer. Bu projedeki 4 boyutlu durumda, uyumlu bir filtrede ortalaması 4'tür. 4'ün altı "filtre kendini olduğundan belirsiz sanıyor", üstü "olduğundan emin sanıyor" demek.
   - CT'li IMM'lerin genel ortalaması 4'e yakın: 3,97–4,12. Ama düzde 2,2 (temkinli), dönüşte 6,1–6,4 (fazla emin).
   - En iyi q'lu Kalman filtresi 2,96: q'su yüksek olduğu için düz uçuşta kendini olduğundan belirsiz sanıyor.
   - Düşük q'lu Kalman filtresi 1.181: dönüşte hatası, hesapladığı belirsizliğin çok üstünde.
5. **Toparlanma Test-E'de yalnızca düşük q'lu filtreyi ayırıyor:** Öteki bütün yöntemler dönüş bitince zaten ortak eşiğin altında. Faz 5'te öğrenilen filtreler dönüşte geride kalırsa bu ölçüt onları da ayırır.
6. **Tepe hata:** CT'li IMM'lerin tepesi dönüş başladıktan 16–18 s sonra geliyor (262–267 m): IMM'in dönüşü fark etmesi için geçen süre. 2 CV modlu IMM'in tepesi daha yüksek (336 m). Yüksek ve en iyi q'lu Kalman filtrelerinin tepesi dönüşün sonlarına doğru, 52. saniyede.
7. **Mod sayısı:** Doğrulamada 3'ten 5'e 4 m, 5'ten 7'ye 2 m kazanç var; ikisi de anlamlı ama küçük. Test-E'de 3 ile 5 mod arasında anlamlı fark yok.
8. **Çalışma süresi gürültülü:** Taban koşusu aynı ayarlarla iki kez yapıldı (sebebi aşağıda, "Kontrolde bulunanlar" bölümünde). Kalman filtresi adım başına 23–30 µs sürdü. IMM'de süre mod sayısıyla artıyor:
   - 2 mod: 102–107 µs
   - 3 mod: 154–167 µs
   - 5 mod: 287–397 µs
   - 7 mod: 472–568 µs

   Aynı yöntemin süresi iki koşu arasında %35'e kadar değişti; örneğin Test-E'de 5 mod için 295 ve 397 µs. Sıralama değişmiyor, ama sayılar kaba bir gösterge.

## Bitti ölçütlerinin kontrolü

| Ölçüt | Durum | Nasıl denetlendi |
|---|---|---|
| Ayarlı IMM, doğrulama setinde hem düşük hem yüksek q'lu Kalman filtresinden genel RMSE'de iyi | Sağlandı | 7 modlu IMM 188 m; düşük q'lu Kalman filtresi 1.485 m, yüksek q'lu 260 m. Eşleştirilmiş farklar −1.297 m [−1.328, −1.265] ve −72 m [−74, −69]; ikisinin de aralığı sıfırı içermiyor. 3 ve 5 modlu IMM'ler de (194 ve 190 m) iki filtreden iyi. |
| Sonuçlar tek komutla üretiliyor | Sağlandı | Taban tablosu tek komutla çıkıyor: `scripts/evaluate.py --config configs/baselines.yaml` (yaklaşık 20 s). Ayar araması da tek komut: `scripts/tune_baselines.py` (14 dakika). Temiz bir kopyada ikisi de yeniden koşuldu ve aynı sonuçları verdi. |

Plandaki işler tek tek:

| Plandaki madde | Durum ve yeri |
|---|---|
| Kalman filtresi; q doğrulamada aranır; raporda düşük, yüksek ve en iyi q | Yapıldı. 31 değerlik arama; tabloda üç sürüm: σa 0,5, 6,0 ve 11,6 m/s² |
| IMM: CV + sola ve sağa CT modları; mod sayısı, dönüş hızları, geçiş olasılıkları ve q doğrulamada aranır; önerideki 2 CV modlu IMM kalır | Yapıldı. 3, 5 ve 7 modlu bankalar, 653 ayar; 2 CV modlu IMM tabloda |
| Bütün filtreler ilk iki ölçümden başlar | Yapıldı. `filters/initialization.py`; her yöntem `Tracker` içinde koşuyor |
| Başlatmanın kovaryansı: σ², 2σ²/T², σ²/T | Yapıldı. `tests/test_initialization.py` kovaryansı formülle ve simüle izlerdeki gerçek hatayla karşılaştırıyor |
| Değerlendirme modülü: evre RMSE'si, tepe hata, toparlanma, çalışma süresi; CSV ve şekil | Yapıldı. `evaluation/`, `experiments/evaluate.py`, `experiments/reporting.py`; her koşuda `tables/*.csv` ve `figures/*.png` |
| Bootstrap ile %95 aralık; eşleştirilmiş karşılaştırma | Yapıldı. `evaluation/bootstrap.py`; izler üzerinde 2.000 yeniden örnekleme, tohum 642 |
| FilterPy ile karşılaştırma; ön simülasyon sayıları yeniden üretilir | Yapıldı. `tests/test_filterpy_reference.py` (Kalman filtresi ve IMM); `tests/test_preliminary_regression.py` |
| Tablo 1 notu | Yapıldı. Yukarıda, "Tablo 1 ile karşılaştırma" |
| Modları aynı olan IMM, tek Kalman filtresiyle aynı sonucu verir | Yapıldı. `tests/test_imm.py`: tahmin ve kovaryans |
| Üst sınır referansı (isteğe bağlı) | Yapılmadı. Sebebi "Sonraki fazlar için notlar" bölümünde |
| NEES (isteğe bağlı) | Yapıldı. `evaluation/consistency.py`; tablodaki NEES sütunu |
| Ölçüt tanımları deneylerden önce `docs/olcutler.md` dosyasında | Yapıldı. Dosya, ilk ayar koşusundan önceki commit'te (`37cade5`) yazıldı |
| Çıktılar: `filters/`, `evaluation/`, `docs/olcutler.md`, taban tablosu (doğrulama ve Test-E) | Yapıldı. Taban tablosu: `results/runs/2026-12-03_baselines_2` |

Faz 1 notunun Faz 2'ye bıraktığı sorular:

| Soru | Cevap |
|---|---|
| Test-D'de oturma süresi | Süreyle tanımlandı: 20 s. T = 2 s'de 10, T = 4 s'de 5 adım (`configs/evaluation.yaml`). `tests/test_evaluation_pipeline.py` bunu T = 4 s'lik küçük bir sette denetliyor. |
| İlk ölçüm t = T'de | Filtreler ilk iki ölçümden başlıyor; t = 0'daki gerçek durum yalnızca kontrol için. |
| Koşu kaydı | `experiments/runs.py`: `results/runs/` ve `results/LOG.md`. |
| Evre etiketleri | `evaluation/phases.py`, verideki `phases` etiketlerini kullanıyor. |

**Testler:** 247 testin hepsi geçiyor; bu bilgisayarda yaklaşık 20 s sürüyor. Test kapsamı %100: paketteki 2.509 çalıştırılabilir satırın ve 480 dalın hepsi testler sırasında en az bir kez çalışıyor. Dal, bir `if` ya da döngünün gidebileceği yollardan biri.

**Testler hatayı yakalıyor mu?** Kod 29 yerden bilerek ve geçici olarak bozuldu. Her bozulmadan sonra testler koşuldu, ardından kod eski hâline getirildi. Deneme, deponun ayrı bir kopyasında yapıldı; çalışma klasörüne dokunulmadı. Commit `03d11db` üzerinde yeniden yapıldı. Ondan sonraki tek kod değişikliğini (aşağıda, 10. madde) kendi testi denetliyor; bu test eski kodda başarısız oluyor.

| Bilerek yapılan hata | Yakalayan ilk test |
|---|---|
| CT modeli ters yöne dönüyor | `test_coordinated_turn`: dönen hedef kesin formülle taşınıyor |
| İki nokta başlatma: hız varyansı 2σ²/T² yerine σ²/T² | `test_factory`: CT modeli ve iki nokta başlatma kayıtlı |
| İki nokta başlatma: hız T'ye bölünmüyor | `test_initialization`: ilk iki adımın tahmini |
| `Tracker` ölçümleri bir adım kaydırıyor | `test_evaluation_pipeline`: ayar araması, değerlendirmeyle aynı puanı veriyor |
| IMM kovaryansında modların birbirinden uzaklığı yok | `test_filterpy_reference`: IMM, FilterPy ile aynı |
| IMM, modları karıştırırken geçiş matrisinin devriğini kullanıyor | `test_filterpy_reference` |
| IMM çıktısı, ölçümle güncellenmemiş mod olasılıklarıyla ağırlıklanıyor | `test_filterpy_reference` |
| Mod zinciri: expm(L·T) yerine birinci derece yaklaşım I + L·T | `test_factory`: kalış süreli IMM, ölçüm aralığına uyuyor |
| Mod zinciri: kalış süreleri satırlara değil sütunlara uygulanıyor | `test_factory` (aynı test) |
| Durağan dağılım yanlış denklemden (P p = p) çözülüyor | `test_factory` (aynı test) |
| IMM, durağan dağılım yerine eşit mod olasılıklarıyla başlıyor | `test_factory` (aynı test) |
| İki nokta başlatma her sette T = 2 s ile kuruluyor | `test_factory`: CT modeli ve iki nokta başlatma kayıtlı |
| Havuzlanmış RMSE yerine izlerin RMSE'lerinin ortalaması | `test_evaluation_pipeline`: ayar araması, değerlendirmeyle aynı puanı veriyor |
| Eşleştirilmiş fark, eşleşmeyen örneklemlerle hesaplanıyor | `test_evaluation_pipeline`: kovaryans vermeyen yöntem |
| Güven aralığı ara değer hesaplıyor (sonsuz örneklemlerle bozuluyor) | `test_evaluation_tools`: aralık sonsuz örneklemlere izin veriyor |
| Evre maskeleri oturma süresini dışarıda bırakmıyor | `test_evaluation_tools`: evre maskeleri |
| Hizalanmış eğriler oturma süresini dışarıda bırakmıyor | `test_evaluation_tools`: hizalanmış RMSE |
| NEES, P⁻¹ yerine P ile hesaplanıyor | `test_evaluation_tools`: uyumlu hatalarda NEES, durum boyutuna eşit |
| Çalışma süresi: ortanca yerine ortalama | `test_evaluation_tools`: ısınmadan sonra ortanca |
| Değerlendirmede t = 20 s'deki adım ölçüme giriyor | `test_evaluation_pipeline`: ayar araması, değerlendirmeyle aynı puanı veriyor |
| Ölçüm aralığı her sette 2 s sayılıyor | `test_evaluation_pipeline`: T = 4 s'lik set kendi aralığını kullanıyor |
| Toparlanma eşiği dönüş öncesinden değil, bütün izden hesaplanıyor | `test_evaluation_pipeline`: değerlendirme koşusu |
| Tepe hata oturma süresini de içine alıyor | `test_evaluation_pipeline`: değerlendirme koşusu |
| Karşılaştırma ters yönde: ikinci eksi birinci | `test_evaluation_pipeline`: değerlendirme koşusu |
| Kilitli test setleri `--final` olmadan ölçülüyor | `test_evaluation_pipeline`: kilitli setler |
| Veri dosyası manifestle karşılaştırılmıyor | `test_evaluation_pipeline`: veri dosyaları denetleniyor |
| Ayar aramasında t = 20 s'deki adım ölçüme giriyor | `test_evaluation_pipeline`: ayar araması, değerlendirmeyle aynı puanı veriyor |
| Koordinat araması başlangıç noktasından hiç ayrılmıyor | `test_tuning`: koordinat araması en küçüğü buluyor |
| IMM bankası: dönüş modu bitince CV'ye değil sıradaki moda geçiyor | `test_tuning`: sola ve sağa dönüş modları kuruluyor |

29 hatanın 29'u da yakalandı. Testler ilk başarısızlıkta durduruldu (`pytest -x`); tabloda her hata için başarısız olan ilk test var. İlk denemede 29 hatanın 26'sı yakalanmıştı. Kaçan üçü için test eklendi; ayrıntısı aşağıda, "Kontrolde bulunanlar" bölümünde.

**Temiz kopyada yeniden üretim:** Depo, commit `03d11db`'den boş bir klasöre klonlandı ve README'deki adımlarla kuruldu. Kurulum yaklaşık 5 dakika sürdü; sürümler: Python 3.12.10, PyTorch 2.15.0 (CUDA 13.2), numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, FilterPy 1.4.5. O kopyada:

- Veri sıfırdan üretildi: 8 dosyanın 8'i aynı SHA-256 özetini verdi.
- 246 testin hepsi geçti (10. maddedeki test henüz yoktu).
- Taban tablosu yeniden koşuldu. `metrics.json` içindeki 3.512 değerden yalnızca çalışma süreleri ve koşunun zamanı farklı çıktı.
- Ayar araması yeniden koşuldu (14,6 dakika). Seçilen ayarlar (`selected.yaml`), üç tablo ve `metrics.json` içindeki bütün sonuçlar birebir aynı. Farklı olan yalnızca koşu bilgileri: zaman, commit ve "kaydedilmemiş değişiklik" işareti. Bu işaretin neden yanlış konduğu aşağıda, 10. maddede.

**Kod düzeni:** Kullanılmayan import ve 100 karakteri aşan satır yok.

## Kontrolde bulunanlar ve yapılan düzeltmeler

1. **İki testin beklentisi yanlıştı:**
   - Modları aynı olan IMM'in kovaryans testi yalnızca bağıl tolerans kullanıyordu. Sıfır olması gereken terimler yuvarlama yüzünden 10⁻²⁷ mertebesinde çıkınca test başarısız oldu. Mutlak tolerans eklendi; Faz 1'deki 5. maddeyle aynı türden bir hata.
   - Durağan dağılım testinde beklenen değer yanlış yazılmıştı; düzeltildi. Kodun kendisi doğruydu. Durağan dağılımı yanlış denklemden çözen mutasyonu testler yakalıyor (yukarıdaki tablo).
2. **Güven aralığı sonsuz değerlerle bozuluyordu:** numpy'ın varsayılan yüzdelik hesabı iki değer arasında ara değer alıyor. "Toparlanmadı" (sonsuz) örneklemler girince aralık sınırı hesaplanamıyordu. Ara değer almayan `inverted_cdf` yöntemine geçildi; bir test bunu denetliyor.
3. **Koşu, commit bilgisini sonunda okuyordu:** Uzun bir ayar araması sürerken commit atılsaydı, koşu yanlış commit'e bağlanırdı. Artık bilgi koşunun başında okunuyor; değerlendirme koşusu da böyle.
4. **Testlerin yakalamadığı üç hata:** İlk mutasyon denemesinde 29 hatanın 26'sı yakalandı. Kaçan üçü:
   - Çalışma süresinde ortanca yerine ortalama. Testteki süreler (1, 3, 2) için ortalama ile ortanca aynıydı; testin süreleri değiştirildi.
   - Oturma süresini de içine alan tepe hata.
   - Ayar aramasında t = 20 s'deki adımın ölçüme girmesi. Artık bir test, ayar aramasının değerlendirmeyle birebir aynı puanı verdiğini denetliyor.

   Üçü için de test eklendi. Düzeltmelerden sonra 29'un 29'u yakalanıyor.
5. **Test edilmeyen satırlar:** Kapsam ölçümü paketin %98'inin çalıştığını gösterdi. Eksik yollar için test eklendi; iki yerde kod sadeleşti (ayar aramasının ilerleme mesajı ve `start_params`). Kapsam %100.
6. **Bazı şekiller okunmuyordu:**
   - q aramasının şeklinde eksenler doğrusaldı; en iyi değerin çevresi sıkışıyordu. İki eksen de logaritmik yapıldı.
   - Düşük q'lu Kalman filtresinin hatası 1.000 m'yi aşınca öteki eğriler ayırt edilemiyordu. Bir yöntem ötekilerin çok üstündeyse şekle yakınlaştırılmış ikinci bir panel ekleniyor.
7. **CV gürültüsü ızgaranın ucundaydı:** İlk ayar koşusunda iki banka da ızgaranın en küçük değerini seçti. Izgara genişletildi, 7 modlu banka eklendi ve arama yeniden yapıldı. Sonuç bir düzlük çıktı (yukarıda, "Ayar araması").
8. **Doğrulama şeklinde sütunlar birbirinden çok uzaktı:**
   - İlk taban koşusunun (`2026-12-03_baselines`) doğrulama şeklinde açıklama kutusu sol alt panele bağlıydı. Kutu panelden geniş olduğu için düzen motoru bütün sol sütunu genişletti; iki sütun arasında şeklin üçte biri kadar boşluk kaldı.
   - Açıklama kutusu bütün panellerin altına taşındı. Gerçek uzunlukta yöntem adlarıyla sütunlar arasındaki boşluğu ölçen bir test eklendi; eski kod bu testten geçemiyor.
   - Taban koşusu düzeltilmiş kodla yeniden yapıldı (`2026-12-03_baselines_2`). Çalışma süreleri dışında iki koşunun bütün sayıları aynı. İlk koşu da kayıtta duruyor.
9. **Çalışma süresi iki koşu arasında %35'e kadar değişti:** Sayılar yukarıda, "Gözlemler" bölümünün 8. maddesinde. Ölçüm tek bir izde, 20 tekrarın ortancası. `docs/olcutler.md` bu ölçütü zaten "yöntemleri birbirine göre karşılaştırır" diye sınırlıyor. Tanım değiştirilmedi; Faz 5 için not düşüldü.
10. **Arka arkaya iki koşudan ikincisi "kaydedilmemiş değişiklik var" diye işaretleniyordu:**
    - Temiz kopyada ayar araması, değerlendirme koşusunun hemen ardından yapıldı. Kodu değişmediği hâlde bu işareti aldı.
    - Sebep: Her koşu, git'in izlediği `results/LOG.md` dosyasına bir satır ekliyor; kontrol bu dosyayı da sayıyordu. Bu, Faz 1'deki 7. maddenin devamı.
    - Düzeltme: `results/` altındaki dosyalar artık kontrole girmiyor; bunlar kod değil, koşuların çıktısı. Kod, ayar dosyaları ve belgelerdeki değişiklikler sayılmaya devam ediyor.
    - Geçici bir git deposuyla yazılan test eski kodda başarısız oluyor. Düzeltmeden sonra temiz kopyada, `results/LOG.md` değişmişken bir değerlendirme koşusu yapıldı ve temiz kaydedildi; sayıları ana koşuyla aynı.
    - Ana klasördeki dört koşu bundan etkilenmedi; dördü de temiz kayıtlı.

## Sonraki fazlar için notlar

- **Faz 3:**
  - **K₀:** Karar 12'ye göre K₀, doğrulamada en iyi q'lu Kalman filtresinin oturmuş kazancı. Bu filtrenin σa'sı 11,6 m/s² (`configs/baselines.yaml`, "KF, best q").
  - **Bitti ölçütündeki çizgi:** GRU'lu KalmanNet'in geçmesi gereken filtre "KF, best q": doğrulamada genel RMSE 234 m [233, 235]. Asıl rakip ise 188 m'lik 7 modlu IMM.
  - **Kovaryans:** Öğrenilen filtreler yalnızca `StateEstimator` arayüzünü uygulayacak, kovaryans vermeyecek. Değerlendirme bu yöntemlerde NEES'i atlıyor; bunu bir test denetliyor.
  - **Başlatma:** Öğrenilen filtreler de `Tracker` içinde, ilk iki ölçümden başlayacak.
- **Faz 5:**
  - **Kilitli setler:** Test-A, B, C ve D yalnızca `--final` bayrağıyla açılıyor.
  - **Test-C:** Bütün filtreler her sette σ = 250 m varsayıyor (`configs/evaluation.yaml`, `filter_measurement_model`). Yani Test-C, filtrenin bilmediği bir gürültü değişikliğine dayanıklılığı ölçüyor; raporda böyle anlatılmalı.
  - **Test-D (T = 4 s):** Kalış süresiyle tanımlanan IMM'ler T'ye kendiliğinden uyuyor. Önerideki 2 CV modlu IMM'in geçiş matrisi ise adım başına ve T = 2 s için yazılmış; kod onu T = 4 s'de de aynen kullanır. Aynı anlamı korumak için T = 4 s'de matrisin karesi alınmalı. Karar Faz 5'te verilecek.
  - **Çalışma süresi:** Tek izde 20 tekrarın ortancası iki koşu arasında %35'e kadar oynadı. Tekrar sayısını artırmak ya da yöntemleri sırayla ve iç içe ölçmek düşünülebilir. Tanım değişirse önce `docs/olcutler.md` güncellenir.
  - **Toparlanma:** Test-E'de yalnızca dönüşte çok geride kalan bir yöntemi ayırıyor; öteki bütün taban yöntemler en küçük değeri (2 s) aldı.
- **Faz 6:** IMM'in CV modu neredeyse gürültüsüz (σa = 0,002 m/s²). Simülasyondaki kusursuz doğrular için en iyisi bu; ama gerçek uçuşlarda rüzgâr ve otopilot düzeltmeleri var. Gerçek veride IMM düz uçuşta fazla emin kalabilir. Gerekirse CV gürültüsüne bir alt sınır konacak ya da ayar, gerçek verinin ayrılmış bir kısmında yeniden yapılacak.
- **Üst sınır referansı (isteğe bağlıydı; yapılmadı):** Gerçek dönüş hızını her adımda bilen bir CT filtresi. Rastgele izlerde dönüşler ölçüm anlarının arasında başlıyor ve bitiyor (Faz 1 notu). O adımlarda tek bir dönüş hızı doğru olmuyor; adil bir üst sınır bu ara adımları da kesin modellemeli. Faz 5'te gerekirse eklenir.

## Bekleyenler

- OpenSky: Hesap açıldı. Veri erişimi Faz 6'da denetlenecek; hesaba giriş proje sahibinde. Giriş bilgileri depoya ve notlara yazılmaz.
