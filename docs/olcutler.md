# Ölçüt tanımları

Bu dosya, yöntemlerin nasıl ölçüleceğini deneylerden önce sabitler (PLAN.md, Faz 2). Bütün yöntemler (Kalman filtresi, IMM, KalmanNet tarzı GRU, transformer) aynı kodla ve aynı tanımlarla ölçülür.

- Kod: `src/kalman_tracking/evaluation/`
- Ayarlar: `configs/evaluation.yaml`. Buradaki sayılar o dosyadakilerle aynıdır; birini değiştiren ötekini de değiştirir.
- Bir tanımı değiştirmek, test setleri çalıştırılmadan önce (Faz 5'ten önce) yapılabilir. Sonradan değişirse raporda yazılır.

## Terimler

| Terim | Anlamı |
|---|---|
| İz | Bir uçağın 300 s'lik uçuşu ve radar ölçümleri. Bir sette 300–30.000 iz var. |
| Adım | Bir radar ölçümü anı. k. adım t = (k + 1)·T anındadır; T = 2 s (Test-D'de 4 s). |
| Konum hatası | Tahmin edilen konum ile gerçek konum arasındaki uzaklık (metre). |
| RMSE | Hataların karelerinin ortalamasının karekökü (root mean square error). Büyük hataları küçüklerden daha çok cezalandırır. |
| Oturma süresi | İzin başındaki, filtrelerin henüz oturmadığı süre. Bu süredeki adımlar hiçbir ölçüte girmez. |
| Evre | Bir adımın uçuştaki yeri: düz uçuş, dönüş, dönüşten sonraki ilk 30 s. Etiketler veri setinden gelir (bkz. `veri_karti.md`). |
| Bootstrap | Güven aralığı bulma yöntemi. İzlerden yerine koyarak yeniden örnekleme yapılır ve ölçüt her örneklemde yeniden hesaplanır. Ölçütün bu örneklemlerdeki yayılımı, sonucun ne kadar şansa bağlı olduğunu gösterir. |
| Güven aralığı (%95) | Gerçek değerin büyük olasılıkla içinde olduğu aralık. Burada bootstrap değerlerinin %2,5 ve %97,5'lik dilimleri (percentil) arasıdır. |
| Eşleştirilmiş karşılaştırma | İki yöntem aynı izlerde ve aynı bootstrap örneklemlerinde karşılaştırılır. İzlerin zorluğundan gelen ortak oynaklık böylece farka karışmaz. |
| NEES | Filtrenin kendi hesapladığı belirsizlik (kovaryans) ile gerçek hatanın uyumu. Uyumlu bir filtrede ortalama NEES, durum boyutuna (4) eşittir. |

## Başlatma

Bütün yöntemler ilk iki ölçümden başlar (iki nokta farkı yöntemi):

- 1. adımda (ikinci ölçüm) konum tahmini o ölçümün kendisidir; hız tahmini iki ölçümün farkı bölü T'dir.
- Bu tahminin belirsizliği, eksen başına σ ölçüm gürültüsüyle: konum σ², hız 2σ²/T², konum–hız ortak terimi σ²/T. σ, filtrenin varsaydığı ölçüm gürültüsüdür (250 m), T ise setin gerçek ölçüm aralığıdır.
- 0. adımda tek ölçüm vardır: konum tahmini o ölçüm, hız tahmini sıfırdır. Bu iki adım her sette oturma süresinin içindedir; ölçütlere girmez.
- Filtreleme 2. adımdan başlar. IMM'de bütün modlar aynı başlangıçtan çıkar.

Ön simülasyon (önerideki Tablo 1) filtreleri gerçek durumdan başlatıyordu. `scripts/run_preliminary.py` ve regresyon testi o eski başlatmayla Tablo 1'i birebir üretmeye devam eder; Faz 2'den sonraki bütün sonuçlar yeni başlatmayı kullanır.

## Rastgele izlerde ölçütler (doğrulama, Test-A, B, C, D)

**Oturma süresi:** t ≤ 20 s olan adımlar ölçütlere girmez. T = 2 s'de bu ilk 10 adımdır; Test-D'de (T = 4 s) ilk 5 adım. Süre adım sayısıyla değil zamanla tanımlıdır, çünkü filtrenin oturması zamana bağlıdır. v1'de ilk dönüş her sette en erken 30. saniyede başlıyordu. v2'de iz bir dönüşün ortasında da başlayabilir; oturma süresindeki adımlar yine hiçbir ölçüte girmez.

**Genel RMSE:** Oturma süresi dışındaki bütün adımlar ve bütün izler birlikte:

  RMSE = √( Σ hata² / adım sayısı )

Toplam, bütün izlerin seçilen adımları üzerindendir. İz başına RMSE'lerin ortalaması alınmaz; her adım eşit ağırlık taşır.

**Evre RMSE'si:** Aynı hesap, yalnızca bir evrenin adımlarıyla:

| Evre | Adımlar |
|---|---|
| Düz | Dönüşte ve dönüş sonrasında olmayan adımlar |
| Dönüşte | Zamanı bir dönüşün (başlangıç, bitiş] aralığında olan adımlar |
| Dönüş sonrası | Bir dönüş bittikten sonraki ilk 30 s (dönüşte olmayanlar) |

**Birincil ölçüt:** Test-A'da genel RMSE ve dönüş evresi RMSE'si (Faz 5). Faz 2–4'te aynı ölçütler doğrulama setinde hesaplanır. Öteki ölçütler destekleyicidir.

**Ayar ölçütü:** Ayar aramalarında (q değeri, IMM ayarları, ağ boyutları) en küçük yapılan sayı, doğrulama setindeki genel RMSE'dir. "Doğrulamada en iyi q", arama ızgarasında bu sayıyı en küçük yapan q'dur.

**Hizalanmış RMSE eğrileri (şekil):** Her dönüş için, dönüşün ilk adımından 10 adım öncesinden 30 adım sonrasına kadar hatalar alınır. Bütün dönüşler bu ortak zaman eksenine dizilir ve her kaydırma (ofset) için RMSE hesaplanır. Aynı hesap dönüşün son adımına göre de yapılır; burada yalnızca iz bitmeden tamamlanan dönüşler kullanılır. v2'de izden önce başlamış dönüşler de vardır: iz, o dönüşün ortasında başlar. Bu dönüşlerin ilk adımı izde olmadığı için ilk adıma göre hizalamaya girmezler. Oturma süresindeki ve iz dışında kalan adımlar hesaba girmez; her ofsette kaç dönüşün kullanıldığı da kaydedilir. Pencere başka bir dönüşe taşabilir; eğri, dönüşlerin ortalama etkisini gösterir. Bu eğriler tepe hata ve toparlanma süresinin rastgele izlerdeki karşılığıdır.

## Sabit senaryoda ölçütler (Test-E)

Test-E, önerideki 180° dönüşün 300 koşusudur: bütün koşular aynı rotayı uçar, yalnızca radar gürültüsü değişir. Önerideki Tablo 1 ile karşılaştırılabilmek için Tablo 1'in pencereleri kullanılır:

| Pencere | Zaman |
|---|---|
| Oturma (ölçüte girmez) | 0–60 s |
| Dönüş öncesi | (60, 120] s |
| Dönüşte | (120, 180] s |
| Dönüş sonrası | (180, 270] s |

**Adım RMSE eğrisi:** Her adımda 300 koşunun hatalarından hesaplanan RMSE.

**Tepe hata:** Adım RMSE eğrisinin oturma süresinden sonraki en büyük değeri. Dönüş başlangıcından kaç saniye sonra olduğu da yazılır.

**Toparlanma süresi:** Dönüş bittikten sonra adım RMSE eğrisinin eşiğin altına indiği ve art arda 3 adım altında kaldığı ilk an. Süre, dönüşün bitişinden bu 3 adımın ilkine kadar sayılır. Eğri dönüş bitince zaten eşiğin altındaysa süre T'dir (2 s); dönüş sonrası penceresinde hiç toparlanmazsa "toparlanmadı" yazılır.

**Eşik:** Bütün yöntemler için aynıdır: doğrulamada en iyi q'lu Kalman filtresinin Test-E'deki dönüş öncesi RMSE'sinin 1,5 katı. Bu filtre `configs/evaluation.yaml` içinde tanımlıdır ve değerlendirme kodu eşiği her seferinde ondan hesaplar. Ön simülasyonda eşik her filtrenin kendi hatasına göreydi: gürültülü bir filtre gevşek eşik alıyordu ve süreler karşılaştırılamıyordu.

## Güven aralıkları ve karşılaştırma

- Her RMSE için %95 bootstrap güven aralığı verilir: izlerden (Test-E'de koşulardan) yerine koyarak 2.000 yeniden örneklem, sabit tohum.
- Bütün yöntemler aynı yeniden örneklemleri kullanır (eşleştirilmiş).
- İki yöntemin farkı (A − B) için de aynı örneklemlerden %95 aralık hesaplanır. Aralık sıfırı içermiyorsa fark anlamlı sayılır.
- Test-E'nin tepe hatası ve toparlanma süresi için de aynı yol izlenir; eşik bütün örneklemlerde sabit kalır.

## Faz 5'in ek ölçütleri

Kurallar `docs/analiz_plani.md` dosyasında, test setleri koşulmadan önce yazıldı. Ayarları `configs/evaluation.yaml` ve deney ayar dosyalarındadır.

**Hüküm:** Öğrenilen bir yöntemin üç tohumu, başka bir yöntemle tohum tohum karşılaştırılır. Klasik bir yönteme karşı her tohum o yöntemle eşlenir; iki öğrenilen yöntem karşılaştırılırken tohumlar numaralarıyla eşlenir (1 ile 1, 2 ile 2, 3 ile 3). Her çiftin farkı için yukarıdaki %95 aralık hesaplanır.

- **Daha iyi:** Her çiftin aralığı tamamen sıfırın altında.
- **Daha kötü:** Her çiftin aralığı tamamen sıfırın üstünde.
- **Ayırt edilemez:** Öteki bütün durumlar.

Hükümle birlikte ortalama fark da metre ve yüzde olarak yazılır; yüzde, ikinci yöntemin RMSE'sine göredir.

**Üst sınır:** Dönüşlerin ne zaman başlayıp bittiğini ve dönüş hızını bilen bir Kalman filtresi (karar 20). Her izin her adımında, o adımda uçulan bacaklardan kesin geçiş matrisini kurar; bir adım bir dönüşün içinde başlıyorsa ya da bitiyorsa adım parçalara bölünür. Setin gerçek ölçüm gürültüsünü (σ) ve ölçüm aralığını bilir; hızı ve başlangıç durumunu bilmez, onları öteki yöntemler gibi ilk iki ölçümden başlatır. Süreç gürültüsü doğrulamada arandı ve 0 çıktı (`results/runs/2026-12-06_upper_bound_v2`: 91,6 m; en iyi q'lu Kalman filtresi 232,3 m). Gerçekte kullanılamaz; tablolarda yarışan yöntemlerden ayrı satırdadır.

**Kapanan pay:** Bir yöntemin, en iyi q'lu Kalman filtresiyle üst sınır arasındaki farkın ne kadarını kapattığı:

  kapanan pay = (KF en iyi q − yöntem) / (KF en iyi q − üst sınır)

%0, en iyi q'lu Kalman filtresi kadar; %100, üst sınır kadar iyi demektir. Üç tohumlu yöntemlerde tohumların ortalama RMSE'si kullanılır.

**Dönüş hızına göre RMSE (RQ2):** Dönüş evresinin adımları, dönüşlerinin hızına (mutlak değer) göre 1 °/s genişliğinde kutulara ayrılır: 1–2, 2–3, …, 7–8 °/s. Kutular soldan kapalıdır, son kutu iki yandan. Her kutuda RMSE ve %95 aralığı hesaplanır; adım sayısı da yazılır. Eğitim ve doğrulamada dönüş hızı en çok 5 °/s olduğu için 5 °/s'nin üstü eğitimde görülmemiş hızlardır.

**İz başına RMSE:** Rastgele setlerde her izin, oturma süresinden sonraki adımlarıyla hesaplanan RMSE'si `tables/<set>_tracks.csv` dosyasına yazılır (0,01 m'ye yuvarlanmış). Genel RMSE bu sayıların ortalaması değildir (yukarıya bakınız); bu tablo yalnızca hata analizinde en kötü izleri bulmak içindir.

**Hata analizi:** Ana koşunun Test-A tablosundan her yöntemin en kötü 10 izi seçilir. Öğrenilen yöntemlerde doğrulama RMSE'si üç tohumun ortancası olan tohum kullanılır. Her ize, sonuçlara bakmadan seçilmiş eşiklerle şu etiketler verilir:

| Etiket | Tanım |
|---|---|
| Hızlı dönüş | En az bir dönüşün hızı ≥ 4 °/s |
| Yüksek ivme | En az bir dönüşte yanal ivme (hız × dönüş hızı) ≥ 1,5 g |
| Art arda dönüş | İki dönüş arasında ≤ 20 s düz uçuş |
| Kısa dönüş | Tamamı izde olan bir dönüş ≤ 10 s |
| İz başı | İz bir dönüşün ortasında başlıyor ya da bir dönüş t ≤ 40 s'de başlıyor |

Her etiketin en kötü izlerdeki sıklığı, bütün izlerdeki sıklığıyla yan yana verilir. Yöntemler, şekiller için yalnızca bu izlerde yeniden koşulur; bulunan RMSE'ler ana koşununkilerden en çok 0,05 m farklı olabilir (değerlendirme deterministiktir; fark, tek iz ile bütün setin birlikte işlenmesinden gelen yuvarlama farkıdır). Komut `scripts/analyze_errors.py`, kod `experiments/error_analysis.py`.

**RQ3 tablosu:** Her yöntem ve eğitim izi sayısı için tohumların RMSE'si (ortalama, en küçük, en büyük), ezberlemesi ve eğitim süresi, IMM'e karşı hükümle birlikte. Ezberleme ve süre eğitim kayıtlarından okunur: bir modelin kaydı, model klasörüyle aynı adı taşıyan `results/runs/` klasöründedir. Cevap, üç tohumun da Test-A'da IMM'den "daha iyi" olduğu en küçük eğitim boyutudur. Kod `experiments/data_need.py`.

## Çalışma süresi

Adım başına süre: setin ilk izi tek başına (parti boyutu 1) işlemcide filtrelenir. Önce 3 ısınma koşusu yapılır ve ölçülmez; sonra 20 koşunun her birinde toplam süre adım sayısına bölünür. Bu 20 değerin ortancası (medyan) mikrosaniye olarak raporlanır. Süre bu projedeki Python kodunun süresidir; yöntemleri birbirine göre karşılaştırır, en iyi hâle getirilmiş bir uygulamanın hızını göstermez.

## Tutarlılık (NEES, isteğe bağlı)

Kovaryans hesaplayan yöntemlerde (Kalman filtresi, IMM) her adımda NEES = eᵀ P⁻¹ e hesaplanır; e, 4 boyutlu durum hatasıdır (konum ve hız), P filtrenin kovaryansıdır. Doğrulama setinde, oturma süresi dışındaki adımların ortalaması evre bazında raporlanır. Ortalama 4'ten çok büyükse filtre kendine fazla güveniyor, çok küçükse fazla temkinli demektir. Öğrenilen filtreler kovaryans hesaplamadığı için bu ölçüt yalnızca klasik yöntemlerde vardır.

## Ezberleme (öğrenilen filtreler)

Öğrenilen bir filtre, eğitim izlerine özgü ayrıntıları da öğrenebilir; örneğin her epokta aynı kalan ölçüm gürültüsünü. O zaman eğitim izlerinde, hiç görmediği izlerden daha iyi sonuç verir. Bunu ölçmek için her eğitimde genel RMSE (oturma süresinden sonra) hem eğitim izlerinde hem doğrulama izlerinde hesaplanır. Hesap iki kez yapılır: eğitimden önce (ağ henüz bir şey öğrenmemişken filtre, sabit kazançlı K₀ filtresidir) ve saklanan ağırlıklarla.

- **Fark:** Doğrulama RMSE'si eksi eğitim RMSE'si. Eğitimden önce yalnızca iki setin birbirinden ne kadar farklı olduğunu gösterir.
- **Ezberleme:** Farkın eğitim boyunca ne kadar büyüdüğü: eğitimden sonraki fark eksi eğitimden önceki fark. Ağın öğrendiklerinden yalnızca eğitim izlerinde işe yarayan kısmı ölçer.
- **Nasıl okunur:** Görülmemiş izlerdeki iyileşme (doğrulama RMSE'sinin düşüşü) gerçek öğrenmedir; ezberleme onun üstüne yalnızca eğitim izlerinde görülen fazladan iyileşmedir. Bu pay tek başına zararlı değildir: Görülmemiş izlerde hata da düşüyorsa ağ hâlâ öğreniyordur. Zararlı olan, doğrulama hatasının yükselmeye başlamasıdır. Saklanan ağırlıklar doğrulama hatasının en düşük olduğu epoktan geldiği için bu durum seçilen modele girmez. Doğrulama seti 1.000 iz olduğundan küçük farklar şanstan da çıkabilir.
- Ezberleme bir seçim ölçütü değildir; ayar ve epok seçimi yine doğrulama RMSE'siyle yapılır. Her eğitim kaydında raporlanır (`summary.md`, `metrics.json`, `results/LOG.md`). RQ3'te eğitim izi sayısıyla (1.000, 3.000, 10.000, 30.000, 60.000) nasıl değiştiği de gösterilir.
- Kod: `experiments/training.py` (`GeneralizationGap`). Sayılar değerlendirmeyle aynı yoldan çıkar; bunu bir test denetler.

## Dönüş zamanı taraması (öğrenilen filtreler)

Faz 3'te GRU, eğitim verisindeki dönüşlerin zamanlamasını öğrendi: v1'de ilk dönüş izin 30. ile 60. saniyeleri arasında başlıyordu. Doğrulama seti eğitim setiyle aynı üreteçten geldiği için bunu göremez. Tarama, bunu görmek için kurulmuş kontrollü bir testtir.

- **Senaryo:** Test-E'nin uçuşu: 110 m/s, 3 °/s ile 60 s'lik dönüş, toplam 270 s, aynı radar. Yalnızca dönüşün başladığı an değişir: 40, 60, 80, 100, 120 (Test-E'deki gibi) ve 140 s. Her başlangıç anı için 300 koşu var, tohum 4242.
- Her koşunun kendi gürültü akışı var ve bütün izler aynı sayıda adımdan oluşuyor. Bu yüzden bir koşu her başlangıç anında aynı gürültüyü görür; setler yalnızca dönüşün zamanında ayrılır.
- **Pencereler:** Test-E'deki gibi dönüş öncesi, dönüşte ve dönüş sonrası. Oturma süresi ise rastgele setlerinki (20 s); böylece 40. saniyedeki dönüşün de bir dönüş öncesi penceresi olur. Toparlanma eşiği Test-E'deki gibi hesaplanır: referans filtrenin dönüş öncesi RMSE'sinin 1,5 katı.
- **Yayılım:** Bir yöntemin dönüşteki RMSE'si, başlangıç anlarına göre ne kadar değişiyor? Yayılım, en kötü değerin en iyi değere oranının 1 eksiğidir: en kötü / en iyi − 1. %5'lik yayılım, en kötü değerin en iyi değerden %5 fazla olduğunu gösterir. Uçağın ne kadar süredir düz uçtuğunu hatırlamayan bir filtrede yayılım sıfıra yakındır: Kalman filtresinde ve IMM'de %1,3. Faz 3'ün GRU tohumlarında %51–77 idi.
- **Başarı ölçütü (Faz 4):** v2'de eğitilen her GRU tohumunda yayılım en çok %5'tir (PLAN.md, Faz 4, 5. adım). Yani en kötü değer, en iyi değerin 1,05 katını geçmez.
- Ayarlar `configs/sweep_*.yaml`, komut `scripts/sweep_turn_start.py`, kod `experiments/turn_sweep.py`. Paket kodu, Faz 3'teki tek seferlik betiğin kaydını (`results/runs/2026-12-04_gru_turn_start_sweep`) 840 sayının hepsinde birebir yeniden üretti. Bir test, Kalman filtresinin sayılarını her koşuda bu kayda karşı denetler.

## Hangi set, hangi fazda

| Set | Ne zaman | Amaç |
|---|---|---|
| Doğrulama | Faz 2–5 | Ayar, model seçimi, faz bitti ölçütleri |
| Test-E | Her zaman | Önerideki Tablo 1 ile karşılaştırma, tepe hata, toparlanma |
| Dönüş zamanı taraması | Faz 3'ten sonra, her öğrenilen model için | Hatanın dönüşün zamanına bağlı olup olmadığı (kısayol öğrenme) |
| Test-A, B, C, D | Yalnızca Faz 5, her yöntem için bir kez | RQ1 ve RQ2 sonuçları |

Değerlendirme betiği Test-A, B, C ve D'yi ancak açık bir bayrakla (`--final`) çalıştırır; bu bayrak yalnızca Faz 5'te kullanılır.
