# Üçlü kaydı şeması (H2)

Dosya: `data/dataset/ucluler.jsonl` (her satır bir üçlü). Üreten: `uv run python -m dataset.olustur`.
Girdiler: mesajlar `data/messages/mesajlar.jsonl`, SGB kayıtları ve sayfa yakalamaları `data/sgb.sqlite`,
sayfa etiketleri `data/etiketler/`. Üçlüler her çalıştırmada girdilerden baştan üretilir; elle düzenlenmez.

## Eşleşme düzeyleri

| Düzey | Anlamı | `url.kaynak` |
|---|---|---|
| **A** | Mesajdaki bağlantının alan adı SGB'de var ve sayfası canlıyken yakalandı. Sentetik mesajlar da A'dır: mesaj, yakalanan sayfanın gerçek adresi için yazıldı. | `mesaj` |
| **B** | Mesajdaki alan adının urlscan.io arşivi var. Henüz uygulanmadı. | — |
| **M** | Meşru üçlü (K5, taslak 20.12.2026): meşru mesaj + kendi bağlantısı + o alan adının **bugünkü ana sayfası** (`crawler/resmi_yakala.py`, aynı Tor/konteyner hattı). Bağlantının yolu maskeli olduğundan sayfa mesajın gösterdiği sayfa değildir. Ayrı dosyada: `data/dataset/mesru_ucluler.jsonl`. Sayfa yakalanamadıysa `page.is_live: false`. | `mesaj` |
| **C** | Mesajda bağlantı yok, maskeli ya da yakalanmamış. Aynı markayı ve temayı taklit eden başka bir canlı sayfayla eşleştirildi. `url` sayfanın adresidir, mesajın değil. | `sayfa_kaydi` |
| **C_tema** | (20.12.2026) Gerçek mesaj **marka iddia etmiyor** ama bağlantı içeriyor ve metinde tema kanıtı var ("teslimat bilgilerinizdeki hata… <URL>"). Aynı temadaki bir canlı sayfayla eşleştirildi. Marka mesajdan gelmediği için zayıf düzeydir: **ayrı dosyada** (`data/dataset/tema_ucluler.jsonl`, kimlik `tt-NNNN`), başarımı ayrı raporlanır, mesaj↔sayfa markası ilişkisi ölçülemez. | `sayfa_kaydi` |

**C düzeyinin kuralı:**
- Mesajın iddia ettiği marka ile sayfanın taklit ettiği marka aynı olmalı.
- Mesajın **içeriğinden** çıkan tema, sayfanın taklit ettiği markanın sektörüyle uyumlu olmalı. Mesaj teması iki
  yerden gelir: metin modülünün tema sözlüğü ya da IMC25 `scam_type`. Kargo ile e-ticaret yakın sayılır. Tema
  bilinmiyorsa eşleşmeye izin verilir ve `c_eslesme.tema_uyumu: bilinmiyor` yazılır.
- WhatsApp, Instagram, Snapchat yalnızca metin modülünden geliyorsa iddia sayılmaz. Bu adlar metinde çoğu zaman
  iletişim kanalıdır ("WhatsApp'tan yazın").
- Uygun birden çok sayfa varsa en çok veri isteyen seçilir; eşitlikte en eski yakalama. Böylece sonuç her seferinde
  aynıdır.
- Tema kuralı "farklı" dediği hâlde mesaj tek tek okunup kabul edilenler `ELLE_TEMA_KABUL` listesinde, gerekçesiyle
  (`c_eslesme.tema_uyumu: elle_kabul`, `elle_kabul_gerekcesi`). Hepsinde marka metinde açık, tema yalnızca IMC25'in
  kaba `scam_type` alanından ya da tek sözcükten geliyor (M0009, M0039, M0074; M0071 iş ilanı olduğu için reddedildi).

**C_tema düzeyinin kuralı:** mesaj gerçek, markasız, bağlantılı; tema metin sözlüğünden geliyor ve "diğer" değil.
Seçilen marka: temanın kendi adını taşıyan marka (edevlet, hgs), yoksa o temada en çok canlı sayfası olan marka
(kargo → PTT, banka → DenizBank, yatırım → Binance); markanın sayfası C'deki gibi seçilir. Metin modülünün
bulamadığı gizli marka iddiaları `C_TEMA_HARIC` ile elle dışarıda bırakılır (M0580: "e -d. E. V. L. E. T").

## Alanlar

```yaml
id: tr-0001
match_level: A                 # A | B | C | C_tema (ayrı dosya) | M (ayrı dosya)
synthetic: false               # mesaj sentetik mi (URL ve sayfa her zaman gerçek)
message:
  mesaj_id: M0001
  text: "..."                  # kişisel veriler maskeli: <AD> <TCKN> <TELEFON> <IBAN> <KART> <EPOSTA>
  claimed_brand: ptt
  claimed_brand_kaynagi: metin_modulu   # imc25 | metin_modulu | gonderen_adi | insan
  theme: kargo
  source_type: forum           # x_ekran | sikayetvar | haber | forum | imc25 | sentetik | diger
  channel: sms
  sender_type: bilinmiyor
  collected_month: 2026-12
  maskeler: []
url:
  value: https://ptt-kargo.xyz/a
  kaynak: mesaj                # mesaj | sayfa_kaydi (C düzeyi)
  domain: ptt-kargo.xyz        # kayıtlı alan adı (Public Suffix List)
  host: ptt-kargo.xyz
  sgb_id: 1200288
  sgb_desc: PH                 # PH: oltalama | BP: bankacılık oltalaması
  sgb_date: "2026-12-01 ..."
  kayit_tarihi: 2026-11-30     # RDAP; .tr ve paylaşımlı alanlarda null
page:
  yakalama_id: PG-...
  captured_at_utc: 2026-12-01T17:53:27Z
  is_live: true
  screenshot: data/pages/.../shot.png
  html: data/pages/.../html.txt
  sha256_screenshot: ...       # yakalama anında alınıp ana makinede yeniden doğrulanan özet (DB'den)
  sha256_html: ...
  sha256_info: ...
  butunluk_ok: true            # konteynerin bildirdiği özet = ana makinede hesaplanan özet
  page_brand: ptt
  page_brand_kaynagi: ajan_taslak   # insan | ajan_taslak | sayfa_modulu
  has_login_form: true
  istenen_veriler: [sifre, tckn]
  baslik: "..."
analiz:                        # üç modülün ham çıktısının özeti (çelişki skoru bunları kullanacak)
  metin: {iddia_edilen_marka, tema, sinyaller, gizleme}
  url:   {alan_markasi, resmi_marka, teknikler, bulgular, puan}
  sayfa: {sayfa_markasi, bulgular, tema}
c_eslesme:                     # yalnızca C ve C_tema düzeyinde
  {kural, mesaj_temasi, mesaj_temasi_kaynagi, sayfa_temasi, tema_uyumu}   # C (kural: ayni_marka_ve_tema)
  # tema_uyumu elle_kabul ise + elle_kabul_gerekcesi
  {kural: ayni_tema_markasiz, mesaj_temasi, mesaj_temasi_kaynagi, sayfa_temasi, secilen_marka, secim_kurali}  # C_tema
labels:
  is_phishing: true
  is_phishing_kaynagi: sgb_listesi
  contradictions: [domain_vs_claimed_brand, page_brand_vs_domain]
  etiketleyen: otomatik_oneri  # insan onayından sonra: insan
  insan_onayi: false
```

## Çelişki türleri

| Kod | Anlamı | Örnek |
|---|---|---|
| `message_vs_page_brand` | Mesajın iddia ettiği marka ≠ sayfanın taklit ettiği marka | Mesaj Yurtiçi Kargo diyor, sayfa PTT |
| `domain_vs_claimed_brand` | Mesaj X adına konuşuyor, alan adı X'in resmî alanı değil | "PTT:" mesajı, ptt-kargo.xyz |
| `domain_brand_vs_claimed_brand` | Alan adı başka bir markayı çağrıştırıyor | Mesaj Ziraat diyor, alan adında "garanti" |
| `page_brand_vs_domain` | Sayfa X'i taklit ediyor, alan adı X'in resmî alanı değil | MHRS sayfası 5555553535.sbs'te |

Etiketler otomatik **öneridir**. İnsan gözden geçirir, gerekirse düzeltir ve `insan_onayi: true` yapar.

Onay aracı: `uv run python -m dataset.onay`. Kararlar `data/etiketler/sayfa_onayli.jsonl` (yakalama_id → page_brand,
istenen_veriler) ve `mesaj_onayli.jsonl` (mesaj_id → sinif, iddia_edilen_marka, tema) dosyalarına eklenir; aynı parça için
son karar geçerlidir, her kararda o anki öneri ve hangi alanın değiştiği (`degisti`) saklanır. `olustur` bunları önerinin
önüne koyar (`claimed_brand_kaynagi` / `page_brand_kaynagi: insan`). Üçlü insan onaylı = mesajı VE (varsa) sayfası onaylı;
çelişki etiketleri onaylı parçalardan hesaplandığı için ayrıca onaylanmaz.
Yapay zekâ ön incelemesi: `data/etiketler/mesaj_ajan_inceleme.jsonl` (`etiketleyen: ajan_inceleme`; durum katiliyor /
itiraz / emin_degilim, önerdiği değişiklik, güven, gerekçe). Onay ekranında ipucu olarak görünür, itiraz edilenler önce
gelir; hiçbir zaman insan kararı sayılmaz, `olustur` bu dosyayı okumaz.
