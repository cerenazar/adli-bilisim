# Hazır veri setleri incelemesi (01.12.2026)

Dosyalar `data/external/` altında (git dışı). İndirme anındaki SHA-256 özetleri: `data/external/KAYNAKLAR.sha256`.
Setlerin içindeki betikler indirilmedi ve çalıştırılmadı; yalnızca veri dosyaları ve README'ler alındı.

| Set | Satır | Gerçek mi | Bizim için ne var | Projedeki rolü |
|---|---|---|---|---|
| **Oltanom** (HF, CC BY 4.0) | 7.781 mesaj (4.231 oltalama), 5.977 URL | **Hayır, %100 sentetik** (şablonla üretilmiş) | Her mesajda `claimed_sender` (iddia edilen kurum), `url`, `url_technique` (combosquatting, gov_spoof, homoglyph...), `scenario`, `tactics`; 3 kanal (SMS 4.907, WhatsApp 1.517, e-posta 1.357). Meşru tarafta oltalamayla aynı kelimeleri kullanan "zor negatifler" var. Oltalama mesajlarının %79'unda URL var. | Metin modülünün geliştirilmesi ve testi (marka ve niyet çıkarımı). C düzeyi üçlülerin sentetik mesaj tarafı: `synthetic: true`. |
| **IMC25** (GitHub, CC BY 4.0) | 33.869 satır, **95 Türkçe** | **Evet, gerçek** | Türkçe satırlar: 42 bankacılık (25'i Binance), 30 diğer, 13 spam, 6 devlet, 4 telekom. Metindeki markalar `<NAMED_ENTITY>` ile maskeli ama ayrı `named_entity` sütununda yazılı. 42 satırda `<URL>` var; URL'ler maskeli. | Gerçek Türkçe mesajlarla metin modülünü sınama. `named_entity`, iddia edilen marka için hazır bir etiket. |
| **TurkishSMSCollection** (GitHub, lisans belirtilmemiş) | 4.751 (2.536 spam, 2.215 normal) | Evet, gerçek ama 2015–2016 | 1.438 spam satırında URL veya alan adı var; örneklerin hepsi yasal kampanya mesajı (Turkcell, teknosa, bit.ly). Ön incelemeyle aynı sonuç: oltalama değil reklam. | Negatif sınıf ("reklam" ve "normal"). |
| **akuysal/turkishSMS-ds** (HF) | 850 (420 spam, 430 legitimate) | Evet, gerçek ama 2011–2013 | Operatör ve banka pazarlaması. | Negatif sınıf. Etiketler gözden geçirilmeli (ön araştırmada bir oltalama mesajının "meşru" etiketli olduğu görülmüştü). |

## Notlar
- Oltanom'un URL'leri üretilmiş benzer alan adları; gerçek tehdit göstergesi değiller ve **ziyaret edilmeyecekler**.
  Sayfa tarafı her zaman SGB'den gelen gerçek alan adlarıyla doldurulacak.
- Oltanom'un README'si kendi baseline'ı için şunu söylüyor: TF-IDF + lojistik regresyon "kargo", "kod",
  "iade" gibi kelimeleri oltalama sanıyor ve zor negatiflerde yanılıyor (F1 0,87, kesinlik 0,77). Bu, projenin
  "yalnızca metin" referans modelinin neden yetersiz kalacağını gösteren hazır bir argüman.
- Oltanom'un test bölümü şablon bazında ayrılmış: test şablonları eğitimde hiç geçmiyor. Bu ayrımı koruyacağız.
- Kaynak gösterimi: Oltanom için README'deki BibTeX; IMC25 için Agarwal vd., IMC 2025.

## İngilizce setler (13.12.2026)

Amaç: Hocanın isteğiyle, en yakın İngilizce çalışma olan SmishX'in (Wang vd., SOUPS 2025) verisinde sonuç almak ve
diğer İngilizce setlerle setler arası deney yapabilmek. Dosyalar `data/external/` altında, SHA-256 özetleri
`KAYNAKLAR.sha256` dosyasında. Yalnızca veri dosyaları alındı.

| Set | Satır | Ne var | Lisans | Durum |
|---|---|---|---|---|
| **SmishX** (`smishx/`) | 1.200 (622 meşru, 319 spam, 259 smishing) | `SMS, label, if_URL, if_phone, if_email`. Sayfa yok. | MIT | İndirildi (commit 116a8c8) |
| **SP24**, Nahapetyan vd., IEEE S&P 2024 (`sp24/`) | 68.029 mesaj + kampanya dosyası | Açık SMS ağ geçitlerinden, VirusTotal/APWG ile işaretlenmiş; URL'ler ve ilk/son görülme zamanı. **Yalnızca zararlı**, kumarhane spam'i de "phishing" sayılmış. Çok dilli. | MIT | İndirildi |
| **UCI SMS Spam Collection** (`uci_smsspam/`) | 5.574 (4.827 ham, 747 spam) | 2011, yalnızca spam/ham; URL oranı düşük. | CC BY 4.0 | İndirildi |
| **Mendeley, Mishra & Soni** (`mendeley/`) | 5.971 (4.844 ham, 489 spam, 638 smishing) | URL/e-posta/telefon bayrakları. | CC BY 4.0 | İndirildi (Cloudflare otomatik indirmeyi engellediği için tarayıcıdan elle). Etiket yazımı tutarsız (`Smishing`/`smishing`) |
| Smishtank, SpamHunter, SMISH_DT | | | Lisans belirsiz / yok | İndirilmedi |

### Bulgular
- **SmishX seti bağımsız değil.** URL'ler çıkarılıp metinler karşılaştırıldığında SmishX'in zararlı mesajlarının
  **365/578'i** (161/259 smishing, 204/319 spam) SP24'te birebir var. Makalenin "%48'i yakın tarihli bir çalışmadan"
  dediği kaynak büyük ihtimalle SP24. SmishX'in "meşru" etiketlediği 16 mesaj SP24'te "phishing" olarak geçiyor;
  etiket tanımları setten sete değişiyor.
- **SmishX'in iki sınıfı farklı dönemlerden geliyor.** SmishX'in 622 meşru mesajının 535'i Mendeley'de, 487'si
  UCI'de (2011) birebir var; Mendeley'in kendisi de büyük ölçüde UCI'den oluşuyor (5.822 benzersiz metnin 4.944'ü).
  Zararlıların çoğu ise SP24'ten (2022–2023). Yani meşru taraf ağırlıkla 2011 sohbet mesajı, zararlı taraf 2020'ler
  kampanyası; bir model oltalamayı değil dönemi ve kaynağı öğrenebilir ("lor", "ok" gibi sözcükler meşru tarafın en güçlü
  işaretleri çıktı). Setler arası deneyde ortak mesajlar test kümelerinden çıkarılmalı.
- **Basit kestirme:** SmishX setinde "URL varsa zararlı" kuralı tek başına %92,5 genel doğruluk veriyor (meşru
  mesajların %11'inde, zararlıların %96'sında URL var). TF-IDF + lojistik regresyon, şablonlar ayrı tutulan 5 katlı
  çapraz doğrulamada %98,1 (SmishX tam: %98,8; bağlamsız GPT-4o: %96,0). Hızlı ölçüm: tek tohum, ayar araması yok;
  ML veride eğitiliyor, SmishX eğitilmeden çalışıyor. Projeye henüz eklenmedi.
- **Canlı URL ölçümü yapılmış:** arXiv 2604.11429 (Nisan 2026, sistematik derleme) 15 smishing setinde URL'lerin
  canlı/park durumunu ölçmüş (SMISH_DT deposu). Ancak HTML veya ekran görüntüsü saklamamış; yalnızca durum kodu, boyut ve
  park bilgisi var. "İlk biz ölçtük" denmez, bu çalışma kaynak gösterilir.
- **SmishX verisi yeniden kullanılıyor:** arXiv 2607.11707 (Temmuz 2026) etiketleri yeniden denetlemiş (smishing 259 → 287)
  ve SmishX'i yeni modellerle çalıştırmış; yalnızca özet parçaları okundu, sayılar **doğrulanmadı**.
- **Dile uyarlama emsali:** KorSmishing Explainer (EMNLP 2024 Industry), Korece için LLM tabanlı açıklamalı tespit.
- Mesaj + URL + sayfa üçlüsü yayımlayan İngilizce bir set taradığımız kaynaklarda bulunamadı.
