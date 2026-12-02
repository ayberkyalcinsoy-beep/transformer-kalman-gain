# Faz 0 notu: Hazırlık

- **Tarih:** 2 Aralık 2026
- **Plandaki yeri:** `PLAN.md`, "Faz 0 — Hazırlık"
- **Git etiketi:** `faz-0`
- **Sonuç:** Beş bitti ölçütünden dördü sağlandı. Kalan ölçüt OpenSky veri erişim başvurusu; onu proje sahibi yapacak. Faz 1 bu başvuruyu beklemez.

## Ne yapıldı

- **Çalışma ortamı:** Proje klasöründe sanal ortam (`.venv`) kuruldu. Sürümler `pyproject.toml` içinde sabitlendi: numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, pyyaml 6.0.4, pytest 9.2.0 ve PyTorch 2.15.0 (CUDA 13.2 sürümü). Python sürümü 3.12.10. PyTorch ekran kartını görüyor (NVIDIA RTX 4050, 6 GB).
- **Paket:** Kod, `src/kalman_tracking/` altında bir Python paketi oldu. Klasör yapısı plandaki "Kod mimarisi (SOLID)" bölümüyle aynı. Dolu bölümler: `models` (hareket ve ölçüm modelleri), `simulation` (yörünge üreteci ve radar), `filters` (Kalman filtresi ve IMM), `evaluation` (ölçütler ve evre maskeleri), `experiments` (ayar dosyasından nesne kurma ve deney koşucusu). `datasets`, `learned`, `realdata` ve `visualization` sonraki fazlarda dolacak.
- **Ön simülasyon pakete taşındı:** Önerideki Tablo 1 artık paketle de üretiliyor. Komut `scripts/run_preliminary.py`; bütün sayılar `configs/preliminary.yaml` içinde.
- **Testler:** 73 otomatik test yazıldı (`tests/`). Biri regresyon testi: Tablo 1'i her koşuda yeniden üretir ve bir sayı değişirse hata verir.
- **Özgün betikler:** Önerinin betikleri `scripts/preliminary/` altına taşındı; içerikleri değişmedi.
- **Belgeler:** README, CLAUDE.md ve PLAN.md güncellendi; MIT lisansı eklendi (`LICENSE`).
- **`traffic` denemesi:** Gerçek uçuş verisi için kullanılacak `traffic` kütüphanesi Windows'ta denendi. Sonuç "Kontrolde bulunanlar" başlığında.

## Neden böyle yapıldı

- **Paket ve ortak arayüz:** Bütün filtreler aynı arayüzü (`StateEstimator`) uygular. Sonraki fazlarda yeni bir filtre eklenince ölçüm kodu değişmez; bütün yöntemler aynı kodla ölçülür. Adil karşılaştırma bunu gerektirir.
- **Sayılar ayar dosyasında:** Kodun içinde gömülü sayı yok. Bir sonucun hangi ayarla üretildiği ayar dosyasından okunur.
- **Kesin formüllü yörünge:** Gerçek rota küçük adımları toplayarak değil, formülle hesaplanıyor (düz bölüm bir doğru parçası, dönüş bir çember yayı). Böylece "gerçek değer"in içinde hesap hatası kalmıyor. Özgün betiğin adımlı hesabı kesin rotadan 1,1 m ayrılıyor.
- **Toplu hesap:** 300 deneme tek seferde hesaplanıyor. Ön simülasyon paketle yaklaşık 0,14 saniye, özgün betiğin döngüleriyle yaklaşık 4,7 saniye sürüyor. Faz 5'te binlerce iz işleneceği için bu hız gerekli.
- **Kendi kodumuz:** Kalman filtresi ve IMM hazır kütüphaneden alınmadı, çünkü öğrenilen filtreler aynı yapının üstüne kurulacak. İkisi Faz 2'de FilterPy ile karşılaştırılarak ayrıca doğrulanacak.

## Ne çıktı

Buradaki bütün sayılar 2 Aralık 2026'daki kod koşularından alındı.

**Tablo 1, paketle** (300 Monte Carlo denemesi, tohum 42; konum RMSE'si, metre):

| Filtre | Dönüş öncesi | Dönüşte | Dönüş sonrası |
|---|---|---|---|
| Kalman, düşük q | 111 | 1.226 | 1.009 |
| Kalman, yüksek q | 189 | 254 | 194 |
| IMM, 2 CV modu | 138 | 252 | 172 |

Düşük q'lu Kalman filtresinde tepe hata 1.777 m (dönüşün sonunda), toparlanma süresi 78 s. Dokuz sayı, tepe hata ve toparlanma süresi önerideki değerlerle aynı.

**Yuvarlanmamış değerler** (dönüş öncesi / dönüşte / dönüş sonrası, metre):

| Filtre | Özgün betik (adımlı rota) | Paket (kesin rota) |
|---|---|---|
| Kalman, düşük q | 111,084 / 1.226,304 / 1.009,019 | 111,084 / 1.226,196 / 1.009,106 |
| Kalman, yüksek q | 189,175 / 253,907 / 194,084 | 189,175 / 253,900 / 194,089 |
| IMM, 2 CV modu | 138,146 / 251,677 / 171,806 | 138,146 / 251,670 / 171,813 |
| Tepe hata, düşük q | 1.777,299 | 1.777,296 |

İki sütun arasındaki küçük fark gerçek rotanın hesabından geliyor (en çok 1,1 m). Yuvarlanınca tablo aynı.

**Doğruluk kontrolleri:**

| Kontrol | Sonuç |
|---|---|
| Paket ile özgün betik, aynı ölçümler verilince | Kalman filtresinde fark 0; IMM'de en çok 5,5 × 10⁻¹² m |
| Kesin rota ile bağımsız sayısal hesap (0,01 s'lik adımlar, orta nokta yöntemi) | Fark en çok 0,33 mm |
| Kesin rota ile özgün betiğin rotası | Fark en çok 1,1 m |
| Kalman filtresinin oturmuş belirsizliği ile Riccati denkleminin çözümü | Bağıl fark en çok 7,9 × 10⁻¹³ |
| Eşleşen model testi (4.000 iz, 60 adım) | NEES ortalaması 4,008 (olması gereken 4); ölçülen konum hatası 157,6 m, filtrenin bildirdiği 156,8 m |

Tablodaki terimler:

- **Riccati denklemi:** Kalman filtresinin belirsizliği (kovaryans) bir süre sonra sabit bir değere oturur. Riccati denklemi bu değeri doğrudan verir. Filtre kodu ile denklem aynı sonuca varıyorsa filtrenin belirsizlik hesabı doğrudur.
- **Eşleşen model testi:** Veri, filtrenin varsaydığı modelle üretilir. Bu durumda Kalman filtresi en iyi filtredir ve gerçek hatası kendi bildirdiği belirsizlikle uyuşmalıdır.
- **NEES:** Hatanın, filtrenin bildirdiği belirsizliğe göre büyüklüğü. Durum dört sayıdan oluştuğu için ortalaması 4 olmalıdır. 4'ten büyükse filtre kendine fazla güveniyor, küçükse az güveniyor demektir.

**Testler hatayı yakalıyor mu?** Üç hata bilerek ve geçici olarak denendi; kod dosyaları değişmedi.

| Bilerek yapılan hata | Çıkan fark | Testin kabul sınırı |
|---|---|---|
| Kalman filtresinde ivme gürültüsü σa 0,5 yerine 0,5001 | 0,32 m | 10⁻⁶ m |
| IMM geçiş olasılığı 0,98 / 0,02 yerine 0,97 / 0,03 | 34,5 m | 10⁻⁶ m |
| Dönüşte yanlış yay formülü | 5.942 m | 1 cm |

Farklar kabul sınırının çok üstünde; bu büyüklükteki hatalar testlerden geçemez.

**Test kapsamı:** Paketteki 684 çalıştırılabilir satırın hepsi testler sırasında en az bir kez çalışıyor.

## Bitti ölçütlerinin kontrolü

| Ölçüt | Durum | Nasıl denetlendi |
|---|---|---|
| `pytest` geçiyor | Sağlandı | 73 test geçti (yaklaşık 2 saniye) |
| Ön simülasyon 111 / 1.226 / 1.009 m veriyor | Sağlandı | `scripts/run_preliminary.py` çıktısı ve regresyon testi |
| Paket iskeleti kurulu | Sağlandı | Klasörler plandaki ağaçla karşılaştırıldı; dokuz alt paketin hepsi var |
| Ortam README'deki adımlarla sıfırdan kurulabiliyor | Sağlandı | Aşağıdaki deneme |
| OpenSky başvurusu gönderildi | Bekliyor | Proje sahibinin işi |

**Sıfırdan kurulum denemesi:** Depoya girecek dosyalar boş bir klasöre kopyalandı (klasör yolu 75 karakter). README'deki Windows komutları yazıldığı gibi, sırayla çalıştırıldı.

| Adım | Sonuç |
|---|---|
| `python -m venv .venv` | Tamam |
| pip'i güncelleme | Tamam (pip 26.3) |
| PyTorch'u kurma (CUDA 13.2) | Tamam; `torch 2.15.0+cu132`, ekran kartını görüyor |
| `pip install -e ".[dev]"` | Tamam |
| `pytest` | 69 test geçti; sonradan eklenen dört testle yeniden koşuldu, 73 test geçti |
| `scripts/run_preliminary.py` | Tablo 1 aynı |

- Yeni ortamdaki 28 paketin sürümü, çalışma ortamındakilerle birebir aynı. `pip check` uyumsuzluk bulmadı.
- Kurulum yaklaşık 4 dakika sürdü. PyTorch dosyası (2,1 GB) pip'in önbelleğinden geldi; ilk kurulumda ayrıca indirilir.
- Ekran kartı olmayan bilgisayar için kuru deneme yapıldı (`pip install --dry-run`): PyTorch satırı atlanınca son komut PyTorch 2.15.0'ın işlemci sürümünü kendisi seçiyor.
- Linux komutları bu bilgisayarda denenemedi. PyTorch'un indirme dizininde aynı sürümün Linux dosyası olduğu doğrulandı.

## Kontrolde bulunanlar ve yapılan düzeltmeler

1. **Windows'ta yol uzunluğu:** İlk kurulum denemesi, yolu 116 karakter olan bir klasörde PyTorch adımında durdu. Sebep: PyTorch'un içindeki en uzun dosya yolu 132 karakter; klasör yolu uzun olunca Windows'un 260 karakterlik sınırı aşılıyor. Hesaba göre klasör yolu en çok 102 karakter olabilir. Proje klasörünün yolu 62 karakter, sorun yok. README'ye "yol 100 karakteri geçmemeli" notu eklendi.
2. **Python sürümü:** Sabitlenen numpy ve scipy sürümleri Python 3.12 istiyor. Plandaki "Python 3.11+" ifadesi "3.12+" yapıldı.
3. **`traffic` ve pandas:** `traffic` 2.13 Windows'ta kuruluyor, ama pandas 3.1.2 ile açılmıyor. pandas 2.3.3 ile açılıyor ve örnek uçuş okunuyor (16.005 satır). pip bu durumda `pyopensky` 2.20'nin pandas 3.1.1 ve üstünü istediğini bildiriyor. Sorun Windows'tan değil, pandas sürümünden kaynaklanıyor. Karar: Gerçek veri araçları Faz 6'da ana ortamdan ayrı bir sanal ortama kurulacak; OpenSky'dan veri indirme, erişim gelince ayrıca denenecek.
4. **Adımlı yörünge hesabı:** Planın ilk hâlinde gerçek rota 0,1 s'lik adımlarla hesaplanacaktı. Basit toplama yöntemiyle bu, 110 m/s hızda 11 m, 250 m/s hızda 25 m hata veriyor. Bu yüzden kesin formüle geçildi (plandaki 15. karar).
5. **Test edilmeyen satırlar:** Kapsam ölçümü beş kenar durumun test edilmediğini gösterdi (hatalı girdiler ve toparlanamayan filtre). Dört test eklendi, bir test genişletildi.
6. **Dolaylı bağımlılıklar:** `pyproject.toml` doğrudan kullanılan paketleri sabitliyor. Bunların kendi kullandığı yardımcı paketler sabit değil; bugünkü iki kurulumda aynı sürümler geldi. Sayıları etkileyen numpy, scipy ve PyTorch sabit.

## Sonraki fazlar için notlar

- **Faz 1:** Rastgele manevra üreteci `TrajectoryGenerator` arayüzünden türeyecek ve hazır `simulate_segments` fonksiyonunu kullanacak. Plandaki "Simülatörün doğrulanması" kontrollerinin çoğu (bağımsız ikinci hesap, geometri, işaret, etiket, gürültünün bağımsızlığı, eşleşen model testi) sabit senaryo için şimdiden test olarak duruyor; Faz 1'de rastgele izlere genişletilecek.
- **Faz 2:** Koşu kaydı altyapısı (`results/runs/`, `results/LOG.md`) orada kurulacak. Filtreler ön simülasyonda gerçek başlangıç durumundan başlıyor; ilk iki ölçümden başlatma Faz 2'de eklenecek.
- **Faz 3:** `GainNetwork` arayüzü öğrenilen filtreyle birlikte yazılacak. PyTorch kurulu ve ekran kartını görüyor.
- **Faz 6:** Gerçek veri araçları ayrı sanal ortamda (yukarıdaki 3. madde).

## Bekleyenler

- OpenSky hesabı ve "Request Data Access" formu (proje sahibi).
- Hocaya sorulacaklar: 10 Kasım sunumunun geri bildirimi; final teslim tarihi; rapor biçimi; final sunumunun süresi; kod teslimi; yapay zekâ araçlarıyla ilgili kural.
