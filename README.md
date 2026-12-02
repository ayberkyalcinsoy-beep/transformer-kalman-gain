# transformer-kalman-tracking

ELEC 642 Machine Learning for Signal Processing dersi projesi: Manevra yapan uçak takibinde Kalman kazancını bir transformer ile öğrenmek. Önerilen yöntem; GRU'lu KalmanNet, klasik Kalman filtresi ve IMM ile karşılaştırılacak.

- Proje planı (fazlar, kararlar, kod mimarisi): [PLAN.md](PLAN.md)
- Proje bağlamı ve çalışma kuralları: [CLAUDE.md](CLAUDE.md)
- Bağlayıcı proje tanımı: [öneri PDF'i](docs/oneri/ELEC642_Project_Proposal_Ayberk_Yalcinsoy.pdf)
- Kavramların sade tanımları: [docs/kavramlar.md](docs/kavramlar.md)

**Durum:** Faz 0 (hazırlık) yapıldı. Sıradaki: Faz 1 (sentetik veri seti).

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

Üçüncü satır PyTorch'un NVIDIA ekran kartı sürümünü (CUDA 13.2) kurar ve yaklaşık 2 GB indirir. Ekran kartı yoksa bu satır atlanır; son satır PyTorch'u kendisi kurar. Paket sürümleri `pyproject.toml` içinde sabittir.

Windows'ta proje klasörünün tam yolu 100 karakteri geçmemeli. PyTorch çok uzun dosya yolları içerir; yol uzarsa Windows'un 260 karakterlik sınırı aşılır ve üçüncü satır "No such file or directory" hatasıyla durur.

## Testler

```powershell
.venv\Scripts\python -m pytest
```

Testler birkaç saniye sürer. Aralarında önerideki Tablo 1'i yeniden üreten regresyon testi de var.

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
configs/                 deney ayarları (YAML)
src/kalman_tracking/     projenin Python paketi
  models/                hareket ve ölçüm modelleri
  simulation/            yörünge üreteci ve radar
  filters/               Kalman filtresi ve IMM
  evaluation/            ölçütler ve evre maskeleri
  experiments/           ayar dosyasından nesne kurma, deney koşucuları
  datasets/ learned/ realdata/ visualization/    sonraki fazlarda dolacak
scripts/                 komut satırı betikleri
  preliminary/           önerideki özgün betikler (Tablo 1, Şekil 1)
tests/                   birim ve regresyon testleri
results/                 tablolar ve şekiller
docs/                    öneri, sunum, kavramlar, faz notları
```

Üretilen veri (`data/`) ve eğitilmiş modeller (`checkpoints/`) depoya girmez; kodla yeniden üretilir.

## Lisans

MIT. Bkz. [LICENSE](LICENSE).
