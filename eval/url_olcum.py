"""URL modülünü ölçer.

  1. Oltanom URL tablosu (sentetik): `label` (phishing/legitimate) ile "şüpheli" kararı; `target_brand`
     ile alan adından çıkarılan marka; `technique` ile bulunan teknik.
  2. Gerçek, oltalama olmayan URL'ler: TurkishSMSCollection ve akuysal mesajlarındaki bağlantılar
     (2011-2016 reklam ve kişisel SMS). Burada "şüpheli" denen her adres yanlış alarm adayıdır.
  3. Gerçek oltalama alan adları: SGB veritabanı. Etiketli marka yok; kaçının şüpheli bulunduğu ve
     hangi markaların çıktığı raporlanır (elle örnek kontrolü için).

Yöntem notu: Kurallar Oltanom train bölümüne ve SGB kayıtlarına bakılarak geliştirildi; Oltanom test
bölümü en sonda bir kez ölçülür. SGB kayıtları geliştirmede görüldüğü için oradaki oran iyimserdir.
Kullanım: uv run python -m eval.url_olcum --bolum train
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from collections import Counter
from pathlib import Path

import pandas as pd

from analyzers.metin import url_ayir
from analyzers.url import analiz_et
from eval.metin_marka import OLTANOM_ESLEME, TURKISHSMS, olc

KOK = Path(__file__).resolve().parent.parent
OLTANOM_URL = KOK / "data" / "external" / "oltanom" / "data" / "urls"
AKUYSAL = KOK / "data" / "external" / "akuysal" / "data"
SGB_DB = KOK / "data" / "sgb.sqlite"
SONUC = KOK / "eval" / "sonuclar"
# Alan adında marka olması beklenen Oltanom teknikleri (shortener, messenger_link vb. markasız)
MARKALI_TEKNIKLER = ("combosquatting", "typosquatting", "homoglyph", "subdomain_abuse", "gov_spoof",
                     "free_hosting")


def ikili(dogru: list[bool], tahmin: list[bool]) -> dict:
    dp = sum(d and t for d, t in zip(dogru, tahmin))
    yp = sum(t and not d for d, t in zip(dogru, tahmin))
    yn = sum(d and not t for d, t in zip(dogru, tahmin))
    dn = sum(not d and not t for d, t in zip(dogru, tahmin))
    k = dp / (dp + yp) if dp + yp else 0.0
    r = dp / (dp + yn) if dp + yn else 0.0
    # meşru sınıf için de F1 (makro-F1 için)
    k0 = dn / (dn + yn) if dn + yn else 0.0
    r0 = dn / (dn + yp) if dn + yp else 0.0
    f1 = 2 * k * r / (k + r) if k + r else 0.0
    f0 = 2 * k0 * r0 / (k0 + r0) if k0 + r0 else 0.0
    return {"dp": dp, "yp": yp, "yn": yn, "dn": dn, "kesinlik": round(k, 3), "duyarlilik": round(r, 3),
            "f1": round(f1, 3), "makro_f1": round((f1 + f0) / 2, 3)}


def oltanom(bolum: str) -> dict:
    df = pd.read_parquet(OLTANOM_URL / f"{bolum}.parquet")
    analizler = [analiz_et(u) for u in df.url]
    df["supheli"] = [a.supheli for a in analizler]
    df["alan_markasi"] = [a.alan_markasi for a in analizler]
    df["resmi_marka"] = [a.resmi_marka for a in analizler]
    df["teknikler"] = [",".join(a.teknikler) for a in analizler]
    df["beklenen"] = df.target_brand.map(OLTANOM_ESLEME)
    sonuc = {"satir": len(df), "tespit": ikili(list(df.label == "phishing"), list(df.supheli))}
    sonuc["teknik_bazinda_supheli_orani"] = {
        t: {"n": len(g), "supheli": round(g.supheli.mean(), 3)} for t, g in df.groupby("technique")}
    markali = df[df.technique.isin(MARKALI_TEKNIKLER) & df.beklenen.notna()]
    sonuc["alan_markasi"] = olc(list(markali.beklenen), list(markali.alan_markasi))
    sonuc["alan_markasi_teknik_bazinda"] = {
        t: olc(list(g.beklenen), list(g.alan_markasi)) for t, g in markali.groupby("technique")}
    resmi = df[(df.technique == "official_domain") & df.beklenen.notna()]
    sonuc["resmi_alan_tanima"] = olc(list(resmi.beklenen), list(resmi.resmi_marka))
    hatalar = df[(df.label == "phishing") != df.supheli]
    sonuc["tespit_hatalari"] = [{"url": r.url, "etiket": r.label, "teknik": r.technique}
                                for r in hatalar.head(40).itertuples()]
    yanlis_marka = markali[markali.alan_markasi != markali.beklenen]
    sonuc["marka_hatalari"] = Counter(f"{r.technique}: {r.beklenen} -> {r.alan_markasi}"
                                      for r in yanlis_marka.itertuples()).most_common(25)
    sonuc["marka_hata_ornekleri"] = [{"url": r.url, "beklenen": r.beklenen, "bulunan": r.alan_markasi}
                                     for r in yanlis_marka.head(25).itertuples()]
    return sonuc


def gercek_mesru_urller() -> dict:
    """Oltalama olmayan gerçek SMS'lerdeki bağlantılar (reklam + kişisel)."""
    metinler = list(pd.read_csv(TURKISHSMS, sep=";", on_bad_lines="skip").Message.astype(str))
    for f in sorted(AKUYSAL.glob("*.parquet")):
        d = pd.read_parquet(f)
        metinler += list(d[d.columns[0]].astype(str))
    urller = sorted({u for t in metinler for u in url_ayir(t)[1]})
    analizler = [analiz_et(u) for u in urller]
    supheli = [a for a in analizler if a.supheli]
    return {"url": len(urller), "supheli": len(supheli), "yanlis_alarm_orani": round(len(supheli) / len(urller), 3)
            if urller else 0.0, "marka_bulunan": sum(bool(a.alan_markasi) for a in analizler),
            "supheli_ornekler": [{"url": a.url, "puan": a.puan, "bulgular": [b.kod for b in a.bulgular],
                                  "marka": a.alan_markasi} for a in supheli[:60]],
            "marka_bulunan_ornekler": [{"url": a.url, "marka": a.alan_markasi, "teknik": a.teknikler}
                                       for a in analizler if a.alan_markasi][:60]}


def sgb() -> dict:
    db = sqlite3.connect(SGB_DB)
    kayitlar = db.execute("select url, desc from sgb_kayit").fetchall()
    analizler = [(d, analiz_et(u)) for u, d in kayitlar]
    sonuc = {"alan": len(analizler),
             "supheli": sum(a.supheli for _, a in analizler),
             "marka_bulunan": sum(bool(a.alan_markasi) for _, a in analizler),
             "kategori_bazinda": {}}
    for kat in ("PH", "BP"):
        alt = [a for d, a in analizler if d == kat]
        if alt:
            sonuc["kategori_bazinda"][kat] = {"alan": len(alt), "supheli": sum(a.supheli for a in alt),
                                              "marka_bulunan": sum(bool(a.alan_markasi) for a in alt)}
    sonuc["markalar"] = Counter(a.alan_markasi for _, a in analizler if a.alan_markasi).most_common()
    sonuc["teknikler"] = Counter(t for _, a in analizler for t in a.teknikler).most_common()
    sonuc["bulgular"] = Counter(b.kod for _, a in analizler for b in a.bulgular).most_common()
    sonuc["marka_ornekleri"] = [{"alan": a.host, "marka": a.alan_markasi, "teknik": a.teknikler,
                                 "parca": a.marka_eslesmeleri[0].parca} for _, a in analizler if a.alan_markasi]
    sonuc["supheli_olmayanlar"] = [a.host for _, a in analizler if not a.supheli][:80]
    return sonuc


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--bolum", default="train", choices=["train", "validation", "test"])
    a = p.parse_args()
    sonuc = {"oltanom_bolum": a.bolum, "oltanom": oltanom(a.bolum), "gercek_mesru": gercek_mesru_urller(),
             "sgb": sgb()}
    SONUC.mkdir(parents=True, exist_ok=True)
    yol = SONUC / f"url_{a.bolum}.json"
    yol.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    o = sonuc["oltanom"]
    print(f"Oltanom/{a.bolum} ({o['satir']} URL) tespit: {o['tespit']}")
    print("  teknik bazında şüpheli oranı:", {t: v["supheli"] for t, v in o["teknik_bazinda_supheli_orani"].items()})
    print(f"  alan markası (markalı teknikler): {o['alan_markasi']}")
    print("  teknik bazında marka F1:", {t: v["f1"] for t, v in o["alan_markasi_teknik_bazinda"].items()})
    print(f"  resmî alan tanıma: {o['resmi_alan_tanima']}")
    print("  marka hataları:", o["marka_hatalari"][:10])
    g = sonuc["gercek_mesru"]
    print(f"Gerçek oltalama dışı SMS URL'leri: {g['url']} adres, {g['supheli']} şüpheli "
          f"(oran {g['yanlis_alarm_orani']}), {g['marka_bulunan']} marka bulundu")
    s = sonuc["sgb"]
    print(f"SGB: {s['alan']} alan, {s['supheli']} şüpheli, {s['marka_bulunan']} marka bulundu; "
          f"{s['kategori_bazinda']}")
    print("  markalar:", s["markalar"][:20])
    print("  teknikler:", s["teknikler"])
    print(f"Ayrıntı: {yol.relative_to(KOK)}")


if __name__ == "__main__":
    main()
