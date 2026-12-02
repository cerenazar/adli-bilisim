# Marka bilgi tabanı (H1)

Dosya: `brands/markalar.yaml` · Logolar: `brands/logolar/` · Alan adı onayı: `brands/onay_listesi.md` ·
Kapsam ölçümü: `uv run python -m eval.marka_kapsami` (sonuç: `eval/sonuclar/marka_kapsami.json`)

## Öneri formundaki ölçüt ve durum (02.12.2026)

| Ölçüt | Durum | Kanıt |
|---|---|---|
| En az 15 kurum | **51 kurum** | `brands/markalar.yaml` |
| Resmî alan adı | 51 kurumun hepsinde; toplam **66 alan adı** | Otomatik ön kontrol `brands/dogrulama/2026-12-02.json`: 52'si başarılı, 14'ü bot koruması ya da başlık farkı nedeniyle elle bakılacak. İnsan onayı: `brands/onay_listesi.md` |
| Logo | **46 kurum, 83 logo**; insan tarafından seçildi | `markalar.yaml` → `logolar` (dosya özetinin ilk 8 karakteri); kaynak, UTC ve SHA-256: `brands/logolar/<id>/kaynak.json` |
| Anahtar sözcük | 51 kurumun hepsinde | Türkçe karakterli ve ASCII yazımlar; gündelik anlamı da olan sözcükler ayrı (`zayif_sozcukler`) |
| Listenin her gün otomatik taranması | 2 saatte bir (launchd) | `uv run python -m eval.altyapi_ozeti`: 01.12'de 6, 02.12'de 6 toplayıcı çalışması |

## Neden bu kurumlar? ("Türkiye'de sık taklit edilen")

Kurum listesinin ilk hâli öneri aşamasındaki araştırmadan geldi (CLAUDE.md: kargo/PTT, HGS, e-Devlet/SGK, bankalar,
operatörler, TOKİ). Sonra veride görülen kurumlar eklendi. Kurumların gerçekten taklit edildiği dört bağımsız
kaynakla ölçüldü:

| Kaynak | Ne sayıldı | Sonuç |
|---|---|---|
| SGB oltalama alan adları (gerçek, 28.11.2026'dan beri) | Alan adında URL modülünün bulduğu marka | 654 alan adının 91'inde tabandaki bir kurum |
| Yakalanan canlı oltalama sayfaları (gerçek) | Sayfanın taklit ettiği kurum | 130 sayfanın 36'sında tabandaki bir kurum |
| IMC25 Türkçe mesajları (gerçek) | Veri setinin `named_entity` etiketi | 49 mesajda tabandaki bir kurum |
| Oltanom (sentetik) | Mesajın adına konuştuğu kurum | Setteki 40 kurumun **hepsi** tabanda |

**Sonuç:** 51 kurumun **49'u** en az bir kaynakta, **32'si gerçek veride** (SGB, sayfa ya da IMC25) görülüyor.
Gerçek veride en çok görülenler: TEB (26 alan adı), Sahibinden (12 alan adı, 1 sayfa), PTT (11 alan adı,
4 sayfa), A101, MHRS, Trendyol, Binance (IMC25'te 20 mesaj), DenizBank, Halkbank.

**Hiçbir kaynakta görülmeyen 2 kurum:**
- **KGM (Karayolları):** Kendi sitesinde sahte borç SMS'lerine karşı uyarı duyurusu var ("Kamuoyunun Dikkatine",
  kgm.gov.tr, DuyuruDetay Parameter=2065). Şikayetvar'da Eylül–Ekim 2025'te "Karayolları Genel Müdürlüğü adına"
  gönderilmiş otoyol borcu SMS şikâyetleri okundu (02.12.2026). Ayrıca HGS temalı mesajların hedefi olduğu için
  tabanda tutuldu.
- **TOKİ:** Sosyal konut kurası teması nedeniyle eklendi. Bu tema 2025–26 için ön araştırmada geçiyor, ama somut
  bir oltalama örneği **doğrulanmadı**. Örnek bulunamazsa sınırlılık olarak raporlanacak.

**Yorum:** SGB alan adlarının yalnızca %14'ünde bir kurum adı geçiyor. Oltalama alan adlarının çoğu markasız:
araç kiralama, sahte mağaza, "101-extra" gibi kampanya adları. Bu yüzden tabanın asıl işlevi, kurum taklidi
yapan alt kümeyi tanımak; markasız dolandırıcılık bu projenin kapsamı dışında.

## Tabanın eksikleri (veride görülüp tabanda olmayanlar)

| Kurum | Nerede görüldü | Not |
|---|---|---|
| Koç (araç kiralama, "Koç Filosu") | 3 canlı sayfa | Sahte araç kiralama; resmî alan adı doğrulanmalı |
| FİLE Market | 2 canlı sayfa | Kart ve CVV isteyen sahte market sayfası |
| TÜVTÜRK | 1 canlı sayfa | Araç muayenesi teması |
| HSBC, Ahlatcı Yatırım | 1'er sayfa | |
| Boyner, Superonline, OKX, MediaMarkt | IMC25 | |

Bu kurumlar resmî alan adları doğrulanınca tabana eklenecek. Doğrulama yapılmadan alan adı yazılmaz.

## Nasıl güncellenir?
1. Kurum `markalar.yaml`'a eklenir: `id`, `ad`, `tema`, `resmi_alan_adlari`, `anahtar_sozcukler`, varsa
   `zayif_sozcukler`.
2. Alan adı ön kontrolü (`uv run python -m brands.dogrula`) ve onay listesi
   (`uv run python -m brands.onay_listesi_uret`) yenilenir, insan onaylar.
3. Logo adayları toplanır (`uv run python -m brands.logo_topla --marka <id>`) ve seçim sayfasından seçilir. Bot
   korumalı sitelerde logo tarayıcıyla kaydedilip `--elle <id> <dosya> <kaynak_url>` ile eklenir.
4. Kapsam yeniden ölçülür (`uv run python -m eval.marka_kapsami`).
