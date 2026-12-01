# Ek kaynak notları (01.12.2026)

Bir yapay zekâ arama özetinden alınan kaynak önerileri. Bağlantıların erişilebilirliği 01.12.2026'da
kontrol edildi; **içerikleri henüz incelenmedi**. Projede kullanmadan önce her biri açılıp
kontrol edilmeli. Önceki araştırmayla (`docs/Türkçe smishing veri kaynakları.md`) çelişen yerler
aşağıda belirtildi.

## Hazır Türkçe veri setleri

| Kaynak | Bağlantı | Erişim kontrolü | Not |
|---|---|---|---|
| Oltanom Turkish Phishing Synthetic | https://huggingface.co/datasets/Oltanom/turkish-phishing-synthetic | Var (HF API). Lisans CC BY 4.0; `language_creators: machine-generated`; 10K–100K satır; 18.10.2026'da oluşturulmuş | Özete göre SMS / WhatsApp / e-posta kanalları, e-Devlet, banka, kargo dahil 40+ kurum. **Tamamı sentetik**: projede yalnızca `synthetic: true` olarak ve gerçek örneklerden ayrı raporlanarak kullanılabilir. URL/sayfa içerip içermediği incelenmedi. |
| TurkPhish v2 (Kaggle, Türkçe oltalama e-posta) | Verilen bağlantı yalnızca Kaggle "Cyber Security" etiket sayfası: https://www.kaggle.com/datasets?tags=17181-Cyber+Security | **Doğrulanmadı**: veri setinin kendi sayfası bulunamadı | E-posta seti; proje SMS odaklı. Varlığı ve içeriği ayrıca aranmalı. |
| Turkish SMS Collection (Karasoy & Ballı) | https://github.com/onrkrsy/TurkishSMS-Collection · https://www.kaggle.com/datasets/onurkarasoy/turkish-sms-collection | GitHub deposu var | 2.536 spam + 2.215 normal. **Çelişki:** özet spam'leri "spam/oltalama" diye tanımlıyor; önceki araştırmanın satır satır incelemesine göre spam'lerin çoğu 2015–2016 yasal reklamları, gerçek oltalama neredeyse yok. Projedeki rolü: negatif / "ticari reklam" sınıfı. |
| akuysal/turkishSMS-ds (Uysal vd. 2013) | https://huggingface.co/datasets/akuysal/turkishSMS-ds | Var (HF API) | 850 satır. Önceki araştırma: spam kısmı operatör/banka pazarlaması, en az bir oltalama mesajı "meşru" etiketli. Etiketler yeniden gözden geçirilmeli. |

## Güncel örnek toplama kanalları

- **Şikayetvar ve forumlar:** Önerilen arama ifadeleri: "HGS borç SMS", "kargo teslim edilemedi mesajı", "e-Devlet iade SMS", "mahkeme icra mesajı".
  Not: Önceki araştırmaya göre dava/icra temalı mesajların çoğunda bağlantı yok (geri arama dolandırıcılığı), bu yüzden URL odaklı veri seti için öncelik düşük.
- **X / Reddit:** #dolandırıcı, #phishing, #smishing ve banka/kargo adlarıyla yapılan aramalar. KVKK kuralları (`CLAUDE.md`) geçerli: kullanıcı adı, gönderi bağlantısı ve kişisel bilgiler tutulmaz.
- **Siber güvenlik blogları:** AltaySec Akademi örnek şablonları: https://akademi.altaysec.com.tr/blog/phishing-ornekleri (sayfa erişilebilir, içerik incelenmedi). Blog örnekleri gerçek mesaj mı, uydurma şablon mu, ayrıca kontrol edilmeli.
- **Akademik kaynak:** https://dergipark.org.tr/en/download/article-file/4882417 (DergiPark PDF, erişilebilir; başlığı ve içeriği incelenmedi).

## Depolama ve gizlilik önerileri (özetten)

- Sütunlar: metin, kanal (SMS / e-posta / WhatsApp), hedef_kurum, etiket. Bu alanlar projenin üçlü şemasında zaten var (`message.theme`, `message.claimed_brand`, `labels`). "Kanal" alanı eklenebilir.
- Kişisel bilgileri maskele. Projede kullanılan jetonlar `<AD>`, `<TCKN>`, `<TELEFON>` (`CLAUDE.md`), özetteki `[ISIM]` / `[TELEFON]` değil.
- Bağlantılara tıklanmaz. Projede sayfalar yalnızca izole Docker konteynerinde açılıyor (`crawler/`).
- Google Sheets önerisi uygun değil: anonimleştirilmemiş ham veri buluta konmaz (`CLAUDE.md`, KVKK bölümü).
