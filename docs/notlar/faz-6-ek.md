# Faz 6 eki notu: adsb.lol verisiyle ince ayar ve yeni gerçek test günü

- **Tarih:** 11–12 Aralık 2026
- **Plandaki yeri:** `PLAN.md`, Faz 6, karar 25 ve 27; kurallar `docs/analiz_plani_faz6_ek.md`
- **Git etiketi:** `faz-6-ek`
- **Sonuç:** Bitti ölçütleri sağlandı. Yeni test gününün (2026-12-09) 3.290 kesitinde 27 yöntemin hepsinin sonucu var. Test bir kez koşuldu (`results/runs/2026-12-12_adsb_test_v2`).
  - **Ekin sorusu:** Olağan trafikten çok daha fazla gerçek kesitle (54 yerine 7.059) ince ayar yapılırsa, öğrenilen filtreler hiç bakılmamış bir test gününde IMM'i geçiyor mu? **Cevap: evet, küçük ama tutarlı bir farkla.**
  - **Birincil karşılaştırma:** adsb.lol'da ince ayar alan transformer, aynı günlerde yeniden ayarlanan 7 modlu IMM'den genelde (146,9'a karşı 153,3 m; −6,4 m, %−4,2) ve dönüşte (198,4'e karşı 201,7 m; −3,4 m, %−1,7) daha iyi. Dönüş sonrasında, yani dönüş bittikten sonraki ilk 30 saniyede, biraz daha kötü (+3,1 m, %+1,7). Üç tohumun hepsi aynı yönde.
  - **Transformer ile GRU ayırt edilemiyor:** genel 146,9'a karşı 147,0 m. GRU da IMM'den genelde daha iyi. Dönüşte ise ayırt edilemiyor, çünkü tohum 3 iki kesitte bozuluyor (aşağıda).
  - **Kazancın çoğu düz uçuştan geliyor:** düz evrede −8,9 m. Dönüşün başında ağların tepe hatası IMM'inkinden 5–10 m yüksek. Dönüşün ikinci yarısında daha düşük.
  - **İnce ayar verisi büyüyünce ağlar belirgin iyileşti:** adsb.lol ince ayarı, Faz 6'nın 54 kesitlik ince ayarından genelde 15–16 m daha iyi. Faz 6'da ağlar IMM'e yetişmiş, onu geçememişti.
  - **Hız kısayolu kapandı:** Yalnızca sentetik veriyle eğitilen ağların fazladan hatası, kesit içindeki hız değişimiyle yine güçlü ilişkili (GRU +0,81, transformer +0,80). adsb.lol ince ayarından sonra ilişki ters yönde ve zayıf (GRU −0,32, transformer −0,35).

## Ne yapıldı

### Kurallar, veriden önce (11 Aralık)

- Kurallar, indirilen hiçbir adsb.lol dosyası açılmadan önce yazıldı ve commit'lendi (`593497b`, `docs/analiz_plani_faz6_ek.md`; karar 27). Bu kurallar şunları kapsıyor: günler, bölge, işlem hattının arşiv biçimine göre değişen adımları, setler, ince ayar ve yeniden ayar kuralları, karşılaştırmalar ve hız değişimi analizi.
- adsb.lol'u okuyan kod, ayar dosyaları ve testleri ayrı bir commit'te geldi (`6509911`).

### İndirme ve ayıklama

- **Kaynak:** `github.com/adsblol/globe_history_2026`, her günün "prod" sürümü. Dört gün, gün başına iki parça, toplam 14,3 GB. Proje sahibi indirmeyi onayladı.
- **Doğrulama:** Her parçanın boyutu ve SHA-256 özeti, GitHub'ın verdiği özetle karşılaştırıldı; sekizi de tuttu. Okunamayan iz yok.
- **Ayıklama:** `scripts/extract_adsblol.py`, arşivi diske açmadan akış olarak okuyor. Her uçağın izinden yalnızca şu noktaları alıyor:
  - o UTC gününe ait noktalar;
  - Paris merkezine 200 km'den yakın noktalar;
  - uçağın kendi ADS-B yayını olan noktalar (`adsb_icao`).

  İzler, "stale" işaretli noktada (önceki 20 s'de konum yok) ve yeni uçuş ayağı işaretinde parçalara bölünüyor.

| Gün | İz | Bölgede kalan iz | Parça | Kalan nokta | Atılan MLAT noktası | Süre |
|---|---|---|---|---|---|---|
| 2026-11-18 | 71.150 | 1.764 | 5.729 | 733.885 | 6.284 | 748 s |
| 2026-11-25 | 66.534 | 1.686 | 4.269 | 672.867 | 3.341 | 735 s |
| 2026-12-02 | 72.907 | 1.735 | 6.623 | 713.303 | 6.920 | 685 s |
| 2026-12-09 | 72.713 | 1.718 | 5.427 | 689.818 | 5.177 | 689 s |

- Ham noktalar gün başına bir dosyaya yazıldı: `data/real/raw/adsblol/paris_<gün>.npz`, her biri 32–35 MB. Analiz planı tek bir dosya (`adsblol_paris.npz`) diyordu. Gün başına dosya aynı noktaları tutuyor ve günlerin ayrı ayrı yeniden üretilmesini kolaylaştırıyor. Dört dosyanın ortak özeti `41f06b39…`.
- Büyük parçalar (14,3 GB) ayıklamadan sonra, proje sahibinin onayıyla silindi. Özetleri `configs/realdata_adsblol.yaml` içinde; GitHub'dan aynen yeniden indirilebilirler.

### Boşluk ölçümü (35 s sınırı kaldı)

Analiz planı, ardışık noktaların aralığının hiçbir filtre koşulmadan önce eğitim günlerinde ölçülmesini istiyordu. Ölçüm (`scripts/build_real_data.py --survey`):

| Gün | Aralık sayısı | Ortanca | %90'lık | %99'luk | 30 s'den uzun | 35 s'den uzun |
|---|---|---|---|---|---|---|
| 2026-11-18 | 716.140 | 4,4 s | 19,7 s | 20,0 s | %0,012 | %0,010 |
| 2026-11-25 | 664.477 | 4,5 s | 19,7 s | 20,0 s | %0,007 | %0,007 |

adsb.lol düz uçuşta en çok yaklaşık 20 s'de bir nokta saklıyor; readsb'nin varsayılanı 30 s. Planın şartı, yani düz uçuşta aralığın 30 s'yi belirgin aşması, gerçekleşmedi. Bu yüzden 35 s'lik sınır değişmedi.

### Setler (`real_v2`)

İşlem hattı Faz 6'nınkiyle aynı. Değişen tek ayar, 5 s yerine 35 s'lik boşluk sınırı. `scripts/build_real_data.py --config configs/realdata_adsblol.yaml` ile kuruldu.

| Set | Gün | Kesit | Uçuş | Yumuşatma farkı (toplam) | Yana, dönüşte | En büyük yana fark |
|---|---|---|---|---|---|---|
| `adsb_train` (tohum 311) | 2026-11-18, 2026-11-25 | 7.059 | 4.164 | 7,4 m | 5,4 m | 95,5 m |
| `adsb_validation` (312) | 2026-12-02 | 3.311 | 2.035 | 7,1 m | 5,0 m | 89,5 m |
| `adsb_test` (313) | 2026-12-09 | 3.290 | 2.011 | 7,5 m | 5,0 m | 93,9 m |

- Yumuşatma farkı, yumuşatılmış rota ile ham noktalar arasındaki farkın karekök ortalaması. Faz 6'da 18,7–35,7 m'ydi; orada farkın çoğu tam saniyeye yuvarlanmış zaman damgalarından geliyordu. adsb.lol'un zaman damgaları saniyenin yüzde biri hassasiyetinde.
- Dönüşte ham noktalar yumuşatılmış rotanın ortalama 4,2–4,3 m dışında kalıyor (Faz 6'da 0,2–0,7 m). Yani yumuşatma dönüşü birkaç metre içeri çekiyor. Bu fark 250 m'lik radar gürültüsünün yanında çok küçük; sebebi ayrıca incelenmedi.
- Bozuk nokta kuralıyla (100 m) yalnızca 2 kesit atıldı.
- Yavaş kesitler (100 m/s altı, gün başına 1.672–2.101) ayrı set olmadı; analiz planı öyle diyordu.

### Klasik yöntemlerin yeniden ayarı

`configs/tuning_adsb.yaml`: Faz 6'nın ızgaraları, `adsb_validation`'da; 217 ayar (`results/runs/2026-12-11_tuning_adsb`).

- **Kalman filtresi:** σa 2,53 m/s². Faz 6'da 3,06, sentetikte 11,6. Doğrulamada 172,2 m.
- **7 modlu IMM:** CV modu gürültüsü 0,5, CT modu gürültüsü 1,0 m/s²; dönüş hızları 0,5, 1,0 ve 1,5 °/s; düz uçuşta kalış 160 s, dönüşte 10 s; dönüşten çıkış eşit dağılımlı. Doğrulamada 152,4 m. Üç başlangıç noktası da aynı RMSE'ye vardı.
- İki ayar ızgaranın ucunda: en düşük dönüş hızı (0,5 °/s) ve düz uçuşta kalış süresi (160 s). Faz 2, 4, 6 ve 7'deki gibi kural gereği ızgara genişletilmedi.

### İnce ayar

`configs/finetune_{gru,transformer}_v2_adsb.yaml`: Faz 6'nın kuralları aynen. Her tohum kendi 60.000 izlik sentetik modelinden başladı. Eğitim `adsb_train`'in 7.059 kesitiyle, epok seçimi `adsb_validation`'da yapıldı. Altı eğitim aynı anda koştu (GRU işlemcide, transformer GPU'da). Hiçbiri ıraksamadı.

| Model | Doğrulama, ince ayardan önce | Sonra | Saklanan epok / son epok | Ezberleme | Süre |
|---|---|---|---|---|---|
| GRU, tohum 1 / 2 / 3 | 249,3 / 248,0 / 255,3 m | 144,3 / 144,1 / 144,2 m | 19/20, 15/25, 16/23 | 1,9 / −0,1 / −1,8 m | 92–107 dk |
| Transformer, tohum 1 / 2 / 3 | 193,5 / 192,6 / 188,8 m | 144,5 / 144,2 / 144,3 m | 17/20, 16/24, 16/26 | 0,9 / 1,7 / 1,1 m | 325–413 dk |

- Altı eğitimin hepsi erken durma kuralıyla durdu: 10 epok boyunca 0,1 m'den fazla iyileşme olmadı. 30 epok sınırına hiçbiri varmadı.
- Ezberleme, ağın eğitim kesitlerinde doğrulama kesitlerine göre ne kadar daha iyi olduğudur (`docs/olcutler.md`). Faz 6'da bu değer anlamsızdı, çünkü eğitim ve doğrulama kesitleri farklı uçuş türlerindendi. Burada ikisi de olağan trafik. Değerler küçük (−1,8 ile 1,9 m), yani ağlar eğitim günlerini ezberlemedi.

### Doğrulama ve test koşuları

- Doğrulama ve test için `configs/adsb_validation_v2.yaml` ve `configs/adsb_test_v2.yaml` koşulardan önce commit'lendi (`f344269`). İkisinde aynı 27 yöntem var:
  - Faz 6'nın gerçek testindeki 19 yöntem: yalnızca sentetik veriyle eğitilip ayarlanan 11 yöntem ve Faz 6'da uyarlanan 8 yöntem;
  - bu ekte uyarlanan 8 yöntem.
- `adsb_test`, `configs/evaluation.yaml` içinde kilitli; yalnızca `--final` ile okunuyor.
- Doğrulama günü önce yalnızca kayıt için skorlandı (`results/runs/2026-12-12_adsb_validation_v2`, commit `f344269`). Sonra test günü bir kez koşuldu (`results/runs/2026-12-12_adsb_test_v2`, commit `646956c`). İki koşu da temiz commit'ten.
- **Şekiller:** Şekillerde yalnızca bu ekte uyarlanan dört çizgi var; öbürleri tablolarda. Bunun için değerlendirme kodu değişti: `figures.hidden` artık tohum gruplarını da gizleyebiliyor. Öteki koşuların şekilleri değişmiyor.

### Hız değişimi analizi

`scripts/analyze_speed_change.py --config configs/speed_change_adsb.yaml --final` (`results/runs/2026-12-12_speed_change_adsb`, commit `790b8fc`). Faz 6'nın analizi; yalnızca `adsb_test`'te, yalnızca betimler.

### Kod ve testler

- `realdata/adsblol.py`: parçalı arşivi akış olarak okuma, iz çözme, bölge, parçalara bölme, gün ve kaynak türü süzgeci.
- `scripts/extract_adsblol.py`: parça özetlerini denetleme, günleri paralel ayıklama.
- `experiments/real_data.py`: birden çok ham dosya, boşluk ölçümü. `realdata/pipeline.py`: `gaps_by_day`.
- `experiments/views.py`: şekillerde tohum grubunu gizleme.
- Testler: 569'un hepsi geçiyor. `tests/test_adsblol.py` (10 test) ayıklamanın her adımını denetliyor. `tests/test_experiment_configs.py`, ekin ayar dosyalarının Faz 6'nınkilerle aynı olduğunu denetliyor; yalnızca veri değişiyor. Eğitim kayıtlarını ve seçilen klasik ayarları da denetliyor.

## Ne çıktı

### Sentetik ve gerçek veri

`results/data/real_v2/summary.json`, `synthetic_vs_real.png`:

| | Sentetik doğrulama (v2) | adsb.lol eğitim | adsb.lol doğrulama | adsb.lol test | Faz 6 gerçek test |
|---|---|---|---|---|---|
| Kesit | 1.000 | 7.059 | 3.311 | 3.290 | 284 |
| Ortanca hız | 172 m/s | 182 m/s | 183 m/s | 176 m/s | 159 m/s |
| Dönüş adımlarının payı | %35 | %8,6 | %8,3 | %8,8 | %11 |
| Dönüş adımlarının ortanca dönüş hızı | 2,89 °/s | 0,94 °/s | 0,95 °/s | 0,99 °/s | 1,04 °/s |
| Ortanca dönüş süresi | 22 s | 8 s | 10 s | 10 s | 16 s |
| Yanal ivme, %99'luk değer | 1,92 g | 0,57 g | 0,56 g | 0,57 g | 0,59 g |
| Kesit içinde yer hızı değişimi, ortanca | 0 (sabit) | | | 26,8 m/s | 48,2 m/s |

- Üç adsb.lol günü birbirine çok benziyor. Eğitim, doğrulama ve test aynı dağılımdan geliyor.
- Faz 6'nın test gününe göre dönüşler biraz daha kısa ve seyrek; kesit içindeki hız değişimi daha küçük. Sentetik veriyle fark Faz 6'daki gibi büyük.

### Test günü (bir kez)

RMSE (m), oturma süresinden sonra. Öğrenilen yöntemlerde üç tohumun ortalaması, köşeli parantezde tohumlar arası aralık.

| Yöntem | Genel | Düz | Dönüş | Dönüş sonrası |
|---|---|---|---|---|
| *Yalnızca sentetik (Faz 5):* | | | | |
| Kalman filtresi, en iyi q | 216,5 | 215,9 | 220,9 | 216,7 |
| 7 modlu IMM | 159,5 | 146,9 | 200,8 | 198,8 |
| GRU | 255,8 [251,2–260,6] | 247,1 | 283,9 | 287,3 |
| Transformer | 194,8 [192,1–196,3] | 181,7 | 234,3 | 239,6 |
| *Faz 6'da uyarlanan (54 kesit):* | | | | |
| Kalman filtresi, en iyi q (gerçek) | 174,7 | 164,5 | 227,0 | 193,8 |
| 7 modlu IMM (gerçek) | 158,4 | 148,4 | 196,9 | 186,9 |
| GRU, ince ayarlı | 163,1 [160,4–165,0] | 151,4 | 202,6 | 199,2 |
| Transformer, ince ayarlı | 161,9 [161,0–162,8] | 148,2 | 203,9 | 205,9 |
| *Bu ekte uyarlanan (7.059 kesit):* | | | | |
| Kalman filtresi, en iyi q (adsb.lol) | 173,5 | 158,5 | 241,1 | 204,1 |
| 7 modlu IMM (adsb.lol) | 153,3 | 141,4 | 201,7 | 182,8 |
| GRU, adsb.lol | 147,0 [146,6–147,2] | 132,6 | 198,2 | 185,7 |
| **Transformer, adsb.lol** | **146,9 [146,8–146,9]** | **132,5** | **198,4** | **185,9** |

- Öteki yöntemler, genel / dönüş: 2 CV modlu IMM 161,1 / 209,5 m; yüksek q'lu Kalman filtresi 191,2 / 208,0 m; düşük q'lu Kalman filtresi 310,7 / 528,5 m.
- Doğrulama gününde de iki ağ IMM'in önündeydi: transformer (adsb.lol) 144,3 m, GRU (adsb.lol) 144,2 m, IMM (adsb.lol) 152,4 m.

### Karşılaştırmalar (test günü)

Faz 5'in kuralı: eşleştirilmiş bootstrap, üç tohumun hepsi aynı yönde olmalı. Fark, ilk yöntemin RMSE'si eksi ikincininki. Çiftler analiz planındaki sırayla; ilki birincil.

| Karşılaştırma | Genel | Düz | Dönüş | Dönüş sonrası |
|---|---|---|---|---|
| Transformer (adsb.lol) – 7 modlu IMM (adsb.lol) | daha iyi (−6,4 m) | daha iyi (−8,9 m) | daha iyi (−3,4 m) | daha kötü (+3,1 m) |
| Transformer (adsb.lol) – GRU (adsb.lol) | ayırt edilemez (−0,1 m) | ayırt edilemez (−0,2 m) | ayırt edilemez (+0,2 m) | ayırt edilemez (+0,2 m) |
| GRU (adsb.lol) – 7 modlu IMM (adsb.lol) | daha iyi (−6,3 m) | daha iyi (−8,8 m) | ayırt edilemez (−3,5 m) | daha kötü (+2,9 m) |
| Transformer (adsb.lol) – ince ayarlı transformer (Faz 6) | daha iyi (−15,0 m) | daha iyi (−15,8 m) | daha iyi (−5,5 m) | daha iyi (−20,1 m) |
| GRU (adsb.lol) – ince ayarlı GRU (Faz 6) | daha iyi (−16,1 m) | daha iyi (−18,8 m) | ayırt edilemez (−4,3 m) | daha iyi (−13,5 m) |

- Birincil karşılaştırmada transformer IMM'den genelde ve dönüşte daha iyi; fark küçük (%4,2 ve %1,7). Faz 6'nın test gününde ince ayarlı transformer IMM'den ayırt edilemiyordu (+2,1 m).
- GRU'nun dönüşteki ve Faz 6'ya göre dönüşteki "ayırt edilemez" sonucu tohum 3'ten geliyor: Tohum 1 ve 2 IMM'den dönüşte daha iyi (−5 ve −4 m), tohum 3'ün aralığı sıfırı içeriyor.

### Dönüş çevresinde hata

`results/runs/2026-12-12_adsb_test_v2/figures/adsb_test_aligned_rmse.png`. Dönüş başlangıcına hizalanmış eğriler:

| | Dönüş başında | Tepe | +30 s | +50 s |
|---|---|---|---|---|
| 7 modlu IMM (adsb.lol) | 156 m | 226 m (+18 s) | 188 m | 165 m |
| GRU, adsb.lol (tohumlar) | 150–152 m | 231–234 m (+16 s) | 182–184 m | 162–164 m |
| Transformer, adsb.lol (tohumlar) | 150–151 m | 233–236 m (+16 s) | 182–183 m | 162–163 m |
| Kalman filtresi, en iyi q (adsb.lol) | 172 m | 239 m (+26 s) | 236 m | 187 m |

- Ağlar dönüşe IMM'den daha düşük hatayla giriyor. Dönüşün ilk 15 saniyesinde ise hataları daha çok yükseliyor ve tepeleri 5–10 m yüksek. Sonra IMM'den daha hızlı iniyorlar.
- Dönüşün bitişine hizalanınca ağlar, bitişten sonraki 2–22 s boyunca IMM'in üstünde kalıyor; fark en çok ~5 m (+10 s'de transformer 195,7, IMM 190,3 m). "Dönüş sonrası daha kötü" sonucu buradan geliyor. 26 s'den sonra IMM'in altına iniyorlar.
- Yorum: Ağlar bir dönüşün başladığını IMM'in dönüş modlarından biraz geç fark ediyor, bitişini de biraz geç bırakıyor. Düz uçuştaki üstünlükleri bu kaybı karşılıyor.

### GRU tohum 3'ün iki kesiti

GRU (adsb.lol) tohum 3, test gününün iki kesitinde tek başına bozuluyor:

| Kesit | GRU, tohum 3 | GRU, tohum 1 / 2 | Transformer, tohum 1–3 | 7 modlu IMM (adsb.lol) |
|---|---|---|---|---|
| 3141 | 796 m | 162 / 186 m | 161–167 m | 187 m |
| 1423 | 363 m | 189 / 187 m | 181–186 m | 250 m |

- Aynı kesitlerde öbür iki GRU tohumu ve üç transformer 160–190 m'de. Bu kesitlerin GRU'yu neden bozduğu incelenmedi. Davranış, GRU'nun Faz 5'te ve Faz 7'de Test-D'deki ıraksamasına benziyor. Bu testte transformer tohumlarının en kötü kesiti 233–240 m.
- Bu iki kesit GRU tohum 3'ün güven aralıklarını genişletiyor. Genel RMSE'si yine de 147,2 m.

### Hız değişimi

`results/runs/2026-12-12_speed_change_adsb`. Test günü, kesit içindeki yer hızı değişimine göre eşit sayılı üç grup. Genel RMSE (m); tohumlarda RMSE'lerin ortalaması.

| Hız değişimi | Kesit | IMM | GRU | Transformer | IMM (adsb.lol) | GRU (adsb.lol) | Transformer (adsb.lol) |
|---|---|---|---|---|---|---|---|
| 1,6–19,3 m/s | 1.097 | 147 | 162 | 150 | 145 | 139 | 139 |
| 19,3–36,7 m/s | 1.097 | 157 | 236 | 187 | 151 | 146 | 146 |
| 36,7–134,4 m/s | 1.096 | 174 | 338 | 237 | 163 | 156 | 156 |

- Sütun başlıkları: IMM, sentetikte ayarlanan 7 modlu IMM; GRU ve transformer, yalnızca sentetik veriyle eğitilen ağlar.
- Ağların sentetik ayarlı IMM'e göre fazladan hatasıyla hız değişimi arasındaki korelasyon (kesitler üzerinden):
  - yalnızca sentetik veriyle eğitilenler: GRU +0,81, transformer +0,80 (Faz 6'nın test gününde +0,79 ve +0,73);
  - adsb.lol ince ayarından sonra: −0,32 ve −0,35. adsb.lol'da yeniden ayarlanan IMM'de de −0,37.
- Faz 6'nın kısayol bulgusu, yani ağların sentetik veride "hız sabittir" düzenini öğrenmesi, yeni günde tekrar etti. İnce ayar bu kısayolu kapatıyor: adsb.lol ağları her hız değişimi grubunda IMM'den (adsb.lol) 5–7 m daha iyi.

## Bitti ölçütlerinin kontrolü

| Ölçüt (analiz planı ve Faz 6) | Sonuç |
|---|---|
| Kurallar hiçbir adsb.lol dosyası açılmadan önce yazıldı | Geçti. `593497b`, adsb.lol verisinin işlendiği ilk commit'ten (`6509911`, `f9a0185`) önce. |
| İndirilen dosyalar onaylı listeyle aynı; özetleri kaydedildi | Geçti. 8 parçanın boyutu ve SHA-256 özeti GitHub'ınkiyle aynı; `configs/realdata_adsblol.yaml` içinde. |
| Boşluk dağılımı filtrelerden önce ölçüldü | Geçti. Düz uçuşta en çok ~20 s; 35 s'lik sınır kaldı. |
| Yumuşatma kontrolü: fark birkaç on metreyi geçmemeli | Geçti. Toplam 7,1–7,5 m; yana, dönüşte 5,0–5,4 m. |
| Test gününde en az 200 kesit | Geçti. 3.290. |
| Doğrulamada en az 1.000 dönüş adımı | Geçti. Yalnızca 1 °/s üstündeki dönüş adımları bile 17.896; 5.689 dönüş. |
| Günler ayrı; bir uçuş tek bir parçada | Geçti. Bir uçuş bir gün içinde; her parça ayrı günlerden. |
| İnce ayar ve yeniden ayar Faz 6'nın kurallarıyla; yalnızca veri değişti | Geçti. Testler ayar dosyalarını Faz 6'nınkilerle karşılaştırıyor. |
| Seçim yalnızca doğrulama gününde | Geçti. Epoklar ve klasik ayarlar `adsb_validation`'da seçildi. |
| Test bir kez koşuldu, temiz commit'ten | Geçti. `646956c`; hız değişimi analizi aynı koşunun tablolarını okuyor. |
| Tabloda üç grup; şekillerde yalnızca ekte uyarlananlar | Geçti. 27 yöntem; şekilde 4 çizgi. |
| Planlanan beş karşılaştırma, birincil önce | Geçti. Yukarıdaki tablo. |
| Hız değişimi analizi `adsb_test`'te, yalnızca betimler | Geçti. |
| Ham ve işlenmiş veri depoya girmez (ODbL) | Geçti. `data/` git'e girmiyor; depoda kod, gün listesi ve özetler var. |

## Kontrolde bulunanlar ve yapılan düzeltmeler

1. **Eğitimler tahminden uzun sürdü:** Ölçüm denemesine göre GRU'da epok başına ~2 dk bekleniyordu. Altı eğitim aynı anda koşunca işlemci paylaşıldı: GRU'da epok 3–6,5 dk, transformer'da 12–21 dk sürdü. Bu, sonuçları değil yalnızca süreyi etkiledi.
2. **Ham dosya adı:** Analiz planı tek bir ham dosya diyordu; gün başına dört dosya yazıldı (yukarıda). İçerik aynı.
3. **Commit mesajında bir sayı yanlış:** `790b8fc` (test koşusu) mesajında adsb.lol IMM'in genel RMSE'si 153,1 m yazıyor; doğrusu 153,3 m (`metrics.json`). Koşu kayıtları bu commit'e işaret ettiği için geçmiş yeniden yazılmadı; düzeltme bu notta ve kapanış commit'inde.
4. **IMM ayarlarından ikisi ızgara ucunda:** Kural gereği genişletilmedi (yukarıda).
5. **Şekillerde tohum grubunu gizleme:** 27 yöntemli koşu 8 rengi aşıyordu. Kod artık grup adını da gizliyor; testi var.

## Sonraki faz için notlar (Faz 8, rapor)

- **Ana bulgu:** Yeterli gerçek veriyle ince ayar alan transformer, aynı veride ayarlanan 7 modlu IMM'i hiç bakılmamış bir günde geçiyor. Kazanç küçük (%4) ve çoğu düz uçuştan; dönüşün başında IMM hâlâ daha hızlı tepki veriyor. Transformer ile GRU arasında başarım farkı yok, ama GRU'nun kazancı bir tohumda iki kesitte kararsızlaştı.
- **Raporda sınırlama olarak yazılacaklar:**
  - Tek bölge (Paris çevresi, 200 km) ve dört gün, hepsi çarşamba.
  - Yalnızca ADS-B konumu; "yaklaşık gerçek" (yumuşatma farkı ~7 m).
  - Ağların ince ayarı 7.059 kesitle, klasik yöntemlerin yeniden ayarı tek bir doğrulama gününde yapıldı.
- **Kaynak:** adsb.lol verisi ODbL 1.0 lisanslı. Rapor ve README kaynağı ODbL atfıyla verir: `github.com/adsblol/globe_history_2026`.
- **Faz 6 ile ilişkisi:** Faz 6'nın tablosu (54 kesit, `traffic` örnekleri) kayıt olarak kalır. Rapor iki gerçek test gününü yan yana verir. Faz 6'da uyarlanan yöntemler yeni günde de ölçüldü: ince ayarlı transformer 161,9 m, gerçek ayarlı IMM 158,4 m. Faz 6'daki sıralama yeni günde de aynı.
