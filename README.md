# elec642-transformer-kalman-tracking

ELEC 642 Machine Learning for Signal Processing dersi projesi: Manevra yapan uçak takibinde Kalman kazancını bir transformer ile öğrenmek. Önerilen yöntem, GRU'lu KalmanNet, klasik Kalman filtresi ve IMM ile karşılaştırılacak.

Projenin tanımı, verilen kararlar ve çalışma kuralları `CLAUDE.md` dosyasında. Claude Code bu klasörde açıldığında o dosyayı proje talimatı olarak okur.

## Klasör yapısı

```
CLAUDE.md                     proje bağlamı, kararlar ve kurallar
docs/
  oneri/                      sisteme yüklenen İngilizce öneri PDF'i ve kaynak dosyaları
  odev/                       hocanın ödev metni
  sunum/                      Türkçe sunum (PDF), konuşma metni ve soru-cevap, sözlü anlatım metni
  sohbet_gecmisi.md           claude.ai sohbetinin tam dökümü
  proje_ozeti.md              karar verilen projenin özeti
  proje_amaci.md              amaç ve hedeflenen iyileştirmeler
  kavramlar.md                Kalman filtresi, IMM ve KalmanNet'in genel tanımları
src/preliminary/
  on_simulasyon.py            ön simülasyon (öneri PDF'indeki Tablo 1)
  figure1/                    öneri PDF'indeki Şekil 1'i üreten betikler
results/preliminary/          ön simülasyonun grafiği
```

## Ön simülasyonu çalıştırma

```bash
pip install numpy matplotlib
python3 src/preliminary/on_simulasyon.py
```

Beklenen çıktı (300 Monte Carlo denemesi, konum RMSE'si, metre):

| | Dönüş öncesi | Dönüşte | Dönüş sonrası |
|---|---|---|---|
| Kalman, düşük q | 111 | 1226 | 1009 |
| Kalman, yüksek q | 189 | 254 | 194 |
| IMM, 2 CV modu | 138 | 252 | 172 |

## Claude Code için ilk mesaj önerisi

> CLAUDE.md dosyasını, docs/oneri altındaki öneri PDF'ini ve docs/sohbet_gecmisi.md dosyasını oku. Ön simülasyonu çalıştırıp sayıları doğrula. Sonra projeyi incele, eksik veya riskli gördüğün noktaları söyle ve öneri PDF'indeki 8 haftalık plana göre kod yapısını ve ilk iki haftanın görevlerini öner. Kod yazmaya başlamadan önce planı benimle onayla.
