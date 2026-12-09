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
