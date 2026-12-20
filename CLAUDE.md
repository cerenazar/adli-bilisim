# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Yeni oturumda önce `agent.md`'yi oku:** güncel durum, sıradaki işler ve Ceren'in kararını bekleyenler orada.

# Türkçe Oltalama Kısa Mesajlarında Metin–Bağlantı–Sayfa Çelişki Tespiti

YZM365 Adli Bilişim dersi yıl sonu projesi · Samsun Üniversitesi · Ceren Azar (231118026)
Süre: 5 hafta (Aralık 2026) · Bireysel proje, kodlama Claude Code ile yapılıyor.

## Proje nedir?

Bir oltalama saldırısı üç parçadan oluşur:
1. Bir kurum adına konuşan **mesaj** ("PTT: Kargonuz adres hatası nedeniyle bekliyor…")
2. Bir **bağlantı** (birkaç gün önce kaydedilmiş bir alan adı)
3. O kurumu taklit eden bir **sayfa** (örneğin bir bankanın logosu ve giriş formu)

Saldırıyı ele veren çoğu zaman bu üç parça arasındaki **uyumsuzluktur**. Sistem, Türkçe oltalama
mesajlarında bu çelişkileri tespit eder ve her kararını gerekçesiyle veren **adli bir çelişki raporu** üretir.

Temel ilke: Sistem kesin hüküm vermez, adli bilişim uzmanının kararını destekler. Çıktı bir olasılık
değil, uzmanın tek tek doğrulayabileceği bulgulardır.

### Özgün katkı
- Türkçe çalışmalar ya yalnızca metne [4][5][6] ya da yalnızca URL'ye bakıyor. Üç kaynağı birlikte
  değerlendiren SmishX [3] ise İngilizce için geliştirilmiş. Bu proje, Türkçe oltalama için metin,
  bağlantı ve sayfayı birlikte ele alıyor.
- Türk kurumlarına özgü bir marka bilgi tabanı (PhishIntention [1] tabanı 277 marka ve büyük ihtimalle Türk kurumlarını kapsamıyor).
- Delil özetleri kayıtlı, adli rapor biçiminde çıktı.
- Taradığımız kaynaklarda mesaj + URL + sayfa üçlülerinden oluşan Türkçe bir veri seti bulunamadı.

## Hedefler (öneri formundaki hâliyle)

| Kod | Hedef | Başarı ölçütü | Zaman |
|---|---|---|---|
| H1 | Marka bilgi tabanı ve otomatik sayfa toplama altyapısı | En az 15 kurum için resmî alan adı, logo, anahtar sözcük; zararlı bağlantı listesinin API'den her gün taranması | 1. hafta |
| H2 | Eşleşmiş metin–bağlantı–sayfa üçlülerinden Türkçe veri seti | En az 150 etiketli üçlü; gerçek ve sentetik örnekler ayrı etiketli; her sayfa için SHA-256 | 1–3. hafta |
| H3 | Üç analiz modülü ve çelişki skoru | Makro-F1, tek kaynaklı referans modellerden (yalnızca metin, yalnızca URL) yüksek | 2–4. hafta |
| H4 | Açıklanabilir çelişki raporu ve değerlendirme | Örnek başına 30 sn altında PDF rapor; eşik analizi; hata incelemesi | 4–5. hafta |

Not: Gerçekçi doğrudan eşleşmiş (A+B düzeyi) üçlü sayısı 30–80 civarında olabilir. 150 hedefi C düzeyi
eşleşmelerle tamamlanır (bkz. "Eşleşme düzeyleri").

## Mimari

```
[Mesaj girişi]──┐
                ├─> Metin modülü: marka + niyet çıkarımı (Türkçe)
[URL]───────────┼─> URL modülü: alan adı özellikleri, punycode/IDN, marka benzerliği, alan adı yaşı
                ├─> Sayfa modülü: başlık, metin, logo → sayfanın taklit ettiği marka, form var mı
[Marka tabanı]──┘
                        │
                 Çelişki skoru (kaynaklar arası tutarsızlıklar)
                        │
                 PDF adli çelişki raporu (SHA-256, zaman damgası, gerekçeler, sınırlılıklar)
```

Örnek rapor cümlesi: "Mesaj PTT'den geldiğini iddia ediyor. URL ptt-kargo-takip.xyz adresine gidiyor,
alan adı 3 gün önce kaydedilmiş. Sayfada Ziraat Bankası logosu var. Üç kaynak birbiriyle çelişiyor."

## Veri kaynakları

### 1. URL'ler: T.C. Siber Güvenlik Başkanlığı (eski USOM) zararlı bağlantılar API'si
20.11.2026'da canlı test edildi, **anahtar gerekmiyor**. .txt listesi 1 Haziran 2026'da kaldırıldı.

```
GET https://siberguvenlik.gov.tr/api/address/index?type=domain&desc=PH&per-page=100&page=1
```
- Yanıt: `{totalCount, count, models: [...], page, pageCount}`
- Kayıt alanları: `id, url, type, desc, source, date, criticality_level, connectiontype`
- `desc=PH` → Oltalama (finans dışı), `desc=BP` → Bankacılık-Oltalama. Test günü PH: 110.519 alan adı.
- Kategori adları: `GET https://siberguvenlik.gov.tr/api/address-description/index`
- `type`: domain, url, ip, ip6
- **Dikkat:** İstekte `page` 1'den başlar, yanıttaki `page` 0'dan sayar.
- Kayıtlar en yeniden eskiye sıralı. Tarama sırasında sayfalar kayabilir; `id` ile tekilleştir.
- `per-page` için kesin üst sınır bilinmiyor (kaynaklar 1000 ile 9999 arasında çelişiyor). 100–1000 arası kullan.
- Arama: belgelenmiş `q` parametresi parça eşleşmesi yapar (`q=ngpmit` → `ngpmit.cc`). Araç: `collector/sgb_ara.py`
  (14.12.2026'da doğrulandı). Marka sözcüğüyle aramada sonuçlar gürültülü ("toki" → "otokiralama"); sayım URL modülüyle yapılır.
- `criticality_level` ölçeğinin yönü (1 mi 10 mu en kritik) doğrulanmadı.
- İnsan okunur liste: https://siberguvenlik.gov.tr/zararli-baglantilar
- Kullanım koşulları okunamadı; ham listeyi yeniden yayımlama, kaynak göstererek türetilmiş veri paylaş.

### 2. Sayfalar
- **Canlı tarama (asıl kaynak):** API'den gelen yeni alan adlarını her gün izole ortamda aç, ekran
  görüntüsü + HTML kaydet. Oltalama siteleri birkaç günde kapandığı için tarama 1. haftadan başlamalı.
  SmishX'in sayfa toplama kodu (MIT lisanslı) örnek alınabilir.
- **urlscan.io (kapanmış siteler için):** Herkese açık taramaların ekran görüntüsü ve DOM'u saklanıyor.
  Ücretsiz planda marka araması yok, alan adıyla ara (`page.domain:(a OR b OR …)`). Veritabanı kurmak
  için yazılı izin gerekiyor → akademik kullanım izni iste.
- **Araştırma veri setleri (tamamlayıcı):** PhreshPhish (Hugging Face, `lang` ve `target` alanları var),
  Zenodo 8041387, Mendeley CompPhish v4, PhishIntention. Türk markalı örnek sayısı bilinmiyor.
- Wayback Machine: oltalama sayfası arşivleme oranı muhtemelen düşük.

### 3. Mesajlar (en zor kısım)
- Hazır Türkçe setler (14.12.2026'da güncellendi). Hiçbirinde bağlantının sayfası yok; mesaj + URL + sayfa
  üçlüsü içeren Türkçe set hâlâ bulunamadı.
  - **Zenodo 10.5281/zenodo.23374309** (Özhan, Ekim 2026, CC BY 4.0, dosyalar erişim izniyle): 5.871 SMS
    (3.129 meşru, 2.600 spam, **142 oltalama**). Yeni toplananlar 944/192/142; geri kalanı 2015–16
    TurkishSMSCollection. Oltalamanın tamamı yeni, meşrunun %70'i eski → kaynak karışıklığı riski
    (açıklamadaki sayılardan hesaplandı, veride ölçülmedi). Tarih ve gönderici yok.
  - **Bulwark Bench TR** (Hugging Face `SavienWalker/bulwark-bench-tr`, CC BY 4.0): tek kişinin
    telefonundan 2024–2026, 434 SMS: 193 meşru (85'i bağlantılı, alan adları korunmuş), 112 reklam,
    125 yasa dışı bahis, bahis dışı gerçek oltalama yalnızca 4. Meşru ve bahis sınıfı için kaynak.
- **TurkishSMSCollection** (Karasoy & Ballı, 4.751 SMS): spam'lerin ~%57'sinde URL var ama
  2014–2016'dan yasal reklamlar, bağlantılar ölü. Yalnızca "reklam / meşru" sınıfı olarak kullanılabilir.
- **Gerçek mesajlar:** X'teki ekran görüntüleri, haber galerileri, Şikayetvar ("Kargo SMS Dolandırıcılığı"
  kategorisi), gönüllülerden gelen ekran görüntüleri. Elle toplanıp metne çevrilir.
  Metne çevirmede görsel destekli bir yapay zekâ modeli Tesseract'tan daha iyi sonuç veriyor.
- **Sentetik mesajlar:** Gerçek sayfalara LLM ile yazılmış Türkçe mesajlar. Her zaman `synthetic: true`
  olarak etiketlenir, ayrı raporlanır.
- 2025–2026 temaları: kargo/PTT adres hatası, HGS geçiş ücreti, e-Devlet/SGK borcu, banka/kart uyarısı,
  sahte yatırım, TOKİ. Dava/icra temalı mesajlarda genelde bağlantı yok.

### 4. Karşılaştırma için İngilizce kaynaklar
- IMC'25 "Fishing for Smishing" veri seti (CC BY 4.0, 95 Türkçe satır, URL'ler maskeli)
- Smishtank (mesaj + URL meta verisi, sayfa yok)
- SmishX (MIT kod; yayımlanan veri yalnızca metin)
- Phishpedia klasör yapısı (`info.txt` + `shot.png` + `html.txt`) sayfa kısmı için örnek alınabilir.

## Eşleşme düzeyleri
- **A:** Mesajdaki URL'nin sayfası canlıyken yakalandı.
- **B:** Mesajdaki alan adının urlscan.io'da arşivi var.
- **C:** Mesaj, aynı markayı ve temayı taklit eden başka bir sayfayla eşleştirildi.
Raporlarda başarım düzeylere göre ayrı verilir.

## Önerilen üçlü kaydı (başlangıç şeması)

```yaml
id: tr-0001
match_level: A            # A | B | C
synthetic: false
message:
  text: "PTT: Gonderiniz adres eksikligi nedeniyle bekletilmektedir. <URL>"
  claimed_brand: ptt
  theme: kargo            # kargo | hgs | edevlet | banka | yatirim | diger
  source_type: x_screenshot   # x_screenshot | sikayetvar | haber | gonullu | sentetik
  sender_type: alfanumerik    # alfanumerik | kisa_kod | gsm_numarasi(hash)
  collected_month: 2026-12
url:
  value: "hxxps://ptt-kargo-takip[.]xyz/adres"   # yayımlarken defang
  domain: ptt-kargo-takip.xyz
  sgb_id: 1195108          # varsa Siber Güvenlik Başkanlığı kaydı
  sgb_desc: PH
page:
  captured_at_utc: 2026-12-03T10:15:00Z
  is_live: true
  screenshot: pages/tr-0001/shot.png
  html: pages/tr-0001/html.txt
  sha256_screenshot: ...
  sha256_html: ...
  page_brand: ziraat       # sayfanın taklit ettiği marka
  has_login_form: true
labels:
  is_phishing: true
  contradictions: [message_vs_page_brand, domain_vs_claimed_brand]
```

## Güvenlik kuralları (zorunlu)
- Oltalama sayfaları **yalnızca izole ortamda** (sanal makine veya konteyner) açılır, kişisel makinede değil.
- Hiçbir forma veri girilmez, hiçbir düğmeye basılmaz, dosya indirilmez. Yalnızca ekran görüntüsü ve HTML alınır.
- Sayfalarda karşılaşılabilecek **mağdur verileri** (girilmiş şifreler, form kayıtları, oltalama kiti logları)
  asla kaydedilmez. 7545 sayılı Kanun md. 16/4 bunun için hapis cezası öngörüyor.
- Her toplanan dosyanın SHA-256 özeti ve UTC zaman damgası alındığı anda kaydedilir; analizler kopyalar üzerinde yapılır.
- API'ye saygılı istek: istekler arasında birkaç saniye bekle, HTTP 429'da geri çekil.
- Raporlarda "X markası N oltalama URL'siyle taklit ediliyor" denir, "X markası ihlale uğradı" izlenimi verilmez (md. 16/5).

## KVKK: pratik yaklaşım (karar: 01.12.2026)
Bu bir ders projesi, ürün değil; veri seti yayımlanmayacak, yalnızca derste teslim edilecek.
KVKK veri toplamayı ve hazır veri setlerini kullanmayı **engellemez**. Uygulanan kurallar yalnızca şunlar:
- Hazır veri setleri (Oltanom, TurkishSMSCollection, IMC25, PhreshPhish vb.) serbestçe kullanılır; lisansına uyulur, kaynak gösterilir.
- Mesajlar yalnızca açık kaynaklardan (X, Şikayetvar, haberler, hazır setler) toplanır; gönüllü toplanmadığı için
  açık rıza / aydınlatma metni / etik kurul gerekmez. (Gönüllüden toplanacaksa bu karar yeniden ele alınır.)
- Maskeleme (karar 14.12.2026; yayımlanmasa da uygulanır: veri hocaya teslim edildiğinde KVKK md. 28/1-(a)
  kişisel kullanım istisnası düşer, md. 28/1-(b) araştırma istisnası anonimleştirmeye bağlıdır). Araç:
  `messages/ekle.py`.
  - **Silinir:** ad soyad, TCKN, IBAN, kart no, e-posta (`<AD>`, `<TCKN>`…), kargo takip/sipariş no
    (`<TAKIP_NO>`); meşru mesajlarda ayrıca tutar (`<TUTAR>`).
  - **Takma ada çevrilir:** cep telefonu, sabit hat (başında 0/+90) ve gönderici numarası → `<TEL:xxxxxxxxxx>` (gizli anahtarlı
    HMAC-SHA256). Aynı numara hep aynı takma ada dönüşür, kampanya ilişkilendirmesi korunur. Anahtar
    `data/gizli/` altında kalır, paylaşılmaz.
  - **Dokunulmaz:** kurum adı, bağlantı, alan adı, alfanumerik gönderici başlığı, kurumsal numaralar (444, 0850).
  - Paylaşan kişinin kullanıcı adı tutulmaz.
  - Sayfalardaki mağdur verisi maskeleme konusu değildir: hiç kaydedilmez (md. 16/4).
- Ham veri (`data/`) GitHub'a gönderilmez (`.gitignore`).
- Bağlantısız "arayın" dolandırıcılık SMS'leri `saldiri_yolu: geri_arama` ile oltalama sınıfında tutulur
  (karar 20.12.2026); aramada verilen alan adı varsa ayrıca kaydedilir.
- Defang, ay düzeyine indirme, tekillik kontrolü, veri belgesi gibi **yayın kuralları uygulanmaz**.
- Sunumda bir slaytla "KVKK açısından ne yapıldı" anlatılır.

## Değerlendirme
- Metrikler: kesinlik, duyarlılık, makro-F1, karışıklık matrisi (doğruluk tek başına raporlanmaz).
- Referans modeller: yalnızca metin sınıflandırıcı, yalnızca URL sınıflandırıcı. İsteğe bağlı: PhishIntention (açık kod).
- Eşik analizi: çelişki skoru eşiği değiştikçe yanlış pozitif / yanlış negatif oranları.
- Ek deneyler (zaman kalırsa): IDN/punycode benzer alan adları (ı, ş, ğ, Kiril harfleri), LLM ile yazılmış mesajlar.

## Komutlar
```bash
uv sync                                            # bağımlılıklar (Python 3.13, uv; paket değil, modüller -m ile)
uv run pytest -q                                   # tüm testler
uv run pytest tests/test_metin_aktar.py::test_geri_arama_kaydi_ve_aramada_verilen_alan_adi -q   # tek test
uv run python -m collector.sgb                     # SGB'den yeni kayıtlar (artımlı)
uv run python -m collector.sgb_ara <terim>         # SGB'de alan adı arama (istekler arası ~3 sn)
uv run python -m crawler.run --limit 5             # sayfa yakalama (Docker gerekir; imajlar README'de)
uv run python -m messages.metin_aktar              # açık kaynak SMS alıntılarını aktar
uv run python -m messages.ekle --onerileri-yenile   # marka tabanı değişince mesajların otomatik marka/tema önerisini yenile
uv run python -m messages.sentetik                 # sentetik mesajlar (v1+v2; aynı sayfa için olanı atlar)
uv run python -m dataset.olustur                   # üçlüleri üret
uv run python -m dataset.onay                      # etiketlerin insan onayı (yerel sayfa, 127.0.0.1:8765); sonra olustur
uv run python -m eval.kaynak_kestirmesi            # K9: sınıf, kaynaktan/biçimden kestirilebiliyor mu
uv run python -m eval.kampanya_gruplari            # yakın kopya kampanya grupları, sınıf karışması
uv run python -m eval.altyapi_ozeti                # günlük toplama kanıtı (H1)
```
Toplama hattı `scripts/periyodik.sh` ile launchd üzerinden 2 saatte bir çalışır (SGB → RDAP → Docker'da
yakalama); günlük `data/logs/<gün>.log`. Lint/biçimlendirici tanımlı değil.

## Kod mimarisi (birden çok dosyaya yayılan kısım)
- **Toplama → delil:** `collector/sgb.py` ham API yanıtlarını dosyaya yazar, SHA-256 ve UTC zamanını
  `data/sgb.sqlite`'a (`sgb_kayit`, `calisma`) kaydeder; kayıtlar `id` ile tekilleşir. `analyzers/alan_yasi.py`
  RDAP yanıtlarını aynı veritabanına (`alan_kayit`) yazar.
- **Sayfa yakalama iki katmanlı:** `crawler/run.py` ana makinede çalışır ve sayfa AÇMAZ; `crawler/capture.py`'yi
  iki konteynerde başlatır: `tr_erisim` (internete açık ağ, tarayıcısız HEAD) ve `yakala` (internete çıkışı
  olmayan iç ağ, tek çıkış Tor konteyneri). Çıktı `data/pages/<…>/` (`shot.png`, `html.txt`, `info.json`);
  ana makine her dosyanın SHA-256'sını yeniden hesaplayıp konteynerin bildirdiğiyle karşılaştırır
  (`sayfa_yakalama` tablosu).
- **Marka tabanı ortak:** `brands/markalar.yaml` (resmî alan adları, anahtar sözcükler) üç analiz modülünün de
  girdisi. Modüller kural tabanlıdır ve her karar, metindeki/adresteki/sayfadaki kanıtı söyleyen bir cümleyle
  döner; adli rapor cümleleri bunlardan kurulacak.
  `analyzers/metin.py` (iddia edilen marka, tema, gizleme) · `url.py` (alan adında marka, IDN, PSL) ·
  `sayfa.py` (sayfanın taklit ettiği marka, form alanları; HTML yalnızca ayrıştırılır).
- **Mesajlar tek kapıdan girer:** her aktarıcı (`alintilar`, `imc25_aktar`, `bulwark_aktar`, `metin_aktar`,
  `sentetik`) `messages/ekle.py`'deki `kayit_olustur` + `ekle`'yi kullanır: maskeleme (KVKK), `metin_ozeti` ile
  tekillik, kaynağa bağlı gevşek tekillik, `birlestirilen` mükerrerler, kimlik = birleştirilenler dahil en büyük
  numara + 1 (silinen kimlik yeniden verilmez). Kayıtlar `data/messages/mesajlar.jsonl`; sınıflar
  oltalama/mesru/bahis/reklam (eski kayıtlarda boş = oltalama). `metin_aktar` girdisi
  `messages/raw/aday_metinler.jsonl` (gitignore); yeniden çalıştırmak güvenli, var olan kaydı yerinde günceller.
- **Üçlüler:** `dataset/olustur.py` mesajları sayfa yakalamalarıyla A/C düzeyinde eşler, üç modülü çalıştırır,
  çelişki etiketlerini `etiketleyen: otomatik_oneri` olarak önerir → `data/dataset/ucluler.jsonl`
  (şema `dataset/sema.md`). Markasız ama bağlantılı ve temalı gerçek mesajlar aynı temadaki sayfayla `C_tema`
  düzeyinde ayrı dosyaya (`tema_ucluler.jsonl`) yazılır; başarımı ayrı raporlanır. Mesajın `oneri` alanı eklendiği
  andaki metin modülüyle hesaplanır: `brands/markalar.yaml` değişince `--onerileri-yenile` çalıştırılmalı.
- **İnsan onayı:** `dataset/onay.py` parça parça onaylatır (sayfa: marka + istenen veri; mesaj: sınıf + marka + tema) ve
  kararları `data/etiketler/sayfa_onayli.jsonl` / `mesaj_onayli.jsonl`'a EKLER (son karar geçerli, önerisiyle birlikte).
  `olustur` insan kararını önerinin önüne koyar; mesajı ve sayfası onaylı üçlü `insan_onayi: true` olur.
- **Henüz yok:** `scoring/` (çelişki skoru, H3) ve `report/` (PDF rapor, H4).
- Ölçüm sonuçları `eval/sonuclar/` altında ve git'e girer; ham veri (`data/`, `messages/raw/`) girmez.

## Bekleyen işler / açık sorular
- (Yalnızca gönüllüden mesaj toplanırsa) Hocaya etik kurul onayı gerekip gerekmediğini sor.
- urlscan.io'dan akademik kullanım izni iste; ücretsiz planın geçmişe dönük arama süresi bilinmiyor.
- Siber Güvenlik Başkanlığı sitesindeki Yasal Uyarılar metnini tarayıcıda oku.
- Marka listesi: e-Devlet, PTT, Ziraat, Garanti BBVA, İş Bankası, Akbank, Yapı Kredi, VakıfBank, Halkbank,
  TEB, HGS/KGM, SGK, Yurtiçi Kargo, Aras Kargo, MNG Kargo, Turkcell, Türk Telekom, Vodafone… (resmî alan adları doğrulanacak).

## Çalışma şekli
- Açıklamalar Türkçe ve adım adım olsun. Ceren her modülü anlayıp sunumda savunabilmeli.
- Kod yazmadan önce yaklaşımı kısaca anlat; büyük kararları onaylat.
- Uydurma veri, sayı veya kaynak kullanma. Bilinmeyeni açıkça "doğrulanmadı" diye işaretle.

## Kaynaklar
[1] R. Liu, Y. Lin, X. Yang, S. H. Ng, D. M. Divakaran ve J. S. Dong, "Inferring phishing intention via webpage appearance and dynamics: A deep vision based approach," 31st USENIX Security Symposium, 2022, ss. 1633–1650.
[2] Y. Li vd., "KnowPhish: Large language models meet multimodal knowledge graphs for enhancing reference-based phishing detection," 33rd USENIX Security Symposium, 2024.
[3] Y. Wang vd., "Can you walk me through it? Explainable SMS phishing detection using LLM-based agents," SOUPS 2025.
[4] M. Turhanlar ve C. Acartürk, "Detecting Turkish phishing attack with machine learning algorithm," WEBIST 2021, ss. 577–584, doi: 10.5220/0010717900003058.
[5] H. E. Körpe, H. Y. Akıncı, B. Çelik, Ö. F. Erdem, E. Gülserliler ve Ş. Bahtiyar, "A lightweight approach for phishing email detection in Turkish with LLMs," MobiWIS 2025, LNCS 16066, Springer, 2026, ss. 189–200, doi: 10.1007/978-3-032-02060-4_13.
[6] O. Karasoy ve S. Ballı, "Spam SMS detection for Turkish language with deep text analysis and deep learning methods," Arabian Journal for Science and Engineering, 46(8), ss. 9361–9377, 2021, doi: 10.1007/s13369-021-06187-1.
[7] T.C. Siber Güvenlik Başkanlığı, "Zararlı bağlantılar listesi," https://siberguvenlik.gov.tr/zararli-baglantilar

Ayrıntılı araştırma: `docs/Siber Güvenlik Başkanlığı API erişimi.md`, `docs/Türkçe smishing veri kaynakları.md`
