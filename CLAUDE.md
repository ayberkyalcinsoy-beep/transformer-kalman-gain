# ELEC 642 projesi: Kalman kazancını transformer ile öğrenerek manevra yapan uçak takibi

Bu klasör, claude.ai'deki bir sohbette hazırlanan proje önerisinin devamıdır. Proje sahibi Ayberk Yalçınsoy. Ders: ELEC 642 Machine Learning for Signal Processing (2026–2027 Güz), listedeki 3. konu: "Target/object tracking using CNNs or transformers".

## Çalışma kuralları

- Kullanıcıyla Türkçe ve sade bir dille konuş. Kalman filtresi, IMM ve KalmanNet gibi kavramları kullanıcı bu projede yeni öğrendi; teknik bir terimi ilk kullandığında kısaca tanımla. Genel tanımlar için `docs/kavramlar.md` dosyasına bak.
- Kod, kod yorumları ve final raporu İngilizce olsun (öneri PDF'i İngilizce).
- Bağlayıcı proje tanımı `docs/oneri/ELEC642_Project_Proposal_Ayberk_Yalcinsoy.pdf` dosyasıdır. Yöntemden, veri setinden veya ölçütlerden sapmak gerekirse önce kullanıcıya sor. Onaylanmış sapmalar `PLAN.md` içindeki "Öneriden sapmalar" tablosundadır.
- Sonuç uydurma. Rapordaki her sayı bir kod çalıştırmasından gelmeli; rastgele tohumları sabitle, konfigürasyonları kaydet.
- İş planı `PLAN.md` dosyasıdır: fazlar, bitti ölçütleri, alınan kararlar ve kod mimarisi oradadır. Bir faza başlamadan önce o fazı oku. Plan dışı bir iş çıkarsa önce kullanıcıya sor, sonra planı güncelle.
- Her faz bitince o fazın bitti ölçütlerini tek tek denetle ve sonucu `docs/notlar/faz-N.md` dosyasına yaz. Sonra değişiklikleri `main` dalına commit'le, `faz-N` etiketini at ve GitHub'a gönder (push). Bütün fazlar bitince genel bir son kontrol yap.
- İşe başlamadan önce sohbette konuşulanların tamamı için `docs/sohbet_gecmisi.md` dosyasını oku. Bu dosya yalnızca yerelde durur, depoya girmez.

## Durum (12 Aralık 2026)

- Öneri hazırlandı ve sisteme yüklendi (İngilizce, 3 sayfa).
- 10 Kasım 2026'da derste 5 dakikalık sözlü sunum yapıldı; slayt açılmadı.
- Proje planı kullanıcıyla birlikte kesinleşti: `PLAN.md` (9 faz).
- Depo GitHub'da ve herkese açık: https://github.com/ayberkyalcinsoy-beep/transformer-kalman-gain (4 Aralık'a kadar adı `transformer-kalman-tracking` idi; eski adres yeni adrese yönlenir)
- Faz 0 (hazırlık) yapıldı: sanal ortam, `kalman_tracking` paketi, ön simülasyonun pakete taşınması ve testler. Kontrol sonuçları `docs/notlar/faz-0.md` dosyasında.
- Faz 1 (sentetik veri seti) yapıldı: 8 set, 14.800 iz, 129 MB. 65 kontrolün hepsi geçti. Veri kartı `docs/veri_karti.md`, kontrol sonuçları `docs/notlar/faz-1.md` dosyasında. Veri `data/` altında; depoya girmez, tek komutla bayt bayt aynı üretilir.
- Faz 2 (klasik yöntemler ve değerlendirme altyapısı) yapıldı. Ayarlar doğrulama setinde arandı. En iyisi 7 modlu IMM: bir CV modu ve üç dönüş hızında sola ve sağa CT modları. Doğrulamada genel RMSE'ler:
  - 7 modlu IMM: 188 m
  - Kalman filtresi, düşük q: 1.485 m
  - Kalman filtresi, yüksek q: 260 m
  - Kalman filtresi, en iyi q (σa 11,6): 234 m

  Taban tablosu `results/runs/2026-12-03_baselines_2` klasöründe, kontrol sonuçları `docs/notlar/faz-2.md` dosyasında.
- Faz 3 (öğrenilen kazanç çerçevesi ve GRU'lu KalmanNet) yapıldı. 30.000 izlik aramada seçilen GRU (128 gizli birim, 1 katman) üç tohumla eğitildi. Doğrulamada genel RMSE'ler:
  - GRU: 168 m (üç tohum 168,2–168,5 m)
  - 7 modlu IMM: 188 m
  - Kalman filtresi, en iyi q: 234 m

  Test-E'nin dönüşünde ise GRU geride: 264–307 m, IMM 198 m. Sebep: Ağ, eğitim verisindeki dönüş zamanlamasını öğrenmiş (dönüş zamanı taraması, `results/runs/2026-12-04_gru_turn_start_sweep`). Kontrol sonuçları `docs/notlar/faz-3.md` dosyasında.
- Faz 4 (veri v2 ve transformer tabanlı kazanç) yapıldı. Kontrol sonuçları `docs/notlar/faz-4.md` dosyasında.
  - Veri v2: dönüşün ne zaman geleceğini ele vermeyen veri (karar 17). 9 set, 82 kontrolün hepsi geçti; veri kartında "Sürüm v2" bölümü. Klasik yöntemler v2'de yeniden ayarlandı; en iyi q yine σa 11,6.
  - GRU v2'de yeniden arandı ve üç tohumla eğitildi; seçilen ayar yine 128 gizli birim, 1 katman. Dönüş zamanı ölçütü (%5) geçti: yayılım %1,5–2,6 (v1'de %51–77).
  - Transformer araması L = 32 (son 64 s), model boyutu 64, 2 katmanı seçti; 105.608 parametre (GRU 118.280). Üç tohum GPU'da eğitildi.
  - Doğrulamada genel RMSE'ler: transformer 168–170 m, GRU 167–168 m, 7 modlu IMM 182 m, Kalman filtresi en iyi q 232 m. Transformer IMM'i 12–13 m geçiyor, aynı tohumlu GRU'nun 1–2 m gerisinde.
  - Test-E: transformer 148–149 m, GRU 145–147 m, IMM 164 m; dönüşte 182–183, 181–183 ve 203 m. Taramada transformer tohumlarının yayılımı %2,7–3,6.
  - Kazanç dönüş başlayınca iki ağda da yükseliyor; transformer dönüşte en yeni adıma daha çok bakıyor (`results/runs/2026-12-06_gain_analysis_v2`).
- Faz 5 (ana deneyler) yapıldı. Kontrol sonuçları ve bütün tablolar `docs/notlar/faz-5.md` dosyasında. Altı koşu tek komutla üretiliyor: `scripts/run_phase5.py --final`. Analiz planı test setlerinden önce yazıldı: `docs/analiz_plani.md`.
  - 27 eğitim: RQ3 boyutları, 60.000 iz, K₀'sız ablasyon. Karar 19'da iki yöntem için de 60.000 iz seçildi. Düşüş belirgin çıktı; proje sahibi daha büyük set eğitilmemesine karar verdi (karar 22).
  - RQ1, Test-A: transformer 166,1 m, GRU 165,5 m, 7 modlu IMM 181,2 m, Kalman filtresi en iyi q 233,1 m, üst sınır 92,7 m. Transformer IMM'den daha iyi (−15,1 m; dönüşte −16,5 m), GRU'dan ayırt edilemez. Öğrenilen ikisi Kalman filtresiyle üst sınır arasındaki açığın %48'ini kapatıyor, IMM %37'sini.
  - RQ2: Hızlı dönüşte (Test-B) transformer en iyi yarışan yöntem: 265,9 m; IMM 355,8, GRU 368,7, Kalman filtresi 276,0 m. Gürültü değişince (Test-C) IMM'den yine daha iyi. T = 4 s'de (Test-D) IMM'in gerisinde (291,9'a karşı 224,6 m) ama kararlı; GRU izlerin %5–13'ünde ıraksıyor.
  - RQ3: İki yöntem de IMM'i genel RMSE'de 3.000 izle, dönüşte 10.000 izle geçiyor; hata 60.000 izde de düşüyor.
  - Ablasyon: K₀'sız transformer, K₀ + ΔK ile ayırt edilemez. 60.000 izlik GRU dönüş zamanı ölçütünü (%5) geçti: yayılım %2,7–3,6.
- Faz 6 (gerçek uçuş verisiyle test) yapıldı. Kontrol sonuçları ve tablolar `docs/notlar/faz-6.md` dosyasında.
  - Gerçek veri yalnızca `traffic` 2.13 kütüphanesinin örnek uçuşlarından; indirme yok (karar 23). Kesitler: test 284 (2021-10-07, Paris), yavaş test 195 (aynı gün, 100 m/s altı), doğrulama 161 (ölçüm uçağı SAVAN, 9 gün), ince ayar eğitimi 54.
  - Gerçek dönüşler çok daha yumuşak: dönüş adımlarının ortanca dönüş hızı 0,8–1,0 °/s (sentetikte 2,9). Gerçek kesitlerde yer hızı da değişiyor (ortanca 28–48 m/s); sentetik izlerde hız sabit.
  - Gerçek doğrulamada eşik aşıldı: dönüş kazancı GRU'da %3,1'e, transformer'da %9,9'a düştü (sınır %12,6). Proje sahibi 54 kesitle ince ayarı seçti. Kurallar ince ayardan önce yazıldı (`docs/analiz_plani_faz6.md`). Kalman filtresi ve 7 modlu IMM gerçek doğrulamada yeniden ayarlandı.
  - Gerçek test (bir kez), genel RMSE:
    - Yalnızca sentetik: transformer 201,3 m, GRU 268,4 m, 7 modlu IMM 165,1 m, Kalman filtresi en iyi q 217,1 m.
    - Gerçeğe uyarlanmış: ince ayarlı transformer 165,6 m, ince ayarlı GRU 167,3 m, IMM 163,5 m. İnce ayarlı transformer bu IMM'den genelde ve dönüşte ayırt edilemez, dönüş sonrasında daha kötü.
  - Ağların fazladan hatası kesit içindeki hız değişimiyle güçlü ilişkili (korelasyon GRU +0,79, transformer +0,73; ince ayardan sonra yaklaşık 0). Ağlar "hız sabit" kısayolunu da öğrenmiş.
  - Yavaş testte en iyisi 2 CV modlu IMM (177 m); öğrenilen filtreler ince ayardan sonra da geride (230–239 m).
- Faz 7 (menzil + açı ölçümü) yapıldı. Kontrol sonuçları ve tablolar `docs/notlar/faz-7.md` dosyasında.
  - Veri v2_rb: v2'nin aynı izleri, yalnızca radar farklı (menzil σ 100 m, açı σ 0,2°); 72 kontrolün hepsi geçti. Klasik yöntemler EKF; en iyi q yine σa 11,6. 7 modlu IMM'in dönüş hızları 1,5, 3,0 ve 4,5 °/s.
  - İlk eğitimler radarın dibinden geçen izlerde ıraksadı. Karar 26 ile öznitelikler metreye çevrildi ve ΔK radara yakında azaltıldı; altı eğitim baştan yapıldı.
  - Test-A, genel RMSE: GRU 138,5 m, transformer 140,2 m, 7 modlu IMM 153,8 m, en iyi q'lu EKF 220,2 m, üst sınır 82,4 m. Transformer IMM'den daha iyi (−13,7 m; dönüşte −12,0 m), GRU'dan biraz kötü (+1,7 m). Öğrenilen ikisi açığın %58–59'unu kapatıyor, IMM %48'ini.
  - Hızlı dönüşte (Test-B) iki ağ IMM'den çok daha iyi (182–185 m; IMM 421,6 m). Gürültü değişince (Test-C) de IMM'den iyiler. T = 4 s'de (Test-D) ikisi de IMM'in ve en iyi q'lu EKF'nin gerisinde (transformer 394 m, IMM 190 m); GRU bazı izlerde ıraksıyor.
  - Öğrenilen filtreler radara yakın izlerde de IMM'den iyi; üstünlükleri uzaklıkla büyüyor.
- Faz 6'nın adsb.lol eki yapıldı (karar 25 ve 27). Kontrol sonuçları ve tablolar `docs/notlar/faz-6-ek.md` dosyasında.
  - Veri: adsb.lol arşivinden dört gün, Paris çevresi (200 km). Eğitim iki gün, 7.059 kesit; doğrulama 3.311; test 3.290. Kurallar veriden önce yazıldı: `docs/analiz_plani_faz6_ek.md`. İndirilen 14,3 GB ayıklamadan sonra silindi; yalnızca gün başına küçük ham dosyalar duruyor.
  - İki ağ eğitim günleriyle ince ayar aldı (her tohum kendi 60.000 izlik modelinden). Kalman filtresi ve 7 modlu IMM doğrulama gününde yeniden ayarlandı.
  - Yeni test günü (bir kez), genel RMSE: transformer (adsb.lol) 146,9 m, GRU (adsb.lol) 147,0 m, 7 modlu IMM (adsb.lol) 153,3 m.
  - Birincil karşılaştırma: Transformer bu IMM'den genelde (−6,4 m) ve dönüşte (−3,4 m) daha iyi, dönüş sonrasında biraz daha kötü (+3,1 m). GRU'dan ayırt edilemez. Kazancın çoğu düz uçuştan geliyor; dönüşün başında IMM hâlâ daha hızlı.
  - İki ağ da Faz 6'nın 54 kesitlik ince ayarından genelde 15–16 m daha iyi. Hız değişimi kısayolu ince ayardan sonra kalmıyor (korelasyon +0,80'den −0,35'e).
  - GRU tohum 3 iki test kesitinde tek başına bozuluyor (796 ve 363 m).
- Faz 8 (rapor ve final sunumu) yapıldı. Kontrol sonuçları `docs/notlar/faz-8.md` dosyasında.
  - Rapor İngilizce, HTML'den PDF (karar 28): `docs/rapor/ELEC642_Final_Report_Ayberk_Yalcinsoy.pdf`, 17 sayfa. 23 Aralık'ta hocanın geri bildirimiyle Yöntem bölümüne üç kısa kod parçası eklendi. Sayılar elle yazılmıyor; 513 sayı koşu kayıtlarından dolduruluyor (`scripts/build_report.py`, kaynakları `docs/rapor/numbers.csv`).
  - Sunum: PowerPoint, İngilizce ve Türkçe, 11 slayt (`scripts/build_slides.py`, metin `docs/sunum/final/slides.yaml`). 21 Aralık'ta sınıf anlatımı için yeniden yazıldı; her dil için slayt slayt konuşma metni PDF'i var. 22 Aralık'ta yedek slaytlar ve "Ağın içi" slaydı çıkarıldı, veri slaydı eklendi; süre İngilizcede yaklaşık 8 dk 45 sn, Türkçede 8 dk 35 sn.
  - Türkçe soru-cevap: 26 soru, faz notlarından (`docs/sunum/final/ELEC642_Final_Soru_Cevap.pdf`).
  - Temiz kopyada veri bayt bayt aynı üretildi, Faz 5 koşuları aynı sayıları verdi, rapor ve sunum aynı sayılarla yeniden üretildi.
- Bütün fazlar bitti.
- OpenSky: Kullanılmadı (karar 23).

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
- **2 Aralık:** Plan onaylandı. Kararların tam listesi `PLAN.md` içinde "Alınan kararlar" başlığında. Öne çıkanlar: Hedef genel bir hava aracı ve yanal ivme sınırlı (2 g; hızlı dönüş testinde 3 g). Ağ sabit bir kazanca düzeltme öğrenir (K = K₀ + ΔK). Filtreler ilk iki ölçümden başlatılır. Ayar ve model seçimi yalnızca doğrulama setinde yapılır; test setleri Faz 5'te bir kez çalıştırılır. Gerçek yörünge kesin formülle hesaplanır.
- **2 Aralık:** Depo herkese açık. Sohbet dökümü (`docs/sohbet_gecmisi.md`) ve hocanın ödev metni (`docs/odev/`) depoya girmiyor; ikisi de yalnızca yerelde duruyor.
- **2 Aralık:** Kod, tek seferlik betikler yerine SOLID kurallarına uyan bir Python paketi olarak yazılıyor. Taban yöntemler (Kalman filtresi, IMM) kendi kodumuz; Faz 2'de FilterPy ile karşılaştırılarak doğrulanacak.
- **2 Aralık:** Çalışma Windows bilgisayarda yürüyor (Python 3.12, NVIDIA RTX 4050, 6 GB). Kod işletim sisteminden bağımsız; Ubuntu yalnızca isteğe bağlı ROS 2 demosu için gerekiyordu, o da 4 Aralık'ta çıkarıldı (karar 21).
- **2 Aralık:** Kullanıcı her fazın bitince denetlenmesini ve GitHub'a gönderilmesini (commit + push), bütün fazlar bitince de genel bir kontrol yapılmasını istedi.
- **3 Aralık:** Faz 1 bitti. Uygulamada verilen kararlar:
  - Yanal ivme sınırında yalnızca dönüş hızı yeniden seçiliyor, çünkü hız iz başına sabit.
  - Her izin kendi rastgele akışı var; bu yüzden RQ3'ün alt kümeleri eğitim setinin ilk 1.000 ve 3.000 izi.
  - Test-E, ön simülasyonun gürültüsünü birebir tekrar ediyor.
  - Üretilmiş setler dondurulmuş: içerik değişirse yeni sürüm adı gerekiyor.
- **3 Aralık:** Hocaya sorulacak sorular listeden çıkarıldı; takip edilmiyor. Plandaki "Açık sorular" bölümü ve Faz 8'deki yapay zekâ kuralı maddesi de kaldırıldı.
- **3 Aralık:** Faz 2 bitti. Uygulamada verilen kararlar:
  - Oturma süresi 20 s; T = 4 s'de 5 adım.
  - IMM'in dönüş modlarında dönüş hızı sabit (sola ve sağa ayrı mod). Mod geçişleri, modda ortalama kalış süresinden (saniye) hesaplanıyor; aynı ayar her ölçüm aralığında geçerli.
  - IMM ayarları doğrulamada koordinat aramasıyla seçildi. 3, 5 ve 7 modlu bankalar arandı; kazanç küçüldüğü için 7 modda durduk.
  - CV modunun gürültüsü ızgaranın alt ucunda (0,002 m/s²), ama orada sonuç değişmiyor. Seçim kuralı (en düşük doğrulama RMSE'si) korundu; gerçek veride (Faz 6) risk olarak not edildi.
  - Toparlanma eşiği bütün yöntemlerde ortak: 326,7 m. Bu, en iyi q'lu Kalman filtresinin Test-E'deki dönüş öncesi RMSE'sinin 1,5 katı.
  - Çalışma süresi yalnızca kaba bir gösterge; iki koşu arasında %35'e kadar değişti.
  - Üst sınır referansı (gerçek dönüş hızını bilen filtre) yapılmadı; isteğe bağlıydı. 4 Aralık'ta Faz 5'e eklendi (karar 20, aşağıda).
- **3 Aralık (Faz 3):** Ezberleme ölçülüyor. Ezberleme, bir ağın eğitim izlerinde görmediği izlerden ne kadar daha iyi olduğudur (tanım: `docs/olcutler.md`). Her eğitim kaydında raporlanır; seçim yine doğrulama RMSE'siyle yapılır.
- **3 Aralık (Faz 3):** Eğitim verisi 10.000 izden 30.000 ize çıkarıldı (proje sahibinin kararı; öneriden sapma, `PLAN.md`). 10.000 izlik ayar aramasında ağ büyüdükçe hem doğrulama hatası düştü hem de ezberleme arttı. Bu kararın ayrıntıları:
  - Yeni set (`train_30k`) eski setin tohumunu kullanıyor. İlk 10.000 izi eski setin aynısı; veri kontrolü bunu bayt bayt denetliyor.
  - GRU ve transformer 30.000 izle eğitilir. GRU araması aynı 8 ayarla yeniden yapılır; 10.000 izlik arama kayıt olarak kalır.
  - RQ3: 1.000, 3.000, 10.000 ve 30.000 iz (4 Aralık'ta 60.000 eklendi, karar 19).
  - Faz 3'ün öğrenme kontrolleri 10.000 izle yapıldı ve öyle kalıyor.
- **4 Aralık:** Faz 3 bitti. Uygulamada verilen kararlar:
  - Seçilen GRU: 128 gizli birim, 1 katman, öğrenme hızı 0,001. Üç tohumla eğitildi.
  - "Eğitim üç tohumda kararlı" ölçütü tohumlar eğitilmeden önce yazıldı: Her tohum doğrulamada en iyi q'lu Kalman filtresini geçmeli, hiçbiri ıraksamamalı, tohumlar arasındaki fark ortalama kazançtan küçük olmalı.
  - Öğrenme kontrolleri, kaydedildikleri ayarda (64 birimlik GRU, ilk 10.000 iz) kalıyor; aynı komut kaydı yeniden üretiyor.
- **4 Aralık:** Veri v2 kararı (proje sahibi). GRU, Test-E'nin geç dönüşünde geride kaldı, çünkü eğitim verisindeki bir zamanlama kuralını öğrenmişti: İlk dönüş izin 30. ile 60. saniyeleri arasında; ilk 60 saniyede dönmeyen iz hiç dönmüyor. Bu bir kısayol: ağ, görevin kendisi yerine verideki tesadüfi bir düzeni öğreniyor. Doğrulama seti aynı üreteçten geldiği için bunu göremiyor. Faz 4'ün ilk işi:
  - Veri, dönüşün ne zaman geleceğini ele vermeyecek şekilde yeniden tasarlanır. Tasarım önce kullanıcının onayına sunulur.
  - Rastgele setler yeni bir sürüm adıyla üretilir; v1 olduğu gibi kalır.
  - Klasik yöntemler yeniden ayarlanır, GRU yeniden eğitilir, transformer v2'de eğitilir.
- **4 Aralık:** Eğitim verisi 30.000 izde kalıyor; sonraki fazlarda gerekirse 50.000–60.000 izle de eğitilir (proje sahibinin kararı).
- **4 Aralık:** Veri v2'nin tasarımı onaylandı (karar 17, ayrıntılar `PLAN.md`, Faz 4):
  - Hafızasız zamanlama: Düz bölümler (ortalama 65 s) ve dönüşler (ortalama 35 s) üstel dağılımdan çekilir. Uçak ne kadar süredir düz uçarsa uçsun, sonraki 2 s'de dönmeye başlama olasılığı hep yaklaşık %3.
  - İz, uçuşun rastgele bir anında başlar; izlerin yaklaşık %35'i dönüşün ortasında başlar. Hiç dönmeyen iz türü kalkar. Geri kalan her şey v1 ile aynı; Test-E aynen kalır.
  - v2'nin ayarları `configs/datasets_v2.yaml` dosyasında, tohumlar 201–207. v1 (`configs/datasets.yaml`) olduğu gibi kalır.
  - Başarı ölçütü, eğitimden önce yazıldı: v2'de eğitilen her GRU tohumunda, dönüş zamanı taramasındaki en kötü dönüş RMSE'si en iyisinden en çok %5 fazla olmalı.
  - Gerçek uçuş verisi (ADS-B) eğitime katılmıyor; önerideki gibi Faz 6'da yalnızca test için (proje sahibinin kararı). Karar 19 bunu koşullu olarak değiştirdi (aşağıda).
- **4 Aralık:** Depo adı değişti (proje sahibinin kararı, karar 18): GitHub'da `transformer-kalman-gain`; README'nin başlığı "Transformer-Based Kalman Gain for Maneuvering Aircraft Tracking". GitHub'daki açıklama düzenlendi, konu etiketleri eklendi. Python paketi (`kalman_tracking`) ve bilgisayardaki klasör eski adlarıyla kaldı. Dosyalardaki değişiklik Faz 4 sonunda push edilir.
- **4 Aralık:** Veriyi büyütme kararı (proje sahibi, karar 19; ayrıntılar `PLAN.md`, Faz 5 ve Faz 6). Model önemli; veri modeli iyileştiriyorsa büyütülür:
  - Faz 5: RQ3'e 60.000 iz eklenir (v2, `train_60k`; ilk 30.000 izi `train_30k`'nın aynısı). GRU ve transformer aynı veriyle, üçer tohumla eğitilir. Bir yöntemin 60.000 izlik modelleri doğrulamada daha iyiyse ana tablolarda onlar kullanılır.
  - Faz 6: Öğrenilen filtreler gerçek rotalarda belirgin kötüleşirse gerçek rotalarla ince ayar yapılır (eğitilmiş modeli az sayıda yeni veriyle biraz daha eğitmek). Eğitim, doğrulama ve test uçuşları farklı günlerden gelir. Klasik yöntemler de aynı gerçek veride yeniden ayarlanır. Yalnızca sentetik veriyle eğitilenler de tabloda kalır. "Belirgin"in eşiği gerçek veriye bakmadan önce yazılır.
  - İki adımda da karar doğrulama verisinde verilir; test setleri bir kez koşulur.
- **4 Aralık:** Üst sınır referansı Faz 5'e eklendi (proje sahibinin kararı, karar 20; ayrıntılar `PLAN.md`, Faz 5). Dönüşlerin ne zaman başlayıp bittiğini ve dönüş hızını bilen bir Kalman filtresi. Gerçekte kullanılamaz; bu ölçümlerle ulaşılabilecek en düşük hatayı gösterir. Sebep: Hata sıfıra inemez (radar gürültüsü ve önceden bilinmeyen dönüşler); öğrenilen filtrelerin bu sınıra ne kadar yaklaştığı görülsün. Tablolarda yarışan yöntemlerden ayrı satırda; her yöntem için en iyi q'lu Kalman filtresiyle bu sınır arasındaki farkın kapanan payı da verilir.
- **4 Aralık:** İsteğe bağlı iki ek, 1D CNN ile kazanç ve ROS 2 + RViz demosu, plandan çıkarıldı (proje sahibinin kararı, karar 21). Sebep: süre; proje gereksiz yere uzamasın. Faz 7 yalnızca menzil + açı ölçümü.
- **9 Aralık:** 60.000 izde kalındı (proje sahibinin kararı, karar 22). Karar 19'un doğrulama koşusunda 60.000 iz iki yöntemde de 30.000'den belirgin iyi çıktı: GRU %1,21, transformer %1,56. Kural gereği daha büyük set eğitilmeden önce soruldu. Proje sahibi süre yüzünden daha büyük set eğitilmemesine karar verdi. Raporda sınırlama: Veri arttıkça hata hâlâ düşüyor.
- **9 Aralık:** Faz 5 bitti. Uygulamada verilen kararlar ve bulunanlar:
  - Test setleri, analiz planı yazılıp commit'lendikten sonra koşuldu. Sonuçlar görüldükten sonra yalnızca bir şekil düzeltildi: GRU Test-D'de ıraksadığı için T'ye göre RMSE şekli okunmuyordu; şekle yakın plan satırı eklendi.
  - Koşular üç kez üretildi; sayılar birebir aynı. Depodaki kayıtlar temiz commit'ten.
  - K₀'sız modellerin eğitim kaydındaki ezberleme değeri (237–239 m) anlamsız, çünkü eğitimden önceki filtre ölçümleri kullanmıyor (K = 0). Tablolara girmiyor.
  - Test kapsamı ve bozma denemesi bu fazda tekrarlanmadı (pytest-cov kurulu değil); genel son kontrolde yapılabilir.
- **9 Aralık (Faz 6):** Gerçek veri yalnızca `traffic` örnek uçuşlarından; adsb.lol indirilmedi (proje sahibinin kararı, karar 23). Günler, gerçek veride hiçbir filtre koşulmadan bölündü: test 2021-10-07 (olağan Paris trafiği) ve aynı günün yavaş kesitleri, doğrulama SAVAN'ın 9 günü, ince ayar eğitimi kalan günler.
- **9 Aralık:** Faz 6 bitti. Uygulamada verilen kararlar ve bulunanlar:
  - Eşik gerçek veriden önce yazıldı (`fca699f`) ve gerçek doğrulamada aşıldı. Proje sahibi, eğitim kesitleri az olsa da (54) ince ayarı seçti; indirme yapılmadı.
  - İnce ayar: Her tohum kendi 60.000 izlik modelinden, öğrenme hızı 1e-4, en çok 30 epok; başlangıç modeli de aday. Eğitim kodu `start_from` seçeneğini aldı.
  - Yeniden ayar: Faz 4'ün ızgaraları; IMM'in dönüş hızı ızgarasına 0,5 °/s eklendi. Seçilen IMM'in dört ayarı ızgara ucunda; kural gereği genişletilmedi.
  - Üst sınır gerçek koşulara girmedi: Gerçek dönüşlerin hızı sabit değil, bu yüzden sınır değil.
  - Yumuşatma Savitzky–Golay, 15 s, 3. derece (2. derece dönüşte hızı %1,5 düşük buluyordu). Ham noktalardan biri rotadan 100 m'den fazla sapan kesit atılıyor.
  - İnce ayarın ezberleme değeri anlamsız, çünkü eğitim ve doğrulama kesitleri farklı uçuş türlerinden. Tablolara girmiyor.
  - Simülatör değiştirilmedi (yeni veri sürümü ve bütün eğitimlerin yeniden yapılması demek). Farklar raporda sınırlama ve kısayol bulgusu olarak yazılır.
- **9 Aralık:** Faz 7'nin tasarımı onaylandı. Ayrıntılar `PLAN.md`, Faz 7 ve kararlar 24–26:
  - Karar 24: Faz 7'de GRU ve transformer 60.000 izle, üçer tohumla eğitilir; 2. aşamanın tablosu 1. aşamanın ana tablosuyla birebir karşılaştırılsın.
  - Karar 25: Faz 7'den sonra Faz 6'ya ek: adsb.lol'dan ek eğitim günleri ve yeni bir gerçek test günü. İndirilecek dosyalar ve boyutları önce proje sahibinin onayına sunulur.
  - Karar 26: İlk eğitimlerde GRU'nun üç tohumu ıraksadı; patlayan parçalar radarın 0,4–2,4 km yakınından geçiyordu. Ölçüm öznitelikleri metreye çevrildi, ΔK radara yakında azaltıldı (r₀ = 5 km). Altı eğitim baştan başladı.
- **11 Aralık:** Faz 7 bitti. Uygulamada verilen kararlar ve bulunanlar:
  - Koşular analiz planının sırasıyla, her biri temiz commit'ten: doğrulama, ana koşu (`--final`, bir kez), radara yakınlık.
  - IMM'in üç ayarı yine ızgara ucunda; kural gereği genişletilmedi.
  - 1. aşamayla yan yana tablo betimleyici; aşamalar arasında bootstrap kuralı uygulanmadı. GRU'nun 1. aşama Test-D değeri ıraksadığı için oranı yok.
- **11 Aralık:** Faz 6 ekinin tasarımı onaylandı (karar 27). adsb.lol'dan dört gün (A seçeneği, 14,3 GB); yeni doğrulama günü SAVAN yerine olağan trafikten. Proje sahibi indirmeyi ve ayıklamadan sonra büyük parçaların silinmesini onayladı.
- **12 Aralık:** Faz 6 eki bitti. Uygulamada verilen kararlar ve bulunanlar:
  - adsb.lol düz uçuşta en çok ~20 s'de bir nokta saklıyor; 35 s'lik boşluk sınırı değişmedi.
  - Ham noktalar tek dosya yerine gün başına bir dosyada (`data/real/raw/adsblol/paris_<gün>.npz`).
  - IMM'in iki ayarı ızgara ucunda (en düşük dönüş hızı 0,5 °/s, düz uçuşta kalış 160 s); kural gereği genişletilmedi.
  - Şekillerde tohum grupları da gizlenebiliyor; şekiller yalnızca ekte uyarlanan dört yöntemi gösteriyor.
  - Test koşusunun commit mesajında (`790b8fc`) IMM'in genel RMSE'si 153,1 m yazıyor; doğrusu 153,3 m. Koşu kayıtları o commit'e işaret ettiği için geçmiş yeniden yazılmadı.
- **12 Aralık:** Faz 8'in biçimi onaylandı (karar 28): rapor İngilizce, HTML'den PDF, yaklaşık 12 sayfa ve ek; sunum PowerPoint, İngilizce ve Türkçe, 10 dakikalık anlatım için; soru-cevap Türkçe. PowerPoint için python-pptx kuruldu (proje sahibinin onayıyla).
- **12 Aralık:** Faz 8 bitti. Uygulamada verilen kararlar ve bulunanlar:
  - Rapordaki, sunumlardaki ve soru-cevaptaki sonuç sayıları elle yazılmıyor; betik koşu kayıtlarından dolduruyor ve her sayıyı kaynağıyla bir CSV'ye yazıyor. Bağımsız bir ajan rapordaki iddiaları faz notlarıyla karşılaştırdı; 28 bulgunun hepsi düzeltildi.
  - Genel son kontrolde `run_phase5.py --final`'ın son adımı (hata analizi) durdu: Faz 6, gerçek test setlerini kilitli setler listesine eklemişti ve hata analizi bunu puanlama ayarı değişikliği sayıyordu. Düzeltildi (`8a7dd98`); Faz 5'in kayıtları etkilenmedi.
  - Proje sahibinin onayıyla ortam temiz kopyada README'deki komutlarla sıfırdan kuruldu (4,7 dakika); testler, veri, taban tablosu, Faz 5'in koşuları ve belgeler aynı sonuçları verdi.
- **21 Aralık:** Sunumlar sınıfta anlatım için yeniden yazıldı (proje sahibinin isteği). Ayrıntılar `docs/notlar/faz-8.md`, "Sınıf sunumu için revizyon":
  - Slaytlarda süreç dili yok: test setlerinin harfleri (Test-A…E), veri sürümleri (v1, v2), aşama ve faz adları, analiz planları yerine ne olduklarını anlatan sözler. Öneriyle farklar yalnızca bir yedek slaytta (22 Aralık'ta o da çıkarıldı).
  - Her sunum için konuşma metni PDF'i: her sayfada slaytın resmi ve söylenecekler; kapakta slayt başına tahmini süre (İngilizce dakikada 130, Türkçe 110 kelime).
  - PDF'ler Chrome ile basıldı: Edge'in kurulmayı bekleyen bir güncellemesi başsız yazdırmayı bozuyordu. Betikler artık listedeki bir tarayıcı başarısız olursa sıradakini deniyor.
- **22 Aralık:** Sunum kısaltıldı ve veri slaydı eklendi (proje sahibinin isteği). Ayrıntılar `docs/notlar/faz-8.md`, "Kısaltma ve veri slaydı":
  - Ara slayt ve beş yedek slayt çıkarıldı; sunum 18 slayttan 12'ye indi. Öneriyle farklar artık yalnızca raporda.
  - Aynı gün proje sahibinin isteğiyle "Ağın içi" slaydı (kazanç ve dikkat) da çıkarıldı; sunum 11 slayt. Kazanç analizi raporda duruyor.
  - 4. slayt veri: simüle eğitim izlerinin ve gerçek ADS-B uçuşlarının örnekleri aynı ölçekte (`scripts/plot_data_figure.py`), yanında üretecin kuralları ve gerçek verinin kaynakları. Eski "Deney" kartlarındaki rakipler, doğrulama ve tohumlar başarım slaydına taşındı.
- **23 Aralık:** Hoca rapora projenin kodundan da eklenmesini istedi; proje sahibi az ve önemli kısımlardan eklenmesini istedi. Ayrıntılar `docs/notlar/faz-8.md`, "Rapora kod parçaları":
  - Yöntem bölümüne üç kod listesi: filtre döngüsü (`LearnedGainFilter.forward`), transformer ağı (`TransformerGainNetwork`, kurulum ve her adım) ve bir eğitim turu (`_train_epoch`).
  - Kod elle kopyalanmıyor: `{{code DOSYA "ilk satır" "son satır"}}` yer tutucusu satırları rapor üretilirken kaynak dosyadan olduğu gibi alıyor; satır bulunamazsa üretim duruyor.
  - Rapor 16 sayfadan 17'ye çıktı; boşluk kalmasın diye Şekil 2, 3 ve 4 ile bir paragrafın yeri değişti. Sayılar değişmedi (513).
  - Aynı gün proje sahibinin isteğiyle kaynakça eklerin (A–E) arkasına, son sayfaya taşındı.

## Ön simülasyon

Özgün betik `scripts/preliminary/on_simulasyon.py` dosyasıdır; önerideki Tablo 1'i üretir ve olduğu gibi saklanır. Aynı deney paketle de koşar: `scripts/run_preliminary.py` (ayarlar `configs/preliminary.yaml` içinde).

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

Düşük q'da tepe hata dönüşün sonunda 1.777 m. Toparlanma 78 s sürüyor; toparlanma, adım RMSE'sinin düz uçuş RMSE'sinin 1,5 katının altına indiği ilk an olarak tanımlı. Yeni bir taban yöntem yazınca önce bu sayıları yeniden üreterek doğrula. Paket bu sayıları `tests/test_preliminary_regression.py` testiyle her koşuda yeniden üretir.

Özgün betik gerçek rotayı küçük adımlı sayısal hesapla, paket ise kesin formülle üretir. İki rota arasındaki fark en çok 1,1 m'dir ve Tablo 1'i değiştirmez.

## Yöntem (öneriden)

Bu bölüm ile sonraki iki bölüm önerinin özetidir. Ayrıntılar ve onaylanmış değişiklikler `PLAN.md` içindedir.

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

**İsteğe bağlı ekler (4 Aralık'ta çıkarıldı, karar 21; OpenSky kontrolü Faz 6'da kalıyor):**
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

## Plan

Önerideki 8 haftalık planın yerini `PLAN.md` aldı. Fazlar:

0. Hazırlık (yapıldı)
1. Sentetik veri seti (yapıldı)
2. Klasik yöntemler ve değerlendirme altyapısı (yapıldı)
3. Öğrenilen kazanç çerçevesi ve GRU'lu KalmanNet (yapıldı)
4. Transformer tabanlı kazanç, önce veri v2 (yapıldı)
5. Ana deneyler (yapıldı)
6. Gerçek uçuş verisiyle test (ADS-B) (yapıldı)
7. Menzil + açı ölçümü (yapıldı)
8. Rapor ve final sunumu (yapıldı)

**Risk:** Öğrenilen filtreler IMM'i geçemeyebilir. Gerçek otomotiv radar verisinde IMM, KalmanNet'ten daha iyi çıktı [10]. Proje adil bir karşılaştırma olarak kurgulandı; her sonuç, farkın nereden geldiği analiziyle raporlanacak.

## Kod yapısı

Tasarım kuralları `PLAN.md` içinde "Kod mimarisi (SOLID)" başlığındadır.

```
configs/                 deney ayarları (YAML); sayılar koda gömülmez, buradan gelir
src/kalman_tracking/     projenin Python paketi
  models/                hareket ve ölçüm modelleri (MotionModel, MeasurementModel)
  simulation/            yörünge üreteçleri (TrajectoryGenerator: sabit senaryo, rastgele manevralar;
                         v2 için hafızasız manevralar), radar, bağımsız kontrol hesabı
  datasets/              sentetik setler: üretim, evre etiketleri, tablolar, npz dosyaları, manifest, kontroller,
                         dönüş zamanlaması (timing.py, v2)
  filters/               tahminciler (StateEstimator; kovaryans da verenler GaussianEstimator):
                         Kalman filtresi, IMM, mod geçiş zinciri, iki nokta başlatma, Tracker,
                         üst sınır (bilinen manevralar, scheduled.py), menzile göre sabit kazanç
                         (range_scaled.py, Faz 7)
  evaluation/            ölçütler, evre maskeleri, bootstrap, hizalanmış eğriler, çalışma süresi, NEES
  experiments/           ayar dosyasından nesne kurma (kayıt listeleri); veri akışı, değerlendirme
                         (evaluate, pipeline, reporting), koşu kaydı (runs), ayar araması (tuning),
                         dönüş zamanı taraması (turn_sweep), kazanç ve dikkat analizi (gain_analysis),
                         şekillerin seçimi (views), RQ3 raporu (data_need), hata analizi (error_analysis)
  visualization/         şekiller: veri kartı, değerlendirme, eğitim, kazanç ve dikkat (gains.py);
                         ortak stil (style.py)
  learned/               öğrenilen kazançlı filtre (K = K₀ + ΔK), öznitelikler, yerel çerçeve, ağlar
                         (GainNetwork; GRU, transformer), dikkat kaydedici (attention.py), eğitim
                         döngüsü, kayıtlı modeller (checkpoints); menzil + açı filtresi (range_bearing.py)
  realdata/              gerçek ADS-B işlem hattı (Faz 6): ham noktalar (raw, ayrı ortamda da açılır),
                         temizleme, WGS 84'ten yerel metreye, yumuşatma, kesitler ve dönüşler, setler
  report/                rapor ve sunum (Faz 8): yer tutucuların koşu kayıtlarından doldurulması
                         (values, template), Edge ya da Chrome ile PDF (pdf), PowerPoint slaytları (slides),
                         konuşma metni (narration)
scripts/                 ince komut satırı betikleri
  preliminary/           önerinin özgün betikleri; olduğu gibi saklanır
tests/                   birim ve regresyon testleri (pytest)
data/ checkpoints/       üretilen veri ve eğitilmiş modeller (git'e girmez)
results/                 data/: veri kontrolleri; runs/<tarih>_<ad>/: her deney koşusu; LOG.md: koşu listesi
```

Yeni bir filtre ya da model eklerken: sınıfı ilgili arayüzden türet, `experiments/factory.py` içindeki kayıt listesine ekle, testini yaz. Değerlendirme kodu değişmez. Her yöntem bir `Tracker` içinde koşar; böylece hepsi ilk iki ölçümden aynı şekilde başlar.

Komutlar (kurulum README'de):
- Testler: `.venv\Scripts\python -m pytest`
- Ön simülasyon: `.venv\Scripts\python scripts/run_preliminary.py`
- Veri üretimi: `.venv\Scripts\python scripts/generate_data.py` (ayarlar `configs/datasets.yaml`, v1). v2 için `--config configs/datasets_v2.yaml`.
- Veri kontrolü: `.venv\Scripts\python scripts/check_data.py` (sonuçlar ve şekiller `results/data/` altına). v2 için `--config configs/datasets_v2.yaml`; sonuçlar `results/data/v2/` altına.
- Ayar araması: `.venv\Scripts\python scripts/tune_baselines.py` (ayarlar `configs/tuning.yaml`; yalnızca doğrulama seti). v2 için `--config configs/tuning_v2.yaml`.
- Faz 4'ten itibaren deneyler v2 verisiyle yapılır; v2'nin ayar dosyaları `_v2` ekini taşır. v1 ayar dosyaları Faz 1–3 kayıtları için olduğu gibi durur.
- Değerlendirme: `.venv\Scripts\python scripts/evaluate.py --config configs/baselines.yaml` (ölçüm ayarları `configs/evaluation.yaml`). Test-A, B, C ve D yalnızca Faz 5'te, `--final` bayrağıyla.
- Öğrenme kontrolleri: `.venv\Scripts\python scripts/check_learning.py` (ayarlar `configs/learning_checks.yaml`)
- Ağ ayar araması: `.venv\Scripts\python scripts/search.py --config configs/search_gru.yaml` (en çok 8 ayar, birer tohum; yalnızca doğrulama seti)
- Eğitim: `.venv\Scripts\python scripts/train.py --config configs/train_gru.yaml --seed 1` (model `checkpoints/` altına; işlemcide, 3 iş parçacığıyla)
- GRU karşılaştırması: `.venv\Scripts\python scripts/evaluate.py --config configs/compare_gru.yaml` (model yolları eğitimin tarihini taşır). v2 için `configs/compare_gru_v2.yaml`.
- Dönüş zamanı taraması: `.venv\Scripts\python scripts/sweep_turn_start.py --config configs/sweep_gru_v2.yaml` (Test-E'nin dönüşü 40–140 s'ye kaydırılır; %5 ölçütü ayar dosyasında)
- Transformer: öğrenme kontrolleri `scripts/check_learning.py --config configs/learning_checks_transformer.yaml`; arama `scripts/search.py --config configs/search_transformer_v2.yaml` (aynı anda işlemcide 3, GPU'da 4 eğitim); eğitim `configs/train_transformer_v2.yaml` (GPU'da); karşılaştırma `configs/compare_transformer_v2.yaml` (en çok 8 yöntem: bir şekil 8 renk taşır); dönüş zamanı taraması `configs/sweep_transformer_v2.yaml` (ölçütsüz)
- Kazanç ve dikkat analizi: `.venv\Scripts\python scripts/analyze_gain.py --config configs/gain_analysis_v2.yaml` (Test-E'de kazancın zaman içindeki değişimi ve transformer'ın dikkat ağırlıkları; `sweep` bölümü varsa dönüş kaydırılarak da). Faz 3'ün GRU'su için `configs/gain_analysis_gru_v1.yaml`.
- Faz 5 eğitimleri: RQ3 için `configs/train_{gru,transformer}_v2_{1k,3k,10k,60k}.yaml`, ablasyon (K₀'sız, K = ΔK) için `configs/train_transformer_v2_direct.yaml`. Bunlar `base:` ile ana ayar dosyasını alır ve yalnızca birkaç satırı değiştirir; koşu kaydı birleşmiş ayarı yazar.
- Faz 5 koşuları: `.venv\Scripts\python scripts/run_phase5.py --final` (altı koşu: boyut seçimi, ana koşu, RQ3, ablasyon, 60.000 izlik modellerle dönüş zamanı taraması, hata analizi; 10–12 dakika). Tek tek: `scripts/evaluate.py --config configs/{select_size,final,rq3,ablation}_v2.yaml --final`, `scripts/sweep_turn_start.py --config configs/sweep_v2_60k.yaml`, `scripts/analyze_errors.py --config configs/error_analysis_v2.yaml --final`.
- Gerçek veri (Faz 6): `traffic` ayrı ortamda (`.venv-real`, `requirements-real.txt`). Ham noktalar: `.venv-real\Scripts\python scripts/export_traffic_samples.py`; setler: `.venv\Scripts\python scripts/build_real_data.py` (ayarlar `configs/realdata.yaml`; `--survey` gün başına sayım). Gerçek doğrulama: `scripts/evaluate.py --config configs/real_validation_v2.yaml`; ince ayar: `scripts/train.py --config configs/finetune_{gru,transformer}_v2_real.yaml --seed N`; yeniden ayar: `scripts/tune_baselines.py --config configs/tuning_real.yaml`; gerçek test: `scripts/evaluate.py --config configs/real_test_v2.yaml --final`; hız değişimi analizi: `scripts/analyze_speed_change.py --config configs/speed_change_real.yaml --final`.
- Faz 6 eki (adsb.lol): ayıklama `.venv\Scripts\python -I scripts/extract_adsblol.py` (parçalar `data/real/raw/adsblol/<gün>/` altında); setler `scripts/build_real_data.py --config configs/realdata_adsblol.yaml`; yeniden ayar `scripts/tune_baselines.py --config configs/tuning_adsb.yaml`; ince ayar `configs/finetune_{gru,transformer}_v2_adsb.yaml`; doğrulama `scripts/evaluate.py --config configs/adsb_validation_v2.yaml`; test `scripts/evaluate.py --config configs/adsb_test_v2.yaml --final`; hız değişimi `scripts/analyze_speed_change.py --config configs/speed_change_adsb.yaml --final`.
- Menzil + açı (Faz 7): veri `scripts/generate_data.py --config configs/datasets_v2_rb.yaml`; ayar `scripts/tune_baselines.py --config configs/tuning_v2_rb.yaml`; üst sınır `scripts/evaluate.py --config configs/upper_bound_v2_rb.yaml`; eğitim `configs/train_{gru,transformer}_v2_rb.yaml`; doğrulama `configs/validation_v2_rb.yaml`; ana koşu `scripts/evaluate.py --config configs/final_v2_rb.yaml --final`; radara yakınlık `scripts/analyze_speed_change.py --config configs/closest_approach_v2_rb.yaml --final`.
- Rapor ve sunum (Faz 8): `.venv\Scripts\python scripts/build_report.py` (rapor ve Türkçe soru-cevap; ayarlar `configs/report.yaml`, `--document report` ya da `qa` ile tek belge) ve `.venv\Scripts\python scripts/build_slides.py` (iki sunum ve iki konuşma metni; slayt resimleri için PowerPoint gerekir, yoksa `--no-images`). Veri slaydının şekli `.venv\Scripts\python scripts/plot_data_figure.py` ile (setler `data/` altında olmalı). Kaynak HTML ve YAML'daki `{{...}}` yer tutucuları koşu kayıtlarından dolar; sayı elle yazılmaz. Doldurulmuş HTML'ler `build/` altına gider, depoya girmez.
- Eğitimler ya da koşular sürerken `main` dalına commit atma ve izlenen dosyaları değiştirme: her kayıt, başladığı andaki commit'i ve değişiklik olup olmadığını yazar.

## Kullanıcıya sorulacaklar

- OpenSky: Kullanıcının hesabı var (3 Aralık). Faz 6'da ve ekinde kullanılmadı (karar 23 ve 27). Kullanılırsa hesaba girişi kullanıcı kendisi yapar. Giriş bilgileri hiçbir dosyaya, nota ya da komuta yazılmaz.

Hocaya sorulacak sorular (sunum geri bildirimi, teslim tarihi, rapor biçimi, sunum süresi, kod teslimi, yapay zekâ kuralı) 3 Aralık'ta listeden çıkarıldı; bunları sorma.

Cevaplananlar: Hesaplama imkânı var (NVIDIA RTX 4050, 6 GB). Taban yöntemler kendi kodumuzla yazılıyor. ROS 2 demosu ve 1D CNN 4 Aralık'ta çıkarıldı (karar 21).

## Klasördeki dosyalar

- `PLAN.md`: Proje planı (fazlar, kararlar, kod mimarisi).
- `docs/oneri/ELEC642_Project_Proposal_Ayberk_Yalcinsoy.pdf`: Sisteme yüklenen öneri. `docs/oneri/kaynak/` altında HTML kaynağı, Şekil 1 ve PDF üretim betiği var.
- `docs/odev/ProjectProposal-ELEC642.pdf`: Hocanın gönderdiği ödev metni (yalnızca yerelde).
- `docs/sohbet_gecmisi.md`: claude.ai sohbetinin tam dökümü (yalnızca yerelde).
- `docs/proje_ozeti.md`, `docs/proje_amaci.md`, `docs/kavramlar.md`: Proje özeti, amaç ve kavram tanımları.
- `docs/notlar/`: Faz kapanış notları (`faz-0.md`, `faz-1.md`, ...).
- `docs/veri_karti.md`: Sentetik veri setinin kartı (v1 ve v2): nasıl üretildiği, dağılımları, kontrol sonuçları, sınırlamaları ve SHA-256 özetleri.
- `docs/olcutler.md`: Ölçüt tanımları (oturma süresi, evre RMSE'si, Test-E pencereleri, tepe hata, toparlanma, bootstrap, çalışma süresi, NEES). Ayarları `configs/evaluation.yaml` içinde.
- `results/data/`: Veri kontrollerinin sonuçları (`checks.json`, `summary.json`) ve veri kartının şekilleri; v2'ninkiler `results/data/v2/` altında.
- `results/runs/`: Her deney koşusunun klasörü (ayarlar, git commit'i, veri özetleri, `metrics.json`, CSV tabloları, şekiller, `summary.md`). `results/LOG.md`: her koşu için bir satır.
- `docs/rapor/`: Final raporunun kaynağı (`report.html`, `report.css`), PDF'i ve doldurulan sayıların listesi (`numbers.csv`).
- `docs/sunum/`: Öneri sunumunun dosyaları (Türkçe sunum PDF'i, konuşma metni ve soru-cevaplar, slaytsız anlatım metni).
- `docs/sunum/final/`: Final sunumu: slayt metni (`slides.yaml`), İngilizce ve Türkçe PowerPoint dosyaları, slayt slayt konuşma metinleri (`ELEC642_Final_Speaker_Script_EN.pdf`, `ELEC642_Final_Konusma_Metni_TR.pdf`), Türkçe soru-cevap (`soru_cevap.html` ve PDF'i), Türkçe sorun şekli (`figures/fig_tr.png`), veri slaydının şekli (`figures/data_en.png`, `figures/data_tr.png`; `scripts/plot_data_figure.py`).
- `scripts/preliminary/on_simulasyon.py`: Tablo 1'i yeniden üreten özgün betik.
- `scripts/preliminary/figure1/`: Öneri PDF'indeki Şekil 1'in betikleri. O klasörün içinde çalıştırılır: önce `holding_sim2.py imm_c`, sonra `fig.py en fig_en.png 2.85 2.76 300 8.5 "#FFFFFF" Carlito`.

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
