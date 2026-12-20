# Sentetik mesaj üretimi (sürüm: sentetik-v1, 02.12.2026)

**Neden:** Gerçek oltalama SMS'lerinin çoğu açık kaynaklarda bağlantısız ya da kısmen alıntılanıyor; tam metin
ve bağlantı genelde ekran görüntülerinde kalıyor. Bu yüzden yakalanan gerçek sayfaların her biri için, o sayfanın
**gerçek SGB adresini** içeren bir Türkçe mesaj yazıldı. Bu üçlülerde **URL ve sayfa gerçek, mesaj sentetiktir**.
Hepsi `sentetik: true` ve `kaynak_turu: sentetik` olarak işaretlenir; başarım gerçek örneklerden **ayrı**
raporlanır (öneri formu H2: "gerçek ve sentetik örneklerin ayrı etiketlenmesi").

**Üreten:** Claude (model kimliği `claude-opus-5-5`), Claude Code oturumu içinde. Mesajlar `messages/sentetik.py`
dosyasında sabit bir liste olarak durur; yeniden üretim aynı listeyi kaydeder (rastgelelik yok).

**Her sayfa için verilen bilgi:** sayfanın başlığı, sayfa modülünün bulduğu marka, sayfanın istediği veriler,
SGB adresi. Mesaj, sayfanın vaat ettiği şeyle tutarlı yazıldı (kampanya sayfasına kampanya mesajı, giriş
sayfasına hesap uyarısı).

**Yazım kuralları:**
1. 2025–2026'da Türkiye'de görülen temalar: kargo/adres hatası, kampanya/indirim, kredi teklifi, fatura/kesinti,
   randevu iptali, hesap güvenliği, "Param Güvende" ödemesi (CLAUDE.md, veri kaynakları bölümü).
2. Gerçek alıntılardaki üslup örnek alındı (`messages/alintilar.py`, IMC25): kısa, aciliyet bildiren, çoğu zaman
   Türkçe karaktersiz (ASCII) yazım. Yaklaşık yarısı ASCII, yarısı Türkçe karakterli.
3. Gönderen başlığı çeşitlendirildi: "PTT AVM:", "[A101]", başlıksız, marka sonda imza olarak.
4. Gerçek kişi adı, telefon, TCKN, IBAN kullanılmadı.
5. Bağlantı, sayfanın SGB'deki adresinin kendisidir (gerçek oltalama SMS'lerinde olduğu gibi defang edilmeden).

**Bilinen yanlılık riski:** Mesajları yazan model, metin modülünün kurallarını da yazan modeldir. Mesajlar
modülün sözlüğüne göre "kolay" yazılmış olabilir. Bu yüzden:
- metin modülünün başarımı sentetik mesajlarda ayrıca raporlanır, asıl ölçüm gerçek mesajlardır;
- sentetik mesajlar metin modülünün geliştirilmesinde kullanılmaz (kurallar bu mesajlara göre değiştirilmez).

**Kapsam dışı bırakılan sayfalar:** sayfa modülünün markasını yanlış bulduğu `nixihe.shorts.gy` (URL kısaltıcı
sitesi, entegrasyon logoları yüzünden "Amazon"). Aynı mobilya mağazası sayfasını gösteren `ptt-urunler-*.sbs`
alanlarından yalnızca ikisi alındı.

## sentetik-v2 (20.12.2026)

Aynı kurallar, aynı üretici. Amaç: ana üçlü sayısını 150'ye tamamlamak (75 gerçek C + 16 C_tema + 59 sentetik;
sentetik payı %39). Henüz sentetik mesaj yazılmamış canlı sayfalardan, markası sayfa başlığında açık olan 25 sayfa
seçildi, 19 markaya yayıldı (FİLE, TÜVTÜRK ×2, A101, DenizBank, Hazine ve Maliye/e-Devlet, MHRS ×2, TEB,
Garanti BBVA, İş Bankası ×2, sahibinden, Koop Market, Akbank ×2, Ziraat, KGM, HGS, TKGM, BİM, Yapı Kredi,
Halkbank, Instagram, TOKİ). Mesaj, sayfanın başlığı ve istediği verilerle tutarlı yazıldı.

**Seçim dışı:** sayfa başlığı markayla uyuşmayanlar (Sobamaks → "yurtici", Limitsiz AVM → "sgk", kariyer sayfası
→ "turkcell", HepsiKredi → "qnb"), başlığı boş ya da genel olanlar ("Home", araskargos.com), eğitim demosu
olduğunu söyleyen sayfa (ziraatbankcomtr.tuttd.com), Rusça A101 sayfası, APK indirme sayfası (Aptoide), haber
sitesi görünümlü sayfa. Aynı kitin kopyalarından (FİLE 41, TÜVTÜRK 20) en çok 2 sayfa alındı.
