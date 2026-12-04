# Transformer-Based Kalman Gain for Maneuvering Aircraft Tracking

ELEC 642 Machine Learning for Signal Processing dersi projesi: Manevra yapan uçak takibinde Kalman kazancını bir transformer ile öğrenmek. Önerilen yöntem; GRU'lu KalmanNet, klasik Kalman filtresi ve IMM ile karşılaştırılacak.

- Proje planı (fazlar, kararlar, kod mimarisi): [PLAN.md](PLAN.md)
- Proje bağlamı ve çalışma kuralları: [CLAUDE.md](CLAUDE.md)
- Bağlayıcı proje tanımı: [öneri PDF'i](docs/oneri/ELEC642_Project_Proposal_Ayberk_Yalcinsoy.pdf)
- Kavramların sade tanımları: [docs/kavramlar.md](docs/kavramlar.md)
- Sentetik veri setinin anlatımı: [docs/veri_karti.md](docs/veri_karti.md)
- Yöntemlerin nasıl ölçüldüğü: [docs/olcutler.md](docs/olcutler.md)
- Bütün deney koşularının listesi: [results/LOG.md](results/LOG.md)

**Durum:** Faz 0 (hazırlık), Faz 1 (sentetik veri seti), Faz 2 (klasik yöntemler ve değerlendirme altyapısı) ve Faz 3 (öğrenilen kazanç çerçevesi ve GRU'lu KalmanNet) yapıldı. Sıradaki: Faz 4 (transformer tabanlı kazanç); önce eğitim verisinin yeni sürümü (v2), çünkü Faz 3'teki GRU, v1 verisinde dönüşlerin zamanlamasını öğrendi. Faz notları: [docs/notlar/](docs/notlar/).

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

## Testler

```powershell
.venv\Scripts\python -m pytest
```

Testler bu bilgisayarda yaklaşık 1 dakika sürer. Aralarında önerideki Tablo 1'i yeniden üreten regresyon testi de var.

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

Ayarlar `configs/preliminary.yaml` dosyasındadır. Önerideki sayıları üreten özgün betik de saklanıyor: `scripts/preliminary/on_simulasyon.py`.

## Klasör yapısı

```
PLAN.md  README.md  CLAUDE.md  pyproject.toml  LICENSE
configs/                 deney ve veri ayarları (YAML)
src/kalman_tracking/     projenin Python paketi
  models/                hareket ve ölçüm modelleri
  simulation/            yörünge üreteçleri (sabit senaryo, rastgele manevralar) ve radar
  datasets/              sentetik setler: üretim, etiketler, dosya biçimi, manifest, kontroller
  filters/               Kalman filtresi, IMM, mod geçişleri, iki nokta başlatma
  evaluation/            ölçütler, evre maskeleri, bootstrap, hizalanmış eğriler, çalışma süresi, NEES
  experiments/           ayar dosyasından nesne kurma; veri, ayar arama, eğitim ve değerlendirme akışları
  visualization/         şekiller
  learned/               öğrenilen kazançlı filtre, öznitelikler, ağlar (GRU), eğitim döngüsü, kayıtlı modeller
  realdata/              sonraki fazlarda dolacak
scripts/                 komut satırı betikleri
  preliminary/           önerideki özgün betikler (Tablo 1, Şekil 1)
tests/                   birim ve regresyon testleri
results/                 data/: veri seti kontrolleri; runs/: deney koşuları; LOG.md: koşu listesi
docs/                    öneri, sunum, kavramlar, veri kartı, ölçüt tanımları, faz notları
```

Üretilen veri (`data/`) ve eğitilmiş modeller (`checkpoints/`) depoya girmez; kodla yeniden üretilir.

## Lisans

MIT. Bkz. [LICENSE](LICENSE).
