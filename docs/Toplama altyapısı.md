# Otomatik toplama altyapısı (H1)

Bileşenler:
- `collector/sgb.py`: SGB toplayıcı
- `analyzers/alan_yasi.py`: alan adı yaşı (RDAP)
- `crawler/run.py` + `crawler/capture.py`: izole sayfa yakalayıcı
- `scripts/periyodik.sh` + `scripts/tr.samsun.adli-oltalama.plist`: zamanlayıcı

Çalışma kanıtı: `uv run python -m eval.altyapi_ozeti`

## Akış (2 saatte bir, macOS launchd)

```
launchd (StartInterval 7200 sn)
  └─ scripts/periyodik.sh
       1. collector.sgb       SGB API'sinden yeni PH (oltalama) ve BP (bankacılık oltalaması) kayıtları
       2. analyzers.alan_yasi yeni alan adlarının kayıt tarihi (RDAP), en çok 100
       3. crawler.run         yeni alan adlarının sayfaları, izole Docker konteynerinde
          a) MOD=tr_erisim   internete açık ağ, tarayıcısız: Türkiye'den ISS erişim engeli var mı (tek HEAD)
          b) MOD=yakala      internete ÇIKIŞI OLMAYAN iç ağ, tek çıkış Tor: ekran görüntüsü + HTML
       Günlük: data/logs/<UTC tarih>.log
```

## 1. SGB toplayıcı (`collector/sgb.py`)
- **Kaynak:** T.C. Siber Güvenlik Başkanlığı zararlı bağlantılar API'si (`siberguvenlik.gov.tr/api/address/index`).
  Anahtar gerekmiyor. Resmî OpenAPI şeması 01.12.2026'da indirildi (`collector/raw_samples/`).
- **Artımlı çekme:** son kayıttan bu yana çekilir; kayıtlar `id` ile tekilleştirilir (API'de sayfalar
  kayabiliyor).
- **Saygılı istek:** istekler arasında bekleme; HTTP 429 ve 5xx yanıtlarında üstel geri çekilme (10, 20, 40… sn).
- **Delil zinciri:** her ham API yanıtı olduğu gibi dosyaya yazılır (`data/sgb_raw/`); SHA-256 özeti ve UTC
  alınma zamanı veritabanına kaydedilir. JSON olmayan ya da şeması değişmiş yanıt da delil olarak saklanır.
- **Çıktı:** `data/sgb.sqlite`. Tablolar: `sgb_kayit` (alan adı/URL, kategori, SGB tarihi, ilk/son görülme UTC),
  `ham_yanit`, `calisma`.

## 2. İzole sayfa yakalayıcı (`crawler/`)
Oltalama sayfaları **kişisel makinede değil**, kısıtlı Docker konteynerinde açılır (CLAUDE.md güvenlik
kuralları).

| Önlem | Nasıl |
|---|---|
| İnternetten yalıtım | Tarayıcı konteyneri `--internal` Docker ağında: dışarıya doğrudan çıkışı yok. Tek çıkış, iki ağa bağlı Tor konteyneri (SOCKS5). Doğrulandı: iç ağdan 1.1.1.1 ve 8.8.8.8'e "Network is unreachable". |
| Gerçek IP'nin gizlenmesi | Sayfalar Tor üzerinden açılır, Türkiye çıkış düğümleri hariç (`ExcludeExitNodes {tr}`, GeoIP veritabanıyla). WebRTC/UDP sızıntısı tarayıcı ayarıyla kapalı. Tor çalışmıyorsa hiçbir sayfa açılmaz (kod 3); Tor yeniden başlatılıp bir kez daha denenir. |
| Konteyner kısıtları | `--cap-drop=ALL`, `no-new-privileges`, bellek/CPU/süreç sınırı, iş bitince silinir (`--rm`), her sayfa 180 sn ile sınırlı. |
| Mağdur verisi (7545 md. 16/4) | Forma veri girilmez, tıklanmaz, dosya indirilmez, açılır pencereler kapatılır. `.txt`, `.log`, `.zip` gibi kit log dosyası olabilecek adresler hiç açılmaz. Dizin gezinmesi yapılmaz. |
| Gerçekçi görünüm | Türkçe yerel ayarlı iPhone 13 profili: SMS bağlantıları telefonda açılır, kitler masaüstüne farklı içerik gösterebilir. |

**Her yakalamada kaydedilenler** (`data/pages/<çalışma>/<yakalama_id>/`):

| Dosya | İçerik |
|---|---|
| `shot.png` | Ekran görüntüsü |
| `html.txt` | Tarayıcının oluşturduğu son DOM |
| `ilk_yanit.html` | Sunucunun ilk yanıtı (ham) |
| `tr_erisim.json` | Türkiye'den erişim denemesi |
| `info.json` | Köken bilgileri: hedef ve son URL, yönlendirme zinciri, HTTP durumu ve başlıkları, TLS sertifikası, Tor çıkış IP'si, cihaz profili, UTC başlangıç ve yakalama zamanı, araç imajı sürümü (`adli-oltalama-crawler:1.65.2`), her dosyanın SHA-256 özeti |

**Delil bütünlüğü:**
- Özetler, dosyalar diske yazıldığı anda konteyner içinde alınır.
- Ana makine her dosyanın özetini **yeniden hesaplar** ve konteynerin bildirdiğiyle karşılaştırır
  (`sayfa_yakalama.butunluk_ok`). 02.12.2026 21:30 UTC itibarıyla 1.481/1.481 yakalamada uyumlu.

**Canlı sayılma kuralları:**
- **Gizleme (cloaking):** Bilinen meşru bir siteye (google.com, markanın resmî sitesi) yönlenen ziyaret, oltalama
  sayfası göstermemiştir; canlı sayılmaz, yeniden denenir. Başka bir şüpheli alan adına yönlenme oltalama
  zincirinin parçasıdır; canlı sayılır (`site_disi = 1`).
- **İçeriksiz sayfa:** boş DOM, park sayfası (Plesk, "Index of /", "domain for sale") ve bot denetimi ("Just a
  moment") canlı sayılmaz. 6 saat arayla en çok 3 kez denenir; kit sonradan kurulabilir.
- **Kilit:** aynı anda iki yakalama çalışmaz (dosya kilidi).

**Yakalanamayan sayfaların nedeni** (`eval/altyapi_ozeti.py`):
- Tor üzerinden açılamayan her adres için aynı anda Türkiye'den de bir deneme yapılıyor (`tr_erisim.json`).
- Böylece sayfanın açılmamasının nedeni ayrılabiliyor: alan adı kapanmış mı, yoksa sorun bizim altyapımızda mı?

| Sonuç (02.12.2026 21:30 UTC, 1.481 deneme) | Deneme | Oran |
|---|---|---|
| Canlı oltalama sayfası yakalandı | 153 | %10,3 |
| Alan adı çözülmüyor (DNS kaydı yok: kapatılmış ya da askıya alınmış) | 361 | %24,4 |
| Park/varsayılan sayfa | 231 | %15,6 |
| Sunucu yanıt vermedi (zaman aşımı, boş yanıt, bağlantı reddi) | 204 | %13,8 |
| Sunucu hata kodu döndü (HTTP 4xx/5xx) | 205 | %13,8 |
| Boş sayfa | 138 | %9,3 |
| Bot denetimi sayfası | 88 | %5,9 |
| Meşru siteye yönlendirme (gizleme) | 8 | %0,5 |
| Türkiye'den yalnızca ISS engel sayfası yanıt veriyor | 5 | %0,3 |
| **Türkiye'den açılıyor ama Tor'dan açılmadı (altyapı kaynaklı)** | **4** | **%0,3** |
| Neden ölçülmedi (Türkiye denemesi eklenmeden önceki ilk yakalamalar) | 84 | %5,7 |

- Yorum: sayfaların çoğu oltalama sitesinin kendisinden dolayı yakalanamıyor (kapanmış, kurulmamış, yanıt
  vermiyor). Altyapıdan kaynaklanan kayıp %0,3.
- Altyapı kaynaklı 4 denemenin 3'ü aynı dinamik DNS hizmetinde (my-homeip.com): bu hizmet Tor çıkış düğümlerini
  engelliyor olabilir (doğrulanmadı).

## 3. Alan adı yaşı (`analyzers/alan_yasi.py`)
- RDAP: WHOIS'in yerini alan, JSON döndüren resmî protokol. Sunucu adresi IANA önyükleme dosyasından alınır.
- Sunucuya yalnızca alan adı gönderilir.
- Ham yanıt `data/rdap/` altına yazılır; SHA-256 özeti ve UTC zamanı `alan_kayit` tablosunda tutulur.
- `.tr`, `.de`, `.ph`, `.se` uzantılarının RDAP sunucusu IANA listesinde yok. Paylaşımlı hizmetlerdeki
  (duckdns.org gibi) adreslerin yaşı ölçülemez.

## 4. Zamanlama ve sınırlılıkları
- launchd her 2 saatte bir çalıştırır (`RunAtLoad`: oturum açılınca da). Öneri formu "her gün" diyordu; oltalama
  sayfaları saatler içinde kapanabildiği için sıklık artırıldı.
- **Bilinen sınırlılık:** Mac pille uykuya geçerse o aralıktaki çalışma kaçar. 02.12.2026 sabahı bir çalışma bu
  yüzden yapılmadı. Toplayıcı artımlı çalıştığı için kayıt kaybolmaz; yalnızca sayfaların yakalanması gecikir.
  Mac şarjda ve uyanık tutulur.
- Günlük çalışma kanıtı: `eval/altyapi_ozeti.py`. Gün gün toplayıcı çalışmaları, yeni kayıtlar, yakalama
  denemeleri ve bütünlüğü doğrulanan yakalamalar.

## Testler
- `tests/test_sgb.py`: artımlı çekme, 429 geri çekilmesi, bozuk yanıtın delil olarak saklanması.
- `tests/test_crawler_run.py`: aday seçimi, riskli uzantılar, 6 saat/3 deneme kuralı, gizleme, içeriksiz sayfa.
- `tests/test_alan_yasi.py`: RDAP sorgusu, ham yanıt özeti, paylaşımlı alanların atlanması.
- `tests/test_altyapi_ozeti.py`: yakalanamama nedeninin Türkiye erişim denemesiyle ayrılması.
