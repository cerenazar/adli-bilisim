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
