# Faz 8 notu: Rapor ve final sunumu, genel son kontrol

- **Tarih:** 12 Aralık 2026
- **Plandaki yeri:** `PLAN.md`, "Faz 8 — Rapor ve final sunumu"; biçim, uzunluk ve sunum karar 28 ile onaylandı (`e88931f`).
- **Git etiketi:** `faz-8`
- **Sonuç:** Bitti ölçütü sağlandı. Rapor, iki dilde sunum ve Türkçe soru-cevap hazır. Belgelerdeki her sonuç sayısı koşu kayıtlarından bir betikle dolduruluyor. Temiz kopyada veri bayt bayt aynı üretildi, testlerin hepsi geçti, Faz 5'in altı koşusu aynı sayıları verdi ve belgeler aynı sayılarla yeniden üretildi. Kontrol, Faz 6'dan beri `run_phase5.py --final`'ın son adımını durduran bir hatayı buldu; düzeltildi (aşağıda).

## Ne yapıldı

### Belge üretimi (`kalman_tracking.report`)

- Kaynak HTML ve YAML dosyalarında sonuç sayısı elle yazılmıyor; `{{...}}` yer tutucuları koşu kayıtlarından dolduruluyor. Koşuların kısa adları ve tablo tanımları `configs/report.yaml` içinde.
- İşlevler: evre RMSE'si ve tohum aralığı (`rmse`, `range`, `rmse_range`), güven aralığı (`ci`), bootstrap kararı ve farkı (`verdict`, `vdiff`, `vpct`, `vcell`), kapanan açık payı (`gap`), kayıttaki herhangi bir alan (`get`) ve tam tablolar (`table`). Tohumlar üzerinden ortalama, en küçük, en büyük, yüzde, mutlak değer ve eşik üstü sayım.
- Bilinmeyen bir koşu, yöntem, set ya da alan derlemeyi durdurur; sessizce boş kalan sayı olmaz.
- Doldurulan her sayı, yer tutucusuyla birlikte bir CSV'ye yazılır. Bir sayının hangi kayıttan geldiği bu dosyadan okunur.
- Türkçe belgelerde sayılar ondalık virgülle, kararlar Türkçe ("daha iyi", "ayırt edilemez") yazılır.
- PDF'i Edge'in başsız modu basar (öneri PDF'i de böyle üretilmişti). Doldurulmuş HTML `build/` klasörlerine gider ve depoya girmez.
- `scripts/run_preliminary.py` `--json` seçeneğini aldı; rapor Tablo 1'in sayılarını `results/preliminary/table1.json` dosyasından okur.

### Rapor (İngilizce)

- `docs/rapor/ELEC642_Final_Report_Ayberk_Yalcinsoy.pdf`: 17 sayfa (ekler ve kaynaklar dahil; 23 Aralık'a kadar 16), 15 tablo, 9 şekil, 3 kod listesi, 513 doldurulan sayı (`docs/rapor/numbers.csv`).
- Bölümler plandaki iskeletle aynı: Abstract; Introduction; Background; Method; Data; Experimental setup; Results (RQ1, RQ2, RQ3, ağların öğrendikleri, gerçek uçuşlar, menzil + açı); Discussion; Conclusion; Deviations from the proposal; References; ekler (ayarlar, Test-E, tam tablolar, radara yakınlık, yeniden üretim).
- Şekiller koşuların şekilleri; yeni çizilen yalnızca yöntemin blok şeması (HTML ve CSS ile).
- Bölümler yazıldıktan sonra bağımsız bir ajan, rapordaki her iddiayı faz notları, analiz planları ve koşu kayıtlarıyla karşılaştırdı. 28 bulgunun hepsi düzeltildi. Çoğu ifade düzeltmesiydi; örnekler:
  - Öğrenilen filtrelerin Test-B'de sabit kazançlı filtreden ancak en yavaş dönüşlerde iyi olduğu açıkça yazıldı.
  - "Daha büyük set eğitilmedi" cümlesi, analiz planının ne istediği ve proje sahibinin kararıyla yazıldı.
  - Öneriden sapmalar tablosu `PLAN.md`'deki tabloyla satır satır eşlendi.
  - Çalışma süresinin koşudan koşuya iki kattan fazla değiştiği yazıldı.

### Sunum (İngilizce ve Türkçe)

- PowerPoint dosyası üretmek için `python-pptx` 1.0.2 kuruldu (lxml 6.2.1 ve XlsxWriter 3.3.5 ile; kurulum proje sahibinin onayıyla). `pyproject.toml`'un `[dev]` ekinde.
- `docs/sunum/final/slides.yaml`: slaytların iki dildeki metni ve konuşmacı notları. `scripts/build_slides.py` iki dosyayı üretir: `ELEC642_Final_Presentation_EN.pptx` ve `ELEC642_Final_Sunum_TR.pptx`.
- 12 ana slayt (başlık, problem, yöntem, kurulum, RQ1, RQ2, RQ3, kazanç ve dikkat, zamanlama kısayolu, gerçek uçuşlar, menzil + açı, sonuçlar) ve 6 yedek slayt (dönüşe hizalı hata, dönüş hızına göre hata, Test-E, öneriden sapmalar, sınırlamalar).
- Grafikler PowerPoint'in kendi grafikleri (sonradan düzenlenebilir). Her sunumda 146 sayı raporla aynı kayıtlardan doluyor.
- Konuşmacı notları İngilizcede 1.085, Türkçede 798 kelime; yaklaşık 8 dakika, 10 dakikalık sürede sorulara pay kalıyor.
- Görsel kontrol: İki sunumun 36 slaytı PowerPoint'te PNG'ye çevrilip tek tek incelendi. Taşan metin, üst üste binen öğe ve yanlış hizalama düzeltildi.

### Soru-cevap (Türkçe)

- `docs/sunum/final/soru_cevap.html` ve PDF'i: 26 soru, 3 sayfa, 44 doldurulan sayı. Başlıklar: yöntem, karşılaştırmanın adilliği, sonuçlar, gerçek veri, menzil + açı, genel. Cevaplar faz notlarından.
- Başta "akılda tutulacak sayılar" kutusu var (Test-A'nın beş RMSE'si ve transformer'ın IMM'e farkı).

### README

- "Yeniden üretme" bölümü: Belgeler veri ya da model olmadan iki komutla yeniden üretilir; kayıtların kendisi için zincir (veri, ayar, eğitim, `run_phase5.py --final`, belgeler).
- "Rapor ve sunum (Faz 8)" bölümü; durum satırı ve klasör yapısı güncellendi.

### Kod ve testler

- Yeni paket `src/kalman_tracking/report/` (`values`, `template`, `pdf`, `slides`), betikler `scripts/build_report.py` ve `scripts/build_slides.py`.
- Yeni testler: `tests/test_report.py` (16), `tests/test_slides.py` (5) ve hata analizi düzeltmesinin testi (1). Toplam 591 test.

## Genel son kontrol

### Temiz kopyada yeniden üretim

Depo, commit `95a4221`'den boş bir klasöre (`.clean_check`) klonlandı; hata analizi düzeltmeden sonra `8a7dd98`'den koşuldu. Ana sanal ortam kullanıldı; paket klonun kendi `src` klasöründen yüklendi (denetlendi). Eğitilmiş modeller depoya girmediği için klonun `checkpoints` klasörü, ana klasördeki modellere bağlantı (junction) olarak verildi.

Bu ilk tur ana sanal ortamla yapıldı. Proje sahibinin onayıyla ikinci bir tur yapıldı: depo `eb8d791`'den yeniden klonlandı ve ortam README'deki dört komutla sıfırdan kuruldu (PyTorch dahil 4,7 dakika). Sürümler: Python 3.12.10, PyTorch 2.15.0 (CUDA 13.2, ekran kartı görülüyor), numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, python-pptx 1.0.2. Paket klonun `src` klasöründen yüklendi. İki turun sonuçları aşağıdaki tabloda.

| Adım | Sonuç |
|---|---|
| Bütün testler | 1. tur: 590 test geçti (101,6 s); düzeltmeden sonra ana kopyada 591. 2. tur (yeni ortam): 591 test geçti (132,0 s) |
| Veri v2 yeniden üretimi | İki turda da 10 dosyanın 10'u ana kopyayla aynı SHA-256 |
| Veri v2 kontrolleri (`check_data.py`) | Hepsi geçti; `checks.json` yalnızca kayıt bilgisinde (commit, tarih) farklı |
| Veri v1 ve v2_rb yeniden üretimi | v1'in 9, v2_rb'nin 8 dosyası ana kopyayla aynı SHA-256 |
| Faz 5'in altı koşusu (`run_phase5.py --final`, 8 dakika) | 1. turda beşi ilk denemede yeniden üretildi; altıncısı (hata analizi) durdu, düzeltmeden sonra o da. 2. turda (yeni ortam) altısı tek komutla, durmadan koştu ve aynı sonucu verdi. Kayıtlardaki 57.659 sayının hepsi aynı; farklı olan yalnızca 219 çalışma süresi. 18 puan tablosunun 2.044 satırında da yalnızca çalışma süresi satırları farklı. Şekiller ve iz tabloları bayt bayt aynı |
| Ön simülasyon (Tablo 1, 2. tur) | `table1.json` birebir aynı |
| Taban tablosu (`configs/baselines_v2.yaml`, 2. tur) | 3.302 sayının hepsi 4 Aralık kaydıyla aynı. Yeni kayıtta fazladan yalnızca dönüş hızına göre RMSE var; bu ölçüt kayıttan sonra, 6 Aralık'ta eklendi (`bb0f7f2`) |
| Rapor, sunum ve soru-cevap | İki turda da dört sayı listesi (`numbers*.csv`) birebir aynı; doldurulmuş HTML'lerde yalnızca yerel klasör yolu (`<base href>`) farklı |

### Sayıların kontrolü

- Rapordaki, sunumdaki ve soru-cevaptaki her sonuç sayısı bir yer tutucudan geliyor; kaynakları dört CSV'de (`docs/rapor/numbers.csv`, `docs/sunum/final/numbers_{en,tr,soru_cevap}.csv`).
- Raporda elle yazılmış sayılar tek tek listelendi. Hepsi ayar ya da tasarım değeri (σ, T, iz sayıları, öğrenme hızları, kaynakça). Sonuç niteliğindeki üçü kayıtlarla karşılaştırıldı ve doğru çıktı:
  - Seçilen transformer ayarının üç tohumu doğrulamada 1,5 m'lik bir aralıkta (168,2–169,7 m; eğitim kayıtları).
  - Ayarlı IMM'in dönüş modları ±1,5, ±2,5 ve ±4,5 °/s (`configs/final_v2.yaml`); menzil + açıda ±1,5, ±3,0 ve ±4,5 °/s (`configs/final_v2_rb.yaml`).
  - En iyi q'lu Kalman filtresinin en kötü on izinin hepsi 1,5 g'nin üstünde dönüşlü (hata analizi kaydında oran 1,0, eşik 1,5 g).
- Şekiller koşu klasörlerinden olduğu gibi alınıyor; rapor her şekli kendi koşusunun yolundan okuyor.

### Fazların bitti ölçütleri

Her fazın ölçütleri kapanış notunda tek tek denetlenmişti. O günden beri değişen kod yalnızca yeni rapor paketi ve `run_preliminary.py`'nin `--json` seçeneği. Ölçütlerin dayandığı şeyler bu kontrolde yeniden üretildi: testler (Tablo 1'in regresyon testi dahil), veri ve kontrolleri, Faz 5'in koşuları. Eğitimler ve gerçek veri koşuları yeniden yapılmadı (bir eğitim bir güne kadar sürüyor; gerçek veri ayrı ortam ve indirme istiyor). Aynı tohumun aynı ağırlıkları verdiği Faz 3 ve 4'te gösterilmişti.

### Depo

- Commit'ten sonra çalışma ağacı temiz; izlenen dosyaların hepsi yerinde, toplam 44,6 MB, en büyüğü rapor PDF'i (1,5 MB).
- Kaynak dosyalarda TODO ya da FIXME yok.
- PDF'lerde, sunumlarda ve sayı listelerinde yerel klasör yolu ya da e-posta yok (PDF'lerin sıkıştırılmış akışları da açılarak arandı).

## Bitti ölçütlerinin kontrolü

| Ölçüt | Durum | Kanıt |
|---|---|---|
| Rapor hazır | Sağlandı | 16 sayfalık PDF; plandaki bütün bölümler ve "Deviations from the proposal" tablosu var; 28 bulgulu bağımsız kontrol |
| Slaytlar hazır | Sağlandı | İngilizce ve Türkçe PowerPoint, 12 ana ve 6 yedek slayt, konuşmacı notları; 36 slayt görsel olarak denetlendi |
| Olası sorular ve cevapları (faz notlarından) | Sağlandı | 26 soruluk Türkçe PDF |
| README'de "sonuçları yeniden üret" adımları | Sağlandı | "Yeniden üretme" ve "Rapor ve sunum (Faz 8)" bölümleri |
| Depo temiz | Sağlandı | Yukarıda, "Depo" |
| Sonuçlar tek komutla yeniden üretilebiliyor | Sağlandı | Temiz kopyada veri, Faz 5 koşuları ve belgeler aynı sayılarla üretildi |
| Yeniden üretim provası: ortam README'deki adımlarla kurulur, veri ve en az bir tablo sıfırdan üretilir | Sağlandı | 2. tur: ortam README'deki komutlarla 4,7 dakikada kuruldu; testler, veri, Tablo 1, taban tablosu, Faz 5'in altı koşusu ve belgeler aynı sonuçları verdi |
| Genel son kontrol | Sağlandı | Yukarıda, "Genel son kontrol" |

## Kontrolde bulunanlar ve yapılan düzeltmeler

- **`run_phase5.py --final` son adımda duruyordu (`8a7dd98`):** Faz 6, gerçek test setlerini `configs/evaluation.yaml` içindeki kilitli setler listesine (`locked_sets`) ekledi. Hata analizi, ana koşunun bütün değerlendirme ayarlarını bugünküyle karşılaştırıyordu; listeyi de puanlama ayarı saydı ve "the scoring settings changed" diyerek durdu. Liste yalnızca hangi setlerin `--final` istediğini belirliyor, puanı değiştirmiyor. Kontrol artık listeyi dışarıda bırakıyor; ana koşunun kilitlediği her set hâlâ kilitli olmalı. Test eklendi. Faz 5'in kayıtları Faz 6'dan önce üretildiği için etkilenmedi; temiz kopyada düzeltmeyle koşulan hata analizi kayıttakiyle bayt bayt aynı.

- **Sunumların üst bilgisi:** python-pptx'in hazır şablonu dosyaya kendi yazarının adını ("son değiştiren") ve bir açıklama yazıyordu. Yazar alanıyla aynı yapıldı, açıklama boşaltıldı; test eklendi.
- **Grafik etiketleri:** Bilgisayarın Türkçe bölge ayarı, İngilizce sunumda grafik sayılarını ondalık virgülle gösteriyordu. Etiketler sabit metin olarak yazılıyor; eksen biçimi tam sayı.
- **Türkçe sayı biçimi:** Ondalık virgül ve binlik nokta yer tutucu doldurulurken uygulanıyor; test eklendi.
- **Binlik ayraç:** Yedek slayttaki Test-E tablosunda 1.226,1 m ayraçsız çıkıyordu; o yer tutucunun biçimi düzeltildi.

## Sınıf sunumu için revizyon (21 Aralık)

Proje sahibi sunumu sınıfta anlatacak; slaytlarda proje sürecinin dili ("Test-A", "veri v2", "2. aşama", "analiz planı", "öneride…") dinleyiciye bir şey söylemiyordu. İki sunum yeniden yazıldı ve her biri için bir konuşma metni eklendi.

- **Slaytlar:** Başlıklar sonucu söylüyor ("Başarım: Transformer ayarlı IMM'i geçiyor, GRU'ya denk"). Test setleri harfle değil, ne olduklarıyla anılıyor ("eğitime benzeyen 1.000 test izi", "hızlı dönüş: 5–8 °/s", "seyrek ölçüm: 4 s'de bir"). Kısayol 1 "ilk veri / yeni veri" diye anlatılıyor. Öneriyle farklar yalnızca bir yedek slaytta ("Öneriden bu yana değişenler").
- **Şekiller:** Sorun şeklinin Türkçesi çizildi (`figures/fig_tr.png`, önerinin şekil betiğiyle). Koşu kayıtlarından gelen üç şeklin set adı taşıyan başlığı kırpıldı (`crop`).
- **Konuşma metni:** Her dil için bir PDF; her sayfada slaytın resmi ve söylenecekler, kapakta slayt başına tahmini süre. Ana slaytlar İngilizcede yaklaşık 9 dk 30 sn (dakikada 130 kelime), Türkçede 9 dk 5 sn (dakikada 110 kelime). Yedek slaytların notları "Soru: …" ile başlıyor.
- **Sayılar:** Konuşma metnindeki sayılar da yer tutucudan doluyor; slaytlarla aynı (172 sayı, `numbers_en.csv`, `numbers_tr.csv`).
- **PDF basımı:** Edge'in kurulmayı bekleyen bir güncellemesi (`new_msedge.exe`) başsız yazdırmayı bozuyordu (çıkış kodu 0, PDF yok). Proje sahibinin açık Edge pencerelerine dokunulmadı; betikler artık listedeki bir tarayıcı başarısız olursa sıradakini (Chrome) deniyor.

Kontroller:

- İki sunum ve iki konuşma metni PowerPoint ve PDF çıktısıyla resim resim gözden geçirildi; taşan metin ya da bozuk kırpma yok.
- İki sunumun bütün metni (slayt, tablo, grafik, not) süreç sözleri için tarandı; yalnızca bilerek bırakılan yedek slayt ("Öneriden bu yana değişenler") çıktı.
- Yeni kod için testler: notların paragraflara bölünmesi, slayt listesi (outline), kırpma ve hatalı kırpma, kapanış etiket genişliği, konuşma metni (süre, saat yazımı, ana ve yedek slaytlar, kaçış, eksik etiket), tarayıcı yedeği. Bütün testler geçti (601).

## Kısaltma ve veri slaydı (22 Aralık)

Proje sahibi sunumun kısa olmasını ve verinin nasıl üretildiğinin, gerçek uçuşların nereden geldiğinin sunumda görünmesini istedi.

- **Yedek slaytlar çıkarıldı:** Ara slayt ve beş yedek slayt (dönüşe hizalı hata, dönüş hızına göre hata, ilk örnekteki 180° dönüş, öneriden bu yana değişenler, sınırlamalar). Sunum 18 slayttan 12'ye indi. Öneriyle farklar raporda duruyor.
- **Veri slaydı (4. slayt):** "Deney: veri, rakipler ve üç soru" kartlarının yerine geldi. Solda iki satır örnek iz: üstte simüle eğitim izleri, altta Paris çevresinden gerçek ADS-B uçuşları; hepsi aynı ölçekte. Sağda üretecin kuralları, radar, gerçek verinin kaynakları ve ince ayar için kesit sayısı. Şekli `scripts/plot_data_figure.py` çiziyor (`configs/report.yaml`, `slides.data_figure`; `figures/data_en.png`, `figures/data_tr.png`). Şekil `data/` altındaki setleri okuyor; setler depoda yok, tek komutla üretiliyor.
- **Kartlardaki öteki bilgiler:** Rakipler, ayarların doğrulama verisinde seçilmesi ve tohumlar başarım slaydının notuna ve alt yazısına taşındı. Gerçek uçuşlar slaydının notundaki ADS-B açıklaması veri slaydına geçti.
- **Başlık:** Veri ihtiyacı slaydı "Ne kadar veri: …" oldu; iki slayt aynı sözle başlamasın diye.
- **Ağın içi slaydı:** Proje sahibi kısaltmayı sürdürdü; kazancın dönüşte yükselişini ve dikkatin kaymasını gösteren slayt da çıkarıldı. Sunum 11 slayt. Kazanç ve dikkat analizi raporda duruyor.
- **Menzil–açı slaydında düzeltme:** Bir madde tersti ("radara yakında küçük bir açı hatası büyük bir konum hatası"). Faz 7 notuna göre doğrusu: Radara yakında küçük bir konum hatası büyük bir açı hatası demek; ilk eğitimler bu yüzden ıraksadı (karar 26). Madde düzeltildi.
- **Yöntem slaydının Türkçe notu:** Proje sahibinin isteğiyle sadeleştirildi: transformer'ın girdisi, ΔK'nın anlamı ("ölçüme biraz daha çok ya da az güven") ve eğitimin neyi küçülttüğü günlük dille anlatılıyor. Sonra proje sahibinin anlatabildiği uzunluğa kısaltıldı: eğitimin ayrıntısı soru gelirse söylenecek. İngilizce not değişmedi.
- **Süre:** İngilizcede yaklaşık 8 dk 45 sn, Türkçede 8 dk 35 sn (12 slaytla 9 dk 35 sn ve 9 dk 10 sn idi).
- **PDF basımı:** Edge'in güncellemesi bitmiş; konuşma metinlerini yine Edge bastı.

Kontroller: İki sunumun bütün slaytları PowerPoint resmiyle gözden geçirildi; taşan metin yok (doğruluk slaydının alt yazısı kısaltıldı, İngilizce veri slaydında bir aralığın satır sonunda bölünmesi giderildi). Şekil fonksiyonu için iki test eklendi. Bütün testler geçti (603).

## Rapora kod parçaları (23 Aralık)

Hoca rapora projenin kodundan da eklenmesini istedi. Proje sahibi gereksiz kod istemedi; az sayıda, önemli kısımlardan.

- **Üç listeleme, Yöntem bölümünde (3. bölüm):**
  - Listing 1 (3.1): Öğrenilen kazançlı filtrenin döngüsü (`LearnedGainFilter.forward`, `learned/filter.py`): tahmin, inovasyon, öznitelikler, ağın düzeltmesi, K = K₀ + ΔK ve güncelleme. 24 satır.
  - Listing 2 (3.2): Transformer ağı (`TransformerGainNetwork`, `learned/networks.py`): kurulum (son katmanın sıfırla başlaması dahil) ve her filtre adımında pencere, yaş kodlaması, kodlayıcı katmanları ve çıktı. 11 + 11 satır.
  - Listing 3 (3.3): Bir eğitim turu (`_train_epoch`, `learned/training.py`): konum hatasının karesi, zamanda geri yayılım (`loss.backward()`), gradyan kırpma, sayı olmayan kayıpta durma. 13 satır.
  - Her listelemenin önünde kodu denklemlere bağlayan bir paragraf var. Ek E'ye yöntemin ve klasik filtrelerin klasörleri eklendi.
- **Kod elle kopyalanmıyor:** Yeni yer tutucu `{{code DOSYA "ilk satır" "son satır"}}`, rapor üretilirken satırları kaynak dosyadan olduğu gibi alıyor, girintiyi düzeltiyor ve HTML'e kaçırıyor. İlk satırı taşıyan tek bir satır olmalı; yoksa ya da son satır bulunamazsa üretim duruyor. Kod sayı olmadığı için `numbers.csv`'ye girmiyor; 513 sayı değişmedi.
- **Sayfa düzeni:** Rapor 16 sayfadan 17'ye çıktı. Listelemeler sonraki şekilleri itip sayfa altlarında boşluk bırakınca yerleri değişti: Şekil 2 (blok şeması) 3.1'in sonuna, Şekil 3 4.2'nin başına, Şekil 4 Tablo 2'nin arkasına; 6.1'in ilk paragrafı tabloların önüne geçti; eğitim paragrafı listelemenin iki yanına bölündü. Metin aynı.
- **Kaynakça en sonda:** Proje sahibinin isteğiyle kaynakça eklerin (A–E) arkasına taşındı ve kendi sayfasında başlıyor (17. sayfa). Önce kaynakça "Deviations from the proposal" tablosunun arkasındaydı, ekler ondan sonra geliyordu.

Kontroller: PDF'in bütün sayfaları Windows'un PDF çiziciyle resme çevrilip gözden geçirildi; taşan kod ya da büyük boşluk yok. Yer tutucu için iki test eklendi (kesme, girinti, kaçış, kayıt dışı kalma; bulunamayan satır, birden çok satır, olmayan dosya, depo dışı yol). Bütün testler geçti (608).

## Sonraki adımlar

- Bütün fazlar bitti. Raporu, iki sunumu ve soru-cevabı proje sahibi yükler ve sunar.
