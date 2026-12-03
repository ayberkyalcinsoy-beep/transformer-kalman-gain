# transformer-kalman-tracking

ELEC 642 Machine Learning for Signal Processing dersi projesi: Manevra yapan uçak takibinde Kalman kazancını bir transformer ile öğrenmek. Önerilen yöntem; GRU'lu KalmanNet, klasik Kalman filtresi ve IMM ile karşılaştırılacak.

- Proje planı (fazlar, kararlar, kod mimarisi): [PLAN.md](PLAN.md)
- Proje bağlamı ve çalışma kuralları: [CLAUDE.md](CLAUDE.md)
- Bağlayıcı proje tanımı: [öneri PDF'i](docs/oneri/ELEC642_Project_Proposal_Ayberk_Yalcinsoy.pdf)
- Kavramların sade tanımları: [docs/kavramlar.md](docs/kavramlar.md)
- Sentetik veri setinin anlatımı: [docs/veri_karti.md](docs/veri_karti.md)
- Yöntemlerin nasıl ölçüldüğü: [docs/olcutler.md](docs/olcutler.md)
- Bütün deney koşularının listesi: [results/LOG.md](results/LOG.md)

**Durum:** Faz 0 (hazırlık), Faz 1 (sentetik veri seti) ve Faz 2 (klasik yöntemler ve değerlendirme altyapısı) yapıldı. Sıradaki: Faz 3 (öğrenilen kazanç çerçevesi ve GRU'lu KalmanNet). Faz notları: [docs/notlar/](docs/notlar/).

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

Testler bu bilgisayarda yaklaşık 20 saniye sürer. Aralarında önerideki Tablo 1'i yeniden üreten regresyon testi de var.

## Veri seti

```powershell
.venv\Scripts\python scripts/generate_data.py
.venv\Scripts\python scripts/check_data.py
```

İlk komut sekiz sentetik seti `data/synthetic/v1/` altına üretir: 14.800 iz, 129 MB, birkaç saniye. Manifesti de (`data/manifest.json`) yazar. İkinci komut bütün kontrolleri koşar (yaklaşık 40 saniye) ve sonuçlarla şekilleri `results/data/` altına yazar. Ayarlar `configs/datasets.yaml` dosyasındadır.

Dosyalar her seferinde bayt bayt aynı üretilir. Setlerin anlatımı, dağılımları, kontrol sonuçları ve SHA-256 özetleri [veri kartında](docs/veri_karti.md).

## Taban yöntemler (Faz 2)

```powershell
.venv\Scripts\python scripts/tune_baselines.py
.venv\Scripts\python scripts/evaluate.py --config configs/baselines.yaml
```

İlk komut, Kalman filtresinin q değerini ve IMM'in ayarlarını doğrulama setinde arar (`configs/tuning.yaml`; bu bilgisayarda yaklaşık 15 dakika). Seçilen ayarlar `configs/baselines.yaml` dosyasına yazılmıştır; ilk komutu yeniden koşmak gerekmez. İkinci komut taban tablosunu üretir: yöntemler doğrulama setinde ve Test-E'de ölçülür (yaklaşık 20 saniye). İkisi de önce veri setinin üretilmiş olmasını ister.

Her koşu `results/runs/<tarih>_<ad>/` altına kendi klasörünü yazar: kullanılan ayarlar, kodun git commit'i, veri dosyalarının SHA-256 özetleri, ölçütler (`metrics.json`), CSV tabloları, şekiller ve bir özet (`summary.md`). `results/LOG.md` dosyasına da bir satır eklenir. Ölçütlerin tanımı [docs/olcutler.md](docs/olcutler.md) dosyasında.

Test-A, B, C ve D'ye yalnızca Faz 5'te bakılır; `scripts/evaluate.py` bu setleri `--final` bayrağı olmadan çalıştırmaz.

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
  experiments/           ayar dosyasından nesne kurma; veri, ayar arama ve değerlendirme akışları
  visualization/         şekiller
  learned/ realdata/     sonraki fazlarda dolacak
scripts/                 komut satırı betikleri
  preliminary/           önerideki özgün betikler (Tablo 1, Şekil 1)
tests/                   birim ve regresyon testleri
results/                 data/: veri seti kontrolleri; runs/: deney koşuları; LOG.md: koşu listesi
docs/                    öneri, sunum, kavramlar, veri kartı, ölçüt tanımları, faz notları
```

Üretilen veri (`data/`) ve eğitilmiş modeller (`checkpoints/`) depoya girmez; kodla yeniden üretilir.

## Lisans

MIT. Bkz. [LICENSE](LICENSE).
