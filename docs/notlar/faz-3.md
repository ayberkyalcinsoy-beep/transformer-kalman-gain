# Faz 3 notu: Öğrenilen kazanç çerçevesi ve GRU'lu KalmanNet

- **Tarih:** 3–4 Aralık 2026
- **Plandaki yeri:** `PLAN.md`, "Faz 3 — Öğrenilen kazanç çerçevesi ve GRU'lu KalmanNet"
- **Git etiketi:** `faz-3`
- **Sonuç:** Bitti ölçütü sağlandı. KalmanNet tarzı GRU (128 gizli birim, 30.000 eğitim izi), doğrulamada 168 m ile "KF, best q"yu (234 m) ve 7 modlu IMM'i (188 m) geçiyor. Üç tohum kararlı; doğrulama RMSE'leri arasındaki fark 0,29 m. Ama Test-E'nin dönüşünde GRU, IMM'den ve "KF, best q"dan kötü (264–307 m; IMM 198 m). Sebebi bulundu: Eğitim verisinde ilk dönüş, izin 30. ile 60. saniyeleri arasında başlıyor; ilk 60 saniyede dönmeyen iz hiç dönmüyor. Ağ bu kuralı öğrenmiş. Proje sahibi veriyi düzeltmeye karar verdi (veri v2); bu, Faz 4'ün ilk işi.

## Ne yapıldı

- **Sabit kazançlı Kalman filtresi (`filters/fixed_gain.py`):** Kazancı her adımda yeniden hesaplamayan, baştan bir kere hesaplanmış K₀ kazancını kullanan Kalman filtresi. K₀, "KF, best q" filtresinin (σa 11,6 m/s²) oturmuş kazancı: filtre uzun süre çalışınca kazancın vardığı sabit değer. Riccati denkleminden hesaplanıyor; Riccati denklemi, kovaryansın artık değişmediği durumu veren denklem. Her eksende konum kazancı 0,455, hız kazancı 0,0685 1/s (T = 2 s).
- **Öğrenilen kazançlı filtre (`learned/`):**
  - `filter.py`: Bütün öğrenilen yöntemlerin ortak filtresi. Tahmin adımı CV modeliyle; kazanç K = K₀ + ΔK; ΔK'yı ağ üretiyor. Ağın son katmanı sıfırla başlıyor; yani eğitimden önce filtre, sabit kazançlı Kalman filtresinin aynısı.
  - `features.py`: Ağın girdisi, KalmanNet'in dört özniteliği (öznitelik: ağa verilen girdi büyüklüğü): ardışık ölçüm farkı, inovasyon, son iki tahminin farkı ve son güncelleme miktarı. Konumlar 250 m'ye, hızlar 125 m/s'ye bölünüyor; böylece sayıların birimi kalmıyor. Hiçbiri mutlak konum taşımıyor.
  - `networks.py`: Ağların ortak arayüzü (`GainNetwork`) ve KalmanNet tarzı GRU. GRU, bir önceki adımların özetini bir iç bellekte taşıyan bir ağ türü (RNN). Yapı: bir giriş katmanı, GRU hücreleri, bir gizli katmanlı çıkış. Faz 4'teki transformer da aynı arayüzü uygulayacak.
  - `frame.py`: Her iz kendi başlangıç noktasına göre işleniyor (yerel çerçeve). Konumlar radardan 150 km'ye kadar uzak; ağ 32 bitlik sayılarla çalıştığı için büyük sayılar küçük farkları yutabilirdi. Kaydırma 64 bitle yapılıyor.
  - `data.py`: İzleri ya da iz parçalarını, ilk iki ölçümden başlatılmış ve yerel çerçevede, eğitime hazırlıyor.
  - `estimator.py`: Eğitilmiş filtre, öteki yöntemlerle aynı arayüzle (`StateEstimator`) değerlendiriliyor. Değerlendirme kodu değişmedi.
  - `training.py`: Eğitim döngüsü. Ayrıntısı aşağıda, "Eğitim nasıl yapılıyor" başlığında.
  - `checkpoints.py`: Eğitilmiş model; ağırlıkları, ayar dosyası ve tohumuyla `checkpoints/` altına yazılıyor.
- **Deney akışı (`experiments/`):**
  - `training.py`: Bir eğitim ayar dosyasını uçtan uca koşuyor ve kaydediyor (`scripts/train.py`).
  - `learning_checks.py`: Plandaki küçük kontrollerin 1, 2, 3 ve 6. maddeleri gerçek veride (`scripts/check_learning.py`). 4. ve 5. maddeler birim testi (`tests/test_learned_filter.py`).
  - `search.py`: Ayar araması (`scripts/search.py`). En çok 8 ayar, her biri bir tohumla; üç eğitim aynı anda.
  - `evaluate.py`, `reporting.py`: Yöntem grupları. Bir öğrenilen filtrenin üç tohumu bir grup; her ölçüt için tohumların ortalaması, en küçüğü ve en büyüğü raporlanıyor.
  - `factory.py`: Kayıt listelerine iki yeni yöntem türü: `fixed_gain_kalman` ve `learned_gain` (kaydedilmiş bir modeli yükler).
- **Şekiller (`visualization/training.py`):** Öğrenme eğrisi (her epoktan sonra eğitim ve doğrulama RMSE'si) ve filtrelerin adım adım hata eğrileri.
- **Ayar dosyaları:** `configs/train_gru.yaml` (model ve eğitim), `configs/learning_checks.yaml`, `configs/search_gru.yaml`, `configs/compare_gru.yaml` (üç tohum ile klasik yöntemlerin karşılaştırması).
- **Testler:** 247 testten 305 teste çıkıldı. Yeni test dosyaları:
  - `test_fixed_gain.py`: K₀, Riccati denkleminin çözümü; sabit kazançlı filtre, uzun süre çalışan Kalman filtresine yaklaşıyor.
  - `test_learned_filter.py`: Kontrol 4 ve 5; ağ kapalıyken sabit kazançlı filtreyle aynı sonuç; öznitelikler; yerel çerçeve.
  - `test_training.py`: Eğitim döngüsü: parçalar, aşamalar, erken durdurma, öğrenme hızı azaltma, ıraksama; kontrol 2 ve 6'nın küçük sürümleri.
  - `test_training_pipeline.py`: Küçük üretilmiş setlerle uçtan uca eğitim, öğrenme kontrolleri, ayar araması ve eğitilmiş modelin değerlendirilmesi.

### Eğitim nasıl yapılıyor

Önce birkaç terim:

- **Epok:** Eğitim setinin baştan sona bir kez geçilmesi.
- **Parti:** Ağırlıkların bir kez güncellendiği iz grubu; burada 64 iz.
- **Gradyan:** Kaybın her ağırlığa göre türevi; ağırlıkların hangi yöne değişmesi gerektiğini söyler. Kayıp, gerçek konuma göre ortalama karesel hata (m²).
- **Öğrenme hızı:** Ağırlıkların her güncellemede ne kadar değiştiği. İyileştirici (optimizer) Adam.
- **Tohum:** Rastgele sayı üretecinin başlangıç değeri. Aynı tohum aynı başlangıç ağırlıklarını ve aynı iz sırasını verir.

Eğitim iki aşamalı (PLAN.md):

1. 50 adımlık iz parçaları, 10 epok. Her iz üç parçaya bölünüyor; her parça kendi ilk iki ölçümünden başlıyor.
2. Tam izler (150 adım), en çok 300 epok.

Her epoktan sonra filtre bütün doğrulama izlerinde koşuyor; ölçüt, oturma süresinden sonraki havuzlanmış konum RMSE'si (Faz 2'deki ayar ölçütünün aynısı). En düşük doğrulama RMSE'sini veren epoğun ağırlıkları saklanıyor. Doğrulama RMSE'si iyileşmeyi bırakınca:

- her 5 iyileşmesiz epokta öğrenme hızı yarıya iniyor (en az 1e-5);
- 20 epok boyunca iyileşme olmazsa aşama bitiyor (erken durdurma). O sırada öğrenme hızı üç kez yarılanmış oluyor.
- 30.000 izlik aramadan itibaren bir epok, sayılan son iyileşmenin en az 0,1 m altına inerse iyileşme sayılıyor (aşağıda, "0,1 m kuralı").

Eğitim verisi 30.000 iz (`train_30k`), doğrulama 1.000 iz. İlk ayar araması ve öğrenme kontrolleri 10.000 izle yapıldı (aşağıda, "Eğitim verisi 30.000 iz").

Gradyan kırpma: Bir partinin gradyan büyüklüğü 1'i aşarsa 1'e indiriliyor.

Bütün eğitimler işlemcide, 3 iş parçacığıyla koşuyor; ayar aramasında üç eğitim aynı anda. Sebebi "Hesap bütçesi" bölümünde.

## Neden böyle yapıldı

- **K = K₀ + ΔK (karar 2):** Eğitimin başında filtre zaten düzgün bir Kalman filtresi; ağ yalnızca düzeltmeyi öğreniyor. Orijinal KalmanNet kazancı doğrudan üretiyor; iki yolun farkı Faz 5'teki ek analizde gösterilecek.
- **ΔK'nın hız satırları T'ye bölünüyor:** Konum kazancının birimi yok, hız kazancının birimi 1/s. Bölme, ağın bütün çıktılarını aynı büyüklükte tutuyor.
- **Öznitelikler ölçekleniyor, mutlak konum yok:** Ağ, izin nerede olduğundan bağımsız çalışıyor. Bir izi kaydırmak tahminleri aynı miktarda kaydırıyor; bunu bir test denetliyor.
- **Deterministik eğitim:** Aynı tohum aynı eğitimi vermeli (kontrol 6). PyTorch'un deterministik modu açık ve iş parçacığı sayısı ayar dosyasında sabit: işlemcide yuvarlama iş parçacığı sayısına bağlı (aşağıda, "Hesap bütçesi").
- **Seçim ölçütü Faz 2'dekiyle aynı:** Doğrulama setinde, oturma süresinden sonraki havuzlanmış RMSE. Klasik yöntemlerin ayarları da bu ölçütle seçildi; karşılaştırma adil.
- **Öğrenme hızı azaltma ve uzun eğitim:** İlk ayarda tam iz aşaması en çok 60 epok sürüyor, 10 epok iyileşme olmayınca duruyordu; öğrenme hızı sabitti. Proje sahibi, modelin öğrenebildiği kadar uzun eğitilmesini, öğrenmeyi bırakınca da durdurulmasını istedi. Bu yüzden:
  - Üst sınır 300 epoğa çıktı. Sınır yalnızca bir güvenlik; eğitimi erken durdurma bitiriyor.
  - Sabit öğrenme hızıyla uzun eğitim çoğunlukla yerinde sallanıyor: kontrol 3'teki sıçramalar buna örnek (aşağıda). Öğrenme hızı küçülünce ağırlıklar bir en iyi noktaya oturabiliyor.
  - Kontrol 2 sabit öğrenme hızıyla kaldı. Orada doğrulama izleri eğitim izlerinin kendisi ve bütün izler tek partide; her adımdaki küçük salınım öğrenme hızını düşürürdü. İlk koşunun eğrisi üzerinde sayıldığında, öğrenme hızı 132. epokta ilk kez, 2.000 epok boyunca 268 kez düşecekti. Kontrol, ağın öğrenip öğrenemediğini değil takvimi ölçmüş olurdu.
- **Ayar araması (en çok 8 ayar, birer tohum):** Faz 4'teki transformer aynı bütçeyi alacak (PLAN.md, Faz 4: adil karşılaştırma). Her ayar, aranan bütün değerleri kendisi yazıyor; arama, temel ayar dosyasında ne yazdığına bağlı değil.
- **Üç tohum:** PLAN.md'ye göre her model üç tohumla eğitiliyor; raporda ortalama ve yayılım veriliyor. Seçilen ayarın 1. tohumu, aramadaki eğitimin aynısı; iki koşunun aynı çıkması, ayrı süreçlerde de eğitimin tekrarlandığını gösteriyor.
- **Eğitim verisi 30.000 iz (öneriden sapma; 3 Aralık, proje sahibinin kararı):**
  - 10.000 izlik aramada ağ büyüdükçe hem doğrulama hatası düştü hem ezberleme arttı (tablo aşağıda, "Ezberleme"). Ağı küçültmek ezberlemeyi azaltır ama görülmemiş izlerde hatayı artırır. Ezberlemeyi azaltmanın asıl yolu daha çok veri.
  - Plan, daha çok veriyi Faz 5'te deneyecekti. Proje sahibi beklemeden veriyi artırmayı seçti.
  - Yeni set `train_30k`: eski setin tohumuyla 30.000 iz. Her izin rastgele akışı yalnızca tohuma ve izin sırasına bağlı; bu yüzden ilk 10.000 izi eski setin aynısı. Yeni veri kontrolü (`extended_sets`) bunu bayt bayt denetliyor.
  - Aynı 8 ayarla arama 30.000 izde yeniden yapıldı. 10.000 izlik arama kayıt olarak kaldı; seçimde kullanılmadı.
  - Transformer da 30.000 izle eğitilecek (Faz 4). RQ3'te iz sayıları 1.000, 3.000, 10.000 ve 30.000 (Faz 5).
  - `PLAN.md`, "Öneriden sapmalar" tablosuna yazıldı.
- **0,1 m kuralı (30.000 izlik aramadan itibaren):** 10.000 izlik aramada bazı eğitimler, doğrulama hatasını 10 cm'den küçük adımlarla düşürerek uzadı; bu küçük yeni en iyi değerlerin her biri erken durdurma sayacını sıfırlıyordu. Örnekler:
  - h32_l2'de 89. epoktan sonra 9 yeni en iyi değer geldi, her biri 2,3 cm ya da daha az. 184. epoğa kadar toplam düşüş 0,07 m (180,90 m'den 180,83 m'ye).
  - h64_l1_lr3e-4, 310 epokluk sınıra kadar sürdü. 68. epoktan sonraki 33 yeni en iyi değerin her biri 7 cm ya da daha az; toplam düşüş 0,69 m.

  Bu tür küçük kazançlar sayılınca erken durdurma hiç çalışmıyor. Artık bir epok, sayılan son iyileşmenin en az 0,1 m altına inerse "iyileşme" sayılıyor; öğrenme hızı azaltma ve erken durdurma bu sayıma göre işliyor. Saklanan ağırlıklar yine en düşük doğrulama hatasının ağırlıkları. 30.000 izde bir epok yaklaşık üç kat uzun; sayacı sıfırlayan her küçük kazanç, eğitimi 20 epok daha, 128 birimli ağda yarım saatten fazla uzatabilirdi.
- **Öğrenme kontrolleri 10.000 izde kaldı:** Kontroller 10.000 izle ve o günkü 64 birimlik GRU ile koşuldu ve kaydedildi. `configs/learning_checks.yaml` onları bu izlere ve bu ağa sabitliyor; kayıt aynı komutla yeniden üretilebiliyor (aşağıda, "Kontrolde bulunanlar", 6. madde). Yalnızca kontrol 3 veri boyutuna bağlı (dönüşsüz izlerin sayısı); kontrollerin amacı kodun öğrenip öğrenemediği, veri boyutu değil.
- **Kararlılık kuralı, tohumlar eğitilmeden önce yazıldı (`configs/compare_gru.yaml`):** Bitti ölçütündeki "kararlı" kelimesi şöyle sayıldı:
  - Üç tohumun her biri doğrulamada "KF, best q"yu geçiyor: genel RMSE'nin eşleştirilmiş farkının %95 aralığı sıfırın altında.
  - Hiçbir tohum ıraksamıyor ve üç tohumun genel doğrulama RMSE'si arasındaki fark (en büyük eksi en küçük), "KF, best q"ya göre ortalama kazançtan küçük. Yani sonuç tohuma bağlı değil.

## Ne çıktı

### Ayar araması (30.000 iz)

`results/runs/2026-12-03_search_gru_30k` (commit `aa87b0f`). Her ayar bir eğitim, tohum 1. Seçim kuralı: doğrulamada, oturma süresinden sonraki en düşük genel RMSE. Eğitimden önce (K₀) doğrulama RMSE'si 234,0 m.

| Ayar | Parametre | Doğrulama RMSE (m) | Eğitim izleri RMSE (m) | Ezberleme (m) | En iyi epok / epok | Süre (dk) |
|---|---|---|---|---|---|---|
| h32_l1 | 8.072 | 178,0 | 176,3 | 1,3 | 90 / 101 | 121 |
| h64_l1 | 30.472 | 169,5 | 167,3 | 1,6 | 92 / 93 | 129 |
| h128_l1 (seçilen) | 118.280 | 168,2 | 164,3 | 3,3 | 58 / 66 | 109 |
| h32_l2 | 14.408 | 177,1 | 175,2 | 1,4 | 102 / 107 | 168 |
| h64_l2 | 55.432 | 170,5 | 166,9 | 3,1 | 84 / 88 | 172 |
| h128_l2 | 217.352 | 168,6 | 164,0 | 4,1 | 31 / 51 | 134 |
| h64_l1_lr3e-4 | 30.472 | 176,0 | 174,0 | 1,4 | 103 / 111 | 132 |
| h64_l1_lr3e-3 | 30.472 | 168,9 | 165,9 | 2,5 | 58 / 62 | 77 |

- Seçilen ayar h128_l1: 128 gizli birim, 1 katman, öğrenme hızı 0,001. `configs/train_gru.yaml` bu ayarı eğitiyor; bir test, onun aramadaki eğitimin ayar dosyasıyla aynı olduğunu denetliyor.
- İlk üç ayar birbirine yakın: h128_l1 168,2 m, h128_l2 168,6 m, h64_l1_lr3e-3 168,9 m. Aradaki farklar (0,47 ve 0,78 m), seçilen ayarın üç tohumu arasındaki farkla (0,29 m; aşağıda) aynı büyüklükte. Yani ilk üçün sıralaması tohum şansına bağlı olabilir; üçü de aynı derecede iyi sayılmalı. Seçim kuralı önceden yazıldığı gibi uygulandı.
- Hiçbir eğitim 300 epoğa varmadı; hepsini erken durdurma bitirdi. Tam iz aşaması en çok 101 epok sürdü.

### Üç tohum

Seçilen ayar (h128_l1) `configs/train_gru.yaml` ile üç tohumda eğitildi; üç eğitim aynı anda koştu (`results/runs/2026-12-03_gru_30k_seed1`, `_seed2`, `_seed3`; commit `864fb7f`).

| Tohum | Doğrulama RMSE (m) | Eğitim izleri RMSE (m) | Ezberleme (m) | En iyi epok / epok | Süre (dk) |
|---|---|---|---|---|---|
| 1 | 168,2 | 164,3 | 3,3 | 58 / 66 | 121 |
| 2 | 168,5 | 163,3 | 4,7 | 54 / 74 | 131 |
| 3 | 168,5 | 163,3 | 4,6 | 47 / 67 | 122 |

- Üç tohumun doğrulama RMSE'si arasındaki fark 0,29 m. Eğitimden önce (K₀) eğitim izlerinde 233,5 m, doğrulamada 234,0 m.
- 1. tohum, aramadaki h128_l1 eğitiminin aynısı: Epok epok aynı kayıplar ve bit bit aynı ağırlıklar. İki model dosyası yalnızca koşu adında ve commit'te farklı. Yani eğitim ayrı bir süreçte, başka eğitimlerle yan yana koşarken de aynı sonucu veriyor.
- Ezberleme 3,3–4,7 m; tohuma göre değişiyor.

### Klasik yöntemlerle karşılaştırma

Komut: `scripts/evaluate.py --config configs/compare_gru.yaml` (`results/runs/2026-12-04_compare_gru`, commit `864fb7f`). Konum RMSE'si (m), %95 bootstrap aralığıyla.

**Doğrulama seti (1.000 iz):**

| Yöntem | Genel | Düz | Dönüş | Dönüş sonrası | µs/adım |
|---|---|---|---|---|---|
| KF, best q (σa 11,6) | 234 [233, 235] | 216 [215, 217] | 255 [253, 257] | 227 [225, 229] | 24 |
| KF, fixed gain K0 | 234 [233, 235] | 216 [215, 217] | 255 [253, 257] | 227 [225, 229] | 3 |
| IMM, CV + CT (7 modes) | 188 [187, 189] | 157 [156, 159] | 207 [205, 209] | 197 [195, 199] | 467 |
| GRU, seed 1 | 168 [167, 170] | 136 [134, 139] | 191 [189, 193] | 173 [171, 175] | 212 |
| GRU, seed 2 | 168 [167, 170] | 137 [135, 139] | 190 [189, 192] | 174 [172, 176] | 203 |
| GRU, seed 3 | 168 [167, 170] | 137 [135, 139] | 190 [189, 192] | 174 [172, 175] | 217 |

Eşleştirilmiş farklar (aynı izlerde birinci yöntemin RMSE'si eksi ikincininki):

| Karşılaştırma | Genel | Düz | Dönüş | Dönüş sonrası |
|---|---|---|---|---|
| GRU, seed 1 − KF, best q | −66 [−67, −64] | −80 [−82, −78] | −64 [−66, −62] | −54 [−56, −52] |
| GRU, seed 2 − KF, best q | −66 [−67, −64] | −79 [−81, −77] | −64 [−66, −63] | −53 [−55, −51] |
| GRU, seed 3 − KF, best q | −66 [−67, −64] | −79 [−81, −77] | −64 [−66, −63] | −53 [−55, −52] |
| GRU, seed 1 − IMM, 7 mod | −20 [−21, −19] | −21 [−23, −20] | −16 [−17, −15] | −24 [−26, −23] |
| GRU, seed 2 − IMM, 7 mod | −20 [−20, −19] | −20 [−22, −19] | −16 [−17, −15] | −24 [−25, −22] |
| GRU, seed 3 − IMM, 7 mod | −20 [−20, −19] | −20 [−22, −19] | −16 [−18, −15] | −24 [−25, −22] |

- Doğrulamada GRU her evrede en iyi yöntem. "KF, best q"dan genelde 66 m, IMM'den 20 m iyi; bütün fark aralıkları sıfırın altında.
- En büyük kazanç düz uçuşta: GRU 136–137 m, IMM 157 m, "KF, best q" 216 m. Dönüşte GRU 190–191 m, IMM 207 m.
- Tohumlar arasındaki fark her evrede en çok 0,9 m.
- Sabit kazançlı filtre (K₀), "KF, best q" ile aynı sonucu veriyor (fark 0,5 m'den az): Oturma süresinden sonra Kalman filtresinin kazancı zaten K₀'a oturmuş.
- Çalışma süresi (kaba gösterge): GRU adım başına yaklaşık 0,2 ms; IMM'in yarısından az, Kalman filtresinin yaklaşık 9 katı.

**Test-E (300 koşu):** Dönüş 120. ile 180. saniyeler arasında; pencereler ve toparlanma eşiği Faz 2'dekiyle aynı. "KF, fixed gain K0" satırı "KF, best q" ile aynı olduğu için yazılmadı.

| Yöntem | Genel | Dönüş öncesi | Dönüşte | Dönüş sonrası | Tepe hata | Tepe anı | Toparlanma | µs/adım |
|---|---|---|---|---|---|---|---|---|
| KF, best q | 221 [219, 223] | 218 [215, 221] | 232 [228, 236] | 216 [214, 219] | 250 [246, 267] | 52 s | 2 s | 32 |
| IMM, CV + CT (7 modes) | 165 [163, 167] | 140 [136, 143] | 198 [194, 202] | 157 [154, 160] | 262 [251, 277] | 16 s | 2 s | 462 |
| GRU, seed 1 | 196 [193, 200] | 135 [131, 140] | 286 [278, 293] | 153 [149, 156] | 555 [536, 576] | 18 s | 2 s | 210 |
| GRU, seed 2 | 210 [207, 214] | 135 [130, 139] | 307 [300, 314] | 168 [164, 171] | 611 [594, 628] | 18 s | 2 s | 205 |
| GRU, seed 3 | 184 [181, 187] | 134 [129, 138] | 264 [258, 271] | 143 [140, 146] | 539 [520, 557] | 18 s | 2 s | 210 |

- Dönüşten önce GRU en iyi: 134–135 m; IMM 140 m, "KF, best q" 218 m.
- Dönüşte GRU en kötü: 264–307 m; IMM 198 m, "KF, best q" 232 m. IMM'e göre fark +67 ile +109 m; üçünün de aralığı sıfırın üstünde. Tepe hata 539–611 m, dönüş başladıktan 18 s sonra; klasik yöntemlerde 250–262 m.
- Tohumlar doğrulamada 1 m'den az ayrışıyor, Test-E'nin dönüşünde ise 43 m.
- Dönüşten sonra 1. ve 3. tohum IMM'den iyi (153 ve 143 m; IMM 157 m), 2. tohum kötü (168 m). Toparlanma hepsinde 2 s: Dönüş bitince eğri zaten eşiğin altında.

### Dönüş zamanı taraması: GRU, Test-E'de neden geride kalıyor?

`results/runs/2026-12-04_gru_turn_start_sweep` (commit `864fb7f`; betik ve çıktısı kaydın içinde).

**Varsayım:** Test-E dönüşten önce 120 s düz uçuyor. Eğitim verisinde ise (`configs/datasets.yaml`) ilk dönüş izin 30. ile 60. saniyeleri arasında başlıyor, dönüşler arasındaki düz bölümler 20–80 s sürüyor ve izlerin %10'u hiç dönmüyor. Yani ilk 60 saniyede dönmeyen bir eğitim izi hiç dönmüyor; 80 s'den uzun düz uçuştan sonra gelen bir dönüş de eğitimde yok. Ağ bu kuralı öğrenmiş olabilir: Uzun süre düz uçan bir izde "bu iz dönmeyecek" diye kazancını küçük tutuyor olabilir.

**Deney:** Test-E senaryosu (110 m/s, 60 s boyunca 3 °/s, 180°), dönüş başka anlarda başlayacak şekilde yeniden uçuruldu: dönüşten önce 40, 60, 80, 100, 120 (Test-E'deki gibi) ve 140 s düz uçuş; toplam 270 s. Her başlama anı için 300 koşu, tohum 4242. Her koşunun gürültüsü bütün başlama anlarında aynı. Oturma süresi, 40 s'deki dönüşün de bir "dönüş öncesi" penceresi olsun diye rastgele setlerdeki gibi 20 s. Yöntemler: karşılaştırmadaki yöntemler ve 10.000 izlik aramadan iki model (h128_l1 ve o aramanın seçtiği h64_l1_lr3e-3).

![Dönüş başlama anına göre dönüşteki RMSE ve tepe hata](../../results/runs/2026-12-04_gru_turn_start_sweep/figures/turn_start_sweep.png)

Dönüşteki RMSE (m), dönüşün başlama anına göre:

| Yöntem | 40 s | 60 s | 80 s | 100 s | 120 s | 140 s |
|---|---|---|---|---|---|---|
| KF, best q | 230 | 232 | 233 | 233 | 233 | 232 |
| IMM, CV + CT (7 modes) | 196 | 196 | 195 | 196 | 196 | 197 |
| GRU, seed 1 | 180 | 184 | 210 | 252 | 276 | 293 |
| GRU, seed 2 | 179 | 182 | 236 | 282 | 301 | 316 |
| GRU, seed 3 | 179 | 181 | 218 | 243 | 256 | 271 |
| GRU (10.000 iz), h128_l1 | 185 | 186 | 206 | 249 | 283 | 309 |
| GRU (10.000 iz), h64_l1_lr3e-3 | 184 | 189 | 209 | 254 | 277 | 297 |

Aralıklar ve tepe hata tablosu kaydın `summary.md` dosyasında.

- **Dönüş eğitimdeki aralıkta başlarsa (40 ve 60 s) GRU en iyi:** Dönüşte 179–184 m; IMM 196 m, "KF, best q" 230–232 m. Tepe hata 208–216 m; klasik yöntemlerde 244–255 m. Tohumlar dönüşte 3 m içinde.
- **80 s'den sonra GRU'nun hatası, dönüşten önceki düz uçuşla büyüyor:** Dönüşte 80 s'de 210–236 m, 100 s'de 243–282 m, 120 s'de 256–301 m, 140 s'de 271–316 m. 120 s'de tepe hata 515–589 m. Klasik filtreler başlama anından etkilenmiyor ("KF, best q" 230–233 m, IMM 195–197 m): İzin ne kadar süredir düz uçtuğunu hatırlamıyorlar.
- **120 s, Test-E'yi başka gürültüyle tekrarlıyor:** Dönüşte 256–301 m; Test-E'de 264–307 m.
- **Tohumlar yalnızca eğitimdeki aralığın dışında ayrışıyor:** Orada veri, ağın ne yapacağını belirlemiyor.
- **Daha çok veri bunu düzeltmiyor:** 10.000 izle eğitilen iki model aynı eğriyi izliyor (120 s'de 283 ve 277 m). Aynı üreteçten üç kat veri eğriyi değiştirmedi.

**Sonuç:** GRU, eğitim verisini üreten programın zamanlamasını öğrenmiş: Uzun düz uçuştan sonra izi "hiç dönmeyecek" sayıp kazancını küçük tutuyor. Bu bir kısayol (ağın, görevin kendisi yerine verideki tesadüfi bir düzeni öğrenmesi). Ezberleme değil: Kural bu üreteçten gelen her izde geçerli, doğrulama setinde de. Bu yüzden doğrulama setiyle yapılan seçim bunu göremiyor. Gerçek uçuşlar böyle bir kurala uymuyor.

**Karar (4 Aralık, proje sahibi):**

- Veri düzeltilecek (veri v2): Düz bölümlerin ve dönüşlerin zamanlaması, dönüşün ne zaman geleceğini ele vermemeli. Yeni veri tasarımı uygulanmadan önce proje sahibinin onayına sunulacak. Bu, Faz 4'ün ilk işi (aşağıda, "Sonraki fazlar için notlar").
- Faz 3 bu sonuçlarla ve bu bulguyla kapanıyor; bu fazın kayıtları olduğu gibi kalıyor.
- Eğitim verisi 30.000 izde kalıyor; sonraki fazlarda gerekirse 50.000–60.000 izle de eğitilecek.

### Hesap bütçesi

Fazın ilk işi, bir eğitim epoğunun süresini ölçmekti (`results/runs/2026-12-03_compute_budget`; 10.000 iz, 64 birimli GRU):

- **GPU işlemciden yavaş:** Bir epok GPU'da 45 s, işlemcide (10 iş parçacığı) 24–26 s. Filtre adım adım ilerliyor ve her adım birkaç küçük işlemden oluşuyor; GPU, bu işlemleri başlatan işlemciyi bekliyor. Parti 32 ize inince GPU süresi iki katına çıktı.
- **En verimli düzen:** Üç eğitim aynı anda, her biri işlemcide 3 iş parçacığıyla. Her eğitimin bir epoğu 33 s; makine açısından bir epok ortalama 11 s'ye denk geliyor. Üç eğitim aynı anda GPU'da ise her biri 73 s.
- **İş parçacığı sayısı sabit:** İşlemcide yuvarlama, iş parçacığı sayısına bağlı (bir epoktan sonra 10 iş parçacığıyla 201,4 m, 5 ile 202,3 m, 3 ile 202,8 m). Sayı sabitken her süreçte aynı sonuç çıkıyor; ayar dosyası 3 iş parçacığını sabitliyor.
- **30.000 izde:** Üç eğitim aynı anda koşarken tam iz aşamasında bir epok (ortanca) 1 katmanlı ağlarda 73–101 s, 2 katmanlılarda 95–160 s. Aramanın 8 eğitimi tek tek toplam 1.042 dakika (17,4 saat) sürdü; üçer üçer koşunca arama 6 saat 35 dakikada bitti.
- **Bellek:** Bir eğitim süreci (128 birimli GRU, 30.000 iz) yaklaşık 2,9 GB bellek ayırıyor; tohum eğitimleri sırasında 5 dakikada bir ölçüldü, en yüksek değer 3,1 GB. Bilgisayarda 15,7 GB fiziksel bellek var; arama sırasında öteki programlarla birlikte ayrılan bellek 29 GB'a çıktı. Fazlası sayfa dosyasına gitti (sayfa dosyası: diskte, belleğin uzantısı olarak kullanılan dosya). Windows bu dosyayı kendiliğinden büyüttü; eğitimler kesilmedi.

### Ezberleme (proje sahibinin isteğiyle eklendi)

Ezberleme, modelin eğitimde gördüğü izlerde görmediği izlerden daha iyi olması. Ölçüsü (`docs/olcutler.md`): eğitimden sonra "doğrulama eksi eğitim izleri" RMSE farkı, eğitimden önceki aynı farktan ne kadar büyük. Eğitimden önce filtre sabit kazançlı Kalman filtresi (K₀); onda iki set neredeyse eşit zorlukta: doğrulamada 234,0 m; eğitim izlerinde 233,7 m (ilk 10.000 iz, fark +0,31 m) ve 233,5 m (30.000 iz, fark +0,53 m). Eğitim ölçümleri her epokta aynı (PLAN.md, karar 7); ağ, ölçüm gürültüsünün kendisini de ezberleyebilir.

Bu ölçüm, 10.000 izlik arama başladıktan sonra eklendi. Bu yüzden o aramanın 8 modeli sonradan ölçüldü (`results/runs/2026-12-03_search_gru_memorization`):

| Ayar | Parametre | Doğrulama RMSE (m) | Eğitim izleri RMSE (m) | Ezberleme (m) | K₀'a göre doğrulama kazancındaki payı |
|---|---|---|---|---|---|
| h32_l1 | 8.072 | 182,3 | 179,7 | 2,3 | %4,5 |
| h64_l1 | 30.472 | 177,2 | 172,4 | 4,6 | %8,0 |
| h128_l1 | 118.280 | 174,2 | 166,8 | 7,1 | %11,8 |
| h32_l2 | 14.408 | 180,8 | 177,6 | 2,9 | %5,4 |
| h64_l2 | 55.432 | 175,4 | 170,1 | 4,9 | %8,4 |
| h128_l2 | 217.352 | 174,9 | 166,0 | 8,6 | %14,5 |
| h64_l1_lr3e-4 | 30.472 | 182,7 | 180,0 | 2,4 | %4,7 |
| h64_l1_lr3e-3 (aramanın seçtiği) | 30.472 | 172,7 | 165,9 | 6,5 | %10,7 |

- Ezberleme, öğrenmenin görülmemiş izlere taşınmayan kısmı; öğrenmenin kendisi değil. Seçilen ayar örneği: eğitim izlerinde K₀'a göre 67,8 m, görülmemiş doğrulama izlerinde 61,3 m iyileşti. 61,3 m gerçek öğrenme; aradaki 6,5 m yalnızca eğitim izlerinde görülen fazladan iyileşme. (Proje sahibinin uyarısı, 3 Aralık: öğrenmeyi ezberleme sanmamak.)
- Varsayılan öğrenme hızında (0,001) ağ büyüdükçe ezberleme artıyor: 32 gizli birimde 2–3 m, 64'te 5 m kadar, 128'de 7–9 m. Büyük ağlar eğitim izlerinde doğrulamadakinden daha çok kazanıyor, ama doğrulamada yine daha iyiler.
- Bu desen, verinin sınırlı olduğunu gösteriyor: Ağı küçültmek ezberlemeyi azaltır ama görülmemiş izlerde hatayı artırır. Ezberlemeyi azaltmanın asıl yolu daha çok veri. Proje sahibi bu ölçümden sonra eğitim verisini 30.000 ize çıkardı (yukarıda, "Eğitim verisi 30.000 iz").
- Seçim kuralı değişmedi: en düşük doğrulama RMSE'si. Ezberleme raporlanıyor, seçimde kullanılmıyor.

**Ölçü güvenilir mi?** Proje sahibi, öğrenmeyi ezberleme sanmamak için bunun denetlenmesini istedi. Doğrulama seti 1.000 iz; birkaç metrelik bir fark şanstan da çıkabilir. Ayrıca saklanan epok ve seçilen ayar doğrulamaya bakılarak seçildi; bu yüzden doğrulama RMSE'si iyimser, ezberleme de olduğundan küçük görünebilirdi. Bu yüzden 10.000 izlik 8 model, hiç görmedikleri ve hiçbir seçimde kullanılmamış 20.000 izde yeniden ölçüldü: `train_30k`'nın 10.000–29.999. izleri (`results/runs/2026-12-03_search_gru_unseen_tracks`). Bu izler aynı üreteçten, aynı ayarlarla geliyor.

- İki ölçü uyuşuyor: Her ayarda görülmemiş izlerle ölçülen ezberleme, doğrulamayla ölçülenden en çok 0,4 m farklı (2,1–8,2 m ve 2,3–8,6 m). Yani ezberleme gerçek, şanstan gelmiyor. Doğrulamaya bakarak seçim yapmak da onu gizlememiş.
- Öğrenmenin büyük kısmı gerçek: Modeller görmedikleri izlerde K₀'a göre 51,5–61,3 m iyileşiyor. Ezberleme, bunun üstüne yalnızca eğitim izlerinde gelen 2–8 m. Seçilen ayarda görülmemiş izlerde 61,3 m iyileşme var, eğitim izlerinde 6,5 m daha.
- Bütün modeller görülmemiş izlerde doğrulamadakinden 0,3–1,0 m daha iyi; K₀ da 0,6 m daha iyi. Yani doğrulama izleri biraz daha zor; seçim, doğrulama RMSE'sini iyimser yapmamış.

**30.000 izle:** Aynı 8 ayar 30.000 izle yeniden eğitildi (`results/runs/2026-12-03_search_gru_30k`). Bu kez her eğitim kendi ezberlemesini ölçtü.

| Ayar | Parametre | Doğrulama RMSE, 10.000 iz (m) | Doğrulama RMSE, 30.000 iz (m) | Ezberleme, 10.000 iz (m) | Ezberleme, 30.000 iz (m) |
|---|---|---|---|---|---|
| h32_l1 | 8.072 | 182,3 | 178,0 | 2,3 | 1,3 |
| h64_l1 | 30.472 | 177,2 | 169,5 | 4,6 | 1,6 |
| h128_l1 | 118.280 | 174,2 | 168,2 | 7,1 | 3,3 |
| h32_l2 | 14.408 | 180,8 | 177,1 | 2,9 | 1,4 |
| h64_l2 | 55.432 | 175,4 | 170,5 | 4,9 | 3,1 |
| h128_l2 | 217.352 | 174,9 | 168,6 | 8,6 | 4,1 |
| h64_l1_lr3e-4 | 30.472 | 182,7 | 176,0 | 2,4 | 1,4 |
| h64_l1_lr3e-3 | 30.472 | 172,7 | 168,9 | 6,5 | 2,5 |

- Üç kat veriyle her ayarın doğrulama hatası 3,7–7,8 m düştü. Ezberleme her ayarda azaldı: 10.000 izde 2,3–8,6 m, 30.000 izde 1,3–4,1 m. Ortalama olarak yarıya indi; sekiz ayarın beşinde yarıdan fazla azaldı.
- Büyük ağlar yine daha çok ezberliyor, ama 30.000 izle 128 birimli ağ (3,3 m), 10.000 izde seçilen 64 birimli ağdan (6,5 m) daha az ezberliyor.
- İki arama iki şeyde farklı: veri miktarı ve 0,1 m kuralı. Kural, eğitimin ne zaman durduğunu ve öğrenme hızının ne zaman düştüğünü değiştiriyor; saklanan ağırlıklar yine en düşük doğrulama hatasının ağırlıkları. Bu kayıtlarla iki etki birbirinden ayrılamıyor.

### Öğrenme kontrolleri (gerçek veri)

Kontroller iki kez koşuldu. Geçme kuralları ilk koşudan önce yazılmıştı (`configs/learning_checks.yaml`).

- `results/runs/2026-12-03_learning_checks` (commit `3b51adb`): sabit öğrenme hızıyla.
- `results/runs/2026-12-03_learning_checks_2` (commit `33b2b41`): öğrenme hızı azaltma eklendikten sonra. Asıl sonuç bu.

| Kontrol | Soru | Sonuç (2. koşu) | Geçme kuralı |
|---|---|---|---|
| 1 | Ağ kapalıyken (ΔK = 0) filtre, sabit kazançlı Kalman filtresinin aynısı mı? | Geçti. 1.000 doğrulama izinde en büyük konum farkı 0,0085 m; iki RMSE de 233,99 m | En çok 0,1 m (ağ 32 bit, filtre 64 bit) |
| 2 | Ağ 16 eğitim izini ezberleyebiliyor mu? | Geçti. Aynı izlerde RMSE 232,1 m'den 49,1 m'ye indi (2.000 epoğun 1.951.'sinde; başlangıcın %21'i) | Başlangıcın en çok %50'si |
| 3 | Dönüşsüz izlerde eğitilince düşük q'lu Kalman filtresine yaklaşıyor mu? | Geçti. Dönüşsüz 109 doğrulama izinde 95,9 m; düşük q'lu Kalman filtresi 116,2 m, sabit kazançlı filtre 215,3 m. Aradaki farkın %120'sini kapatıyor | Farkın en az %80'i |
| 6 | Aynı tohum aynı eğitimi veriyor mu? | Geçti. 1. tohum iki kez: aynı kayıplar, aynı ağırlıklar. 2. tohum: farklı kayıplar | Birebir aynı |

- **Kontrol 2 iki koşuda birebir aynı:** 2.000 epoğun hepsinde eğitim ve doğrulama RMSE'si ile gradyan büyüklükleri aynı. İki koşu arasında kod değişti, ama sabit öğrenme hızında aynı hesap yapılıyor.
- **Kontrol 3'te ağ, düşük q'lu filtreyi geçiyor:** Dönüşsüz izler kusursuz doğrular. Bunlar için q ne kadar küçükse Kalman filtresi o kadar iyi. Süreç gürültüsü sıfıra yaklaşınca filtre bütün geçmiş ölçümlere bir doğru oturtuyor; kazancı iz yaşlandıkça küçülüyor. Aynı 109 izde ayrıca ölçüldü (`results/runs/2026-12-03_straight_q`):

  | σa (m/s²) | 11,6 | 0,5 | 0,2 | 0,1 | 0,05 | 0,02 ve altı |
  |---|---|---|---|---|---|---|
  | RMSE (m) | 215,3 | 116,2 | 103,0 | 97,4 | 95,2 | 94,7 |

  Yani bu izlerde bir Kalman filtresinin varabileceği en iyi değer 94,7 m. Ağ 95,9 m ile bu sınıra 1,2 m yakın. Kontroldeki kıyas filtresi (σa 0,5) bu izler için en iyi filtre olmadığından ağ onu geçebiliyor.
- **Öğrenme hızı azaltma, kontrol 3'teki sıçramaları giderdi:**
  - İlk koşuda (sabit hız) tam iz aşamasında doğrulama RMSE'si dört kez, o ana kadarki en iyinin 1,2 katını aştı; en yükseği 222,7 m. Aşama 19 epok sürdü; sonuç 103,9 m.
  - İkinci koşuda öğrenme hızı 11., 21., 31., 44. ve 49. epoklarda yarıya indi (1e-3'ten 3,1e-5'e). Tam iz aşaması 43 epok sürdü, hiçbir epok en iyinin 1,2 katını aşmadı (en yükseği 115,1 m). Sonuç 95,9 m.
  - 50 adımlık parça aşamasındaki sıçramalar iki koşuda aynı (4., 6. ve 8. epoklarda 350, 331 ve 488 m), çünkü öğrenme hızı o aşamada henüz düşmemişti.
- **Sıçramaların sebebi (ilk koşuda incelendi):** Dönüşsüz izlerde en iyi hız kazancı çok küçük, yaklaşık 0,0015 1/s. Tek bir güncelleme onu eksiye çevirebiliyor. Sıçrayan epokta hız kazancı iz adımlarının %60,2'sinde eksiydi; filtre ıraksadı ve RMSE 103,9'dan 219,5 m'ye çıktı. Hata birkaç ize değil, çok sayıda ize yayılmıştı: en kötü 10 iz karesel hatanın %27'si.

## Bitti ölçütlerinin kontrolü

| Ölçüt | Durum | Nasıl denetlendi |
|---|---|---|
| GRU'lu KalmanNet doğrulama setinde, doğrulamada en iyi q'lu Kalman filtresini geçiyor | Sağlandı | Genel RMSE'nin eşleştirilmiş farkı (GRU eksi "KF, best q"): 1. tohum −65,8 m [−67,0; −64,5], 2. tohum −65,5 m [−66,8; −64,2], 3. tohum −65,5 m [−66,8; −64,2]. Üç aralık da sıfırın altında. Her evrede de öyle (yukarıdaki fark tablosu). |
| Eğitim üç tohumda da kararlı | Sağlandı | Kural, tohumlar eğitilmeden önce yazıldı (`configs/compare_gru.yaml`, commit `91509f7`). (1) Her tohum "KF, best q"yu geçiyor (üstteki satır). (2) Hiçbiri ıraksamadı: Üç eğitim de hatasız bitti; kayıp ve gradyan hep sonlu kaldı. Tam iz aşamasında hiçbir epoğun doğrulama RMSE'si, o ana kadarki en iyi değeri %2'den fazla aşmadı (en çok 1,003, 1,019 ve 1,013 katı). (3) Tohumlar arasındaki fark 0,29 m; "KF, best q"ya göre ortalama kazanç 65,6 m. |

Plandaki işler tek tek:

| Plandaki madde | Durum ve yeri |
|---|---|
| Filtre: tahmin CV modeliyle; güncelleme x̂ = x̂⁻ + K (z − H x̂⁻); K ağdan | Yapıldı. `learned/filter.py` |
| Öznitelikler KalmanNet'teki gibi; ölçekli; ağ mutlak konumu görmüyor | Yapıldı. `learned/features.py`; izi kaydırınca tahminin aynı miktarda kaydığını `tests/test_learned_filter.py` denetliyor |
| K = K₀ + ΔK; son katman sıfırla başlıyor | Yapıldı. Kontrol 1: Ağ kapalıyken sabit kazançlı filtreden en çok 0,0085 m farklı |
| Kayıp: konum MSE'si (isteğe bağlı hız terimi) | Konum MSE'si. Hız terimi kullanılmadı ("Bekleyenler") |
| Eğitim: Adam, öğrenme hızı 1e-3 civarı, gradyan kırpma, parti 32–64, erken durdurma; önce kısa parçalar, sonra tam izler | Yapıldı. Adam, 1e-3, kırpma eşiği 1, parti 64; 50 adımlık parçalarla 10 epok, sonra tam izler |
| Erken durdurma ayrıntısı: öğrenme hızı yarılanıyor, 20 epok, 0,1 m kuralı | Yapıldı. `learned/training.py`; `tests/test_training.py` |
| Her model 3 tohumla; raporda ortalama ve yayılım | Yapıldı. Yukarıda, "Üç tohum"; raporlar tohumların ortalamasını, en küçüğünü ve en büyüğünü veriyor |
| Ezberleme ölçümü | Yapıldı. Her eğitim kaydında; tanım `docs/olcutler.md` |
| Eğitim verisi 30.000 iz; arama aynı 8 ayarla yeniden | Yapıldı. `train_30k`; `results/runs/2026-12-03_search_gru_30k` |
| K₀: doğrulamada en iyi q'lu Kalman filtresinin oturmuş kazancı | Yapıldı. `filters/fixed_gain.py`; `tests/test_fixed_gain.py` |
| Ölçekleme kuralı: σ = 250 m | Yapıldı. Konumlar 250 m'ye, hızlar 125 m/s'ye bölünüyor |
| Adlandırma "KalmanNet tarzı GRU"; isteğe bağlı resmi KalmanNet kodu | Adlandırma raporlarda böyle. Resmi kod koşulmadı ("Bekleyenler") |
| Hesap bütçesi (fazın ilk işi) | Yapıldı. `results/runs/2026-12-03_compute_budget`; yukarıda, "Hesap bütçesi" |
| Önce küçük kontroller (1–6) | Yapıldı. 1, 2, 3 ve 6 gerçek veride (yukarıda); 4 ve 5 birim testi (`tests/test_learned_filter.py`) |
| Çıktılar: `learned/`, `scripts/train.py`, eğitim eğrileri, kaydedilmiş modeller (ağırlıklar, ayar dosyası, tohum) | Yapıldı. Eğitim eğrileri her eğitim kaydının `figures/` klasöründe. Her model klasöründe `model.pt` (ağırlıklar, tohum, commit) ve `config.yaml` |

**Testler:** 305 testin hepsi geçiyor; bu bilgisayarda yaklaşık 65 s sürüyor. Test kapsamı %100: paketteki 3.528 çalıştırılabilir satırın ve 648 dalın hepsi testler sırasında en az bir kez çalışıyor.

**Testler hatayı yakalıyor mu?** Kod 72 yerden bilerek ve geçici olarak bozuldu: Faz 2'nin 29 hatası yeniden, bu fazın kodu için 43 yeni hata. Her bozulmadan sonra testler koşuldu, ardından kod eski hâline getirildi. Deneme, deponun ayrı bir kopyasında, commit `e843b45` üzerinde yapıldı; çalışma klasörüne dokunulmadı. Testler ilk başarısızlıkta durduruldu (`pytest -x`); tabloda her hata için başarısız olan ilk test var.

- İlk denemede 72 hatanın 68'i yakalandı. Faz 2'nin 29 hatasının hepsi yine yakalandı.
- Kaçan dördü için test eklendi (aşağıda, 7. madde); dördü yeniden denendi ve yakalandı. Sonuç: 72'nin 72'si.

| Bu fazın kodunda bilerek yapılan hata | Yakalayan ilk test |
|---|---|
| K₀, Riccati denkleminde Fᵀ yerine F ile çözülüyor | `test_experiment_configs`: GRU karşılaştırması taban yöntemleri kullanıyor |
| K₀ hesabında inovasyon kovaryansına R eklenmiyor | `test_fixed_gain`: K₀, Kalman kazancının vardığı değer |
| Öğrenilen filtrede tahmin adımı yok | `test_learned_filter`: kontrol 1 |
| İnovasyon, tahmine göre değil son kestirime göre | `test_learned_filter`: kontrol 1 |
| ΔK'nın hız satırları T'ye bölünmüyor | `test_learned_filter`: kazanç K₀ + ΔK, hız satırları saniye başına |
| F3 özniteliği, kestirimin değişimi yerine son güncelleme | `test_learned_filter`: ağ her adımda dört özniteliği alıyor (ilk denemede kaçtı) |
| F1 özniteliği hep ilk ölçüme göre | `test_learned_filter`: aynı test (ilk denemede kaçtı) |
| İnovasyon ölçeklenmiyor | `test_learned_filter`: özniteliklerin değerleri ve sırası |
| F1 ile F2'nin yeri değişmiş | `test_learned_filter`: aynı test |
| GRU'nun son katmanı sıfırla başlamıyor | `test_learned_filter`: GRU sıfırla başlıyor |
| Kestirimler yerel çerçeveden geri taşınmıyor | `test_learned_filter`: kontrol 1 |
| Eğitim verisinde gerçek konum yerel çerçeveye taşınmıyor | `test_training`: izler yerel çerçevede parçalara bölünüyor |
| Doğrulama RMSE'sine oturma süresi de giriyor | `test_training_pipeline`: eğitim kaydı ezberlemeyi ölçüyor |
| Eğitim en iyi epoğun değil son epoğun ağırlıklarını saklıyor | `test_training`: aşamalar, sabır ve en iyi ağırlıklar |
| Erken durdurma bir epok geç | `test_training`: aynı test |
| Eğitim sırası karıştırılmıyor | `test_training`: her epok parçaları rastgele sırayla alıyor (ilk denemede kaçtı) |
| Değerlendirmede model dosyasının ağırlıkları yüklenmiyor | `test_learned_filter`: model dosyası yazılıp okunuyor |
| Ayar araması en kötü ayarı seçiyor | `test_training_pipeline`: arama her ayarı eğitip en iyisini seçiyor |
| Tohum grubunda en küçük değer yerine ortalama yazılıyor | `test_evaluation_pipeline`: yöntem grupları |
| Kontrol 3 dönüşlü izleri seçiyor | `test_training_pipeline`: dönüşsüz izler |
| Kontrol 3'te kapanan pay düşük q'lu filtreden ölçülüyor | `test_training_pipeline`: öğrenme kontrolleri kaydı (ilk denemede kaçtı) |
| Öğrenme hızı hiç düşmüyor | `test_training`: doğrulama durunca öğrenme hızı düşüyor |
| Öğrenme hızının alt sınırı yok | `test_training`: aynı test |
| Sabır dolduktan sonra her iyileşmesiz epokta düşüyor | `test_training`: aynı test |
| Epok kaydında kullanılan değil ayardaki öğrenme hızı | `test_training`: aynı test |
| Ayar dosyasındaki alt sınır okunmuyor | `test_training_pipeline`: eğitim ayarları ayar dosyasından |
| Kontrol 2'de öğrenme hızı da düşüyor | `test_training_pipeline`: kontrol 2 sabit öğrenme hızıyla |
| Ezberleme: eğitimden sonraki eğitim RMSE'si yerine öncekisi | `test_training_pipeline`: eğitim kaydı ezberlemeyi ölçüyor |
| Ezberleme: fark ters yönde (eğitim eksi doğrulama) | `test_training_pipeline`: aynı test |
| Ezberleme: farkın büyümesi ters işaretli | `test_training_pipeline`: aynı test |
| Ezberleme: eğitim izlerinde oturma süresi de ölçülüyor | `test_training_pipeline`: aynı test |
| Genişleten set tohumunu değiştirebiliyor | `test_factory`: veri ayarı hataları bildiriliyor |
| Genişleten setin izi daha az olabiliyor | `test_factory`: aynı test |
| Genişletme zincirlenebiliyor (genişleten bir seti genişletmek) | `test_factory`: aynı test |
| Veri kontrolü: bildirilen genişletme tek aile sayılmıyor | `test_checks`: genişletilmiş setler |
| Veri kontrolü: aile içindeki ortak izler hata sayılıyor | `test_checks`: aynı test |
| Veri kontrolü: genişletme kontrolü ölçümleri karşılaştırmıyor | `test_checks`: aynı test |
| Veri kontrolü: izi artmayan genişletme geçiyor | `test_checks`: aynı test |
| 0,1 m'den küçük kazançlar iyileşme sayılıyor | `test_training`: küçük kazançlar iyileşme sayılmıyor |
| Saklanan ağırlıklar en iyi epoğun değil son sayılan iyileşmenin | `test_training`: aynı test |
| Ayar dosyasındaki 0,1 m okunmuyor | `test_training_pipeline`: eğitim ayarları ayar dosyasından |
| Öğrenme kontrolleri eğitim ayarı değişikliklerini yok sayıyor | `test_training_pipeline`: öğrenme kontrolleri kaydı |
| Arama tablosunda ezberleme sütunu eğitim RMSE'sini gösteriyor | `test_training_pipeline`: arama her ayarı eğitip en iyisini seçiyor |

**Temiz kopyada yeniden üretim:** Depo, commit `e843b45`'ten boş bir klasöre klonlandı ve README'deki adımlarla kuruldu. Kurulum yaklaşık 5 dakika sürdü; sürümler: Python 3.12.10, PyTorch 2.15.0 (CUDA 13.2), numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, FilterPy 1.4.5. O kopyada:

- Veri sıfırdan üretildi (18 s): 9 dosyanın 9'u aynı SHA-256 özetini verdi.
- 302 testin hepsi geçti (66 s). Sonraki üç test aşağıdaki 6. ve 7. maddelerde eklendi.
- Klasik yöntemlerle karşılaştırma, üç model dosyası kopyaya taşınarak yeniden koşuldu (15 s). `metrics.json` içindeki 3.172 değerden yalnızca çalışma süreleri ve koşu bilgileri (zaman, commit) farklı.
- Öğrenme kontrolleri ilk koşuda kayıttan farklı sayılar verdi (aşağıda, 6. madde). Düzeltmeden sonra (commit `6535083`) aynı kopyada yeniden koşuldu (6 dakika). `metrics.json` içindeki 21.194 değerden yalnızca epok süreleri ve koşu bilgileri farklı: Kontrol 2'de yine 49,1 m (1.951. epok), kontrol 3'te 95,9 m.
- Eğitimler temiz kopyada yeniden yapılmadı (her biri yaklaşık 2 saat). Aynı tohumun aynı eğitimi verdiğini 1. tohum gösteriyor: Aramadaki eğitimle bit bit aynı ağırlıklar.

**Kod düzeni:** Pakette, testlerde ve betiklerde kullanılmayan import ve 100 karakteri aşan satır yok. Koşu kayıtlarındaki dört tek seferlik betikte 100 karakteri birkaç karakter aşan 9 satır var (en uzunu 106). Bu betikler koştukları hâliyle saklandığı için değiştirilmedi.

## Kontrolde bulunanlar ve yapılan düzeltmeler

Faz sırasında bulunan ve yukarıda anlatılanlar:

1. **Kontrol 3'te doğrulama hatası sıçrıyordu:** Sabit öğrenme hızında hız kazancı eksiye dönüp filtre ıraksıyordu. Öğrenme hızı azaltma eklendi (yukarıda, "Öğrenme kontrolleri").
2. **Küçük kazançlar eğitimi uzatıyordu:** 10 cm'den küçük her yeni en iyi değer erken durdurma sayacını sıfırlıyordu. 0,1 m kuralı eklendi (yukarıda, "Neden böyle yapıldı").
3. **Ağ büyüdükçe ezberleme artıyordu:** Ezberleme her eğitimde ölçülüyor; eğitim verisi 30.000 ize çıktı (yukarıda, "Ezberleme").
4. **Ağ, verinin zamanlamasını öğrenmişti:** Test-E'de bulundu, dönüş zamanı taramasıyla doğrulandı. Düzeltmesi (veri v2) Faz 4'ün ilk işi (yukarıda, "Dönüş zamanı taraması").

Kapanış kontrollerinde bulunanlar:

5. **Test edilmeyen bir satır:** Kapsam ölçümü %99 çıktı. `datasets/checks.py` içinde, genişletilmiş setin (`train_30k`) yalnızca küçük seti yüklendiğinde izlenen yol hiç çalışmıyordu. `tests/test_checks.py` bu durumu da denetliyor; kapsam %100.

6. **Öğrenme kontrolleri kayıtlarını tekrar etmiyordu:**
   - Temiz kopyada kontroller başka sayılar verdi: Kontrol 2'de 49,1 m yerine 16,4 m, kontrol 3'te 95,9 m yerine 95,6 m. Kontrollerin hepsi yine geçti.
   - Sebep: Kontroller modeli ve eğitim ayarlarını `configs/train_gru.yaml` dosyasından alıyor ve yalnızca eğitim setini sabitliyordu. O dosya 30.000 izlik aramadan sonra 128 birimlik ağı ve 0,1 m kuralını eğitiyor; kayıt ise 64 birimlik ağla, her kazancı sayarak yapılmıştı.
   - Düzeltme (commit `6535083`): `configs/learning_checks.yaml` ağı ve 0,1 m kuralını da kayıttaki gibi sabitliyor. Yeni bir test (`tests/test_experiment_configs.py`), kontrollerin çözülmüş ayarını kayıttaki ayarla karşılaştırıyor; eski ayar dosyası bu testten geçemiyor.
   - Düzeltmeden sonra temiz kopyada kontroller kayıttaki sayıları birebir verdi (yukarıda, "Temiz kopyada yeniden üretim").

7. **Testlerin yakalamadığı dört hata:** İlk mutasyon denemesinde 72 hatanın 68'i yakalandı. Kaçan dördü:
   - F3 özniteliği, kestirimin değişimi yerine son güncelleme miktarı oluyor.
   - F1 özniteliği hep ilk ölçüme göre hesaplanıyor. Bu ikisinin sebebi aynı: Öznitelik testi değerleri tek bir çağrıda denetliyordu; filtrenin her adımda ağa ne verdiğini denetleyen test yoktu.
   - Eğitim sırası karıştırılmıyor. Aynı tohum testinde farklı tohum hem başlangıç ağırlıklarını hem sırayı değiştiriyordu; sıranın etkisi ayrıca denetlenmiyordu.
   - Kontrol 3'te kapanan pay, sabit kazançlı filtre yerine düşük q'lu filtreden ölçülüyor. Test yalnızca geçme kuralını denetliyordu.

   Dördü için test eklendi (commit `157ca1d`). Yeni testler şunları denetliyor: Filtre her adımda ağa dört KalmanNet özniteliğini veriyor. Eğitim sırası `fit`'e verilen üreteçten geliyor. Kontrol 3'teki pay tanımına uyuyor. Dört hata yeniden denendi; dördü de yakalanıyor.

## Sonraki fazlar için notlar

- **Faz 4:**
  - **İlk iş, veri v2 (4 Aralık, proje sahibinin kararı):** Eğitim verisinde düz bölümlerin ve dönüşlerin zamanlaması, dönüşün ne zaman geleceğini ele vermemeli. Yeni veri tasarımı önce proje sahibinin onayına sunulacak. Onaydan sonra:
    - Rastgele setler yeni bir sürüm adıyla yeniden üretilir. v1 setleri donmuş; olduğu gibi kalır.
    - Kalman filtresi ve IMM'in ayarları v2 doğrulama setinde yeniden aranır.
    - GRU araması (aynı 8 ayar) ve seçilen ayarın üç tohumu v2'de yeniden eğitilir.
    - Transformer v2'de eğitilir.
    - Bu fazın v1 kayıtları olduğu gibi kalır.
  - **Aynı koşullar:** Transformer, GRU ile aynı veriyle (v2'nin 30.000 izlik eğitim seti), aynı eğitim koduyla ve aynı arama bütçesiyle (en çok 8 ayar, birer tohum) eğitilecek. Öğrenme hızı azaltma, erken durdurma ve 0,1 m kuralı aynen geçerli.
  - **Dönüş zamanı taraması:** Öğrenilen her model doğrulama setinin ve Test-E'nin yanında bu taramayla da ölçülmeli. Doğrulama seti eğitimle aynı üreteçten geldiği için böyle bir kısayolu göremiyor.
  - **İz sayısı:** 30.000'de kalıyor. Sonraki fazlarda gerekirse 50.000–60.000 izle de eğitilecek (proje sahibinin kararı, 4 Aralık).
  - **Önce hesap ve bellek:** GRU'nun (128 birim) bir epoğu, üç eğitim aynı anda koşarken 101 s (ortanca). Transformer her adımda L adımlık pencerenin tamamını işliyor; epok süresi ve bellek önce ölçülmeli. Bir GRU eğitimi yaklaşık 2,9 GB ayırıyor; üç eğitim öteki programlarla birlikte fiziksel belleği (15,7 GB) aştı. Aynı anda koşacak eğitim sayısı ölçülen belleğe göre seçilmeli.
  - **Ezberleme:** Her eğitim kaydında raporlanıyor. GRU'da 30.000 izle aramanın 8 ayarında 1,3–4,1 m, seçilen ayarın üç tohumunda 3,3–4,7 m. Transformer için de aynı ölçü kullanılacak.
- **Faz 5:**
  - **RQ3:** İz sayıları 1.000, 3.000, 10.000 ve 30.000; alt kümeler v2'nin 30.000 izlik eğitim setinin ilk N izi. v1'deki iki GRU araması bu soru için bir ön bilgi: Aynı 8 ayarın doğrulama hatası 10.000 izle 172,7–182,7 m, 30.000 izle 168,2–178,0 m.
  - **K₀ + ΔK'nın etkisi:** Plandaki ek analiz (kazancı doğrudan üreten ağla karşılaştırma) Faz 5'te.

## Bekleyenler

- **Resmi KalmanNet kodu (isteğe bağlıydı; yapılmadı):** Plan, resmi kodu aynı veride bir kez koşup sonucu yanına koymayı isteğe bağlı bırakmıştı.
- **Kayıpta hız terimi (isteğe bağlıydı; kullanılmadı):** Kayıp yalnızca konum hatası.
