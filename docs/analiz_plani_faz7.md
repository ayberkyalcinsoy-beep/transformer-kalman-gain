# Faz 7 analiz planı: menzil + açı ölçümü

Bu dosya, menzil + açı test setleri (v2_rb) koşulmadan ve öğrenilen filtrelerin eğitimleri bitmeden önce yazıldı (9 Aralık 2026; PLAN.md, Faz 7). Faz 5'in analiz planı (`docs/analiz_plani.md`) burada da geçerlidir; bu dosya yalnızca Faz 7'de değişenleri yazar.

- Bu dosyanın commit'i, v2_rb test setlerinin ilk koşusundan önce gelir; git geçmişi bunu gösterir.
- Test sonuçlarını gördükten sonra bu planda bir şey değişirse değişiklik ve sebebi `docs/notlar/faz-7.md` dosyasına ve rapora yazılır.

## Değişmeyen kurallar

Faz 5'in kuralları aynen geçerlidir: seçim yalnızca doğrulamada; her model her test setinde bir kez; hata düzeltmesi faz notuna yazılır; Test-E ikincil kanıttır. v2_rb'nin kilitli test setleri: Test-A, B, C (yarım ve iki kat gürültü) ve D (`configs/evaluation_rb.yaml`).

## Yöntemler

Tablolarda Faz 5'in satırları yer alır. Hepsi menzil + açı ölçümüyle çalışır; klasik yöntemler EKF'dir (ölçüm modeli tahminde doğrusallaştırılır).

| Satır | Ayar | Kaynak |
|---|---|---|
| Kalman filtresi (EKF), düşük ve yüksek q | σa = 0,5 ve 6,0 m/s² | önerideki Tablo 1 |
| Kalman filtresi (EKF), en iyi q | doğrulamada seçildi (v2_rb) | `results/runs/2026-12-09_tuning_v2_rb` |
| IMM, 2 CV modu | önerideki ön IMM | önerideki Tablo 1 |
| IMM, CV + CT (7 mod), EKF'li | doğrulamada seçildi (v2_rb) | aynı arama |
| GRU'lu KalmanNet (3 tohum) | 128 birim, 1 katman; 60.000 iz | Faz 4'ün ayarı; karar 24 |
| Transformer (3 tohum) | L = 32, d = 64, 2 katman; 60.000 iz | Faz 4'ün ayarı; karar 24 |
| Üst sınır (yarışmaz) | bilinen manevralar, EKF; q doğrulamada | `configs/upper_bound_v2_rb.yaml` |

- Öğrenilen filtrelerin yapısı ve K₀'ı PLAN.md'deki tasarımdadır (Faz 7, madde 4). Boyut seçimi yoktur: Karar 24 60.000 izi sabitledi.
- Test-C'de bütün filtreler eğitimdeki gürültüyü varsayar (σ_menzil = 100 m, σ_açı = 0,2°); yalnızca üst sınır setin gerçek gürültüsünü bilir. Test-D'de herkes gerçek T'yi bilir; K₀ aynı q ile yeni T için hesaplanır.

## Ölçütler ve karşılaştırma kuralı

Faz 5'inkiler: genel, düz, dönüş ve dönüş sonrası RMSE; %95 bootstrap aralığı (2.000 örneklem, tohum 642); Test-E pencereleri, tepe hata ve toparlanma süresi; açığın kapanan payı; adım başına çalışma süresi ve parametre sayısı. Karşılaştırma kuralı ve beş çift de aynıdır (transformer – IMM 7 mod, transformer – GRU, GRU – IMM, transformer – KF en iyi q, GRU – KF en iyi q); her v2_rb test setinde genel ve dönüş RMSE'siyle.

**Birincil soru:** Test-A'da (v2_rb) transformer – IMM (7 mod, EKF'li), genel ve dönüş RMSE'si. Öteki karşılaştırmalar ikincildir.

## 1. aşamayla yan yana

- Setler aynı izlerdir; yalnızca radar farklıdır. Her yöntemin her setteki RMSE'si, Faz 5'in ana koşusundaki (`results/runs/2026-12-09_final_v2`) değeriyle yan yana verilir; oran da yazılır (RMSE_2. aşama / RMSE_1. aşama).
- Bu yan yana tablo betimleyicidir. İki aşamanın ölçüm gürültüsü farklı olduğu için aşamalar arasında bootstrap kuralı uygulanmaz. Soru şudur: Bir yöntemin öteki yöntemlere göre yeri, doğrusal olmayan ölçümde değişiyor mu? Bu, her aşamanın kendi içindeki kural sonuçlarıyla cevaplanır.

## Radara yakınlık (önceden tanımlı ek analiz)

PLAN.md'deki risk: Radarın yakınından geçen izlerde açı hızla değişir, doğrusallaştırma bozulur. Bu analiz yalnızca betimler, hiçbir şey seçmez.

- **Set:** Test-A (v2_rb), ana koşunun iz tablosundan.
- **Ölçü:** İzin radara en yakın geçişi (km), gerçek konumlardan.
- **Kutular:** Eşit sayılı 4 kutu (her birinde 250 iz). Her kutuda her yöntemin RMSE'si; öğrenilen yöntemlerde üç tohumun ortalaması.
- **İlişki:** İzler üzerinde, en yakın geçiş ile bir yöntemin IMM'e (7 mod) göre fazla hatası arasındaki korelasyon.

## Koşu sırası

Bütün eğitimler bittikten sonra:

1. Doğrulama koşusu: Klasik yöntemler, üst sınır ve öğrenilen filtreler; v2_rb doğrulaması. Seçim yapmaz; eğitimden önceki filtreyle (K₀) karşılaştırma ve kararlılık için.
2. Ana koşu: Bütün yöntemler; Test-A, B, C (yarım, iki kat), D ve E (`--final`).
3. Radara yakınlık analizi (2. koşunun Test-A tablosundan, `--final`).

Her koşu `results/runs/` altına kaydedilir ve `results/LOG.md`'ye bir satır yazar.
