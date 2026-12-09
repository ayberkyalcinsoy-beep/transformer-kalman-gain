# Faz 6 notu: Gerçek uçuş verisiyle test

- **Tarih:** 9 Aralık 2026
- **Plandaki yeri:** `PLAN.md`, "Faz 6 — Gerçek uçuş verisiyle test"; eşik ve ince ayar kuralları `docs/analiz_plani_faz6.md`
- **Git etiketi:** `faz-6`
- **Sonuç:** Bitti ölçütü sağlandı. Gerçek test setinin 284 kesitinde 19 yöntemin hepsinin sonucu var; yavaş uçakların 195 kesitinde de. Gerçek test bir kez koşuldu (`results/runs/2026-12-09_real_test_v2`).
  - **Yalnızca sentetik veriyle eğitilen ağlar gerçek uçuşta belirgin kötüleşti.** Gerçek doğrulama günlerinde eşik aşıldı. Gerçek testte transformer 201,3 m, GRU 268,4 m, 7 modlu IMM 165,1 m, en iyi q'lu Kalman filtresi 217,1 m. GRU, Kalman filtresinden bile kötü.
  - **Sebep: kesit içinde değişen yer hızı.** Sentetik izlerde hız iz boyunca sabit. Gerçek uçaklar ise hızlanıp yavaşlıyor; dönüşte rüzgâr da yer hızını değiştiriyor. Ağların IMM'e göre fazladan hatası, kesitteki hız değişimiyle güçlü ilişkili (korelasyon GRU +0,79, transformer +0,73). Hız neredeyse sabitken iki ağ da IMM kadar iyi ya da daha iyi.
  - **54 gerçek kesitle ince ayar bu açığı kapattı.** Gerçek testte ince ayarlı transformer 165,6 m, ince ayarlı GRU 167,3 m. Gerçek veride yeniden ayarlanan 7 modlu IMM 163,5 m. İnce ayarlı transformer bu IMM'den genelde ve dönüşte ayırt edilemiyor, dönüş sonrasında daha kötü (+12,7 m). İnce ayarlı GRU'dan ayırt edilemiyor.
  - **Gerçek dönüşler sentetikten çok daha yumuşak:** Dönüş adımlarının ortanca dönüş hızı 0,8–1,0 °/s (sentetikte 2,9 °/s), yanal ivmenin %99'luk değeri 0,6–1,0 g (sentetikte 1,9 g).

## Ne yapıldı

### Eşik, gerçek veriden önce (9 Aralık)

- "Belirgin kötüleşme" eşiği, hiçbir gerçek rota okunmadan yazıldı ve commit'lendi (`fca699f`, `docs/analiz_plani_faz6.md`). Ölçü, en iyi q'lu Kalman filtresine göre kazanç: G = (RMSE_KF − RMSE_yöntem) / RMSE_KF. Kazanç sentetik doğrulamadaki değerinin yarısının altına düşerse ya da yöntem 7 modlu IMM'den "daha kötü" çıkarsa kötüleşme belirgin sayılır.

### Veri kaynağı ve günlerin bölünmesi (karar 23)

- Kaynak yalnızca `traffic` 2.13 kütüphanesiyle gelen örnek uçuşlar. İndirme yapılmadı. adsb.lol ve OpenSky kullanılmadı.
- `traffic`, pandas 3 ile açılmadığı için ayrı bir sanal ortamda (`.venv-real`, `requirements-real.txt`) duruyor. `scripts/export_traffic_samples.py` o ortamda çalışıyor ve 65 örnek dosyasının ham noktalarını tek bir dosyaya yazıyor (`data/real/raw/traffic_samples.npz`: 1.783 uçuş, 792.910 nokta, SHA-256 `40b8c95e…`). Dosya her çalıştırmada bayt bayt aynı çıkıyor.
- Gürültülü, yerdeki, hava sahası, başarım, fr24 ve readsb örnekleri alınmadı.
- Günler, kesitler sayıldıktan sonra ve gerçek veride hiçbir filtre koşulmadan bölündü (`configs/realdata.yaml`). Proje sahibi bu bölmeyi seçti (karar 23):

| Parça | Günler | Uçuşlar | Kesitler (100–250 m/s) |
|---|---|---|---|
| Gerçek test | 2021-10-07: Paris çevresinde olağan trafik (`quickstart`) | 180 | 284 |
| Yavaş test (dağılım dışı) | Aynı gün, 100 m/s'den yavaş kesitler | 185 | 195 |
| Gerçek doğrulama | Tek bir ölçüm uçağının (SAVAN) 9 günü, 2022 | 17 | 161 |
| İnce ayar eğitimi | Kalan 28 gün; kesit veren 6 gün: ölçüm uçuşları, bir tur uçuşu, bir Dreamliner uçuşu, sıfır yerçekimi, havada yakıt ikmali | 6 | 54 |

- Bir uçuş yalnızca bir parçada. Kod bunu denetliyor (`check_day_split`).

### İşlem hattı (`src/kalman_tracking/realdata/`)

1. **Temizleme:** Eksik değerler, yerdeki noktalar (yerde bayrağı ya da yer hızı 25 m/s'nin altı), önceki bir zaman damgasını tekrarlayan noktalar ve aynı konumun tekrarları atılıyor. 66.466 yer noktası ve 53.885 tekrar atıldı.
2. **Bölme:** Uçuş, 5 s'den uzun her boşlukta parçalara ayrılıyor.
3. **Koordinat:** Enlem ve boylam, her parçanın kendi başlangıcında yerel doğu–kuzey metresine çevriliyor (WGS 84). Sonuç PROJ ile 1 mm içinde aynı.
4. **Enterpolasyon ve yumuşatma:** 1 s'lik ızgaraya doğrusal enterpolasyon, ardından Savitzky–Golay yumuşatma (pencere 15 s, 3. derece). 2. derece de aynı konumu veriyordu, ama 3 °/s'lik bir dönüşte hızı %1,5 düşük buluyordu. 3. derece bu kaybı gideriyor.
5. **Kesitler:** 2 s'de bir örnekleniyor ve art arda 300 s'lik kesitler kesiliyor (151 durum, 150 ölçüm adımı; sentetik izlerle aynı boy).
6. **Dönüş etiketi:** Dönüş hızı, iki örnek arasındaki yön değişiminden hesaplanıyor. Aynı yönde 0,5 °/s'yi aşan adımlar bir dönüş. Evre etiketleri sentetik verideki kodla (`label_phases`) üretiliyor.
7. **Seçim:** Kesit, 20 s'lik oturma süresinden sonra en az bir dönüş adımı içermeli. Hız sınıfı ortalama hızdan: 100–250 m/s ana set, daha yavaşı ayrı set.
8. **Bozuk nokta kuralı:** Ham noktalardan biri yumuşatılmış rotadan 100 m'den fazla yana sapıyorsa kesit atılıyor. 36 kesit bu yüzden atıldı; ilk denemede yana sapma 1.044 m'ye kadar çıkıyordu.
9. **Radar:** Sentetik setlerdeki gibi eksen başına σ = 250 m gürültü. Her kesitin kendi rastgele akışı var (tohumlar 301–304).

- Gerçek setler sentetik setlerle aynı dosya biçiminde (`TrackSet`, npz) ve aynı manifestte (`data/manifest.json`, `real_v1/<set>`). Bu yüzden değerlendirme kodu değişmeden koşuyor. Gerçek test setleri, sentetik test setleri gibi kilitli: Yalnızca `--final` ile okunuyorlar.
- `scripts/build_real_data.py` setleri, yumuşatma kontrolünü ve karşılaştırma şekillerini yazıyor (`results/data/real/`). İkinci çalıştırmada dört set de "unchanged" çıkıyor.

### Gerçek doğrulama: eşik aşıldı

`results/runs/2026-12-09_real_validation_v2`: Faz 5'in ana koşusundaki yöntemler, üst sınır hariç. Üst sınır gerçek veride bir sınır değil, çünkü gerçek dönüşlerin hızı sabit değil. Oturma süresinden sonra 3.713 dönüş adımı var; dönüş ölçütü uygulandı (en az 1.000 adım gerekiyordu).

| Yöntem | RMSE, genel | RMSE, dönüş | G, genel | G, dönüş | Sınır (genel / dönüş) |
|---|---|---|---|---|---|
| GRU (3 tohum) | 175,1 m | 212,4 m | %19,2 | %3,1 | %14,4 / %12,6 |
| Transformer (3 tohum) | 157,9 m | 197,5 m | %27,2 | %9,9 | %14,2 / %12,6 |
| 7 modlu IMM | 151,6 m | 194,7 m | %30,1 | %11,2 | |

İki ağın da dönüş kazancı sınırın altında kaldı. İkisi de 7 modlu IMM'den genelde "daha kötü" çıktı. İnce ayar kuralları bu sonuçtan sonra, hiçbir ince ayar koşulmadan ve test günlerine bakılmadan yazıldı (`564671c`). Proje sahibi 54 kesitle ince ayarı seçti.

### İnce ayar ve yeniden ayar

- **Ağlar:** Her tohum kendi 60.000 izlik modelinden başladı (`configs/finetune_{gru,transformer}_v2_real.yaml`). Eğitim `real_train` üzerinde, bütün kesitlerle yapıldı:
  - Öğrenme hızı 1e-4, yığın 8 kesit.
  - En çok 30 epok; 10 epok iyileşme olmazsa durma.
  - Gerçek doğrulamada en iyi epok saklandı. İnce ayarsız başlangıç modeli de adaydı.
  - Eğitim kodu bunun için `start_from` seçeneğini aldı. Bu seçenekle eğitim kayıtlı bir modelden başlıyor, başlangıç modeli 0. epok olarak aday oluyor.

| Model | Gerçek doğrulama, ince ayardan önce | Sonra | Saklanan epok | Süre |
|---|---|---|---|---|
| GRU, tohum 1 / 2 / 3 | 173,0 / 175,8 / 176,6 m | 153,0 / 154,8 / 150,7 m | 30 / 19 / 27 | 0,8–1,2 dk |
| Transformer, tohum 1 / 2 / 3 | 157,6 / 159,1 / 156,9 m | 150,5 / 149,9 / 149,9 m | 2 / 2 / 2 | 1,9 dk |

- **Klasik yöntemler:** En iyi q'lu Kalman filtresi ve 7 modlu IMM, gerçek doğrulamada Faz 4'ün ızgaralarıyla yeniden arandı (`configs/tuning_real.yaml`, 293 ayar; `results/runs/2026-12-09_tuning_real`). IMM'in dönüş hızı ızgarasına 0,5 °/s eklendi.
  - Kalman filtresi: σa 3,06 m/s² (sentetikte 11,6), gerçek doğrulamada 180,4 m.
  - 7 modlu IMM: dönüş hızları 0,5, 1,0 ve 2,5 °/s; 147,4 m. Dört ayar ızgaranın ucunda: CV modu gürültüsü (0,002), CT modu gürültüsü (0,5), en düşük dönüş hızı (0,5 °/s), düz uçuşta kalış süresi (160 s). Faz 2 ve 4'te de üç ayar uçtaydı. Kural gereği ızgara genişletilmedi.
- Önerinin sabit ayarlı üç yöntemi (düşük ve yüksek q'lu Kalman filtresi, 2 CV modlu IMM) yeniden ayarlanmadı.

### Gerçek test (bir kez)

- `configs/real_test_v2.yaml --final`, commit `242f385`'ten (temiz). İçinde 19 yöntem var: yalnızca sentetik veriyle eğitilip ayarlanan 11 yöntem ve gerçek veriye uyarlanan 8 yöntem.
- Aynı yöntemler önce gerçek doğrulamada da skorlandı, yalnızca kayıt için (`results/runs/2026-12-09_real_adapted_validation_v2`).
- Şekiller en çok 8 renk taşıyor. Bu yüzden önerinin sabit ayarlı üç yöntemi şekillerde gizlendi; tablolarda duruyorlar. Değerlendirme kodu buna izin verecek şekilde değişti: Çizgi sayısı renk sayısını aşarsa gizlenen yöntemler renk almıyor. Öteki bütün koşuların renkleri aynı kalıyor.

### Hız değişimi analizi (test sonrası)

- `scripts/analyze_speed_change.py --config configs/speed_change_real.yaml --final` (`results/runs/2026-12-09_speed_change_real`). Test koşusunun iz başına tablolarını okuyor ve kesitleri, kesit içindeki yer hızı değişimine (en yüksek eksi en düşük hız) göre eşit sayılı üç gruba ayırıyor. Hiçbir seçim yapmıyor; testten sonra, farkın nereden geldiğini görmek için yazıldı.

### Kod

- `realdata/`: `raw` (ham noktalar), `cleaning`, `geodesy`, `smoothing`, `segments`, `pipeline`.
- `experiments/`: `real_data` (setlerin kurulması), `speed_change`.
- `visualization/realdata.py`: sentetik ve gerçek dağılımların karşılaştırması.
- `files.py`: Deterministik npz yazıcısı; ana ortamla gerçek veri ortamı ortak kullanıyor.
- Eğitimde `start_from` seçeneği; `fit` içinde `keep_start`.
- Testler: 498'in hepsi geçiyor. `tests/test_realdata.py` her işlem adımını, uçtan uca küçük bir uçuşu ve hız değişimi analizini denetliyor.

## Ne çıktı

### Sentetik ve gerçek veri

`results/data/real/synthetic_vs_real.png` ve `summary.json`:

| | Sentetik doğrulama (v2) | Gerçek doğrulama | Gerçek test | Yavaş test |
|---|---|---|---|---|
| Ortanca hız | 172 m/s | 139 m/s | 159 m/s | 117 m/s |
| Dönüş adımlarının payı | %35 | %16 | %11 | %20 |
| Dönüş adımlarının ortanca dönüş hızı | 2,89 °/s | 0,76 °/s | 1,04 °/s | 1,57 °/s |
| Ortanca dönüş süresi | 22 s | 10 s | 16 s | 12 s |
| Yanal ivme, %99'luk değer | 1,92 g | 0,77 g | 0,59 g | 0,62 g |
| Kesit içinde yer hızı değişimi, ortanca | 0 (sabit) | 28,4 m/s | 48,2 m/s | 79,9 m/s |

Gerçek uçaklar daha seyrek, daha yavaş ve daha kısa dönüyor. Gerçek dönüş adımlarının çoğu eğitimdeki 1–5 °/s aralığının alt ucunda ya da altında. Asıl fark ise hızda: Sentetik bir iz baştan sona aynı hızla uçuyor. Gerçek bir kesitte yer hızı ortanca 28–48 m/s değişiyor.

### Sentetik ve gerçek sonuçlar yan yana

Genel ve dönüş RMSE'si (m); öğrenilen yöntemlerde üç tohumun ortalaması. G, en iyi q'lu Kalman filtresine (sentetik ayarlı) göre kazanç.

| Yöntem | Test-A (sentetik) | G | Gerçek test | G |
|---|---|---|---|---|
| Kalman filtresi, en iyi q | 233,1 / 256,4 | | 217,1 / 221,4 | |
| 7 modlu IMM | 181,2 / 207,1 | %22,3 / %19,2 | 165,1 / 199,5 | %23,9 / %9,9 |
| GRU | 165,5 / 191,1 | %29,0 / %25,5 | 268,4 / 287,2 | %−23,7 / %−29,7 |
| Transformer | 166,1 / 190,7 | %28,8 / %25,6 | 201,3 / 229,0 | %7,2 / %−3,4 |
| *Gerçek veriye uyarlanmış:* | | | | |
| Kalman filtresi, en iyi q (gerçek) | | | 178,0 / 227,2 | %18,0 / %−2,6 |
| 7 modlu IMM (gerçek) | | | 163,5 / 194,6 | %24,7 / %12,1 |
| GRU, ince ayarlı | | | 167,3 / 201,0 | %22,9 / %9,2 |
| Transformer, ince ayarlı | | | 165,6 / 197,6 | %23,7 / %10,7 |

- Tohumlar arası aralık, gerçek testte genel RMSE: GRU 265,1–270,7 m, transformer 198,2–203,0 m, ince ayarlı GRU 164,9–169,6 m, ince ayarlı transformer 164,6–166,5 m.
- Öteki yöntemler, gerçek testte genel / dönüş: 2 CV modlu IMM 165,7 / 210,3 m, yüksek q'lu Kalman filtresi 192,4 / 208,2 m, düşük q'lu Kalman filtresi 347,3 / 548,9 m.

### Karşılaştırmalar (gerçek test)

Faz 5'in kuralı: eşleştirilmiş bootstrap, üç tohumun hepsi aynı yönde olmalı. Fark ilk yöntemin RMSE'si eksi ikincininki.

| Karşılaştırma | Genel | Dönüş | Dönüş sonrası |
|---|---|---|---|
| İnce ayarlı transformer – 7 modlu IMM (gerçek) | ayırt edilemez (+2,1 m) | ayırt edilemez (+3,0 m) | daha kötü (+12,7 m) |
| İnce ayarlı transformer – ince ayarlı GRU | ayırt edilemez (−1,7 m) | ayırt edilemez (−3,4 m) | ayırt edilemez (+0,5 m) |
| İnce ayarlı GRU – 7 modlu IMM (gerçek) | ayırt edilemez (+3,8 m) | daha kötü (+6,4 m) | daha kötü (+12,2 m) |
| İnce ayarlı transformer – transformer | daha iyi (−35,7 m) | daha iyi (−31,4 m) | daha iyi (−31,9 m) |
| İnce ayarlı GRU – GRU | daha iyi (−101,1 m) | daha iyi (−86,2 m) | daha iyi (−97,6 m) |
| Transformer – 7 modlu IMM | daha kötü (+36,2 m) | daha kötü (+29,5 m) | daha kötü (+29,9 m) |
| Transformer – GRU | daha iyi (−67,1 m) | daha iyi (−58,3 m) | daha iyi (−65,3 m) |
| GRU – 7 modlu IMM | daha kötü (+103,3 m) | daha kötü (+87,8 m) | daha kötü (+95,1 m) |
| Transformer – Kalman filtresi, en iyi q | daha iyi (−15,7 m) | ayırt edilemez (+7,6 m) | daha kötü (+11,6 m) |
| GRU – Kalman filtresi, en iyi q | daha kötü (+51,4 m) | daha kötü (+65,8 m) | daha kötü (+76,9 m) |

- Yalnızca sentetik veriyle eğitilenler arasında transformer GRU'dan çok daha sağlam: Gerçek testte 67 m daha iyi. Sentetik Test-A'da ikisi ayırt edilemiyordu.
- İnce ayardan sonra iki ağ birbirinden ayırt edilemiyor. Gerçek veride yeniden ayarlanan IMM'i geçemiyorlar; transformer genelde ve dönüşte ona yetişiyor.

### Yavaş test (dağılım dışı)

195 kesit, ortalama hız 100 m/s'nin altında; kesit içindeki hız değişimi ortanca 79,9 m/s. Genel RMSE:

- En iyisi 2 CV modlu IMM: 177 m. 7 modlu IMM 191 m, gerçek ayarlı 7 modlu IMM 194 m, yüksek q'lu Kalman filtresi 197 m.
- Öğrenilen filtreler hepsinden kötü: ince ayarlı transformer 230,3 m, ince ayarlı GRU 239,0 m, transformer 285,9 m, GRU 423,6 m.
- Ağlar bu hızları ve bu hız değişimlerini eğitimde hiç görmedi. İnce ayar da bu seti düzeltmiyor, çünkü ince ayar kesitleri 100–250 m/s aralığından.

### Hatayı hız değişimi açıklıyor

`results/runs/2026-12-09_speed_change_real`. Gerçek test, kesit içindeki hız değişimine göre üç eşit grup, genel RMSE (m):

| Hız değişimi | Kesit | 7 modlu IMM | GRU | Transformer | IMM (gerçek) | GRU, ince ayarlı | Transformer, ince ayarlı |
|---|---|---|---|---|---|---|---|
| 20,3–40,3 m/s | 95 | 152 | 187 | 163 | 150 | 155 | 150 |
| 40,5–56,0 m/s | 95 | 161 | 246 | 193 | 160 | 165 | 163 |
| 56,0–103,0 m/s | 94 | 180 | 348 | 241 | 180 | 181 | 182 |

- Ağların IMM'e göre fazladan hatasıyla hız değişimi arasındaki korelasyon: gerçek testte GRU +0,79, transformer +0,73; gerçek doğrulamada +0,68 ve +0,61. İnce ayardan sonra −0,00 ve +0,18.
- Gerçek doğrulamada hız değişimi en küçük üçte birde (15,7–26,0 m/s) iki ağ da IMM'den iyi: transformer 138 m, GRU 140 m, IMM 144 m.
- Yorum: Ağlar sentetik veride "hız sabittir" düzenini de öğrenmiş. Bu, Faz 3'teki dönüş zamanlaması kısayoluna benzeyen ikinci bir kısayol. IMM'in CV modu ise hız değişimini süreç gürültüsüyle karşılıyor. Hız değişiminin ne kadarının ivmelenmeden, ne kadarının dönüşte rüzgârdan geldiği ayrılmadı.
- Test günü bu yüzden doğrulama günlerinden daha zor: Hız değişimi ortancası 48,2 m/s, doğrulamada 28,4 m/s. Eşik, ağların test günündeki kötüleşmesini olduğundan küçük gösterdi; yine de aşıldı.

## Bitti ölçütlerinin kontrolü

| Ölçüt (PLAN.md, Faz 6) | Sonuç |
|---|---|
| En az 200 gerçek kesitte bütün yöntemlerin sonucu var | Geçti. Gerçek testte 284 kesit ve 19 yöntem; yavaş testte 195 kesit. Önerinin üç sabit yöntemi de tabloda. |
| İşlem hattı küçük bir örnekte uçtan uca denendi; her adımın birim testi var | Geçti. `tests/test_realdata.py`: koordinat (PROJ değerleriyle), temizleme, boşlukta bölme, yumuşatma, kesitler, dönüşler, uçuştan sete uçtan uca, bozuk nokta, hız sınıfları, gün bölmesi, ham dosya. |
| Yumuşatma kontrolü: Yumuşatılmış rota ile ham noktalar arasındaki fark birkaç on metreyi geçmemeli | Geçti. Toplam fark 18,7–35,7 m (karekök ortalama). Farkın çoğu rota boyunca ve tam saniyeye yuvarlanmış zaman damgalarından geliyor (18,6–35,4 m). Yana fark 1,4–5,2 m, dönüşte 1,7–7,3 m. Dönüşte dışa doğru ortalama fark 0,2–0,7 m, yani yumuşatma dönüşleri düzleştirmiyor. En büyük yana fark 13–35 m; eğitim setinde 83 m (sınır 100 m). |
| Hız aralığındaki kesitler günlere göre üçe bölündü, yavaşlar ayrı set | Geçti (karar 23). Bir uçuş tek bir parçada. |
| Aynı radar gürültüsü ve bütün filtreler | Geçti. σ = 250 m, sentetik setlerle aynı kod. |
| Sentetik ve gerçek dağılımlar yan yana | Geçti. `results/data/real/synthetic_vs_real.png`. Büyük fark çıktı. Plan "simülatörün aralıkları gözden geçirilir" diyor; aşağıda, "Sonraki fazlar için notlar". |
| Eşik gerçek veriden önce yazıldı; ince ayar kuralları ince ayardan ve testten önce yazıldı | Geçti. `fca699f` ve `564671c`, ilgili koşulardan önce. |
| İnce ayar yapıldıysa klasik yöntemler de yeniden ayarlandı; yalnızca sentetik olanlar tabloda kaldı | Geçti. |
| Gerçek test bir kez koşuldu | Geçti. Tek koşu, temiz commit'ten. Hız değişimi analizi aynı koşunun tablolarını okuyor, testi yeniden koşmuyor. |
| Çıktılar: `realdata/`, gerçek test seti, yan yana tablo | Geçti. Tablo bu notta. |

## Kontrolde bulunanlar ve yapılan düzeltmeler

1. **Ham ADS-B'deki bozuk noktalar:** İlk denemede bazı kesitlerde bir nokta rotadan 1.044 m sapıyordu. Bozuk nokta kuralı eklendi (100 m); 36 kesit atıldı.
2. **2. derece yumuşatma dönüşte hızı küçültüyordu (%1,5):** 3. dereceye geçildi. Kesit sayıları, proje sahibine ilk gösterilen sayımdan (test 277, doğrulama 149, eğitim 76) sonra yumuşatma ayarı kesinleşince değişti: test 284, doğrulama 161, eğitim 54.
3. **İnce ayarın ezberleme değeri anlamsız:** GRU'da 135–162 m, transformer'da 23–35 m çıktı. Ezberleme ölçüsü, eğitim ve doğrulama izlerinin aynı dağılımdan geldiğini varsayıyor. Burada gelmiyorlar: Özel uçuşların kesitleri çok daha zor. Başlangıç modelinin eğitim kesitlerindeki hatası GRU tohum 1'de 358 m, doğrulamada 173 m. Değer tablolara girmiyor.
4. **GRU tohum 1, 30. epokta hâlâ iyileşiyordu:** Epok sınırı kural gereği 30'da kaldı.
5. **Şekil renkleri:** 19 yöntemli koşu, şekillerin 8 rengini aşıyordu. Gizlenen yöntemler renk almıyor (yukarıda).

## Sonraki fazlar için notlar

- **Simülatör:** Gerçek veriyle iki büyük fark var. Gerçek dönüşler daha yumuşak, ve gerçek uçaklarda yer hızı kesit içinde değişiyor. Simülatörü değiştirmek yeni bir veri sürümü ve bütün eğitimlerin yeniden yapılması demek (günlerce makine süresi). Bu yapılmadı. Fark, ince ayarla gerçek testte büyük ölçüde kapandı. Rapor bunu sınırlama ve kısayol bulgusu olarak yazar.
- **Faz 7 (menzil + açı):** Sentetik veride yapılır; gerçek kesitler bu fazda yeniden kullanılmaz.
- **Rapor (Faz 8):**
  - Gerçek doğrulama tek bir ölçüm uçağından geliyor; test günü olağan trafik. Bu bir sınırlama olarak yazılır.
  - Kaynak `traffic` 2.13 örnek uçuşları. Verinin lisans koşulu raporda kaynak gösterilirken doğrulanır.
  - ADS-B konumu "yaklaşık gerçek": Zaman damgaları tam saniye, yumuşatma rota boyunca 19–35 m'lik bir belirsizlik bırakıyor.
