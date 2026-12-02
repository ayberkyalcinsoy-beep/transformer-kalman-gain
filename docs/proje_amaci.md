# Projenin amacı ve hedeflenen iyileştirmeler

*Sohbetten (10 Kasım 2026).*

## Tek cümlede amaç

Manevra yapan bir hedefi takip ederken düz uçuştaki doğruluğu kaybetmeden dönüşlerdeki takip hatasını azaltmak. Bunu Kalman filtresinin kazancını elle ayarlamak yerine bir transformer ile veriden öğrenerek yapmak.

## Neyi iyileştirmek istiyoruz?

Mevcut yöntemlerin iki sorunu var:

**1. Sabit ayarlı Kalman filtresi ikisini birden yapamıyor.** Kazanç bir kere ayarlanıp sabit kalıyor:
- Düşük q (modele güven): Düz uçuşta iyi, ama dönüşte hata çok büyüyor.
- Yüksek q (radara güven): Dönüşü takip ediyor, ama düz uçuşta gürültü artıyor.

Ön simülasyondaki sonuçlar (ortalama konum hatası):

| | Düz uçuş | Dönüş sırasında | Dönüş sonrasında |
|---|---|---|---|
| Kalman, düşük q | 111 m (iyi) | 1.226 m (kötü) | 1.009 m (kötü) |
| Kalman, yüksek q | 189 m (kötü) | 254 m (iyi) | 194 m |
| IMM | 138 m | 252 m | 172 m |

Düşük q'da hata dönüşün sonunda 1,8 km'ye çıkıyor ve dönüş bittikten sonra toparlanması bir dakikadan fazla sürüyor.

**2. IMM sorunu çözüyor ama elle tasarlanıyor.** Hangi modellerin kullanılacağı, modlar arası geçiş olasılıkları ve gürültü ayarları tek tek seçilmek zorunda. Gerçek manevra bu modellere uymazsa başarı düşüyor.

## Hedeflediğimiz iyileştirmeler

- **Dönüşte hatayı azaltmak:** Dönüş sırasındaki hatayı en az IMM kadar düşük tutmak (yaklaşık 250 m ya da altı). Tepe hatayı ve toparlanma süresini de kısaltmak.
- **Düz uçuşta doğruluğu korumak:** Düşük q'lu filtreye yakın kalmak (yaklaşık 110 m). Yüksek q'daki gibi gürültüye boyun eğmemek.
- **Elle ayarı ortadan kaldırmak:** Kazancın ne zaman artıp azalacağını kurallarla değil, veriden öğrenmek.
- **Genellemek:** Eğitimde hiç görülmeyen dönüş hızlarında (8 °/s'ye kadar) ve gürültü seviyelerinde de iyi çalışmak.
- **Az veriyle öğrenmek:** Bunun için ne kadar eğitim verisi gerektiğini ölçmek.

Kısacası hedef, iki sabit ayarın iyi yanlarını tek bir filtrede birleştirmek: düz uçuşta düşük q kadar sakin, dönüşte IMM kadar ya da ondan daha hızlı tepki veren bir filtre.

## Bilimsel katkı

Kazancı öğrenen mevcut yöntem KalmanNet bu iş için GRU kullanıyor. Kazancı transformer ile öğrenme fikri (KalmanFormer, 2025) ise manevra yapan hedeflerde hiç denenmedi. Projenin sorusu şu: Transformer, son adımlardaki farklara birlikte bakarak dönüşün başladığını daha hızlı fark edip IMM'den ve KalmanNet'ten daha iyi sonuç verebilir mi?

## Başarıyı nasıl anlayacağız?

Dört yöntem aynı simüle uçuşlarda ve aynı radar verisiyle çalıştırılacak: Kalman filtresi (düşük ve yüksek q), IMM, KalmanNet ve transformer'lı filtre. Hata dönüşten önce, dönüş sırasında ve dönüşten sonra ayrı ayrı ölçülecek.

Transformer'lı filtre düz uçuşta düşük q'ya yakın kalıp dönüşte IMM'i yakalar ya da geçerse amaç gerçekleşmiş olur. Geçemezse de hangi durumda neden geride kaldığı raporlanır; bu da bilgi verici bir sonuç.
