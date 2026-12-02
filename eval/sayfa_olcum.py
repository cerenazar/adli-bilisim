"""Sayfa modülünü ölçer.

Referans: data/etiketler/sayfa_taslak.jsonl. Bu etiketleri bir ajan ekran görüntüsü + HTML'e bakarak
yazdı; henüz insan tarafından gözden geçirilmedi. Bu yüzden sonuç "taslak etiketlerle uyum" olarak
raporlanır, doğruluk olarak değil. Etiketler gözden geçirilince aynı betik yeniden çalıştırılır.

Ayrıca tüm canlı yakalamalarda (etiketsiz) marka ve bulgu dağılımı çıkarılır.
Kullanım: uv run python -m eval.sayfa_olcum
"""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from pathlib import Path

from analyzers.metin import markalar
from analyzers.sayfa import analiz_et
from eval.metin_marka import olc
from eval.url_olcum import ikili

KOK = Path(__file__).resolve().parent.parent
ETIKETLER = KOK / "data" / "etiketler" / "sayfa_taslak.jsonl"
SONUC = KOK / "eval" / "sonuclar" / "sayfa.json"
ICERIKSIZ = {"park_veya_bos": {"bos", "park"}, "erisim_engeli": {"engel"}}


def klasorler() -> dict[str, Path]:
    return {p.name: p for p in (KOK / "data" / "pages").glob("*/PG-*") if (p / "info.json").exists()}


def taslak_uyum() -> dict:
    tabanda = {m["id"] for m in markalar()}
    yollar = klasorler()
    etiketler = [json.loads(s) for s in ETIKETLER.read_text(encoding="utf-8").splitlines() if s.strip()]
    satirlar = []
    for e in etiketler:
        if e["yakalama_id"] not in yollar:
            continue
        a = analiz_et(yollar[e["yakalama_id"]])
        beklenen = e["page_brand"] if e["page_brand"] in tabanda else None
        satirlar.append((e, a, beklenen))
    markali = [(e, a, b) for e, a, b in satirlar if b]
    markasiz = [(e, a, b) for e, a, b in satirlar if not b]
    sonuc = {
        "sayfa": len(satirlar),
        "marka_tabandaki_sayfalarda": olc([b for _, _, b in markali], [a.sayfa_markasi for _, a, _ in markali]),
        "markasiz_sayfada_marka_iddiasi": sum(bool(a.sayfa_markasi) for _, a, _ in markasiz),
        "markasiz_sayfa": len(markasiz),
        "giris_formu": ikili([e["has_login_form"] for e, _, _ in satirlar], [a.has_login_form for _, a, _ in satirlar]),
        "icerik_durumu": ikili([e["kategori"] in ICERIKSIZ for e, _, _ in satirlar],
                               [a.icerik_durumu is not None for _, a, _ in satirlar]),
    }
    alanlar = {}
    for veri in ("sifre", "tckn", "kart", "cvv", "sms_kodu", "telefon", "ad_soyad", "adres", "iban", "dogum_tarihi"):
        alanlar[veri] = ikili([veri in e["istenen_veriler"] for e, _, _ in satirlar],
                              [veri in a.istenen_veriler for _, a, _ in satirlar])
    sonuc["istenen_veriler"] = {k: {x: v[x] for x in ("dp", "yp", "yn", "kesinlik", "duyarlilik")} for k, v in alanlar.items()}
    sonuc["uyusmazliklar"] = [
        {"yakalama_id": e["yakalama_id"], "taslak_marka": e["page_brand"], "bulunan": a.sayfa_markasi,
         "adaylar": [(x.marka, x.puan) for x in a.marka_adaylari[:3]], "baslik": (a.baslik or "")[:80],
         "taslak_guven": e["guven"], "taslak_gerekce": e["gerekce"][:160]}
        for e, a, b in satirlar if a.sayfa_markasi != b]
    return sonuc


def canli_sayfalar() -> dict:
    db = sqlite3.connect(KOK / "data" / "sgb.sqlite")
    yollar = klasorler()
    # her alan adı için en son canlı yakalama
    satirlar = db.execute("""SELECT y.yakalama_id, y.sgb_id FROM sayfa_yakalama y
        WHERE y.canli_mi = 1 AND y.yakalama_id = (SELECT MAX(z.yakalama_id) FROM sayfa_yakalama z
                                                  WHERE z.sgb_id = y.sgb_id AND z.canli_mi = 1)""").fetchall()
    analizler = [analiz_et(yollar[y]) for y, _ in satirlar if y in yollar]
    return {"alan_adi": len(analizler),
            "marka_bulunan": sum(bool(a.sayfa_markasi) for a in analizler),
            "markalar": Counter(a.sayfa_markasi for a in analizler if a.sayfa_markasi).most_common(),
            "giris_formu": sum(a.has_login_form for a in analizler),
            "istenen_veriler": Counter(v for a in analizler for v in a.istenen_veriler).most_common(),
            "bulgular": Counter(b.kod for a in analizler for b in a.bulgular).most_common(),
            "dil": Counter(a.dil for a in analizler).most_common(),
            "tema": Counter(a.tema for a in analizler).most_common()}


def main() -> None:
    sonuc = {"taslak_etiketlerle_uyum": taslak_uyum(), "canli_sayfalar": canli_sayfalar()}
    SONUC.parent.mkdir(parents=True, exist_ok=True)
    SONUC.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")
    t = sonuc["taslak_etiketlerle_uyum"]
    print(f"Taslak etiketli {t['sayfa']} sayfa")
    print(f"  marka (tabandaki markalar): {t['marka_tabandaki_sayfalarda']}")
    print(f"  markasız {t['markasiz_sayfa']} sayfada marka iddiası: {t['markasiz_sayfada_marka_iddiasi']}")
    print(f"  giriş formu: {t['giris_formu']}")
    print(f"  içeriksiz (park/boş/engel): {t['icerik_durumu']}")
    print("  istenen veriler (kesinlik/duyarlılık):", {k: (v['kesinlik'], v['duyarlilik']) for k, v in t['istenen_veriler'].items()})
    for u in t["uyusmazliklar"]:
        print(f"   ≠ {u['taslak_marka']:18} -> {u['bulunan']}  {u['adaylar']}  | {u['baslik'][:50]}")
    c = sonuc["canli_sayfalar"]
    print(f"Canlı sayfalar ({c['alan_adi']} alan adı): {c['marka_bulunan']} markalı, {c['giris_formu']} giriş formu")
    print("  markalar:", c["markalar"])
    print("  istenen:", c["istenen_veriler"])
    print("  bulgular:", c["bulgular"], " dil:", c["dil"])
    print(f"Ayrıntı: {SONUC.relative_to(KOK)}")


if __name__ == "__main__":
    main()
