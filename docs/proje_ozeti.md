# ELEC 642 Proje Önerisi: Manevra yapan uçak takibinde Kalman kazancını transformer ile öğrenmek

*9 Kasım 2026 · Ayberk Yalçınsoy*

Öneri 10 Kasım 2026'da derste 5 dakikada sunulacak; İngilizce öneri PDF'i (ELEC642_Project_Proposal_Ayberk_Yalcinsoy.pdf) sisteme yüklenecek. Proje, ders listesindeki 3. konu kapsamında: "Target/object tracking using CNNs or transformers".

**Karar (9 Kasım):** Ana yöntem GRU'lu KalmanNet'ten transformer tabanlı kazanca çevrildi. KalmanNet'in öğrenen kısmı bir GRU (RNN) olduğu için tek başına 3. konuyla örtüşmüyordu. GRU'lu KalmanNet artık karşılaştırma yöntemlerinden biri; 1D CNN isteğe bağlı ek.

## Bağlantılar

- Sunum (Türkçe, 7 slayt, konuşmacı notlu): https://claude.ai/artifact/QUrxSWF8jYjFR3jRz6UjPA
- Konuşma metni ve olası sorular: https://claude.ai/artifact/NHuqjXNtnB5RD32aqXsfbw
- Ön simülasyon kodu: `scripts/preliminary/on_simulasyon.py` (bu projede; Tablo 1'deki sayıları üretir)

## Başlık (PDF'teki)

Learning the Kalman Gain with a Transformer for Maneuvering Aircraft Tracking: Comparison with KalmanNet, the Kalman Filter and the Interacting Multiple Model Filter

## Amaç ve araştırma soruları

Düz uçuştaki doğruluğu kaybetmeden manevralardaki takip hatasını azaltmak; bunun için Kalman kazancını bir transformer ile veriden öğrenmek.

1. **Başarım:** Transformer ile öğrenilen kazanç, IMM'e ve GRU'lu KalmanNet'e yetişebilir ya da onları geçebilir mi?
2. **Genelleme:** Eğitimde görülmeyen dönüş hızlarında ve gürültü seviyelerinde de doğru mu?
3. **Veri ihtiyacı:** Bunun için ne kadar eğitim verisi gerekiyor?

## Ön simülasyon sonuçları

Senaryo: 110 m/s, 3°/s ile 180° dönüş, radar 2 s'de bir, eksen başına σ = 250 m. 300 Monte Carlo denemesi, konum RMSE (m):

| Filtre | Dönüş öncesi | Dönüşte | Dönüş sonrası |
|---|---|---|---|
| Kalman, düşük q (0,5 m/s²) | 111 | 1.226 | 1.009 |
| Kalman, yüksek q (6 m/s²) | 189 | 254 | 194 |
| IMM, 2 CV modu (0,05 ve 8 m/s²) | 138 | 252 | 172 |

Düşük q'da tepe hata dönüşün sonunda 1.777 m. Hata, dönüş bittikten 78 s sonra düz uçuştaki değerinin 1,5 katının altına iniyor. Evreler: 60 s'lik oturma süresinden sonraki 60 s düz uçuş, 60 s dönüş, dönüşten sonraki 90 s.

## Yöntem

- Durum [p_x, p_y, v_x, v_y]; tahmin sabit hız (CV) modeliyle, T = 2 s.
- 1. aşama: konum ölçümü (doğrusal). 2. aşama: menzil ve açı (doğrusal olmayan, EKF).
- **Önerilen yöntem:** KalmanNet'in yapısı korunuyor (tahmin CV modeliyle, güncelleme kazanç × inovasyon), ama kazancı GRU yerine küçük, nedensel bir transformer kodlayıcı üretiyor. Bu fikir KalmanFormer adıyla önerildi (Shen vd., 2025; Lorenz sistemi ve robot verisinde denenmiş, manevra yapan hedeflerde değil).
  - Girdi: son L adımın (ör. L = 16) KalmanNet öznitelikleri: inovasyon, ölçüm farkı, durum güncelleme farkı.
  - Transformer: 2 katman, 2–4 dikkat başlığı; boyutlar doğrulama setinde seçilecek.
  - Eğitim: uçtan uca, gerçek konuma göre MSE, zamanda geri yayılım. PyTorch, KalmanNet'in açık kodundan başlanarak (GRU yerine transformer).
- **Karşılaştırma yöntemleri:** düşük ve yüksek q'lu Kalman filtresi (2. aşamada EKF), CV + koordineli dönüş (CT) modelli IMM ve aynı veriyle eğitilen GRU'lu orijinal KalmanNet. Klasik yöntemlerin parametreleri doğrulama setinde ayarlanacak (FilterPy veya Stone Soup).
- **İsteğe bağlı:** aynı yapıda 1D CNN (zamansal evrişim) ile kazanç; ROS 2 + RViz ile canlı demo.

## Veri seti

| Özellik | Değer |
|---|---|
| İzler | Rastgele düz bölümler ve koordineli dönüşler; iz başına 150 adım (300 s) |
| Hız | 100–250 m/s |
| Dönüş hızı | Eğitim ve doğrulamada 1–5 °/s; testte 8 °/s'ye kadar (eğitimde görülmemiş) |
| Radar | T = 2 s; 1. aşamada konum (eksen başına σ = 250 m), 2. aşamada menzil + açı |
| Boyut | 10.000 eğitim, 1.000 doğrulama, 1.000 test izi; sabit rastgele tohumlar |
| Ek test setleri | Farklı ölçüm gürültüsü seviyeleri ve daha uzun güncelleme aralıkları |
| İsteğe bağlı gerçek veri | OpenSky Network ADS-B rotaları; radar ölçümleri bu rotalardan simüle edilecek |

## Değerlendirme

Evre bazında RMSE, tepe hata, toparlanma süresi ve adım başına çalışma süresi; en az 100 Monte Carlo denemesi. Üçüncü soru için transformer'lı filtre ve KalmanNet 1.000, 3.000 ve 10.000 izle eğitilecek.

## 8 haftalık plan

1. Teori ve literatür
2. Simülatör ve veri seti
3. Kalman filtresi, EKF ve IMM
4. ve 5. Transformer'lı filtre ve KalmanNet: uygulama ve eğitim
6. Deneyler ve genelleme testleri
7. İsteğe bağlı ekler: 1D CNN, ROS 2 demo, OpenSky testi
8. Rapor ve sunum

**Risk:** Öğrenilen kazanç IMM'i geçemeyebilir; gerçek otomotiv radar verisiyle yapılan bir çalışmada IMM, KalmanNet'ten daha iyi çıktı (Mehrfard vd., 2024). Proje bu yüzden adil bir karşılaştırma olarak kurgulandı.

## Kaynaklar (PDF'teki sırayla)

1. E. Mazor vd., "Interacting multiple model methods in target tracking: A survey," IEEE Trans. Aerosp. Electron. Syst., vol. 34, no. 1, pp. 103–123, 1998.
2. X. R. Li ve V. P. Jilkov, "Survey of maneuvering target tracking. Part I: Dynamic models," IEEE Trans. Aerosp. Electron. Syst., vol. 39, no. 4, pp. 1333–1364, 2003.
3. Y. Bar-Shalom, X. R. Li ve T. Kirubarajan, Estimation with Applications to Tracking and Navigation, Wiley, 2001.
4. G. Revach vd., "KalmanNet: Neural network aided Kalman filtering for partially known dynamics," IEEE Trans. Signal Process., vol. 70, pp. 1532–1547, 2022.
5. S. Shen vd., "KalmanFormer: Using transformer to model the Kalman gain in Kalman filters," Front. Neurorobot., vol. 18, 1460255, 2025. https://doi.org/10.3389/fnbot.2024.1460255
6. G. Zhao vd., "Transformer-based maneuvering target tracking," Sensors, vol. 22, no. 21, 8482, 2022. https://doi.org/10.3390/s22218482
7. Y. Zhao vd., "IMMNet: Hybrid fusion of model-based and data-driven approaches for maneuvering target tracking," arXiv:2607.13573, 2026.
8. M. Mari ve L. Snidaro, "Ensemble of KalmanNets with innovation-based attention for robust target tracking," Information Fusion, vol. 127, 2026.
9. J. Huang, H. Hu ve L. Kang, "Time convolutional network-based maneuvering target tracking with azimuth–Doppler measurement," Sensors, vol. 24, no. 1, 263, 2024.
10. A. Mehrfard vd., "Performance evaluation of deep learning-based state estimation: A comparative study of KalmanNet," arXiv:2411.16930, 2024.
11. M. Schäfer vd., "Bringing up OpenSky: A large-scale ADS-B sensor network for research," Proc. IPSN, 2014, pp. 83–94.
