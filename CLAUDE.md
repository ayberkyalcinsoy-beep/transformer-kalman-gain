# ELEC 642 projesi: Kalman kazancını transformer ile öğrenerek manevra yapan uçak takibi

Bu klasör, claude.ai'deki bir sohbette hazırlanan proje önerisinin devamıdır. Proje sahibi Ayberk Yalçınsoy. Ders: ELEC 642 Machine Learning for Signal Processing (2026–2027 Güz), listedeki 3. konu: "Target/object tracking using CNNs or transformers".

## Çalışma kuralları

- Kullanıcıyla Türkçe ve sade bir dille konuş. Kalman filtresi, IMM ve KalmanNet gibi kavramları kullanıcı bu projede yeni öğrendi; teknik bir terimi ilk kullandığında kısaca tanımla. Genel tanımlar için `docs/kavramlar.md` dosyasına bak.
- Kod, kod yorumları ve final raporu İngilizce olsun (öneri PDF'i İngilizce).
- Bağlayıcı proje tanımı `docs/oneri/ELEC642_Project_Proposal_Ayberk_Yalcinsoy.pdf` dosyasıdır. Yöntemden, veri setinden veya ölçütlerden sapmak gerekirse önce kullanıcıya sor.
- Sonuç uydurma. Rapordaki her sayı bir kod çalıştırmasından gelmeli; rastgele tohumları sabitle, konfigürasyonları kaydet.
- İşe başlamadan önce sohbette konuşulanların tamamı için `docs/sohbet_gecmisi.md` dosyasını oku.

## Durum (2 Aralık 2026)

- Öneri hazırlandı ve sisteme yüklendi (İngilizce, 3 sayfa).
- 10 Kasım 2026'da derste 5 dakikalık sözlü sunum yapıldı; slayt açılmadı. Hocanın geri bildirimi bu klasörde yok, kullanıcıya sor.
- Ön simülasyon hazır: `src/preliminary/on_simulasyon.py`, öneri PDF'indeki Tablo 1'i üretiyor.
- Asıl uygulama henüz başlamadı. 8 haftalık plan 10 Kasım'da başlayacaktı. Takvimi ve final teslim tarihini kullanıcıyla yeniden netleştir.

## Problem ve amaç

Sabit hız (CV) modelli bir Kalman filtresi, manevra sırasında ikilemde kalır. Kazanç, süreç gürültüsü q ile bir kere ayarlanır ve sabit kalır:
- Düşük q seçilirse filtre düz uçuşta pürüzsüzdür, ama dönüşte geride kalır.
- Yüksek q seçilirse dönüşü takip eder, ama düz uçuşta gürültülüdür.

IMM bu ikilemi daha iyi çözer, ama modelleri, geçiş olasılıkları ve gürültü ayarları elle tasarlanır.

**Amaç:** Düz uçuştaki doğruluğu kaybetmeden manevralardaki takip hatasını azaltmak. Bunun için Kalman kazancı bir transformer ile veriden öğrenilecek.

Araştırma soruları:
- **RQ1, başarım:** Transformer ile öğrenilen kazanç, IMM'e ve GRU'lu KalmanNet'e yetişebilir ya da onları geçebilir mi?
- **RQ2, genelleme:** Eğitimde görülmeyen dönüş hızlarında ve gürültü seviyelerinde de doğru mu?
- **RQ3, veri ihtiyacı:** Bu doğruluk için ne kadar eğitim verisi gerekiyor?

## Karar günlüğü

- **8 Kasım:** Kolay bulunabilir veri isteğiyle "manevra yapan hedef takibi" konusu seçildi; senaryo, 180° dönüş yapan bir uçak. Veri simülasyonla üretilecek; OpenSky gerçek veri kontrolü ve ROS 2 + RViz demosu isteğe bağlı. Kullanıcının ROS 2 kurulu bir Ubuntu bilgisayarı var.
- **9 Kasım:** Ana yöntem GRU'lu KalmanNet'ten transformer tabanlı kazanca çevrildi. Sebep: KalmanNet'in öğrenen kısmı bir RNN (GRU) olduğu için 3. konuyla ("CNNs or transformers") örtüşmüyordu. GRU'lu KalmanNet karşılaştırma yöntemi oldu; 1D CNN isteğe bağlı ek.
- **10 Kasım:** Öneri sözlü olarak sunuldu.

## Ön simülasyon (src/preliminary/on_simulasyon.py)

**Senaryo:**
- 110 m/s hızla 60 s düz uçuş, ardından 3 °/s ile 60 s dönüş (180°) ve 90 s düz uçuş.
- İlk 60 s oturma süresi; değerlendirmeye girmiyor.
- Radar konumu T = 2 s'de bir ölçüyor, eksen başına σ = 250 m.
- Durum x = [px, py, vx, vy]; CV modeli.
- Q = σa² G Gᵀ; P0 = diag(250², 250², 20², 20²); filtreler gerçek başlangıç durumundan başlıyor.

**Filtreler:**
- Kalman filtresi: σa = 0,5 (düşük q) ve 6,0 m/s² (yüksek q).
- Ön IMM: İki CV modu (σa = 0,05 ve 8,0), geçiş matrisi [[0,98; 0,02], [0,05; 0,95]], μ0 = [0,95; 0,05].

**Deney:** 300 Monte Carlo denemesi, tohum 42. Şekil için örnek koşu tohum 7.

| Konum RMSE (m) | Dönüş öncesi | Dönüşte | Dönüş sonrası |
|---|---|---|---|
| Kalman, düşük q | 111 | 1.226 | 1.009 |
| Kalman, yüksek q | 189 | 254 | 194 |
| IMM, 2 CV modu | 138 | 252 | 172 |

Düşük q'da tepe hata dönüşün sonunda 1.777 m. Toparlanma 78 s sürüyor; toparlanma, adım RMSE'sinin düz uçuş RMSE'sinin 1,5 katının altına indiği ilk an olarak tanımlı. Yeni bir taban yöntem yazınca önce bu sayıları yeniden üreterek doğrula.

## Yöntem (öneriden)

**Modeller:**
- Tahmin: CV modeli, x_{k+1} = F x_k + w_k.
- Ölçüm: z_k = h(x_k) + v_k.
- 1. aşama: Konum ölçümü (doğrusal).
- 2. aşama: Menzil ve açı (doğrusal olmayan; klasik tarafta EKF).

**Karşılaştırma yöntemleri:**
1. Düşük ve yüksek q'lu Kalman filtresi (2. aşamada EKF).
2. CV + koordineli dönüş (CT) modelli IMM.
3. Orijinal KalmanNet [4]: GRU ile kazanç üretir, önerilen yöntemle aynı veride eğitilir.

1 ve 2'nin parametreleri (q, IMM geçiş olasılıkları) doğrulama setinde ayarlanır. Bunlar için FilterPy veya Stone Soup kullanılabilir.

**Önerilen yöntem (transformer tabanlı Kalman kazancı):**
- Yapı KalmanNet ile aynı; tek fark, kazancı GRU yerine küçük, nedensel bir transformer kodlayıcının üretmesi.
- Girdi: son L adımın (ör. L = 16) KalmanNet öznitelikleri: inovasyon, ölçüm farkı ve durum tahmini farkları.
- Güncelleme: x̂_k = x̂_{k|k−1} + K_k (z_k − h(x̂_{k|k−1})), burada K_k = Transformer_θ(f_{k−L+1}, …, f_k).
- Boyutlar: 2 katman, 2–4 dikkat başlığı; kesin boyutlar doğrulama setinde seçilecek.
- Eğitim: Gerçek konuma göre MSE kaybıyla, filtre zinciri boyunca zamanda geri yayılımla uçtan uca.
- Uygulama: PyTorch; KalmanNet'in açık kodundan başlanabilir.
- Benzer fikir: KalmanFormer [5]; o çalışma Lorenz sistemi ve robot verisinde denendi, manevra yapan hedeflerde denenmedi.

**İsteğe bağlı ekler:**
- Aynı yapıda nedensel 1D CNN (zamansal evrişim) ile kazanç [9].
- ROS 2 + RViz ile canlı demo.
- OpenSky ADS-B rotalarıyla gerçek veri kontrolü [11].

## Veri seti (sentetik)

| Özellik | Değer |
|---|---|
| İzler | Rastgele düz bölümler ve sola/sağa koordineli dönüşler; iz başına 150 adım (300 s) |
| Hız | 100–250 m/s |
| Dönüş hızı | Eğitim ve doğrulamada 1–5 °/s; testte 8 °/s'ye kadar (eğitimde görülmemiş) |
| Radar | T = 2 s; 1. aşamada konum (σ = 250 m/eksen), 2. aşamada menzil + açı |
| Boyut | 10.000 eğitim, 1.000 doğrulama, 1.000 test izi; sabit rastgele tohumlar |
| Ek test setleri | Farklı ölçüm gürültüsü seviyeleri ve daha uzun güncelleme aralıkları |
| Gerçek değer | Her adımda gerçek konum ve hız |

## Değerlendirme

- Konum RMSE'si dönüş öncesi, dönüş sırası ve dönüş sonrası için ayrı ayrı raporlanacak.
- Ek ölçütler: tepe hata, toparlanma süresi, adım başına çalışma süresi.
- RQ2: Görülmemiş dönüş hızları ve gürültü seviyeleriyle test.
- RQ3: Transformer'lı filtre ve KalmanNet 1.000, 3.000 ve 10.000 izle eğitilecek.
- Sonuçlar test setinde en az 100 Monte Carlo denemesinin ortalaması olacak.

## 8 haftalık plan (öneriden)

1. Teori ve literatür
2. Simülatör ve veri seti
3. Kalman filtresi, EKF ve IMM
4. ve 5. Transformer'lı filtre ve KalmanNet: uygulama ve eğitim
6. Deneyler ve genelleme testleri
7. İsteğe bağlı ekler: 1D CNN, ROS 2 demo, OpenSky testi
8. Rapor ve sunum

**Risk:** Öğrenilen filtreler IMM'i geçemeyebilir. Gerçek otomotiv radar verisinde IMM, KalmanNet'ten daha iyi çıktı [10]. Proje adil bir karşılaştırma olarak kurgulandı; her sonuç, farkın nereden geldiği analiziyle raporlanacak.

## Önerilen kod yapısı (henüz oluşturulmadı)

```
src/sim/        yörünge ve radar simülatörü, veri seti üretimi
src/filters/    kf.py, ekf.py, imm.py (CV ve CT modelleri)
src/learned/    kalmannet_gru.py, kalman_transformer.py, (isteğe bağlı) kalman_cnn.py
src/train.py    eğitim
src/evaluate.py evre bazında RMSE, tepe hata, toparlanma süresi
configs/        deney ayarları (YAML)
data/           üretilen veri setleri (npz)
results/        tablolar ve şekiller
tests/          birim testleri (ör. ön simülasyon sayılarının yeniden üretimi)
```

## Kullanıcıya sorulacaklar

- 10 Kasım sunumunda hocanın geri bildirimi
- Final teslim tarihi ve rapor biçimi
- Hesaplama imkânı (GPU var mı?)
- Taban yöntemler için hazır kütüphane mi, kendi kodumuz mu?
- ROS 2 demosu istiyor mu?

## Klasördeki dosyalar

- `docs/oneri/ELEC642_Project_Proposal_Ayberk_Yalcinsoy.pdf`: Sisteme yüklenen öneri. `docs/oneri/kaynak/` altında HTML kaynağı, Şekil 1 ve PDF üretim betiği var.
- `docs/odev/ProjectProposal-ELEC642.pdf`: Hocanın gönderdiği ödev metni.
- `docs/sohbet_gecmisi.md`: claude.ai sohbetinin tam dökümü.
- `docs/proje_ozeti.md`, `docs/proje_amaci.md`, `docs/kavramlar.md`: Proje özeti, amaç ve kavram tanımları.
- `docs/sunum/`:
  - Türkçe sunum (PDF)
  - Konuşma metni ve olası soru-cevaplar (MD, PDF)
  - Slaytsız sözlü anlatım metni
- `src/preliminary/on_simulasyon.py`: Tablo 1'i yeniden üretir.
- `src/preliminary/figure1/`: Öneri PDF'indeki Şekil 1'in betikleri. Önce `holding_sim2.py imm_c`, sonra `fig.py en fig_en.png 2.85 2.76 300 8.5 "#FFFFFF" Carlito`.

## Kaynaklar

1. E. Mazor vd., "Interacting multiple model methods in target tracking: A survey," IEEE TAES, 34(1), 103–123, 1998.
2. X. R. Li ve V. P. Jilkov, "Survey of maneuvering target tracking. Part I: Dynamic models," IEEE TAES, 39(4), 1333–1364, 2003.
3. Y. Bar-Shalom, X. R. Li ve T. Kirubarajan, Estimation with Applications to Tracking and Navigation, Wiley, 2001.
4. G. Revach vd., "KalmanNet: Neural network aided Kalman filtering for partially known dynamics," IEEE TSP, 70, 1532–1547, 2022. https://arxiv.org/abs/2107.10043
5. S. Shen vd., "KalmanFormer: Using transformer to model the Kalman gain in Kalman filters," Front. Neurorobot., 18, 1460255, 2025. https://doi.org/10.3389/fnbot.2024.1460255
6. G. Zhao vd., "Transformer-based maneuvering target tracking," Sensors, 22(21), 8482, 2022. https://doi.org/10.3390/s22218482
7. Y. Zhao vd., "IMMNet: Hybrid fusion of model-based and data-driven approaches for maneuvering target tracking," arXiv:2607.13573, 2026. https://arxiv.org/abs/2607.13573
8. M. Mari ve L. Snidaro, "Ensemble of KalmanNets with innovation-based attention for robust target tracking," Information Fusion, 127, 2026. https://air.uniud.it/handle/11390/1314667
9. J. Huang, H. Hu ve L. Kang, "Time convolutional network-based maneuvering target tracking with azimuth–Doppler measurement," Sensors, 24(1), 263, 2024. https://doi.org/10.3390/s24010263
10. A. Mehrfard vd., "Performance evaluation of deep learning-based state estimation: A comparative study of KalmanNet," arXiv:2411.16930, 2024. https://arxiv.org/abs/2411.16930
11. M. Schäfer vd., "Bringing up OpenSky: A large-scale ADS-B sensor network for research," IPSN 2014, 83–94. Tarihsel veri erişimi: https://openskynetwork.github.io/opensky-api/trino.html
