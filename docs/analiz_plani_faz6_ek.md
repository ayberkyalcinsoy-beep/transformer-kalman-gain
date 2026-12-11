# Faz 6 eki: adsb.lol verisiyle ince ayar ve yeni gerçek test günü

Bu dosya 11 Aralık 2026'da, indirilen adsb.lol dosyalarından hiçbiri açılmadan önce yazıldı (PLAN.md, karar 25 ve 27). Bu dosyanın commit'i, adsb.lol verisinin işlendiği ilk commit'ten önce gelir; git geçmişi bunu gösterir. Faz 6'nın kuralları (`docs/analiz_plani_faz6.md`) burada da geçerlidir; bu dosya yalnızca ekte değişenleri yazar.

## Neye cevap veriyor

Faz 6'da ağlar 54 gerçek kesitle (özel uçuşlar) ince ayar aldı ve gerçek testte yeniden ayarlanan 7 modlu IMM'e yetişti, onu geçemedi. Ekin sorusu: Olağan trafikten çok daha fazla gerçek eğitim kesitiyle ince ayar yapılırsa, öğrenilen filtreler hiç bakılmamış yeni bir test gününde IMM'i geçiyor mu?

## Veri

- **Kaynak:** adsb.lol açık arşivi, `github.com/adsblol/globe_history_2026`, her günün "prod" sürümü (iki parça). Lisans ODbL 1.0. Bir gün, o UTC gününde arşive düşen bütün uçakların izleridir (readsb `trace_full` dosyaları).
- **Günler** (hepsi çarşamba, birer hafta arayla, sırayla; proje sahibinin seçimi, karar 27):

| Parça | Gün (UTC) | Dosyalar | Boyut |
|---|---|---|---|
| Eğitim | 2026-11-18 | `v2026.11.18-planes-readsb-prod-0.tar.aa`, `.ab` | 3.570.406.912 bayt |
| Eğitim | 2026-11-25 | `v2026.11.25-planes-readsb-prod-0.tar.aa`, `.ab` | 3.520.488.448 bayt |
| Doğrulama | 2026-12-02 | `v2026.12.02-planes-readsb-prod-0.tar.aa`, `.ab` | 3.571.304.448 bayt |
| Test | 2026-12-09 | `v2026.12.09-planes-readsb-prod-0.tar.aa`, `.ab` | 3.593.374.208 bayt |

- **Bölge:** Faz 6'nın test bölgesi. Paris merkezine (48,8566° K, 2,3522° D) 200 km'den uzak noktalar işlem hattına girmeden atılır.
- **Ham dosyalar:** Her parçanın SHA-256 özeti kaydedilir. Bölgedeki izlerin ham noktaları küçük bir dosyaya yazılır (`data/real/raw/adsblol_paris.npz`, Faz 6'daki `traffic_samples.npz` gibi). Büyük parçalar bundan sonra silinir; özetleriyle GitHub'dan aynen yeniden indirilebilirler.
- **Yayın:** Ham ve işlenmiş veri depoya girmez (ODbL). Depoda işlem hattının kodu ve gün listesi durur; rapor ve README kaynağı ODbL atfıyla verir.

## İşlem hattı: Faz 6'dan farkları

Faz 6'nın adımları (temizleme, yerel metre, 1 s'ye enterpolasyon, Savitzky–Golay 15 s / 3. derece, 300 s'lik kesitler, T = 2 s, dönüş eşiği 0,5 °/s, hız 100–250 m/s, oturma süresinden sonra dönüş şartı, 100 m bozuk nokta kuralı, eksen başına σ = 250 m radar) aynen kalır. Değişenler yalnızca arşivin biçiminden gelir:

1. **Kaynak türü:** Yalnızca uçağın kendi ADS-B yayınından gelen noktalar alınır (readsb türü `adsb_icao`). MLAT, TIS-B, ADS-R ve öteki türler atılır; bunlar uçağın GNSS konumu değil.
2. **Seyreltilmiş iz:** readsb izi seyreltilmiş saklar: Varsayılan ayarla düz uçuşta en çok 30 s'de bir nokta, yön, hız ya da irtifa değişince daha sık (3 °/s'lik dönüşte yaklaşık 2,6 s'de bir; readsb `globe_index.c`, `traceAddInternal`). Faz 6'nın "5 s'den uzun boşlukta böl" kuralı bu yüzden şöyle değişir: Kesintisiz parça, readsb'nin "stale" işaretli noktasında (önceki 20 s'de konum alınmamış), yeni bir uçuş ayağı işaretinde ya da 35 s'den uzun bir boşlukta biter. Eğitim günlerinde ardışık noktaların aralık dağılımı hiçbir filtre koşulmadan önce ölçülür. adsb.lol'un ayarı farklıysa (düz uçuşta aralık 30 s'yi belirgin aşıyorsa) 35 s'lik sınır buna göre konur ve faz notuna yazılır.
3. **Yerde:** irtifası "ground" olan ya da yer hızı 25 m/s'nin altındaki noktalar atılır (Faz 6'daki kural, bu biçimin alanlarıyla).
4. **Uçuşlar:** Uçak kimliği (ICAO adresi) ve gün. Bir gün tek bir parçada olduğu için bir uçuş da tek parçadadır.

**Yumuşatma kontrolü** (Faz 6'nın bitti ölçütü): Yumuşatılmış rota ile ham noktalar arasındaki fark, eğitim ve doğrulama günlerinde birkaç on metreyi geçmemeli. Geçerse ince ayara geçilmeden durulur ve proje sahibine sorulur.

**Setler** (`real_v2`): `adsb_train` (iki eğitim günü, tohum 311), `adsb_validation` (312), `adsb_test` (313). Yavaş kesitler için ayrı set yok.

**En az kesit:** Test gününde en az 200 kesit (Faz 6'nın ölçütü). Doğrulamada dönüş ölçütleri için en az 1.000 dönüş adımı. Daha az çıkarsa bölge değiştirilmeden önce proje sahibine sorulur. Kesitler sayıldıktan sonra, eğitimden önce, eğitim süresinin tahmini proje sahibine bildirilir.

## İnce ayar ve yeniden ayar

Faz 6'nın kuralları aynen; yalnızca veri değişir:

- **Ağlar:** Her tohum kendi 60.000 izlik sentetik modelinden başlar (Faz 6'nın ince ayarlı modellerinden değil). Eğitim `adsb_train`, doğrulama `adsb_validation`. Adam, öğrenme hızı 1e-4, yığın 8 kesit, gradyan kırpma 1,0; en çok 30 epok; 10 epokta 0,1 m'den fazla düşmezse durur; 5 epokta bir düşmezse öğrenme hızı yarıya iner (en az 1e-6). Saklanan: doğrulamada en düşük RMSE'li epok; başlangıç modeli (0. epok) de aday. GRU işlemcide, transformer GPU'da.
- **Klasik yöntemler:** En iyi q'lu Kalman filtresi ve 7 modlu IMM, `adsb_validation`'da Faz 6'nın ızgaralarıyla (`configs/tuning_real.yaml`; IMM'in dönüş hızlarında 0,5 °/s dahil) yeniden aranır. Önerinin sabit ayarlı üçü değişmez.

## Test (bir kez) ve karşılaştırmalar

- Önce bütün yöntemler `adsb_validation`'da skorlanır (yalnızca kayıt için). Sonra `adsb_test` bir kez, `--final` ile koşulur.
- Tabloda üç grup: yalnızca sentetik veriyle eğitilip ayarlananlar (Faz 5'in yöntemleri), Faz 6'da uyarlananlar (54 kesit, SAVAN) ve bu ekte uyarlananlar. Şekiller 8 renk taşır; şekillerde yalnızca bu ekte uyarlananlar görünür, öbürleri tablolarda.
- Faz 5'in karşılaştırma kuralı (eşleştirilmiş bootstrap, üç tohumun hepsi aynı yönde); genel ve dönüş evresi birincil:
  1. **Birincil:** Transformer (ek) – 7 modlu IMM (ek).
  2. Transformer (ek) – GRU (ek).
  3. GRU (ek) – 7 modlu IMM (ek).
  4. Transformer (ek) – Transformer (Faz 6'nın ince ayarı); GRU (ek) – GRU (Faz 6'nın ince ayarı).
- **Hız değişimi analizi:** Faz 6'nınkiyle aynı (`scripts/analyze_speed_change.py`; kesit içindeki yer hızı değişimine göre üç eşit grup ve korelasyon), `adsb_test`'te. Yalnızca betimler.
