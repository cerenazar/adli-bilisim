# Metin modülü: iddia edilen marka, tema ve baskı işaretleri

Kod: `analyzers/metin.py` · Testler: `tests/test_metin.py` · Ölçüm: `eval/metin_marka.py`

## Ne yapıyor?
Bir mesajı alır, şunları döndürür:

| Çıktı | Örnek | Ne işe yarar |
|---|---|---|
| `iddia_edilen_marka` | `ptt` | Çelişki skorunun "mesaj kim adına konuşuyor" girdisi |
| `marka_adaylari` + `kanitlar` | `ptt` ← "ptt" sözcüğü, gönderen konumunda, 3,0 puan | Adli rapordaki gerekçe |
| `tema` | `kargo` | Mesaj ile sayfa teması tutarlı mı |
| `sinyaller` | aciliyet: "24 saat"; ödeme talebi: "tl" | Rapordaki "baskı unsurları" |
| `urller` | `https://ptt-kargo.xyz/a` | URL modülüne gider |
| `gizleme` | aralıklı yazım "B i n a n c e", Kiril harfi, "Vodafoe" | Filtre atlatma girişimi, kendisi bir bulgu |

## Adımlar (sunumda anlatılacak sıra)
1. **Gizleme çözümü.** Görünmez karakterler silinir, Latin harfe benzeyen Kiril/Yunan harfleri (homoglif)
   çevrilir, "B i n a n c e" birleştirilir. Ne bulunduysa `gizleme` alanına yazılır.
2. **URL'ler ayrılır.** Alan adındaki marka (`ptt-kargo.xyz`) mesajın iddiası sayılmaz. Sayılsaydı
   "mesaj PTT diyor, bağlantı PTT'ye ait değil" çelişkisi hiç görülemezdi. Alan adı URL modülünün işidir.
3. **Normalleştirme.** Türkçe küçük harf (I→ı, İ→i), ardından ASCII (ş→s, ı→i). "PTT", "Ptt", "pTT" aynı olur.
4. **Marka arama.** Marka tabanındaki (57 kurum) anahtar sözcükler aranır:
   - Kısa sözcükler (ptt, teb, bim) tam sözcük olmalı: "tebrikler" TEB sayılmaz; "TEB'den" ve "PTTden"
     sayılır. Kesmesiz yalnızca ünsüzle başlayan ekler kabul edilir ("gib"+"i" = "gibi" olmasın diye).
   - Uzun sözcüklere ek gelebilir: "Trendyoldan".
   - **Zayıf sözcükler** ("garanti", "ziraat", "yurtiçi", "hepsi burada", "tarım kredi") gündelik dilde de
     geçer. Yalnızca açık gönderen başlığında ("Garanti:", "[Ziraat]") marka iddiası oluşturur.
   - **Konum:** gönderen başlığı ("PTT:") ve ilk 30 karakter +2 puan, son 40 karakter (imza) +1.
     Eşit puanda metinde önce geçen marka seçilir.
   - **Bozuk yazım:** 1 harf farkı ("Vodafoe", "Zirat Bankası", "Turk Tlekom") yakalanır ve gizleme bulgusu
     olarak raporlanır. Yanlış alarmı önleyen kurallar: ilk harf aynı; bozuk parça en az 5 harf; sözcük gerçek
     bir Türkçe sözcük değil (`brands/yaygin_sozcukler.txt`, 341 sözcük: "pazarlama" Pazarama sayılmaz);
     kökten sonra yalnızca Türkçe ek ("microsoft" Migros sayılmaz); çok sözcüklü adlarda kısa parçalar tam
     eşleşmeli ("ek devlet" e-Devlet sayılmaz); bozuk yazım tek başına gövdede iddia oluşturmaz.
5. **Tema ve sinyaller.** Küçük, okunabilir sözlüklerle (kod içinde `TEMA_SOZLUGU`, `SINYAL_SOZLUGU`).

**Neden makine öğrenmesi değil?** Her karar bir sözcüğe ve konuma dayanıyor, uzman tek tek doğrulayabilir.
Makine öğrenmesi modeli H3'te "yalnızca metin" referans modeli olarak ayrıca kurulacak.

## Ölçüm (01.12.2026)
Kurallar yalnızca Oltanom **train** bölümüne bakılarak geliştirildi; **test** bölümü bir kez, en sonda ölçüldü.

| Veri | Mesaj | Kesinlik | Duyarlılık | F1 |
|---|---|---|---|---|
| Oltanom train (geliştirme) | 4.069 | 0,982 | 0,959 | 0,970 |
| **Oltanom test** | 1.434 | **1,000** | **0,934** | **0,966** |
| ↳ yalnızca oltalama | 591 | 1,000 | 1,000 | 1,000 |
| ↳ yalnızca meşru | 843 | 1,000 | 0,887 | 0,940 |
| **IMC25 gerçek Türkçe** (tabandaki markalar) | 59 | **1,000** | **0,729** | 0,843 |

**Gerçek kişisel mesajlarda yanlış alarm:** TurkishSMSCollection'ın 2.215 "Normal" mesajında (insanlar arası
SMS) 13 marka iddiası çıktı. 13'ü de markanın gerçekten anıldığı mesajlar ("PTT ile mi gönderdiniz?",
"A101'e uğramam lazım"); sıradan bir sözcüğün marka sanıldığı durum **0**. Not: modül "marka anılıyor" ile
"mesaj o marka adına konuşuyor" ayrımını yapmaz; bu yüzden şüpheli mesajlara uygulanmak üzere tasarlandı.

Hata incelemesi:
- **Oltanom test'teki kaçırmaların tamamı** (95 mesaj) Netflix/Instagram/WhatsApp adına yazılmış meşru
  "Yeni giriş bildirimi" e-postaları: metinde marka adı **hiç geçmiyor**, marka yalnızca e-posta başlığında.
  Modülün marka iddia etmemesi doğru davranış; etiket metin dışı bilgiye dayanıyor.
- Train'deki kaçırmalar da aynı türden: "Sayın müşterimiz, kargonuz gümrükte… https://mng-…" mesajlarında
  marka yalnızca URL'de. Bu, projenin tam da yakaladığı durum: metin kimseyi iddia etmiyor, URL MNG diyor.
- Train'de tek gerçek hata grubu: "SGK işlemlerinizi e-Devlet Kapısı üzerinden…" (73 mesaj, tek şablon).
  İki kurum birden geçiyor, önce geçen seçiliyor. Şablona özel kural yazılmadı (aşırı uyum riski);
  sınırlılık olarak raporlanır. Çelişki modülü ilk iki adayı birlikte değerlendirebilir.
- IMC25'teki kaçırmalar veri setinin maskelemesinden: "<URL>nance kullanıcısı" (Binance adı maskeli).
- IMC25'te 4 mesajda gizleme bulundu (aralıklı yazım, Kiril harf).

## Bağımsız sınama (02.12.2026)
Bir ajan modülü elle yazdığı gerçekçi Türkçe mesajlarla zorladı ve 12 hata buldu; hepsi düzeltildi ve
`tests/test_metin.py` içine gerileme testi olarak eklendi (67 test). Öne çıkanlar: "pazarlama" → Pazarama,
"Izmir'e devlet" → e-Devlet, "hepsi burada" → Hepsiburada, "РТТ" (tamamen Kiril) kaçırılıyordu,
`ptt-kargo[.]xyz` gibi defang edilmiş ve `.lol`, `.hair` uzantılı URL'lerdeki marka metne sızıyordu.
Düzeltmeler Oltanom/IMC25 başarımını değiştirmedi (yukarıdaki tablo düzeltme sonrası).

## Bilinen sınırlılıklar
- Sözlükler elle yazıldı; yeni bir marka ancak tabana eklenince tanınır.
- Oltanom sentetik; gerçek mesajlarda başarım düşük olabilir. Gerçek mesaj sayısı (IMC25: 59) küçük.
- 02.12.2026'da tabana 6 kurum eklendi (TÜVTÜRK, FİLE, HSBC, Boyner, Superonline, OKX); IMC25 kapsamı 56'dan 59
  mesaja çıktı. Oltanom sonuçları değişmedi (yeniden ölçüldü).
- Tema sözlüğü basit; tema doğruluğu henüz ölçülmedi (Oltanom'un `scenario` alanı bizim temalarla birebir örtüşmüyor).
