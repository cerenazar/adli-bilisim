# Sonraya bırakılan fikirler (kapsam dışı, 02.12.2026)

Hocanın ilk aşama geri bildirimi: "bu tarz projelerden çok var". Önce öneri formundaki hedefler (H1–H4)
tamamlanacak; aşağıdakiler o zaman değerlendirilecek. Hiçbiri şu an raporda ya da kodda yok.

1. **Yaşam döngüsü ölçümü (Türkiye'ye özgü).** Bir oltalama alan adının kaydı → SGB listesine girişi →
   Türkiye'de erişim engeli → sayfanın kapanması → alan adının silinmesi.
   - Elde şimdiden işaret var: RDAP'ta kayıt ile listeye giriş arası medyan 2 gün. Türkiye'den erişim engeli
     ölçülen 463 yakalamanın 317'sinde engel vardı; bunların 70'inde sayfa yurt dışından hâlâ açıktı.
   - Gereken: yakalanan alanlara 2 saatte bir hafif yoklama (DNS, Türkiye'den HEAD, Tor'dan durum kodu).
   - Literatür taramasında (02.12.2026) Türkiye için böyle bir ölçüm bulunamadı.
2. **Kampanya / fail ilişkilendirme.** Alan adlarını aynı kite ya da faile bağlamak:
   - Kullanılacak izler: Telegram bot kimliği, aynı HTML/JS/favicon özetleri, kayıt kuruluşu ve kayıt günü,
     ortak kaynaklar.
   - Verimizde örnek kümeler var: `ptt-urunler-*.sbs` (5 alan, aynı mağaza), `cepteteb-online` /
     `my-homeip.de` (TEB), "Mali Eksen" haber yüzü.
   - Yöntem yurt dışında var (Forescout, arXiv 2509.13186); Türk SMS oltalaması için bulunamadı.
   - **Telegram botlarına `getUpdates` ile bağlanılmaz:** bu, mağdur verisi okumak demek (md. 16/4).
3. **Gizleme (cloaking) ölçümü.** Aynı sayfanın Türkiye'den mobil ziyaretçiye ve yurt dışından gelene farklı yüz
   gösterip göstermediği. Türkiye'den bakış kişisel IP gerektirebilir; risk ve etik açısından ayrıca
   düşünülmeli.
4. **Logo eşleştirme** (Phishpedia'nın logo bulucusu + Türk markalarının referans logoları): H3/H4'te
   değerlendirilecek. H1 yalnızca logo **kaydı** istiyor.
5. **Kanıt korelasyonu yöntemi (FEC, "Forensic Evidence Correlation"; 02.12.2026'da gelen bir öneri).**
   Çelişki skorunu (H3) ve adli raporu (H4) bir yönteme dönüştürme fikri. Öneri formuyla çelişmiyor; formdaki
   "çelişki ayrı bir özellik olarak ölçülür" ve "her karar hangi iki kaynak arasındaki çelişkiye dayanır"
   cümlelerinin derinleştirilmesi. Ana parçalar:
   - **Üç ayrı soru:** tutarlılık (kanıtlar uyumlu mu), köken (nereden, ne zaman, hangi araçla alındı),
     bütünlük (sonradan değişti mi). SHA-256 yalnızca bütünlüğü gösterir, kökeni göstermez.
   - **İlişki durumları:** her kaynak çifti (SMS–URL, SMS–sayfa, URL–sayfa, mesaj niyeti–sayfanın istediği
     veri, yönlendirme) için SUPPORTS / CONTRADICTS / UNKNOWN. Sayfa açılamadıysa UNKNOWN, çelişki değil.
   - **Kapsam ölçüsü:** değerlendirilebilen ilişki / toplam ilişki. Düşük kapsamda yüksek güvenli karar
     verilmez. Aynı kaynaktan türeyen bulgular bağımsız sayılmaz.
   - **Ek çelişki türleri:** yönlendirme uyumsuzluğu, içerik/niyet uyumsuzluğu (kargo mesajı → kart isteyen
     sayfa), yetersiz kanıt.
   - **Vaka paketi:** manifest (delil kimliği, SHA-256, UTC, kaynak URL, araç sürümü, işlem geçmişi), özet
     zinciriyle korunan olay günlüğü, aynı paketten yeniden analizin aynı sonucu verdiğini gösteren test.
   - **Değerlendirme:** meşru örnekler (önerilen 150 oltalama + 150 meşru; pilot olarak daha az), kampanya
     bazlı eğitim/test bölmesi, iki etiketleyici ve Cohen's kappa, ablation, eksik kanıt testleri.

   Elde zaten olanlar: SHA-256 + UTC ve ana makinede yeniden doğrulama; yakalama başına köken bilgileri
   (`info.json`: yönlendirme zinciri, HTTP başlıkları, TLS, Tor çıkışı, araç imajı); 4 çelişki türü;
   deterministik, kayıtlı HTML üzerinden çalışan modüller.

   Dikkat:
   - Ağırlıklar keyfi kalmamalı (eğitim kümesinde seçilmeli ya da duyarlılık analizi yapılmalı).
   - İkinci bir insan etiketleyici gerekir.
   - "İlk kez" iddiası yapılmaz.

   Önerideki kaynakların durumu (02.12.2026):
   - **SmishX (SOUPS 2025) doğrulandı:** 1.200 mesaj, %98,8 doğruluk, N=175 kullanıcı çalışması, bağlamsız
     ablation.
   - **"Digital Forensics and Phishing Defense: A Literature Review and Gap Analysis"** (MDPI JCP 6(4):116):
     başlık var, içerik okunamadı, iddiaları **doğrulanmadı**.
   - **"Enhanced Phishing Detection Using Multimodal Data (2026)":** **bulunamadı**.
