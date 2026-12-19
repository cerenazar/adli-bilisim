"""URL modülü: bir bağlantının hangi markayı çağrıştırdığını ve neden şüpheli olduğunu bulur.

Kural tabanlıdır; her bulgu, adresin hangi parçasına dayandığını söyleyen bir cümleyle döner.
Adli rapordaki "URL ptt-kargo-takip.xyz adresine gidiyor; alan adında PTT geçiyor ama PTT'nin resmî
alan adı değil" cümlesinin gerekçesi buradan gelir.

Adımlar:
  1. Ayrıştırma: defang geri alınır (hxxp, [.]), host çıkarılır, IDN (xn--) çözülür. Kayıtlı alan adı
     Public Suffix List ile bulunur (tldextract'in pakete gömülü kopyası, ağa çıkmaz). Listenin "özel"
     bölümü sayesinde duckdns.org, vercel.app gibi herkese alt alan dağıtan hizmetlerde kayıtlı alan
     kullanıcının kendi parçası olur: "garantihizli.duckdns.org".
  2. Resmî alan kontrolü: host, marka tabanındaki resmî alanlardan biri ya da onun alt alanıysa marka
     taklidi aranmaz.
  3. Alan adında marka: marka tabanındaki anahtar sözcükler alan adının etiketlerinde aranır. Teknikler:
     marka adı, birleşik (marka + ek sözcük), yazım hatası (1 harf), rakam/harf ikamesi (0->o, rn->m),
     homoglif (Kiril/Yunan ya da Türkçe harf), alt alan adı (marka yalnızca alt alanda), resmî alan
     görünümü (turkishairlines.com.odeme-x.top), gov.tr taklidi.
  4. Diğer işaretler: IP adresi, paylaşımlı alan, kısaltıcı, mesajlaşma bağlantısı, yeni nesil uzantı,
     şüpheli sözcük, çok tire, rakam ağırlığı, şifresiz http, alan adı yaşı (varsa, alan_yasi.py).
  5. Puan: güçlü bulgu 3, orta 2, zayıf 1 puan. Toplam ŞÜPHELİ_ESİK ve üstüyse "şüpheli".
"""

from __future__ import annotations

import ipaddress
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

import tldextract

from analyzers.metin import (DEFANG, HOMOGLIF, HXXP, LATIN_DISI, MARKA_DOSYASI, markalar, normallestir,
                             tek_harf_farki, yaygin_sozcukler)

# Pakete gömülü Public Suffix List; suffix_list_urls=() ağdan güncelleme yapılmasını engeller
PSL = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None, include_psl_private_domains=True)

# PSL'de olmayan ama herkese alt alan dağıtan hizmetler. İlk üçü bilinen ücretsiz site hizmetleri;
# son üçü SGB verisinde (02.12.2026) 5-14 farklı oltalama alt alanıyla görüldü, hizmet türleri doğrulanmadı.
EK_PAYLASIMLI = frozenset({"weebly.com", "wixsite.com", "000webhostapp.com",
                           "my-homeip.de", "abrdns.com", "myonlineportal.ch"})
KISALTICILAR = frozenset({"bit.ly", "bitly.com", "s.id", "t.ly", "tinyurl.com", "is.gd", "v.gd", "rb.gy",
                          "cutt.ly", "shorturl.at", "t.co", "goo.gl", "ow.ly", "tiny.cc", "rebrand.ly"})
MESAJLASMA = frozenset({"t.me", "telegram.me", "wa.me", "chat.whatsapp.com", "api.whatsapp.com"})
# Marka tabanında olmayan, bilinen büyük siteler (yönlendirme hedefi olarak da sık görülür)
BILINEN_MESRU = frozenset({"google.com", "google.com.tr", "youtube.com", "youtu.be", "bing.com", "yahoo.com",
                           "wikipedia.org", "facebook.com", "twitter.com", "x.com", "linkedin.com",
                           "microsoft.com", "apple.com", "cloudflare.com", "example.com"})
# SGB verisinde (02.12.2026, 516 alan adı) en sık görülen yeni nesil uzantılar. Meşru sitelerde de
# kullanılırlar; tek başına bir şey kanıtlamaz, bu yüzden zayıf işaret.
YENI_UZANTILAR = frozenset("sbs online cfd top xyz cloud click site cyou gifts store digital shop help icu buzz "
                           "lol hair bond".split())
# Oltalama alan adlarında markanın yanına eklenen sözcükler. Hem "şüpheli sözcük" işareti hem de kısa
# marka adlarının birleşik yazımını tanımak için ("pttkargo", "hgsodeme").
SUPHELI_SOZCUKLER = ("guncelle", "dogrula", "odeme", "giris", "sorgu", "basvuru", "iade", "onay", "destek",
                     "hesap", "kart", "secure", "login", "verify", "hediye", "kampanya", "tahsilat", "borc",
                     "ceza", "teslimat", "adres", "guven", "musteri", "islem", "kazan", "takip", "bilgi")
DOLGU = SUPHELI_SOZCUKLER + ("kargo", "online", "mobil", "web", "tr", "turkiye", "com", "net", "hizli",
                             "hizmet", "sms", "bildirim", "paket", "gonderi", "gecis", "app", "sube", "bank",
                             "avm", "market", "cep")
KISA_SOZCUK = 4          # bu uzunluğa kadar marka sözcükleri ("ptt", "a101") yalnızca ayrı parça olarak aranır
BULANIK_EN_KISA = 5      # yazım hatası yalnızca en az 5 harfli marka sözcüklerinde aranır
AGIRLIK_PUANI = {"guclu": 3, "orta": 2, "zayif": 1}
SUPHELI_ESIK = 3
RAKAM_IKAME = str.maketrans("013457", "oieast")
GUC_SIRASI = {"guclu": 0, "bulanik": 1, "zayif": 2}
TEKNIK_ACIKLAMA = {
    "marka_adi": "marka adının kendisi", "birlesik": "marka adı + ek sözcük",
    "yazim_hatasi": "1 harf farklı yazım", "rakam_ikamesi": "harf yerine rakam (0->o, 1->i ...)",
    "harf_benzetme": "benzer harf dizisi (rn->m, vv->w)", "homoglif": "Latin harfe benzeyen Kiril/Yunan harf",
    "turkce_harf": "Türkçe harfle benzetme (ı, ş ...)",
}


@dataclass
class Bulgu:
    kod: str
    agirlik: str        # guclu | orta | zayif
    aciklama: str


@dataclass
class MarkaEslesmesi:
    marka: str
    sozcuk: str         # eşleşen marka sözcüğü (normal biçim)
    parca: str          # adresteki parça ("ptt-kargo")
    teknik: str
    guc: str            # guclu | bulanik | zayif
    konum: str          # ana_alan | alt_alan


@dataclass
class UrlAnalizi:
    url: str
    host: str
    host_unicode: str
    kayitli_alan: str | None
    alt_alan: str
    uzanti: str
    resmi_marka: str | None = None      # host bir markanın resmî alanıysa o marka
    bilinen_mesru: bool = False
    alan_markasi: str | None = None     # alan adının çağrıştırdığı marka (resmî değilken)
    marka_eslesmeleri: list[MarkaEslesmesi] = field(default_factory=list)
    teknikler: list[str] = field(default_factory=list)
    bulgular: list[Bulgu] = field(default_factory=list)
    puan: int = 0
    supheli: bool = False

    def sozluk(self) -> dict:
        return asdict(self)


# --- Marka tabanından alan adı sözcükleri -------------------------------------------------------

def _bitisik(s: str) -> str:
    return normallestir(s).replace(" ", "")


@lru_cache(maxsize=4)
def resmi_alanlar(dosya: Path = MARKA_DOSYASI) -> dict[str, str]:
    """resmî alan adı -> marka kimliği"""
    return {a.lower(): m["id"] for m in markalar(dosya) for a in m["resmi_alan_adlari"]}


# Resmî alan adının etiketi tek başına marka adı sayılmayacak kadar genel olanlar (turkiye.gov.tr, saglik.gov.tr)
GENEL_ETIKETLER = frozenset({"turkiye", "saglik"})


@lru_cache(maxsize=4)
def alan_sozcukleri(dosya: Path = MARKA_DOSYASI) -> list[tuple[str, str, str]]:
    """(marka, bitişik sözcük, güç). Anahtar sözcüklere resmî alan adlarının etiketleri de eklenir
    ("yesilirmakedas", "turkishairlines"). Uzun olan önce: "pttavm", "ptt"den önce denenir."""
    sozcukler: dict[tuple[str, str], str] = {}
    for m in markalar(dosya):
        for guc, anahtar in (("guclu", "anahtar_sozcukler"), ("zayif", "zayif_sozcukler")):
            for s in m.get(anahtar) or []:
                b = _bitisik(s)
                if "." not in b and b and (m["id"], b) not in sozcukler:
                    sozcukler[(m["id"], b)] = guc
        for a in m["resmi_alan_adlari"]:
            etiket = PSL(a).domain.lower()
            if etiket not in GENEL_ETIKETLER and (m["id"], etiket) not in sozcukler:
                sozcukler[(m["id"], etiket)] = "guclu"
    return sorted(((mk, s, g) for (mk, s), g in sozcukler.items()), key=lambda x: -len(x[1]))


@lru_cache(maxsize=4)
def marka_adlari(dosya: Path = MARKA_DOSYASI) -> dict[str, str]:
    return {m["id"]: m["ad"] for m in markalar(dosya)}


# --- 1. Ayrıştırma ------------------------------------------------------------------------------

def refang(url: str) -> str:
    url = DEFANG.sub(".", url.strip())
    return HXXP.sub(lambda m: f"http{m.group(1)}://", url)


def _idn_coz(host: str) -> str:
    etiketler = []
    for e in host.split("."):
        if e.startswith("xn--"):
            try:
                e = e.encode("ascii").decode("idna")
            except (UnicodeError, ValueError):
                pass
        etiketler.append(e)
    return ".".join(etiketler)


def _ascii_host(host: str) -> str:
    try:
        return host.encode("idna").decode("ascii")
    except (UnicodeError, ValueError):
        return host


# --- 3. Alan adında marka -----------------------------------------------------------------------

def _dolgu_mu(parca: str) -> bool:
    return parca == "" or parca.isdigit() or any(parca.startswith(d) or parca.endswith(d) for d in DOLGU)


def _etiket_cevir(etiket: str) -> tuple[str, str | None]:
    """Unicode etiketi ASCII'ye indirir; homoglif/Türkçe harf kullanıldıysa tekniği döndürür."""
    if etiket.isascii():
        return etiket, None
    teknik = "homoglif" if LATIN_DISI.search(etiket) else "turkce_harf"
    ceviri = unicodedata.normalize("NFKD", etiket.translate(HOMOGLIF).replace("ı", "i"))
    ceviri = "".join(c for c in ceviri if not unicodedata.combining(c))
    return ceviri, teknik


def _etikette_ara(etiket: str, konum: str, yaygin: frozenset[str],
                  dosya: Path) -> list[MarkaEslesmesi]:
    ascii_etiket, idn_teknik = _etiket_cevir(etiket)
    norm = normallestir(ascii_etiket)          # "turk-telekom" -> "turk telekom"
    bitisik = norm.replace(" ", "")
    parcalar = norm.split()
    alt_parcalar = set(parcalar) | set(re.findall(r"[a-z]+|[0-9]+", norm))
    rakamsiz = [p.translate(RAKAM_IKAME) for p in parcalar]
    rakamsiz_l = [p.translate(str.maketrans("013457", "oleast")) for p in parcalar]
    benzetme = [p.replace("rn", "m").replace("vv", "w") for p in parcalar]
    en_iyi: dict[str, MarkaEslesmesi] = {}

    def ekle(marka: str, soz: str, teknik: str, guc: str) -> None:
        if idn_teknik and soz not in normallestir(etiket.encode("ascii", "ignore").decode()).replace(" ", ""):
            teknik, guc = idn_teknik, "guclu"   # marka ancak harfler çevrilince ortaya çıkıyor
        onceki = en_iyi.get(marka)
        # Aynı markanın daha güçlü kanıtı zayıf olanın yerini alır ("paramguvende" < "sahibinden")
        if onceki is None or GUC_SIRASI[guc] < GUC_SIRASI[onceki.guc]:
            en_iyi[marka] = MarkaEslesmesi(marka, soz, etiket, teknik, guc, konum)

    for marka, soz, guc in alan_sozcukleri(dosya):
        if marka in en_iyi and en_iyi[marka].guc == "guclu":
            continue
        if len(soz) <= KISA_SOZCUK:
            # Kısa sözcük: ayrı parça ("ptt-kargo", "ptt24") ya da tanınan bir ek sözcükle bitişik ("pttkargo")
            if soz in alt_parcalar:
                ekle(marka, soz, "marka_adi" if bitisik == soz else "birlesik", guc)
            elif any((p.startswith(soz) and _dolgu_mu(p[len(soz):])) or
                     (p.endswith(soz) and _dolgu_mu(p[:-len(soz)])) for p in parcalar):
                ekle(marka, soz, "birlesik", guc)
            continue
        if _sinirli_icerir(soz, parcalar):
            ekle(marka, soz, "marka_adi" if bitisik == soz else "birlesik", guc)
            continue
        if guc == "zayif" or len(soz) < BULANIK_EN_KISA or marka in en_iyi:
            continue
        if _sinirli_icerir(soz, rakamsiz) or _sinirli_icerir(soz, rakamsiz_l):
            ekle(marka, soz, "rakam_ikamesi", "bulanik")
        elif _sinirli_icerir(soz, benzetme):
            ekle(marka, soz, "harf_benzetme", "bulanik")
        elif _bozuk_var(soz, parcalar + [bitisik], yaygin):
            ekle(marka, soz, "yazim_hatasi", "bulanik")
    return list(en_iyi.values())


def _sinirli_icerir(soz: str, parcalar: list[str]) -> bool:
    """soz ya tek bir parçanın içinde geçer ya da bir parçanın başından başlayıp sonrakilere taşar
    ("turk-telekom" -> "turktelekom"). Parça ortasından başlayıp tireyi aşan eşleşme sayılmaz:
    "giris-cepteb" İşbank'ın "iscep"i değildir."""
    for i, p in enumerate(parcalar):
        if soz in p:
            return True
        if len(soz) > len(p) and "".join(parcalar[i:]).startswith(soz):
            return True
    return False


def _bozuk_var(soz: str, adaylar: list[str], yaygin: frozenset[str]) -> bool:
    """Parçalardan biri marka sözcüğünün 1 harf bozulmuş hâli mi, ya da öyle başlayıp ek sözcükle
    mi devam ediyor ("yapkredigiris")? İlk harf aynı olmalı, parça gerçek bir Türkçe sözcük olmamalı."""
    for p in adaylar:
        if not p or p[0] != soz[0] or p in yaygin:
            continue
        for n in (len(soz) - 1, len(soz), len(soz) + 1):
            kok, kalan = p[:n], p[n:]
            if kok not in yaygin and tek_harf_farki(kok, soz) and _dolgu_mu(kalan):
                return True
    return False


GOV_TR = re.compile(r"(?:^|[.\-])gov[.\-]?tr(?:[.\-]|$)")


# --- Ana işlev ----------------------------------------------------------------------------------

def analiz_et(url: str, kayit_tarihi: date | None = None, referans_tarih: date | None = None,
              dosya: Path = MARKA_DOSYASI) -> UrlAnalizi:
    """kayit_tarihi verilirse (RDAP, alan_yasi.py) alan adı yaşı da değerlendirilir; yaş
    referans_tarih'e (mesaj/yakalama tarihi, yoksa bugün) göre hesaplanır."""
    ham = refang(url)
    ayrik = urlsplit(ham if "://" in ham else "http://" + ham)
    sema = ayrik.scheme.lower() if "://" in ham else None
    try:
        # "www.gib.gov.tr'den": metne yapışık Türkçe ek alan adının parçası değil
        host = re.split(r"['’]", (ayrik.hostname or ""))[0].strip(".").lower()
    except ValueError:
        host = ""
    a = UrlAnalizi(url=url, host="", host_unicode="", kayitli_alan=None, alt_alan="", uzanti="")
    b = a.bulgular
    if not host:
        b.append(Bulgu("gecersiz", "zayif", "Adresten bir alan adı çıkarılamadı."))
        return _puanla(a)
    a.host = _ascii_host(host)
    a.host_unicode = _idn_coz(a.host)
    if "@" in ayrik.netloc:
        b.append(Bulgu("kullanici_hilesi", "guclu",
                       f"Adreste '@' var; tarayıcı '@' öncesini yok sayar, gerçek hedef {a.host}."))
    try:
        ipaddress.ip_address(host)
        b.append(Bulgu("ip_adresi", "guclu", f"Alan adı yerine doğrudan IP adresi kullanılmış ({host})."))
        return _puanla(a)
    except ValueError:
        pass

    ex = PSL(a.host)
    a.uzanti = ex.suffix
    ana = ex.top_domain_under_public_suffix
    alt = ex.subdomain
    paylasimli = ex.is_private
    if ana in EK_PAYLASIMLI and alt:
        *kalan, kullanici = alt.split(".")
        ana, alt, paylasimli = f"{kullanici}.{ana}", ".".join(kalan), True
    if not ana and paylasimli:
        # Joker özel uzantı ("*.localto.net"): adresin tamamı uzantı sayılır; kullanıcıya ait birim adresin kendisidir
        ana = a.host
        a.uzanti = a.host.split(".", 1)[1] if "." in a.host else a.uzanti
    a.kayitli_alan, a.alt_alan = ana or None, alt

    # 2. Resmî ya da bilinen site mi?
    resmi = resmi_alanlar(dosya)
    for alan, marka in sorted(resmi.items(), key=lambda x: -len(x[0])):  # en özel olan: hgs.ptt.gov.tr > ptt.gov.tr
        if a.host == alan or a.host.endswith("." + alan):
            a.resmi_marka = marka
            break
    a.bilinen_mesru = any(a.host == d or a.host.endswith("." + d) for d in BILINEN_MESRU)
    if a.host in MESAJLASMA:
        b.append(Bulgu("mesajlasma", "orta", f"Bağlantı bir web sitesi değil, mesajlaşma grubuna/kişisine "
                                             f"götürüyor ({a.host}); sohbet içinde yönlendirme yapılabilir."))
    if a.host in KISALTICILAR or ana in KISALTICILAR:
        b.append(Bulgu("kisaltici", "orta", f"Kısaltılmış bağlantı ({a.host}); gerçek hedef açılmadan "
                                            f"bilinemez."))
        return _puanla(a)
    if a.resmi_marka or a.bilinen_mesru:
        return _puanla(a)

    # 3. Alan adında marka
    yaygin = yaygin_sozcukler()
    etiketler = a.host_unicode.split(".")
    uzanti_sayisi = len(a.uzanti.split(".")) if a.uzanti else 0
    ana_etiket_sayisi = len((ana or "").split(".")) - uzanti_sayisi
    govde = etiketler[:len(etiketler) - uzanti_sayisi] if uzanti_sayisi else etiketler
    for i, etiket in enumerate(govde):
        konum = "ana_alan" if i >= len(govde) - ana_etiket_sayisi else "alt_alan"
        if etiket == "www":
            continue
        for e in _etikette_ara(etiket, konum, yaygin, dosya):
            if all(x.marka != e.marka for x in a.marka_eslesmeleri):
                a.marka_eslesmeleri.append(e)

    adlar = marka_adlari(dosya)
    # Resmî alan görünümü: "turkishairlines.com.odeme-x.top", "akbank-com.onay.shop"
    for alan, marka in resmi.items():
        for bicim in {alan, alan.replace(".", "-")}:
            if re.search(rf"(?:^|[.\-]){re.escape(bicim)}(?:[.\-]|$)", a.host):
                b.append(Bulgu("resmi_alan_gorunumu", "guclu",
                               f"Adreste {adlar[marka]} markasının resmî alan adı '{alan}' geçiyor, ama gerçek "
                               f"kayıtlı alan adı {a.kayitli_alan}."))
                if all(x.marka != marka for x in a.marka_eslesmeleri):
                    a.marka_eslesmeleri.append(MarkaEslesmesi(marka, alan, bicim, "resmi_alan_gorunumu",
                                                              "guclu", "alt_alan"))
                break
    if GOV_TR.search(a.host) and not a.uzanti.endswith("gov.tr"):
        b.append(Bulgu("gov_tr_taklidi", "guclu", f"Adreste 'gov.tr' geçiyor ama alan adı bir devlet alanı "
                                                  f"değil (uzantı .{a.uzanti})."))

    if a.marka_eslesmeleri:
        a.marka_eslesmeleri.sort(key=lambda e: (GUC_SIRASI[e.guc], -len(e.sozcuk)))
        en_iyi = a.marka_eslesmeleri[0]
        a.alan_markasi = en_iyi.marka
        resmiler = ", ".join(d for d, m in resmi.items() if m == en_iyi.marka)
        ad = adlar[en_iyi.marka]
        nasil = TEKNIK_ACIKLAMA.get(en_iyi.teknik, en_iyi.teknik.replace("_", " "))
        if en_iyi.guc == "zayif":
            b.append(Bulgu("zayif_marka_sozcugu", "orta",
                           f"Alan adındaki '{en_iyi.parca}' parçasında '{en_iyi.sozcuk}' geçiyor; {ad} "
                           f"markasını çağrıştırabilir ama gündelik bir sözcük de olabilir."))
        else:
            b.append(Bulgu("marka_taklidi", "guclu",
                           f"Alan adındaki '{en_iyi.parca}' parçası {ad} markasını çağrıştırıyor ({nasil}); "
                           f"alan adı {ad} markasının resmî alanlarından ({resmiler}) değil."))
        if en_iyi.konum == "alt_alan" and not any(e.konum == "ana_alan" for e in a.marka_eslesmeleri):
            b.append(Bulgu("alt_alan_adi", "orta", f"Marka yalnızca alt alan adında ({a.alt_alan}); asıl "
                                                   f"kayıtlı alan adı {a.kayitli_alan} markayla ilgisiz."))
        a.teknikler = sorted({e.teknik for e in a.marka_eslesmeleri}
                             | {x.kod for x in b if x.kod in ("alt_alan_adi", "resmi_alan_gorunumu",
                                                              "gov_tr_taklidi")})
    if any(not e.isascii() for e in govde):
        if LATIN_DISI.search(a.host_unicode):
            b.append(Bulgu("homoglif", "guclu", f"Alan adında Latin harfine benzeyen Kiril/Yunan harf var "
                                                f"({a.host_unicode} = {a.host})."))
        elif not a.marka_eslesmeleri:
            b.append(Bulgu("idn", "zayif", f"Alan adı Latin dışı/Türkçe karakter içeriyor ({a.host_unicode})."))

    # 4. Diğer işaretler
    if paylasimli:
        b.append(Bulgu("paylasimli_alan", "orta", f"Adres, herkese ücretsiz alt alan dağıtan bir hizmette "
                                                  f"({a.kayitli_alan.split('.', 1)[1]}); kurumlar kendi "
                                                  f"sitelerini böyle barındırmaz."))
    son_uzanti = a.uzanti.rsplit(".", 1)[-1]
    if son_uzanti in YENI_UZANTILAR:
        b.append(Bulgu("yeni_uzanti", "zayif", f"Uzantı .{son_uzanti}: oltalamada sık görülen, ucuz yeni "
                                               f"nesil uzantılardan."))
    kayitli_u = _idn_coz(a.kayitli_alan or "")   # punycode'daki "xn--" tireleri sayılmasın
    kayitli_govde = kayitli_u[: -len(a.uzanti) - 1] if a.uzanti else kayitli_u
    norm_host = normallestir(".".join(govde)).replace(" ", "")
    sozcukler = [s for s in SUPHELI_SOZCUKLER if s in norm_host]
    if sozcukler:
        b.append(Bulgu("supheli_sozcuk", "zayif", f"Alan adında işlem çağrıştıran sözcük: {', '.join(sozcukler)}."))
    if kayitli_govde.count("-") >= 3:
        b.append(Bulgu("cok_tire", "zayif", f"Alan adında {kayitli_govde.count('-')} tire var."))
    rakam = sum(c.isdigit() for c in kayitli_govde)
    if rakam >= 5 or (kayitli_govde and rakam / len(kayitli_govde) >= 0.5):
        b.append(Bulgu("rakam_agirlikli", "zayif", f"Alan adında {rakam} rakam var; rastgele üretilmiş olabilir."))
    if len([e for e in a.alt_alan.split(".") if e and e != "www"]) >= 3:
        b.append(Bulgu("derin_alt_alan", "zayif", f"Çok katmanlı alt alan adı ({a.alt_alan})."))
    if sema == "http":
        b.append(Bulgu("sifresiz", "zayif", "Bağlantı şifresiz (http)."))
    if ayrik.port and ayrik.port not in (80, 443):
        b.append(Bulgu("standart_disi_port", "orta", f"Standart dışı port: {ayrik.port}."))
    if kayit_tarihi and not paylasimli:
        gun = ((referans_tarih or date.today()) - kayit_tarihi).days
        if 0 <= gun < 30:
            b.append(Bulgu("yeni_alan", "guclu", f"Alan adı {gun} gün önce kaydedilmiş ({kayit_tarihi})."))
        elif 30 <= gun < 180:
            b.append(Bulgu("genc_alan", "orta", f"Alan adı {gun} gün önce kaydedilmiş ({kayit_tarihi})."))
    return _puanla(a)


def _puanla(a: UrlAnalizi) -> UrlAnalizi:
    a.puan = sum(AGIRLIK_PUANI[x.agirlik] for x in a.bulgular)
    a.supheli = a.puan >= SUPHELI_ESIK
    return a
