# Faz 6 analiz planı: gerçek veride "belirgin kötüleşme" eşiği

Bu dosya 9 Aralık 2026'da, hiçbir gerçek uçuş verisi okunmadan önce yazıldı (PLAN.md, Faz 6; karar 19). Gerçek veri araçları kurulmuş olsa da örnek uçuşlar dahil hiçbir gerçek rota okunmadı. Bu dosyanın commit'i, gerçek verinin işlendiği ilk commit'ten önce gelir; git geçmişi bunu gösterir.

## Neye karar veriyor

Karar 19'un ikinci adımı: Öğrenilen filtreler gerçek rotalarda belirgin kötüleşirse, sentetik veride eğitilmiş ağlar gerçek eğitim kesitleriyle kısa bir ek eğitim (ince ayar) alır. Klasik yöntemlerin ayarları da aynı gerçek eğitim ve doğrulama günlerinde yeniden aranır. Bu dosya "belirgin"in sayısal tanımıdır.

## Ölçü: Kalman filtresine göre kazanç

Gerçek kesitler sentetik izlerden farklıdır: dönüşlerin sayısı, hızı ve süresi başkadır. Bu yüzden iki verideki RMSE'ler doğrudan karşılaştırılmaz. Ölçü, öğrenilen filtrenin en iyi q'lu Kalman filtresine göre kazancıdır:

G = (RMSE_KF − RMSE_yöntem) / RMSE_KF

- RMSE_KF, en iyi q'lu Kalman filtresinin RMSE'si. Bu filtre sentetik doğrulamada ayarlandı ve veriden öğrenmiyor; iki verideki zorluk farkını dengeleyen ortak bir cetvel olarak kullanılır.
- RMSE, oturma süresinden sonra hesaplanır (`docs/olcutler.md`), genel ve dönüş evresi için ayrı ayrı. Öğrenilen yöntemlerde üç tohumun RMSE ortalaması alınır.
- Yöntemler ana tablodaki modellerdir: 60.000 izle eğitilmiş GRU ve transformer, üçer tohum (karar 19 ve 22).

Sentetik doğrulamadaki kazançlar (v2, 1.000 iz; `results/runs/2026-12-09_rq3_v2`; Kalman filtresi genel 232,3 m, dönüşte 254,9 m):

| Yöntem | RMSE, genel | RMSE, dönüş | G, genel | G, dönüş |
|---|---|---|---|---|
| GRU (60.000 iz) | 165,5 m | 190,5 m | %28,7 | %25,3 |
| Transformer (60.000 iz) | 166,4 m | 190,9 m | %28,4 | %25,1 |

## Eşik

Gerçek doğrulama günlerinde, bir öğrenilen yöntem için aşağıdakilerden biri olursa kötüleşme belirgin sayılır:

1. **Kazanç yarıdan aşağı düşer:** Genel ya da dönüş kazancı, sentetik doğrulamadaki değerinin yarısının altına iner. Kural yarısıdır; yuvarlanmış sınırlar:
   - GRU: genel %14,4'ün, dönüş %12,6'nın altı.
   - Transformer: genel %14,2'nin, dönüş %12,6'nın altı.
2. **IMM'den daha kötü çıkar:** Faz 5'in karşılaştırma kuralına göre (`docs/analiz_plani.md`; eşleştirilmiş bootstrap, üç tohumun hepsinde aralık sıfırın üstünde) 7 modlu IMM'den genelde ya da dönüşte "daha kötü" çıkar. Sentetik doğrulamada ikisi de IMM'den daha iyi.

- **Dönüş ölçütünün koşulu:** Dönüş evresi ölçütleri, gerçek doğrulama kesitlerinde en az 1.000 dönüş adımı (yaklaşık 33 dakikalık dönüş) varsa uygulanır. Daha azsa yalnızca genel ölçütler kullanılır; bu, sonuçta yazılır.
- **Seçim yalnızca doğrulamada:** Eşik yalnızca gerçek doğrulama günlerinde uygulanır. Gerçek test günlerine karar verilene kadar bakılmaz. Hızı eğitim aralığının dışında kalan "dağılım dışı" set karara girmez.

## Eşik aşılırsa ya da aşılmazsa

- **Aşılırsa:** İki öğrenilen yöntem birlikte ince ayar alır (adil karşılaştırma için), klasik yöntemler gerçek eğitim ve doğrulama günlerinde yeniden ayarlanır. İnce ayarın ayrıntıları (epok sayısı, öğrenme hızı, erken durdurma) gerçek test günlerine bakmadan yazılır. Yalnızca sentetik veriyle eğitilen ve ayarlanan yöntemler de tabloda kalır.
- **Aşılmazsa:** İnce ayar yapılmaz. Gerçek test yalnızca sentetik veriyle eğitilen ve ayarlanan yöntemlerle koşulur.
- İki durumda da gerçek test bir kez koşulur.

## Sonuç: eşik aşıldı (9 Aralık)

Gerçek doğrulama koşusu: `results/runs/2026-12-09_real_validation_v2` (161 kesit, oturma süresinden sonra 3.713 dönüş adımı; dönüş ölçütleri uygulanır). En iyi q'lu Kalman filtresi genelde 216,8 m, dönüşte 219,2 m.

| Yöntem | RMSE, genel | RMSE, dönüş | G, genel | G, dönüş | Sınır (genel / dönüş) |
|---|---|---|---|---|---|
| GRU (3 tohum) | 175,1 m | 212,4 m | %19,2 | %3,1 | %14,4 / %12,6 |
| Transformer (3 tohum) | 157,9 m | 197,5 m | %27,2 | %9,9 | %14,2 / %12,6 |
| 7 modlu IMM | 151,6 m | 194,7 m | | | |

- Dönüş kazancı iki ağda da sınırın altında (1. ölçüt).
- İki ağ da 7 modlu IMM'den genelde "daha kötü"; GRU dönüşte de "daha kötü", transformer dönüşte ayırt edilemez (2. ölçüt).
- Karar: İnce ayar yapılır. Proje sahibi 54 gerçek eğitim kesitiyle ince ayarı seçti (9 Aralık; indirme yok, karar 23).

## İnce ayarın kuralları

Bu bölüm, hiçbir ince ayar eğitimi ve hiçbir yeniden ayar koşulmadan, gerçek test günlerine bakılmadan yazıldı.

**Ağlar (GRU ve transformer, aynı kural):**
- Her tohum kendi 60.000 izlik modelinden başlar (`checkpoints/2026-12-06_gru_v2_60k_seedN`, `checkpoints/2026-12-07_transformer_v2_60k_seedN`; N = 1, 2, 3). Ağın yapısı, öznitelikler ve K₀ değişmez; bütün ağırlıklar eğitilir.
- Eğitim: `real_train`, 54 kesit, bütün kesit (parça yok). Doğrulama: `real_validation`, 161 kesit.
- Adam, öğrenme hızı 1e-4 (ana eğitimin 1/10'u); yığın 8 kesit; gradyan kırpma 1,0.
- En çok 30 epok. 10 epok boyunca doğrulama RMSE'si 0,1 m'den fazla düşmezse durur; 5 epokta bir düşmezse öğrenme hızı yarıya iner (en az 1e-6).
- Saklanan ağırlıklar: gerçek doğrulamada en düşük RMSE'yi veren epok. Başlangıç modeli de (0. epok, ince ayarsız) adaydır; hiçbir epok onu geçmezse ince ayarsız model kalır.
- Eğitim sırası tohumu, modelin tohumuyla aynı (1, 2, 3). GRU işlemcide 3 iş parçacığıyla, transformer GPU'da, ana eğitimlerdeki gibi.

**Klasik yöntemler:**
- Yeniden ayarlananlar: en iyi q'lu Kalman filtresi ve 7 modlu IMM. Düşük ve yüksek q'lu Kalman filtresi ile önerinin 2 CV modlu IMM'i önerideki sabit ayarlarıyla kalır.
- Ayar, Faz 2 ve 4'teki gibi doğrulama setinde (`real_validation`) genel RMSE'yi en aza indirerek aranır. Klasik yöntemler eğitim verisi kullanmaz.
- Izgaralar ve üç başlangıç `configs/tuning_v2.yaml` ile aynı. Tek ek: IMM'in dönüş hızı ızgarasına 0,5 °/s eklenir. Sebep: Gerçek kesitlerde dönüş adımlarının ortanca dönüş hızı 0,8–1,0 °/s (`results/data/real/summary.json`); sentetik ızgara 1 °/s'den başlıyor. Bu bilgi gerçek verinin dağılımından gelir, hiçbir filtre sonucundan gelmez.

**Gerçek doğrulama ve test:**
- İnce ayarlı ağlar ve yeniden ayarlanmış klasik yöntemler önce gerçek doğrulamada skorlanır (yalnızca kayıt için; seçim yukarıdaki kurallarla yapılmış olur).
- Gerçek test (`real_test`, 284 kesit; `real_test_slow`, 195 kesit) bir kez, `--final` ile koşulur. Tabloda iki grup yan yana: yalnızca sentetik veriyle eğitilip ayarlanan yöntemler ve gerçek veriye uyarlanan yöntemler.
- Karşılaştırmalar Faz 5'in kuralıyla (eşleştirilmiş bootstrap, üç tohumun hepsi aynı yönde): uyarlanmış transformer – uyarlanmış 7 modlu IMM, uyarlanmış transformer – uyarlanmış GRU, uyarlanmış GRU – uyarlanmış 7 modlu IMM; her ağın ince ayarlısı – ince ayarsızı; sentetik gruptaki Faz 5 çiftleri. Genel ve dönüş evresi birincil ölçüttür.
- Yavaş set (`real_test_slow`) dağılım dışıdır: Hız eğitim aralığının altında. Sonucu ayrı raporlanır, hiçbir seçimde kullanılmaz.
