# Haftalık ilerleme raporu: 1. hafta

**Proje:** Türkçe Oltalama Kısa Mesajlarında Metin, Bağlantı ve Web Sayfası Arasındaki Çelişkilerin Açıklanabilir
Tespiti · YZM365 Adli Bilişim · Ceren Azar (231118026)
**Durum tarihi:** 02.12.2026 · Sayıların hepsi depodaki betiklerin çıktısıdır (her bölümde betik adı verilmiştir).

## 1. Özet: öneri formundaki hedeflere göre durum

| Hedef | Başarı ölçütü (öneri formu) | Bu hafta yapılan | Durum |
|---|---|---|---|
| **H1** (1. hafta) | ≥15 kurum için resmî alan adı, logo, anahtar sözcük; zararlı bağlantılar listesinin API'den her gün taranması | 51 kurum; 66 resmî alan adı; anahtar sözcükler; **46 kurum için insan tarafından seçilmiş 83 logo** (kaynak + SHA-256); SGB API'si **2 saatte bir** otomatik taranıyor | Ölçüt karşılandı. Alan adlarının insan onayı ve 5 kurumun logosu sürüyor |
| **H2** (1–3. hafta) | ≥150 etiketli üçlü; gerçek/sentetik ayrı; her sayfa için SHA-256 | Üçlü şeması, mesaj kayıt aracı (otomatik maskeleme), eşleştirici; 115 mesaj, 44 üçlü; her sayfada SHA-256 | Başladı (44/150, ~%29) |
| **H3** (2–4. hafta) | Üç modül + çelişki skoru; makro-F1 tek kaynaklı modellerden yüksek | Metin, bağlantı ve sayfa modülleri hazır ve ölçüldü (erken başlandı) | Çelişki skoru ve referans modeller 2. haftada |
| **H4** (4–5. hafta) | 30 sn altında PDF rapor; eşik analizi; hata incelemesi | — | Planlandığı gibi |

## 2. H1: Marka bilgi tabanı ve otomatik toplama altyapısı

**Marka tabanı** (`brands/markalar.yaml`):
- **51 kurum**: e-Devlet, PTT, HGS/KGM, SGK, 10 banka, 4 kargo firması, 3 operatör, TOKİ, MHRS, e-ticaret siteleri
  ve diğerleri. Her kurum için resmî alan adları ve anahtar sözcükler var. Anahtar sözcükler Türkçe karakterli ve
  ASCII yazımıyla birlikte tutuluyor.
- Gündelik dilde başka anlamı olan sözcükler ("garanti", "ziraat", "aras") ayrı tutuluyor.
- **Resmî alan adı doğrulaması:**
  - 55 alan adı otomatik ön kontrolden geçti (DNS, HTTPS, sayfa başlığında marka adı; `brands/dogrula.py`);
    43'ü başarılı.
  - Gerçek reklam SMS'lerinde görülen **11 ikincil alan** (ör. parafcard.com.tr, cardfinans.com.tr) markanın ana
    sitesine yönlendiği doğrulanarak eklendi.
  - Son kararı insan veriyor: `brands/onay_listesi.md`.
- **Logolar** (`brands/logo_topla.py`):
  - İki kaynaktan aday toplandı: kurumun kendi ana sayfası (logo görselleri, favicon) ve **Wikidata**.
  - Wikidata'da kurum, resmî sitesi (P856) alan adımızla birebir eşleşen öğe olarak bulundu; logosu (P154)
    Wikimedia Commons'tan lisans bilgisiyle indirildi.
  - **46 kurum için 181 aday dosya**; 27 kurumun Wikidata logosu var. Her dosyanın kaynağı, UTC indirme zamanı ve
    SHA-256 özeti kayıtlı.
  - Sitenin kendi logosu olmayan görseller (sponsor kulüp logoları, sosyal medya simgeleri) bir kuralla eleniyor;
    174 aday gerekçesiyle elendi. Kural, ilk toplamada Paribu için kulüp logoları ve Migros için Instagram simgesi
    gelmesi üzerine eklendi.
  - İlk insan incelemesi otomatik seçimin kusursuz olamayacağını gösterdi: alt marka logoları (TEB Bonus, Türk
    Telekom Selfy), kampanya görselleri. Asıl logo bu yüzden insan tarafından seçiliyor.
  - Asıl logolar insan tarafından seçildi (`brands/logolar/secim.html`): **46 kurum için 83 logo**. Seçim,
    dosya içeriğinin SHA-256 özetinin ilk 8 karakteriyle `markalar.yaml`'a yazıldı; logolar yeniden toplansa da
    seçim bozulmaz. Git'e yalnızca seçilen logolar ve tüm adayların kaynak kayıtları girer.
  - Bot koruması yüzünden 5 kurumun (HGS, Turkcell, Sahibinden, HepsiJet, Amazon) logosu otomatik alınamadı;
    tarayıcıyla kaydedilip araçla kayda geçirilecek. Paribu'nun asıl logosu sayfaya gömülü olduğu için yalnızca
    paylaşım görseli seçilebildi.

**Kurumların seçim gerekçesi** (`docs/Marka tabanı.md`, `eval/marka_kapsami.py`):
- Tabandaki kurumların gerçekten taklit edildiği dört bağımsız kaynakla ölçüldü: SGB alan adları, yakalanan
  sayfalar, IMC25 gerçek mesajları, Oltanom.
- 51 kurumun **49'u en az bir kaynakta, 32'si gerçek veride** görülüyor.
- Görülmeyen 2 kurumdan KGM için resmî uyarı duyurusu ve Şikayetvar şikâyetleri var. TOKİ için somut örnek
  doğrulanmadı.
- Veride görülüp tabanda olmayan kurumlar (Koç araç kiralama, FİLE Market, TÜVTÜRK…) aday olarak listelendi.

**Otomatik toplama** (`collector/sgb.py`, `crawler/`, `scripts/periyodik.sh`):
- SGB zararlı bağlantılar API'si (anahtarsız) **2 saatte bir** taranıyor (macOS launchd). Günlük çalışma
  kanıtı `eval/altyapi_ozeti.py` ile üretiliyor: 01.12'de 6, 02.12'de 6 çalışma. Öneri formunda
  "her gün" yazıyordu; oltalama sayfaları saatler içinde kapanabildiği için sıklık artırıldı.
- 28.11–02.12.2026 arasında **635 SGB kaydı**: 498 oltalama (PH), 137 bankacılık oltalaması (BP).
- Yeni alan adlarının sayfaları izole konteynerde açılıyor: **1.031 yakalama denemesi, 635 alan adı,
  126 alan adında canlı ve içerikli sayfa**.
- İçeriksiz sayfalar canlı sayılmıyor ve 6 saat sonra yeniden deneniyor:
  - 152 park sayfası (Plesk paneli, "Index of /"), 68 boş sayfa, 49 bot denetimi (yakalama sayısı).
  - Bu sayfalarda alan adı alınmış ama oltalama kiti henüz kurulmamış.
- Alan adı yaşı **RDAP** ile sorgulanıyor (`analyzers/alan_yasi.py`). Ham yanıtlar SHA-256 özetiyle saklanıyor.
  413 alan adında kayıt ile SGB listesine giriş arası **medyan 2 gün**; %74'ü 7 gün içinde listeye girmiş.

## 3. Delil bütünlüğü (ders kazanımı 1)

- Sayfalar **yalnızca izole Docker konteynerinde** açılıyor. Tarayıcı konteynerinin internete doğrudan çıkışı
  yok; tek çıkış Tor konteyneri. Tor çalışmıyorsa hiçbir sayfa açılmıyor.
- Her yakalamada ekran görüntüsü, tarayıcının oluşturduğu son HTML ve sunucunun ilk yanıtı kaydediliyor.
  **SHA-256 özeti ve UTC zamanı alındığı anda** konteyner içinde yazılıyor.
- Ana makine özetleri **yeniden hesaplayıp** konteynerin bildirdiğiyle karşılaştırıyor: **1.031 yakalamanın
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

**Üçlüler: 44** (`dataset/olustur.py`).

| Düzey | Gerçek mesaj | Sentetik mesaj |
|---|---|---|
| A (mesajın kendi bağlantısının sayfası) | 0 | 34 |
| C (aynı marka ve temadaki sayfa) | 10 | 0 |

- Tüm sayfalarda SHA-256 kayıtlı ve bütünlüğü doğrulanmış (44/44).
- 71 gerçek mesaj henüz eşleşmedi: markalarına (çoğunlukla Binance, DenizBank) ait canlı sayfa henüz yakalanmadı.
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
| Metin | Mesajın iddia ettiği marka, tema, baskı işaretleri, gizleme (Kiril harf, aralıklı yazım) | Oltanom test: kesinlik 1,00, duyarlılık 0,934 · IMC25 gerçek Türkçe: kesinlik 1,00, duyarlılık 0,732 · 2.215 kişisel SMS'te sözcük karışıklığı kaynaklı yanlış marka iddiası: 0 |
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
