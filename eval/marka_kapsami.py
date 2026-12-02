"""Marka tabanının kapsamı: tabandaki kurumlar gerçekten "sık taklit edilen" kurumlar mı? (H1 gerekçesi)

Her kurum için dört bağımsız kaynakta kaç kez görüldüğü sayılır:
  sgb_alan   SGB oltalama alan adlarında URL modülünün bulduğu marka (gerçek, 28.11.2026'dan beri)
  sayfa      Canlı yakalanan oltalama sayfalarının taklit ettiği marka (gerçek; taslak etiket, yoksa sayfa modülü)
  oltanom    Oltanom sentetik veri setinde mesajın adına konuştuğu kurum (`claimed_sender`)
  imc25      IMC25 gerçek Türkçe mesajlarında hedef kurum (`named_entity`)
Ayrıca verimizde görülen ama tabanda OLMAYAN kurumlar listelenir (tabanın eksikleri).
Kullanım: uv run python -m eval.marka_kapsami
"""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from pathlib import Path

import pandas as pd

from analyzers import url
from analyzers.metin import markalar
from dataset.olustur import Sayfalar, etiket_markasi, sayfa_etiketleri
from eval.metin_marka import IMC25, IMC25_ESLEME, OLTANOM, OLTANOM_ESLEME

KOK = Path(__file__).resolve().parent.parent
SONUC = KOK / "eval" / "sonuclar" / "marka_kapsami.json"


def main() -> None:
    db = sqlite3.connect(KOK / "data" / "sgb.sqlite")
    taban = {m["id"]: m["ad"] for m in markalar()}

    sgb_urller = [u for (u,) in db.execute("SELECT url FROM sgb_kayit")]
    sgb = Counter(a for u in sgb_urller if (a := url.analiz_et(u).alan_markasi))

    etiketler = sayfa_etiketleri()
    sayfalar = Sayfalar(db, etiketler)
    sayfa = Counter()
    tabanda_olmayan_sayfa = Counter()
    for r in sayfalar.satirlar:
        if r["yakalama_id"] not in sayfalar.analiz:
            continue
        e = etiketler.get(r["yakalama_id"])
        if e and "page_brand" in e:
            ad, tabanda = etiket_markasi(e["page_brand"], set(taban))
            if not tabanda:
                tabanda_olmayan_sayfa[ad] += 1
                continue
        m, _ = sayfalar.marka(r)
        if m:
            sayfa[m] += 1

    oltanom = Counter()
    for bolum in ("train", "validation", "test"):
        df = pd.read_parquet(OLTANOM / f"{bolum}.parquet")
        oltanom.update(OLTANOM_ESLEME[k] for k in df.claimed_sender.dropna() if k in OLTANOM_ESLEME)
    oltanom_disi = sorted({k for b in ("train", "validation", "test")
                           for k in pd.read_parquet(OLTANOM / f"{b}.parquet").claimed_sender.dropna()
                           if k not in OLTANOM_ESLEME})

    imc = pd.read_csv(IMC25, low_memory=False)
    imc = imc[imc.language.astype(str).str.lower().isin(["tr", "turkish"]) & (imc.scam_type != "spam")]
    varliklar = imc.named_entity.dropna().astype(str).str.strip().str.lower()
    imc25 = Counter(IMC25_ESLEME[v] for v in varliklar if v in IMC25_ESLEME)
    imc25_disi = Counter(v for v in varliklar if v not in IMC25_ESLEME)

    tablo = []
    for mid, ad in taban.items():
        satir = {"marka": mid, "ad": ad, "sgb_alan": sgb[mid], "sayfa": sayfa[mid], "oltanom": oltanom[mid],
                 "imc25": imc25[mid]}
        satir["gercek_kaynak_sayisi"] = sum(1 for k in ("sgb_alan", "sayfa", "imc25") if satir[k])
        satir["herhangi_kaynak"] = sum(1 for k in ("sgb_alan", "sayfa", "oltanom", "imc25") if satir[k])
        tablo.append(satir)
    tablo.sort(key=lambda s: (-s["gercek_kaynak_sayisi"], -(s["sgb_alan"] + s["sayfa"] + s["imc25"]), s["marka"]))

    sonuc = {
        "kurum": len(taban),
        "sgb_alan_adi": len(sgb_urller), "sgb_markali": sum(sgb.values()),
        "canli_sayfa": len(sayfalar.analiz), "sayfa_markali": sum(sayfa.values()),
        "gercek_veride_gorulen_kurum": sum(1 for s in tablo if s["gercek_kaynak_sayisi"]),
        "herhangi_kaynakta_gorulen_kurum": sum(1 for s in tablo if s["herhangi_kaynak"]),
        "hicbir_kaynakta_gorulmeyen": [s["marka"] for s in tablo if not s["herhangi_kaynak"]],
        "tablo": tablo,
        "tabanda_olmayan": {"sayfa_taslak_etiketleri": tabanda_olmayan_sayfa.most_common(),
                            "imc25_named_entity": imc25_disi.most_common(),
                            "oltanom_claimed_sender": oltanom_disi},
    }
    SONUC.parent.mkdir(parents=True, exist_ok=True)
    SONUC.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{sonuc['kurum']} kurum; gerçek veride görülen {sonuc['gercek_veride_gorulen_kurum']}, "
          f"herhangi bir kaynakta görülen {sonuc['herhangi_kaynakta_gorulen_kurum']}")
    print(f"SGB: {sonuc['sgb_alan_adi']} alan adından {sonuc['sgb_markali']}'inde tabandaki bir marka var; "
          f"canlı sayfa: {sonuc['canli_sayfa']} sayfadan {sonuc['sayfa_markali']}'inde")
    print("hiçbir kaynakta görülmeyen:", sonuc["hicbir_kaynakta_gorulmeyen"])
    for s in tablo:
        print(f"  {s['marka']:<12} sgb={s['sgb_alan']:<3} sayfa={s['sayfa']:<3} oltanom={s['oltanom']:<4} imc25={s['imc25']}")
    print("tabanda olmayan:", json.dumps(sonuc["tabanda_olmayan"], ensure_ascii=False))
    print(f"Ayrıntı: {SONUC.relative_to(KOK)}")


if __name__ == "__main__":
    main()
