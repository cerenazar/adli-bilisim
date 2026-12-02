"""Açık kaynaklarda (forum, Şikayetvar, haber) birebir alıntılanmış gerçek oltalama mesajları.

Her alıntı elle bulundu ve buraya yazıldı; kayıt dosyası bu listeden yeniden üretilebilir. Paylaşan
kişinin adı/kullanıcı adı ve gönderi bağlantısı tutulmaz; yalnızca kaynağın türü ve başlığı.
`alinti`: tam (mesajın tamamı alıntılanmış) | kismi (kaynak mesajın bir kısmını vermiş).
Kullanım: uv run python -m messages.alintilar
"""

from __future__ import annotations

from messages.ekle import ekle, kayit_olustur

ALINTILAR = [
    # (metin, kaynak türü, kanal, ay, ek alanlar)
    ("sayın müşterimiz, paket teslimatınız başarısız olmuştur. lütfen adres bilgilerinizi güncelleyiniz.",
     "forum", "sms", None,
     {"alinti": "tam", "gonderen_gorunen": "PTT",
      "kaynak_ozeti": "eksisozluk.com, 'ptt üzerinden yapılan dolandırıcılık' başlığı (02.12.2026'da okundu)",
      "not": "Gönderen adı PTT görünüyor; bağlantı alıntıda yok"}),
    ("değerli müşterimiz, teslimat bilgilerinizdeki hata nedeniyle teslimat durdurulmuştur. lütfen hemen güncelleyin. "
     "link: <URL>",
     "forum", "sms", None,
     {"alinti": "tam", "gonderen_gorunen": "bilinmiyor",
      "kaynak_ozeti": "eksisozluk.com, 'ptt üzerinden yapılan dolandırıcılık' başlığı (02.12.2026'da okundu)",
      "not": "Bağlantı alıntıda gizlenmiş"}),
    ("yurtici kargo:koliniz adres nedeniyle gonderim merkezine iade edilmistir,tekrargonderilebilmesi icin lutfen "
     "adresinizi guncelleyiniz",
     "forum", "sms", None,
     {"alinti": "tam", "gonderen_gorunen": "yabancı numara",
      "kaynak_ozeti": "eksisozluk.com, 'kargo dolandırıcılığı' başlığı (02.12.2026'da okundu)",
      "tanik_ifadesi": {"sayfa_gorunumu": "ptt",
                        "aciklama": "İki kullanıcı bağlantının 'PTT posta hizmetleri' yazan sahte bir sayfaya "
                                    "gittiğini yazıyor"},
      "not": "Mesaj Yurtiçi Kargo diyor, sayfa PTT taklidi: tanık anlatımına dayalı mesaj-sayfa çelişkisi"}),
    ("kargonuzu teslim edemedik, iade olmaması için bilgileri doldurunuz",
     "sikayetvar", "sms", "2026-11",
     {"alinti": "kismi", "gonderen_gorunen": "Yurtiçi Kargo",
      "kaynak_ozeti": "sikayetvar.com, Kargo SMS Dolandırıcılığı kategorisi (02.12.2026'da okundu)"}),
]


def main() -> None:
    for metin, kaynak, kanal, ay, ek in ALINTILAR:
        k, yeni = ekle(kayit_olustur(metin, kaynak, kanal, ay, ek=ek))
        print(k["mesaj_id"], "yeni" if yeni else "vardı", k["oneri"]["iddia_edilen_marka"], k["oneri"]["tema"])


if __name__ == "__main__":
    main()
