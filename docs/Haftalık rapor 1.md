# Haftalık ilerleme raporu: 1. hafta

**Proje:** Türkçe Oltalama Kısa Mesajlarında Metin, Bağlantı ve Web Sayfası Arasındaki Çelişkilerin Açıklanabilir
Tespiti · YZM365 Adli Bilişim · Ceren Azar (231118026)
**Durum tarihi:** 02.12.2026 · Sayıların hepsi depodaki betiklerin çıktısıdır (her bölümde betik adı verilmiştir).

## 1. Özet: öneri formundaki hedeflere göre durum

| Hedef | Başarı ölçütü (öneri formu) | Bu hafta yapılan | Durum |
|---|---|---|---|
| **H1** (1. hafta) | ≥15 kurum için resmî alan adı, logo, anahtar sözcük; zararlı bağlantılar listesinin API'den her gün taranması | **57 kurum**; 72 resmî alan adı (iki bağımsız otomatik kontrol); anahtar sözcükler; **46 kurum için insan tarafından seçilmiş 83 logo** (kaynak + SHA-256); SGB API'si **2 saatte bir** otomatik taranıyor; kurumların seçimi veriyle gerekçelendirildi | Ölçüt karşılandı. Alan adlarının insan onayı ve 11 kurumun logo seçimi sürüyor |
| **H2** (1–3. hafta) | ≥150 etiketli üçlü; gerçek/sentetik ayrı; her sayfa için SHA-256 | Üçlü şeması, mesaj kayıt aracı (otomatik maskeleme), eşleştirici; 115 mesaj, 45 üçlü; her sayfada SHA-256 | Başladı (45/150, %30) |
| **H3** (2–4. hafta) | Üç modül + çelişki skoru; makro-F1 tek kaynaklı modellerden yüksek | Metin, bağlantı ve sayfa modülleri hazır ve ölçüldü (erken başlandı) | Çelişki skoru ve referans modeller 2. haftada |
| **H4** (4–5. hafta) | 30 sn altında PDF rapor; eşik analizi; hata incelemesi | — | Planlandığı gibi |

## 2. H1: Marka bilgi tabanı ve otomatik toplama altyapısı

Ayrıntı ve tüm kanıtlar: `docs/Marka tabanı.md`. Durum: 02.12.2026, 18:10 UTC.

**Marka tabanı** (`brands/markalar.yaml`):
- **57 kurum**: 12 banka, 12 e-ticaret/market, 7 kamu kurumu (e-Devlet, SGK, GİB, UYAP, AFAD, EGM, TKGM),
  6 kargo (PTT dahil), 4 operatör, 3 kripto borsası, HGS/KGM, MHRS/e-Nabız, TOKİ, YEDAŞ, THY, TÜVTÜRK ve Türk
  kullanıcıları hedef alan 5 uluslararası platform (Netflix, Spotify, Snapchat, WhatsApp, Instagram).
- Her kurum için resmî alan adları ve anahtar sözcükler var. Anahtar sözcükler Türkçe karakterli ve ASCII
  yazımıyla birlikte tutuluyor. Gündelik dilde başka anlamı da olan sözcükler ("garanti", "ziraat", "file") ayrı
  tutuluyor.
- **Resmî alan adlarının (72) doğrulanması** üç adımda yapılıyor:
  1. Otomatik ön kontrol: DNS, HTTPS, yönlendirme, sayfa başlığında kurum adı (`brands/dogrula.py`).
     57'si geçti; 15'i bot koruması ya da boş başlık nedeniyle geçemedi.
  2. Bağımsız ikinci kaynak: Wikidata'nın "resmî web sitesi" (P856) kaydı (`brands/wikidata_capraz.py`).
     50'si doğru kurumla eşleşti; ilk adımda geçemeyen 15'in 9'u burada doğrulandı.
  3. Gerçek tarayıcı (`brands/tarayici_dogrula.py`): 1. adımdan geçemeyen 15 alan adı Docker'daki tarayıcıyla
     açıldı. Başlık, son adres, TLS sertifikası ve ekran görüntüsü kaydedildi. 9'unda başlıkta kurum adı var ve
     adres kurumun alanında kaldı.
  4. İnsan onayı: üç kanıt yan yana (`brands/onay_listesi.md`), sürüyor.
- **Logolar** (`brands/logo_topla.py`):
  - Kaynaklar: kurumun kendi ana sayfası, Wikidata (P154) ve Wikimedia Commons. Commons'tan gelenler lisans
    bilgisiyle alındı.
  - Her dosyanın kaynağı, UTC indirme zamanı ve SHA-256 özeti kayıtlı.
  - Sitenin kendi logosu olmayan görseller (sponsor kulüp logoları, sosyal medya simgeleri) bir kuralla elendi.
    Kural, ilk toplamada Paribu için kulüp logoları, Migros için Instagram simgesi gelmesi üzerine eklendi.
  - İnsan incelemesi otomatik seçimin kusursuz olamayacağını gösterdi (alt marka logoları, kampanya görselleri).
    Bu yüzden asıl logo insan tarafından seçildi: **46 kurum için 83 logo**.
  - Seçim, dosya içeriğinin SHA-256 özetinin ilk 8 karakteriyle `markalar.yaml`'a yazıldı; logolar yeniden
    toplansa da seçim bozulmaz.
  - JavaScript'le oluşan ya da düz isteğe boş dönen ana sayfalar gerçek tarayıcıyla açılıyor (`--tarayici`,
    sayfa yakalayıcının Docker imajı). Logosu CSS arka planında olan siteler için bu görseller de aday sayılıyor.
    Böylece HGS, Turkcell ve Superonline'ın logoları kendi resmî sitelerinden bulundu.
  - 11 kurumda seçim sürüyor: 9'unun adayı var. Sahibinden ve HepsiJet tarayıcıyı da bot denetimiyle
    durduruyor; logoları elle kaydedilecek.

**Kurumların seçim gerekçesi** (`eval/marka_kapsami.py`):
- Tabandaki kurumların gerçekten taklit edildiği dört bağımsız kaynakla ölçüldü: SGB alan adları, yakalanan
  sayfalar, IMC25 gerçek mesajları, Oltanom.
- 57 kurumun **55'i en az bir kaynakta, 39'u gerçek veride** görülüyor. En çok görülenler: TEB (27 alan adı),
  Sahibinden (15), PTT (11 alan adı, 4 sayfa), MHRS (5 sayfa), FİLE Market (6 sayfa, tek kit), Binance
  (IMC25'te 20 mesaj).
- **Veriden tabana eklenenler:** TÜVTÜRK, FİLE Market, HSBC Türkiye (canlı oltalama sayfalarında), Boyner,
  Superonline, OKX (IMC25). Resmî alan adları Wikidata'dan alınıp ön kontrolden geçirildi.
- Verimizde görülmeyen 2 kurumun da taklit edildiği resmî kaynaklarla belgelendi:
  - KGM'nin kendi uyarı duyurusu ve Şikayetvar şikâyetleri;
  - TOKİ'nin Eylül 2026'da kendi sitesinde yayımladığı "adımızı ve logomuzu kullanan SMS'lere itibar etmeyin"
    uyarısı.
- Eklenmeyenler gerekçesiyle listelendi: "Koç Filosu" hangi kurumu taklit ettiği belirsiz; Ahlatcı Yatırım'ın
  resmî alan adı doğrulanamadı.

**Otomatik toplama** (`collector/sgb.py`, `crawler/`, `scripts/periyodik.sh`):
- SGB zararlı bağlantılar API'si (anahtarsız) **2 saatte bir** taranıyor (macOS launchd).
  - Günlük çalışma kanıtı `eval/altyapi_ozeti.py` ile üretiliyor: 01.12'de 6, 02.12'de 8 çalışma.
  - Öneri formunda "her gün" yazıyordu; oltalama sayfaları saatler içinde kapanabildiği için sıklık artırıldı.
- 28.11–02.12.2026 arasında **752 SGB kaydı**: 602 oltalama (PH), 150 bankacılık oltalaması (BP).
- Yeni alan adlarının sayfaları izole konteynerde açılıyor: **1.481 yakalama denemesi, 752 alan adı,
  153 alan adında canlı ve içerikli sayfa** (02.12.2026 21:30 UTC).
- Açılamayan sayfaların nedeni ölçülüyor: Tor'dan açılmayan her adres aynı anda Türkiye'den de deneniyor.
  - Denemelerin %24,4'ünde alan adı artık çözülmüyor, yani kapanmış.
  - Altyapımızdan kaynaklanan kayıp yalnızca %0,3 (4 deneme).
  - Ayrıntı: `docs/Toplama altyapısı.md`.
- İçeriksiz sayfalar canlı sayılmıyor ve 6 saat sonra yeniden deneniyor:
  - 231 park sayfası (Plesk paneli, "Index of /"), 138 boş sayfa, 88 bot denetimi (yakalama sayısı).
  - Bu sayfalarda alan adı alınmış ama oltalama kiti henüz kurulmamış.
- Alan adı yaşı **RDAP** ile sorgulanıyor (`analyzers/alan_yasi.py`). Ham yanıtlar SHA-256 özetiyle saklanıyor.
  485 alan adında kayıt ile SGB listesine giriş arası **medyan 2 gün**; %72'si 7 gün içinde listeye girmiş.
- Güvenilirlik: Mac uykudan uyanınca Tor devresinin koptuğu bir durumda sistem hiçbir sayfayı Tor'suz açmadı
  (güvenlik kuralı çalıştı). Artık Tor otomatik yeniden başlatılıp yakalama yeniden deneniyor; düzeltme gerçek
  çalışmada doğrulandı (150 deneme, 22 canlı sayfa).

## 3. Delil bütünlüğü (ders kazanımı 1)

- Sayfalar **yalnızca izole Docker konteynerinde** açılıyor. Tarayıcı konteynerinin internete doğrudan çıkışı
  yok; tek çıkış Tor konteyneri. Tor çalışmıyorsa hiçbir sayfa açılmıyor.
- Her yakalamada ekran görüntüsü, tarayıcının oluşturduğu son HTML ve sunucunun ilk yanıtı kaydediliyor.
  **SHA-256 özeti ve UTC zamanı alındığı anda** konteyner içinde yazılıyor.
- Ana makine özetleri **yeniden hesaplayıp** konteynerin bildirdiğiyle karşılaştırıyor: **1.481 yakalamanın
  hepsinde uyumlu**.
- Forma veri girilmiyor, düğmeye basılmıyor, dosya indirilmiyor. Kit log dosyası olabilecek adresler
  (`.txt`, `.log`, `.zip`…) açılmıyor (7545 sayılı Kanun md. 16/4).
- Analizler kopyalar üzerinde yapılıyor; üçlü kayıtlarındaki özetler veritabanından geliyor.

## 4. H2: Üçlü veri seti

**Altyapı:**
- Şema: `dataset/sema.md`. Eşleşme düzeyleri: A (mesajdaki bağlantının sayfası canlıyken yakalandı), B
  (urlscan arşivi, sonra), C (aynı marka ve temadaki başka bir sayfa).
- Mesaj kayıt aracı (`messages/ekle.py`) şunları yapıyor:
  - **Otomatik maskeleme:** TCKN (resmî sağlama algoritmasıyla doğrulanan 11 hane), cep telefonu, IBAN, kart,
    e-posta, "Sayın AD SOYAD" kalıbı, mesaja konmuş avukat adları.
  - **Tekillik denetimi.**
  - Paylaşan kişinin kullanıcı adı ve gönderi bağlantısı tutulmuyor.
- Eşleştirici (`dataset/olustur.py`): mesaj → bağlantı → SGB kaydı → sayfa yakalaması. Her üçlüye üç modülün
  çıktısı ve önerilen çelişki etiketleri yazılıyor.

**Mesajlar (115):**

| Kaynak | Sayı | Not |
|---|---|---|
| IMC25 (Agarwal vd. 2025), Türkçe satırlar | 77 | Gerçek; markalar ve URL'ler veri setinde maskeli. Reklam satırları alınmadı. |
| Açık kaynak alıntıları (Ekşi Sözlük, Şikayetvar) | 4 | Gerçek; birebir alıntı. |
| Sentetik | 34 | Yakalanan **gerçek** sayfaların gerçek adresleri için yazıldı; `synthetic: true` |

**Üçlüler: 45** (`dataset/olustur.py`).

| Düzey | Gerçek mesaj | Sentetik mesaj |
|---|---|---|
| A (mesajın kendi bağlantısının sayfası) | 0 | 34 |
| C (aynı marka ve temadaki sayfa) | 11 | 0 |

- Tüm sayfalarda SHA-256 kayıtlı ve bütünlüğü doğrulanmış (45/45).
- 70 gerçek mesaj henüz eşleşmedi: markalarına (çoğunlukla Binance, DenizBank) ait canlı sayfa henüz yakalanmadı.
- 2 mesaj tema uyuşmadığı için eşleştirilmedi (ör. "Trendyol işe alım" mesajı, Trendyol alışveriş sayfası).
- Çelişki etiketleri şimdilik otomatik öneri; insan onayı bekliyor.

**Gerçek bir çelişki örneği:** Ekşi Sözlük'te paylaşılan bir mesaj **Yurtiçi Kargo** adına yazılmış
("koliniz adres nedeniyle gönderim merkezine iade edilmiştir…"). İki kullanıcı, bağlantının **PTT** görünümlü
sahte bir sayfaya gittiğini yazıyor. Bu, öneri formundaki "mesajın iddia ettiği kurum ile sayfanın taklit ettiği
kurum farklı" çelişkisinin gerçek hayattaki karşılığı.

**Gözlenen zorluk:** Açık kaynaklarda (Şikayetvar, forumlar, haberler) mesajlar çoğunlukla kısmen alıntılanıyor
ve bağlantı paylaşılmıyor ("güvenlik amacıyla linki paylaşmıyorum"). Tam metin ve bağlantı ekran görüntülerinde
kalıyor. Bu yüzden gerçek A düzeyi üçlüler için X'ten ekran görüntüsü toplanacak.

## 5. H3 için hazırlık: modüller

Üç modül de kural tabanlı ve her kararını gerekçesiyle veriyor (ders kazanımı 3). Ayrıntılar: `docs/Metin modülü.md`,
`docs/URL modülü.md`, `docs/Sayfa modülü.md`.

| Modül | Ne buluyor | Ölçüm |
|---|---|---|
| Metin | Mesajın iddia ettiği marka, tema, baskı işaretleri, gizleme (Kiril harf, aralıklı yazım) | Oltanom test: kesinlik 1,00, duyarlılık 0,934 · IMC25 gerçek Türkçe: kesinlik 1,00, duyarlılık 0,729 · 2.215 kişisel SMS'te sözcük karışıklığı kaynaklı yanlış marka iddiası: 0 |
| Bağlantı | Alan adının çağrıştırdığı marka ve taklit tekniği (birleşik ad, yazım hatası, homoglif/punycode, alt alan, gov.tr taklidi), alan adı yaşı, paylaşımlı barındırma | Oltanom test: kesinlik 0,994, duyarlılık 0,853, makro-F1 0,89 · gerçek reklam SMS bağlantılarında yanlış alarm %0,4 |
| Sayfa | Sayfanın taklit ettiği marka, formun istediği veriler, Telegram botu, analiz engelleme | 134 taslak etiketle uyum: marka 20/21, giriş formu kesinlik 0,96 · *(geliştirme kümesi; insan onaylı etiketlerle yeniden ölçülecek)* |

Ölçüm disiplini:
- Kurallar yalnızca eğitim bölümüne bakılarak geliştirildi; test bölümü bir kez, en sonda ölçüldü.
- Eşik, sentetik veriye göre değil, gerçek veriye göre seçildi. Örnek: bağlantı modülünde eşik 2 sentetik veride
  daha iyi görünüyordu, ama gerçek reklam bağlantılarının %42'sinde yanlış alarm veriyordu.

**İlk gözlem (02.12 sabahki 104 canlı sayfa):** 20 sayfa bir kurumu taklit ediyor ama alan adında hiçbir marka geçmiyor. Örnek:
`5555553535.sbs` adresinde MHRS randevu sayfası. Bu taklitler yalnızca sayfaya bakınca görülüyor. Projenin "üç
kaynağı birlikte değerlendirme" tezini destekleyen ilk veri bu.

## 6. Karşılaşılan sorunlar ve çözümler

| Sorun | Çözüm |
|---|---|
| Bazı alan adları Tor'dan gelen ziyaretçiyi google.com'a yönlendiriyor (gizleme) | Meşru siteye yönlenen yakalama canlı sayılmıyor, yeniden deneniyor |
| Alan adlarının çoğu ilk taramada boş ya da park sayfası | İçeriksiz sayfa tespiti eklendi, 6 saat arayla 3 deneme |
| Bağlantı modülünde gerçek SMS'lerde 55 yanlış alarm | Hepsinin markaların kendi ikincil alanları olduğu görüldü; doğrulanıp tabana eklendi (55 → 4) |
| Mac uykudan uyanınca Tor devresi kopuk, bir çalışmada hiç sayfa açılmadı | Tor'suz sayfa açılmadığı doğrulandı (güvenlik kuralı çalıştı); Tor otomatik yeniden başlatılıp yeniden deneniyor |
| Otomatik alan adı kontrolünde yanlış pozitif (bir ekmek firmasının sitesi başlığında "OK" geçtiği için eşleşti) | İnsan onayı zorunlu tutuldu |

## 7. Gelecek hafta (2. hafta) planı

1. **Çelişki skoru (H3):** üç modülün çıktısından çelişki skoru ve gerekçe listesi.
2. **Referans modeller (H3):** "yalnızca metin" (TF-IDF + lojistik regresyon) ve "yalnızca bağlantı"
   sınıflandırıcıları, aynı veri üzerinde makro-F1 karşılaştırması.
3. **Meşru (negatif) üçlüler:** makro-F1 için oltalama olmayan örnekler de gerekiyor. Markaların resmî
   bağlantılı gerçek reklam SMS'leri ile resmî sayfaları birleştirilecek.
4. **Üçlü sayısını artırmak (H2):** X'ten ekran görüntüsü toplama, insan onaylı sayfa etiketleri. Gece döngüsü her
   gün yeni sayfa yakaladıkça gerçek mesajlarla C eşleşmeleri de artacak.
5. **Etiket kalitesi:** taslak sayfa etiketlerinin insan tarafından gözden geçirilmesi ve ajan–insan uyumunun
   (Cohen's kappa) raporlanması.

## 8. Sınırlılıklar
- Gerçek mesajların çoğu (IMC25) maskeli; şimdilik yalnızca C düzeyinde eşleşebiliyor.
- Sentetik mesajları, metin modülünü de geliştiren model (Claude) yazdı. Bu yüzden metin modülünün başarımı
  sentetik mesajlarda ayrıca raporlanacak; kurallar bu mesajlara göre değiştirilmeyecek.
- Sayfa etiketleri henüz taslak (bir ajan tarafından yazıldı, insan onayı bekliyor).
- `.tr` uzantılı alanların yaşı RDAP ile sorgulanamıyor (IANA listesinde yok).
