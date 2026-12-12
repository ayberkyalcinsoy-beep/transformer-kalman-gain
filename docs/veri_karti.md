# Veri kartı: sentetik iz setleri (sürüm v1, v2 ve v2_rb)

Veri kartı, bir veri setinin nasıl üretildiğini, içinde ne olduğunu, nasıl denetlendiğini ve sınırlarını anlatan belgedir. Bu kart, projenin eğitimde, doğrulamada ve testte kullandığı sentetik (simülasyonla üretilmiş) veriyi anlatır.

Verinin üç sürümü var. v1 ile v2 yalnızca dönüşlerin zamanlamasında ve rastgele tohumlarda ayrılıyor; v2_rb, v2'nin aynı izlerini menzil + açı ölçen bir radarla verir:

| Sürüm | Kullanıldığı fazlar | Ayar dosyası | Dönüşlerin zamanlaması |
|---|---|---|---|
| `v1` | Faz 1–3 | `configs/datasets.yaml` | İlk dönüş izin 30.–60. saniyesinde başlar. Dönüşler 10–60 s, aradaki düz bölümler 20–80 s sürer. İzlerin %10'u hiç dönmez. |
| `v2` | Faz 4'ten itibaren | `configs/datasets_v2.yaml` | Hafızasız: Geçen süre, dönüşün ne zaman başlayacağını ya da biteceğini ele vermez. İz, uçuşun rastgele bir anında başlar. |
| `v2_rb` | Faz 7 | `configs/datasets_v2_rb.yaml` | v2 ile aynı izler; yalnızca radar farklı (menzil + açı, bkz. "Sürüm v2_rb"). |

v2, Faz 3'te ortaya çıkan bir kısayol yüzünden üretildi: GRU, v1'in zamanlama kuralını öğrenmişti (bkz. "Sürüm v2"). Kartın "Sürüm v2" bölümüne kadarki kısmı v1'i anlatır; v2'nin yalnızca farklı olan yanları "Sürüm v2" bölümündedir. Radar, dosya biçimi, evre etiketleri, Test-E ve bilinen sadeleştirmeler iki sürümde aynıdır.

Buradaki bütün sayılar `scripts/check_data.py` koşularının yazdığı dosyalardan alındı: v1 için `results/data/checks.json` ve `results/data/summary.json`, v2 için `results/data/v2/` altındaki aynı adlı dosyalar. Formülle hesaplanan birkaç değerin formülü yanında verildi.

| | |
|---|---|
| Sürüm | `v1` |
| Üretim | 3 Aralık 2026; commit `2f79473` (`train_30k`: commit `0281b56`); Python 3.12.10, numpy 2.5.5, Windows 11 |
| Ayar dosyası | `configs/datasets.yaml` |
| Dosyalar | `data/synthetic/v1/<set>.npz`; 9 dosya, toplam 395,2 MB |
| Manifest | `data/manifest.json`: her dosyanın SHA-256 özeti, tohumu, iz sayısı ve üretildiği commit |
| Üretim komutu | `.venv\Scripts\python scripts/generate_data.py` (bu bilgisayarda ilk 8 set yaklaşık 4,4 s, `train_30k` tek başına 11,7 s) |
| Denetim komutu | `.venv\Scripts\python scripts/check_data.py` (9 set yaklaşık 95 s; 74 kontrolün hepsi geçti) |

`data/` klasörü depoya girmez. Veri, yukarıdaki komutla birebir yeniden üretilir (bkz. "Yeniden üretim").

## Terimler

- **İz:** Bir uçağın simüle edilmiş uçuşu ve bu uçuşun radar ölçümleri. Rastgele setlerde her iz 300 s sürer.
- **Adım:** Radarın ölçüm yaptığı an. Ölçüm aralığı T = 2 s ise bir izde 150 adım vardır.
- **Koordineli dönüş:** Uçağın hızını değiştirmeden, sabit bir dönüş hızıyla bir çember yayı boyunca dönmesi.
- **Dönüş hızı:** Uçuş yönünün saniyede kaç derece değiştiği (°/s). Pozitif değer sola, negatif değer sağa dönüştür.
- **Yanal ivme:** Dönüşte uçağı çemberin merkezine doğru çeken ivme. Hız ile dönüş hızının çarpımıdır (dönüş hızı radyan/s cinsinden).
- **g:** Yerçekimi ivmesi, 9,80665 m/s². 2 g yaklaşık 19,6 m/s² eder.
- **σ (sigma):** Standart sapma; gürültünün tipik büyüklüğü.
- **Tohum:** Rastgele sayı üretecinin başlangıç değeri. Aynı tohum her seferinde aynı sayıları verir.
- **SHA-256 özeti:** Dosyanın içeriğinden hesaplanan 64 haneli bir parmak izi. Tek bir bayt değişirse özet tamamen değişir. İki dosyanın birebir aynı olduğu böyle anlaşılır.
- **Standart hata:** Sonlu bir örnekten hesaplanan bir değerin (ör. bir ortalamanın) şans yüzünden ne kadar oynayabileceği. Kontrollerde izin verilen sapma 4 standart hatadır. Doğru üretilmiş veride bir değerin bu sınırı şans eseri aşma olasılığı yaklaşık 16.000'de birdir.
- **Üstel dağılım (v2):** Süreler için bir olasılık dağılımı: Kısa süreler en sık, uzun süreler giderek seyrektir. Ortalaması μ olan bir sürenin t'den uzun olma olasılığı e^(−t/μ)'dür.
- **Hafızasızlık (v2):** Üstel dağılımın özelliği: Bir bölüm ne kadar sürmüş olursa olsun, sonraki 2 s içinde bitme olasılığı aynıdır. Geçen süre, bölümün ne zaman biteceği hakkında bilgi vermez.

## Setler

| Set | Plandaki adı | Ne için |
|---|---|---|
| `train` | Eğitim (ilk sürüm) | Öğrenilen filtrelerin ilk eğitimleri: öğrenme kontrolleri ve 10.000 izlik ilk ayar araması (Faz 3). `train_30k` setinin ilk 10.000 izi. |
| `train_30k` | Eğitim, 30.000 iz (3 Aralık'ta eklendi) | Öğrenilen filtrelerin eğitimi. `train` ile aynı tohum ve ayarlar; ilk 10.000 izi `train` setinin aynısı. İlk 1.000, 3.000 ve 10.000 izi RQ3'ün küçük eğitim kümeleridir. |
| `validation` | Doğrulama | Bütün ayar ve model seçimi |
| `test_a` | Test-A | Ana test; eğitimle aynı dağılım |
| `test_b` | Test-B | Hızlı dönüşler (5–8 °/s, en çok 3 g); eğitimde görülmeyen koşul |
| `test_c_sigma125`, `test_c_sigma500` | Test-C | Farklı ölçüm gürültüsü: σ = 125 m ve σ = 500 m |
| `test_d` | Test-D | Seyrek ölçüm: T = 4 s |
| `test_e` | Test-E | Önerideki 180° dönüş senaryosu; Tablo 1 ile doğrudan karşılaştırma |

| Set | İz | Adım | T (s) | σ (m) | Dönüş hızı (°/s) | Yanal ivme sınırı | Tohum | Boyut (MB) | SHA-256 (ilk 12 hane) |
|---|---|---|---|---|---|---|---|---|---|
| `train` | 10.000 | 150 | 2 | 250 | 1–5 | 2 g | 101 | 88,7 | `1f159f80f175` |
| `train_30k` | 30.000 | 150 | 2 | 250 | 1–5 | 2 g | 101 | 266,2 | `a64828ae23bc` |
| `validation` | 1.000 | 150 | 2 | 250 | 1–5 | 2 g | 102 | 8,9 | `01a5df54d01d` |
| `test_a` | 1.000 | 150 | 2 | 250 | 1–5 | 2 g | 103 | 8,9 | `e9e4106e4c1e` |
| `test_b` | 1.000 | 150 | 2 | 250 | 5–8 | 3 g | 104 | 8,9 | `c7e1a5c9d0a3` |
| `test_c_sigma125` | 500 | 150 | 2 | 125 | 1–5 | 2 g | 105 | 4,4 | `3a9ce6d152ff` |
| `test_c_sigma500` | 500 | 150 | 2 | 500 | 1–5 | 2 g | 106 | 4,4 | `9644a9d7fb19` |
| `test_d` | 500 | 75 | 4 | 250 | 1–5 | 2 g | 107 | 2,3 | `404b06d4b7b8` |
| `test_e` | 300 | 135 | 2 | 250 | 3 (tek dönüş, 180°) | yok (0,59 g) | 42 | 2,4 | `40afe4c89548` |

Toplam 44.800 iz; `train_30k` setinin ilk 10.000 izi `train` setinin kendisi olduğu için farklı iz sayısı 34.800. Bütün rastgele setlerde iz 300 s sürer; Test-D'de adım sayısı bu yüzden 75'tir. Tam SHA-256 özetleri kartın sonunda.

## Nasıl üretildi

### Rastgele izler (Test-E dışındaki bütün setler)

Bir izin rastgele seçimleri şu sırayla yapılır. Bütün seçimler verilen aralıkta düzgün dağılımlıdır, yani aralıktaki her değer eşit olasılıklıdır.

1. **Hız:** 100–250 m/s. İz boyunca sabit kalır.
2. **Başlangıç:** Radar orijindedir. Başlangıç noktası radardan 20–150 km uzaktadır; radara göre yönü 0–360° arasındadır. Uçuş yönü de 0–360° arasındadır (0° doğu, 90° kuzey).
3. **Dönüşsüz iz:** İz %10 olasılıkla baştan sona düz uçar.
4. **Bölümler:** Diğer izlerde önce 30–60 s'lik bir düz bölüm gelir. Sonra dönüşler ve düz bölümler sırayla gelir: dönüş 10–60 s, aradaki düz bölüm 20–80 s sürer. İzin sonuna taşan bölüm 300. saniyede kesilir.
5. **Her dönüş:** Yön sola ya da sağa, eşit olasılıkla. Dönüş hızı 1–5 °/s (Test-B'de 5–8 °/s) arasından, yanal ivme sınırını aşmayacak şekilde seçilir: Hızı V olan bir izde dönüş hızı en çok sınır / V olabilir.

Yanal ivme sınırının etkisi:

| Sınır | 250 m/s'de en yüksek dönüş hızı | Aralığın en yüksek dönüş hızına izin veren en büyük hız |
|---|---|---|
| 2 g (eğitim, doğrulama, Test-A, C, D) | 4,495 °/s | 5 °/s için 224,75 m/s |
| 3 g (Test-B) | 6,743 °/s | 8 °/s için 210,70 m/s |

Plan "sınırı aşan hız–dönüş hızı çiftleri yeniden seçilir" diyor. Hız iz başına bir kez seçildiği için yalnızca dönüş hızı yeniden seçilir. Bu, dönüş hızını izinli aralıktan düzgün dağılımla seçmekle aynı dağılımı verir; kod da böyle yapar. Sonuç olarak 224,75 m/s'den hızlı izlerde dönüş hızları daha dar bir aralığa yayılır.

### Gerçek yörünge

Konum ve hız, küçük adımlar toplanarak değil formülle hesaplanır: Düz bölüm bir doğru parçası, dönüş bir çember yayıdır. Bu yüzden gerçek değerin içinde birikmiş hesap hatası yoktur. Yörünge her T saniyede bir örneklenir.

### Radar ölçümü

Her adımda gerçek konuma, her eksende ayrı, ortalaması sıfır olan Gauss gürültüsü eklenir (σ = 250 m; Test-C'de 125 m ve 500 m). Ölçülen yalnızca konumdur (1. aşama). Radarın yeri konum ölçümünü etkilemez. İzlerin radara göre yeri, Faz 7'deki menzil + açı ölçümü için tutulur.

### Zaman düzeni

- Adım k'nin zamanı t = (k + 1) · T'dir: İlk ölçüm başlangıçtan T saniye sonra gelir. T = 2 s'de adımlar 2, 4, …, 300. saniyededir.
- t = 0'daki gerçek durum `initial_states` alanında ayrıca saklanır. O anda ölçüm yoktur.

### Rastgele sayı akışları

- Her izin iki ayrı rastgele sayı akışı vardır: Biri yörüngeyi (hız, başlangıç, bölümler), öbürü ölçüm gürültüsünü çeker. İki akış yalnızca setin tohumuna ve izin sıra numarasına bağlıdır (numpy `SeedSequence`).
- Bunun sonucu: Bir setin ilk n izi, set kaç izle üretilirse üretilsin aynıdır. RQ3'ün eğitim kümeleri bu yüzden iç içedir: İlk 1.000 iz ilk 3.000 izin içindedir, o da 10.000 izin, o da 30.000 izin içindedir.
- `train_30k` bunu kullanır: Ayar dosyasında `extends: train` yazar ve `train` setinin tohumu ve ayarlarıyla 30.000 iz üretilir. Böyle bir set yalnızca iz sayısını değiştirebilir ve genişlettiği setten çok iz içermelidir; kurallara uymayan ayar dosyası hata verir. İlk 10.000 izinin `train` setiyle aynı olduğu ayrıca denetlenir (bkz. "Kontroller").
- Bu genişletme dışında her setin tohumu farklıdır. Setler arasında başka ortak iz yoktur (bkz. "Kontroller").

### Test-E: bilinen senaryo

- Önerideki ön simülasyonun senaryosudur. Hız 110 m/s. Önce 60 s oturma süresi ve 60 s düz uçuş gelir; ardından 3 °/s ile 60 s sola dönüş (180°) ve 90 s düz uçuş. Toplam 270 s, 135 adım; dönüş 120. saniyede başlar.
- 300 iz, aynı rotanın 300 ayrı gürültülü ölçümüdür. Gürültü, ön simülasyondaki gibi tek bir akıştan (tohum 42) aynı sırayla çekilir. Böylece ön simülasyonun 300 koşusu birebir tekrar edilir ve Tablo 1'in sayıları bu setten aynen çıkar (bkz. "Kontroller").
- İz, radarın 50 km güneyinden doğuya doğru başlar. Konum ölçümünde bunun etkisi yoktur.
- Dönüş yarıçapı 2,1 km, yanal ivme 0,59 g.

## Evre etiketleri ve tablolar

Her adımın bir evre etiketi vardır (`phases`). Hata, bu etiketlere göre evre evre ölçülecek.

| Değer | Ad | Anlamı |
|---|---|---|
| 0 | `straight` | Düz uçuş |
| 1 | `turn` | Dönüşte |
| 2 | `post_turn` | Dönüş bittikten sonraki ilk 30 s |

- Bir adım, kendisiyle bir önceki adım arasındaki uçuşa göre etiketlenir. Dönüşün başladığı andaki adım hâlâ "düz", dönüşün bittiği andaki adım "dönüşte" sayılır.
- Bir dönüş, önceki dönüşün 30 s'lik penceresi içinde başlarsa "dönüşte" etiketi önceliklidir. Aradaki düz bölüm en az 20 s olduğu için bu durum olur.

İki tablo daha saklanır:

- **Bölüm tablosu:** Her izin bütün bölümleri (süre ve dönüş hızı). Hız ve başlangıç durumuyla birlikte izi tamamen tanımlar; testler izin bu tablodan bit bit aynı yeniden kurulduğunu denetler.
- **Dönüş tablosu:** Her dönüş için bir satır: iz numarası, başlangıç ve bitiş zamanı, işaretli dönüş hızı, dönüşün içindeki ilk ve son adım, dönüş tamamlandı mı. Faz 5'te hata eğrilerini dönüş başlangıcına hizalamak için kullanılacak.

## Dosya biçimi

Her set bir `.npz` dosyasıdır (numpy'ın dizi arşivi). Koordinatlar: x doğu, y kuzey, metre; radar orijinde. Durum x = [px, py, vx, vy].

| Alan | Boyut | Birim | İçerik |
|---|---|---|---|
| `times` | (adım) | s | Adım zamanları |
| `initial_states` | (iz, 4) | m, m/s | t = 0'daki gerçek durum |
| `states` | (iz, adım, 4) | m, m/s | Her adımda gerçek durum |
| `measurements` | (iz, adım, 2) | m | Gürültülü konum ölçümü [zx, zy] |
| `turn_rates_dps` | (iz, adım) | °/s | Adımın zamanında uçulan dönüş hızı (pozitif sola). Bir bölümün tam sınırına düşen adım, orada biten bölümün hızını taşır. |
| `phases` | (iz, adım) | — | Evre etiketi: 0, 1 ya da 2 |
| `speeds_mps` | (iz) | m/s | İzin hızı |
| `initial_headings_deg` | (iz) | ° | Başlangıç yönü (0 doğu, 90 kuzey) |
| `segments_offsets`, `segments_durations_s`, `segments_turn_rates_dps` | | s, °/s | Bölüm tablosu; i. izin bölümleri `offsets[i]` ile `offsets[i+1] - 1` arasındaki satırlardır |
| `turns_track`, `turns_start_s`, `turns_end_s`, `turns_turn_rate_dps`, `turns_first_step`, `turns_last_step`, `turns_complete` | (dönüş) | —, s, °/s | Dönüş tablosu |
| `metadata` | — | — | JSON metni: set adı, sürüm, tohum, iz ve adım sayısı ve setin bütün ayarları |

Okuma örneği (Python):

```python
from kalman_tracking.datasets.storage import load_track_set

train = load_track_set("data/synthetic/v1/train_30k.npz")                    # 30.000 iz
train_1k = load_track_set("data/synthetic/v1/train_30k.npz", n_tracks=1000)  # ilk 1.000 iz
```

## Ölçülen dağılımlar

Şekiller `scripts/check_data.py` tarafından çizilir ve `results/data/` klasörüne yazılır.

### Eğitim seti

Bu bölümün şekilleri ve sayıları `train` setinin, yani `train_30k` setinin ilk 10.000 izinin. `train_30k` aynı üreteçten aynı dağılımla geliyor; sayıları aşağıda, "Bütün setler" tablolarında.

![Eğitim setinin dağılımları](../results/data/distributions_train.png)

| Büyüklük | En küçük | Ortalama | En büyük |
|---|---|---|---|
| Hız (m/s) | 100,0 | 175,1 | 250,0 |
| Dönüş hızı (°/s) | 1,000 | 2,975 | 5,000 |
| Tamamlanmış dönüşün süresi (s) | 10,00 | 34,29 | 60,00 |
| Yanal ivme (g) | 0,181 | 0,924 | 1,999 |
| İlk dönüşün başlangıcı (s) | 30,01 | 44,90 | 60,00 |
| Radara başlangıç uzaklığı (km) | 20,0 | 84,7 | 150,0 |

- **Dönüş sayısı:** 31.642 dönüş, iz başına ortalama 3,16. İzlerin %10,2'sinde dönüş yok, %0,2'sinde 2, %45,2'sinde 3, %41,6'sında 4, %2,8'inde 5 dönüş var. Dönüş içeren her izde en az iki dönüş var: Bölüm süreleri yüzünden ikinci dönüş en geç 200. saniyede başlıyor. Tek dönüşlü senaryo Test-E'de.
- **Adım payları:** Adımların %39,5'i düz, %34,6'sı dönüşte, %25,9'u dönüş sonrası. Plan, dönüş payı için %30–40 istiyor.
- **Hız ve başlangıç yönü:** Düz bir dağılım, yani beklenen.
- **Dönüş hızı:** 1 ile yaklaşık 4,5 °/s arasında düz. 4,5 ile 5 °/s arasında azalıyor, çünkü 224,75 m/s'den hızlı izler bu hızlarda dönemiyor (2 g sınırı).
- **Dönüş süresi:** Çekilen süreler 10–60 s arasında düzgün dağılımlı. Grafikte uzun dönüşlere doğru hafif bir azalma var. Sebebi şu: Uzun dönüşlerin izin sonunda kesilme olasılığı daha yüksek ve kesilen 3.597 dönüş bu grafiğe girmiyor.
- **Bir izdeki dönüş adımlarının payı:** 0'da bir tepe var; bunlar dönüşsüz izler. Dönüş içeren izlerin %99'unda pay 0,2 ile 0,55 arasında (en az 0,14, en çok 0,65).
- **Yanal ivme:** Dönüşlerin %51'i 0,4–1,0 g arasında. 2 g çizgisi hiç aşılmıyor.

### Hız ile dönüş hızının birlikte dağılımı

![Hız ve dönüş hızı](../results/data/speed_vs_turn_rate.png)

Her nokta bir dönüştür; kesikli çizgiler yanal ivme sınırlarıdır. Eğitim seti 100–250 m/s × 1–5 °/s dikdörtgenini, 2 g eğrisinin üstünde kalan sağ üst köşe dışında dolduruyor. Test-B 5–8 °/s arasında 3 g eğrisinin altını dolduruyor. 2 g ile 3 g arası yanal ivmeler ve 5 °/s'nin üstündeki dönüş hızları yalnızca Test-B'de var.

### Rastgele 20 iz

![Eğitim setinden 20 iz](../results/data/example_tracks_train.png)

Eğitim setinden rastgele seçilen 20 iz (seçim tohumu 0) gözle denetlendi. Bütün panellerin ölçeği aynı; renkler evre etiketlerini gösteriyor. Dönüşler düzgün çember yayları, renkler etiketlerle uyumlu. 20 izin 4'ünde dönüş yok.

### Bütün setler

| Set | Ortalama hız (m/s) | Dönüş | İz başına dönüş (ortalama / en çok) | Ortalama dönüş hızı (°/s) | Tamamlanmış dönüşün ortalama süresi (s) | İz sonunda kesilen dönüş | Ortalama yanal ivme (g) | Radara en yakın geçiş (km) |
|---|---|---|---|---|---|---|---|---|
| `train` | 175,1 | 31.642 | 3,16 / 5 | 2,97 | 34,3 | 3.597 | 0,924 | 0,048 |
| `train_30k` | 174,6 | 95.044 | 3,17 / 6 | 2,98 | 34,2 | 10.715 | 0,922 | 0,048 |
| `validation` | 173,6 | 3.147 | 3,15 / 6 | 2,98 | 34,3 | 351 | 0,918 | 0,175 |
| `test_a` | 175,3 | 3.268 | 3,27 / 6 | 2,94 | 34,3 | 359 | 0,919 | 0,132 |
| `test_b` | 172,9 | 3.172 | 3,17 / 6 | 6,41 | 34,1 | 372 | 1,955 | 0,745 |
| `test_c_sigma125` | 175,9 | 1.561 | 3,12 / 5 | 2,97 | 34,2 | 169 | 0,927 | 1,219 |
| `test_c_sigma500` | 175,0 | 1.608 | 3,22 / 5 | 2,99 | 33,6 | 182 | 0,933 | 0,284 |
| `test_d` | 174,8 | 1.615 | 3,23 / 5 | 2,98 | 34,2 | 194 | 0,938 | 1,428 |
| `test_e` | 110,0 | 300 | 1,00 / 1 | 3,00 | 60,0 | 0 | 0,587 | 45,917 |

Altı dönüşlü iz çok seyrek: 400.000 izlik bağımsız bir denemede olasılığı %0,021 çıktı. İlk 8 setin rastgele izlerinde (14.500 iz) beklenen sayı 3,0; bulunan da 3 (doğrulama, Test-A ve Test-B'de birer tane). `train` setinde hiç olmaması şanstan. `train_30k` setinin yeni 20.000 izinde beklenen sayı 4,2; bulunan 4.

| Set | Dönüş adımı payı | Dönüşsüz iz payı (beklenen %10) | Sola dönüş payı (beklenen %50) | Düz / dönüşte / dönüş sonrası adım payı |
|---|---|---|---|---|
| `train` | %34,6 | %10,2 (±1,2 puan) | %49,8 (±1,1 puan) | %39,5 / %34,6 / %25,9 |
| `train_30k` | %34,6 | %10,2 (±0,7 puan) | %50,1 (±0,6 puan) | %39,5 / %34,6 / %25,9 |
| `validation` | %34,5 | %10,9 (±3,8 puan) | %50,6 (±3,6 puan) | %39,7 / %34,5 / %25,8 |
| `test_a` | %35,8 | %7,1 (±3,8 puan) | %49,0 (±3,5 puan) | %37,3 / %35,8 / %26,9 |
| `test_b` | %34,7 | %10,8 (±3,8 puan) | %49,2 (±3,6 puan) | %39,5 / %34,7 / %25,8 |
| `test_c_sigma125` | %34,2 | %11,2 (±5,4 puan) | %48,4 (±5,1 puan) | %40,2 / %34,2 / %25,6 |
| `test_c_sigma500` | %34,6 | %9,2 (±5,4 puan) | %50,7 (±5,0 puan) | %39,1 / %34,6 / %26,3 |
| `test_d` | %35,4 | %9,2 (±5,4 puan) | %48,7 (±5,0 puan) | %38,2 / %35,4 / %26,4 |

Parantez içindeki değerler izin verilen sapmadır (4 standart hata).

## Kontroller

`scripts/check_data.py` her seti diskten okur, aşağıdaki kontrolleri koşar ve sonuçları `results/data/checks.json` dosyasına yazar. 4 Aralık 2026'daki son koşuda (v2'nin kodu eklendikten sonra, commit `c6e3eb9`) 74 kontrolün hepsi geçti: 9 setin her birinde 8 kontrol (Test-E'de 6) ve setler arasında 4 kontrol. Sonuçlar, 3 Aralık'taki koşunun (`train_30k` eklendikten sonra, commit `0281b56`) sonuçlarıyla aynı; yalnızca özet dosyasına v2 için eklenen alanlar yeni.

### Her sette

| Kontrol | Ne denetler? | Sonuç |
|---|---|---|
| Dosya ve manifest | Dosyanın SHA-256 özeti manifestteki kayıtla aynı mı? | 9 setin 9'unda aynı |
| Yeniden üretim | Set aynı tohumla yeniden üretilince bayt bayt aynı dosya çıkıyor mu? | 9 setin 9'unda aynı |
| Bağımsız ikinci hesap | Formülle hesaplanan rota ile 0,01 s'lik adımlarla yapılan sayısal hesap (orta nokta yöntemi) arasındaki fark 1 cm'nin altında mı? Her iz denetlenir. | En büyük fark 0,760 mm (`test_b`) |
| Geometri | Hız sabit mi? Her dönüş sabit merkezli bir çember mi? Yön değişimi = dönüş hızı × süre mi? Uçak doğru yöne mi dönüyor? | Hızda en büyük bağıl hata 3,3 × 10⁻¹⁶; yönde 3,6 × 10⁻¹⁵ rad; merkezin kayması en çok 6,0 × 10⁻¹¹ m (`train_30k`); ters yöne dönen adım yok |
| Etiketler | Evre etiketleri, dönüş tablosu ve adım başına dönüş hızları, bölüm tablosundan yeniden hesaplananla aynı mı? | Uyuşmazlık yok |
| Ölçüm gürültüsü | Ortalama sıfır, σ beklenen değerde mi? Eksenler ve ardışık adımlar arasında ilişki yok mu? | Hepsi izin verilen sapma içinde (tablo aşağıda) |
| Üreteç sınırları (rastgele setler) | Hız, başlangıç uzaklığı, bölüm süreleri, dönüş hızı ve yanal ivme aralıkta mı? Dönüşler ve düz bölümler sırayla mı geliyor? | İhlal yok |
| Dönüş payı (rastgele setler) | Dönüş adımlarının payı %30–40 arasında mı? Dönüşsüz izler %10'a, sola dönüşler %50'ye yakın mı? | Hepsi sınır içinde (tablo yukarıda) |

Geometri kontrolü, içinde en az iki adım bulunan dönüşlere uygulanabiliyor. Bütün setlerdeki 141.357 dönüşün 140.448'i denetlendi (`train` setinin dönüşleri `train_30k` içinde ikinci kez sayılıyor). Kalanlar izin son saniyelerinde başlayıp kesilen dönüşler.

| Set | Bağımsız hesapla en büyük fark (mm) | Denetlenen dönüş | Etiket uyuşmazlığı | Sınır ihlali | En büyük yanal ivme (g) |
|---|---|---|---|---|---|
| `train` | 0,444 | 31.420 / 31.642 | 0 | 0 | 1,9989 (sınır 2 g) |
| `train_30k` | 0,446 | 94.456 / 95.044 | 0 | 0 | 1,999994 (sınır 2 g) |
| `validation` | 0,350 | 3.123 / 3.147 | 0 | 0 | 1,9964 (sınır 2 g) |
| `test_a` | 0,397 | 3.246 / 3.268 | 0 | 0 | 1,9972 (sınır 2 g) |
| `test_b` | 0,760 | 3.159 / 3.172 | 0 | 0 | 2,9985 (sınır 3 g) |
| `test_c_sigma125` | 0,402 | 1.552 / 1.561 | 0 | 0 | 1,9951 (sınır 2 g) |
| `test_c_sigma500` | 0,332 | 1.600 / 1.608 | 0 | 0 | 1,9856 (sınır 2 g) |
| `test_d` | 0,380 | 1.592 / 1.615 | 0 | 0 | 1,9949 (sınır 2 g) |
| `test_e` | 0,048 | 300 / 300 | 0 | — | 0,5873 |

**Ölçüm gürültüsü** (parantez içinde izin verilen sapma, 4 standart hata):

| Set | Örnek | Ortalama x / y (m) | σ x / y (m) | Eksenler arası ilişki | Ardışık adımlar arası ilişki x / y |
|---|---|---|---|---|---|
| `train` | 1.500.000 | 0,00 / −0,09 (±0,82) | 250,1 / 249,9 (±%0,23) | 0,0015 (±0,0033) | 0,0007 / −0,0011 (±0,0033) |
| `train_30k` | 4.500.000 | 0,01 / 0,03 (±0,47) | 250,0 / 249,9 (±%0,13) | 0,0007 (±0,0019) | 0,0007 / −0,0009 (±0,0019) |
| `validation` | 150.000 | 0,33 / −1,16 (±2,58) | 250,3 / 249,3 (±%0,73) | 0,0027 (±0,0103) | 0,0011 / −0,0017 (±0,0104) |
| `test_a` | 150.000 | −1,35 / 0,82 (±2,58) | 250,5 / 250,5 (±%0,73) | 0,0011 (±0,0103) | 0,0030 / −0,0003 (±0,0104) |
| `test_b` | 150.000 | −0,47 / −0,64 (±2,58) | 250,8 / 250,4 (±%0,73) | −0,0036 (±0,0103) | 0,0000 / 0,0027 (±0,0104) |
| `test_c_sigma125` | 75.000 | −0,07 / −0,41 (±1,83) | 124,9 / 124,5 (±%1,03) | −0,0010 (±0,0146) | −0,0029 / −0,0032 (±0,0147) |
| `test_c_sigma500` | 75.000 | 1,58 / −0,88 (±7,30) | 500,8 / 502,3 (±%1,03) | 0,0006 (±0,0146) | 0,0037 / −0,0019 (±0,0147) |
| `test_d` | 37.500 | −0,17 / −0,89 (±5,16) | 250,1 / 250,4 (±%1,46) | −0,0022 (±0,0207) | −0,0116 / 0,0007 (±0,0208) |
| `test_e` | 40.500 | −1,42 / 0,53 (±4,97) | 249,3 / 252,5 (±%1,41) | 0,0023 (±0,0199) | 0,0004 / −0,0038 (±0,0200) |

### Setler arasında

**Ayrı setler:** `train_30k` ile `train` dışında setlerin tohumları farklı. Bu ikisi aynı ailenin setleri: ayar dosyasında `train_30k` için `extends: train` yazıyor ve aralarındaki ortak izler beklenen izler. Bunun dışında setler arasında ortak iz yok, bir setin içinde de tekrarlanan iz yok.

**Genişletilmiş set (`train_30k`):** İlk 10.000 izinin bütün dizileri (yalnızca set adını ve ayarlarını taşıyan `metadata` hariç) `train` setiyle aynı mı? Aynı: farklı çıkan dizi yok. Kontrol, bir setin ilk n izini ayıran kodla (`TrackSet.head`) yapılıyor; RQ3 alt kümelerini okuyan `load_track_set(..., n_tracks=...)` da aynı kodu kullanıyor.

**Bilinen senaryo (Test-E):** Ön simülasyonun filtreleri Test-E'nin ölçümleriyle yeniden koşuldu. Sonuçlar, ön simülasyonun kendi ürettiği sayılarla karşılaştırıldı. En büyük bağıl fark 1,5 × 10⁻¹⁵ (izin verilen 10⁻⁹), yani bilgisayarın yuvarlama hatası düzeyinde.

| Konum RMSE (m) | Dönüş öncesi | Dönüşte | Dönüş sonrası |
|---|---|---|---|
| Kalman, düşük q | 111,1 | 1.226,2 | 1.009,1 |
| Kalman, yüksek q | 189,2 | 253,9 | 194,1 |
| IMM, 2 CV modu | 138,1 | 251,7 | 171,8 |

Düşük q'lu Kalman filtresinde tepe hata 1.777,3 m (dönüş başladıktan 60 s sonra), toparlanma süresi 78 s. Tablo 1 ile aynı.

**Eşleşen model testi:** Bu test için ayrı bir kontrol seti üretilir: 4.000 iz, 60 adım. Hareket, Kalman filtresinin varsaydığı modelin aynısıdır: sabit hız modeli, rastgele ivme σa = 1,5 m/s². Radar σ'sı 250 m. Bu durumda Kalman filtresi en iyi filtredir ve gerçek hatası kendi bildirdiği belirsizlikle uyuşmalıdır.

- NEES ortalaması 4,020; olması gereken 4, izin verilen sapma %2. NEES, hatanın filtrenin bildirdiği belirsizliğe göre büyüklüğüdür; tanımı `docs/notlar/faz-0.md` içinde.
- Adım adım NEES ortalamaları 3,957 ile 4,077 arasında; izin verilen sapma %10.
- Son adımda ölçülen konum hatası 156,7 m, filtrenin bildirdiği 156,8 m; izin verilen sapma %5.
- Genel konum RMSE'si: doğru modelli filtre 166,9 m. Yanlış ayarlı iki filtre daha kötü: σa = 0,75 ile 175,3 m, σa = 3,0 ile 174,1 m.

Bu test simülatörün, radarın ve filtrenin birlikte doğru çalıştığını gösterir. Bunlardan birinde hata olsaydı uyuşma bozulurdu.

## Bilinen sadeleştirmeler

Simülasyon gerçek uçuşu şu noktalarda sadeleştiriyor:

- Dönüş hızı anında değişir. Gerçek uçakta yatış açısı birkaç saniyede kurulur.
- Hız iz boyunca sabittir; hızlanma ve yavaşlama yoktur.
- Hareket iki boyutludur; irtifa yoktur.
- Rüzgâr yoktur.
- Radar her adımda ölçer: Kaçırılan ölçüm ve yanlış alarm yoktur.
- Ölçüm gürültüsü Gauss dağılımlıdır, eksenler arasında bağımsızdır ve σ sabittir. Gerçek radarda konum hatası uzaklıkla büyür; bunu Faz 7'nin menzil + açı ölçümü (sürüm v2_rb) karşılar.
- Hedef bir noktadır ve her izde tek hedef vardır.
- Yer düz kabul edilir (yerel düzlem koordinatları).

Bu sadeleştirmelerin etkisini Faz 6'daki gerçek uçuş testi ölçecek.

## Dikkat edilecekler

- **Radara çok yakın geçen izler:** Başlangıç noktası radardan en az 20 km uzakta, ama bazı izler sonradan radarın yakınından geçiyor. Eğitim setinde en yakın geçiş 48 m. Konum ölçümünde (1. aşama) bunun etkisi yok. Menzil + açı ölçümünde (Faz 7) ise açı, radarın yakınında çok hızlı değişir. İzler v2_rb'de aynı kaldı; öğrenilen filtrenin düzeltmesi radara yakında azaltıldı (karar 26) ve hata radara en yakın geçişe göre ayrıca raporlandı (`docs/notlar/faz-7.md`).
- **Test-A'da dönüşsüz izler az:** Payları %7,1. Beklenen %10, izin verilen sapma ±3,8 puan; değer bu sınırın içinde ama yaklaşık 3 standart hata aşağıda. Şanstan; üreteç bütün setlerde aynı. Test seti dondurulduğu için değiştirilmedi. Sonuçlar evre evre raporlanacağı için etkisi sınırlı. Raporda belirtilecek.
- **Bayt bayt yeniden üretim:** Aynı bilgisayarda ve aynı yazılımla doğrulandı; projenin temiz bir kopyası da Faz 1'de 8 dosyanın 8'ini, Faz 3'te `train_30k` ile birlikte 9 dosyanın 9'unu aynı SHA-256 özetleriyle üretti. Faz 4'te üreteç kodu v2 için yeniden düzenlendi; denetimin yeniden üretim kontrolü 9 dosyanın 9'unu yine aynı özetlerle üretti. Başka bir işletim sisteminde ya da numpy sürümünde sinüs-kosinüs hesapları son hanede farklı çıkabilir. O zaman sayılar en son hanelerde değişir ve özetler bu karttaki listeden farklı çıkar. Linux'ta denenmedi.
- **Dosya boyutu:** Toplam 395,2 MB; bunun 266,2 MB'ı `train_30k`. Dosyalar sıkıştırılmadan, 64 bitlik sayılarla yazılıyor. Plandaki ilk tahmin (100 MB'ın altında) bu yüzden aşıldı; plan ölçülen değerle güncellendi. Disk için sorun değil.
- **Hızlı izlerde dönüş hızı:** 224,75 m/s'den hızlı izlerde 2 g sınırı en yüksek dönüş hızlarını kesiyor (bkz. "Hız ile dönüş hızının birlikte dağılımı"). 2 g eğrisinin üstündeki hız–dönüş hızı çiftleri eğitim setinde yok, yalnızca Test-B'de var.

## Kullanım kuralları

- **Test setleri dondurulmuştur.** İçerik değişecekse ayar dosyasında yeni bir sürüm adı verilir (ör. `v2`) ve set yeni bir klasöre yazılır. `scripts/generate_data.py`, içeriği farklı çıkan bir setin dosyasının üstüne yazmayı reddeder.
- **Ayar ve model seçimi yalnızca `validation` setiyle yapılır.** Test-A, B, C ve D yalnızca Faz 5'te, her yöntem için bir kez çalıştırılır. Test-E istisnadır; geliştirme sırasında da bakılabilir (raporda belirtilir).
- **Oturma süresi:** Her izin ilk 10 adımı (T = 2 s'de 20 s) ölçütlere girmez. Test-D'de (T = 4 s) bunun karşılığı Faz 2'de ölçüt tanımlarıyla birlikte yazılacak.
- **Eğitim seti:** Öğrenilen filtreler 3 Aralık'tan beri `train_30k` ile eğitiliyor (PLAN.md, "Öneriden sapmalar"); Faz 4'ten itibaren v2'nin `train_30k` setiyle (bkz. "Kullanım (v2)"). `train` seti, onunla yapılmış kayıtlar yeniden üretilebilsin diye duruyor.
- **RQ3 alt kümeleri:** `train_30k` setinden `load_track_set(..., n_tracks=1000)`, `n_tracks=3000` ve `n_tracks=10000`.

## Yeniden üretim

```powershell
.venv\Scripts\python scripts/generate_data.py
.venv\Scripts\python scripts/check_data.py
```

İlk komut setleri üretir ve manifesti yazar. Dosya zaten varsa ve içerik aynıysa dokunmaz. İkinci komut bütün kontrolleri koşar, sonuçları ve şekilleri `results/data/` klasörüne yazar; bir kontrol geçmezse hata koduyla biter.

Dosyalar her seferinde bayt bayt aynı yazılır: Diziler ad sırasıyla, sıkıştırmasız ve zip başlıklarında sabit bir tarihle yazılır.

**Tam SHA-256 özetleri** (`data/manifest.json` ile aynı):

| Set | Bayt | SHA-256 |
|---|---|---|
| `train` | 88.734.294 | `1f159f80f175b0c0789d379db8911069efd290bee40b7dfb0bffd66e36a09f0f` |
| `train_30k` | 266.196.064 | `a64828ae23bcab4d8c6d238c0b756b0c48d323baa031e95417729b5eb6ea97e5` |
| `validation` | 8.880.147 | `01a5df54d01da5205f9ac10d74d002db54b0a093e88f704715cd84fa3eae4df9` |
| `test_a` | 8.889.804 | `e9e4106e4c1e310166491fecfb27fbe2da24f18db3b3d7390c7a46c4128b04fa` |
| `test_b` | 8.881.820 | `c7e1a5c9d0a3f7065c0a23bb1dc8960b3b9c2c0ca989000958a62427dedd7b65` |
| `test_c_sigma125` | 4.443.605 | `3a9ce6d152ff555d9606e8ef35178b2c2cab9b6cc3e862b5660e614eec3af795` |
| `test_c_sigma500` | 4.447.204 | `9644a9d7fb19bff9fc23d13e1b596d8825510f72960e9a156ef916baff8be61b` |
| `test_d` | 2.309.439 | `404b06d4b7b82bdd1563fec657e36e8da41e87030dcee03eaa2eebf3bc8a63e1` |
| `test_e` | 2.367.880 | `40afe4c895480e64824471375693c31a545140cff45c4067bb8803ead9d8c1a3` |

## Sürüm v2

| | |
|---|---|
| Sürüm | `v2` (PLAN.md, Faz 4; karar 17) |
| Üretim | 4 Aralık 2026; commit `64461eb`; Python 3.12.10, numpy 2.5.5, Windows 11. `train_60k`: 6 Aralık (Faz 5, karar 19), commit `ac21505` ile o anda commit'lenmemiş ayar dosyası; commit `c5f4b09`'daki denetim seti bayt bayt aynı yeniden üretti |
| Ayar dosyası | `configs/datasets_v2.yaml` |
| Dosyalar | `data/synthetic/v2/<set>.npz`; 10 dosya, toplam 928,5 MB (`train_60k` 532,9 MB) |
| Manifest | `data/manifest.json`, v1 ile ortak; v2'nin kayıtları `v2/<set>` adını taşır |
| Üretim komutu | `.venv\Scripts\python scripts/generate_data.py --config configs/datasets_v2.yaml` (bu bilgisayarda ilk 8 set yaklaşık 4,7 s, `train_30k` tek başına 9,6 s, `train_60k` 14,0 s) |
| Denetim komutu | `.venv\Scripts\python scripts/check_data.py --config configs/datasets_v2.yaml` (4 Aralık: 9 set 94 s, 82 kontrolün hepsi geçti; 6 Aralık, `train_60k` ile: 10 set 228 s, 91 kontrolün hepsi geçti) |
| Sonuçlar | `results/data/v2/`: `checks.json`, `summary.json` ve bu bölümün şekilleri |

### Neden yeni bir sürüm?

Faz 3'te GRU'lu KalmanNet doğrulama setinde IMM'i geçti, ama Test-E'nin dönüşünde IMM'in gerisinde kaldı. Dönüş zamanı taraması sebebi gösterdi (`results/runs/2026-12-04_gru_turn_start_sweep`): Test-E'nin dönüşü 40. ya da 60. saniyede başlayınca GRU'nun dönüşteki RMSE'si IMM'inkinden düşüktü (yaklaşık 180 m'ye karşı 196 m). Dönüş 80. saniyeden sonra başlayınca GRU'nun hatası, başlangıç geciktikçe büyüdü: 140. saniyede 271–316 m. Ağ, v1'in zamanlama kuralını öğrenmişti. Buna kısayol öğrenme denir: Ağ görevin kendisi yerine, verideki tesadüfi bir düzeni öğrenir. Doğrulama seti aynı üreteçten geldiği için bunu göstermedi.

v1'de geçen süre, dönüşün ne zaman geleceğini ele veriyordu:

- İlk dönüş izin 30.–60. saniyesinde başlıyordu. 60. saniyeye kadar dönmeyen bir iz hiç dönmüyordu (dönüşsüz izler, %10).
- Dönüşler arasındaki düz bölümler 20–80 s sürüyordu: Düz uçuşun ilk 20 saniyesinde dönüş başlamıyor, en geç 80. saniyesinde mutlaka başlıyordu.
- Dönüşler 10–60 s sürüyordu: Dönüş ilk 10 saniyesinde bitmiyor, en geç 60. saniyesinde bitiyordu.

v2 bu ipuçlarını kaldırır. Tasarım 4 Aralık'ta onaylandı (karar 17).

### Ne değişti?

Yalnızca rastgele setlerin (Test-E dışındaki bütün setler) bölüm zamanlaması değişti:

1. **Hafızasız süreler:** Düz bölümler ortalama 65 s, dönüşler ortalama 35 s süren üstel dağılımdan çekilir. Bir bölüm ne kadar sürmüş olursa olsun, sonraki 2 s içinde bitme olasılığı aynıdır: Düz uçuşta dönüşün başlama olasılığı %3,0 (1 − e^(−2/65)), dönüşte dönüşün bitme olasılığı %5,6 (1 − e^(−2/35)).
2. **Uçuşun ortasından başlayan iz:** İz, uzun bir uçuşun rastgele bir anında başlar. Uçak o anda %35 olasılıkla bir dönüşün içindedir; uzun bir uçuşta zamanın bu kadarı dönüşte geçer: 35 / (65 + 35). İzin ilk bölümünün kalan süresi de aynı dağılımdan çekilir. Hafızasızlık bunu doğru kılar: Rastgele bir anda yakalanan bölümün kalan süresi, yeni başlayan bir bölümün süresiyle aynı dağılımdadır.
3. **Dönüşsüz iz türü yok:** Bir iz ancak şans eseri hiç dönmez: İz düz başlamalı ve ilk düz bölümü 300 s'den uzun sürmeli. Olasılığı %0,64 (0,65 × e^(−300/65)). v1'de bu pay %10'du.

Dönüşteki adımların payı v1'deki gibi yaklaşık %35 kalır; ortalama süreler bunun için seçildi. Bir bölüm için önce süre çekilir; bölüm dönüşse sonra yön ve dönüş hızı. Yön, dönüş hızı (1–5 °/s; Test-B'de 5–8 °/s), yanal ivme sınırı (2 g; Test-B'de 3 g), hız, başlangıç uzaklığı ve yönleri, iz süresi, radar, set boyutları, dosya biçimi ve evre etiketleri v1 ile aynıdır.

Her rastgele setin tohumu yenidir: 201–207 (v1'de 101–107). Test-E v1'in aynısıdır: Ayarları v1'dekiyle aynı (`tests/test_factory.py` bunu ve ilk izlerin aynı üretildiğini denetler). İki dosya karşılaştırıldı: Bütün diziler aynı, yalnızca `metadata` içindeki sürüm adı farklı. SHA-256 özeti bu yüzden v1'inkinden farklı.

| Set | İz | Adım | T (s) | σ (m) | Dönüş hızı (°/s) | Yanal ivme sınırı | Tohum | Boyut (MB) | SHA-256 (ilk 12 hane) |
|---|---|---|---|---|---|---|---|---|---|
| `train` | 10.000 | 150 | 2 | 250 | 1–5 | 2 g | 201 | 88,8 | `1666b222a957` |
| `train_30k` | 30.000 | 150 | 2 | 250 | 1–5 | 2 g | 201 | 266,5 | `a6bf4df64a1f` |
| `train_60k` | 60.000 | 150 | 2 | 250 | 1–5 | 2 g | 201 | 532,9 | `4291dc193026` |
| `validation` | 1.000 | 150 | 2 | 250 | 1–5 | 2 g | 202 | 8,9 | `2a798ef86a8a` |
| `test_a` | 1.000 | 150 | 2 | 250 | 1–5 | 2 g | 203 | 8,9 | `ce73db0784a3` |
| `test_b` | 1.000 | 150 | 2 | 250 | 5–8 | 3 g | 204 | 8,9 | `1fce167f2c5c` |
| `test_c_sigma125` | 500 | 150 | 2 | 125 | 1–5 | 2 g | 205 | 4,5 | `b0cbe774e0f0` |
| `test_c_sigma500` | 500 | 150 | 2 | 500 | 1–5 | 2 g | 206 | 4,4 | `ce820e64bc6c` |
| `test_d` | 500 | 75 | 4 | 250 | 1–5 | 2 g | 207 | 2,3 | `d19fefe3b013` |
| `test_e` | 300 | 135 | 2 | 250 | 3 (tek dönüş, 180°) | yok (0,59 g) | 42 | 2,4 | `61bca933ff53` |

`train_30k` yine `train` setini genişletir: İlk 10.000 izi `train` setinin aynısıdır. Faz 5'te eklenen `train_60k` da `train` setini genişletir (karar 19): İlk 10.000 izi `train` setinin, ilk 30.000 izi `train_30k` setinin aynısıdır (bkz. "Kontroller (v2)").

### Dönüşlerin zamanlaması

![Dönüşün başlama ve bitme olasılığı, geçen süreye göre](../results/data/v2/turn_timing_train.png)

Şekil eğitim setinin (`train`) bölümlerinden çizildi. Sol panel, bir süredir düz uçan uçağın sonraki 2 s içinde dönüşe başlama olasılığını gösteriyor; sağ panel, bir süredir dönen uçağın sonraki 2 s içinde dönüşü bitirme olasılığını. Süre 10 s'lik aralıklara bölündü. Her noktanın olasılığı, o aralıkta biten bölüm sayısının, bölümlerin o aralıkta geçirdiği toplam süreye oranından hesaplandı. İzin ilk bölümünün süresi izin başından sayılır, çünkü izden önceki uçuş görünmez. Kesikli çizgi, hafızasız zamanlamanın beklediği değerdir.

Noktalar, şansın açıklayabileceği aralıkta çizginin üstünde: Geçen süre, sonraki 2 saniyede olacakları değiştirmiyor. Uzun sürelerde aralıklar genişliyor, çünkü o kadar uzun süren bölüm az.

Bu özellik her rastgele sette ayrıca denetlenir (**dönüş zamanlaması kontrolü**):

- Dönüşte başlayan izlerin payı %35'e yeterince yakın mı?
- Ortalama süreler 65 s ve 35 s'ye yeterince yakın mı? Ortalama, izin sonunda kesilen bölümler de hesaba katılarak tahmin edilir: bölümlerin toplam süresi bölü biten bölüm sayısı. Yalnızca biten bölümlerin ortalaması ortalamayı küçük gösterirdi, çünkü uzun bölümler izin sonunda daha sık kesilir.
- Bitme olasılığı geçen süreye bağlı mı? Süre 20 s'lik aralıklara bölünür ve iki türlü sayılır: bölümün başından ve izin başından. Her aralıkta biten bölüm sayısı, sabit olasılığın beklediği sayıyla karşılaştırılır. Beklenen sayısı 10'dan az olan aralıklar sınanmaz.

Hepsinde izin verilen sapma 4 standart hatadır. v1 setleri bu kontrolden geçemez; testlerde v1 verisindeki sapma 10 standart hatanın üstünde çıkıyor.

| Set | Düz bölüm ortalaması (s; ayar 65) | Dönüş ortalaması (s; ayar 35) | En büyük sapma, düz bölüm: bölüm / iz başından | En büyük sapma, dönüş: bölüm / iz başından |
|---|---|---|---|---|
| `train` | 64,8 (±1,5) | 35,0 (±0,8) | 1,00 / 1,73 | 1,70 / 2,25 |
| `train_30k` | 64,9 (±0,9) | 34,9 (±0,5) | 0,78 / 1,55 | 1,86 / 1,90 |
| `train_60k` | 65,1 (±0,6) | 35,1 (±0,3) | 0,53 / 1,87 | 1,77 / 1,53 |
| `validation` | 63,8 (±4,7) | 34,8 (±2,5) | 1,81 / 2,24 | 1,54 / 2,53 |
| `test_a` | 64,8 (±4,7) | 34,9 (±2,5) | 1,04 / 1,91 | 1,35 / 3,27 |
| `test_b` | 64,1 (±4,7) | 34,7 (±2,5) | 1,65 / 1,85 | 1,12 / 1,16 |
| `test_c_sigma125` | 65,3 (±6,7) | 33,8 (±3,6) | 0,78 / 1,86 | 1,62 / 2,22 |
| `test_c_sigma500` | 64,2 (±6,7) | 36,4 (±3,6) | 1,46 / 1,62 | 2,29 / 2,17 |
| `test_d` | 67,9 (±6,8) | 35,8 (±3,7) | 1,70 / 1,41 | 2,04 / 1,63 |

Parantez içindeki değerler izin verilen sapmadır. Sapmalar standart hata cinsindendir; sınır 4. Her sette ve her bölüm türünde, bölüm başından sayılınca 7, iz başından sayılınca 15 aralık sınandı. Dönüşte başlayan izlerin payı aşağıdaki tabloda.

### Ölçülen dağılımlar (v2)

![Eğitim setinin dağılımları (v2)](../results/data/v2/distributions_train.png)

| Büyüklük (`train`) | En küçük | Ortalama | En büyük |
|---|---|---|---|
| Hız (m/s) | 100,0 | 175,3 | 250,0 |
| Dönüş hızı (°/s) | 1,000 | 2,982 | 5,000 |
| Bütünüyle görülen dönüşün süresi (s) | 0,0002 | 30,22 | 273,41 |
| Bütünüyle görülen dönüşte yön değişimi (°) | 0,0008 | 90,1 | 1.207 |
| Yanal ivme (g) | 0,182 | 0,928 | 1,9996 |
| İlk dönüşün başlangıcı, düz başlayan izlerde (s) | 0,01 | 63,15 | 299,76 |
| Radara başlangıç uzaklığı (km) | 20,0 | 85,2 | 150,0 |

Bütünüyle görülen dönüş, izin içinde başlayıp izin içinde biten dönüştür. v2'de bir dönüş iki yerden kesilebilir: izin sonunda ve, iz dönüşün ortasında başlarsa, izin başında. Süre ve yön değişimi istatistikleri yalnızca bütünüyle görülen dönüşlerden hesaplanır.

- **Dönüş sayısı:** 33.529 dönüş, iz başına ortalama 3,35. İzlerin %0,6'sında dönüş yok, %6,5'inde 1, %20,7'sinde 2, %28,8'inde 3, %24,6'sında 4, %12,4'ünde 5, %6,4'ünde 6 ile 10 arası dönüş var. v1'de dönüş içeren her izde en az iki dönüş vardı; v2'de tek dönüşlü izler de var.
- **Dönüşte başlayan izler:** %34,1 (beklenen %35).
- **Adım payları:** Adımların %42,1'i düz, %35,0'ı dönüşte, %22,9'u dönüş sonrası. Plan, dönüş payı için %30–40 istiyor.
- **Dönüş süresi:** Üstel dağılım: Kısa dönüşler en sık, uzun dönüşler giderek seyrek. Ayardaki dağılımda dönüşlerin %25'i 10 s'den kısa (1 − e^(−10/35); v1'in en kısa dönüşü 10 s'ydi), %18'i 60 s'den uzun (e^(−60/35); v1'in en uzunu 60 s'ydi), %3,2'si 120 s'den uzun. Bütünüyle görülen dönüşlerin ortalaması 30,2 s, ayardaki 35 s'den kısa: Uzun dönüşler izin sonunda daha sık kesilir ve bu ortalamaya girmez. Kesilenleri de hesaba katan tahmin 35,0 s (bkz. "Dönüşlerin zamanlaması").
- **Yön değişimi:** Bir dönüşte yön, dönüş hızı × süre kadar değişir. Ortalama 90°; v1'de 102°. 704 dönüşte (bütünüyle görülen dönüşlerin %2,6'sı) uçak tam bir turdan fazla dönüyor; en büyük yön değişimi 1.207°, yani 3,4 tur. v1'in eğitim setinde en büyük yön değişimi 298°'ydi.
- **İlk dönüş:** Düz başlayan izlerde ilk dönüş ortalama 63,1. saniyede başlıyor. Ayardaki dağılımda bu izlerin %40'ında ilk dönüş 60. saniyeden sonra gelir (e^(−60/65)); v1'de hiçbirinde gelmiyordu.
- **Bir izdeki dönüş adımlarının payı:** v1'de dönüş içeren izlerde 0,2 ile 0,55 arasında toplanıyordu. v2'de 0 ile 1 arasında geniş bir dağılım; tepe yaklaşık 0,3'te. Dönüş payı izden ize çok daha fazla değişiyor.
- **Hız, başlangıç yönü, dönüş hızı ve yanal ivme:** v1 ile aynı dağılımlar.

![Hız ve dönüş hızı (v2)](../results/data/v2/speed_vs_turn_rate.png)

Hız ile dönüş hızının birlikte dağılımı v1'deki gibi: Eğitim seti 100–250 m/s × 1–5 °/s dikdörtgenini, 2 g eğrisinin üstünde kalan köşe dışında dolduruyor; Test-B 5–8 °/s arasında 3 g eğrisinin altını dolduruyor.

![Eğitim setinden 20 iz (v2)](../results/data/v2/example_tracks_train.png)

Eğitim setinden rastgele seçilen 20 iz (seçim tohumu 0) gözle denetlendi. Dönüşler düzgün çember yayları, renkler etiketlerle uyumlu. v1'den farklar şekilde de görülüyor: Bazı izler dönüşün ortasında başlıyor, bazı dönüşler tam bir tur ya da daha fazlası (#5032, #5102, #6320, #8490), bazı dönüşlerde yön çok az değişiyor (#6062, #9702).

### Bütün setler (v2)

| Set | Ortalama hız (m/s) | Dönüş | İz başına dönüş (ortalama / en çok) | Ortalama dönüş hızı (°/s) | Bütünüyle görülen dönüşün ortalama süresi (s) | İz sonunda kesilen dönüş | Dönüşte başlayan iz | Ortalama yanal ivme (g) | Radara en yakın geçiş (km) |
|---|---|---|---|---|---|---|---|---|---|
| `train` | 175,3 | 33.529 | 3,35 / 10 | 2,98 | 30,2 | 3.544 | 3.409 | 0,928 | 0,095 |
| `train_30k` | 175,4 | 100.569 | 3,35 / 10 | 2,98 | 30,3 | 10.590 | 10.369 | 0,926 | 0,060 |
| `train_60k` | 175,3 | 200.755 | 3,35 / 10 | 2,98 | 30,4 | 21.143 | 20.895 | 0,927 | 0,035 |
| `validation` | 172,1 | 3.392 | 3,39 / 9 | 2,95 | 30,6 | 334 | 360 | 0,899 | 0,214 |
| `test_a` | 175,8 | 3.361 | 3,36 / 8 | 2,99 | 30,7 | 344 | 355 | 0,932 | 0,634 |
| `test_b` | 176,6 | 3.372 | 3,37 / 8 | 6,39 | 30,3 | 353 | 322 | 2,000 | 0,619 |
| `test_c_sigma125` | 176,7 | 1.691 | 3,38 / 8 | 2,97 | 29,7 | 169 | 181 | 0,928 | 0,895 |
| `test_c_sigma500` | 174,5 | 1.659 | 3,32 / 8 | 2,95 | 31,5 | 176 | 162 | 0,911 | 1,027 |
| `test_d` | 178,3 | 1.605 | 3,21 / 7 | 2,96 | 31,1 | 154 | 161 | 0,935 | 0,601 |
| `test_e` | 110,0 | 300 | 1,00 / 1 | 3,00 | 60,0 | 0 | 0 | 0,587 | 45,917 |

| Set | Dönüş adımı payı | Dönüşte başlayan iz payı (beklenen %35) | Dönüşsüz iz payı (beklenen %0,64) | Sola dönüş payı (beklenen %50) | Düz / dönüşte / dönüş sonrası adım payı |
|---|---|---|---|---|---|
| `train` | %35,0 | %34,1 (±1,9 puan) | %0,61 (±0,32 puan) | %49,8 (±1,1 puan) | %42,1 / %35,0 / %22,9 |
| `train_30k` | %34,9 | %34,6 (±1,1 puan) | %0,65 (±0,18 puan) | %49,9 (±0,6 puan) | %42,1 / %34,9 / %23,0 |
| `train_60k` | %35,0 | %34,8 (±0,8 puan) | %0,67 (±0,13 puan) | %50,0 (±0,4 puan) | %42,1 / %35,0 / %22,9 |
| `validation` | %35,5 | %36,0 (±6,0 puan) | %0,50 (±1,01 puan) | %50,5 (±3,4 puan) | %40,9 / %35,5 / %23,6 |
| `test_a` | %35,1 | %35,5 (±6,0 puan) | %0,50 (±1,01 puan) | %51,5 (±3,4 puan) | %41,8 / %35,1 / %23,1 |
| `test_b` | %34,9 | %32,2 (±6,0 puan) | %0,50 (±1,01 puan) | %48,7 (±3,4 puan) | %42,1 / %34,9 / %23,0 |
| `test_c_sigma125` | %34,3 | %36,2 (±8,5 puan) | %0,20 (±1,43 puan) | %50,4 (±4,9 puan) | %42,2 / %34,3 / %23,5 |
| `test_c_sigma500` | %36,0 | %32,4 (±8,5 puan) | %0,80 (±1,43 puan) | %50,1 (±4,9 puan) | %41,4 / %36,0 / %22,6 |
| `test_d` | %34,6 | %32,2 (±8,5 puan) | %1,60 (±1,43 puan) | %50,0 (±5,0 puan) | %42,9 / %34,6 / %22,5 |

Parantez içindeki değerler izin verilen sapmadır (4 standart hata).

| Set | Bütünüyle görülen dönüşte ortalama / en büyük yön değişimi (°) | Tam turdan fazla dönen dönüş | İki adım arasında kalan dönüş |
|---|---|---|---|
| `train` | 90,1 / 1.207 | 704 | 1.043 (%3,1) |
| `train_30k` | 90,1 / 1.207 | 2.107 | 3.172 (%3,2) |
| `train_60k` | 90,4 / 1.207 | 4.305 | 6.235 (%3,1) |
| `validation` | 89,8 / 865 | 65 | 99 (%2,9) |
| `test_a` | 90,8 / 860 | 69 | 101 (%3,0) |
| `test_b` | 194,1 / 1.648 | 445 | 117 (%3,5) |
| `test_c_sigma125` | 87,6 / 952 | 33 | 52 (%3,1) |
| `test_c_sigma500` | 94,0 / 786 | 40 | 50 (%3,0) |
| `test_d` | 91,5 / 710 | 33 | 100 (%6,2) |
| `test_e` | 180,0 / 180 | 0 | 0 |

İki adım arasında kalan dönüş, iki ölçüm zamanı arasında başlayıp biten dönüştür; parantez içinde bütün dönüşlere oranı (bkz. "Dikkat edilecekler (v2)"). v1'de böyle dönüş yoktu. v1'in Test-B'sinde de tam turdan fazla dönen dönüşler vardı (241 dönüş; 8 °/s ile 60 s 480° eder).

### Kontroller (v2)

`scripts/check_data.py --config configs/datasets_v2.yaml`, v1'in bütün kontrollerini v2 setlerinde koşar ve rastgele setlere dönüş zamanlaması kontrolünü ekler. Üreteç sınırları kontrolü v2'de bölüm sürelerinin aralığını denetlemez, çünkü üstel sürelerin üst sınırı yok. Onun yerine bölüm sürelerinin toplamının iz süresine eşit olduğunu ve dönüşlerle düz bölümlerin sırayla geldiğini denetler: İz dönüşle başlayabilir, ama iki dönüş art arda gelmez.

4 Aralık 2026'daki koşuda (commit `c6e3eb9`) 82 kontrolün hepsi geçti: 8 rastgele setin her birinde 9 kontrol, Test-E'de 6 ve setler arasında 4. 6 Aralık'ta `train_60k` eklendikten sonraki koşuda (commit `c5f4b09`) 91 kontrolün hepsi geçti: 9 rastgele setin her birinde 9 kontrol, Test-E'de 6 ve setler arasında 4. Öteki setlerin sonuçları değişmedi; `results/data/v2/` dosyalarına yalnızca `train_60k` eklendi.

| Set | Bağımsız hesapla en büyük fark (mm) | Denetlenen dönüş (geometri) | Etiket uyuşmazlığı | Sınır ihlali | En büyük yanal ivme (g) |
|---|---|---|---|---|---|
| `train` | 0,481 | 30.456 / 33.529 | 0 | 0 | 1,9996 (sınır 2 g) |
| `train_30k` | 0,481 | 91.423 / 100.569 | 0 | 0 | 1,9998 (sınır 2 g) |
| `train_60k` | 0,481 | 182.632 / 200.755 | 0 | 0 | 1,9998 (sınır 2 g) |
| `validation` | 0,435 | 3.083 / 3.392 | 0 | 0 | 1,9992 (sınır 2 g) |
| `test_a` | 0,353 | 3.061 / 3.361 | 0 | 0 | 1,9933 (sınır 2 g) |
| `test_b` | 0,895 | 3.064 / 3.372 | 0 | 0 | 2,9992 (sınır 3 g) |
| `test_c_sigma125` | 0,376 | 1.531 / 1.691 | 0 | 0 | 1,9927 (sınır 2 g) |
| `test_c_sigma500` | 0,455 | 1.520 / 1.659 | 0 | 0 | 1,9771 (sınır 2 g) |
| `test_d` | 0,372 | 1.308 / 1.605 | 0 | 0 | 1,9918 (sınır 2 g) |
| `test_e` | 0,048 | 300 / 300 | 0 | — | 0,5873 |

- **Geometri:** Hızda en büyük bağıl hata 3,3 × 10⁻¹⁶; yönde 3,8 × 10⁻¹⁵ rad; merkezin kayması en çok 5,8 × 10⁻¹¹ m; ters yöne dönen adım yok. Geometri kontrolü içinde en az iki adım bulunan dönüşlere uygulanabiliyor. v2'de kısa dönüşler çok olduğu için 350.233 dönüşün 318.378'i (%90,9; `train_60k` ile) denetlenebildi; Test-D'de (T = 4 s) %81,5. Kalan dönüşler de bağımsız ikinci hesaptan geçiyor; o kontrol her izin her adımına bakar.
- **Ölçüm gürültüsü:** Hepsi izin verilen sapma içinde (tablo aşağıda).
- **Setler arasında:** Tohumlar farklı (`train`, `train_30k` ve `train_60k` dışında); setler arasında ortak iz, bir setin içinde tekrarlanan iz yok. `train_30k` ve `train_60k` setlerinin ilk 10.000 izinin bütün dizileri `train` setiyle, `train_60k` setinin ilk 30.000 izinin bütün dizileri `train_30k` setiyle aynı. Aynı seti genişleten iki set de birbiriyle karşılaştırılır (`check_extensions`, 6 Aralık'ta eklendi). Test-E, ön simülasyonun Tablo 1'ini v1'deki gibi yeniden üretiyor (en büyük bağıl fark 1,5 × 10⁻¹⁵). Eşleşen model testi v1'deki sayıları veriyor (NEES ortalaması 4,020); o test kendi kontrol setini üretir ve v1 ile v2'de aynıdır.

**Ölçüm gürültüsü** (parantez içinde izin verilen sapma, 4 standart hata):

| Set | Örnek | Ortalama x / y (m) | σ x / y (m) | Eksenler arası ilişki | Ardışık adımlar arası ilişki x / y |
|---|---|---|---|---|---|
| `train` | 1.500.000 | 0,01 / 0,14 (±0,82) | 250,0 / 249,9 (±%0,23) | 0,0007 (±0,0033) | −0,0010 / −0,0003 (±0,0033) |
| `train_30k` | 4.500.000 | 0,04 / 0,04 (±0,47) | 250,0 / 250,0 (±%0,13) | −0,0006 (±0,0019) | −0,0003 / 0,0002 (±0,0019) |
| `train_60k` | 9.000.000 | 0,01 / 0,09 (±0,33) | 250,0 / 250,0 (±%0,09) | −0,0001 (±0,0013) | −0,0001 / −0,0000 (±0,0013) |
| `validation` | 150.000 | −0,56 / −1,18 (±2,58) | 249,9 / 249,9 (±%0,73) | −0,0012 (±0,0103) | −0,0031 / 0,0016 (±0,0104) |
| `test_a` | 150.000 | 0,04 / 0,36 (±2,58) | 250,1 / 249,4 (±%0,73) | 0,0026 (±0,0103) | 0,0030 / 0,0003 (±0,0104) |
| `test_b` | 150.000 | −1,12 / 1,12 (±2,58) | 250,5 / 249,3 (±%0,73) | 0,0001 (±0,0103) | −0,0013 / 0,0008 (±0,0104) |
| `test_c_sigma125` | 75.000 | −0,30 / 0,15 (±1,83) | 125,0 / 125,7 (±%1,03) | −0,0017 (±0,0146) | 0,0007 / 0,0037 (±0,0147) |
| `test_c_sigma500` | 75.000 | −0,78 / −0,40 (±7,30) | 500,1 / 501,3 (±%1,03) | −0,0016 (±0,0146) | 0,0030 / −0,0053 (±0,0147) |
| `test_d` | 37.500 | −1,16 / 0,91 (±5,16) | 249,4 / 250,5 (±%1,46) | 0,0026 (±0,0207) | −0,0022 / −0,0002 (±0,0208) |
| `test_e` | 40.500 | −1,42 / 0,53 (±4,97) | 249,3 / 252,5 (±%1,41) | 0,0023 (±0,0199) | 0,0004 / −0,0038 (±0,0200) |

### Dikkat edilecekler (v2)

- **Kısa dönüşler ve etiketler:** Bir adım, zamanı dönüşün başlangıcından sonra ve bitişinde ya da bitişinden önce ise "dönüşte" etiketi alır. İki ölçüm zamanı arasında başlayıp biten bir dönüş bu yüzden hiçbir adıma "dönüşte" etiketi vermez; ardından gelen 30 s "dönüş sonrası" sayılır. Eğitim setinde dönüşlerin %3,1'i böyledir (Test-D'de, T = 4 s, %6,2). Bu dönüşler bir ölçüm aralığından kısadır, bu yüzden yön en çok 10° değişir (5 °/s × 2 s; Test-B'de 16°, Test-D'de 20°). Küçük olsa da bu bir yön değişimidir: 250 m/s'de 10°, yaklaşık 43 m/s'lik yanal hız eder ve filtre yeni yöne uymak zorundadır. Ama hiçbir adım "dönüşte" sayılmaz. Sonuç: v2'de bu küçük dönüşler "dönüşte" evresine girmez, ardlarından gelen pencereler "dönüş sonrası" evresine girer. Evre RMSE'leri v1 ile doğrudan karşılaştırılmamalıdır.
- **Uzun dönüşler:** Dönüşlerin bir kısmı birkaç dakika sürer; uçak tam bir turdan fazla döner (eğitim setinde 704 dönüş, en çok 3,4 tur). Gerçek uçuşta bu kadar uzun dönüşler seyrektir. Bu, hafızasızlığın bedelidir: Dönüşün bitişi de geçen süreden kestirilemesin diye dönüş süreleri üstel. En uzun süre sınırlansaydı, uzun bir dönüşte sınır yaklaştıkça bitme olasılığı artardı ve ipucu geri gelirdi.
- **İzin başında kesilen dönüşler:** İzlerin %35'i bir dönüşün ortasında başlar; o dönüşün başı izde görünmez. Dönüş başlangıcına hizalanmış hata eğrileri bu yüzden yalnızca izin içinde başlayan dönüşleri kullanır (`experiments/evaluate.py`).
- **Test-D'de dönüşsüz izler fazla:** 500 izin 8'i (%1,6). Beklenen %0,64, izin verilen sapma ±1,43 puan; değer sınırın içinde ama yaklaşık 2,7 standart hata yukarıda. Şanstan; üreteç bütün setlerde aynı. Test seti dondurulduğu için değiştirilmedi.
- **v1 ile karşılaştırma:** v1 ve v2'nin setleri farklı olduğu için sonuçlar doğrudan karşılaştırılamaz. Faz 4'ten itibaren bütün ayar, eğitim ve değerlendirme v2 ile yeniden yapılır; v1 kayıtları Faz 1–3'ün kaydı olarak kalır.
- **Bayt bayt yeniden üretim:** Denetimin yeniden üretim kontrolü, v2'nin 10 setini aynı SHA-256 özetleriyle yeniden üretti. Paket v1'in üretecini de korur: v2'nin kodu eklendikten sonra v1'in 9 seti de aynı özetlerle yeniden üretildi (bkz. "Kontroller"). Başka bir işletim sistemi ya da numpy sürümü için v1'deki uyarı geçerli.

### Kullanım (v2)

- Faz 4'ten itibaren eğitim seti v2'nin `train_30k` setidir; RQ3'ün alt kümeleri onun ilk 1.000, 3.000 ve 10.000 izidir: `load_track_set("data/synthetic/v2/train_30k.npz", n_tracks=1000)`. RQ3'ün 60.000 izlik eğitimleri `train_60k` ile yapılır (Faz 5, karar 19).
- v2 ile koşan deneylerin ayar dosyaları `_v2` ekini taşır (ör. `configs/tuning_v2.yaml`). v1 ayar dosyaları Faz 1–3 kayıtlarını yeniden üretmek için olduğu gibi durur.
- v1'in kuralları v2'de de geçerli: Seçim yalnızca `validation` setiyle yapılır; Test-A, B, C ve D yalnızca Faz 5'te, her yöntem için bir kez çalıştırılır.

### Yeniden üretim (v2)

```powershell
.venv\Scripts\python scripts/generate_data.py --config configs/datasets_v2.yaml
.venv\Scripts\python scripts/check_data.py --config configs/datasets_v2.yaml
```

Sonuçlar ve şekiller `results/data/v2/` klasörüne yazılır.

**Tam SHA-256 özetleri** (`data/manifest.json` ile aynı):

| Set | Bayt | SHA-256 |
|---|---|---|
| `train` | 88.833.133 | `1666b222a957cc92debb4840256955ff79a1d7befd40bb0fee680918158dec8b` |
| `train_30k` | 266.479.373 | `a6bf4df64a1fa744e557c202d08c77c2dc5ad06333e81907e20b5014295978c9` |
| `train_60k` | 532.917.175 | `4291dc193026fdcfc8fa72f96b6af60104178171d7863c17da1a1202461f78fa` |
| `validation` | 8.894.192 | `2a798ef86a8a8deaa439ffd5f2f4983063284dd3bbb3418ca6391375ffb49d2b` |
| `test_a` | 8.891.585 | `ce73db0784a38192702693dda63b062dbc4ea6342e7acb5e8d010a7793413494` |
| `test_b` | 8.892.860 | `1fce167f2c5c0318159a9bc4480c3f2eb4fffedae992ef0949028a1f33d7e394` |
| `test_c_sigma125` | 4.450.927 | `b0cbe774e0f0fe9e94d120f347cebda6ef043aaa79e8e0bf32995e54e405ebe5` |
| `test_c_sigma500` | 4.448.527 | `ce820e64bc6cc57d225f04aca8388bb0f6b9420a0b303896816bcaf273ce6626` |
| `test_d` | 2.306.381 | `d19fefe3b0132e390f91da943fe7c146ff655062c842d3108496a3e1c0b07f78` |
| `test_e` | 2.367.880 | `61bca933ff53cf0678edf5816baaed5ac419245a82959cb7577baedfa744a19f` |

## Sürüm v2_rb

| | |
|---|---|
| Sürüm | `v2_rb` (PLAN.md, Faz 7; önerinin 2. aşaması) |
| Üretim | 9 Aralık 2026; commit `51056f2`; Python 3.12.10, numpy 2.5.5, Windows 11 |
| Ayar dosyası | `configs/datasets_v2_rb.yaml` |
| Dosyalar | `data/synthetic/v2_rb/<set>.npz`; 8 dosya, toplam 573,2 MB (`train_60k` 532,9 MB) |
| Manifest | `data/manifest.json`, v1 ve v2 ile ortak; kayıtlar `v2_rb/<set>` adını taşır |
| Üretim komutu | `.venv\Scripts\python scripts/generate_data.py --config configs/datasets_v2_rb.yaml` |
| Denetim komutu | `.venv\Scripts\python scripts/check_data.py --config configs/datasets_v2_rb.yaml` (8 set, 72 kontrolün hepsi geçti) |
| Sonuçlar | `results/data/v2_rb/`: `checks.json`, `summary.json` |

**Ne değişti?** Yalnızca radar. İzler, tohumlar ve üreteç v2'ninkiler; gerçek yörüngeler ve evre etiketleri v2 ile bayt bayt aynı (kontrol: `same_tracks_as_other_version`).

- Radar orijinde. Menzil σ = 100 m, açı σ = 0,2°; açı doğudan saat yönünün tersine, −180° ile +180° arası. Açı hatası radara dik yönde 20 km'de yaklaşık 70 m, 150 km'de 520 m.
- Ölçüm gürültüsü v2'deki aynı standart normal sayılardan, yeni radara ölçeklenerek çekilir.
- Setler: `train_60k` (60.000 iz, tohum 201; v2'nin `train` ve `train_30k` setleri onun ilk izleri olduğu için ayrıca üretilmedi), `validation` (202), `test_a` (203), `test_b` (204; 5–8 °/s, 3 g), `test_c_half` (205; iki σ yarıya: 50 m, 0,1°), `test_c_double` (206; iki σ iki katına: 200 m, 0,4°), `test_d` (207; T = 4 s), `test_e` (ön simülasyonun senaryosu; iz radarın 50 km güneyinden başlar, dönüşü radara 37–41 km uzakta).
- Ölçüm hataları beklenen dağılımda: `train_60k`'nın 9 milyon ölçümünde standart sapma beklenenin 0,9999 katı; menzil ile açı hataları arasında ve art arda adımlar arasında korelasyon yok.

**Tam SHA-256 özetleri** (`data/manifest.json` ile aynı):

| Set | Bayt | SHA-256 |
|---|---|---|
| `train_60k` | 532.917.223 | `7489b41176e2061f3da982c11711b28570e9ba047939bd68b16fce11df365102` |
| `validation` | 8.894.320 | `100f22c622cc8bd58db1d7788c6a7adb690a583928edce9a1f7ba12e23e129f7` |
| `test_a` | 8.891.713 | `b88397b0a5e7b304a61437bab6771f48e5982fdb05fe800e3680e7618f763a97` |
| `test_b` | 8.892.988 | `b7baf606941801e1ab3230129d464b3c0998eca5f9dcea34ef1fb6d26fe29d61` |
| `test_c_half` | 4.451.035 | `63e3e0ee29ff0586fb13bc3598f6fc7bedd65b055615cc3a760f5c436652b22c` |
| `test_c_double` | 4.448.647 | `3ec7f016552643351d36ef89a676606334e60f83517558de9a66771968422923` |
| `test_d` | 2.306.509 | `103bf13a9556270935126c7f95e7863631a5915fd3d27c95e249a600e44f405e` |
| `test_e` | 2.368.008 | `68cd4ebd9a48d07d4ef4a56bef8d83e88d8d7339f25060cdb66408d4266daa60` |

## Gerçek uçuş verisi (Faz 6)

Bu kart sentetik veriyi anlatır. Faz 6'nın gerçek setleri sentetik setlerle aynı dosya biçiminde ve aynı manifestte durur. Kısa özetleri bu bölümde; işlem hattının ayrıntıları ve sonuçlar `docs/notlar/faz-6.md` dosyasında.

| | |
|---|---|
| Kaynak | `traffic` 2.13 kütüphanesinin örnek ADS-B uçuşları (65 dosya; gürültülü, yerdeki, hava sahası, başarım, fr24 ve readsb örnekleri hariç). İndirme yok (karar 23). |
| Ham noktalar | `data/real/raw/traffic_samples.npz`: 1.783 uçuş, 792.910 nokta; SHA-256 `40b8c95e9d26d53930851347b4ed2884235f7a073c9ac994e7182dbdb5e9dfc8` |
| Sürüm | `real_v1`; ayar dosyası `configs/realdata.yaml` |
| Üretim | 9 Aralık 2026; commit `ab8fe2e`. Komutlar: `.venv-real\Scripts\python scripts/export_traffic_samples.py`, ardından `.venv\Scripts\python scripts/build_real_data.py` |
| Gerçek yörünge | ADS-B konumu, 1 s'ye enterpole edilip Savitzky–Golay ile yumuşatılmış (15 s, 3. derece) ve 2 s'de bir örneklenmiş. "Yaklaşık gerçek": Zaman damgaları tam saniye. |
| Radar | Sentetik setlerdeki gibi, eksen başına σ = 250 m; tohumlar 301–304 |
| Evre etiketleri | Yön değişiminden: Aynı yönde 0,5 °/s'yi aşan adımlar dönüş; evreler sentetik verideki kodla |

| Set | Günler | Kesit | Tohum | Bayt | SHA-256 |
|---|---|---|---|---|---|
| `real_train` | 6 gün, özel uçuşlar (2017–2020) | 54 | 301 | 542.650 | `de44a0b881d430f099363a4832cdaf3730053f84a192c9d2e5bef92592031884` |
| `real_validation` | SAVAN, 9 gün (2022) | 161 | 302 | 1.555.339 | `ffe425cbbcb628f355a3c4a0e5e87333686a812f9d8c91f3da3861d6eab9b00f` |
| `real_test` | 2021-10-07, Paris | 284 | 303 | 2.753.437 | `378877cad08537df3aa13248f1e8932c76d4606002e6bb645f4ba88c66989ef5` |
| `real_test_slow` | 2021-10-07, 100 m/s'den yavaş | 195 | 304 | 1.904.832 | `8a1f04841fcbe6f722fd5fea44e4749d170344fc8bf1a75c084b3e71e46c6277` |

- `real_test` ve `real_test_slow` kilitli; yalnızca `--final` ile okunur.
- **Sentetik veriden farkları:** Gerçek dönüşler daha yumuşak (dönüş adımlarının ortanca dönüş hızı 0,76–1,04 °/s, sentetikte 2,89 °/s). Yer hızı kesit içinde değişiyor (ortanca 28–48 m/s; sentetik izlerde hız sabit). Hareket yine iki boyutlu; irtifa kullanılmıyor.

### adsb.lol günleri (Faz 6 eki)

Karar 25 ve 27 ile eklenen setler. Kurallar `docs/analiz_plani_faz6_ek.md` dosyasında; işlem hattının ayrıntıları ve sonuçlar `docs/notlar/faz-6-ek.md` dosyasında.

| | |
|---|---|
| Kaynak | adsb.lol açık arşivi, `github.com/adsblol/globe_history_2026`, günlük "prod" sürümleri (gün başına iki parça, dört gün 14,3 GB). Lisans ODbL 1.0. Parçaların boyutları ve SHA-256 özetleri `configs/realdata_adsblol.yaml` içinde. |
| Seçim | Paris merkezine (48,8566° K, 2,3522° D) 200 km'den yakın noktalar; yalnızca uçağın kendi ADS-B yayını (`adsb_icao`). Parçalar, readsb'nin "stale" ve yeni uçuş ayağı işaretlerinde ve 35 s'den uzun boşlukta bölünür. |
| Ham noktalar | `data/real/raw/adsblol/paris_<gün>.npz`, dört dosya (32–35 MB); ortak SHA-256 `41f06b397226e4e928d450c3ee104cd18199008dd63ae361afd267965e09e2ad` |
| Sürüm | `real_v2`; ayar dosyası `configs/realdata_adsblol.yaml` |
| Üretim | 11 Aralık 2026; commit `6509911`. Komutlar: `.venv\Scripts\python -I scripts/extract_adsblol.py` (parçalar `data/real/raw/adsblol/<gün>/` altına indirilmiş olmalı), ardından `.venv\Scripts\python scripts/build_real_data.py --config configs/realdata_adsblol.yaml` |
| İşlem hattı | Faz 6'nınkiyle aynı; tek fark boşluk sınırı (5 s yerine 35 s; adsb.lol düz uçuşta en çok ~20 s'de bir nokta saklıyor). Zaman damgaları saniyenin yüzde biri hassasiyetinde. |
| Radar | Eksen başına σ = 250 m; tohumlar 311–313 |

| Set | Gün | Kesit | Tohum | Bayt | SHA-256 |
|---|---|---|---|---|---|
| `adsb_train` | 2026-11-18, 2026-11-25 | 7.059 | 311 | 67.318.312 | `c87bb2aad9be18047798cc2d407603def0accd081665e839c840809a2bab7508` |
| `adsb_validation` | 2026-12-02 | 3.311 | 312 | 31.561.239 | `14249679b59e378d22893c814d2b3ff1fcf2dcafe6d9e04e059fdf73aca2f819` |
| `adsb_test` | 2026-12-09 | 3.290 | 313 | 31.358.918 | `bbe4dcbc00981df518ba3198517059ff1861d16e6bc6ea4a6214fb89418088bf` |

- `adsb_test` kilitli; yalnızca `--final` ile okunur. Yavaş kesitler için ayrı set yok.
- Yumuşatma kontrolü: Ham noktalarla fark 7,1–7,5 m (karekök ortalama); dönüşte yana 5,0–5,4 m.
- Üç gün birbirine çok benziyor: ortanca hız 176–183 m/s, dönüş adımlarının payı %8–9, dönüş adımlarının ortanca dönüş hızı 0,94–0,99 °/s, yanal ivmenin %99'luk değeri 0,56–0,57 g. Test gününde kesit içindeki yer hızı değişiminin ortancası 26,8 m/s.
