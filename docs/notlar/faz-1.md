# Faz 1 notu: Sentetik veri seti

- **Tarih:** 3 Aralık 2026
- **Plandaki yeri:** `PLAN.md`, "Faz 1 — Sentetik veri seti"
- **Git etiketi:** `faz-1`
- **Sonuç:** Üç bitti ölçütü de sağlandı. Sekiz set üretildi ve 65 kontrolün hepsinden geçti. Veri kartı `docs/veri_karti.md` dosyasında.

## Ne yapıldı

- **Rastgele manevra üreteci:** `simulation/maneuvers.py` içindeki `RandomManeuverGenerator`. `TrajectoryGenerator` arayüzünden türüyor ve Faz 0'daki kesin formüllü `simulate_segments` fonksiyonunu kullanıyor. Hız, başlangıç noktası, bölüm süreleri, dönüş yönü ve dönüş hızı, ayar dosyasındaki aralıklardan seçiliyor. Dönüş hızı yanal ivme sınırına göre kısıtlanıyor.
- **Veri seti modülü (`datasets/`):**
  - `synthetic.py`: setin üretimi
  - `labels.py`: evre etiketleri
  - `tables.py`: bölüm ve dönüş tabloları
  - `storage.py`: npz dosyası okuma-yazma
  - `manifest.py`: manifest
  - `checks.py`: kalite kontrolleri
- **Bağımsız ikinci hesap:** `simulation/reference.py`, rotayı 0,01 s'lik adımlarla orta nokta yöntemiyle yeniden hesaplar. Yalnızca kontrol için kullanılır.
- **Eşleşen model testi:** Faz 0'da yalnızca bir testin içindeydi. Artık veri denetiminin parçası: `simulation/stochastic.py` sabit hız modeliyle rastgele iz üretir, `check_matched_model` filtreyi bu izlerde dener.
- **Ayar dosyası:** `configs/datasets.yaml`. İçinde sekiz set, kontrol ayarları ve şekiller var. Her set, ortak ayarlar artı kendi farklarıyla yazıldı.
- **Komutlar:**
  - `scripts/generate_data.py` setleri üretir ve manifesti yazar.
  - `scripts/check_data.py` bütün kontrolleri koşar; sonuç dosyalarını ve şekilleri `results/data/` altına yazar.
  - İki betik de ince; asıl işi `experiments/data_pipeline.py` yapıyor.
- **Şekiller:** `visualization/datasets.py`. Üç şekil var: dağılımlar, hız ile dönüş hızının birlikte dağılımı, rastgele 20 iz.
- **Kaynak kaydı:** `experiments/provenance.py`. Manifest, her setin hangi commit'le üretildiğini ve o anda kaydedilmemiş değişiklik olup olmadığını yazıyor.
- **Testler:** 73 testten 147 teste çıkıldı. Yeni test dosyaları:
  - `test_maneuvers`
  - `test_labels`
  - `test_datasets`
  - `test_manifest`
  - `test_checks`
  - `test_data_pipeline`
- **Veri üretildi:** 8 set, 14.800 iz, 129,0 MB.

## Neden böyle yapıldı

- **Her izin kendi rastgele akışı var:** Bir izin yörüngesi ve gürültüsü yalnızca setin tohumuna ve izin sıra numarasına bağlı. Bunun iki faydası var:
  - RQ3'ün 1.000 ve 3.000 izlik eğitim kümeleri, 10.000 izlik setin ilk izleri olarak alınıyor. Kümeler iç içe; ayrıca üretmek gerekmiyor.
  - Tek bir iz tek başına yeniden üretilebiliyor.
- **Yanal ivme sınırı:** Plan "sınırı aşan hız–dönüş hızı çiftleri yeniden seçilir" diyor. Hız iz başına bir kez seçildiği ve önceki dönüşler o hızla uçulduğu için yalnızca dönüş hızı yeniden seçiliyor. Kod dönüş hızını doğrudan izinli aralıktan seçiyor; bu, sınırı aşanları atıp yeniden çekmekle aynı dağılımı veriyor.
- **Test-E'nin gürültüsü ön simülasyonla aynı:** Test-E, ön simülasyonun 300 koşusunu birebir tekrar ediyor. Faz 2'de filtreler yeni başlatma kuralıyla koşulunca, Tablo 1'den farkın yalnızca yöntemden geldiği bilinecek.
- **Dosyalar bayt bayt aynı yazılıyor:** Dosyalar sıkıştırmasız, sabit tarihli ve ad sırasıyla yazılıyor. Böylece "veri yeniden üretilebiliyor" ölçütü SHA-256 özetiyle kesin olarak denetlenebiliyor.
- **Setler dondurulmuş:** Üretim betiği, içeriği değişen bir setin dosyasının üstüne yazmayı reddediyor; yalnızca `--force` ile yazar. Amaç, test setlerinin yanlışlıkla değişmemesi.
- **Kontroller kodda, sayılar dosyada:** Veri kartındaki her sayı `checks.json` ve `summary.json` dosyalarından alındı; elle sayı yazılmadı.
- **İnce betikler:** Üretim, denetim ve çizim kodu `experiments/data_pipeline.py` içinde, betikler yalnızca komut satırını okuyor. Böylece aynı akış testlerde küçük bir ayar dosyasıyla uçtan uca denenebiliyor.

## Ne çıktı

Buradaki bütün sayılar 3 Aralık 2026'daki koşulardan alındı. Ayrıntılı tablolar veri kartında.

**Setler:** Üretim bu bilgisayarda 4,4 s, denetim 38 s sürdü.

| Set | İz | Adım | SHA-256 (ilk 12 hane) |
|---|---|---|---|
| `train` | 10.000 | 150 | `1f159f80f175` |
| `validation` | 1.000 | 150 | `01a5df54d01d` |
| `test_a` | 1.000 | 150 | `e9e4106e4c1e` |
| `test_b` | 1.000 | 150 | `c7e1a5c9d0a3` |
| `test_c_sigma125` | 500 | 150 | `3a9ce6d152ff` |
| `test_c_sigma500` | 500 | 150 | `9644a9d7fb19` |
| `test_d` | 500 | 75 | `404b06d4b7b8` |
| `test_e` | 300 | 135 | `40afe4c89548` |

**Kontroller** (bütün setler; en kötü değer):

| Kontrol | Sonuç | Sınır |
|---|---|---|
| Formülle hesaplanan rota ile bağımsız sayısal hesap arasındaki fark | 0,76 mm | 1 cm |
| Geometri: hız, yön değişimi, dönüş merkezi, dönüş yönü (45.992 dönüş) | Hızda bağıl hata 3,3 × 10⁻¹⁶; yönde 3,6 × 10⁻¹⁵ rad; merkez kayması 4,4 × 10⁻¹¹ m; ters dönen adım yok | 10⁻¹²; 10⁻⁹ rad; 10⁻⁶ m; 0 |
| Etiket ve tablo uyuşmazlığı | 0 | 0 |
| En büyük yanal ivme | 1,9989 g (2 g'lik setler); 2,9985 g (Test-B) | 2 g; 3 g |
| Ölçüm gürültüsü: ortalama, σ, eksenler ve adımlar arası ilişki | Hepsi sınır içinde; eğitimde σ 250,1 / 249,9 m | 4 standart hata |
| Dönüş adımlarının payı | %34,2–35,8 | %30–40 |
| Dönüşsüz izlerin payı | %7,1–11,2 | %10 ± 4 standart hata |
| Setler arasında ortak tohum ya da ortak iz | Yok | Yok |
| Bilinen senaryo (Test-E) | Tablo 1'in dokuz sayısı, 1.777 m tepe hata ve 78 s toparlanma aynen çıktı; bağıl fark en çok 1,5 × 10⁻¹⁵ | 10⁻⁹ |
| Eşleşen model testi | NEES ortalaması 4,020; ölçülen hata 156,7 m, filtrenin bildirdiği 156,8 m | %2; %5 |
| Aynı tohumla yeniden üretim | 8 dosyanın 8'i bayt bayt aynı | Birebir |

**Temiz kopyada yeniden üretim:** Depo, commit `2f79473`'ten boş bir klasöre klonlandı ve veri orada sıfırdan üretildi. Sekiz dosyanın SHA-256 özetleri birebir aynı çıktı. 147 test o kopyada da geçti (12,4 s).

**Testler hatayı yakalıyor mu?** Kod sekiz yerden bilerek ve geçici olarak bozuldu. Her bozulmadan sonra testler koşuldu, ardından kod eski hâline getirildi. Bu deneme son kod üzerinde yeniden yapıldı.

| Bilerek yapılan hata | Yakalayan test |
|---|---|
| Dönüşler hep sola | `test_checks`: kontroller simüle veride geçiyor mu? |
| Yanal ivme sınırı yok | `test_checks` |
| Dönüş sonrası etiketi dönüş etiketini eziyor | `test_checks` |
| Ölçüm bir adım geç alınıyor | `test_checks` |
| Dönüş yayında yanlış yön | `test_checks` |
| Dönüş tablosunda ilk adım bir kayık | `test_data_pipeline`: uçtan uca üretim ve denetim |
| Dosya tarihi sabit değil | `test_datasets`: dosya düzeni |
| Bağımsız hesapta orta nokta yöntemi yok | `test_checks` |

Sekiz hatanın sekizi de yakalandı. Altıncı hata rastgele izlerde görünmez, çünkü rastgele bir dönüş hiçbir zaman tam bir ölçüm anında başlamaz. Bu hata yalnızca dönüşün tam 120. saniyede başladığı Test-E'de ortaya çıkıyor; uçtan uca test onu orada yakaladı.

**Test kapsamı:** Paketteki 2.143 çalıştırılabilir satırın hepsi testler sırasında en az bir kez çalışıyor. 147 test 11,3 s'de geçiyor.

## Bitti ölçütlerinin kontrolü

| Ölçüt | Durum | Nasıl denetlendi |
|---|---|---|
| Bütün kontroller geçiyor | Sağlandı | `scripts/check_data.py`: setlerde 62, setler arasında 3, toplam 65 kontrol; hepsi geçti |
| Veri kartı yazıldı | Sağlandı | `docs/veri_karti.md` |
| Veri tek komutla yeniden üretilebiliyor | Sağlandı | `scripts/generate_data.py`; temiz kopyada 8 dosyanın 8'i aynı SHA-256 özetini verdi |

Plandaki kalite kontrolleri tek tek:

| Plandaki madde | Nerede |
|---|---|
| Dağılım grafikleri: hız, dönüş hızı, dönüş süresi, dönüş oranı, başlangıç yönü | `results/data/distributions_train.png` |
| Yanal ivme sınırı aşılmıyor; yanal ivme grafiği veri kartında | Üreteç sınırları kontrolü; aynı şekildeki yanal ivme paneli |
| Ölçüm gürültüsünün ortalaması ve standart sapması | Ölçüm gürültüsü kontrolü |
| Setler arasında aynı tohum ya da aynı iz yok | Ayrı setler kontrolü |
| Rastgele 20 izin çizimi gözle | `results/data/example_tracks_train.png`; gözle denetlendi |
| Aynı tohumla iki üretim birebir aynı | Yeniden üretim kontrolü ve temiz kopya |
| Hız ile dönüş hızının birlikte dağılımı ve 2 g köşesi | `results/data/speed_vs_turn_rate.png`; 250 m/s'de en çok 4,495 °/s, 5 °/s'de en çok 224,75 m/s |

Plandaki simülatör doğrulamaları:

| Plandaki madde | Nerede |
|---|---|
| Bağımsız ikinci hesap (0,01 s, orta nokta, 1 cm) | Her setin her izinde; en büyük fark 0,76 mm |
| Geometri: sabit hız, yarıçap, toplam yön değişimi, 360° dönüş başlangıca döner | Geometri kontrolü; 360° için `tests/test_trajectory.py` |
| Bilinen senaryo | Test-E kontrolü |
| Eşleşen model testi | Setler arası kontrol; ayrıca `tests/test_kalman.py` |
| Birim ve işaret: derece–radyan, sola–sağa, eksen sırası | Geometri kontrolü (dönüş yönü; yön değişimi = dönüş hızı × süre); `tests/test_maneuvers.py` (hız vektörü = V · [cos(yön), sin(yön)], yani 0° doğu, 90° kuzey) |
| Gürültünün bağımsızlığı | Ölçüm gürültüsü kontrolü (eksenler ve ardışık adımlar arası ilişki) |
| Etiket kontrolü | Etiket kontrolü |
| Bilinen sadeleştirmeler veri kartında | `docs/veri_karti.md`, "Bilinen sadeleştirmeler" |

## Kontrolde bulunanlar ve yapılan düzeltmeler

1. **Dosyadaki bilgi metni okunamıyordu:** Setin ayarlarını tutan JSON metni sıfır boyutlu bir dizi olarak saklanmalı. Yazma kodundaki `np.ascontiguousarray`, sıfır boyutlu diziyi tek boyutluya çeviriyordu ve dosya geri okunamıyordu. `np.asarray` ile düzeltildi; test bunu denetliyor.
2. **Okunan setin bilgisi eksikti:** Okuma kodu set adını bilgi metninden siliyordu; okunan set, üretilen setten farklı görünüyordu. Düzeltildi.
3. **Yanlış hata mesajı:** İzlerin zamanları uyuşmadığında asıl hata yerine numpy'ın genel bir hatası çıkıyordu. Kontrol, diziler birleştirilmeden önceye alındı.
4. **Şekillerde açıklama kutuları verinin üstündeydi:** Şeklin altına taşındı.
5. **Bir testin toleransı yanlıştı:** Kovaryans testi, sıfır olması gereken terimlere bağıl tolerans uyguluyordu. Tolerans, her terimin standart hatasına göre yeniden yazıldı.
6. **Test edilmeyen satırlar:** Kapsam ölçümü üç satırın çalışmadığını gösterdi. Bir test eklendi; kapsam %100.
7. **"Kaydedilmemiş değişiklik" işaretinin anlamı:** Kaynak kaydı ilk başta, betiğin kendi yazdığı sonuç dosyaları yüzünden çalışma alanını "kaydedilmemiş değişiklik var" diye işaretliyordu. Artık yalnızca git'in izlediği dosyalar sayılıyor; `git describe --dirty` da böyle yapar.
8. **Örnek izlerde çok fazla dönüşsüz iz:** İlk çizimde doğrulama setinden seçilen 20 izin 9'u dönüşsüzdü; beklenen yaklaşık 2. Bunun şans eseri olma olasılığı yaklaşık 10.000'de bir. Ayrıntılı bakıldı:
   - Setin tamamında dönüşsüz iz payı %10,9, yani beklenen düzeyde.
   - Dönüşsüz izler iz numarasına bağlı değil: eğitim setinin 1.000'lik on bloğunda payların farkı şansla uyumlu (ki-kare 4,8; 9 serbestlik derecesi).
   - Seçimin başka tohumlarında 0 ve 3 çıktı.

   Sonuç: Üretecin değil, seçimin şansı. Şekil artık eğitim setinden çiziliyor; 20 izin 4'ü dönüşsüz.
9. **En fazla dönüş sayısı setler arasında farklı:** 10.000 izlik eğitim setinde bir izdeki en fazla dönüş 5, üç tane 1.000 izlik sette ise 6. Altı dönüşün olasılığı, 400.000 izlik bağımsız bir denemede %0,021 çıktı. Bu olasılıkla rastgele setlerin 14.500 izinde beklenen sayı 3,0; bulunan da 3. Dönüş sayılarının geri kalan dağılımı da bağımsız denemeyle uyuşuyor. Sonuç: şans.
10. **Test-A'da dönüşsüz iz payı %7,1:** Bu değer izin verilen sapmanın içinde, ama yaklaşık 3 standart hata aşağıda. Test seti dondurulduğu için değiştirilmedi; veri kartına yazıldı.
11. **Sonuç dosyaları depoya girmeyecekti:** `.gitignore` içindeki `data/` kuralı, kök klasördeki `data/` klasörüyle birlikte `results/data/` klasörünü de dışarıda bırakıyordu. Veri kartının şekilleri ve kontrol sonuçları bu yüzden GitHub'a gitmeyecekti. Kural `/data/` yapıldı; artık yalnızca kök klasördeki üretilmiş veriyi kapsıyor.

## Sonraki fazlar için notlar

- **Faz 2:**
  - **Test-D'de oturma süresi:** "İlk 10 adım" kuralı, T = 4 s'de 40 s eder. 20 s'yi korumak için 5 adım mı alınacak? Ölçüt tanımlarında (`docs/olcutler.md`) karar verilecek.
  - **İlk ölçüm:** İlk ölçüm t = T'de. Filtreler ilk iki ölçümden başlatılacak; t = 0'daki gerçek durum yalnızca kontrol içindir.
  - **Koşu kaydı:** `results/runs/` ve `results/LOG.md` altyapısı Faz 2'de kurulacak. `experiments/provenance.py` ve `data_pipeline.write_json` buna temel olabilir.
  - **Evre bazında ölçüm:** Değerlendirme kodu, verideki `phases` etiketlerini kullanacak.
- **Faz 3:** PyTorch için veri yükleyici Faz 3'te yazılacak. Alt kümeler `load_track_set(..., n_tracks=1000)` ile alınıyor.
- **Faz 5:**
  - **Hata eğrileri:** Dönüş başlangıcına hizalanmış hata eğrileri için dönüş tablosundaki `turns_first_step` ve `turns_last_step` hazır.
  - **30.000 izlik eğitim kümesi:** Gerekirse eğitim setinin tohumuyla üretilir; o zaman ilk 10.000 izi `train` ile aynı olur. Kümeler iç içe kalır, ama "ayrı setler" kontrolü bu küme için bir istisna ister.
- **Faz 6:** Sentetik ve gerçek dağılımların karşılaştırması için `summary.json` ve dağılım şekli kodu hazır.
- **Faz 7:** Bazı izler radara çok yakın geçiyor; eğitim setinde en yakın geçiş 48 m. Menzil + açı ölçümünde açı orada çok hızlı değişir. Ne yapılacağı (ör. en küçük menzil sınırı) Faz 7'de kararlaştırılacak.

## Bekleyenler

- OpenSky hesabı ve "Request Data Access" formu (proje sahibi).
- Hocaya sorulacaklar:
  - 10 Kasım sunumunun geri bildirimi
  - final teslim tarihi
  - rapor biçimi
  - final sunumunun süresi
  - kod teslimi isteniyor mu?
  - yapay zekâ araçlarıyla ilgili kural
