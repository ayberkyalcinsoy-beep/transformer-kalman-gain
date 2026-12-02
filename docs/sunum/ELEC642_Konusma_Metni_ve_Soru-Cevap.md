# ELEC 642 Proje Önerisi: Konuşma Metni ve Soru-Cevap

*9 Kasım 2026 · Ayberk Yalçınsoy*

## Sunum akışı

Sunum 7 slayt ve yaklaşık 5 dakika sürüyor; konuşma metni sakin bir tempoyla bu süreye göre yazıldı.

1. **Kapak** — 0:20 (toplam 0:20)
2. **Problem:** sabit ayarlı filtre dönüşte zorlanıyor — 1:05 (1:25)
3. **Projenin amacı** ve üç araştırma sorusu — 0:30 (1:55)
4. **Yöntem:** transformer ile kazanç öğrenme — 1:00 (2:55)
5. **Veri seti:** simüle uçak izleri — 0:55 (3:50)
6. **Değerlendirme ve plan** — 0:55 (4:45)
7. **Kapanış ve kaynaklar** — 0:15 (5:00)

Ödevin istediği dört bölüm 1 (başlık), 3 (amaç), 4 (yöntem) ve 5 (veri seti) numaralı slaytlarda. Süre aşılırsa 4. slayttaki 1D CNN cümlesini ve 6. slayttaki demo cümlesini atla.

## Konuşma metni

Metin sakin bir tempoyla yaklaşık 5 dakika sürecek uzunlukta; aynı metin slaytların konuşmacı notlarında da var.

**1 · Kapak (0:20)**

Günaydın. Ben Ayberk Yalçınsoy. Önerim, listedeki üçüncü konuyla, yani CNN ya da transformer ile hedef takibiyle ilgili. Cevabını aradığım soru şu: Bir transformer, manevra yapan bir uçağı takip eden Kalman filtresinin en kritik parçasını, yani kazancını öğrenebilir mi?

**2 · Problem (1:05)**

Problemle başlayayım. Bu simülasyonda bir yolcu uçağı saniyede 110 metre hızla gidiyor; saniyede 3 derecelik standart bir dönüşle 180 derece dönüyor ve geri uçuyor. Radar, uçağın konumunu iki saniyede bir ölçüyor ve her eksende yaklaşık 250 metre hata var. Gri noktalar bu ölçümler.

Sabit hız modeli kullanan bir Kalman filtresinin kritik bir ayarı var: süreç gürültüsü q, yani filtrenin beklenmedik harekete ne kadar izin verdiği. Düşük q ile, yani turuncu çizgide, iz düz uçuşta çok pürüzsüz. Ama dönüşün sonunda hata 1,8 kilometreye ulaşıyor ve dönüş bittikten sonra toparlanması bir dakikadan uzun sürüyor. Yüksek q ile, yani mavi çizgide, filtre dönüşü takip ediyor ama düz uçuşta gürültüyü daha çok geçiriyor.

Tablo bunu 300 Monte Carlo denemesiyle gösteriyor: Tek bir sabit ayar iki evrede birden iyi değil. İki modlu bir IMM filtresi iki tarafın en iyisine yaklaşıyor, ama modellerini elle tasarlamak gerekiyor.

**3 · Projenin amacı (0:30)**

Bu yüzden projemin amacı şu: Düz uçuştaki doğruluğu kaybetmeden manevralar sırasındaki takip hatasını azaltmak. Bunun için üç soruya cevap arayacağım. Birincisi: Transformer ile öğrenilen kazanç, IMM’i ve GRU kullanan orijinal KalmanNet’i geçebilir mi? İkincisi: Eğitimde hiç görmediği dönüş hızlarında ve gürültü seviyelerinde de çalışıyor mu? Üçüncüsü: Bunun için ne kadar eğitim verisi gerekiyor?

**4 · Yöntem (1:00)**

Yöntemin temeli KalmanNet. Bu yöntem Kalman filtresinin yapısını koruyor: Tahmin adımı hâlâ basit sabit hız modelini kullanıyor, öğrenilen tek şey kazanç. Orijinal KalmanNet kazancı bir GRU ile, yani yinelemeli bir ağla hesaplıyor.

Ben GRU’nun yerine küçük bir transformer koyacağım. Transformer, son birkaç adımın inovasyonlarına, yani ölçüm ile tahmin arasındaki farklara bakarak kazancı üretecek. Uçak dönmeye başladığında inovasyonlar büyüyor ve ağ bu durumda radara daha çok güvenmeyi öğrenebiliyor. Bu fikir 2025’te KalmanFormer adıyla önerildi, ama o çalışmada manevra yapan hedefler incelenmedi.

Ağı simüle izlerde uçtan uca eğiteceğim; kayıp, gerçek konuma göre ortalama karesel hata. Karşılaştırma için düşük ve yüksek q’lu Kalman filtresini, bir IMM’i ve GRU’lu orijinal KalmanNet’i kullanacağım. Zaman kalırsa kazancı 1D CNN ile öğrenmeyi de deneyeceğim.

**5 · Veri seti (0:55)**

Veri setini simülasyonla üreteceğim. Böylece gerçek konumu kesin olarak bileceğim ve istediğim kadar örnek üretebileceğim. Her iz, düz bölümlerin ve koordineli dönüşlerin rastgele bir dizisi. Hızlar saniyede 100 ile 250 metre arasında, dönüş hızları ise saniyede 1 ile 5 derece arasında olacak.

Radar iki saniyede bir ölçüm yapacak: İlk aşamada doğrudan konumu, ikinci aşamada ise gerçekçi ve doğrusal olmayan durum olan menzil ve açıyı ölçecek. On bin eğitim, bin doğrulama ve bin test izi üreteceğim. Test setinde, ağın eğitimde hiç görmediği, saniyede 8 dereceye kadar daha hızlı dönüşler de olacak. İsteğe bağlı olarak OpenSky Network’ten gerçek uçuş rotalarını da gerçek konum olarak kullanabilirim.

**6 · Değerlendirme ve plan (0:55)**

Konum hatasını dönüşten önce, dönüş sırasında ve dönüşten sonra ayrı ayrı ölçeceğim. Buna ek olarak tepe hatayı, toparlanma süresini ve adım başına çalışma süresini raporlayacağım. Hepsi en az 100 Monte Carlo denemesiyle olacak ve bütün yöntemler aynı doğrulama setinde ayarlanacak.

Plan sekiz hafta: Önce teori ve simülatör, sonra karşılaştırma yöntemleri, ardından transformer’lı filtre, KalmanNet ve deneyler, en sonda rapor. Zaman kalırsa ROS 2 ve RViz ile canlı bir demo da ekleyeceğim.

Ana risk, öğrenilen kazancın IMM’i geçememesi; 2024’te gerçek otomotiv radar verisiyle yapılan bir çalışmada IMM, KalmanNet’ten daha iyi çıktı. Bu yüzden projeyi adil bir karşılaştırma olarak kurguluyorum: Sonuç ne olursa olsun bilgi verici olacak.

**7 · Kapanış (0:15)**

Bunlar ana kaynaklarım. Dinlediğiniz için teşekkür ederim; sorularınızı ve geri bildirimlerinizi bekliyorum.

## Olası sorular ve cevaplar

En olası sorular yöntemin gerekçesi, verinin gerçekçiliği ve karşılaştırmanın adilliği üzerine; her cevap 20–30 saniyelik.

**Neden doğrudan IMM kullanmıyorsun, öğrenilen kazanç ne katıyor?**

IMM; hareket modelleri, geçiş olasılıkları ve gürültü seviyeleri doğru seçilirse çok iyi çalışır, ama bunların hepsi elle ayarlanır. Transformer’lı filtre de KalmanNet de kazancı doğrudan veriden öğrenir ve gürültü kovaryanslarını bilmeye ihtiyaç duymaz. Bu avantajın manevra yapan uçaklarda gerçekten olup olmadığını test etmek projenin kendisi.

**Veri simülasyon; ağ sadece simülatörünü öğrenmiş olmaz mı?**

Bu gerçek bir risk ve iki şekilde azaltıyorum: Test setinde eğitimde görülmeyen dönüş hızları ve gürültü seviyeleri var; isteğe bağlı olarak da OpenSky’den gerçek uçuş rotalarıyla test edeceğim. Ayrıca KalmanNet ve KalmanFormer makaleleri gerçek bir robot veri setinde (NCLT) de sonuç gösteriyor.

**KalmanNet zaten var; transformer ne katıyor, neden CNN değil?**

Orijinal KalmanNet kazancı bir GRU ile, yani yinelemeli bir ağla hesaplıyor ve geçmişi tek bir gizli durumda özetliyor. Transformer ise son adımların inovasyonlarının hepsine doğrudan bakabiliyor; manevranın başladığı anı yakalamak için bu faydalı olabilir. KalmanFormer makalesi, Lorenz sisteminde ve bir robot veri setinde KalmanNet’ten daha düşük hata bildiriyor; manevra yapan hedeflerde bunu ben test edeceğim. CNN de konu kapsamında: Zaman kalırsa aynı yapıda 1D CNN’i de deneyip üçünü karşılaştıracağım.

**Karşılaştırmayı nasıl adil yapacaksın?**

Bütün filtreler aynı ölçümleri ve aynı başlangıç durumunu alacak. Kalman filtresinin q değeri ve IMM’in geçiş olasılıkları, öğrenilen filtrelerin model seçimi için kullandığım doğrulama setinde ayarlanacak. Transformer ve GRU’lu KalmanNet aynı veriyle ve benzer sayıda parametreyle eğitilecek. Nihai sonuçlar yalnızca test setinden, en az 100 Monte Carlo denemesiyle gelecek.

**Radar menzil ve açı ölçtüğünde ne değişiyor?**

Ölçüm doğrusal olmaktan çıkıyor. Klasik tarafta genişletilmiş Kalman filtresi (EKF) ve EKF’lerden kurulan bir IMM kullanacağım. Önerdiğim filtre de KalmanNet gibi doğrusal olmayan ölçüm fonksiyonunu yapısında tutuyor ve yalnızca kazancı öğreniyor; KalmanNet ve KalmanFormer makalelerinde Lorenz sistemi gibi doğrusal olmayan örnekler var.

**Ne kadar veri ve hesaplama gücü gerekiyor?**

Simülatör istediğim kadar iz üretebiliyor; plan, 150 adımlık 10.000 eğitim izi. Ağlar küçük olduğu için (transformer iki katmanlı olacak) dizüstü bilgisayarda ya da tek bir GPU’da eğitebileceğimi düşünüyorum. Eğitim süresini raporlayacağım; daha küçük eğitim setlerini denemek zaten üçüncü araştırma sorum.

**Projenin yeniliği ne?**

KalmanNet ve KalmanFormer makaleleri sentetik problemler ve bir robot veri seti kullanıyor, manevra yapan uçakları incelemiyor. Benim katkım, transformer ile öğrenilen kazancı bu senaryoda dikkatli bir şekilde test etmek: Hatayı uçuş evresine göre ayırmak, görülmemiş dönüş hızlarına genellemeyi ölçmek ve IMM ile GRU’lu KalmanNet’le doğrudan karşılaştırmak. 2026’da yayımlanan iki çalışma da (birden fazla KalmanNet’i IMM mantığıyla birleştiren bir Information Fusion makalesi ve KalmanNet’leri transformer tabanlı bir mod sınıflandırıcıyla birleştiren IMMNet) konunun hâlâ açık olduğunu gösteriyor.

**Gerçek radarlar 2 saniyeden daha seyrek ölçüm yapmıyor mu?**

Doğru, 2 saniye bir simülasyon tercihi. Daha uzun güncelleme aralıklarını da test edeceğim. Aralık uzadıkça iki ölçüm arasındaki hareket artar ve manevrayı izlemek zorlaşır; bu da tüm filtreler için iyi bir zorlama testi olur.

**Öğrenilen kazanç IMM’i geçemezse ne olacak?**

O zaman sonuç bu olur ve yine değerlidir; 2024’te gerçek otomotiv radar verisiyle yapılan bir çalışma da IMM’i KalmanNet’ten daha iyi buldu. Farkın nereden geldiğini analiz edeceğim: dönüş sırasında mı, sonrasında mı, yoksa görülmemiş dönüş hızlarında mı?

## Kaynaklar

Konuşmada ve cevaplarda anılan çalışmalar:

- [KalmanNet: Neural Network Aided Kalman Filtering for Partially Known Dynamics](https://arxiv.org/abs/2107.10043) (Revach vd., IEEE Transactions on Signal Processing, 2022)
- [KalmanFormer: using transformer to model the Kalman Gain in Kalman Filters](https://doi.org/10.3389/fnbot.2024.1460255) (Shen vd., Frontiers in Neurorobotics, 2025; kazancı transformer ile öğreniyor)
- [Transformer-Based Maneuvering Target Tracking](https://doi.org/10.3390/s22218482) (Zhao vd., Sensors, 2022; uçtan uca transformer ile manevra yapan hedef takibi)
- [Performance Evaluation of Deep Learning-Based State Estimation: A Comparative Study of KalmanNet](https://arxiv.org/abs/2411.16930) (Mehrfard vd., 2024; gerçek otomotiv radar verisinde IMM daha iyi)
- [Ensemble of KalmanNets with innovation-based attention for robust target tracking](https://air.uniud.it/handle/11390/1314667) (Mari ve Snidaro, Information Fusion, 2026)
- [IMMNet: Hybrid Fusion of Model-based and Data-driven Approaches for Maneuvering Target Tracking](https://arxiv.org/abs/2607.13573) (Zhao vd., arXiv, 2026; KalmanNet’ler ve transformer tabanlı mod sınıflandırıcı)
- [OpenSky Network tarihsel veri erişimi](https://openskynetwork.github.io/opensky-api/trino.html)
