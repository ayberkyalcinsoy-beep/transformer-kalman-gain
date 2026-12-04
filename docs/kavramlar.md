# Kavramlar: Kalman filtresi, IMM, KalmanNet, transformer

*Kalman filtresi, IMM ve KalmanNet tanımları sohbetten alındı (10 Kasım 2026); sonraki bölümler fazlar ilerledikçe eklendi.*

## Önce iki temel kavram

- **Durum kestirimi:** Doğrudan göremediğimiz bir büyüklüğü (konum, hız gibi) gürültülü ölçümlerden adım adım tahmin etmek.
- **İnovasyon:** Gelen ölçüm ile beklenen ölçüm arasındaki fark. Yani "ölçüm, tahminden ne kadar saptı?"

## Kalman filtresi

**Nedir?** Gürültülü ölçümlerden, zamanla değişen bir sistemin durumunu adım adım tahmin eden bir algoritma. Rudolf E. Kálmán 1960'ta yayımladı. Apollo uzay programının navigasyonunda kullanıldı. Bugün GPS'te, uçak ve araç takibinde, robotikte ve sinyal işlemede temel yöntem.

**Neye ihtiyaç duyar?**
- Sistem modeli: Durum bir adımdan diğerine nasıl değişir? Örneğin "konum = önceki konum + hız × süre".
- Ölçüm modeli: Sensör, durumun neyini ölçüyor?
- İki gürültü istatistiği: Modelin ne kadar yanılabileceği (süreç gürültüsü, Q) ve sensörün ne kadar hatalı olduğu (ölçüm gürültüsü, R).

**Nasıl çalışır?** Her ölçümde iki adımlık bir döngü:
1. **Tahmin:** Model ile bir sonraki durumu ve bu tahminin belirsizliğini hesaplar.
2. **Güncelleme:** Ölçüm gelince tahmini düzeltir:
   **yeni tahmin = eski tahmin + K × inovasyon**

Buradaki **K, Kalman kazancı.** Tahmine mi ölçüme mi daha çok güvenileceğini belirleyen ağırlık. Q ve R'den formülle hesaplanır: Tahmin belirsizse ölçüme, ölçüm gürültülüyse modele daha çok güvenir.

**Güçlü yanı:** Sistem doğrusal, gürültüler normal dağılımlı ve model ile Q, R doğru biliniyorsa, mümkün olan en düşük ortalama karesel hatayı verir. Hesabı hafif olduğu için gerçek zamanlı çalışır. Doğrusal olmayan sistemler için EKF (genişletilmiş Kalman filtresi) gibi türevleri var.

**Zayıf yanı:** Model ve gürültü istatistikleri yanlışsa performansı düşer. Örneğin hedef modelin öngörmediği bir hareket yaparsa geride kalır.

## IMM (Interacting Multiple Model, etkileşimli çoklu model)

**Nedir?** Sistemin davranışı zaman zaman değişiyorsa (farklı "modlar" arasında geçiyorsa), birden fazla Kalman filtresini paralel çalıştırıp sonuçlarını olasılıklarla birleştiren yöntem. Blom ve Bar-Shalom 1988'de önerdi. Manevra yapan hedef takibinde, örneğin hava trafik radarlarında, yaygın ve köklü bir yöntem.

**Fikir:** Tek bir model her davranışı açıklayamaz. Bir hedef bazen düz gider, bazen döner, bazen hızlanır. IMM her davranış için ayrı bir model ve ayrı bir Kalman filtresi tanımlar. Modlar arası geçişler geçiş olasılıklarıyla tanımlanır; örneğin "düz uçuştan dönüşe geçme olasılığı %2".

**Her adımda dört aşama:**
1. **Karıştırma:** Her filtrenin başlangıcı, filtrelerin önceki tahminlerinin olasılıklarla ağırlıklı karışımından oluşturulur.
2. **Filtreleme:** Her model kendi Kalman filtresini çalıştırır.
3. **Olasılık güncellemesi:** Ölçümü hangi model daha iyi açıklıyorsa onun olasılığı artar.
4. **Birleştirme:** Sonuç, modellerin tahminlerinin olasılıklarla ağırlıklı ortalamasıdır.

**Güçlü yanı:** Davranış değişikliklerine kendiliğinden uyum sağlar.

**Zayıf yanı:** Hangi modellerin kullanılacağı, geçiş olasılıkları ve her modelin gürültü ayarları elle tasarlanır. Gerçek davranış bu modellere uymazsa başarı düşer.

## KalmanNet

**Nedir?** Kalman filtresini derin öğrenmeyle birleştiren, "model tabanlı + veri güdümlü" (hibrit) bir durum kestirim yöntemi. Revach, Shlezinger, van Sloun, Eldar ve arkadaşları 2022'de *IEEE Transactions on Signal Processing* dergisinde yayımladı.

**Hangi sorunu çözer?** Kalman filtresi Q ve R'nin doğru bilinmesine ihtiyaç duyar, ama gerçekte bunlar çoğu zaman tam bilinmez. Makalenin başlığındaki ifadeyle, dinamikler "kısmen bilinir". Tamamen sinir ağına dayalı yöntemler ise çok veri ister ve neden o sonucu verdikleri anlaşılmaz.

**Nasıl çalışır?** Kalman filtresinin yapısı aynen korunur: Tahmin adımı yine (yaklaşık) modelle yapılır, güncelleme yine "eski tahmin + K × inovasyon" formülüyle yapılır. Tek fark K'nın nereden geldiği. K, Q ve R'den hesaplanmaz; her adımda küçük bir sinir ağı tarafından üretilir. Bu ağ bir **GRU**'dur (kapılı yinelemeli birim). GRU, zaman serilerini sırayla işleyen ve geçmişi bir "hafıza" durumunda tutan bir RNN (yinelemeli sinir ağı) türüdür. Ağın girdileri inovasyon, ardışık ölçümlerin farkı ve ardışık tahminlerin farkı gibi büyüklüklerdir.

**Nasıl eğitilir?** Gerçek durumun bilindiği verilerde (genellikle simülasyonda) eğitilir. Filtrenin tahmini ile gerçek durum arasındaki ortalama karesel hata en aza indirilir; hata, filtrenin bütün adımları boyunca geriye yayılır. Etiketsiz veriyle eğitilen sürümleri de sonradan geliştirildi.

**Güçlü yanı:** Q ve R'yi bilmeye gerek yok. Model kısmen yanlış olsa da iyi sonuç verebilir. Ağ küçük olduğu için az veriyle eğitilebilir. Kalman yapısı korunduğu için yorumlanabilir ve gerçek zamanlı çalışır.

**Zayıf yanı:** Eğitim verisi gerekir. Eğitimde görmediği koşullarda zorlanabilir. Bazı gerçek veri çalışmalarında iyi ayarlanmış klasik yöntemleri, örneğin IMM'i, geçemedi.

## Transformer ile öğrenilen kazanç (bu projenin yöntemi)

**Nedir?** Transformer, 2017'de makine çevirisi için önerilen bir sinir ağı yapısı (Vaswani ve arkadaşları, "Attention Is All You Need"). Bugünkü dil modellerinin temeli. GRU bir diziyi sırayla işler ve geçmişi tek bir hafıza durumunda taşır. Transformer ise geçmiş adımları birlikte görür ve her birine ne kadar önem vereceğini kendisi hesaplar. Bu hesaba **dikkat** (attention) denir.

**Bu projede:** KalmanNet'in yapısı aynen kalır; yalnızca kazancı üreten ağ değişir. Kazanç K = K₀ + ΔK. K₀, en iyi q'lu Kalman filtresinin sabit kazancı; ΔK'yı transformer üretir. Benzer bir fikri KalmanFormer (2025) Lorenz sisteminde ve robot verisinde denedi; manevra yapan hedeflerde denenmedi.

Terimler:
- **Öznitelik:** Ağın her adımdaki girdisi. KalmanNet'teki gibi inovasyon, ardışık ölçümlerin farkı ve ardışık tahminlerin farkı; adım başına 12 sayı.
- **Pencere (L):** Ağın her adımda gördüğü son L adımın öznitelikleri. L = 16 ve T = 2 s ise son 32 saniye; daha eskisini görmez. İzin başında pencere henüz dolmamıştır; ağ yalnızca o ana kadarki adımlara bakar.
- **Nedensel:** Ağ yalnızca geçmiş ve şimdiki ölçümleri kullanır, gelecektekilere bakmaz. Gerçek zamanlı takipte bu gerekir: Tahmin, ölçüm geldiği anda verilmelidir.
- **Dikkat ağırlığı:** Ağın bir adımda penceredeki her adıma verdiği pay; payların toplamı 1. Ağın hangi geçmiş adımlara baktığını gösterdiği için yorumlamaya yarar.
- **Dikkat başlığı:** Aynı katmanda yan yana çalışan ayrı dikkat hesapları. Her başlık başka bir şeye bakmayı öğrenebilir; örneğin biri son adımlara, öbürü daha eskilere.
- **Katman:** Bir dikkat hesabı ile ardından gelen küçük bir ağdan oluşan blok. Bloklar üst üste konur; burada 1 ya da 2 katman.
- **Model boyutu (d):** Ağın içinde her adımı temsil eden sayı dizisinin uzunluğu; burada 32 ya da 64.
- **Yaş kodlaması:** Dikkat hesabı, adımların sırasını kendiliğinden bilmez. Bu yüzden penceredeki her adıma "kaç adım önce" olduğunu söyleyen bir bilgi eklenir. (Genel adı konum kodlaması.)

**Kazancı yorumlamak:** Faz 4'ün analizinde kazanç, hedefin yönüne göre iki parçaya ayrılarak okunur:
- **İz boyunca:** Hedefin gittiği yöndeki (ileri-geri) sapmanın tahmine ne kadar yansıdığı.
- **Yanal:** Yana doğru (sağa-sola) sapmanın tahmine ne kadar yansıdığı. Dönüşte hedef yana doğru sapar; bu yüzden iyi bir kazancın yanal parçası dönüş başlayınca yükselmelidir.

K₀ her yönde aynıdır. Öğrenilen kazanç ise yöne göre değişebilir. Kazancın konum satırları konum tahminini, hız satırları hız tahminini düzeltir; hız kazancının birimi 1/s'dir.

## Eğitimle ilgili terimler

Faz 3'ten itibaren öğrenilen filtreler eğitiliyor. Notlarda ve raporda geçen terimler:

- **Eğitim, doğrulama ve test setleri:** Ağ, eğitim setindeki izlerle öğrenir. Doğrulama seti, ayarları seçmek ve eğitimi ne zaman durduracağımıza karar vermek için kullanılır; ağ bu izlerle öğrenmez, ama seçimlerimiz onlara bakarak yapılır. Test setleri en sonda bir kez kullanılır ve hiçbir seçime karışmaz.
- **Parametre (ağırlık):** Ağın eğitimle ayarlanan sayıları. Bu projedeki GRU'larda 8 binden 217 bine, transformer'larda 15 binden 106 bine kadar.
- **Kayıp:** Eğitimin küçültmeye çalıştığı hata ölçüsü. Burada tahmin edilen konum ile gerçek konum arasındaki ortalama karesel hata (m²).
- **Gradyan:** Kaybın her parametreye göre türevi. Parametre hangi yöne değişirse kaybın azalacağını söyler.
- **Zamanda geri yayılım:** Gradyanın filtre zinciri boyunca geriye doğru hesaplanması. Bir adımdaki kazanç sonraki bütün adımların hatasını etkiler; bu yüzden hata izin sonundan başına doğru geri yayılır.
- **Parti:** Parametrelerin bir kez güncellendiği iz grubu (burada 64 iz).
- **Epok:** Eğitim setinin baştan sona bir kez geçilmesi.
- **Öğrenme hızı:** Her güncellemede parametrelerin ne kadar değiştiği. Büyükse eğitim hızlı ama sıçramalı, küçükse yavaş ama düzgün ilerler.
- **Erken durdurma:** Doğrulama hatası bir süre iyileşmeyince eğitimi bitirmek. Saklanan model, doğrulama hatasının en düşük olduğu epoğun modelidir.
- **Ezberleme (aşırı uyum):** Ağın eğitimde gördüğü izlerde, görmediği izlerden belirgin biçimde daha iyi olması. Ağ genel kuralların yanında eğitim izlerine özgü ayrıntıları da (ör. o izlerin ölçüm gürültüsünü) öğrenmiş olur. Ölçüsü `docs/olcutler.md` içinde.
- **Kısayol öğrenme:** Ağın görevin kendisi yerine, eğitim verisindeki tesadüfi bir düzeni öğrenmesi. Faz 3'te GRU, v1 verisinde ilk dönüşün hep izin 30. ile 60. saniyeleri arasında geldiğini öğrendi ve Test-E'nin 120. saniyede başlayan dönüşünde geride kaldı. Ezberlemeden farkı: Düzen doğrulama setinde de aynı olduğu için doğrulama hatası kısayolu göstermez. Ancak düzenin bozulduğu bir sınamada ortaya çıkar; burada bu sınama dönüş zamanı taramasıdır. Kazanç analizinde de görünüyor: Bu GRU'nun üç tohumunda da, Test-E'de dönüş yokken bile, hız kazancının yanal parçası izin 36.–40. saniyesinden 64. saniyesine kadar yükseliyor, sonra düşüyor. En düşük değerine, dönüşün başladığı 118.–120. saniyelerde iniyor (`results/runs/2026-12-04_gain_analysis_gru_v1`). Veri v2 bu yüzden üretildi (`docs/veri_karti.md`, "Sürüm v2").
- **Tohum:** Rastgele sayı üretecinin başlangıç değeri. Aynı tohum aynı başlangıç ağırlıklarını ve aynı iz sırasını verir. Bir sonucun şansa bağlı olup olmadığını görmek için aynı model farklı tohumlarla (burada üç) eğitilir.
- **Ayar araması:** Ağ boyutu, katman sayısı ve öğrenme hızı gibi eğitimle öğrenilmeyen ayarların doğrulama setinde denenerek seçilmesi.

## Kısaca karşılaştırma

| | Kalman filtresi | IMM | KalmanNet | Transformer'lı kazanç (bu proje) |
|---|---|---|---|---|
| **Yıl** | 1960 | 1988 | 2022 | Transformer 2017; Kalman kazancında KalmanFormer 2025 |
| **Ne zaman uygun?** | Tek ve iyi bilinen bir model varsa | Davranış modlar arasında değişiyorsa | Model veya gürültü istatistikleri tam bilinmiyorsa | KalmanNet ile aynı; hangisinin daha iyi olduğu bu projenin sorusu (RQ1) |
| **Kazanç nereden gelir?** | Q ve R'den formülle | Her model kendi Kalman kazancını kullanır; sonuçlar olasılıklarla birleştirilir | Bir sinir ağı (GRU) veriden öğrenir | K₀ + ΔK; ΔK'yı bir transformer son L adımın özniteliklerinden üretir |
| **Ne gerekir?** | Model, Q ve R | Birden çok model, geçiş olasılıkları, her modelin Q ve R'si | Yaklaşık bir model ve eğitim verisi | KalmanNet ile aynı; pencere uzunluğu L ayar aramasında seçilir |

Kaynak: [KalmanNet: Neural Network Aided Kalman Filtering for Partially Known Dynamics (arXiv)](https://arxiv.org/abs/2107.10043)
