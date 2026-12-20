"""Çelişki skoru (H3), seçenek B: üç durumlu ilişki matrisi + kapsam. TASLAK (20.12.2026), Ceren'in onayını bekliyor.

Fikir (docs/Sonraya bırakılanlar.md madde 5): Bir üçlüde beş kaynak çifti vardır. Her biri için üç durumdan biri
verilir ve gerekçesi bir cümleyle yazılır:
  destekler  iki kaynak aynı şeyi söylüyor
  celisir    iki kaynak birbiriyle uyuşmuyor
  bilinmiyor bakılamadı (kanıt yok ya da kanıt eşleştirme kuralının kendisinden geliyor)
"Bilinmiyor" hiçbir zaman çelişki sayılmaz: sayfa açılamadıysa bu bir kanıt eksikliğidir, kanıt değil.

İlişkiler:
  mesaj_url      Mesajın iddia ettiği marka ↔ bağlantının alan adının resmî sahibi.
  mesaj_sayfa    Mesajın iddia ettiği marka ↔ sayfanın taklit ettiği marka.
  url_sayfa      Sayfanın taklit ettiği marka ↔ sayfanın bulunduğu alan adının resmî sahibi.
  niyet_veri     Mesajın istediği eylem (ödeme, bilgi güncelleme, ödül) ↔ sayfanın istediği hassas veri.
  yonlendirme    Bağlantının alan adı ↔ yönlendirmelerden sonra varılan alan adı.

Eşleştirme gereği olan ilişkiler: C düzeyinde mesajın bağlantısı yoktur; üçlüdeki URL sayfanın adresidir ve sayfa
zaten mesajla AYNI MARKAYA göre seçilmiştir. Bu durumda mesaj_url ve mesaj_sayfa birer kanıt değil, eşleştirme
kuralının sonucudur; ikisi de "bilinmiyor" yazılır. Aynı kaynaktan türeyen bulgular tek ilişki sayılır (örneğin
"alan adı resmî değil" ile "alan adı başka markayı çağrıştırıyor" yalnızca mesaj_url'i oluşturur).

Tek kaynaklı bulgular (alan adı yaşı, punycode, aciliyet dili…) skora girmez; raporda bağlam olarak durur.
Skorun konusu kaynaklar ARASI tutarsızlıktır.

Skor ve karar:
  degerlendirilen = destekler + celisir
  kapsam          = degerlendirilen / 5
  skor            = celisir                             (0..5; çelişen ilişki sayısı, karar bununla verilir)
  oran            = celisir / degerlendirilen          (0..1; ikinci ölçü, eşik eğrisinde karşılaştırılır)
  karar           = yetersiz_kanit  (degerlendirilen < EN_AZ_ILISKI)
                    celiski_var      (skor ≥ esik, varsayılan 1)
                    celiski_yok      (aksi hâlde)
Neden oran değil sayı (ilk çalıştırma, 20.12.2026): oltalama kitleri kendi içinde tutarlıdır: mesaj ve sayfa aynı
markayı taklit eder, yönlendirme aynı alanda kalır. Bu "destekler" durumları bir meşruluk kanıtı değil, yalnızca
tutarlılıktır; oranda çelişkiyi sulandırır (76 oltalama üçlüsünün 26'sı oran ≥ 0,5 eşiğinde "çelişki yok" oldu).
Meşruluğun dayanağı resmî alandır; o da mesaj_url ve url_sayfa ilişkilerinde zaten "destekler" olarak görünür.
Ağırlıklar eşittir. Eşik burada yalnızca varsayılandır; değerlendirmede eşik eğrisi çizilir, eşik eğitim katlarında
seçilir. Skor bir olasılık değildir.

Kullanım: uv run python -m scoring.celiski     (data/dataset/ucluler.jsonl üzerinde özet)
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path

from analyzers import url as url_modulu
from analyzers.sayfa import HASSAS, marka_adi

KOK = Path(__file__).resolve().parent.parent
UCLULER = KOK / "data" / "dataset" / "ucluler.jsonl"
SONUC = KOK / "eval" / "sonuclar" / "celiski_ozeti.json"

ILISKILER = ("mesaj_url", "mesaj_sayfa", "url_sayfa", "niyet_veri", "yonlendirme")
DESTEKLER, CELISIR, BILINMIYOR = "destekler", "celisir", "bilinmiyor"
EN_AZ_ILISKI = 2
VARSAYILAN_ESIK = 1

# niyet_veri kuralı (Ceren'in onayını bekliyor). Sayfanın istediği hassas veri grubu ↔ bu veriyi
# "açıklayan" mesaj sinyalleri. Sayfa bir grubu istiyor ama mesajda o grubu açıklayan sinyal yoksa çelişki.
# Giriş grubu (şifre, TCKN, SMS kodu) yalnızca DESTEK verebilir, çelişki vermez: meşru bir banka sayfası da
# giriş formu gösterir ve "harcama yapıldı" mesajı giriş istemeden o sayfaya bağlanabilir.
VERI_GRUPLARI = {
    "odeme": ({"kart", "cvv", "son_kullanma"}, {"odeme_talebi", "odul"}, True),
    "hesap": ({"iban"}, {"odeme_talebi", "odul"}, True),
    "giris": ({"sifre", "tckn", "sms_kodu"}, {"bilgi_talebi"}, False),
}


@dataclass
class Iliski:
    ad: str
    durum: str
    gerekce: str
    kanit: dict = field(default_factory=dict)


@dataclass
class CeliskiSonucu:
    iliskiler: list[Iliski]
    destekler: int
    celisir: int
    degerlendirilen: int
    kapsam: float
    skor: int
    oran: float | None
    karar: str

    def sozluk(self) -> dict:
        return asdict(self)


def _ad(marka: str | None) -> str:
    return (marka_adi(marka) or marka) if marka else "?"


# --- Türkçe ilgi eki (-ın/-in/-un/-ün): rapor cümleleri "Kargo'nın" gibi hatalı çıkmasın ---
_UNLU = "aıoueiöü"
_EK = {"a": "ın", "ı": "ın", "o": "un", "u": "un", "e": "in", "i": "in", "ö": "ün", "ü": "ün"}
# Kısaltmalar harf harf okunur (PTT -> "te" -> PTT'nin); son harfin okunuşu:
_HARF = {"A": "a", "B": "be", "C": "ce", "Ç": "çe", "D": "de", "E": "e", "F": "fe", "G": "ge", "Ğ": "ge", "H": "he",
         "I": "ı", "İ": "i", "J": "je", "K": "ka", "L": "le", "M": "me", "N": "ne", "O": "o", "Ö": "ö", "P": "pe",
         "Q": "kü", "R": "re", "S": "se", "Ş": "şe", "T": "te", "U": "u", "Ü": "ü", "V": "ve", "W": "ve", "X": "iks",
         "Y": "ye", "Z": "ze"}
_RAKAM = {"0": "sıfır", "1": "bir", "2": "iki", "3": "üç", "4": "dört", "5": "beş", "6": "altı", "7": "yedi",
          "8": "sekiz", "9": "dokuz"}
# Yazılışından farklı okunan adlar (kelime gibi okunan kısaltmalar, yabancı adlar): son sözcük -> ek
_ISTISNA = {"UYAP": "ın", "AFAD": "ın", "BİM": "in", "TÜVTÜRK": "ün", "Binance": "in", "Superonline": "ın",
            "Spotify": "ın", "Snapchat": "in", "eCommerce": "un"}


def _kucuk(s: str) -> str:
    return s.replace("I", "ı").replace("İ", "i").lower()


def ilgi_eki(ad: str) -> str:
    """'Yurtiçi Kargo' -> "Yurtiçi Kargo'nun", 'PTT' -> "PTT'nin", 'HGS (Hızlı Geçiş Sistemi)' -> "HGS'nin"."""
    ad = ad.split(" (")[0].strip()
    son = ad.split()[-1] if ad.split() else ad
    if son in _ISTISNA:
        return f"{ad}'{_ISTISNA[son]}"
    if son[-1].isdigit():
        okunus = _RAKAM[son[-1]]
    elif len(son) > 1 and son.isupper():
        okunus = _HARF.get(son[-1], _kucuk(son[-1]))
    else:
        okunus = _kucuk(son)
    unlu = next((h for h in reversed(okunus) if h in _UNLU), "e")
    return f"{ad}'{'n' if okunus[-1] in _UNLU else ''}{_EK[unlu]}"


def _adin(marka: str | None) -> str:
    return ilgi_eki(_ad(marka))


# Hassas veri ve mesaj sinyali kodlarının rapordaki okunur adları (kanıt alanında kodlar kalır)
VERI_ADI = {"sifre": "şifre", "tckn": "T.C. kimlik numarası", "kart": "kart numarası", "cvv": "CVV",
            "sms_kodu": "SMS kodu", "iban": "IBAN", "son_kullanma": "son kullanma tarihi"}
SINYAL_ADI = {"odeme_talebi": "ödeme talebi", "odul": "ödül vaadi", "bilgi_talebi": "bilgi talebi",
              "tiklama_cagrisi": "tıklama çağrısı", "aciliyet": "aciliyet", "tehdit": "tehdit"}


def _liste(kodlar, adlar: dict, sira=()) -> str:
    kodlar = sorted(kodlar, key=lambda k: (list(sira).index(k) if k in sira else len(sira), k))
    ogeler = [adlar.get(k, k.replace("_", " ")) for k in kodlar]
    return ogeler[0] if len(ogeler) == 1 else ", ".join(ogeler[:-1]) + " ve " + ogeler[-1]


def mesaj_url(u: dict, ua: url_modulu.UrlAnalizi) -> Iliski:
    iddia = u["message"].get("claimed_brand")
    if u["url"].get("kaynak") != "mesaj":
        return Iliski("mesaj_url", BILINMIYOR, "Bağlantı mesajdan değil, eşleştirilen sayfanın kaydından geliyor "
                      "(C düzeyi); mesajla bağlantı karşılaştırılamaz.", {"url_kaynak": u["url"].get("kaynak")})
    if not iddia:
        return Iliski("mesaj_url", BILINMIYOR, "Mesajın hangi kurum adına konuştuğu bulunamadı.")
    kanit = {"iddia": iddia, "host": ua.host, "resmi_marka": ua.resmi_marka, "alan_markasi": ua.alan_markasi}
    if ua.resmi_marka == iddia:
        return Iliski("mesaj_url", DESTEKLER, f"Mesaj {_ad(iddia)} adına konuşuyor ve bağlantı {ua.host}, "
                      f"{_adin(iddia)} marka tabanındaki resmî alanında.", kanit)
    if ua.resmi_marka:
        return Iliski("mesaj_url", CELISIR, f"Mesaj {_ad(iddia)} adına konuşuyor ama bağlantı {ua.host} başka bir "
                      f"kurumun ({_ad(ua.resmi_marka)}) resmî alanında.", kanit)
    if any(b.kod == "kisaltici" for b in ua.bulgular):
        return Iliski("mesaj_url", BILINMIYOR, f"Bağlantı kısaltılmış ({ua.host}); gerçek hedef açılmadan "
                      "mesajla karşılaştırılamaz.", kanit)
    if ua.bilinen_mesru:
        return Iliski("mesaj_url", BILINMIYOR, f"{ua.host} bilinen meşru bir alan, ama marka tabanında "
                      f"{_ad(iddia)} ile bağı kayıtlı değil.", kanit)
    if ua.alan_markasi == iddia:
        neden = f"alan adı {_ad(iddia)} adını taklit ediyor ama {_adin(iddia)} resmî alanı değil"
    elif ua.alan_markasi:
        neden = f"alan adı başka bir kurumu ({_ad(ua.alan_markasi)}) çağrıştırıyor"
    else:
        neden = f"{ua.host}, {_adin(iddia)} marka tabanındaki resmî alanlarından biri değil"
    return Iliski("mesaj_url", CELISIR, f"Mesaj {_ad(iddia)} adına konuşuyor; {neden}.", kanit)


def mesaj_sayfa(u: dict) -> Iliski:
    iddia, sm = u["message"].get("claimed_brand"), u["page"].get("page_brand")
    if u.get("match_level") == "C":
        return Iliski("mesaj_sayfa", BILINMIYOR, "Sayfa mesajla aynı markaya göre seçildi (C düzeyi); marka "
                      "uyumu eşleştirme kuralının sonucu, kanıt değil.")
    if not iddia or not sm:
        return Iliski("mesaj_sayfa", BILINMIYOR, "Mesajın ya da sayfanın markası bulunamadı.",
                      {"iddia": iddia, "sayfa_markasi": sm})
    kanit = {"iddia": iddia, "sayfa_markasi": sm, "sayfa_markasi_kaynagi": u["page"].get("page_brand_kaynagi")}
    if iddia == sm:
        return Iliski("mesaj_sayfa", DESTEKLER, f"Mesaj da sayfa da {_ad(iddia)} adına.", kanit)
    return Iliski("mesaj_sayfa", CELISIR, f"Mesaj {_ad(iddia)} adına konuşuyor ama sayfa {_ad(sm)} görünümünde.",
                  kanit)


def varilan_adres(bilgi: dict | None) -> str | None:
    """Sayfanın gerçekten yüklendiği adres: yönlendirmelerden sonraki son adres."""
    if not bilgi:
        return None
    zincir = [z for z in (bilgi.get("yonlendirme_zinciri") or []) if z]
    return bilgi.get("son_url") or (zincir[-1] if zincir else None)


def url_sayfa(u: dict, ua: url_modulu.UrlAnalizi, bilgi: dict | None = None) -> Iliski:
    """Sayfanın markası ↔ sayfanın BULUNDUĞU alan adı (yönlendirmeden sonra varılan; yoksa bağlantının kendisi).
    Düzeltme 20.12.2026: ilk sürüm bağlantının ilk alan adını kullanıyordu; trcll.im → turkcell.com.tr gibi
    resmî kısaltıcıların sayfası resmî alanda durduğu hâlde çelişki sayılıyordu. Hop'un kendisi `yonlendirme`
    ilişkisinde değerlendirilir."""
    sm = u["page"].get("page_brand")
    if not u["page"].get("is_live") or not sm:
        return Iliski("url_sayfa", BILINMIYOR, "Sayfanın hangi kurumu taklit ettiği bulunamadı ya da sayfa yok.")
    son = varilan_adres(bilgi)
    yer = url_modulu.analiz_et(son) if son else ua
    if not yer.host:
        yer = ua
    kanit = {"sayfa_markasi": sm, "host": yer.host, "ilk_host": ua.host, "resmi_marka": yer.resmi_marka}
    if yer.resmi_marka == sm:
        return Iliski("url_sayfa", DESTEKLER, f"Sayfa {_ad(sm)} görünümünde ve {yer.host}, {_adin(sm)} resmî "
                      "alanında.", kanit)
    return Iliski("url_sayfa", CELISIR, f"Sayfa {_ad(sm)} görünümünde ama {yer.host} {_adin(sm)} marka "
                  "tabanındaki resmî alanlarından biri değil.", kanit)


def niyet_veri(u: dict) -> Iliski:
    if not u["page"].get("is_live"):
        return Iliski("niyet_veri", BILINMIYOR, "Sayfa yok.")
    istenen = set(u["page"].get("istenen_veriler") or []) & set(HASSAS)
    sinyaller = set((u.get("analiz", {}).get("metin") or {}).get("sinyaller") or {})
    if not istenen:
        return Iliski("niyet_veri", BILINMIYOR, "Sayfa hassas veri istemiyor; mesajın niyetiyle karşılaştırılacak "
                      "bir talep yok.", {"sinyaller": sorted(sinyaller)})
    kanit = {"istenen": sorted(istenen), "sinyaller": sorted(sinyaller)}
    aciklanmayan, aciklanan = [], []
    for grup, (veriler, aciklayan, celiski_verir) in VERI_GRUPLARI.items():
        if not istenen & veriler:
            continue
        if sinyaller & aciklayan:
            aciklanan.append(grup)
        elif celiski_verir:
            aciklanmayan.append(grup)
    if aciklanmayan:
        veri = _liste(istenen & set().union(*(VERI_GRUPLARI[g][0] for g in aciklanmayan)), VERI_ADI, HASSAS)
        return Iliski("niyet_veri", CELISIR, f"Sayfa {veri} istiyor ama mesajda ödeme, iade ya da ödül sözü yok; "
                      "mesajın söylediği iş bu veriyi gerektirmiyor.", kanit)
    if aciklanan:
        return Iliski("niyet_veri", DESTEKLER, f"Sayfanın istediği veri ({_liste(istenen, VERI_ADI, HASSAS)}) mesajın "
                      f"istediği eylemle uyumlu ({_liste(sinyaller, SINYAL_ADI)}).", kanit)
    return Iliski("niyet_veri", BILINMIYOR, f"Sayfa giriş bilgisi ({_liste(istenen, VERI_ADI, HASSAS)}) istiyor; mesaj "
                  "bir eylem istemiyor. Bu tek başına çelişki sayılmaz.", kanit)


def bilgi_oku(u: dict) -> dict | None:
    """Yakalamanın info.json'u (yönlendirme zinciri için). Yoksa None."""
    html = u["page"].get("html")
    if not html:
        return None
    yol = KOK / Path(html).parent / "info.json"
    return json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else None


def yonlendirme(u: dict, bilgi: dict | None) -> Iliski:
    if not bilgi:
        return Iliski("yonlendirme", BILINMIYOR, "Yakalamanın yönlendirme kaydı yok.")
    zincir = [z for z in (bilgi.get("yonlendirme_zinciri") or []) if z]
    son = varilan_adres(bilgi)
    ilk = bilgi.get("hedef_url") or u["url"].get("value")
    if not son or not ilk:
        return Iliski("yonlendirme", BILINMIYOR, "Yönlendirme zinciri boş; varılan adres kaydedilmemiş.")
    a, b = url_modulu.analiz_et(ilk), url_modulu.analiz_et(son)
    kanit = {"ilk": a.host, "son": b.host, "zincir_uzunlugu": len(zincir)}
    if not a.kayitli_alan or not b.kayitli_alan:
        return Iliski("yonlendirme", BILINMIYOR, "Alan adı çıkarılamadı.", kanit)
    if a.kayitli_alan == b.kayitli_alan:
        return Iliski("yonlendirme", DESTEKLER, f"Bağlantı kendi alanında kaldı ({b.host}).", kanit)
    markalar = {m for m in (u["message"].get("claimed_brand"), u["page"].get("page_brand")) if m}
    if b.resmi_marka and b.resmi_marka in markalar:
        return Iliski("yonlendirme", DESTEKLER, f"Bağlantı {a.host} adresinden {_adin(b.resmi_marka)} resmî "
                      f"alanına ({b.host}) yönlendirdi.", kanit)
    return Iliski("yonlendirme", CELISIR, f"Bağlantı {a.host} adresinden başka bir alana ({b.host}) "
                  "yönlendirdi.", kanit)


def skorla(u: dict, bilgi: dict | None = None, esik: int = VARSAYILAN_ESIK,
           en_az: int = EN_AZ_ILISKI) -> CeliskiSonucu:
    """Bir üçlü (dataset/sema.md) için çelişki sonucu. `bilgi` verilmezse info.json okunur."""
    ua = url_modulu.analiz_et(u["url"]["value"])
    if bilgi is None:
        bilgi = bilgi_oku(u)
    iliskiler = [mesaj_url(u, ua), mesaj_sayfa(u), url_sayfa(u, ua, bilgi), niyet_veri(u), yonlendirme(u, bilgi)]
    d = sum(i.durum == DESTEKLER for i in iliskiler)
    c = sum(i.durum == CELISIR for i in iliskiler)
    n = d + c
    if n < en_az:
        karar = "yetersiz_kanit"
    else:
        karar = "celiski_var" if c >= esik else "celiski_yok"
    return CeliskiSonucu(iliskiler, d, c, n, n / len(ILISKILER), c, c / n if n else None, karar)


def main() -> None:
    ucluler = [json.loads(s) for s in UCLULER.read_text(encoding="utf-8").splitlines() if s.strip()]
    sonuclar = [(u, skorla(u)) for u in ucluler]
    ozet = {
        "aciklama": "Seçenek B taslağı; karar: çelişen ilişki ≥ 1 ve değerlendirilen ≥ 2 (eşik eğitimde seçilmedi). "
                    "Tüm üçlüler oltalama: bu tablo bir başarım ölçümü değil, ilişki dağılımıdır.",
        "uclu": len(ucluler),
        "karar": dict(Counter(s.karar for _, s in sonuclar)),
        "duzeye_gore_karar": {f"{d}_{'sentetik' if sen else 'gercek'}": dict(Counter(
            s.karar for u, s in sonuclar if u["match_level"] == d and u["synthetic"] == sen))
            for d, sen in sorted({(u["match_level"], u["synthetic"]) for u in ucluler})},
        "iliski_durumlari": {ad: dict(Counter(next(i.durum for i in s.iliskiler if i.ad == ad) for _, s in sonuclar))
                             for ad in ILISKILER},
        "oran_ile_0_5_esiginde_celiski_yok": sum(1 for _, s in sonuclar if s.oran is not None and s.oran < 0.5),
        "skor_dagilimi": dict(sorted(Counter(s.skor for _, s in sonuclar).items())),
        "ortalama_kapsam": round(sum(s.kapsam for _, s in sonuclar) / max(len(sonuclar), 1), 3),
    }
    SONUC.write_text(json.dumps(ozet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(ozet, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
