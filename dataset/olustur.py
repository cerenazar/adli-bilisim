"""Üçlü veri seti oluşturucu: mesaj + bağlantı + sayfa (H2).

Her mesaj (data/messages/mesajlar.jsonl) bir sayfa yakalamasına bağlanır:
  A  Mesajdaki bağlantının alan adı SGB kayıtlarında var ve sayfası canlıyken yakalandı.
     Sentetik mesajlar da buraya girer: mesaj, yakalanan sayfanın gerçek adresi için yazıldı.
  C  Mesajda bağlantı yok, maskeli ya da yakalanmamış: aynı markayı taklit eden (tercihen aynı temadaki)
     başka bir canlı sayfayla eşleştirilir. Bu durumda `url` alanı sayfanın adresidir, mesajın değil
     (`url.kaynak: sayfa_kaydi`).
  B  (urlscan.io arşivi) henüz yok; alan şemada açık.
  C_tema  (karar 20.12.2026, AYRI DOSYA: data/dataset/tema_ucluler.jsonl) Gerçek mesaj marka iddia etmiyor ama
     bağlantı içeriyor ve metinde tema kanıtı var ("teslimat bilgileriniz hatalı… <URL>"): aynı temadaki bir
     sayfayla eşleştirilir. Marka seçimi kurala bağlı ama mesajdan gelmiyor; bu yüzden ana üçlülere karışmaz,
     başarımı ayrı raporlanır. mesaj↔sayfa markası ilişkisi bu düzeyde ölçülemez.
Eşleşemeyen mesajlar `eslesmeyen` sayısına girer, üçlü üretilmez.

Her üçlüye üç modülün çıktısı ve sayfanın delil özetleri (SHA-256, DB'den) yazılır. Çelişki etiketleri
`etiketleyen: otomatik_oneri` olarak ÖNERİLİR; son karar insanındır. Şema: dataset/sema.md.
Kullanım: uv run python -m dataset.olustur
"""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from datetime import date
from pathlib import Path

from analyzers import alan_yasi, metin, sayfa, url
from analyzers.metin import TEMA_MARKA_ESLEME, marka_temalari
from analyzers.sayfa import SOSYAL
from messages.ekle import MESAJLAR, kayitlari_oku

KOK = Path(__file__).resolve().parent.parent
DB = KOK / "data" / "sgb.sqlite"
TASLAK = KOK / "data" / "etiketler" / "sayfa_taslak.jsonl"
ONAYLI = KOK / "data" / "etiketler" / "sayfa_onayli.jsonl"
MESAJ_ONAYLI = KOK / "data" / "etiketler" / "mesaj_onayli.jsonl"   # dataset/onay.py yazar
CIKTI = KOK / "data" / "dataset" / "ucluler.jsonl"
MESRU_CIKTI = KOK / "data" / "dataset" / "mesru_ucluler.jsonl"
TEMA_CIKTI = KOK / "data" / "dataset" / "tema_ucluler.jsonl"

CANLI_SORGU = """
SELECT y.*, s.url AS sgb_url, s.desc AS sgb_desc, s.date AS sgb_date
FROM sayfa_yakalama y JOIN sgb_kayit s ON s.id = y.sgb_id
WHERE y.canli_mi = 1 AND y.yakalama_id = (SELECT MAX(z.yakalama_id) FROM sayfa_yakalama z
                                          WHERE z.sgb_id = y.sgb_id AND z.canli_mi = 1)
"""


# Taslak etiketlerde "diger:<ad>" = etiketleme anında tabanda olmayan kurum. Kurum sonradan tabana eklendiyse
# etiket o kuruma bağlanır (ad farklı yazılmışsa burada eşlenir).
DIGER_ESLEME = {"file_market": "file"}


def etiket_markasi(page_brand: str | None, taban: set[str]) -> tuple[str | None, bool]:
    """(marka, tabanda mı). "yok" -> (None, True); "diger:x" tabandaysa x'e bağlanır."""
    if not page_brand or page_brand == "yok":
        return None, True
    if page_brand.startswith("diger:"):
        ad = page_brand.split(":", 1)[1]
        ad = DIGER_ESLEME.get(ad, ad)
        return (ad, True) if ad in taban else (ad, False)
    return page_brand, page_brand in taban


def sayfa_etiketleri() -> dict[str, dict]:
    """yakalama_id -> etiket. İnsan onaylı etiket taslağın önüne geçer."""
    etiketler: dict[str, dict] = {}
    for yol in (TASLAK, ONAYLI):
        if yol.exists():
            for s in yol.read_text(encoding="utf-8").splitlines():
                if s.strip():
                    e = json.loads(s)
                    etiketler[e["yakalama_id"]] = e
    return etiketler


def _jsonl_son(yol: Path, anahtar: str) -> dict[str, dict]:
    """Ekleme sırasıyla yazılmış karar dosyası: her anahtar için SON karar geçerlidir."""
    kararlar: dict[str, dict] = {}
    if yol.exists():
        for s in yol.read_text(encoding="utf-8").splitlines():
            if s.strip():
                e = json.loads(s)
                kararlar[e[anahtar]] = e
    return kararlar


def mesaj_onaylari(yol: Path = MESAJ_ONAYLI) -> dict[str, dict]:
    return _jsonl_son(yol, "mesaj_id")


def insan_etiketi_uygula(mesajlar: list[dict], onaylar: dict[str, dict]) -> list[dict]:
    """İnsan kararı olan mesajların kopyasına `insan` alanını ekler; sınıfı insanınkiyle değiştirir.
    mesajlar.jsonl'a dokunulmaz (o dosya toplama kaydıdır); karar dosyası ayrı durur."""
    sonuc = []
    for m in mesajlar:
        o = onaylar.get(m["mesaj_id"])
        if o:
            m = {**m, "insan": o, "sinif": o.get("sinif") or m.get("sinif", "oltalama")}
        sonuc.append(m)
    return sonuc


def iddia_edilen_marka(m: dict) -> tuple[str | None, str]:
    """(marka, kaynağı): insan kararı > veri setinin kendi etiketi > metin modülü > görünen gönderen adı."""
    if m.get("insan") and "iddia_edilen_marka" in m["insan"]:
        marka = m["insan"]["iddia_edilen_marka"]
        return (None if marka in (None, "", "yok") else marka), "insan"
    if (m.get("etiket") or {}).get("iddia_edilen_marka"):
        return m["etiket"]["iddia_edilen_marka"], m["etiket"].get("etiket_kaynagi", "etiket")
    if m["oneri"].get("iddia_edilen_marka"):
        return m["oneri"]["iddia_edilen_marka"], "metin_modulu"
    gonderen = m.get("gonderen_gorunen")
    if gonderen:
        g = metin.analiz_et(f"{gonderen}: x")
        if g.iddia_edilen_marka:
            return g.iddia_edilen_marka, "gonderen_adi"
    return None, "yok"


# IMC25 `scam_type` -> mesaj teması. "others" iş ilanı, çekiliş gibi markanın sektörüyle ilgisiz dolandırıcılıklar.
IMC25_TEMA = {"banking": "banka", "government": "edevlet", "telecom": "operator", "others": "diger_dolandiricilik"}
# Birbirine yakın kabul edilen temalar (PTT hem kargo hem e-ticaret: PttAVM). banka~yatırım (karar f, 20.12.2026):
# kripto borsası (Binance) taklit eden mesajlar hesap/çekim dilinde yazılıyor, metin sözlüğü bunu "banka" sayıyor.
YAKIN_TEMALAR = {frozenset({"kargo", "eticaret"}), frozenset({"banka", "yatirim"})}
# Tema kuralı "farklı" dediği hâlde mesaj tek tek okunarak C eşleşmesi kabul edilenler (20.12.2026). Hepsinde marka
# metinde açıkça yazıyor; tema yalnızca IMC25'in kaba scam_type alanından ya da tek bir sözcükten geliyor.
# M0071 (Trendyol adına iş ilanı) bilerek yok: saldırı yolu mağaza sayfası değil, iş dolandırıcılığı.
ELLE_TEMA_KABUL: dict[str, str] = {
    "M0009": "Binance hesap onayı isteniyor; IMC25 'others' demiş, Binance taklit sayfası saldırının hedefi",
    "M0039": "Halkbank adına fazla kesilen ücret iadesi; 'vergi' sözcüğü temayı e-Devlet yapmış, iddia bankacılık",
    "M0074": "Binance adına BNB hediyesi; IMC25 'others' demiş, Binance taklit sayfası saldırının hedefi",
}
# C_tema: mesajın temasına göre hangi markanın sayfası? Önce temanın kendi adını taşıyan marka (edevlet, hgs),
# yoksa o temada en çok canlı sayfası olan marka (koleksiyonda en çok taklit edilen), eşitlikte alfabetik.
C_TEMA_DISI = {"diger", "diger_dolandiricilik"}
# Elle okunup C_tema'dan çıkarılanlar: metin modülü markayı bulamadı ama mesaj aslında bir marka iddia ediyor.
C_TEMA_HARIC: dict[str, str] = {
    "M0580": "harfleri ayrılarak gizlenmiş 'e-Devlet' iddiası (e -d. E. V. L. E. T); markasız değil",
}


def mesaj_temasi(m: dict) -> tuple[str | None, str]:
    """Mesajın İÇERİĞİNDEN tema (markadan türetilmez). (tema, kaynağı). İnsan kararı önce gelir."""
    if (m.get("insan") or {}).get("tema"):
        return m["insan"]["tema"], "insan"
    ma = metin.analiz_et(m["metin"])
    if ma.tema_kanitlari:
        return ma.tema, "metin_sozlugu"
    if (m.get("imc25") or {}).get("scam_type") in IMC25_TEMA:
        return IMC25_TEMA[m["imc25"]["scam_type"]], "imc25_scam_type"
    return None, "bilinmiyor"


def sayfa_temasi(marka: str) -> str:
    """Sayfanın taklit ettiği markanın sektörü, mesaj temalarıyla aynı adlarla."""
    sektor = marka_temalari()[marka]
    return TEMA_MARKA_ESLEME.get(sektor, sektor)


def tema_uyumu(mt: str | None, st: str, kanitlar: dict | None = None) -> str:
    """kanitlar: metin modülünün tema_kanitlari. Sayfanın teması mesajın en güçlü teması değil ama metinde
    kanıtı varsa "kanitta_var" (karar g, 20.12.2026; ör. HGS mesajı "borcunuz", "icra" yüzünden e-Devlet seçiliyor)."""
    if mt is None:
        return "bilinmiyor"
    if mt == st or frozenset({mt, st}) in YAKIN_TEMALAR:
        return "ayni"
    return "kanitta_var" if kanitlar and st in kanitlar else "farkli"


def _host(u: str) -> str:
    return url.analiz_et(u).host


class Sayfalar:
    """Canlı yakalamalar ve her biri için sayfa modülü çıktısı (bir kez hesaplanır)."""

    def __init__(self, db: sqlite3.Connection, etiketler: dict[str, dict]):
        db.row_factory = sqlite3.Row
        self.satirlar = [dict(r) for r in db.execute(CANLI_SORGU)]
        self.host_dizini: dict[str, dict] = {}
        self.sgb_dizini: dict[int, dict] = {}
        self.analiz: dict[str, sayfa.SayfaAnalizi] = {}
        for r in self.satirlar:
            klasor = KOK / r["klasor"]
            if not (klasor / "info.json").exists():
                continue
            self.analiz[r["yakalama_id"]] = sayfa.analiz_et(klasor)
            self.host_dizini[_host(r["sgb_url"])] = r
            self.sgb_dizini[r["sgb_id"]] = r
        self.etiketler = etiketler
        self.taban = set(marka_temalari())

    def marka(self, r: dict) -> tuple[str | None, str]:
        e = self.etiketler.get(r["yakalama_id"])
        if e and "page_brand" in e:
            marka, tabanda = etiket_markasi(e["page_brand"], self.taban)
            if tabanda:
                return marka, e.get("etiketleyen", "etiket")
        return self.analiz[r["yakalama_id"]].sayfa_markasi, "sayfa_modulu"

    def istenen(self, r: dict) -> list[str]:
        e = self.etiketler.get(r["yakalama_id"])
        if e and e.get("etiketleyen") == "insan" and "istenen_veriler" in e:
            return list(e["istenen_veriler"])
        return self.analiz[r["yakalama_id"]].istenen_veriler

    def insan_onayli(self, r: dict) -> bool:
        return (self.etiketler.get(r["yakalama_id"]) or {}).get("etiketleyen") == "insan"

    def ayni_marka(self, marka: str) -> dict | None:
        """C düzeyi: aynı markayı taklit eden canlı sayfa; en çok veri isteyen önce (deterministik)."""
        adaylar = [r for r in self.satirlar if r["yakalama_id"] in self.analiz and self.marka(r)[0] == marka]
        if not adaylar:
            return None
        adaylar.sort(key=lambda r: (-len(self.analiz[r["yakalama_id"]].istenen_veriler), r["yakalama_id"]))
        return adaylar[0]

    def tema_markasi(self, tema: str) -> str | None:
        """C_tema: bu temanın sayfası seçilecek marka (kural yukarıda, C_TEMA_DISI açıklaması)."""
        sayim: Counter = Counter()
        for r in self.satirlar:
            if r["yakalama_id"] in self.analiz and (mk := self.marka(r)[0]) and sayfa_temasi(mk) == tema:
                sayim[mk] += 1
        if not sayim:
            return None
        if tema in sayim:
            return tema
        return sorted(sayim.items(), key=lambda x: (-x[1], x[0]))[0][0]


def celiskiler(iddia: str | None, ua: url.UrlAnalizi, sayfa_markasi: str | None) -> list[str]:
    """CLAUDE.md'deki çelişki türleri (öneri)."""
    c = []
    if iddia and sayfa_markasi and iddia != sayfa_markasi:
        c.append("message_vs_page_brand")
    if iddia and ua.resmi_marka != iddia:
        c.append("domain_vs_claimed_brand")          # mesaj X diyor, alan adı X'in değil
    if ua.alan_markasi and iddia and ua.alan_markasi != iddia:
        c.append("domain_brand_vs_claimed_brand")    # alan adı başka bir markayı çağrıştırıyor
    if sayfa_markasi and ua.resmi_marka != sayfa_markasi:
        c.append("page_brand_vs_domain")             # sayfa X'i taklit ediyor, alan adı X'in değil
    return c


def uclu(no: int, m: dict, r: dict, duzey: str, url_kaynak: str, mesaj_url: str | None,
         sayfalar: Sayfalar, db: sqlite3.Connection, c_bilgi: dict | None = None) -> dict:
    iddia, iddia_kaynak = iddia_edilen_marka(m)
    adres = mesaj_url or r["sgb_url"]
    kayit_t = alan_yasi.kayit_tarihi(db, adres)
    ref = date.fromisoformat(r["yakalama_utc"][:10]) if r.get("yakalama_utc") else None
    ua = url.analiz_et(adres, kayit_t, ref)
    sa = sayfalar.analiz[r["yakalama_id"]]
    sayfa_markasi, sayfa_marka_kaynak = sayfalar.marka(r)
    ma = metin.analiz_et(m["metin"])
    return {
        "id": f"tr-{no:04d}",
        "match_level": duzey,
        "synthetic": m["sentetik"],
        "message": {"mesaj_id": m["mesaj_id"], "text": m["metin"], "claimed_brand": iddia,
                    "claimed_brand_kaynagi": iddia_kaynak, "theme": mesaj_teması_etiketi(m),
                    "source_type": m["kaynak_turu"], "channel": m["kanal"], "sender_type": m["gonderen_turu"],
                    "collected_month": m["toplama_ayi"], "maskeler": m["maskeler"]},
        "url": {"value": adres, "kaynak": url_kaynak, "domain": ua.kayitli_alan, "host": ua.host,
                "sgb_id": r["sgb_id"], "sgb_desc": r["sgb_desc"], "sgb_date": r["sgb_date"],
                "kayit_tarihi": kayit_t.isoformat() if kayit_t else None},
        "page": {"yakalama_id": r["yakalama_id"], "captured_at_utc": r["yakalama_utc"], "is_live": True,
                 "screenshot": f"{r['klasor']}/shot.png", "html": f"{r['klasor']}/html.txt",
                 "sha256_screenshot": r["sha256_shot"], "sha256_html": r["sha256_html"],
                 "sha256_info": r["sha256_info"], "butunluk_ok": bool(r["butunluk_ok"]),
                 "page_brand": sayfa_markasi, "page_brand_kaynagi": sayfa_marka_kaynak,
                 "has_login_form": sa.has_login_form, "istenen_veriler": sayfalar.istenen(r),
                 "baslik": sa.baslik},
        "analiz": {"metin": {"iddia_edilen_marka": ma.iddia_edilen_marka, "tema": ma.tema,
                             "sinyaller": ma.sinyaller, "gizleme": ma.gizleme},
                   "url": {"alan_markasi": ua.alan_markasi, "resmi_marka": ua.resmi_marka,
                           "teknikler": ua.teknikler, "bulgular": [b.kod for b in ua.bulgular],
                           "puan": ua.puan},
                   "sayfa": {"sayfa_markasi": sa.sayfa_markasi, "bulgular": [b.kod for b in sa.bulgular],
                             "tema": sa.tema}},
        "c_eslesme": c_bilgi,
        "labels": {"is_phishing": True, "is_phishing_kaynagi": "sgb_listesi",
                   "contradictions": celiskiler(iddia, ua, sayfa_markasi),
                   **onay_alani(bool(m.get("insan")) and sayfalar.insan_onayli(r))},
    }


def mesaj_teması_etiketi(m: dict) -> str | None:
    return (m.get("insan") or {}).get("tema") or m["oneri"].get("tema")


def onay_alani(onayli: bool) -> dict:
    """Üçlü insan onaylı = mesajı VE (varsa) sayfası insan tarafından onaylandı. Çelişkiler bu onaylı
    parçalardan hesaplandığı için ayrıca onaylanmaz."""
    return {"etiketleyen": "insan" if onayli else "otomatik_oneri", "insan_onayi": onayli}


def olustur(mesajlar: list[dict], db: sqlite3.Connection, etiketler: dict[str, dict],
            tema_cikti: list[dict] | None = None) -> tuple[list[dict], Counter]:
    """tema_cikti verilirse C_tema üçlüleri ona eklenir (ana listeye karışmaz)."""
    sayfalar = Sayfalar(db, etiketler)
    ucluler: list[dict] = []
    sayac: Counter = Counter()
    for m in mesajlar:
        # Yalnızca oltalama mesajları oltalama sayfalarıyla eşleşir. Meşru, bahis ve reklam mesajları burada
        # üçlü olmaz (meşru üçlüler resmî sayfalarla ayrı kurulur); eski kayıtlarda sınıf alanı yok = oltalama.
        if (sinif := m.get("sinif", "oltalama")) != "oltalama":
            sayac[f"sinif_disi_{sinif}"] += 1
            continue
        r = mesaj_url = None
        duzey = url_kaynak = None
        if m["sentetik"] and m.get("sentetik_icin"):
            r = sayfalar.sgb_dizini.get(m["sentetik_icin"]["sgb_id"])
            if r:
                duzey, url_kaynak = "A", "mesaj"
                mesaj_url = next((u for u in m["urller"] if _host(u) == _host(r["sgb_url"])), r["sgb_url"])
        if r is None:
            for u in m["urller"]:
                if u.lower() == "<url>":
                    continue
                if (aday := sayfalar.host_dizini.get(_host(u))):
                    r, mesaj_url, duzey, url_kaynak = aday, u, "A", "mesaj"
                    break
        c_bilgi = None
        if r is None:
            iddia, kaynak = iddia_edilen_marka(m)
            # WhatsApp/Instagram metinde çoğu zaman iletişim kanalıdır ("WhatsApp'tan yazın"), iddia edilen
            # gönderen değil: yalnızca metin modülünden geliyorsa C eşleşmesine kullanılmaz.
            if iddia and not (iddia in SOSYAL and kaynak == "metin_modulu"):
                aday = sayfalar.ayni_marka(iddia)
                if aday:
                    mt, mt_kaynak = mesaj_temasi(m)
                    st = sayfa_temasi(iddia)
                    uyum = tema_uyumu(mt, st, metin.analiz_et(m["metin"]).tema_kanitlari)
                    if uyum == "farkli" and m["mesaj_id"] in ELLE_TEMA_KABUL:
                        uyum = "elle_kabul"
                    if uyum != "farkli":
                        r, duzey, url_kaynak = aday, "C", "sayfa_kaydi"
                        c_bilgi = {"kural": "ayni_marka_ve_tema", "mesaj_temasi": mt,
                                   "mesaj_temasi_kaynagi": mt_kaynak, "sayfa_temasi": st, "tema_uyumu": uyum}
                        if uyum == "elle_kabul":
                            c_bilgi["elle_kabul_gerekcesi"] = ELLE_TEMA_KABUL[m["mesaj_id"]]
                    else:
                        sayac["tema_farkli_eslesmedi"] += 1
        if r is None and tema_cikti is not None and not m["sentetik"]:
            if (u := c_tema_uclusu(m, sayfalar, db, len(tema_cikti) + 1)):
                tema_cikti.append(u)
                sayac["C_tema_gercek"] += 1
                continue
        if r is None:
            sayac["eslesmeyen_sentetik" if m["sentetik"] else "eslesmeyen_gercek"] += 1
            continue
        ucluler.append(uclu(len(ucluler) + 1, m, r, duzey, url_kaynak, mesaj_url, sayfalar, db, c_bilgi))
        sayac[f"{duzey}_{'sentetik' if m['sentetik'] else 'gercek'}"] += 1
    return ucluler, sayac


def c_tema_uclusu(m: dict, sayfalar: Sayfalar, db: sqlite3.Connection, no: int) -> dict | None:
    """Markasız, bağlantılı, metinde tema kanıtı olan gerçek mesaj -> aynı temadaki sayfa (C_tema)."""
    if m["mesaj_id"] in C_TEMA_HARIC or iddia_edilen_marka(m)[0] or not (m["urller"] or "<url>" in m["metin"].lower()):
        return None
    mt, mt_kaynak = mesaj_temasi(m)
    # Tema metin sözlüğünden ya da insan kararından gelmeli (insan onayı sözlük kanıtından zayıf değil);
    # IMC25'in kaba scam_type alanı markasız eşleşme için yetmez.
    if mt_kaynak not in ("metin_sozlugu", "insan") or mt in C_TEMA_DISI:
        return None
    marka = sayfalar.tema_markasi(mt)
    if not marka or not (r := sayfalar.ayni_marka(marka)):
        return None
    u = uclu(no, m, r, "C_tema", "sayfa_kaydi", None, sayfalar, db,
             {"kural": "ayni_tema_markasiz", "mesaj_temasi": mt, "mesaj_temasi_kaynagi": mt_kaynak,
              "sayfa_temasi": sayfa_temasi(marka), "secilen_marka": marka,
              "secim_kurali": "temanın adını taşıyan marka, yoksa temada en çok sayfası olan marka"})
    u["id"] = f"tt-{no:04d}"
    return u


RESMI_SORGU = """
SELECT * FROM resmi_yakalama r WHERE r.canli_mi = 1 AND r.yakalama_id = (
    SELECT MAX(z.yakalama_id) FROM resmi_yakalama z WHERE z.host = r.host AND z.canli_mi = 1)
"""


def mesru_ucluler(mesajlar: list[dict], db: sqlite3.Connection,
                  etiketler: dict[str, dict] | None = None) -> tuple[list[dict], Counter]:
    """Düzey M (K5): meşru mesaj + kendi bağlantısı + o alan adının bugünkü ana sayfası (crawler/resmi_yakala.py).
    Bağlantının yolu maskeli olduğundan sayfa mesajın gösterdiği sayfa değildir; bu ayrı raporlanır. Sayfa
    yakalanamadıysa (kısaltıcı, hata) üçlü yine kurulur, `page.is_live: false`: çelişki skoru sayfa ilişkilerini
    "bilinmiyor" yapar. Sentetik meşru mesaj yoktur."""
    db.row_factory = sqlite3.Row
    try:
        sayfalar = {r["host"]: dict(r) for r in db.execute(RESMI_SORGU)}
    except sqlite3.OperationalError:          # tablo henüz yok
        sayfalar = {}
    ucluler: list[dict] = []
    sayac: Counter = Counter()
    for m in mesajlar:
        if m.get("sinif") != "mesru" or m.get("sentetik"):
            continue
        adresler = [u for u in m["urller"] if u.lower() != "<url>"]
        if not adresler:
            sayac["baglantisiz"] += 1
            continue
        # Yakalanmış sayfası olan ilk bağlantı; yoksa ilk bağlantı
        adres = next((u for u in adresler if _host(u) in sayfalar), adresler[0])
        r = sayfalar.get(_host(adres))
        iddia, iddia_kaynak = iddia_edilen_marka(m)
        ma = metin.analiz_et(m["metin"])
        ua = url.analiz_et(adres)
        sa = sayfa.analiz_et(KOK / r["klasor"]) if r else None
        sayac["sayfali" if r else "sayfasiz"] += 1
        e = (etiketler or {}).get(r["yakalama_id"]) if r else None
        sayfa_insan = bool(e and e.get("etiketleyen") == "insan")
        s_marka, s_kaynak = (sa.sayfa_markasi, "sayfa_modulu") if sa else (None, None)
        if sayfa_insan and "page_brand" in e:
            s_marka = None if e["page_brand"] in (None, "", "yok") else e["page_brand"]
            s_kaynak = "insan"
        s_istenen = list(e["istenen_veriler"]) if sayfa_insan and "istenen_veriler" in e else (
            sa.istenen_veriler if sa else [])
        ucluler.append({
            "id": f"tr-m{len(ucluler) + 1:04d}",
            "match_level": "M",
            "synthetic": False,
            "message": {"mesaj_id": m["mesaj_id"], "text": m["metin"], "claimed_brand": iddia,
                        "claimed_brand_kaynagi": iddia_kaynak, "theme": mesaj_teması_etiketi(m),
                        "source_type": m["kaynak_turu"], "channel": m["kanal"], "sender_type": m["gonderen_turu"],
                        "collected_month": m["toplama_ayi"], "maskeler": m["maskeler"]},
            "url": {"value": adres, "kaynak": "mesaj", "domain": ua.kayitli_alan, "host": ua.host,
                    "sgb_id": None, "sgb_desc": None, "sgb_date": None, "kayit_tarihi": None},
            "page": ({"yakalama_id": r["yakalama_id"], "captured_at_utc": r["yakalama_utc"], "is_live": True,
                      "screenshot": f"{r['klasor']}/shot.png", "html": f"{r['klasor']}/html.txt",
                      "sha256_screenshot": r["sha256_shot"], "sha256_html": r["sha256_html"],
                      "sha256_info": r["sha256_info"], "butunluk_ok": bool(r["butunluk_ok"]),
                      "page_brand": s_marka, "page_brand_kaynagi": s_kaynak,
                      "has_login_form": sa.has_login_form, "istenen_veriler": s_istenen,
                      "baslik": sa.baslik, "kapsam": "alan_adinin_ana_sayfasi"}
                     if r else {"is_live": False, "page_brand": None, "istenen_veriler": [], "html": None}),
            "analiz": {"metin": {"iddia_edilen_marka": ma.iddia_edilen_marka, "tema": ma.tema,
                                 "sinyaller": ma.sinyaller, "gizleme": ma.gizleme},
                       "url": {"alan_markasi": ua.alan_markasi, "resmi_marka": ua.resmi_marka,
                               "teknikler": ua.teknikler, "bulgular": [b.kod for b in ua.bulgular], "puan": ua.puan},
                       "sayfa": ({"sayfa_markasi": sa.sayfa_markasi, "bulgular": [b.kod for b in sa.bulgular],
                                  "tema": sa.tema} if sa else None)},
            "c_eslesme": None,
            "labels": {"is_phishing": False, "is_phishing_kaynagi": "mesaj_sinif_etiketi",
                       "contradictions": [], **onay_alani(bool(m.get("insan")) and (sayfa_insan or not r))},
        })
    return ucluler, sayac


def main() -> None:
    db = sqlite3.connect(DB)
    mesajlar = insan_etiketi_uygula(kayitlari_oku(MESAJLAR), mesaj_onaylari())
    etiketler = sayfa_etiketleri()
    tema: list[dict] = []
    ucluler, sayac = olustur(mesajlar, db, etiketler, tema_cikti=tema)
    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    TEMA_CIKTI.write_text("".join(json.dumps(u, ensure_ascii=False) + "\n" for u in tema), encoding="utf-8")
    CIKTI.write_text("".join(json.dumps(u, ensure_ascii=False) + "\n" for u in ucluler), encoding="utf-8")
    mesru, msayac = mesru_ucluler(mesajlar, db, etiketler)
    MESRU_CIKTI.write_text("".join(json.dumps(u, ensure_ascii=False) + "\n" for u in mesru), encoding="utf-8")
    print(f"{len(mesru)} meşru üçlü (M) -> {MESRU_CIKTI.relative_to(KOK)}  {dict(sorted(msayac.items()))}")
    print(f"{len(ucluler)} üçlü -> {CIKTI.relative_to(KOK)}")
    print(f"{len(tema)} C_tema üçlüsü (ayrı raporlanır) -> {TEMA_CIKTI.relative_to(KOK)}",
          dict(Counter(u["c_eslesme"]["secilen_marka"] for u in tema).most_common()))
    print("  düzey/tür:", dict(sorted(sayac.items())))
    print("  çelişki önerileri:", Counter(c for u in ucluler for c in u["labels"]["contradictions"]).most_common())
    print("  sayfa markası kaynağı:", Counter(u["page"]["page_brand_kaynagi"] for u in ucluler).most_common())
    hepsi = ucluler + tema + mesru
    print("  insan onaylı üçlü:", sum(u["labels"]["insan_onayi"] for u in hepsi), "/", len(hepsi))
    print("  bütünlük doğrulanmış sayfa:", sum(u["page"]["butunluk_ok"] for u in ucluler), "/", len(ucluler))


if __name__ == "__main__":
    main()
