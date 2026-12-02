# Sözlü anlatım metni (slaytsız, yaklaşık 5 dakika)

*10 Kasım 2026'daki sunum için hazırlandı.*

**Giriş (20 sn)**

Günaydın, ben Ayberk Yalçınsoy. Projem listedeki üçüncü konu, yani CNN ya da transformer ile hedef takibi kapsamında. **Projemin adı:** Manevra yapan uçak takibinde Kalman kazancını transformer ile öğrenmek. Önce problemi, sonra amacımı, yöntemimi ve veri setimi anlatacağım.

**Problem (1 dk 20 sn)**

Radar bir uçağın konumunu birkaç saniyede bir ölçer, ama bu ölçümler gürültülüdür. Gerçek konumu tahmin etmek için genellikle Kalman filtresi kullanılır. Filtre her ölçümde önce bir hareket modeliyle uçağın nerede olacağını tahmin eder, sonra radar ölçümüyle bu tahmini düzeltir. Ne kadar düzelteceğine **kazanç** karar verir. Kazanç büyükse filtre radara, küçükse kendi modeline güvenir.

Sorun manevrada çıkıyor. Bunu bir simülasyonla denedim. Saniyede 110 metre hızla giden bir uçak 180 derece dönüyor; radar onu iki saniyede bir, yaklaşık 250 metre hatayla ölçüyor. Filtreyi modele güvenecek şekilde ayarlarsam, düz uçuşta hata 110 metre civarında kalıyor. Ama dönüşte filtre dışarı savruluyor ve hata 1,8 kilometreye çıkıyor. Radara güvenecek şekilde ayarlarsam dönüşü takip ediyor, ama bu sefer düz uçuşta hata 190 metreye çıkıyor. Yani tek bir sabit ayar ikisini birden yapamıyor.

Bunun klasik çözümü IMM, yani etkileşimli çoklu model filtresi. Düz uçuş ve dönüş gibi birkaç modeli aynı anda çalıştırıyor ve ölçüme hangisi daha iyi uyuyorsa ona ağırlık veriyor. İyi çalışıyor, ama modellerini ve ayarlarını elle tasarlamak gerekiyor.

**Amaç (30 sn)**

**Projemin amacı** şu: Düz uçuştaki doğruluğu kaybetmeden manevralardaki takip hatasını azaltmak. Bunun için kazancı sabit bir ayardan değil, veriden öğrenmek istiyorum. Üç soruya cevap arayacağım:

1. Öğrenilen kazanç, klasik çözüm olan IMM'i geçebilir mi?
2. Eğitimde hiç görmediği dönüşlerde de çalışıyor mu?
3. Bunun için ne kadar eğitim verisi gerekiyor?

**Yöntem (1 dk 10 sn)**

**Yöntemim** KalmanNet üzerine kurulu. KalmanNet 2022'de önerilen bir yöntem. Kalman filtresinin yapısını aynen koruyor; sadece kazancı formülle hesaplamak yerine bir sinir ağına öğretiyor. Orijinal KalmanNet bunun için GRU, yani yinelemeli bir ağ kullanıyor.

Ben GRU yerine küçük bir transformer kullanacağım. Transformer, son birkaç adımda ölçüm ile tahmin arasındaki farklara aynı anda bakarak kazancı üretecek; bu farklara inovasyon deniyor. Mantığı şu: Gürültüden gelen farklar rastgele yön değiştirir. Uçak dönmeye başlayınca ise farklar art arda aynı yöne doğru büyür. Transformer bunu fark edip dönüşte radara daha çok güvenebilir. Bu fikir 2025'te KalmanFormer adıyla önerildi, ama manevra yapan hedeflerde denenmedi.

Ağı simüle edilmiş izlerde, gerçek konuma göre ortalama karesel hatayı küçültecek şekilde eğiteceğim. Sonuçları klasik Kalman filtresi, IMM ve GRU'lu KalmanNet ile karşılaştıracağım. Zaman kalırsa bir boyutlu CNN de deneyeceğim.

**Veri seti (40 sn)**

**Veri setini** simülasyonla üreteceğim, çünkü gerçek konumu her an kesin olarak biliyorum ve istediğim kadar örnek üretebiliyorum. Her iz rastgele düz bölümlerden ve dönüşlerden oluşacak. Hızlar saniyede 100 ile 250 metre, dönüş hızları saniyede 1 ile 5 derece arasında olacak. Radar ilk aşamada doğrudan konumu, ikinci aşamada gerçek radarlar gibi uzaklık ve açıyı ölçecek. 10 bin eğitim, bin doğrulama ve bin test izi olacak. Testte, ağın hiç görmediği, saniyede 8 dereceye kadar dönüşler de var. İsteğe bağlı olarak OpenSky Network'ten gerçek uçuş rotalarını da kullanacağım.

**Değerlendirme ve risk (50 sn)**

Hatayı dönüşten önce, dönüş sırasında ve dönüşten sonra ayrı ayrı ölçeceğim. En büyük hatayı ve filtrenin dönüşten sonra ne kadar sürede toparlandığını da raporlayacağım. Karşılaştırma adil olsun diye bütün yöntemler aynı veride ayarlanacak. Plan sekiz hafta: teori ve simülatör, klasik yöntemler, transformer ve KalmanNet'in eğitimi, deneyler ve rapor.

Ana risk, öğrenilen yöntemin IMM'i geçememesi. 2024'te gerçek radar verisiyle yapılan bir çalışmada IMM, KalmanNet'ten daha iyi çıktı. Ama sonuç ne olursa olsun, hangi durumda hangi yöntemin daha iyi olduğunu göstermiş olacağım.

**Kapanış (15 sn)**

Kısaca: Klasik filtre ya dönüşte geride kalıyor ya da düz uçuşta titriyor. Ben kazancı transformer ile öğrenerek ikisini birden iyi yapmaya çalışacağım. Teşekkür ederim, sorularınızı bekliyorum.

---

**Takılırsan akış:**
1. Problem: Ya geride kalıyor ya titriyor (1,8 km'ye karşı 190 m).
2. IMM iyi ama elle ayarlanıyor.
3. Amaç ve 3 soru.
4. KalmanNet'teki GRU yerine transformer; dönüşte farklar aynı yöne büyüyor.
5. Simülasyon: 10 bin iz, testte 8 °/s'ye kadar dönüşler.
6. Ölçüm: dönüş öncesi, sırası, sonrası. Risk: IMM daha iyi çıkabilir.
7. Kapanış cümlesi.

Olası sorular ve cevapları için `ELEC642_Konusma_Metni_ve_Soru-Cevap.md` dosyasına bak. Bir de "q nedir?" diye sorulabilir. Cevap: "Süreç gürültüsü, yani filtrenin modelin yanılabileceğine ne kadar pay bıraktığı. Düşük q modele, yüksek q radara güvenmek demek."
