# Transformer-Based Kalman Gain for Maneuvering Aircraft Tracking

ELEC 642 Machine Learning for Signal Processing dersi projesi: Manevra yapan uçak takibinde Kalman kazancını bir transformer ile öğrenmek. Önerilen yöntem; GRU'lu KalmanNet, klasik Kalman filtresi ve IMM ile karşılaştırıldı.

- Final raporu (İngilizce): [docs/rapor/ELEC642_Final_Report_Ayberk_Yalcinsoy.pdf](docs/rapor/ELEC642_Final_Report_Ayberk_Yalcinsoy.pdf)
- Final sunumu: [İngilizce](docs/sunum/final/ELEC642_Final_Presentation_EN.pptx), [Türkçe](docs/sunum/final/ELEC642_Final_Sunum_TR.pptx); slayt slayt konuşma metni: [İngilizce](docs/sunum/final/ELEC642_Final_Speaker_Script_EN.pdf), [Türkçe](docs/sunum/final/ELEC642_Final_Konusma_Metni_TR.pdf); olası sorular ve cevapları: [docs/sunum/final/ELEC642_Final_Soru_Cevap.pdf](docs/sunum/final/ELEC642_Final_Soru_Cevap.pdf)

- Proje planı (fazlar, kararlar, kod mimarisi): [PLAN.md](PLAN.md)
- Proje bağlamı ve çalışma kuralları: [CLAUDE.md](CLAUDE.md)
- Bağlayıcı proje tanımı: [öneri PDF'i](docs/oneri/ELEC642_Project_Proposal_Ayberk_Yalcinsoy.pdf)
- Kavramların sade tanımları: [docs/kavramlar.md](docs/kavramlar.md)
- Sentetik veri setinin anlatımı: [docs/veri_karti.md](docs/veri_karti.md)
- Yöntemlerin nasıl ölçüldüğü: [docs/olcutler.md](docs/olcutler.md)
- Bütün deney koşularının listesi: [results/LOG.md](results/LOG.md)

**Durum:** Faz 0 (hazırlık), Faz 1 (sentetik veri seti), Faz 2 (klasik yöntemler ve değerlendirme altyapısı), Faz 3 (öğrenilen kazanç çerçevesi ve GRU'lu KalmanNet), Faz 4 (veri v2 ve transformer tabanlı kazanç), Faz 5 (ana deneyler), Faz 6 (gerçek uçuş verisiyle test), Faz 7 (menzil + açı ölçümü), Faz 6'nın adsb.lol eki ve Faz 8 (rapor ve final sunumu) yapıldı; bütün fazlar bitti. Faz notları: [docs/notlar/](docs/notlar/).

## Kurulum

Python 3.12 veya üstü gerekir. Komutlar proje klasöründe çalıştırılır.

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cu132
.venv\Scripts\python -m pip install -e ".[dev]"
```

Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cu132
.venv/bin/python -m pip install -e ".[dev]"
```

Üçüncü satır PyTorch'un NVIDIA ekran kartı sürümünü (CUDA 13.2) kurar ve yaklaşık 2 GB indirir. Ekran kartı yoksa bu satır atlanır; son satır PyTorch'u kendisi kurar. Paket sürümleri `pyproject.toml` içinde sabittir. `[dev]` eki pytest'i ve FilterPy'ı da kurar; FilterPy yalnızca testlerde, Kalman filtremizi ve IMM'imizi bağımsız bir kaynakla karşılaştırmak için kullanılır.

Windows'ta proje klasörünün tam yolu 100 karakteri geçmemeli. PyTorch çok uzun dosya yolları içerir; yol uzarsa Windows'un 260 karakterlik sınırı aşılır ve üçüncü satır "No such file or directory" hatasıyla durur.

## Yeniden üretme

Bütün koşu kayıtları (`results/runs/`) depodadır. Rapordaki ve slaytlardaki her sayı bu kayıtlardan bir betikle doldurulur; bu yüzden rapor, sunum ve soru-cevap, veri ya da model olmadan, temiz bir kopyada tek komutla yeniden üretilir:

```powershell
.venv\Scripts\python scripts/build_report.py
.venv\Scripts\python scripts/build_slides.py
```

Kayıtların kendisini sıfırdan üretmek için zincir şudur (her adımın ayrıntısı aşağıdaki bölümlerde):

1. Veri, tek komutla ve bayt bayt aynı: `scripts/generate_data.py --config configs/datasets_v2.yaml` (menzil + açı için `datasets_v2_rb.yaml`). Gerçek veri için Faz 6'nın adımları.
2. Klasik yöntemlerin ayarı: `scripts/tune_baselines.py` (seçilen ayarlar `configs/` altında yazılı; yeniden koşmak gerekmez).
3. Ağların eğitimi: `scripts/train.py --config configs/train_<ağ>_v2_<boyut>.yaml --seed N`, tohum 1, 2, 3. En uzun adım budur: GPU'da bir transformer eğitimi bir güne kadar sürer. Eğitilmiş modeller depoya girmez.
4. Ana deneyler tek komutla: `scripts/run_phase5.py --final` (10–12 dakika); Faz 6 ve 7'nin koşuları kendi bölümlerinde.
5. Rapor ve sunum: yukarıdaki iki komut.

Ön simülasyon (önerideki Tablo 1) eğitim gerektirmez: `scripts/run_preliminary.py --json results/preliminary/table1.json`.

## Testler

```powershell
.venv\Scripts\python -m pytest
```

Testler bu bilgisayarda yaklaşık 2 dakika sürer. Aralarında önerideki Tablo 1'i yeniden üreten regresyon testi de var.

## Veri seti

Verinin iki sürümü var. v1, Faz 1–3'ün verisidir; Faz 4'ten itibaren v2 kullanılır. İkisi yalnızca dönüşlerin zamanlamasında ve rastgele tohumlarda ayrılır: v2'de geçen süre, dönüşün ne zaman başlayacağını ya da biteceğini ele vermez.

```powershell
.venv\Scripts\python scripts/generate_data.py --config configs/datasets_v2.yaml
.venv\Scripts\python scripts/check_data.py --config configs/datasets_v2.yaml
```

İlk komut v2'nin dokuz setini `data/synthetic/v2/` altına üretir: 44.800 iz, 396 MB; bu bilgisayarda yaklaşık 15 saniye sürer. Manifesti de (`data/manifest.json`) yazar. İkinci komut bütün kontrolleri koşar (yaklaşık 95 saniye) ve sonuçlarla şekilleri `results/data/v2/` altına yazar. Ayarlar `configs/datasets_v2.yaml` dosyasındadır.

v1 için aynı komutlar `--config` olmadan koşulur (ayarlar `configs/datasets.yaml`):

```powershell
.venv\Scripts\python scripts/generate_data.py
.venv\Scripts\python scripts/check_data.py
```

v1 setleri `data/synthetic/v1/` altına üretilir: 44.800 iz, 395 MB; bu bilgisayarda yaklaşık 20 saniye sürer. Kontroller yaklaşık 95 saniye sürer ve sonuçları `results/data/` altına yazar. Faz 1–3'ün kayıtları bu setlerle yeniden üretilir.

İki sürümde de 10.000 iz iki kez yer alıyor: 30.000 izlik eğitim seti `train_30k`'nın ilk 10.000 izi, `train` setinin aynısı. Manifest iki sürüm için ortaktır. Dosyalar her seferinde bayt bayt aynı üretilir. Setlerin anlatımı, dağılımları, kontrol sonuçları ve SHA-256 özetleri [veri kartında](docs/veri_karti.md).

## Taban yöntemler (Faz 2)

```powershell
.venv\Scripts\python scripts/tune_baselines.py
.venv\Scripts\python scripts/evaluate.py --config configs/baselines.yaml
```

İlk komut, Kalman filtresinin q değerini ve IMM'in ayarlarını doğrulama setinde arar (`configs/tuning.yaml`; bu bilgisayarda yaklaşık 15 dakika). Seçilen ayarlar `configs/baselines.yaml` dosyasına yazılmıştır; ilk komutu yeniden koşmak gerekmez. İkinci komut taban tablosunu üretir: yöntemler doğrulama setinde ve Test-E'de ölçülür (yaklaşık 20 saniye). İkisi de önce veri setinin üretilmiş olmasını ister.

Her koşu `results/runs/<tarih>_<ad>/` altına kendi klasörünü yazar: kullanılan ayarlar, kodun git commit'i, veri dosyalarının SHA-256 özetleri, ölçütler (`metrics.json`), CSV tabloları, şekiller ve bir özet (`summary.md`). `results/LOG.md` dosyasına da bir satır eklenir. Ölçütlerin tanımı [docs/olcutler.md](docs/olcutler.md) dosyasında.

Test-A, B, C ve D'ye yalnızca Faz 5'te bakılır; `scripts/evaluate.py` bu setleri `--final` bayrağı olmadan çalıştırmaz.

## Öğrenilen kazanç: GRU (Faz 3)

```powershell
.venv\Scripts\python scripts/check_learning.py
.venv\Scripts\python scripts/search.py --config configs/search_gru.yaml
.venv\Scripts\python scripts/train.py --config configs/train_gru.yaml --seed 1
.venv\Scripts\python scripts/evaluate.py --config configs/compare_gru.yaml
```

- `check_learning.py`: Eğitim kodunun öğrenip öğrenemediğini gerçek veride sınayan küçük kontroller (`configs/learning_checks.yaml`; yaklaşık 10 dakika). Kontroller, kaydedildikleri ayarda kalır: 64 birimlik GRU ve ilk 10.000 eğitim izi.
- `search.py`: GRU'nun ayar araması: 8 ayar, her biri bir tohumla; üç eğitim aynı anda. Bu bilgisayarda 6,5 saat sürdü. Seçilen ayar `configs/train_gru.yaml` dosyasına yazılmıştır; aramayı yeniden koşmak gerekmez.
- `train.py`: Seçilen ayarı bir tohumla eğitir. Model `checkpoints/<tarih>_gru_30k_seed<N>/` altına, kayıt `results/runs/` altına yazılır. Üç tohum (1, 2, 3) aynı anda koşunca her biri 121–131 dakika sürdü.
- `evaluate.py`: Üç tohumu klasik yöntemlerle doğrulama setinde ve Test-E'de karşılaştırır (`configs/compare_gru.yaml`; yaklaşık 15 saniye). Bu dosya modelleri, eğitildikleri günün tarihini taşıyan yollarla bulur; eğitim başka bir gün yeniden yapılırsa yollar düzeltilmelidir.

Eğitimler işlemcide, 3 iş parçacığıyla koşar; bu modellerde GPU işlemciden yavaş. Aynı tohum, aynı bilgisayarda aynı ağırlıkları verir. Eğitilmiş modeller depoya girmez.

## Veri v2'de transformer ve GRU (Faz 4)

```powershell
.venv\Scripts\python scripts/tune_baselines.py --config configs/tuning_v2.yaml
.venv\Scripts\python scripts/evaluate.py --config configs/baselines_v2.yaml
.venv\Scripts\python scripts/search.py --config configs/search_gru_v2.yaml
.venv\Scripts\python scripts/train.py --config configs/train_gru_v2.yaml --seed 1
.venv\Scripts\python scripts/check_learning.py --config configs/learning_checks_transformer.yaml
.venv\Scripts\python scripts/search.py --config configs/search_transformer_v2.yaml
.venv\Scripts\python scripts/train.py --config configs/train_transformer_v2.yaml --seed 1
.venv\Scripts\python scripts/evaluate.py --config configs/compare_transformer_v2.yaml
.venv\Scripts\python scripts/sweep_turn_start.py --config configs/sweep_transformer_v2.yaml
.venv\Scripts\python scripts/analyze_gain.py --config configs/gain_analysis_v2.yaml
```

- İlk iki komut, Kalman filtresini ve IMM'i v2'nin doğrulama setinde yeniden ayarlar ve taban tablosunu üretir.
- Sonraki iki komut GRU'nun aramasını ve seçilen ayarın eğitimini v2'de yeniden yapar. Arama 6 saat sürdü; üç tohum aynı anda koşunca her biri yaklaşık 2 saat sürdü.
- `check_learning.py`: transformer için öğrenme kontrolleri (GPU'da yaklaşık 76 dakika). Kontroller, kaydedildikleri pencerede (L = 16) kalır.
- `search.py`: transformer'ın ayar araması: 8 ayar, her biri bir tohumla; aynı anda işlemcide 3, GPU'da 4 eğitim. Bu bilgisayarda 15,5 saat sürdü. Seçilen ayar (son 32 adımın penceresi, model boyutu 64, 2 katman) `configs/train_transformer_v2.yaml` dosyasına yazılmıştır.
- `train.py`: transformer GPU'da eğitilir. Üç tohum aynı anda koşunca her biri 10–11,5 saat sürdü. Model `checkpoints/<tarih>_transformer_v2_30k_seed<N>/` altına yazılır.
- `evaluate.py`: transformer'ın ve GRU'nun üçer tohumunu klasik yöntemlerle doğrulama setinde ve Test-E'de karşılaştırır (yaklaşık 40 saniye).
- `sweep_turn_start.py`: Test-E'nin dönüşünü 40–140 s'ye kaydırarak aynı modelleri ölçer (yaklaşık 1,5 dakika).
- `analyze_gain.py`: Test-E'de kazancın zaman içindeki değişimi ve transformer'ın dikkat ağırlıkları (yaklaşık 30 saniye).

Karşılaştırma, tarama ve analiz ayarları modelleri eğitildikleri günün tarihini taşıyan yollarla bulur; eğitim başka bir gün yeniden yapılırsa yollar düzeltilmelidir. Aynı tohum, aynı bilgisayarda ve aynı cihazda aynı ağırlıkları verir.

## Ana deneyler (Faz 5)

RQ3 (veri ihtiyacı) için GRU ve transformer 1.000, 3.000, 10.000 ve 60.000 izle de eğitilir; 30.000 izlik modeller Faz 4'ünkilerdir. Her boyut üç tohumla (1, 2, 3) eğitilir:

```powershell
.venv\Scripts\python scripts/train.py --config configs/train_gru_v2_1k.yaml --seed 1
.venv\Scripts\python scripts/train.py --config configs/train_transformer_v2_60k.yaml --seed 1
.venv\Scripts\python scripts/train.py --config configs/train_transformer_v2_direct.yaml --seed 1
```

- `train_gru_v2_<boyut>.yaml` ve `train_transformer_v2_<boyut>.yaml` (boyut 1k, 3k, 10k, 60k): ana ayar dosyasının (`base:`) aynısı; yalnızca eğitim izlerinin sayısı ve koşunun adı farklı. Küçük setler `train_30k`'nın ilk izleridir. 60.000 izlik set `train_60k`'dır; ilk 30.000 izi `train_30k`'nın aynısıdır.
- `train_transformer_v2_direct.yaml`: ablasyon. Transformer, K₀ olmadan kazancın tamamını öğrenir (K = ΔK); başka her şey ana ayarın aynısıdır.
- GRU'lar işlemcide, transformer'lar GPU'da eğitilir. 60.000 izle bir GRU eğitimi 3–4 saat, bir transformer eğitimi (GPU'da üç eğitim aynı anda) 22–26 saat sürdü.

Eğitimler bitince bütün Faz 5 koşuları tek komutla yapılır (bu bilgisayarda 10–12 dakika):

```powershell
.venv\Scripts\python scripts/run_phase5.py --final
```

Komut altı koşuyu sırayla yapar; her birinin ayarı `configs/` altında, kaydı `results/runs/` altındadır:

1. `select_size_v2.yaml`: 30.000 ve 60.000 izlik modeller doğrulama setinde; ana tablolara girecek boyut buradan seçilir (karar 19).
2. `final_v2.yaml`: Ana koşu. Klasik yöntemler, seçilen boyuttaki GRU ve transformer (üçer tohum) ve üst sınır (her dönüşü bilen Kalman filtresi) Test-A, B, C, D ve E'de.
3. `rq3_v2.yaml`: Her eğitim boyutu (1.000–60.000 iz) doğrulama setinde ve Test-A'da; IMM'i geçmek için gereken en küçük boyut.
4. `ablation_v2.yaml`: K₀'lı ve K₀'sız transformer.
5. `sweep_v2_60k.yaml`: Test-E'nin dönüşü 40–140 s'ye kaydırılarak.
6. `error_analysis_v2.yaml`: Test-A'da her yöntemin en kötü 10 izi ve ortak özellikleri.

Test-A, B, C ve D yalnızca `--final` bayrağıyla koşulur. Karşılaştırma kuralları test setlerinden önce [docs/analiz_plani.md](docs/analiz_plani.md) dosyasına yazıldı. Sonuçlar ve bitti ölçütlerinin kontrolü: [docs/notlar/faz-5.md](docs/notlar/faz-5.md).

## Gerçek uçuş verisiyle test (Faz 6)

Gerçek veri, `traffic` 2.13 kütüphanesiyle gelen örnek ADS-B uçuşlarıdır; hesap ve indirme gerekmez. `traffic` pandas 3 ile açılmadığı için ayrı bir ortama kurulur:

```powershell
python -m venv .venv-real
.venv-real\Scripts\python -m pip install -r requirements-real.txt
.venv-real\Scripts\python scripts/export_traffic_samples.py
.venv\Scripts\python scripts/build_real_data.py
```

- `export_traffic_samples.py`, örnek uçuşların ham noktalarını `data/real/raw/traffic_samples.npz` dosyasına yazar.
- `build_real_data.py`, ana ortamda çalışır (ayarlar `configs/realdata.yaml`). Noktaları temizler, yerel metreye çevirir, yumuşatır ve 300 s'lik kesitlere böler. Dönüşleri yön değişiminden etiketler ve sentetik setlerdeki radar gürültüsünü ekler.
- Dört set çıkar: `real_test` (284 kesit), `real_test_slow` (195, 100 m/s'den yavaş), `real_validation` (161) ve `real_train` (54). Setler farklı günlerden gelir. Kontroller ve karşılaştırma şekilleri `results/data/real/` altına yazılır.

Koşular (sırası `docs/analiz_plani_faz6.md` dosyasında):

```powershell
.venv\Scripts\python scripts/evaluate.py --config configs/real_validation_v2.yaml
.venv\Scripts\python scripts/train.py --config configs/finetune_gru_v2_real.yaml --seed 1
.venv\Scripts\python scripts/tune_baselines.py --config configs/tuning_real.yaml
.venv\Scripts\python scripts/evaluate.py --config configs/real_test_v2.yaml --final
.venv\Scripts\python scripts/analyze_speed_change.py --config configs/speed_change_real.yaml --final
```

1. `real_validation_v2.yaml`: Faz 5'in yöntemleri gerçek doğrulama günlerinde. "Belirgin kötüleşme" eşiği bu koşuya uygulanır.
2. Eşik aşıldı. İnce ayar için iki ağ, her tohum kendi 60.000 izlik modelinden başlayarak gerçek eğitim kesitleriyle kısa bir ek eğitim alır (`finetune_{gru,transformer}_v2_real.yaml`, tohum 1, 2, 3). Kalman filtresi ve 7 modlu IMM gerçek doğrulamada yeniden ayarlanır.
3. `real_test_v2.yaml`: Yalnızca sentetik veriyle eğitilen yöntemler ve gerçek veriye uyarlananlar, gerçek testte bir kez.
4. `speed_change_real.yaml`: Hatanın kesit içindeki yer hızı değişimine göre dağılımı (test sonrası analiz).

Sonuçlar ve bitti ölçütlerinin kontrolü: [docs/notlar/faz-6.md](docs/notlar/faz-6.md).

### Ek: adsb.lol günleri

Faz 6'nın ince ayarı 54 kesitle yapılmıştı. Ekte ağlar olağan trafikten çok daha fazla kesitle ince ayar alır ve hiç bakılmamış yeni bir günde test edilir. Veri, adsb.lol açık arşivinden dört gündür (`github.com/adsblol/globe_history_2026`, ODbL 1.0): eğitim 2026-11-18 ve 2026-11-25, doğrulama 2026-12-02, test 2026-12-09. Paris çevresinden (200 km) 7.059, 3.311 ve 3.290 kesit çıkıyor. Kurallar veriden önce yazıldı: [docs/analiz_plani_faz6_ek.md](docs/analiz_plani_faz6_ek.md).

Her günün iki parçası `gh release download v<YYYY.MM.DD>-planes-readsb-prod-0 -R adsblol/globe_history_2026 -D data/real/raw/adsblol/<gün>` ile indirilir (dört gün 14,3 GB). Parçaların boyutları ve SHA-256 özetleri `configs/realdata_adsblol.yaml` içinde; ayıklama betiği önce bunları denetler.

```powershell
.venv\Scripts\python -I scripts/extract_adsblol.py
.venv\Scripts\python scripts/build_real_data.py --config configs/realdata_adsblol.yaml
.venv\Scripts\python scripts/tune_baselines.py --config configs/tuning_adsb.yaml
.venv\Scripts\python scripts/train.py --config configs/finetune_gru_v2_adsb.yaml --seed 1
.venv\Scripts\python scripts/train.py --config configs/finetune_transformer_v2_adsb.yaml --seed 1
.venv\Scripts\python scripts/evaluate.py --config configs/adsb_validation_v2.yaml
.venv\Scripts\python scripts/evaluate.py --config configs/adsb_test_v2.yaml --final
.venv\Scripts\python scripts/analyze_speed_change.py --config configs/speed_change_adsb.yaml --final
```

- `extract_adsblol.py`, arşivi diske açmadan okur ve bölgedeki ADS-B noktalarını gün başına bir dosyaya yazar (`data/real/raw/adsblol/paris_<gün>.npz`). Büyük parçalar bundan sonra silinebilir. `-I` bayrağı, indirilen veriyle aynı klasörden hiçbir Python dosyasının yüklenmemesi için.
- Eğitimler tohum 1, 2 ve 3 ile koşulur; her tohum kendi 60.000 izlik modelinden başlar.
- `adsb_test_v2.yaml` üç grubu yan yana skorlar: yalnızca sentetik veriyle eğitilenler, Faz 6'da uyarlananlar ve bu ekte uyarlananlar.

Sonuçlar ve bitti ölçütlerinin kontrolü: [docs/notlar/faz-6-ek.md](docs/notlar/faz-6-ek.md).

## Menzil + açı ölçümü (Faz 7)

Önerinin 2. aşaması: Radar orijinde, menzil (σ = 100 m) ve açı (σ = 0,2°) ölçüyor. İzler v2'ninkiler; yalnızca ölçüm farklı (veri sürümü `v2_rb`). Klasik yöntemler EKF'dir. Öğrenilen filtrelerde ölçüm fonksiyonu h(x) yapıda kalır; ağ, radar yönünde ve ona dik yönde menzile göre ayarlanan sabit bir kazanca (K₀) düzeltme verir.

```powershell
.venv\Scripts\python scripts/generate_data.py --config configs/datasets_v2_rb.yaml
.venv\Scripts\python scripts/check_data.py --config configs/datasets_v2_rb.yaml
.venv\Scripts\python scripts/tune_baselines.py --config configs/tuning_v2_rb.yaml
.venv\Scripts\python scripts/evaluate.py --config configs/upper_bound_v2_rb.yaml
.venv\Scripts\python scripts/train.py --config configs/train_gru_v2_rb.yaml --seed 1
.venv\Scripts\python scripts/train.py --config configs/train_transformer_v2_rb.yaml --seed 1
.venv\Scripts\python scripts/evaluate.py --config configs/validation_v2_rb.yaml
.venv\Scripts\python scripts/evaluate.py --config configs/final_v2_rb.yaml --final
.venv\Scripts\python scripts/analyze_speed_change.py --config configs/closest_approach_v2_rb.yaml --final
```

1. Veri ve kontrolleri (`results/data/v2_rb/`).
2. En iyi q'lu EKF ve 7 modlu IMM doğrulamada aranır; üst sınırın süreç gürültüsü doğrulamada seçilir.
3. GRU ve transformer 60.000 izle, tohum 1, 2 ve 3 (GRU işlemcide, bir eğitim 5–5,5 saat; transformer GPU'da, üçü aynı anda yaklaşık 34 saat).
4. `validation_v2_rb.yaml`: Bütün yöntemler ve eğitimden önceki filtre (K₀) doğrulamada.
5. `final_v2_rb.yaml`: Ana koşu, Test-A'dan E'ye, bir kez (sırası ve kuralları `docs/analiz_plani_faz7.md`).
6. `closest_approach_v2_rb.yaml`: Test-A'da hatanın, izin radara en yakın geçişine göre dağılımı.

Sonuçlar ve bitti ölçütlerinin kontrolü: [docs/notlar/faz-7.md](docs/notlar/faz-7.md).

## Rapor ve sunum (Faz 8)

```powershell
.venv\Scripts\python scripts/build_report.py
.venv\Scripts\python scripts/build_slides.py
```

- `build_report.py` iki belgeyi üretir (`configs/report.yaml`, `documents`): İngilizce final raporu (`docs/rapor/report.html` → PDF) ve Türkçe soru-cevap (`docs/sunum/final/soru_cevap.html` → PDF). Kaynak HTML'deki `{{...}}` yer tutucuları koşu kayıtlarından doldurulur; bilinmeyen bir koşu, yöntem ya da alan derlemeyi durdurur. PDF'i Edge ya da Chrome başsız modda basar; listedeki bir tarayıcı PDF yazamazsa (ör. Edge'in bir güncellemesi kurulmayı beklerken) sıradaki denenir. Doldurulan her sayı, yer tutucusuyla birlikte bir CSV'ye yazılır (`docs/rapor/numbers.csv`).
- `build_slides.py` iki PowerPoint sunumu üretir: İngilizce ve Türkçe, 10 dakikalık konuşma için 12 slayt. Slaytların metni iki dilde, konuşmacı notlarıyla birlikte `docs/sunum/final/slides.yaml` içinde; sayılar raporla aynı kayıtlardan dolar. Türkçe sunumda sayılar ondalık virgülle yazılır. `python-pptx` gerekir (`[dev]` eki kurar).
- Her sunum için bir de konuşma metni PDF'i yazılır: Her sayfada bir slaytın resmi ve üzerinde ne söyleneceği (konuşmacı notları), kapakta slayt başına tahmini süre (`slides.yaml`, `narration`). Slayt resimlerini PowerPoint verir (`scripts/export_slide_images.ps1`); PowerPoint yoksa `--no-images` resimsiz yazar, `--no-narration` konuşma metnini atlar.
- Veri slaydının şekli (simüle ve gerçek izlerden örnekler) ayrı bir betikle çizilir: `.venv\Scripts\python scripts/plot_data_figure.py` (`configs/report.yaml`, `slides.data_figure`; setler `data/` altında olmalı). Çıktısı `docs/sunum/final/figures/data_{en,tr}.png`.
- Doldurulmuş HTML'ler `build/` klasörlerine yazılır ve depoya girmez.

## Ön simülasyon (önerideki Tablo 1)

```powershell
.venv\Scripts\python scripts/run_preliminary.py
```

Beklenen çıktı (300 Monte Carlo denemesi; konum RMSE'si metre; sütunlar dönüş öncesi, dönüşte, dönüş sonrası):

```
Position RMSE (m), 300 Monte Carlo runs
Filter             Before turn      In turn   After turn
KF, low q                  111         1226         1009
KF, high q                 189          254          194
IMM, 2 CV modes            138          252          172

KF, low q: peak error 1777 m, 60 s after the start of the turn; it recovers 78 s after the end of the turn (step RMSE below 167 m).
```

Ayarlar `configs/preliminary.yaml` dosyasındadır. `--json results/preliminary/table1.json` ile sonuç bir JSON dosyasına da yazılır; final raporu Tablo 1'in sayılarını oradan okur. Önerideki sayıları üreten özgün betik de saklanıyor: `scripts/preliminary/on_simulasyon.py`.

## Klasör yapısı

```
PLAN.md  README.md  CLAUDE.md  pyproject.toml  LICENSE
configs/                 deney ve veri ayarları (YAML)
src/kalman_tracking/     projenin Python paketi
  models/                hareket ve ölçüm modelleri
  simulation/            yörünge üreteçleri (sabit senaryo, rastgele ve hafızasız manevralar) ve radar
  datasets/              sentetik setler: üretim, etiketler, dosya biçimi, manifest, kontroller
  filters/               Kalman filtresi, IMM, mod geçişleri, iki nokta başlatma
  evaluation/            ölçütler, evre maskeleri, bootstrap, hizalanmış eğriler, çalışma süresi, NEES
  experiments/           ayar dosyasından nesne kurma; veri, ayar arama, eğitim, değerlendirme,
                         dönüş zamanı taraması ve kazanç analizi akışları
  visualization/         şekiller
  learned/               öğrenilen kazançlı filtre, öznitelikler, ağlar (GRU, transformer), dikkat
                         kaydedici, eğitim döngüsü, kayıtlı modeller
  realdata/              gerçek ADS-B işlem hattı: temizleme, koordinat, yumuşatma, kesitler, dönüşler
  report/                rapor ve sunum: yer tutucuların koşu kayıtlarından doldurulması, PDF, slaytlar
scripts/                 komut satırı betikleri
  preliminary/           önerideki özgün betikler (Tablo 1, Şekil 1)
tests/                   birim ve regresyon testleri
results/                 data/: veri seti kontrolleri; runs/: deney koşuları; LOG.md: koşu listesi
docs/                    öneri, sunum, kavramlar, veri kartı, ölçüt tanımları, faz notları
  rapor/                 final raporunun kaynağı (HTML, CSS) ve PDF'i
  sunum/final/           final sunumu (slayt metni, PPTX), soru-cevap
```

Üretilen veri (`data/`) ve eğitilmiş modeller (`checkpoints/`) depoya girmez; kodla yeniden üretilir.

## Lisans

MIT. Bkz. [LICENSE](LICENSE).
