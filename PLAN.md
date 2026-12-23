# Proje planı: baştan sona

*2 Aralık 2026 · ELEC 642 · Kalman kazancını transformer ile öğrenerek manevra yapan uçak takibi*

Bu plan projeyi dokuz faza böler. Her fazın amacı, işleri, çıktıları ve "bitti" ölçütü var. Projeye 2 Aralık 2026'da başlandı. Sabit bir bitiş tarihi yok; fazlar sırayla ilerler ve her faz "bitti" ölçütü sağlanınca kapanır. Süreler yarı zamanlı çalışmaya göre (haftada 10–12 saat) tahmindir.

## Özet

| Faz | Konu | Tahmini süre | Kapsam |
|---|---|---|---|
| 0 | Hazırlık | 2–3 gün | Çekirdek |
| 1 | Sentetik veri seti | 1 hafta | Çekirdek |
| 2 | Klasik yöntemler ve değerlendirme altyapısı | 1 hafta | Çekirdek |
| 3 | Öğrenilen kazanç çerçevesi ve GRU'lu KalmanNet | 1 hafta | Çekirdek |
| 4 | Transformer tabanlı kazanç | 1 hafta | Çekirdek |
| 5 | Ana deneyler (RQ1, RQ2, RQ3) | 1 hafta | Çekirdek |
| 6 | Gerçek uçuş verisiyle test (ADS-B) | 3–5 gün | Çekirdek |
| 7 | Menzil + açı ölçümü (2. aşama) | 1–2 hafta | Çekirdek; isteğe bağlı 1D CNN ve ROS 2 demosu 4 Aralık'ta çıkarıldı (karar 21) |
| 8 | Rapor ve final sunumu | 1 hafta | Çekirdek |

Toplam tahmini süre 8–9 hafta.

## Veri stratejisi

Projenin verisi iki katmandan oluşur.

**1. Ana veri: sentetik (kendi simülatörümüz).** Eğitim, doğrulama ve ana test burada yapılır. Sebebi şu: Ağı eğitmek ve hatayı ölçmek için her adımda uçağın gerçek konumu kesin bilinmelidir. Gerçek radar verisinde bu bilgi yoktur. Simülasyon ayrıca istediğimiz kadar manevra örneği ve eğitimde görülmemiş koşullar üretmemizi sağlar. Literatürdeki KalmanNet ve KalmanFormer çalışmaları da ağırlıklı olarak böyle çalışır.

**2. Gerçekçilik kontrolü: gerçek uçuş rotaları (ADS-B).** Uçaklar GNSS ile ölçtükleri konumu ADS-B ile yayınlar. Bu konum, simüle ettiğimiz radar hatasından (250 m) çok daha doğrudur, bu yüzden "yaklaşık gerçek konum" olarak kullanılabilir. Gerçek rotaların üzerine aynı simüle radar gürültüsü eklenir ve sentetik veride eğitilmiş filtreler bu rotalarda test edilir. Böylece "ağ sadece simülatörü mü öğrendi?" sorusu cevaplanır.

### Gerçek veri kaynakları (2 Aralık 2026'da kontrol edildi)

| Kaynak | Ne sunuyor? | Erişim | Bu projede kullanımı |
|---|---|---|---|
| `traffic` kütüphanesinin örnek uçuşları | Birkaç hazır uçuş; ör. `belevingsvlucht` (Boeing 737 test uçuşu, yaklaşık 5 saat, 1 s örnekleme), `airbus_tree`, ölçüm uçuşları | `pip install traffic`; hesap gerekmez | İlk deneme ve işlem hattını kurmak için. Hemen başlanabilir. |
| adsb.lol açık arşivi | Tüm dünyanın günlük ADS-B kaydı; her uçak için günlük iz dosyası (sıkıştırılmış JSON) | GitHub'dan indirilir; başvuru gerekmez; ODbL 1.0 lisansı | Başvurusuz ana gerçek veri kaynağı. Günlük dosyalar büyük; bir günün bir bölgesi yeterli. |
| OpenSky Network tarihsel veritabanı (Trino) | 2013'ten beri durum vektörleri (konum, hız, yön, irtifa), saniyelik zaman damgası | Üniversite mensubu araştırmacılara başvuruyla; inceleme süresi belirsiz | En düzenli kaynak. Faz 0'da başvur; onay gelirse belirli bir havalimanı çevresinden uçuş seçmek kolaylaşır. |
| OpenSky REST API (canlı veri) | Canlı durum vektörleri; izler yalnızca son 30 gün ve seyrek noktalı | OAuth2 istemcisi; günlük kredi sınırı | Canlı demo için uygun; veri seti kurmak için uygun değil. |
| TartanAviation (Carnegie Mellon) | İki küçük havalimanı çevresinde 661 günlük ADS-B; 1 saniyeye enterpole; yerel x/y/z koordinatları | Açık indirme (betiklerle, parça parça) | Meydan turları olduğu için dönüş bakımından çok zengin. Uçaklar yavaş (küçük uçaklar), yani eğitim aralığının dışında; zor bir "dağılım dışı" test olarak isteğe bağlı. |

Öneri: `traffic` örnekleriyle işlem hattını kur, asıl gerçek veri testini adsb.lol ile yap, OpenSky onayı gelirse onu ekle.

### Veri yönetimi

- Veri setleri projenin içindeki `data/` klasöründe durur: `data/synthetic/` (sentetik setler), `data/real/raw/` (indirilen ham ADS-B dosyaları), `data/real/processed/` (temizlenmiş gerçek kesitler).
- `data/` ve eğitilmiş modeller (`checkpoints/`) GitHub'a gönderilmez. Sentetik veri sabit tohumla, tek komutla ve birebir aynı şekilde yeniden üretilir; depoda yalnızca veriyi üreten kod ve ayar dosyaları durur. Hazır veri paylaşmak gerekirse dosya GitHub Release olarak eklenir.
- Her set için `data/manifest.json` tutulur: tohum, ayar dosyası, iz sayısı, dosyanın SHA-256 özeti, üretildiği git commit'i.
- Test setleri üretildikten sonra dondurulur. İçerik değişecekse set yeni bir sürüm adı alır; eski sonuçlarla karıştırılmaz.
- Gerçek veride ham dosyalar depoya girmez. adsb.lol verisi ODbL lisanslıdır; işlenmiş kesitler yayımlanacaksa atıf ve aynı lisans gerekir (koşullar Faz 6'da doğrulanır). En basit yol: işlem hattı kodunu ve kullanılan gün/uçuş listesini yayımlamak.

## Kod mimarisi (SOLID)

Proje, tek seferlik betikler yerine düzgün klasör yapılı bir Python paketi olarak yazılır. SOLID, kodu parçalara ayırmanın beş kuralıdır. Buradaki amacı şu: Yeni bir filtre ya da ağ eklerken eski kodu değiştirmek gerekmesin.

**Klasör yapısı:**

```
transformer-kalman-gain/
  PLAN.md  README.md  CLAUDE.md  pyproject.toml  LICENSE
  configs/                ayar dosyaları (YAML): veri, filtre, eğitim, deney
  src/kalman_tracking/    projenin Python paketi
    models/               hareket ve ölçüm modelleri (CV, CT; konum, menzil + açı)
    simulation/           yörünge üreteci, radar, veri seti üretimi
    datasets/             veri seti okuma-yazma (npz), manifest, eğitim için yükleyici
    filters/              klasik filtreler: Kalman/EKF, IMM, başlatma
    learned/              öğrenilen kazanç: ortak filtre, öznitelikler, ağlar, eğitim
    evaluation/           ölçütler, evre maskeleri, bootstrap, çalışma süresi
    realdata/             ADS-B işlem hattı
    experiments/          ayar dosyasından nesne kurma, deney koşucuları
    visualization/        şekiller
  scripts/                ince komut satırı betikleri: veri üret, ayarla, eğit, değerlendir, çiz
    preliminary/          önerideki özgün betikler (Tablo 1, Şekil 1); olduğu gibi saklanır
  tests/                  birim ve regresyon testleri
  data/  checkpoints/     üretilen veri ve eğitilmiş modeller (git'e girmez)
  results/                tablolar, şekiller, koşu kayıtları
  docs/                   öneri, sunum, veri kartı, ölçüt tanımları
```

**Ana arayüzler** (arayüz: bir parçanın dışarıya verdiği söz; içi değişse de söz aynı kalır):

| Arayüz | Görevi | Uygulamaları |
|---|---|---|
| `MotionModel` | Durum bir adımda nasıl ilerler (F, Q) | CV, CT |
| `MeasurementModel` | Sensör neyi ölçer (h, H, R) | konum, menzil + açı |
| `TrajectoryGenerator` | Gerçek rotayı üretir | sabit senaryo, rastgele manevralar, ADS-B kesiti |
| `StateEstimator` | Ölçüm dizisinden durum tahmini üretir | Kalman/EKF, IMM, öğrenilen filtre |
| `GainNetwork` | Özniteliklerden kazanç düzeltmesi (ΔK) üretir | GRU, transformer |

**SOLID'in bu projedeki karşılığı:**

- **S, tek sorumluluk:** Her modül tek iş yapar. Veri üretimi, filtre, eğitim, ölçüm ve çizim ayrı yerlerdedir.
- **O, açık/kapalı:** Yeni filtre ya da ağ, yeni bir sınıf yazılıp kayıt listesine eklenerek gelir. Değerlendirme ve eğitim kodu değişmez.
- **L, yerine geçebilme:** Bütün filtreler aynı `StateEstimator` arayüzünü uygular. Değerlendirme kodu hangi filtrenin geldiğini bilmez; Kalman da transformer da aynı yoldan ölçülür.
- **I, küçük arayüzler:** Arayüzler dardır. Filtre simülatörün içini, ağ da filtrenin içini bilmez.
- **D, soyutlamaya bağlılık:** Deney kodu somut sınıflara değil arayüzlere bağlıdır. Somut nesneler YAML ayar dosyasından tek bir kurulum katmanında üretilir.

**Kod kuralları:**

- Kod, yorumlar ve dosya adları İngilizce; fonksiyonlarda tip ipuçları (type hints).
- Sayılar kodun içine gömülmez, ayar dosyasından gelir.
- Her modülün testi olur; `pytest` her commit'ten önce geçer. İsteğe bağlı: GitHub Actions ile her push'ta otomatik test.
- Rapora giren her sayı bir koşu kaydından gelir (bkz. "Deney düzeni").

## Deney düzeni ve test seti disiplini

- **Test setine bakma kuralı:** Bütün ayar ve model seçimi doğrulama setinde yapılır. Test-A, B, C ve D yalnızca Faz 5'te, her yöntem için bir kez çalıştırılır. Sebep: Bir sonuç test setinde tutana kadar ayar değiştirmek, test setinde ayar yapmak demektir ve yöntemi olduğundan iyi gösterir. Faz 2–4'ün "bitti" ölçütleri bu yüzden doğrulama setinde ölçülür.
- **Test-E istisnası:** Test-E, önerideki bilinen 180° senaryosudur ve geliştirme sırasında da bakılır. Raporda bu belirtilir; model seçimi yine yalnızca doğrulama setiyle yapılır.
- **Koşu kaydı:** Her eğitim ve değerlendirme koşusu `results/runs/<tarih>_<ad>/` altına şunları yazar: kullanılan ayar dosyası, tohum, git commit'i, ölçütler (JSON), varsa eğitim eğrisi.
- **Sonuç günlüğü:** `results/LOG.md`; her koşu için bir satır (ne denendi, ne çıktı).
- **Tohumlar:** Veri üretimi, ağ başlangıcı ve eğitim sırası için ayrı ayrı sabitlenir.
- **Faz kontrolü:** Her faz bitince o fazın bitti ölçütleri tek tek denetlenir (testler, sayılar, belgeler) ve sonuç faz notuna yazılır. Bütün fazlar bitince genel bir son kontrol yapılır (bkz. Faz 8).
- **Faz kapanışı:** Faz bitince kısa bir Türkçe özet yazılır (`docs/notlar/faz-N.md`): ne yapıldı, neden, ne çıktı. Sonra değişiklikler `main` dalına commit'lenir, git etiketi atılır (ör. `faz-1`) ve GitHub'a gönderilir. Bu notlar final sunumunun ve soru-cevap hazırlığının temeli olur.

## Faz 0 — Hazırlık (2–3 gün)

**Amaç:** Çalışma ortamını kurmak.

**İşler:**
- Git deposu ve Python ortamı: Python 3.12+ (sabitlenen numpy ve scipy sürümleri 3.12 istiyor), numpy, scipy, matplotlib, PyTorch, pyyaml, pytest. Gerçek veri için sonradan: traffic, pyproj, pandas.
- OpenSky hesabı aç ve "Request Data Access" formunu üniversite e-postasıyla doldur (cevap gecikebilir, o yüzden şimdi).
- Ön simülasyonu çalıştır; Tablo 1 sayılarının çıktığını doğrula ve bunu ilk otomatik test yap.
- Sanal ortam (`.venv`) kur ve paket sürümlerini `pyproject.toml` içinde sabitle. Bu bilgisayarda Python 3.12 ve NVIDIA RTX 4050 (6 GB) var; PyTorch'un CUDA sürümü kurulur.
- Paket iskeletini kur ("Kod mimarisi" bölümündeki yapı). Ön simülasyonun parçalarını bu yapıya taşı: yörünge üreteci, Kalman filtresi, IMM, evre ölçütleri.
- Regresyon testi yaz: Yeni kod Tablo 1'in dokuz sayısını, 1.777 m tepe hatayı ve 78 s toparlanma süresini birebir veriyor. Özgün betikler `scripts/preliminary/` altında saklanır.
- README ve CLAUDE.md'yi güncelle: yeni klasör yapısı ve bu plana bağlantı. CLAUDE.md'deki eski 8 haftalık plan bu planla değiştirilir.
- Depoya MIT lisansı ekle (`LICENSE`).
- `traffic` kütüphanesinin Windows'ta kurulup kurulmadığını dene (Faz 6 için erken uyarı).
- Durum (2 Aralık): Bu fazın işleri yapıldı; kontrol sonuçları `docs/notlar/faz-0.md` dosyasında. Bekleyen: OpenSky başvurusu.
- Durum (3 Aralık): OpenSky hesabı açıldı. Veri erişimi Faz 6'da denetlenecek; hesaba girişi proje sahibi yapar.

**Bitti ölçütü:** `pytest` geçiyor; ön simülasyon 111 / 1.226 / 1.009 m sonuçlarını veriyor; OpenSky başvurusu gönderildi. Paket iskeleti kurulu; ortam README'deki adımlarla sıfırdan kurulabiliyor.

## Faz 1 — Sentetik veri seti (1 hafta)

**Amaç:** Kaliteli, belgelenmiş ve yeniden üretilebilir bir veri seti.

**Simülatör:**
- Her iz 150 adım (300 s), T = 2 s. Gerçek yörünge her bölümde kesin formülle hesaplanır (düz bölüm bir doğru parçası, dönüş bir çember yayıdır) ve 2 s'de bir örneklenir. Küçük adımlı sayısal hesap yalnızca bağımsız kontrol için kullanılır.
- Her iz, rastgele uzunlukta düz bölümler ve koordineli dönüşlerden oluşur. Başlangıç yönü 0–360° arasında rastgele; dönüş yönü sola ya da sağa.
- Hedef, manevra yapan genel bir hava aracıdır (yalnızca yolcu uçağı değil).
- Hız iz başına 100–250 m/s arasından seçilir. Dönüş hızı her dönüş için 1–5 °/s arasından seçilir; dönüş süresi 10–60 s.
- Fizik sınırı: Yanal ivme (hız × dönüş hızı) eğitim, doğrulama ve Test-A'da en çok 2 g (yaklaşık 20 m/s²) olur; sınırı aşan hız–dönüş hızı çiftleri yeniden seçilir. Test-B'de sınır 3 g'dir.
- Adımların yaklaşık %30–40'ı dönüş olacak şekilde ayarlanır; hiç dönüş içermeyen izler de bulunur (yaklaşık %10).
- Radar ölçümü: gerçek konum + eksen başına σ = 250 m Gauss gürültüsü.
- Koordinat çerçevesi: Radar orijindedir. Her izin başlangıç konumu radardan 20–150 km uzakta rastgele seçilir. 1. aşamada (konum ölçümü) bunun etkisi yoktur; ama aynı izler 2. aşamada (menzil + açı, Faz 7) yeniden kullanılabilir.
- Oturma süresi: İlk dönüş en erken 30. saniyede başlar, böylece filtreler oturmadan manevra gelmez. İlk 10 adım (20 s) bütün yöntemlerde ölçütlere girmez.

**Her adım için saklanacaklar:** gerçek konum ve hız, gürültülü ölçüm, o andaki dönüş hızı ve evre etiketi (düz / dönüşte / dönüşten sonraki ilk 30 s). Evre etiketi, hatayı evre bazında ölçmek için şart.

- Her iz için ayrıca bölüm tablosu saklanır: her dönüşün başlangıç ve bitiş adımı, dönüş hızı ve yönü. Faz 5'te hata eğrilerini dönüş başlangıcına hizalamak için gerekir.
- Eğitim ölçümleri veri setinde sabit saklanır; gürültü her epokta (eğitim verisinin üzerinden bir tam geçiş) yeniden üretilmez. Yoksa "kaç iz gerekiyor?" sorusunun (RQ3) cevabı bulanır. Gürültüyü her epokta yenilemek ayrı bir ek deneydir.

**Bölümler (hepsi ayrı rastgele tohumla; yalnızca 30.000 izlik eğitim seti, 10.000 izlik setin tohumunu bilerek paylaşır):**

| Set | İz sayısı | İçerik |
|---|---|---|
| Eğitim | 10.000 (alt kümeler: 1.000 ve 3.000) | Dönüş hızı 1–5 °/s, σ = 250 m |
| Eğitim, 30.000 iz (3 Aralık'ta eklendi) | 30.000; ilk 10.000 izi yukarıdaki eğitim setidir | Eğitim setiyle aynı ayarlar |
| Doğrulama | 1.000 | Eğitimle aynı dağılım |
| Test-A (ana) | 1.000 | Eğitimle aynı dağılım |
| Test-B (hızlı dönüş) | 1.000 | Dönüş hızı 5–8 °/s (eğitimde yok), yanal ivme en çok 3 g |
| Test-C (gürültü) | 2 × 500 | σ = 125 m ve σ = 500 m |
| Test-D (seyrek ölçüm) | 500 | T = 4 s |
| Test-E (sabit senaryo) | 300 | Ön simülasyondaki 180° dönüş; önerideki Tablo 1 ile doğrudan karşılaştırma için |

Eğitim seti 3 Aralık'ta 30.000 ize büyütüldü (bkz. Faz 3, "Eğitim verisi", ve "Öneriden sapmalar"). Yeni set eskisinin tohumunu kullanır; her izin rastgele akışı yalnızca tohuma ve izin sırasına bağlı olduğu için ilk 10.000 izi eski setin aynısıdır. Veri kontrolü bunu bayt bayt denetler.

**Kalite kontrolleri:**
- Dağılım grafikleri: hız, dönüş hızı, dönüş süresi, dönüş oranı, başlangıç yönü.
- Fizik kontrolü: Hiçbir dönüşte yanal ivme sınırı (2 g; Test-B'de 3 g) aşılmıyor. Yanal ivmenin dağılım grafiği veri kartına eklenir.
- Ölçüm gürültüsünün ortalaması ve standart sapması beklenen değerlerde mi?
- Setler arasında aynı tohum ya da aynı iz yok.
- Rastgele 20 izin çizimi gözle kontrol edilir.
- Aynı tohumla iki kez üretim birebir aynı dosyayı veriyor.
- Hız ile dönüş hızının birlikte dağılımı çizilir: 2 g sınırının hangi köşeyi kestiği görülür (250 m/s'de en çok yaklaşık 4,5 °/s; 5 °/s'de en çok yaklaşık 225 m/s).

**Simülatörün doğrulanması** (yanlış simülasyon yanlış sonuç verir; bu yüzden veri üretilmeden önce yapılır):
- Bağımsız ikinci hesap: Aynı izler 0,01 s'lik adımlarla sayısal olarak yeniden üretilir; her adımda, adımın ortasındaki yön kullanılır (orta nokta yöntemi). İki sonuç arasındaki fark 1 cm'nin altında olmalı. Basit sayısal hesap bu iş için yetmez: 2 Aralık'taki ölçümde tek bir dönüşte 0,1 s adımla 25 m'ye, 0,01 s adımla 2,5 m'ye varan kayma verdi; orta nokta yöntemi 0,01 s adımla 1 mm'nin altında kaldı.
- Geometri kontrolleri: Hız büyüklüğü dönüşte de sabit kalır; dönüş yarıçapı = hız / dönüş hızı; toplam yön değişimi = dönüş hızı × süre; 360°'lik tam dönüş başladığı noktaya geri gelir.
- Bilinen senaryo: Simülatör ön simülasyondaki 180° dönüşü üretir. Ön simülasyonun rotası basit sayısal hesapla üretildiği için kesin rotadan en çok 1,1 m ayrılır (2 Aralık'ta ölçüldü). Tablo 1'in dokuz sayısı, 1.777 m tepe hata ve 78 s toparlanma süresi kesin rotayla da aynı çıkar; test bunu denetler.
- Eşleşen model testi: Gerçekten CV modeliyle (bilinen Q ve R ile) üretilmiş küçük bir kontrol setinde Kalman filtresi en iyi filtredir. Filtrenin ölçülen hatası, kendi hesapladığı belirsizlikle uyuşmalı. Uyuşmuyorsa simülatörde, filtrede ya da ölçüm kodunda hata vardır.
- Birim ve işaret kontrolleri: derece–radyan dönüşümü, sola ve sağa dönüşün yönü, eksenlerin sırası (doğu, kuzey).
- Gürültünün bağımsızlığı: Ölçüm hataları eksenler arasında ve adımlar arasında ilişkisiz.
- Etiket kontrolü: Evre etiketleri bölüm tablosuyla tutarlı.
- Bilinen sadeleştirmeler veri kartına yazılır: Dönüş hızı anında değişir, hız sabittir, hareket iki boyutludur, rüzgâr yoktur. Bunların etkisini gerçek uçuş testi (Faz 6) ölçer.

**Çıktılar:** `src/kalman_tracking/simulation/`, `data/synthetic/*.npz`, `docs/veri_karti.md` (veri setinin nasıl üretildiği, dağılımlar, sınırlamalar), dağılım şekilleri. `data/manifest.json`; üretim komutu `scripts/generate_data.py`.

**Durum (3 Aralık):** Bu fazın işleri yapıldı: 8 set üretildi ve bütün kontroller geçti. Hız iz başına sabit olduğu için yanal ivme sınırında yeniden seçilen, dönüş hızıdır. Veri kartı `docs/veri_karti.md`, kontrol sonuçları `docs/notlar/faz-1.md` dosyasında.

Bu bölüm v1 verisini anlatır. 4 Aralık'ta zamanlaması değişen v2 verisi Faz 4'te üretilir (karar 17): dönüş süreleri, ilk dönüşün zamanı ve hiç dönmeyen izler v2'de farklıdır.

**Bitti ölçütü:** Bütün kontroller geçiyor; veri kartı yazıldı; veri tek komutla yeniden üretilebiliyor.

## Faz 2 — Klasik yöntemler ve değerlendirme altyapısı (1 hafta)

**Amaç:** Güçlü ve adil ayarlanmış taban yöntemler; bütün yöntemler için ortak ölçüm kodu.

**İşler:**
- Kalman filtresi (CV modeli). q değeri doğrulama setinde aranır; raporda üç sürüm yer alır: düşük q, yüksek q ve doğrulamada en iyi q.
- IMM: bir CV modu + sola ve sağa koordineli dönüş (CT) modları. Mod sayısı, dönüş hızları, geçiş olasılıkları ve q değerleri doğrulama setinde aranır. Önerideki ön IMM (iki CV modu) de karşılaştırma için kalır.
- Başlatma: Bütün filtreler ilk iki ölçümden başlatılır (konum = ölçüm, hız = iki ölçümün farkı / T). Ön simülasyon gerçek durumdan başlatıyordu; bu gerçekçi değil ve yöntemler arasında haksızlığa yol açabilir.
- Değerlendirme modülü: evre bazında konum RMSE'si, tepe hata, toparlanma süresi, adım başına çalışma süresi. Sonuçlar tablo (CSV) ve şekil olarak kaydedilir.
- Güven aralıkları: İzler üzerinde bootstrap ile %95 aralık; yöntemler aynı izlerde eşleştirilmiş olarak karşılaştırılır.
- Doğrulama: Kendi Kalman filtremizin çıktısı FilterPy ile karşılaştırılır; ön simülasyon sayıları yeniden üretilir.
- Başlatmanın belirsizliği (kovaryansı) da iki ölçümden hesaplanır: eksen başına konum σ², hız 2σ²/T², ikisinin ortak terimi σ²/T.
- Tablo 1 notu: Test-E yeni başlatma kuralıyla koşulur, bu yüzden sayılar Tablo 1'den biraz farklı çıkabilir. Faz 0'daki regresyon testi eski başlatmayla (gerçek durumdan) Tablo 1'i birebir üretmeye devam eder; raporda fark açıklanır.
- IMM birim testi: Modları birbirinin aynısı olan IMM, tek Kalman filtresiyle aynı sonucu verir.
- Üst sınır referansı (isteğe bağlı): Her adımda gerçek dönüş hızını bilen bir CT filtresi. Gerçekte kullanılamaz; "en iyi ihtimalle ne kadar iyi olunabilir?" sorusuna cevap verir ve öğrenilen filtrelerin bu sınıra ne kadar yaklaştığını gösterir. (4 Aralık'ta Faz 5'e alındı, karar 20.)
- Tutarlılık kontrolü (isteğe bağlı): Klasik filtrelerde NEES. NEES, filtrenin kendi hesapladığı belirsizliğin gerçek hatayla uyumunu ölçer; ayarın sağlıklı olup olmadığını gösterir.

**Ölçüt tanımları** (deneylerden önce `docs/olcutler.md` dosyasına yazılır):
- Konum hatası: tahmin edilen konum ile gerçek konum arasındaki uzaklık. RMSE: hataların karelerinin ortalamasının karekökü.
- Genel RMSE: oturma süresi dışındaki bütün adımlar. Evre RMSE'si: düz / dönüşte / dönüşten sonraki ilk 30 s; etiketler veri setinden gelir.
- Birincil ölçüt: Test-A'da genel RMSE ve dönüş evresi RMSE'si. Diğer ölçütler destekleyicidir.
- Tepe hata ve toparlanma süresi sabit senaryoda (Test-E) ölçülür: 300 koşunun adım adım RMSE eğrisi üzerinden. Rastgele izlerde bunların yerine dönüş başlangıcına ve bitişine hizalanmış RMSE eğrileri çizilir.
- Toparlanma süresi: Dönüş bittikten sonra RMSE eğrisinin eşiğin altına indiği ve art arda 3 adım altında kaldığı ilk an. Eşik bütün yöntemler için aynıdır: doğrulamada en iyi q'lu Kalman filtresinin dönüş öncesi RMSE'sinin 1,5 katı. Ön simülasyonda eşik her filtrenin kendi hatasına göreydi; gürültülü filtre gevşek eşik alıyordu ve süreler karşılaştırılamıyordu.
- Çalışma süresi: adım başına süre; tek iz, işlemcide, ısınma koşularından sonra ortanca değer.

**Çıktılar:** `src/kalman_tracking/filters/`, `src/kalman_tracking/evaluation/`, `docs/olcutler.md`, taban yöntemler tablosu (doğrulama seti ve Test-E).

**Durum (3 Aralık):** Bu fazın işleri yapıldı; isteğe bağlı üst sınır referansı yapılmadı. Ayarlar doğrulama setinde arandı. Kalman filtresinde en iyi σa 11,6 m/s². IMM'de 3, 5 ve 7 modlu bankalar arandı; en iyisi 7 mod. Doğrulamada genel RMSE: 7 modlu IMM 188 m, düşük q'lu Kalman filtresi 1.485 m, yüksek q'lu 260 m. Taban tablosu `results/runs/2026-12-03_baselines_2`, kontrol sonuçları `docs/notlar/faz-2.md` dosyasında.

**Bitti ölçütü:** Ayarlı IMM, doğrulama setinde hem düşük hem yüksek q'lu Kalman filtresinden genel RMSE'de iyi; sonuçlar tek komutla üretiliyor.

## Faz 3 — Öğrenilen kazanç çerçevesi ve GRU'lu KalmanNet (1 hafta)

**Amaç:** GRU, transformer ve CNN'in takılabildiği ortak bir filtre ve eğitim kodu; ilk öğrenilen taban yöntem.

**Tasarım:**
- Filtre: tahmin CV modeliyle; güncelleme x̂ = x̂⁻ + K (z − H x̂⁻). K (4×2 matris) ağdan gelir.
- Girdi öznitelikleri (KalmanNet'teki gibi): inovasyon, ardışık ölçüm farkı, ardışık durum tahmini farkı, son güncelleme miktarı. Hepsi ölçeklenir (ör. konum farkları σ'ya bölünür); ağ mutlak konumu görmez, böylece konumdan bağımsız çalışır.
- Kazanç çıktısı: Ağ kazancı sıfırdan üretmek yerine, sabit bir Kalman kazancına düzeltme öğrenir (K = K₀ + ΔK; son katman sıfırla başlatılır). Böylece eğitimin başında filtre zaten düzgün bir Kalman filtresi gibi davranır. Orijinal KalmanNet kazancı doğrudan üretir; bu değişiklik kararsız eğitime karşı önlemdir, raporda belirtilir ve etkisi Faz 5'teki ek analizde gösterilir.
- Kayıp: konum için ortalama karesel hata (isteğe bağlı küçük bir hız terimi).
- Eğitim: Adam, öğrenme hızı 1e-3 civarı, gradyan kırpma, parti boyutu 32–64, doğrulama kaybına göre erken durdurma. İzler önce kısa parçalarla (ör. 50 adım), sonra tam uzunlukta kullanılır.
- Erken durdurma ayrıntısı (3 Aralık): Doğrulama hatası durdukça öğrenme hızı yarıya iner; 20 epok iyileşme olmazsa eğitim biter. 30.000 izlik aramadan itibaren 0,1 m'den küçük iyileşme "iyileşme" sayılmaz. Sebep: 10.000 izlik aramada bazı eğitimler epok başına 0,01 m kazançla uzayıp gitti. Saklanan ağırlıklar yine en düşük doğrulama hatasının ağırlıklarıdır.
- Her model 3 farklı tohumla eğitilir; raporda ortalama ve yayılım verilir.
- Ezberleme ölçümü (3 Aralık'ta proje sahibinin isteğiyle eklendi): Her eğitimde RMSE hem eğitim hem doğrulama izlerinde, eğitimden önce ve sonra hesaplanır. İki set arasındaki farkın eğitim boyunca büyümesi "ezberleme" olarak raporlanır. Seçim yine doğrulama RMSE'siyle yapılır (tanım: `docs/olcutler.md`).
- Eğitim verisi (3 Aralık'ta proje sahibinin kararıyla değişti): GRU ve transformer 30.000 izle eğitilir. Bu iz sayısı öneride 10.000'di. Sebep: 10.000 izlik ayar aramasında ağ büyüdükçe hem doğrulama hatası düştü hem de ezberleme arttı. Bu, daha çok verinin işe yarayabileceğine işaret ediyor. 10.000 izlik arama kayıt olarak kalır; ayar araması aynı 8 ayarla 30.000 izde yeniden yapılır.
- K₀'ın seçimi: doğrulamada en iyi q'lu Kalman filtresinin oturmuş (durağan) kazancı. Seçimde yalnızca doğrulama seti kullanılır.
- Ölçekleme kuralı: Öznitelikler eğitimdeki σ = 250 m ile ölçeklenir. Test setinde gerçek gürültü farklı olsa da (Test-C) ağ bunu bilmez; klasik filtreler de R'yi 250 m'ye göre tutar.
- Adlandırma: Bu çerçevedeki GRU, orijinal KalmanNet'in birebir kopyası değildir (K₀ + ΔK ve ölçekleme farklı). Raporda "KalmanNet tarzı GRU" denir. İsteğe bağlı: resmi KalmanNet kodunu aynı veride bir kez koşup sonucu yanına koymak.

**Hesap bütçesi** (fazın ilk işi): Öğrenilen filtre adım adım ilerler; her adımın özniteliği bir önceki tahmine bağlıdır. Bu yüzden ağ zaman boyunca paralel çalışamaz, 150 adım sırayla hesaplanır. Önce tek epok süresi işlemcide ve GPU'da ölçülür. Planlanan 30–40 eğitim koşusu bu süreyle çarpılır; toplam bir haftayı aşıyorsa ayar araması ya da tohum sayısı küçültülür.
Ölçüm (3 Aralık, `results/runs/2026-12-03_compute_budget`): 10.000 izlik bir epok GPU'da 45 s, işlemcide 3 iş parçacığıyla 25 s; üç eğitim aynı anda koşunca her biri 33 s. Bu küçük ağlarda GPU işlemciden yavaş çıktı. Bu yüzden eğitimler işlemcide koşuyor, ayar aramasında üçü aynı anda. 30.000 izle, üç eğitim aynı anda, tam iz aşamasında bir epok (ortanca) 1 katmanlı ağlarda 73–101 s, 2 katmanlılarda 95–160 s. 30.000 izlik arama 6 saat 35 dakika sürdü.

**Önce küçük kontroller:**
1. Ağ kapalıyken (ΔK = 0) sonuç, sabit kazançlı Kalman filtresiyle aynı mı?
2. Ağ, 16 izlik çok küçük bir kümeyi ezberleyebiliyor mu? (Eğitim kodunun çalıştığını gösterir.)
3. Hiç dönüş olmayan veride eğitilince düşük q'lu Kalman filtresine yaklaşıyor mu?
4. Geri yayılım zincirin tamamında akıyor mu? (Gradyanlar sonlu ve sıfırdan farklı.)
5. Parti hâlinde koşu ile izleri tek tek koşmak aynı sonucu veriyor mu?
6. Aynı tohumla iki eğitim aynı kayıp eğrisini veriyor mu?

**Çıktılar:** `src/kalman_tracking/learned/` (ortak filtre, GRU ağı), `scripts/train.py`, eğitim eğrileri, kaydedilmiş modeller. Her model; ağırlıkları, ayar dosyası ve tohumuyla `checkpoints/` altına yazılır.

**Durum (4 Aralık):** Bu fazın işleri yapıldı; isteğe bağlı resmi KalmanNet kodu koşulmadı. 30.000 izlik aramada seçilen ayar: 128 gizli birim, 1 katman, öğrenme hızı 0,001. Üç tohumun doğrulamada genel RMSE'si 168,2–168,5 m; "KF, best q" 234 m, 7 modlu IMM 188 m. Test-E'nin dönüşünde ise GRU geride kaldı (264–307 m; IMM 198 m). Sebebi dönüş zamanı taramasıyla bulundu: Ağ, eğitim verisinde ilk dönüşün izin 30. ile 60. saniyeleri arasında gelmesini öğrenmiş. Veri bu yüzden Faz 4'ün başında düzeltilecek (karar 16). Kontrol sonuçları `docs/notlar/faz-3.md` dosyasında.

**Bitti ölçütü:** GRU'lu KalmanNet doğrulama setinde, doğrulamada en iyi q'lu Kalman filtresini geçiyor; eğitim üç tohumda da kararlı.

## Faz 4 — Transformer tabanlı kazanç (1 hafta)

**Amaç:** Projenin ana yöntemi.

**İlk iş: veri v2 (4 Aralık'ta eklendi, karar 16).** Faz 3'te GRU, eğitim verisinin zamanlamasını öğrendi: İlk dönüş izin 30. ile 60. saniyeleri arasında başlıyor; ilk 60 saniyede dönmeyen iz hiç dönmüyor. Bu yüzden Test-E'deki geç dönüşte geride kaldı. Transformer'dan önce sırasıyla:
1. Yeni veri tasarımı: Düz bölümlerin ve dönüşlerin zamanlaması, dönüşün ne zaman geleceğini ele vermemeli. Tasarım uygulanmadan önce proje sahibinin onayına sunulur. **4 Aralık'ta onaylandı (karar 17):**
   - Hafızasız zamanlama: Düz bölümlerin ve dönüşlerin süresi üstel dağılımdan çekilir; ortalama düz bölüm 65 s, ortalama dönüş 35 s. Uçak ne kadar süredir düz uçarsa uçsun, sonraki 2 saniyede dönmeye başlama olasılığı hep yaklaşık %3'tür. Dönüşün bitme olasılığı da dönüşün ne kadar sürdüğüne bağlı değildir.
   - İz, uçuşun rastgele bir anında başlar: izlerin yaklaşık %35'i bir dönüşün ortasında başlar. Hiç dönmeyen iz türü (v1'de %10) kalkar.
   - v1 ile aynı kalanlar: hız, dönüş hızı, 2 g sınırı, iz süresi, radar, set boyutları ve Test-B, C, D'yi farklı kılan ayarlar. Test-E aynen kalır. Dönüşteki adımların payı v1'deki gibi yaklaşık %35.
   - Yeni tohumlar 201–207. v2'nin ayarları `configs/datasets_v2.yaml` dosyasında. v1'in ayarları `configs/datasets.yaml` dosyasında olduğu gibi kalır; Faz 1–3 kayıtları v1 ile yeniden üretilebilir.
2. Rastgele setler yeni bir sürüm adıyla (v2) üretilir ve Faz 1'in kontrollerinden geçer; veri kartı güncellenir. v1 setleri donmuş; olduğu gibi kalır. v2'ye özel kontroller: Dönüşün başlama ve bitme olasılığı geçen süreye bağlı değil (hem bölümün başından hem izin başından sayılınca); ortalama süreler ayardaki değerlerde; dönüşte başlayan izlerin payı beklenen değerde. **4 Aralık'ta yapıldı:** 9 set üretildi; 82 kontrolün hepsi geçti. Veri kartında "Sürüm v2" bölümü; v1'in denetimi de yeni kodla yeniden geçti.
3. Kalman filtresi ve IMM'in ayarları v2 doğrulama setinde yeniden aranır. **4 Aralık'ta yapıldı** (`results/runs/2026-12-04_tuning_v2`): En iyi q yine σa 11,6 (doğrulamada genel RMSE 232 m); seçilen IMM yine 7 modlu (182 m). IMM'in üç ayarı ızgaranın ucunda: CV gürültüsü 0,002 ve CT gürültüsü 0,5 m/s² (alt uç), düz uçuşta ortalama kalış 160 s (üst uç). Uçtan bir adım içeride genel RMSE CV'de değişmiyor, CT gürültüsünde 0,24 m, kalış süresinde 0,9 m kötüleşiyor (`imm_neighbours.csv`); ızgarayı genişletmenin kazancı 1 m'nin altında görünüyor. Izgara Faz 2'deki gibi kaldı; sınırlama olarak raporlanır.
4. GRU araması (aynı 8 ayar) ve seçilen ayarın üç tohumu v2'de yeniden eğitilir.
5. Öğrenilen her model, doğrulama seti ve Test-E'nin yanında dönüş zamanı taramasıyla da ölçülür (Faz 3'teki tarama). **Başarı ölçütü (4 Aralık'ta, eğitimden önce yazıldı):** v2'de eğitilen her GRU tohumunda, taramadaki en kötü dönüş RMSE'si en iyisinden en çok %5 fazladır. v1'de bu fark %51–77 idi; Kalman filtresi ve IMM'de yaklaşık %1.

**Tasarım:**
- Aynı filtre, aynı öznitelikler, aynı eğitim kodu, aynı eğitim verisi (v2, 30.000 iz); yalnızca ağ değişir.
- Girdi: son L adımın öznitelikleri (başlangıç L = 16; izin başında eksik adımlar maskelenir).
- Ağ: doğrusal gömme + konum kodlaması, 2 katmanlı kodlayıcı, 2–4 dikkat başlığı, model boyutu 32–64. Son adımın çıktısından ΔK üretilir. Yalnızca geçmiş adımlar kullanılır (nedensel).
- Adil karşılaştırma: GRU ile yakın parametre sayısı ve aynı ayar arama bütçesi (ör. her model için en çok 8 ayar denemesi).
- Küçük arama: L ∈ {8, 16, 32}, model boyutu ∈ {32, 64}, katman ∈ {1, 2}; seçim doğrulama setinde.
- Pencere, son L adımın özniteliklerini tutan bir bellektir; ağ her adımda yalnızca bu pencereyi görür. Eğitim ve test aynı kod yolunu kullanır; böylece eğitimde çalışıp testte bozulan bir fark oluşmaz.

**Analiz:**
- Kazancın zaman içindeki değişimi: Dönüş başlayınca kazanç yükseliyor mu? (Raporun ana şekli.)
- Dikkat ağırlıkları: Ağ dönüş sırasında hangi geçmiş adımlara bakıyor?

**Çıktılar:** Transformer ağı, seçilmiş ayarlar, ilk karşılaştırma tablosu, kazanç ve dikkat şekilleri.

**Durum (6 Aralık):** Bu fazın işleri yapıldı. GRU v2'de yeniden arandı ve eğitildi; seçilen ayar yine 128 gizli birim, 1 katman. Dönüş zamanı ölçütü geçti: GRU tohumlarında yayılım %1,5–2,6 (v1'de %51–77). Transformer araması L = 32, model boyutu 64, 2 katmanı seçti (105.608 parametre; GRU 118.280). Doğrulamada genel RMSE: transformer 168,2–169,7 m, GRU 167,4–167,8 m, 7 modlu IMM 182 m, "KF, best q" 232 m. Transformer her tohumda IMM'i 12–13 m geçiyor, aynı tohumlu GRU'nun 1–2 m gerisinde. Test-E'de transformer 148–149 m, GRU 145–147 m, IMM 164 m; dönüşte 182–183, 181–183 ve 203 m. Taramada transformer tohumlarının yayılımı %2,7–3,6. Kazanç, dönüş başlayınca iki ağda da yükseliyor; transformer dönüşte en yeni adıma daha çok bakıyor. Kontrol sonuçları `docs/notlar/faz-4.md` dosyasında.

**Bitti ölçütü:** Veri v2 kontrollerden geçti; klasik yöntemler v2'de yeniden ayarlandı, GRU yeniden eğitildi. Transformer'lı filtre üç tohumda eğitildi; doğrulama seti, Test-E ve dönüş zamanı taraması sonuçları tabloda.

## Faz 5 — Ana deneyler (1 hafta)

**Amaç:** Üç araştırma sorusunu cevaplayan tablolar ve şekiller.

- **RQ1, başarım:** Bütün yöntemler Test-A ve Test-E'de. Tablo: evre bazında RMSE, tepe hata, toparlanma süresi, çalışma süresi. Şekil: dönüş başlangıcına hizalanmış zaman–hata eğrileri.
- **RQ2, genelleme:** Test-B (hızlı dönüş), Test-C (gürültü), Test-D (seyrek ölçüm). Klasik filtreler eğitim koşullarındaki ayarlarıyla kalır; öğrenilen filtreler yeniden eğitilmez. Şekil: dönüş hızına göre hata.
- **RQ3, veri ihtiyacı:** Transformer ve KalmanNet 1.000, 3.000, 10.000, 30.000 ve 60.000 izle eğitilir (her biri 3 tohum, v2 verisi). 30.000 izlik eğitimler Faz 4'teki ana modellerdir; yeni eğitim sayısı 24'tür. Küçük kümeler büyük setlerin ilk izleridir: 60.000 izlik setin ilk 30.000 izi ana eğitim seti `train_30k`'nın, onun ilk 10.000 izi de `train`'in aynısıdır. Şekil: eğitim izi sayısına göre test hatası. Her eğitimin ezberleme değeri de verilir; eğitim izi azaldıkça büyümesi beklenir.
- **Daha fazla veri (4 Aralık, karar 19):** 30.000 izlik set 3 Aralık'ta eklendi ve ana eğitim seti oldu. 60.000 izlik set (`train_60k`, v2) Faz 5'te üretilir ve Faz 1'in kontrollerinden geçer; ilk 30.000 izinin `train_30k` ile bayt bayt aynı olduğu da denetlenir. Ayar aramaları 30.000 izde yapıldığı gibi kalır; 60.000 izle seçilmiş ayarlar eğitilir. Ana tablolarda (RQ1, RQ2) her öğrenilen yöntem, üç tohumunun ortalama doğrulama RMSE'si daha düşük olan boyutla (30.000 ya da 60.000 iz) yer alır; iki boyutun sonuçları RQ3'te yan yana verilir. Bir 60.000 izlik eğitim, 30.000 izlik eğitimin yaklaşık iki katı sürer. Hata 60.000 izde de belirgin düşüyorsa daha büyük bir set yine önce proje sahibine sorulur.
- **Üst sınır referansı (4 Aralık, karar 20):** Her izin gerçek manevra çizelgesini (dönüşlerin başlama ve bitme anları, dönüş hızları) bilen bir Kalman filtresi; Faz 2'de isteğe bağlı bırakılmıştı. Gerçekte kullanılamaz: Bu ölçümlerle ulaşılabilecek en düşük hatayı yaklaşık gösterir. Dönüşler ölçüm anlarının arasında başlayıp bittiği için, böyle bir aralıkta tahmin adımı iki parçayı (düz ve dönüş) ayrı ayrı, kesin formülle ilerletir (Faz 2 notu). Süreç gürültüsü öteki yöntemler gibi doğrulama setinde seçilir; eğitim gerektirmez. Tablolarda yarışan yöntemlerden ayrı bir satırda yer alır. Her yöntem için "açığın kapanan payı" da verilir: En iyi q'lu Kalman filtresiyle bu sınır arasındaki farkın ne kadarını kapattığı. Test-C ve Test-D'de neyi bildiği analiz planında, test setlerine bakmadan yazılır.
- **Ek analiz:** Pencere uzunluğu L'nin etkisi; "düzeltme öğrenme" (K₀ + ΔK) açık ve kapalıyken fark.
- Analiz planı test setlerine bakmadan önce yazılır: birincil ölçüt, karşılaştırılacak yöntem çiftleri, tablo ve şekil listesi. Böylece sonuç çıktıktan sonra işe yarayan ölçütü seçme riski kalmaz. Plan 6 Aralık'ta yazıldı: `docs/analiz_plani.md` (karşılaştırma kuralı, üst sınırın bildikleri, karar 19'un seçimi, hata analizi etiketleri, koşu sırası).
- Test-C ve Test-D kuralı: Bütün filtreler gerçek T'yi bilir (ölçümün zaman damgası pratikte bilinir). q, R ve ağ ağırlıkları eğitim koşullarındaki gibi kalır; K₀ aynı q ile yeni T için yeniden hesaplanır.
- Hata analizi: Her yöntemin en kötü 10 izi çizilir; hatanın hangi durumda büyüdüğü not edilir (çok hızlı dönüş, art arda dönüşler, iz başı).
- Çalışma süresi ve parametre sayıları aynı tabloda verilir.

**Bitti ölçütü:** Bütün tablolar ve şekiller `results/` altında, tek komutla yeniden üretilebiliyor; sonuç günlüğü yazıldı.

**Durum (9 Aralık):** Bu fazın işleri yapıldı. 27 eğitim bitti; karar 19'da iki yöntem için de 60.000 iz seçildi, daha büyük set eğitilmedi (karar 22). Altı koşu tek komutla üretiliyor (`scripts/run_phase5.py --final`); üç üretimin sayıları birebir aynı. Test-A'da transformer 7 modlu IMM'den daha iyi (166,1'e karşı 181,2 m), GRU'dan ayırt edilemez (165,5 m). Hızlı dönüşte (Test-B) en iyi yarışan yöntem transformer; T = 4 s'de (Test-D) IMM'in gerisinde, GRU ıraksıyor. RQ3: IMM'i genel RMSE'de geçmek için iki yöntemde de 3.000 iz yetiyor. K₀'sız transformer K₀ + ΔK ile ayırt edilemez. Kontrol sonuçları ve tablolar: `docs/notlar/faz-5.md`.

## Faz 6 — Gerçek uçuş verisiyle test (3–5 gün)

**Amaç:** Sentetik veride eğitilen filtrelerin gerçek uçuş hareketlerinde de çalıştığını göstermek.

Veri indirme ve işlem hattı Faz 2 bittikten sonra, model fazlarıyla paralel hazırlanabilir.

**İşlem hattı:**
1. Uçuşları al: önce `traffic` örnekleri, sonra adsb.lol (ya da onay geldiyse OpenSky). Dönüş içeren kesitler seçilir: bekleme turları, yaklaşma dönüşleri, test uçuşları.
2. Temizle: yerdeki noktaları, tekrarları ve 5 s'den uzun boşluk içeren kesitleri at.
3. Enlem ve boylamı yerel doğu–kuzey koordinatlarına (metre) çevir.
4. 1 s'ye enterpole et, hafifçe yumuşat ve 2 s'de bir örnekle. Sonuç "yaklaşık gerçek konum" olur.
5. 300 s'lik kesitlere böl; dönüş hızını yön değişiminden hesapla ve evre etiketlerini üret (ör. 0,5 °/s üstü = dönüş).
6. Hızı eğitim aralığında (100–250 m/s) olan kesitleri ana gerçek sete al ve günlere göre üçe ayır: ince ayar eğitimi, gerçek doğrulama ve gerçek test (aşağıda, "Gerçek rotalarla ince ayar"); gerçek testin hedefi 200–500 kesit. Daha yavaş olanlar ayrı bir "dağılım dışı" set olur.
7. Aynı radar gürültüsünü (σ = 250 m) ekle ve bütün filtreleri çalıştır.

- İşlem hattı önce 2–3 uçuşluk küçük bir örnekte uçtan uca denenir; her adımın (temizleme, koordinat dönüşümü, enterpolasyon, etiketleme) birim testi yazılır.
- Yumuşatma kontrolü: Yumuşatılmış rota ile ham ADS-B noktaları arasındaki fark birkaç on metreyi geçmemeli. Geçiyorsa yumuşatma dönüşleri düzleştiriyor demektir.
- `traffic` notu (2 Aralık'ta denendi): `traffic` 2.13 Windows'ta kuruluyor, ama pandas 3 ile açılmıyor; `pandas<3` ile açılıyor ve örnek uçuşlar okunuyor. Bu yüzden gerçek veri araçları ana ortamdan ayrı bir sanal ortama kurulur. pip ayrıca `pyopensky` 2.20'nin pandas 3.1.1 ve üstünü istediğini bildiriyor; OpenSky'dan veri indirme bu yüzden erişim gelince ayrıca denenecek.
- Yedek yol: `traffic` sorun çıkarırsa adsb.lol dosyaları doğrudan pandas + pyproj ile işlenir.
- Sentetik ve gerçek verinin karşılaştırması: Hız, dönüş hızı, dönüş süresi ve yanal ivme dağılımları yan yana çizilir. Simülatörün gerçek uçuşlara ne kadar benzediği böyle görülür; büyük fark çıkarsa simülatörün aralıkları gözden geçirilir.
- **Gerçek rotalarla ince ayar (4 Aralık, karar 19):** Gerçek kesitlerin üç parçası farklı günlerden gelir; bir uçuş yalnızca bir parçada bulunur, böylece test ezberi değil genellemeyi ölçer. Öğrenilen filtreler gerçek doğrulama günlerinde, sentetik doğrulamaya göre belirgin kötüleşirse, sentetik veride eğitilmiş ağlar (GRU ve transformer) gerçek eğitim kesitleriyle kısa bir ek eğitim alır. "Belirgin"in sayısal eşiği gerçek veriye bakmadan, Faz 6'nın başında yazılır (9 Aralık'ta yazıldı: `docs/analiz_plani_faz6.md`). Adil karşılaştırma için klasik yöntemlerin ayarları da aynı gerçek eğitim ve doğrulama günlerinde yeniden aranır. Yalnızca sentetik veriyle eğitilmiş ve ayarlanmış yöntemler de tabloda kalır; ikisi yan yana raporlanır. Gerçek test bir kez koşulur.

**Dikkat edilecekler:** ADS-B konumu kusursuz değildir (birkaç on metre hata, zaman damgası kayması olabilir); bu yüzden "yaklaşık gerçek" denir ve raporda sınırlama olarak yazılır. Veri kaynağı ve lisansı (adsb.lol: ODbL) raporda belirtilir.

**Çıktılar:** `src/kalman_tracking/realdata/`, gerçek veri test seti, sentetik ve gerçek sonuçları yan yana gösteren tablo.

**Bitti ölçütü:** En az 200 gerçek kesitte bütün yöntemlerin sonucu var.

**Durum (9 Aralık):** Bu fazın işleri yapıldı. Gerçek veri yalnızca `traffic` örnek uçuşlarından (karar 23): test 284, yavaş test 195, doğrulama 161, ince ayar eğitimi 54 kesit. Gerçek doğrulamada eşik aşıldı; iki ağ 54 kesitle ince ayar aldı, en iyi q'lu Kalman filtresi ve 7 modlu IMM gerçek doğrulamada yeniden ayarlandı (kurallar önceden yazıldı: `docs/analiz_plani_faz6.md`). Gerçek test bir kez koşuldu: Yalnızca sentetik veriyle eğitilen transformer 201,3 m, GRU 268,4 m, 7 modlu IMM 165,1 m. İnce ayarlı transformer 165,6 m, ince ayarlı GRU 167,3 m, yeniden ayarlanan IMM 163,5 m; ince ayarlı transformer bu IMM'den genelde ve dönüşte ayırt edilemez. Ağların fazladan hatası kesit içindeki yer hızı değişimiyle güçlü ilişkili (sentetik izlerde hız sabit). Kontrol sonuçları ve tablolar: `docs/notlar/faz-6.md`.

**Ek, adsb.lol günleri (12 Aralık, karar 25 ve 27):** Yapıldı.
- **Veri:** adsb.lol'dan dört gün, Paris çevresi: eğitim 7.059, doğrulama 3.311 ve test 3.290 kesit. Kurallar veriden önce yazıldı: `docs/analiz_plani_faz6_ek.md`.
- **Uyarlama:** İki ağ eğitim günleriyle ince ayar aldı. En iyi q'lu Kalman filtresi ve 7 modlu IMM doğrulama gününde yeniden ayarlandı.
- **Yeni test günü (bir kez), genel RMSE:** transformer (adsb.lol) 146,9 m, GRU (adsb.lol) 147,0 m, 7 modlu IMM (adsb.lol) 153,3 m.
- **Birincil karşılaştırma:** Transformer bu IMM'den genelde (−6,4 m) ve dönüşte (−3,4 m) daha iyi, dönüş sonrasında biraz daha kötü (+3,1 m). GRU'dan ayırt edilemez.
- **Faz 6 ile karşılaştırma:** İki ağ da Faz 6'nın 54 kesitlik ince ayarından genelde 15–16 m daha iyi. İnce ayardan sonra hız değişimi kısayolu kalmıyor.

Kontrol sonuçları ve tablolar: `docs/notlar/faz-6-ek.md`.

## Faz 7 — Menzil + açı ölçümü (1–2 hafta)

**Menzil + açı (önerideki 2. aşama):** Radar orijinde; uçaklar 20–150 km uzakta. Ölçüm: menzil ve açı (ör. σ_menzil = 100 m, σ_açı = 0,2°). Klasik tarafta EKF ve EKF tabanlı IMM; öğrenilen filtrelerde ölçüm fonksiyonu h(x) yapıda kalır. Bu aşamada ağa menzil bilgisini de vermek gerekir, çünkü açı hatasının metre karşılığı uzaklıkla büyür.
   - Açı farkı sarmalanır: Ölçülen ve beklenen açı arasındaki fark −180° ile +180° arasına indirgenir. Yoksa bu sınırda fark 360° sıçrar ve filtre dağılır. Birim testi yazılır.
   - Öznitelikler bileşen bazında ölçeklenir: menzil farkı σ_menzil'e, açı farkı σ_açı'ya bölünür. (9 Aralık'ta değişti, karar 26: ölçüm öznitelikleri metreye çevrilir ve 1. aşamadaki gibi ölçeklenir.)
   - Öğrenilen filtreler bu ölçüm için yeniden eğitilir; sonuçlar 1. aşamayla aynı tablo düzeninde verilir.

**Tasarım (9 Aralık, proje sahibinin onayı):**
1. **Veri (`configs/datasets_v2_rb.yaml`, sürüm `v2_rb`):** v2'nin aynı izleri (karar 9); aynı tohumlar, aynı yörünge üreteci. Yalnızca radar değişir: menzil σ = 100 m, açı σ = 0,2°; açı x ekseninden saat yönünün tersine, −180° ile +180° arası. Setler: `train_60k` (v2'nin `train_60k`'sının izleri), `validation`, Test-A, B, D ve E; Test-C'de iki σ birlikte yarıya (`test_c_half`) ve iki katına (`test_c_double`). Veri kontrolü: Gerçek yörüngeler v2 ile bayt bayt aynı; ölçüm hataları menzilde ve açıda beklenen dağılımda.
2. **Klasik yöntemler:** EKF ve EKF'li IMM (güncelleme adımı ölçüm modelini tahmin edilen durumda doğrusallaştırır; kod bunu zaten yapıyor). Önerinin sabit ayarlı üçü (düşük ve yüksek q'lu filtre, 2 CV modlu IMM) aynı ayarlarla. En iyi q ve 7 modlu IMM doğrulamada Faz 4'ün ızgaralarıyla yeniden aranır. Üst sınır da (bilinen manevralar) aynı ölçümle, süreç gürültüsü doğrulamada seçilerek.
3. **Başlatma:** İlk iki ölçüm doğu–kuzey konumuna çevrilir; konum kovaryansı dönüşümün Jacobian'ıyla hesaplanır (iki nokta farkı, 1. aşamadaki gibi).
4. **Öğrenilen filtreler:** Tahmin ve güncelleme yapısı aynı; ölçüm fonksiyonu h(x) yapıda kalır.
   - İnovasyon menzil ve açı cinsinden hesaplanır, açı farkı sarmalanır. Güncellemeden önce yerel bir çerçeveye çevrilir: radar yönünde menzil farkı, ona dik yönde açı farkı × tahmini menzil (metre).
   - K₀ bu yerel çerçevede, her eksen için oturmuş Kalman kazancıdır (CV modeli, en iyi q): radar yönünde σ_menzil ile, dik yönde tahmini menzil × σ_açı ile. Her adımda tahmini menzile göre yeniden hesaplanır. Ağ bu çerçevede ΔK verir; eğitimden önce filtre, uzaklığa göre ayarlanmış sabit kazançlı bir Kalman filtresidir.
   - Öznitelikler (karar 26 ile değişti): Ölçüm farkı ve inovasyon metreye çevrilir: radar yönünde menzil farkı, dik yönde açı farkı × tahmini menzil. İkisi de 1. aşamadaki gibi 250 m'ye bölünür. İki durum farkı yerel çerçeveye döndürülüp 1. aşamadaki gibi ölçeklenir; ayrıca tahmini menzil (100 km'ye bölünmüş). İlk tasarımda ölçüm farkı ve inovasyon σ_menzil ve σ_açı'ya bölünüyordu.
   - Radara yakında ΔK azalır (karar 26): ΔK × r̂²/(r̂² + r₀²), r₀ = 5 km. Düzeltmenin 5 km'de yarısı, 20 km'de %94'ü, 50 km'de %99'u kalır; radarın dibinde filtre K₀'dır.
   - Ağ ayarları Faz 4'te seçilenler (GRU 128 birim, 1 katman; transformer L = 32, d = 64, 2 katman); yeni arama yok. Eğitim kuralı 1. aşamanınki; 60.000 iz, üçer tohum (karar 24).
   - Birim testleri: açı sarmalama, eğitimden önce sabit kazançlı filtreye eşitlik, gradyan akışı, yığın ile tek tek aynı sonuç, radar etrafında döndürülen izin tahminlerinin de dönmesi.
5. **Değerlendirme:** `configs/evaluation_rb.yaml` (filtrelerin ölçüm modeli menzil + açı; Test-E'nin toparlanma eşiği yeni en iyi q'lu filtreyle). Test setleri kilitli; ana koşu `--final` ile bir kez. Tablo düzeni Faz 5'inki; 1. aşamanın ana koşusu (60.000 izlik modeller, `results/runs/2026-12-09_final_v2`) yan yana verilir.
6. **Bilinen risk:** Bazı izler radarın çok yakınından geçiyor (doğrulamada 1.000 izin 4'ü 5 km'den, 18'i 10 km'den yakın). Orada açı çok hızlı değişir ve doğrusallaştırma bozulur. İzler aynı kalır; radara en yakın geçişe göre hata ayrıca raporlanır. Risk ilk eğitimlerde gerçekleşti; karar 26 bunun için.

Önerideki iki isteğe bağlı ek, 1D CNN ile kazanç ve ROS 2 + RViz demosu, 4 Aralık'ta plandan çıkarıldı (karar 21).

**Durum (11 Aralık):** Bu fazın işleri yapıldı. Veri v2_rb: v2'nin aynı izleri, yalnızca radar farklı; 72 kontrolün hepsi geçti. İlk eğitimler radarın dibinden geçen izlerde ıraksadı; karar 26 ile öznitelikler metreye çevrildi ve ΔK radara yakında azaltıldı, altı eğitim baştan yapıldı. Ana koşu bir kez: Test-A'da genel RMSE GRU 138,5 m, transformer 140,2 m, 7 modlu IMM (EKF'li) 153,8 m, en iyi q'lu EKF 220,2 m, üst sınır 82,4 m. Transformer IMM'den daha iyi (−13,7 m; dönüşte −12,0 m), GRU'dan biraz kötü (+1,7 m). Hızlı dönüşte (Test-B) iki ağ IMM'den çok daha iyi (182–185 m; IMM 421,6 m); T = 4 s'de (Test-D) ikisi de IMM'in ve en iyi q'lu EKF'nin gerisinde, GRU bazı izlerde ıraksıyor. Öğrenilen filtreler radara yakın izlerde de IMM'den iyi. Kontrol sonuçları ve tablolar: `docs/notlar/faz-7.md`.

## Faz 8 — Rapor ve final sunumu (1 hafta)

**Rapor iskeleti (İngilizce):**
1. Introduction: problem ve motivasyon (ön simülasyon şekli)
2. Background: Kalman filtresi, IMM, KalmanNet, ilgili çalışmalar
3. Method: transformer tabanlı kazanç, eğitim
4. Data: sentetik veri seti (veri kartından), gerçek veri testi
5. Experiments: RQ1, RQ2, RQ3, ek analizler
6. Discussion: nerede kazanıyor, nerede kaybediyor, sınırlamalar
7. Conclusion ve gelecek çalışma

**Diğer işler:** Final slaytları; kod deposunun temizlenmesi; README'de "sonuçları yeniden üret" adımları; bütün sayıların sonuç dosyalarıyla eşleştiğinin kontrolü.

- Raporda "Öneriden sapmalar" bölümü yer alır (bkz. aşağıdaki tablo).
- Yeniden üretim provası: Depo temiz bir klasöre klonlanır; README'deki adımlarla ortam kurulur, veri ve en az bir tablo sıfırdan üretilir.
- Genel son kontrol: Bütün fazların bitti ölçütleri yeniden denetlenir; bütün testler temiz kopyada koşulur; rapordaki her sayı, tablo ve şekil koşu kayıtlarıyla tek tek karşılaştırılır.
- Final sunumu için olası sorular ve cevapları hazırlanır (faz özet notlarından).

**Bitti ölçütü:** Rapor ve slaytlar hazır; depo temiz ve sonuçlar tek komutla yeniden üretilebiliyor.

**Ayrıntılı plan (12 Aralık; biçim, uzunluk ve sunum karar 28 ile onaylandı):**

- **Üretim:** Rapor ve slaytlar HTML + CSS ile yazılır, Edge'in başsız modu ile PDF'e çevrilir. Öneri PDF'i de aynı yolla, HTML'den üretilmişti. Kurulum ya da indirme gerekmiyor. Kaynaklar `docs/rapor/` ve `docs/sunum/final/` altında.
- **Sayılar koddan:** Tablolar ve metindeki sayılar elle yazılmaz. Bir betik (`scripts/build_report.py`), kaynak HTML'deki yer tutucuları koşu kayıtlarından (`results/runs/*/metrics.json`) doldurur, sonra PDF'i üretir. Böylece rapordaki her sayının hangi koşudan geldiği belli olur. Genel son kontrol de buna dayanır.
- **Şekiller:** Koşuların şekilleri olduğu gibi kullanılır. Yeni çizilecek şekil yalnızca yöntemin blok şeması.
- **Rapor iskeleti** (İngilizce, A4, tek sütun, yaklaşık 12 sayfa ve ek):

| Bölüm | İçerik | Şekil ve tablolar |
|---|---|---|
| Abstract | Problem, yöntem, ana sonuçlar | |
| 1. Introduction | CV Kalman filtresinin ikilemi, IMM, öğrenilen kazanç; RQ1–3; katkılar | Ön simülasyon şekli ve tablosu |
| 2. Background | Kalman filtresi ve EKF, IMM, KalmanNet, ilgili çalışmalar [4–10] | |
| 3. Method | K = K₀ + ΔK, öznitelikler, GRU ve nedensel transformer, eğitim; menzil + açı uyarlaması | Blok şeması (yeni) |
| 4. Data | Sentetik veri v2 ve v1'in zamanlama kısayolu; setler; gerçek veri (`traffic` örnekleri ve adsb.lol) | Örnek izler; set tablosu; sentetik ve gerçek dağılımlar |
| 5. Experimental setup | Taban yöntemlerin ayarı, ölçütler, bootstrap kuralı, test disiplini, üst sınır | |
| 6. Results | 6.1 RQ1 (Test-A); 6.2 RQ2 (Test-B, C, D); 6.3 RQ3; 6.4 ablasyon, zamanlama kısayolu, kazanç ve dikkat; 6.5 gerçek uçuşlar (Faz 6 ve eki); 6.6 menzil + açı | Ana tablolar; dönüşe hizalı hata; dönüş hızına göre hata; RQ3 eğrisi; kazanç ve dikkat; gerçek test tablosu |
| 7. Discussion | Nerede kazanıyor, nerede kaybediyor; kısayollar; GRU'nun kararsızlığı; sınırlamalar | |
| 8. Conclusion | Cevaplar ve gelecek çalışma | |
| Deviations from the proposal | "Öneriden sapmalar" tablosu | |
| References, Appendix | Ayarlar, IMM parametreleri, tam tablolar, yeniden üretim | |

- **Sunum:** PowerPoint (.pptx), Türkçe ve İngilizce iki dosya; derste 10 dakikalık anlatım için yaklaşık 10–12 ana slayt ve birkaç yedek slayt. Şekiller ve sayılar raporla aynı. PowerPoint dosyası üretmek için bir paket gerekiyor; kurmadan önce indirme onayı istenir.
  - 21 Aralık (proje sahibinin isteği): Slaytlar sınıfta anlatım için yeniden yazıldı; test setlerinin harfleri, veri sürümleri ve faz adları yerine ne oldukları söyleniyor. Her dil için slayt slayt konuşma metni PDF'i eklendi.
- **Soru-cevap hazırlığı:** Faz notlarından, Türkçe.
- **Sıra:**
  1. Betik ve rapor iskeleti.
  2. Bölümler; her bölümden sonra sayı kontrolü.
  3. Sunum (Türkçe ve İngilizce) ve soru-cevap.
  4. README'de "sonuçları yeniden üret" adımları.
  5. Yeniden üretim provası. Paket kurulumu için indirme gerektiği için önce onay istenir.
  6. Genel son kontrol.

**Durum (12 Aralık):** Bu fazın işleri yapıldı. Rapor (İngilizce, 17 sayfa, 513 sayı kayıtlardan; 23 Aralık'ta Yöntem bölümüne üç kod parçası eklendi), iki dilde PowerPoint sunumu (11 slayt; 22 Aralık'ta yedek slaytlar ve "Ağın içi" slaydı çıkarıldı, veri slaydı eklendi) ve Türkçe soru-cevap (26 soru) hazır; hepsi koşu kayıtlarından betikle üretiliyor (`scripts/build_report.py`, `scripts/build_slides.py`). Genel son kontrolde depo temiz bir klasöre klonlandı: testlerin hepsi geçti, veri bayt bayt aynı üretildi, Faz 5'in koşuları aynı sayıları verdi, belgeler aynı sayılarla yeniden üretildi. Kontrol sonuçları: `docs/notlar/faz-8.md`.

## İş sırası

Fazlar sırayla yapılır; bir faz "bitti" ölçütünü sağlamadan sonrakine geçilmez. İki istisna var:
- OpenSky başvurusu Faz 0'da gönderilir ve arka planda bekler.
- Faz 6'nın veri indirme ve işleme kısmı, Faz 2 bittikten sonra Faz 3–5 ile paralel yürütülebilir. Faz 6'nın testi, Faz 4'teki modeller hazır olunca yapılır.

| Sıra | Faz | Önkoşul | Tahmini süre |
|---|---|---|---|
| 1 | Faz 0: Hazırlık | — | 2–3 gün |
| 2 | Faz 1: Sentetik veri seti | Faz 0 | 1 hafta |
| 3 | Faz 2: Klasik yöntemler ve değerlendirme | Faz 1 | 1 hafta |
| 4 | Faz 3: Çerçeve ve GRU'lu KalmanNet | Faz 2 | 1 hafta |
| 5 | Faz 4: Transformer tabanlı kazanç | Faz 3 | 1 hafta |
| 6 | Faz 5: Ana deneyler | Faz 4 | 1 hafta |
| 7 | Faz 6: Gerçek veri testi | Faz 4 (veri hazırlığı için Faz 2) | 3–5 gün |
| 8 | Faz 7: Menzil + açı ve ekler | Faz 5 | 1–2 hafta |
| 9 | Faz 8: Rapor ve final sunumu | Faz 5–7 | 1 hafta |

## Gerekenler

- **Bilgisayar:** Modeller küçük (on binlerce parametre). Faz 3'te ölçüldü: GRU'da GPU işlemciden yavaş, GRU eğitimleri işlemcide koşuyor (bkz. Faz 3, "Hesap bütçesi"). Üçü aynı anda koşarken bir GRU eğitimi 10.000 izle 38–129 dakika, 30.000 izle 77–172 dakika sürdü. Transformer'da (d = 64, 2 katman) GPU daha hızlı; transformer eğitimleri GPU'da koşuyor. Üç transformer eğitimi GPU'yu paylaşınca 30.000 izle bir epok yaklaşık 9,5 dakika, bir eğitim 10–11,5 saat sürdü (Faz 4).
- **Bu bilgisayar:** Windows 11, Python 3.12, NVIDIA RTX 4050 Laptop (6 GB). Bu modeller için yeterli; Colab'a gerek yok. Kod işletim sisteminden bağımsız yazılır.
- **Disk:** Sentetik veri yaklaşık 790 MB: v1 395 MB (Faz 1'deki setler 129 MB, 3 Aralık'ta eklenen 30.000 izlik eğitim seti 266 MB), v2 396 MB. Faz 5'te eklenecek 60.000 izlik set yaklaşık 530 MB daha tutar. adsb.lol'dan indirilen ham gün dosyaları birkaç GB tutabilir; işlendikten sonra silinebilir.
- **Yazılım:** Python 3.12+, PyTorch, numpy, scipy, matplotlib, pyyaml, pytest; gerçek veri için traffic, pyproj, pandas; karşılaştırma için filterpy.
- **Hesaplar:** OpenSky (isteğe bağlı, başvuru gerekir). adsb.lol ve traffic örnekleri için hesap gerekmez.
- **Okunacaklar:** KalmanNet makalesi [4] (özellikle öznitelikler ve eğitim bölümü), KalmanFormer [5], Li ve Jilkov'un CT modeli bölümü [2]. Numaralar CLAUDE.md'deki kaynak listesine göre.

## Riskler ve önlemler

| Risk | Önlem |
|---|---|
| Öğrenilen filtrelerin eğitimi kararsız | Kazanca düzeltme öğrenme (K₀ + ΔK), gradyan kırpma, kısa izlerle başlama, Faz 3'teki küçük kontroller |
| Transformer, IMM'i ya da KalmanNet'i geçemiyor | Sonuç dürüstçe raporlanır; farkın hangi evrede ve hangi dönüş hızında çıktığı analiz edilir. Öneri zaten "adil karşılaştırma" olarak yazıldı. |
| IMM zayıf ayarlanır ve karşılaştırma haksız olur | IMM ayarları doğrulama setinde sistemli aranır; arama aralıkları raporda verilir |
| Ağ, eğitim koşullarının dışında bozuluyor | Test-B, C, D ve gerçek veri testi tam bunu ölçer; gerekirse eğitimde gürültü seviyesi rastgele değiştirilir (ek deney) |
| Ağ, verinin üretim kuralındaki bir kısayolu öğreniyor (Faz 3'te oldu: dönüşlerin zamanı) | Doğrulama seti aynı üreteçten geldiği için bunu göremez. Eğitimdeki dağılımın dışına çıkan kontrollü testler (dönüş zamanı taraması); veri tasarımında zamanlama ipucu bırakılmaz (Faz 4, veri v2) |
| Gerçek veri erişimi gecikir | adsb.lol ve traffic örnekleri başvuru gerektirmez; OpenSky yalnızca ek seçenek |
| Sonuçlar yeniden üretilemez | Sabit tohumlar, YAML ayar dosyaları, sonuç günlüğü, git |
| Eğitim beklenenden yavaş (filtre adım adım ilerliyor) | Faz 3'ün başında epok süresi ölçüldü; GPU bu modellerde işlemciden yavaş çıktı, eğitimler işlemcide ve aynı anda üç tane koşuyor. Gerekirse ayar araması ve tohum sayısı azaltılır. |
| Farkında olmadan test setinde ayar yapılır | Test seti disiplini: seçimler doğrulama setinde, test setleri Faz 5'te bir kez |
| Teslim tarihi planın bitişinden önce çıkar | "Kısaltılmış yol" bölümündeki sıra uygulanır |
| Gerçek veri kütüphanesi Windows'ta kurulamaz | Faz 0'da denenir; yedek yol pandas + pyproj |

## Alınan kararlar (2 Aralık 2026)

1. **Hedef ve fizik sınırı:** Hedef "manevra yapan hava aracı"dır. Yanal ivme eğitimde en çok 2 g, hızlı dönüş testinde (Test-B) en çok 3 g.
2. **Kazanca düzeltme öğrenme:** Ağ, sabit bir Kalman kazancına düzeltme öğrenir (K₀ + ΔK). Doğrudan kazanç üretmeyle farkı ek analizde gösterilir.
3. **Filtrelerin başlatılması:** Bütün filtreler ilk iki ölçümden başlatılır.
4. **Gerçek veri kaynağı:** adsb.lol ve `traffic` örnekleri; OpenSky onayı gelirse eklenir.
5. **Faz 7 sırası:** Önce menzil + açı, sonra 1D CNN, en son ROS 2 demosu. (Karar 21 ile 1D CNN ve ROS 2 demosu çıkarıldı; Faz 7 yalnızca menzil + açıdır.)
6. **Test seti disiplini:** Ayar ve model seçimi doğrulama setinde yapılır; Faz 2–4'ün "bitti" ölçütleri de orada ölçülür. Test setleri Faz 5'te bir kez çalıştırılır.
7. **Eğitim gürültüsü:** Eğitim ölçümleri sabittir; gürültü her epokta yenilenmez.
8. **Oturma süresi:** İlk dönüş en erken 30. saniyede başlar; ilk 10 adım ölçütlere girmez. (v1 için. v2'de iz bir dönüşün ortasında da başlayabilir, bkz. karar 17; ilk 10 adım yine ölçütlere girmez.)
9. **Koordinat çerçevesi:** Radar orijindedir; başlangıç konumu radardan 20–150 km uzaktadır. 1. ve 2. aşama aynı izleri kullanır.
10. **Tepe hata ve toparlanma:** Toparlanma eşiği bütün yöntemler için ortaktır; ikisi de Test-E'de ölçülür.
11. **Test-C ve Test-D kuralı:** Ölçekleme eğitimdeki σ ile yapılır; filtreler gerçek T'yi bilir.
12. **K₀:** Doğrulamada en iyi q'lu Kalman filtresinin oturmuş kazancıdır.
13. **Kısaltma sırası:** Teslim tarihi erken çıkarsa "Kısaltılmış yol" bölümündeki sıra uygulanır.
14. **Lisans:** Depoya MIT lisansı eklenir.
15. **Yörünge hesabı:** Gerçek yörünge kesin formülle hesaplanır; sayısal hesap yalnızca kontrol içindir.
16. **Eğitim verisinin zamanlaması (4 Aralık, proje sahibinin kararı):** Faz 3'te GRU, v1 verisindeki bir zamanlama kuralını öğrendi: İlk dönüş izin 30. ile 60. saniyeleri arasında; ilk 60 saniyede dönmeyen iz hiç dönmüyor. Veri, dönüşün ne zaman geleceğini ele vermeyecek şekilde yeniden tasarlanır (v2). Rastgele setler yeniden üretilir, klasik yöntemler yeniden ayarlanır, GRU yeniden eğitilir, transformer v2'de eğitilir (Faz 4'ün ilk işi). Eğitim verisi 30.000 izde kalır; sonraki fazlarda gerekirse 50.000–60.000 izle de eğitilir.
17. **Veri v2'nin tasarımı (4 Aralık, proje sahibinin onayı):** Hafızasız zamanlama. Düz bölümler (ortalama 65 s) ve dönüşler (ortalama 35 s) üstel dağılımdan çekilir; iz, uçuşun rastgele bir anında başlar; hiç dönmeyen iz türü kalkar. Geri kalan her şey v1 ile aynıdır (ayrıntılar Faz 4'te). Bu tasarım, IMM'in varsayımıyla (modlar arası geçiş olasılığı sabit) örtüşür ve IMM'e avantaj sağlayabilir; ama gerçek uçuşta da dönüşün ne zaman geleceği bilinmez. Gerçek uçuş verisi eğitime katılmaz; önerideki gibi Faz 6'da yalnızca test için kullanılır. (Karar 19 ile koşullu olarak değişti: Öğrenilen filtreler gerçek rotalarda belirgin kötüleşirse gerçek rotalar ince ayar için de kullanılır.)
18. **Depo adı (4 Aralık, proje sahibinin kararı):** GitHub'daki depo `transformer-kalman-tracking` yerine `transformer-kalman-gain` adını aldı; README'nin başlığı "Transformer-Based Kalman Gain for Maneuvering Aircraft Tracking". GitHub'daki açıklama düzenlendi ve konu etiketleri eklendi. Python paketinin adı (`kalman_tracking`) ve bilgisayardaki klasörün adı değişmedi. GitHub eski adresi yeni adrese yönlendirir.
19. **Veriyi büyütme (4 Aralık, proje sahibinin kararı):** Modelin başarımı önemli; veri modeli iyileştiriyorsa büyütülür. İki adımda:
    - Faz 5'te RQ3'e 60.000 iz eklenir. GRU ve transformer aynı veriyle, üçer tohumla eğitilir. Bir yöntemin 60.000 izlik modelleri doğrulamada daha iyiyse ana tablolarda onlar kullanılır.
    - Faz 6'da öğrenilen filtreler gerçek rotalarda belirgin kötüleşirse gerçek rotalarla ince ayar yapılır. Eğitim, doğrulama ve test uçuşları farklı günlerden gelir; klasik yöntemler de aynı gerçek veride yeniden ayarlanır. Yalnızca sentetik veriyle eğitilen modeller de tabloda kalır.
    - İki adımda da karar doğrulama verisinde verilir; test setleri bir kez koşulur. Ayrıntılar Faz 5 ve Faz 6'da.
20. **Üst sınır referansı (4 Aralık, proje sahibinin kararı):** Faz 2'de isteğe bağlı bırakılan, her izin gerçek manevra çizelgesini bilen Kalman filtresi Faz 5'e eklenir. Yarışan bir yöntem değildir; ulaşılabilecek en düşük hatayı ve her yöntemin bu sınıra ne kadar yaklaştığını gösterir (ayrıntılar Faz 5'te).
21. **İsteğe bağlı ekler çıkarıldı (4 Aralık, proje sahibinin kararı):** 1D CNN ile kazanç ve ROS 2 + RViz demosu yapılmaz. Sebep: süre; proje gereksiz yere uzamasın. Üç araştırma sorusu ve önerinin iki ölçüm aşaması bunlar olmadan da cevaplanıyor. Dersin konusundaki "CNNs or transformers" seçeneği transformer ile karşılanıyor.
22. **60.000 izde kalındı (9 Aralık, proje sahibinin kararı):** Karar 19'un doğrulama koşusunda (`results/runs/2026-12-09_select_size_v2`) iki yöntemde de 60.000 iz seçildi ve düşüş analiz planındaki tanıma göre belirgin çıktı: GRU 167,56 → 165,53 m (%1,21), transformer 169,06 → 166,41 m (%1,56). Kural gereği daha büyük bir set eğitilmeden önce soruldu; proje sahibi daha büyük set eğitilmemesine karar verdi. Sebep: süre (120.000 izle yaklaşık 2 gün makine süresi). Soru test setlerinden önce soruldu ve cevaplandı. Raporda sınırlama olarak yazılır: Veri arttıkça hata hâlâ düşüyor.
23. **Gerçek veri yalnızca `traffic` örneklerinden (9 Aralık, proje sahibinin kararı):** Pakette gelen örnek uçuşlar (indirme yok) dönüş içeren ve hızı 100–250 m/s aralığında olan 499 kesit veriyor; bitti ölçütü (en az 200 kesit) bununla karşılanıyor. adsb.lol indirilmiyor; ince ayar gerekir ve gerçek eğitim kesitleri az gelirse yeniden sorulur. Günler, kesitler sayıldıktan sonra ve gerçek veride hiçbir filtre koşulmadan bölündü (`configs/realdata.yaml`):
    - Test: 2021-10-07, Paris çevresinde olağan trafik (`quickstart`, 237 uçuş); 284 kesit. Aynı günün 100 m/s'den yavaş 195 kesiti dağılım dışı test seti.
    - Doğrulama: tek bir ölçüm uçağının (SAVAN) 9 günü; 161 kesit.
    - İnce ayar eğitimi: kalan günlerin özel uçuşları (ölçüm uçuşları, tur uçuşu, havada yakıt ikmali, sıfır yerçekimi); 54 kesit.
    - Eşik aşılınca proje sahibi 54 kesitle ince ayarı seçti; ayrıntılar `docs/analiz_plani_faz6.md` içinde, ince ayardan önce yazıldı.

24. **Faz 7'de 60.000 iz (9 Aralık, proje sahibinin kararı):** Menzil + açı ölçümüyle GRU ve transformer 60.000 izle, üçer tohumla eğitilir. İlk karar 30.000 izdi; aynı gün 60.000'e çevrildi. Sebep: 2. aşamanın tablosu 1. aşamanın ana tablosuyla (60.000 izlik modeller) bütün test setlerinde birebir karşılaştırılsın. 30.000 izlik 1. aşama modelleri yalnızca Test-A ve Test-E'de ölçülmüştü; kilitli setler onlar için yeniden açılmaz. Eğitim boyu sonradan büyütülmez (karar 22).
25. **Gerçek veride ek ince ayar, Faz 7'den sonra (9 Aralık, proje sahibinin kararı):** Faz 6'nın ince ayarı 54 gerçek kesitle yapıldı ve ağlar IMM'e yetişti, geçemedi. Faz 7 bitince Faz 6'ya bir ek yapılır: adsb.lol'dan ek eğitim günleri ve hiç bakılmamış yeni bir gerçek test günü (ilk test günü bir kez kullanıldı). İndirilecek dosyalar ve boyutları önce proje sahibinin onayına sunulur. Ayrıntılar ve kurallar ek başlamadan önce yazılır.
26. **Menzil + açı filtresinde iki değişiklik (9 Aralık, proje sahibinin onayı):** İlk eğitimlerde GRU'nun üç tohumu da ıraksadı (biri 27. epokta, ikisi ilk epokta); transformer'lar 6. epoktaydı ve aynı tasarımı kullandıkları için durduruldu. Patlayan eğitim parçaları radarın 0,4–2,4 km yakınından geçiyordu; eğitim izlerinin %1'i radara 5 km'den yakın geçiyor. Orada açı farkı σ_açı'ya bölününce öznitelik 846'ya çıkıyordu (diğer izlerde en çok 30). K₀ da kararlılık sınırına yakın; ağın küçük bir düzeltmesi filtreyi patlatıyordu. K₀ tek başına bu izlerde ıraksamıyor (en kötü 187 m). Değişiklikler: (1) ölçüm öznitelikleri metreye çevrilir ve 1. aşamadaki gibi ölçeklenir; (2) ΔK radara yakında azalır, r₀ = 5 km (önceden seçildi, ayar araması yok). İlk epokta denendi: Yalnızca (1) ile üç tohumun ikisi yine ıraksadı; (1) ve (2) ile üçü de geçti, en büyük gradyan Faz 5 düzeyinde. Veri, klasik yöntemler, ayarları ve analiz planı değişmedi; altı eğitim baştan başladı.
27. **Faz 6 ekinin tasarımı (11 Aralık, proje sahibinin onayı):** Karar 25'in eki adsb.lol arşivinden dört günle yapılır: eğitim 2026-11-18 ve 2026-11-25, doğrulama 2026-12-02, test 2026-12-09 (hepsi çarşamba; günlük "prod" arşivi, gün başına iki parça, toplam 14,3 GB). Karar 25'ten farkı yeni bir doğrulama günü: İnce ayarda epok seçimi ve klasik yöntemlerin yeniden ayarı, SAVAN yerine test gibi olağan trafikten bir günde yapılır. Bölge Paris çevresi (200 km). Kurallar ve işlem hattının arşiv biçimine göre değişenleri, hiçbir adsb.lol dosyası açılmadan önce yazıldı: `docs/analiz_plani_faz6_ek.md`.
28. **Rapor ve sunumun biçimi (12 Aralık, proje sahibinin kararı):**
    - Final raporu İngilizce, HTML + CSS'ten PDF, yaklaşık 12 sayfa ve ek.
    - Sunum PowerPoint, Türkçe ve İngilizce iki dosya; derste 10 dakika.
    - Soru-cevap hazırlığı Türkçe.

## Kısaltılmış yol

Dersin final teslim tarihi bu planın bitişinden önce çıkarsa plan aşağıdaki sırayla kısaltılır. Faz 0–5 ve Faz 8 bırakılmaz; üç araştırma sorusu bunlarla cevaplanır.

1. İsteğe bağlılar çıkar: ROS 2 demosu ve 1D CNN. (4 Aralık'ta uygulandı, karar 21.)
2. Faz 6 küçülür: yalnızca `traffic` örnek uçuşlarıyla kısa bir gerçek veri kontrolü.
3. Faz 7'nin menzil + açı kısmı daralır: klasik EKF ve tek bir öğrenilen model; tam karşılaştırma "gelecek çalışma" olur.
4. Faz 5 daralır: tohum sayısı 3'ten 2'ye iner, RQ3 yalnızca transformer için koşulur.

Her kısaltma raporda "Öneriden sapmalar" altında yazılır.

## Öneriden sapmalar

Bağlayıcı tanım öneri PDF'idir. Bu plan şu noktalarda ondan ayrılıyor; hepsi final raporunda gerekçesiyle yazılır.

| Konu | Öneride | Bu planda | Sebep |
|---|---|---|---|
| Dönüşlerin sertliği | Hız 100–250 m/s, dönüş 1–5 °/s (testte 8 °/s'ye kadar), sınır yok | Yanal ivme en çok 2 g (Test-B'de 3 g) | Fiziksel gerçekçilik |
| Öğrenilen kazanç | Ağ kazancı doğrudan üretir | K = K₀ + ΔK | Kararlı eğitim; farkı ek analizde gösterilir |
| GRU'lu karşılaştırma yöntemi | Orijinal KalmanNet | Aynı çerçevede KalmanNet tarzı GRU | Tek fark ağ olsun diye |
| Başlatma | Belirtilmemiş (ön simülasyonda gerçek durum) | İlk iki ölçümden | Gerçekçilik ve adillik |
| Deneme sayısı | En az 100 Monte Carlo denemesi | 1.000 izlik test setleri ve bootstrap güven aralığı; Test-E'de 300 koşu | Daha güçlü istatistik |
| Gerçek veri | OpenSky, isteğe bağlı | Çekirdek; `traffic` örnek uçuşları (karar 23), ekte adsb.lol arşivinden dört gün (karar 25 ve 27); OpenSky kullanılmadı | Başvuru beklememek; örnekler bitti ölçütünü karşıladı, adsb.lol ince ayar için yeterli kesit verdi |
| Toparlanma süresi | "Manevra başladıktan sonra" | Dönüş bitişinden, ortak eşikle | Yöntemler karşılaştırılabilsin diye |
| Takvim | 10 Kasım'dan itibaren 8 hafta | 2 Aralık'tan itibaren 8–9 hafta | Geç başlangıç |
| Eğitim verisi | 10.000 iz; RQ3'te 1.000, 3.000 ve 10.000 | 30.000 iz (ilk 10.000'i öneri boyutundaki set); RQ3'te 1.000, 3.000, 10.000, 30.000 ve 60.000; ana tablolarda doğrulamada seçilen 60.000 iz (karar 19 ve 22) | Faz 3'te ölçülen ezberleme; proje sahibinin 3, 4 ve 9 Aralık kararları (karar 19 ve 22) |
| Gerçek verinin rolü | Yalnızca kontrol | Test; öğrenilen filtreler gerçek rotalarda belirgin kötüleşirse ince ayar da (koşullu; Faz 6'da gerçekleşti, ekte daha büyük veriyle tekrarlandı) | Modelin gerçek uçuşta da iyi olması; proje sahibinin 4 ve 9 Aralık kararları (karar 19 ve 25) |
| İsteğe bağlı ekler | 1D CNN ile kazanç ve ROS 2 + RViz demosu, isteğe bağlı | Yapılmıyor (karar 21) | Proje sahibinin kararı: süre |

## Kaynaklar (veri erişimi)

- OpenSky tarihsel veri (Trino): https://openskynetwork.github.io/opensky-api/trino.html
- OpenSky REST API: https://openskynetwork.github.io/opensky-api/rest.html
- adsb.lol tarihsel veri: https://www.adsb.lol/docs/open-data/historical/
- traffic kütüphanesi, örnek uçuşlar: https://traffic-viz.github.io/data_sources/samples.html
- traffic ile OpenSky erişimi: https://traffic-viz.github.io/data_sources/opensky_db.html
- TartanAviation: https://arxiv.org/pdf/2403.03372 ve https://theairlab.org/tartanaviation/
- KalmanNet kodu: https://github.com/KalmanNet/KalmanNet_TSP
