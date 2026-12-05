# Faz 5 analiz planı

Bu dosya, Test-A, B, C ve D çalıştırılmadan önce yazıldı (6 Aralık 2026; PLAN.md, Faz 5). Ne ölçüleceğini, hangi yöntemlerin hangi kuralla karşılaştırılacağını ve hangi tablo ve şekillerin üretileceğini sonuçları görmeden sabitler. Böylece sonuç çıktıktan sonra işe yarayan ölçütü ya da karşılaştırmayı seçme riski kalmaz.

- Bu dosyanın commit'i, test setlerinin ilk koşusundan önce gelir; git geçmişi bunu gösterir.
- Test sonuçlarını gördükten sonra bu planda bir şey değişirse değişiklik ve sebebi `docs/notlar/faz-5.md` dosyasına ve rapora yazılır.
- Ölçüt tanımları `docs/olcutler.md` dosyasındadır; bu plan onları değiştirmez, yalnızca kullanır.

## Değişmeyen kurallar

- **Seçim yalnızca doğrulamada:** Ayarlar, model boyutu (30.000 ya da 60.000 iz, karar 19) ve üst sınırın q değeri doğrulama setinde seçilir. Test sonucuna bakarak hiçbir ayar değişmez, hiçbir model yeniden eğitilmez.
- **Her model her test setinde bir kez:** Bir model birden çok koşuda yer alabilir (ör. 30.000 izlik transformer hem ana tabloda hem RQ3'te). Değerlendirme deterministik olduğu için aynı sayı çıkar; bunu bir kontrol denetler.
- **Hata düzeltme:** Test koşusundan sonra kodda bir hata bulunursa düzeltilip yeniden koşulabilir. Hata ve etkisi faz notuna yazılır. Sonuca göre ayar değiştirmek hata düzeltmesi sayılmaz.
- **Test-E istisnası:** Test-E geliştirme sırasında da kullanıldı (PLAN.md, "Deney düzeni"). Test-E sonuçları bu yüzden ikincil kanıttır; raporda böyle yazılır.

## Yöntemler

Ana tablolarda (RQ1, RQ2) şu satırlar yer alır:

| Satır | Ayar | Kaynak |
|---|---|---|
| Kalman filtresi, düşük q | σa = 0,5 m/s² | önerideki Tablo 1 |
| Kalman filtresi, yüksek q | σa = 6,0 m/s² | önerideki Tablo 1 |
| Kalman filtresi, en iyi q | σa = 11,6 m/s² | doğrulamada seçildi (v2) |
| IMM, 2 CV modu | önerideki ön IMM | önerideki Tablo 1 |
| IMM, CV + CT (7 mod) | doğrulamada seçildi (v2) | `configs/baselines_v2.yaml` |
| GRU'lu KalmanNet (3 tohum) | 128 birim, 1 katman | Faz 4; boyut karar 19'la |
| Transformer (3 tohum) | L = 32, d = 64, 2 katman | Faz 4; boyut karar 19'la |
| Üst sınır (yarışmaz) | aşağıda | karar 20 |

**Karar 19, boyut seçimi:** Her öğrenilen yöntem için, üç tohumun ortalama doğrulama RMSE'si (genel, oturma süresinden sonra) 30.000 ve 60.000 iz için karşılaştırılır. Düşük olan boyut ana tablolara girer. İki ortalama 0,1 m'lik hassasiyette eşitse 30.000 iz kalır. GRU ve transformer ayrı ayrı seçilir; biri 30.000, öteki 60.000 izle girebilir. Seçim, test setlerinden önce ayrı bir doğrulama koşusuyla yapılır.

**"Belirgin düşüş" (karar 19'un son cümlesi):** 60.000 iz, 30.000 ize göre ortalama doğrulama RMSE'sini hem %1'den çok hem de iki boyuttaki tohum yayılımlarının (en büyük eksi en küçük) büyüğünden çok düşürüyorsa düşüş belirgin sayılır. O zaman daha büyük bir set eğitilmeden önce proje sahibine sorulur.

**Tohumlar:** Öğrenilen yöntemler her tohumla ayrı ayrı ve üç tohumun ortalamasıyla (en küçük–en büyük aralığıyla) verilir. Ortalama, üç tohumun RMSE değerlerinin ortalamasıdır.

## Üst sınır referansı (karar 20)

Her izin gerçek manevra çizelgesini bilen bir Kalman filtresi. Gerçekte kullanılamaz; bu ölçümlerle ulaşılabilecek en düşük hatayı yaklaşık gösterir. Tablolarda ayrı satırdadır ve hiçbir karşılaştırma kuralına girmez.

| Bilgi | Üst sınır |
|---|---|
| Dönüşlerin başlama ve bitme anları, dönüş hızları ve yönleri | Bilir (gerçek değerler, her sette) |
| Ölçüm aralığı T | Bilir (bütün filtreler gibi) |
| Ölçüm gürültüsü σ | Bilir: setin gerçek σ'sı. Test-C'de 125 ya da 500 m; öteki filtreler her sette 250 m varsayar |
| Uçağın hızı ve başlangıç konumu | Bilmez; öteki yöntemler gibi ilk iki ölçümden başlar |
| Süreç gürültüsü q | Doğrulamada bir ızgarada seçilir, her sette aynı kalır |

- Dönüş iki ölçüm anının arasında başlıyor ya da bitiyorsa tahmin adımı o aralığı parçalara böler; her parçayı (düz ya da dönüş) kesin formülle ilerletir.
- Neden gerçek σ: Üst sınır bir yarışmacı değil, ölçüt çizgisidir. Test-C'de öteki filtrelerin bilmediği σ'yı bilmesi, oradaki açığın bir kısmının σ'yı bilmemekten geldiğini gösterir; raporda böyle yorumlanır.
- **Açığın kapanan payı:** pay = (RMSE_KF − RMSE_yöntem) / (RMSE_KF − RMSE_üst sınır). RMSE_KF, en iyi q'lu Kalman filtresininkidir. %100, üst sınıra ulaşmak; %0, Kalman filtresinden iyi olmamak; eksi değer, ondan kötü olmak demektir. Her sette genel ve dönüş RMSE'si için verilir; öğrenilen yöntemlerde tohum ortalamasının RMSE'siyle.

## Ölçütler

- **Birincil ölçüt:** Test-A'da genel RMSE ve dönüş evresi RMSE'si (`docs/olcutler.md`).
- **Destekleyiciler:** Düz ve dönüş sonrası evre RMSE'leri; dönüş başlangıcına ve bitişine hizalanmış RMSE eğrileri; Test-E'de pencere RMSE'leri, tepe hata ve toparlanma süresi; adım başına çalışma süresi (işlemcide) ve parametre sayısı.
- Her RMSE için %95 bootstrap aralığı; yöntem farkları aynı izlerde, eşleştirilmiş olarak (2.000 örneklem, tohum 642).

## Karşılaştırma kuralı

İki yöntem (X ve Y), bir sette ve bir ölçütte şöyle karşılaştırılır:

- Fark: RMSE(X) − RMSE(Y), aynı izlerde. Eksi değer X'in daha iyi olduğunu gösterir.
- X öğrenilen bir yöntemse her tohumu ayrı karşılaştırılır. İki öğrenilen yöntem karşılaştırılırken tohumlar numarasıyla eşlenir (1–1, 2–2, 3–3).
- **"X daha iyi":** Üç karşılaştırmanın hepsinde farkın %95 aralığı sıfırın altında.
- **"X daha kötü":** Üçünün hepsinde aralık sıfırın üstünde.
- **"Ayırt edilemez":** Öteki bütün durumlar.
- Her karşılaştırmada farkın tohum ortalaması metre ve Y'nin RMSE'sinin yüzdesi olarak da yazılır.

**Karşılaştırılan çiftler:**

| Çift | Ne için |
|---|---|
| Transformer – IMM (7 mod) | RQ1'in ana sorusu: geçilmesi gereken yöntem |
| Transformer – GRU | RQ1: öteki öğrenilen kazanç |
| GRU – IMM (7 mod) | KalmanNet'in IMM'e göre yeri |
| Transformer – KF, en iyi q | Öğrenmenin sabit kazanca katkısı |
| GRU – KF, en iyi q | Aynı, GRU için |

Bu beş çift her test setinde (A, B, C125, C500, D, E) genel ve dönüş RMSE'siyle karşılaştırılır.

**Birincil soru tektir:** Test-A'da transformer – IMM (7 mod), genel ve dönüş RMSE'si. Öteki karşılaştırmalar ikincildir. Çok sayıda karşılaştırma için düzeltme yapılmaz; raporda bu yazılır ve ikincil sonuçlar bu dikkatle okunur.

## RQ1, başarım

- **Setler:** Test-A (birincil), Test-E (ikincil).
- **Cevap:** Transformer, IMM'i Test-A'da kurala göre "daha iyi" ise geçer; "daha kötü" ise yetişemez; "ayırt edilemez" ise iki yöntem bu veride ayırt edilemez. Genel ve dönüş RMSE'si için ayrı ayrı yazılır.
- Tablo 1: Test-A'da bütün yöntemler; genel, düz, dönüş ve dönüş sonrası RMSE (%95 aralıkla), açığın kapanan payı, çalışma süresi, parametre sayısı.
- Tablo 2: Test-E'de pencere RMSE'leri, tepe hata ve zamanı, toparlanma süresi. Önerideki Tablo 1'in sayıları yanında verilir; başlatma farkı not edilir.
- Tablo 3: Çiftlerin farkları ve kural sonucu (bütün setler).
- Şekil: Test-A'da dönüş başlangıcına ve bitişine hizalanmış RMSE eğrileri; Test-E'de adım RMSE eğrisi.

## RQ2, genelleme

- **Setler:** Test-B (dönüş hızı 5–8 °/s, yanal ivme 3 g'ye kadar), Test-C (σ = 125 ve 500 m), Test-D (T = 4 s).
- PLAN.md'deki kural: Bütün filtreler gerçek T'yi bilir. q, R (250 m) ve ağ ağırlıkları eğitimdeki gibi kalır; K₀ aynı q ile yeni T için yeniden hesaplanır. Üst sınır bu kurala girmez (yukarıda).
- Tablo 4: Her sette bütün yöntemlerin genel ve dönüş RMSE'si, açığın kapanan payı ve Test-A'ya oranı (RMSE_set / RMSE_A). Oran, koşul değişince bir yöntemin ötekilerden fazla bozulup bozulmadığını gösterir.
- **Okuma kuralı:** Bir öğrenilen yöntem Test-A'da IMM'den "daha iyi" iken bir RQ2 setinde "daha kötü" çıkarsa, o koşulda genelleme kırılmış sayılır. Test-A'da "ayırt edilemez" iken bir RQ2 setinde "daha kötü" çıkması da aynı şekilde yazılır.
- Şekil: Dönüş hızına göre dönüş RMSE'si. Test-A ve Test-B'nin dönüş adımları, dönüşün hızına göre 1 °/s'lik kutulara ayrılır (1–2, 2–3, 3–4, 4–5, 5–6, 6–7, 7–8 °/s). Her kutuda bütün izlerin o kutudaki dönüş adımlarından RMSE hesaplanır; kutudaki adım sayısı da kaydedilir. 1–5 °/s eğitimde görülen, 5–8 °/s görülmeyen bölgedir.
- Şekil: σ'ya göre RMSE (125, 250 = Test-A, 500 m) ve T'ye göre RMSE (2 s = Test-A, 4 s = Test-D).

## RQ3, veri ihtiyacı

- **Eğitimler:** GRU ve transformer; 1.000, 3.000, 10.000, 30.000 ve 60.000 iz; her biri 3 tohum. 30.000 izlik olanlar Faz 4'ün modelleridir. Ağ boyutu ve eğitim kuralı (öğrenme hızı, parti, aşamalar, erken durdurma) bütün boyutlarda aynıdır.
- **Setler:** Doğrulama ve Test-A.
- Tablo 5: Her boyut ve yöntem için genel ve dönüş RMSE'si (tohum ortalaması, en küçük–en büyük), ezberleme ve eğitim süresi.
- Şekil: Eğitim izi sayısına göre (logaritmik eksen) Test-A genel ve dönüş RMSE'si; IMM (7 mod), en iyi q'lu Kalman filtresi ve üst sınır yatay çizgi olarak. Ayrı bir şekilde ezberleme.
- **Cevap:** Her yöntem için, üç tohumun da IMM'i Test-A'da genel RMSE'de geçtiği (kurala göre "daha iyi") en küçük eğitim boyutu. Hiçbir boyutta geçemiyorsa bu yazılır.
- **Sınırlama:** Ağ ayarları 30.000 izle seçildi ve bütün boyutlar aynı kuralla eğitildi. Küçük setler epok başına daha az güncelleme alır; erken durdurma bunu kısmen dengeler. Sonuç "bu tarifle ne kadar veri gerekir" sorusunun cevabıdır; her boyut için ayrı ayarlanmış en iyi modelin değil.

## Ek analizler

**K₀ + ΔK ile K = ΔK (ablasyon):** Transformer, 30.000 iz, 3 tohum; ağ, veri ve eğitim aynı, yalnızca K₀ yok (`configs/train_transformer_v2_direct.yaml`). Karşılaştırma doğrulama, Test-A ve Test-E'de, yukarıdaki kuralla (tohumlar numarasıyla eşlenir). Eğitim eğrileri de verilir: eğitimden önceki RMSE, en iyi epok ve süre. Boyut seçimi (karar 19) transformer için 60.000 iz çıksa da ablasyon 30.000 izde kalır.

**Pencere uzunluğu L:** Yeni eğitim yapılmaz. Faz 4'teki aramanın kayıtları kullanılır (`results/runs/2026-12-04_search_transformer_v2_30k`): d = 64, 2 katman, L = 8, 16 ve 32; her biri tek tohum, yalnızca doğrulama. Aynı ayarın tohumları arasındaki fark (Faz 4'te 168,2–169,7 m) yanında verilir; bu farktan küçük farklar ayırt edilemez sayılır. Faz 4'ün dikkat analizi (`results/runs/2026-12-06_gain_analysis_v2`) yorumda kullanılır.

**Dönüş zamanı taraması:** Ana tablolara 60.000 izlik bir model girerse o modeller için tarama yeniden koşulur (`docs/olcutler.md`). GRU'da %5 ölçütü geçerlidir; transformer için ölçüt yoktur.

## Hata analizi

- **Set:** Test-A. **Yöntemler:** KF (en iyi q), IMM (7 mod), GRU ve transformer. Öğrenilen yöntemlerde, doğrulama RMSE'si üç tohumun ortancası olan tohum kullanılır.
- Her yöntemin en kötü 10 izi (oturma süresinden sonraki iz RMSE'sine göre) çizilir: rota, zamana göre hata ve dönüş aralıkları.
- Her ize şu etiketler, sonuçlara bakmadan tanımlanmış eşiklerle verilir:

| Etiket | Tanım |
|---|---|
| Hızlı dönüş | En az bir dönüşün hızı ≥ 4 °/s |
| Yüksek ivme | En az bir dönüşte yanal ivme ≥ 1,5 g |
| Art arda dönüş | İki dönüş arasında ≤ 20 s düz uçuş |
| Kısa dönüş | Tamamı izde olan bir dönüş ≤ 10 s |
| İz başı | İz bir dönüşün ortasında başlıyor ya da ilk dönüş t ≤ 40 s'de başlıyor |

- Her etiketin en kötü 10 izdeki sıklığı, bütün Test-A izlerindeki sıklığıyla yan yana verilir. Yöntemlerin en kötü izlerinin ne kadar örtüştüğü de yazılır.

## Şekil düzeni

- Bir şekil en çok 8 renk taşır. Öğrenilen yöntemler şekillerde tohum ortalamasıyla tek çizgi olur (en küçük–en büyük bandıyla); tohumlar ayrı ayrı tablolarda.
- Düşük q'lu Kalman filtresinin hatası ötekilerden çok büyük olduğu için (doğrulamada 1.485 m) yalnızca Test-E şekillerinde ve tablolarda yer alır; öteki şekillerin ölçeğini bozmaması için.

## Koşu sırası

Bütün eğitimler bittikten ve üst sınırın kodu, testleri ve q araması tamamlandıktan sonra:

1. Doğrulama koşusu: 30.000 ve 60.000 izlik modeller → karar 19'un seçimi (ve "belirgin düşüş" denetimi).
2. Ana koşu: Seçilen modeller, klasik yöntemler ve üst sınır; Test-A, B, C125, C500, D ve E (`--final`).
3. RQ3 koşusu: Bütün boyutlar; doğrulama ve Test-A (`--final`).
4. Ablasyon koşusu: Doğrulama, Test-A ve Test-E (`--final`).
5. Gerekirse dönüş zamanı taraması (60.000 izlik modeller).
6. Hata analizi (2. koşunun Test-A çıktılarından).

Her koşu `results/runs/` altına kaydedilir ve `results/LOG.md`'ye bir satır yazar. Bütün tablolar ve şekiller koşu kayıtlarından tek komutla yeniden üretilir (Faz 5'in bitti ölçütü).
