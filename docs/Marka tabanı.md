# Marka bilgi tabanı (H1)

Dosya: `brands/markalar.yaml` · Logolar: `brands/logolar/` · Alan adı onayı: `brands/onay_listesi.md` ·
Kapsam ölçümü: `uv run python -m eval.marka_kapsami` (sonuç: `eval/sonuclar/marka_kapsami.json`)

**Durum tarihi: 02.12.2026, 18:10 UTC.** SGB verisi 2 saatte bir büyüdüğü için sayılar betik yeniden
çalıştırıldıkça değişir; her sayının kaynağı yanında yazılı.

## Öneri formundaki ölçüt ve durum

| Ölçüt (öneri formu, H1) | Durum | Kanıt |
|---|---|---|
| En az 15 kurum | **57 kurum** | `brands/markalar.yaml` |
| Resmî alan adı | 57 kurumun hepsinde; toplam **72 alan adı** | Üç otomatik kontrol (ön kontrol, Wikidata, gerçek tarayıcı) ve insan onayı: aşağıda |
| Logo | **46 kurum, 83 logo**; insan seçti | `markalar.yaml` → `logolar`; kaynak, UTC, SHA-256: `brands/logolar/<id>/kaynak.json` |
| Anahtar sözcük | 57 kurumun hepsinde | Türkçe karakterli ve ASCII yazımlar; gündelik anlamı da olan sözcükler ayrı (`zayif_sozcukler`) |
| Listenin her gün otomatik taranması | 2 saatte bir (launchd) | `uv run python -m eval.altyapi_ozeti`: 01.12'de 6, 02.12'de 8 çalışma; 1.481 yakalamanın hepsinde delil bütünlüğü doğrulandı. Yakalanamayan sayfaların yalnızca %0,3'ü altyapı kaynaklı |

### Resmî alan adlarının doğrulanması
Bir alan adının "resmî" sayılması için üç adım var:

| Adım | Ne yapıyor | Sonuç |
|---|---|---|
| 1. Otomatik ön kontrol (`brands/dogrula.py`) | DNS, HTTPS, yönlendirme, sayfa başlığında kurum adı | 72 alan adından 57'si geçti; 15'i bot koruması (Cloudflare), boş başlık ya da başlıkta farklı yazım nedeniyle geçemedi (`brands/dogrulama/2026-12-02.json`) |
| 2. Bağımsız ikinci kaynak (`brands/wikidata_capraz.py`) | Wikidata'da "resmî web sitesi" (P856) tam olarak bu alan adı olan kurum | 72 alan adından 50'si doğru kurumla eşleşti. Otomatik kontrolden geçemeyen 15'in 9'u burada doğrulandı (Turkcell, A101, Sahibinden, Yurtiçi…) (`brands/dogrulama/wikidata_2026-12-02.json`) |
| 3. Gerçek tarayıcı (`brands/tarayici_dogrula.py`) | 1. adımdan geçemeyen 15 alan adı Docker'daki tarayıcıyla açıldı: başlık, son adres, TLS sertifikası, ekran görüntüsü | 9'unda başlıkta kurum adı var ve adres kurumda kaldı (`brands/dogrulama/tarayici_2026-12-03.json`) |
| 4. İnsan onayı (`brands/onay_listesi.md`) | Üç kanıt yan yana; ekran görüntüsüne ve tarayıcıya bakarak son karar | Sürüyor |

- Wikidata'da karşılığı olmayan 6 alan adından 3'ü tarayıcıyla doğrulandı: pttavm.com, amazon.com.tr,
  superonline.net.
- Kalan 3'ü insan onayında özellikle kontrol ediliyor:
  - paraf.com.tr ve parafcard.com.tr: ekran görüntüsünde Paraf ve Halkbank logoları görülüyor.
  - hepsijet.com: bot denetimi sayfası açılıyor; sertifikanın konusu hepsiburada.com.

## Neden bu kurumlar? ("Türkiye'de sık taklit edilen")

İlk liste öneri aşamasındaki araştırmadan geldi: kargo/PTT, HGS, e-Devlet/SGK, bankalar, operatörler, TOKİ.
Sonra **veride taklit edildiği görülen kurumlar eklendi** (02.12.2026: TÜVTÜRK, FİLE Market, HSBC Türkiye,
Boyner, Turkcell Superonline, OKX). Bu eklemelerin resmî alan adları Wikidata'dan alındı ve ön kontrolden
geçirildi.

Kurumların gerçekten taklit edildiği dört bağımsız kaynakla ölçüldü:

| Kaynak | Ne sayıldı | Sonuç |
|---|---|---|
| SGB oltalama alan adları (gerçek, 28.11.2026'dan beri) | Alan adında URL modülünün bulduğu kurum | 737 alan adının 101'inde (%14) tabandaki bir kurum |
| Yakalanan canlı oltalama sayfaları (gerçek) | Sayfanın taklit ettiği kurum (taslak etiket, yoksa sayfa modülü) | 140 sayfanın 48'inde tabandaki bir kurum |
| IMC25 Türkçe mesajları (gerçek) | Veri setinin `named_entity` etiketi | 52 mesajda tabandaki bir kurum |
| Oltanom (sentetik) | Mesajın adına konuştuğu kurum | Setteki 40 kurumun **hepsi** tabanda |

**Sonuç:** 57 kurumun **55'i** en az bir kaynakta, **39'u gerçek veride** (SGB, sayfa ya da IMC25) görülüyor.
Gerçek veride en çok görülenler:

| Kurum | Görüldüğü yer |
|---|---|
| TEB | 27 alan adı |
| Sahibinden | 15 alan adı, 2 sayfa |
| PTT | 11 alan adı, 4 sayfa |
| A101 | 7 alan adı, 3 sayfa |
| MHRS | 6 alan adı, 5 sayfa |
| FİLE Market | 6 sayfa; aynı kit gleeze.com'un birçok alt alanında |
| Binance | IMC25'te 20 mesaj |
| DenizBank | IMC25'te 9 mesaj |
| Halkbank | IMC25'te 7 mesaj |

**Hiçbir kaynakta görülmeyen 2 kurum:**
- **KGM (Karayolları):** Kendi sitesinde sahte borç SMS'lerine karşı uyarı duyurusu var ("Kamuoyunun Dikkatine",
  kgm.gov.tr, DuyuruDetay Parameter=2065). Şikayetvar'da Eylül–Ekim 2025'te "Karayolları Genel Müdürlüğü adına"
  gönderilmiş otoyol borcu SMS şikâyetleri okundu (02.12.2026). HGS temalı mesajların hedefi.
- **TOKİ:** Kurumun kendi sitesinde, 14–25 Eylül 2026 kiralık sosyal konut başvuruları için yayımlanmış bir
  dolandırıcılık uyarısı var (toki.gov.tr/haber/tokiden-vatandaslara-onemli-uyari, 02.12.2026'da okundu): "TOKİ
  adını ve logosunu kullanarak telefon, SMS, WhatsApp ya da sosyal medya platformları üzerinden… ücret, kapora
  veya işlem bedeli talep eden kişilere kesinlikle itibar edilmemesi". Şikayetvar'da da "TOKİ Adını Kullanarak
  Gönderilen Sahte SMS" başlıklı bir şikâyet var. Henüz bizim verimizde yakalanmış bir TOKİ sayfası yok.

**Yorum:** SGB alan adlarının yalnızca %14'ünde bir kurum adı geçiyor. Oltalama alan adlarının çoğu markasız:
araç kiralama, sahte mağaza, "101-extra" gibi kampanya adları. Tabanın işlevi, kurum taklidi yapan alt kümeyi
tanımak; markasız dolandırıcılık bu projenin kapsamı dışında.

## Tabanın eksikleri (veride görülüp tabanda olmayanlar)

| Kurum | Nerede görüldü | Neden eklenmedi |
|---|---|---|
| "Koç Filosu" (araç kiralama) | 3 canlı sayfa | Hangi gerçek kurumu taklit ettiği belirsiz; sahte bir kiralama markası olabilir |
| Ahlatcı Yatırım | 1 canlı sayfa | Wikidata'da kaydı yok; resmî alan adı iki kaynakla doğrulanamadı |
| MediaMarkt, Twitter ve diğerleri | IMC25, birer mesaj | Tek örnek; oltalama değil reklam ya da siyasi mesaj |

## Bilinen sınırlılıklar
- **Logo:**
  - 11 kurumda asıl logo seçilmedi. 9'unun adayı var: HGS, Turkcell, Superonline, Amazon, TÜVTÜRK, FİLE, HSBC,
    Boyner, OKX. HGS, Turkcell ve Superonline'ınki gerçek tarayıcıyla resmî sitelerinden alındı (02.12.2026).
  - Sahibinden ve HepsiJet'in sitesi tarayıcıyı da bot denetimiyle durduruyor ve Wikimedia Commons'ta logoları
    yok. Logoları elle kaydedilecek (`--elle`).
  - Turkcell için Commons'taki aday asıl logo değil; resmî sitedeki adaylar seçilmeli.
- **Taslak etiketler:** Sayfa sayılarındaki kurum bilgisi kısmen ajan taslak etiketlerine dayanıyor; insan
  gözden geçirmesi sürüyor. Örneğin `hsbcau.jrni.com` HSBC'nin meşru randevu platformu olabilir.

## Nasıl güncellenir?
1. Kurum `markalar.yaml`'a eklenir: `id`, `ad`, `tema`, `resmi_alan_adlari`, `anahtar_sozcukler`, varsa
   `zayif_sozcukler`.
2. Doğrulama:
   - `uv run python -m brands.dogrula`
   - `uv run python -m brands.wikidata_capraz`
   - `uv run python -m brands.onay_listesi_uret`
   - insan onayı.
3. Logo:
   - `uv run python -m brands.logo_topla --marka <id>`.
   - Sayfa düz istekle boş geliyorsa `--tarayici --marka <id>` (gerçek tarayıcı, Docker).
   - Gerekirse `--commons <id> "File:..."` ya da `--elle <id> <dosya> <kaynak_url>`.
   - Seçim `brands/logolar/secim.html` sayfasından yapılır; seçilen kodlar `logolar` alanına yazılır.
4. Kapsam yeniden ölçülür: `uv run python -m eval.marka_kapsami`.
