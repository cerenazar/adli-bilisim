"""Üçlü veri seti oluşturucu: mesaj + bağlantı + sayfa (H2).

Her mesaj (data/messages/mesajlar.jsonl) bir sayfa yakalamasına bağlanır:
  A  Mesajdaki bağlantının alan adı SGB kayıtlarında var ve sayfası canlıyken yakalandı.
     Sentetik mesajlar da buraya girer: mesaj, yakalanan sayfanın gerçek adresi için yazıldı.
  C  Mesajda bağlantı yok, maskeli ya da yakalanmamış: aynı markayı taklit eden (tercihen aynı temadaki)
     başka bir canlı sayfayla eşleştirilir. Bu durumda `url` alanı sayfanın adresidir, mesajın değil
     (`url.kaynak: sayfa_kaydi`).
  B  (urlscan.io arşivi) henüz yok; alan şemada açık.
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
CIKTI = KOK / "data" / "dataset" / "ucluler.jsonl"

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


def iddia_edilen_marka(m: dict) -> tuple[str | None, str]:
    """(marka, kaynağı): veri setinin kendi etiketi > metin modülü > görünen gönderen adı."""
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
# Birbirine yakın kabul edilen temalar (PTT hem kargo hem e-ticaret: PttAVM)
YAKIN_TEMALAR = {frozenset({"kargo", "eticaret"})}


def mesaj_temasi(m: dict) -> tuple[str | None, str]:
    """Mesajın İÇERİĞİNDEN tema (markadan türetilmez). (tema, kaynağı)"""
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


def tema_uyumu(mt: str | None, st: str) -> str:
    if mt is None:
        return "bilinmiyor"
    return "ayni" if mt == st or frozenset({mt, st}) in YAKIN_TEMALAR else "farkli"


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

    def ayni_marka(self, marka: str) -> dict | None:
        """C düzeyi: aynı markayı taklit eden canlı sayfa; en çok veri isteyen önce (deterministik)."""
        adaylar = [r for r in self.satirlar if r["yakalama_id"] in self.analiz and self.marka(r)[0] == marka]
        if not adaylar:
            return None
        adaylar.sort(key=lambda r: (-len(self.analiz[r["yakalama_id"]].istenen_veriler), r["yakalama_id"]))
        return adaylar[0]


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
                    "claimed_brand_kaynagi": iddia_kaynak, "theme": m["oneri"].get("tema"),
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
                 "has_login_form": sa.has_login_form, "istenen_veriler": sa.istenen_veriler,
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
                   "etiketleyen": "otomatik_oneri", "insan_onayi": False},
    }


def olustur(mesajlar: list[dict], db: sqlite3.Connection, etiketler: dict[str, dict]) -> tuple[list[dict], Counter]:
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
                    uyum = tema_uyumu(mt, st)
                    if uyum != "farkli":
                        r, duzey, url_kaynak = aday, "C", "sayfa_kaydi"
                        c_bilgi = {"kural": "ayni_marka_ve_tema", "mesaj_temasi": mt,
                                   "mesaj_temasi_kaynagi": mt_kaynak, "sayfa_temasi": st, "tema_uyumu": uyum}
                    else:
                        sayac["tema_farkli_eslesmedi"] += 1
        if r is None:
            sayac["eslesmeyen_sentetik" if m["sentetik"] else "eslesmeyen_gercek"] += 1
            continue
        ucluler.append(uclu(len(ucluler) + 1, m, r, duzey, url_kaynak, mesaj_url, sayfalar, db, c_bilgi))
        sayac[f"{duzey}_{'sentetik' if m['sentetik'] else 'gercek'}"] += 1
    return ucluler, sayac


def main() -> None:
    db = sqlite3.connect(DB)
    ucluler, sayac = olustur(kayitlari_oku(MESAJLAR), db, sayfa_etiketleri())
    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    CIKTI.write_text("".join(json.dumps(u, ensure_ascii=False) + "\n" for u in ucluler), encoding="utf-8")
    print(f"{len(ucluler)} üçlü -> {CIKTI.relative_to(KOK)}")
    print("  düzey/tür:", dict(sorted(sayac.items())))
    print("  çelişki önerileri:", Counter(c for u in ucluler for c in u["labels"]["contradictions"]).most_common())
    print("  sayfa markası kaynağı:", Counter(u["page"]["page_brand_kaynagi"] for u in ucluler).most_common())
    print("  bütünlük doğrulanmış sayfa:", sum(u["page"]["butunluk_ok"] for u in ucluler), "/", len(ucluler))


if __name__ == "__main__":
    main()
