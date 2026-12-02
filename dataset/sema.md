# Üçlü kaydı şeması (H2)

Dosya: `data/dataset/ucluler.jsonl` (her satır bir üçlü). Üreten: `uv run python -m dataset.olustur`.
Girdiler: mesajlar `data/messages/mesajlar.jsonl`, SGB kayıtları ve sayfa yakalamaları `data/sgb.sqlite`,
sayfa etiketleri `data/etiketler/`. Üçlüler her çalıştırmada girdilerden baştan üretilir; elle düzenlenmez.

## Eşleşme düzeyleri

| Düzey | Anlamı | `url.kaynak` |
|---|---|---|
| **A** | Mesajdaki bağlantının alan adı SGB'de var ve sayfası canlıyken yakalandı. Sentetik mesajlar da A'dır: mesaj, yakalanan sayfanın gerçek adresi için yazıldı. | `mesaj` |
| **B** | Mesajdaki alan adının urlscan.io arşivi var. Henüz uygulanmadı. | — |
| **C** | Mesajda bağlantı yok, maskeli ya da yakalanmamış. Aynı markayı ve temayı taklit eden başka bir canlı sayfayla eşleştirildi. `url` sayfanın adresidir, mesajın değil. | `sayfa_kaydi` |

**C düzeyinin kuralı:**
- Mesajın iddia ettiği marka ile sayfanın taklit ettiği marka aynı olmalı.
- Mesajın **içeriğinden** çıkan tema, sayfanın taklit ettiği markanın sektörüyle uyumlu olmalı. Mesaj teması iki
  yerden gelir: metin modülünün tema sözlüğü ya da IMC25 `scam_type`. Kargo ile e-ticaret yakın sayılır. Tema
  bilinmiyorsa eşleşmeye izin verilir ve `c_eslesme.tema_uyumu: bilinmiyor` yazılır.
- WhatsApp, Instagram, Snapchat yalnızca metin modülünden geliyorsa iddia sayılmaz. Bu adlar metinde çoğu zaman
  iletişim kanalıdır ("WhatsApp'tan yazın").
- Uygun birden çok sayfa varsa en çok veri isteyen seçilir; eşitlikte en eski yakalama. Böylece sonuç her seferinde
  aynıdır.

## Alanlar

```yaml
id: tr-0001
match_level: A                 # A | B | C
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
c_eslesme:                     # yalnızca C düzeyinde
  {kural, mesaj_temasi, mesaj_temasi_kaynagi, sayfa_temasi, tema_uyumu}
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
