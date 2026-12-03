# Türkçe Oltalama Kısa Mesajlarında Metin, Bağlantı ve Web Sayfası Arasındaki Çelişkilerin Açıklanabilir Tespiti

YZM365 Adli Bilişim yıl sonu projesi · Samsun Üniversitesi · Ceren Azar (231118026) · 2026-2027 Güz

Bir oltalama saldırısı üç parçadan oluşur: kurum adına konuşan bir **mesaj**, bir **bağlantı** ve o kurumu taklit
eden bir **sayfa**. Bu proje, Türkçe oltalama mesajlarında bu üç parça arasındaki çelişkileri bulur ve her kararını
gerekçesiyle veren, delil özetleri kayıtlı bir adli rapor üretir. Sistem kesin hüküm vermez; adli bilişim
uzmanının kararını destekler.

## Hedefler ve belgeler

| Hedef (öneri formu) | Belge |
|---|---|
| H1: Marka bilgi tabanı ve otomatik toplama altyapısı | [Marka tabanı](docs/Marka%20tabanı.md), [Toplama altyapısı](docs/Toplama%20altyapısı.md) |
| H2: Metin–bağlantı–sayfa üçlü veri seti | [Üçlü şeması](dataset/sema.md), [Sentetik mesaj üretimi](messages/sentetik_istem.md) |
| H3: Analiz modülleri ve çelişki skoru | [Metin modülü](docs/Metin%20modülü.md), [URL modülü](docs/URL%20modülü.md), [Sayfa modülü](docs/Sayfa%20modülü.md) |
| H4: Açıklanabilir adli rapor ve değerlendirme | (4–5. hafta) |
| İlerleme | [Haftalık rapor 1](docs/Haftalık%20rapor%201.md) |

## Klasörler

| Klasör | İçerik |
|---|---|
| `collector/` | SGB zararlı bağlantılar API'sinden artımlı toplama; ham yanıtlar SHA-256 özetiyle |
| `crawler/` | İzole Docker + Tor sayfa yakalayıcı (ekran görüntüsü, HTML, köken bilgileri, SHA-256) |
| `brands/` | Türk marka bilgi tabanı (`markalar.yaml`), alan adı doğrulama (ön kontrol, Wikidata, gerçek tarayıcı), logo toplama, onay listesi |
| `analyzers/` | Metin, URL, sayfa modülleri; alan adı yaşı (RDAP) |
| `messages/` | Mesaj kayıt aracı (otomatik maskeleme), IMC25 aktarımı, açık kaynak alıntıları, sentetik mesajlar |
| `dataset/` | Üçlü şeması ve eşleştirici |
| `eval/` | Ölçüm betikleri; sonuçlar `eval/sonuclar/` |
| `scripts/` | 2 saatte bir çalışan toplama döngüsü (launchd) |
| `tests/` | Birim testleri (`uv run pytest -q`) |
| `data/` | Ham veri: SGB kayıtları, sayfa yakalamaları, mesajlar, üçlüler. **Git'e girmez** (KVKK, 7545 s. Kanun md. 16/4). |

## Çalıştırma

```bash
uv sync                                          # bağımlılıklar
uv run pytest -q                                 # testler
uv run python -m collector.sgb                   # SGB'den yeni kayıtlar
uv run python -m crawler.run --limit 5           # yeni alan adlarının sayfaları (Docker gerekir)
uv run python -m dataset.olustur                 # üçlüleri oluştur
uv run python -m eval.marka_kapsami              # marka tabanının kapsamı
uv run python -m eval.altyapi_ozeti              # günlük toplama kanıtı
```

Sayfa yakalayıcının imajları: `docker build -t adli-oltalama-crawler:1.65.2 crawler/` ve
`docker build -t adli-oltalama-tor crawler/tor/`.

## Güvenlik ve etik kurallar
- Oltalama sayfaları yalnızca izole konteynerde, Tor üzerinden açılır; forma veri girilmez, tıklanmaz, dosya
  indirilmez.
- Mağdur verisi (kit logları, girilmiş bilgiler) hiçbir zaman kaydedilmez.
- Her toplanan dosyanın SHA-256 özeti ve UTC zamanı alındığı anda kaydedilir; analizler kopyalar üzerinde yapılır.
- Mesajlardaki kişisel bilgiler (ad, TCKN, telefon, IBAN) maskelenir; paylaşan kişinin kullanıcı adı tutulmaz.
- Raporlarda "X markası N oltalama URL'siyle taklit ediliyor" denir; "ihlale uğradı" izlenimi verilmez.

## Veri kaynakları
- T.C. Siber Güvenlik Başkanlığı zararlı bağlantılar listesi: https://siberguvenlik.gov.tr/zararli-baglantilar
- Oltanom (sentetik, CC BY 4.0), IMC25 "Fishing for Smishing" (Agarwal vd. 2025, CC BY 4.0),
  TurkishSMSCollection (Karasoy & Ballı), akuysal/turkishSMS-ds
- Wikidata ve Wikimedia Commons (marka alan adı çapraz kontrolü ve logolar; lisans bilgisi kayıtlı)
