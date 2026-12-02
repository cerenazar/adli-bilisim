"""Otomatik toplama altyapısının günlük çalışma kanıtı (H1: "listenin her gün otomatik taranması").

Gün gün (UTC): toplayıcı çalışma sayısı, SGB'den gelen yeni kayıt, sayfa yakalama denemesi ve canlı sayfa,
delil bütünlüğü doğrulanan yakalama. Ayrıca canlı olmayan denemelerin NEDENİ: sayfa açılamadıysa bunun
alan adının kapanmasından mı yoksa bizim altyapımızdan (Tor) mı kaynaklandığı, aynı anda yapılan Türkiye'den
erişim denemesiyle (`tr_erisim.json`) ayrılır.
Kaynak: data/sgb.sqlite (calisma, sgb_kayit, sayfa_yakalama) ve data/pages/*/*/tr_erisim.json.
Kullanım: uv run python -m eval.altyapi_ozeti   (sonuç: eval/sonuclar/altyapi_ozeti.json)
"""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SONUC = KOK / "eval" / "sonuclar" / "altyapi_ozeti.json"

# Sonuç kodu -> rapordaki açıklama. Sıra, tablodaki sıradır.
NEDENLER = {
    "canli": "Canlı oltalama sayfası yakalandı",
    "dns_yok": "Alan adı çözülmüyor (DNS kaydı yok: alan adı kapatılmış ya da askıya alınmış)",
    "tr_engel": "Yalnızca Türkiye ISS engel sayfası yanıt veriyor; Tor üzerinden açılmadı",
    "zaman_asimi": "Sunucu yanıt vermedi (zaman aşımı, boş yanıt, bağlantı reddi)",
    "http_hata": "Sunucu hata kodu döndü (HTTP 4xx/5xx)",
    "park": "Park/varsayılan sayfa (kit kurulmamış ya da kaldırılmış)",
    "bos": "Boş sayfa",
    "engel": "Bot denetimi sayfası (Cloudflare vb.)",
    "gizleme": "Meşru bir siteye yönlendirildi (gizleme)",
    "tor_erisemedi": "Türkiye'den açılıyor ama Tor üzerinden açılamadı (altyapı kaynaklı)",
    "olculmedi": "Sayfa açılamadı; neden ölçülmedi (Türkiye erişim denemesi eklenmeden önceki yakalamalar)",
}


def deneme_sonucu(s: dict, tr: dict | None) -> str:
    """Bir yakalama denemesinin sonuç kodu. `s`: sayfa_yakalama satırı, `tr`: tr_erisim.json içeriği."""
    if s["canli_mi"]:
        return "canli"
    if s["hata"]:
        if "SOCKS" not in s["hata"]:
            return "zaman_asimi"
        # Tor çıkış düğümü bağlantı kuramadı. Neden: aynı anda Türkiye'den yapılan denemeye bakılır.
        if tr is None:
            return "olculmedi"
        tr_hata = str(tr.get("hata") or "")
        if "gaierror" in tr_hata:
            return "dns_yok"
        if tr_hata:
            return "zaman_asimi"
        if tr.get("engelli"):
            return "tr_engel"
        return "tor_erisemedi"
    if s["icerik_durumu"]:
        return s["icerik_durumu"]
    if s["http_durum"] is None or s["http_durum"] >= 400:
        return "http_hata"
    if s["site_disi"]:
        return "gizleme"
    return "http_hata"


def main() -> None:
    db = sqlite3.connect(KOK / "data" / "sgb.sqlite")
    db.row_factory = sqlite3.Row
    calisma = {g: (n, y) for g, n, y in db.execute(
        "SELECT substr(baslangic_utc,1,10), COUNT(*), SUM(yeni_kayit) FROM calisma GROUP BY 1")}
    gunluk: dict[str, Counter] = {}
    butunluk: Counter = Counter()
    for s in db.execute("SELECT * FROM sayfa_yakalama"):
        tr_yolu = KOK / s["klasor"] / "tr_erisim.json"
        tr = json.loads(tr_yolu.read_text(encoding="utf-8")) if tr_yolu.exists() else None
        g = s["baslangic_utc"][:10]
        gunluk.setdefault(g, Counter())[deneme_sonucu(dict(s), tr)] += 1
        butunluk[g] += s["butunluk_ok"]

    satirlar = []
    print("| Gün (UTC) | Toplayıcı çalışması | Yeni SGB kaydı | Yakalama denemesi | Canlı sayfa | Bütünlüğü doğrulanan |")
    print("|---|---|---|---|---|---|")
    for g in sorted(set(calisma) | set(gunluk)):
        n, y = calisma.get(g, (0, 0))
        c = gunluk.get(g, Counter())
        d = sum(c.values())
        satirlar.append({"gun": g, "toplayici_calisma": n, "yeni_sgb_kaydi": y or 0, "yakalama_denemesi": d,
                         "canli": c["canli"], "butunluk_ok": butunluk[g], "nedenler": dict(c)})
        print(f"| {g} | {n} | {y or 0} | {d} | {c['canli']} | {butunluk[g]}/{d} |")

    toplam = sum((Counter(s["nedenler"]) for s in satirlar), Counter())
    n = sum(toplam.values())
    print(f"\nYakalama denemelerinin sonucu ({n} deneme):")
    print("| Sonuç | Deneme | Oran |\n|---|---|---|")
    for kod, aciklama in NEDENLER.items():
        if toplam[kod]:
            print(f"| {aciklama} | {toplam[kod]} | %{100 * toplam[kod] / n:.1f} |")
    (sgb_toplam,) = db.execute("SELECT COUNT(*) FROM sgb_kayit").fetchone()
    print(f"\nToplam SGB kaydı: {sgb_toplam}")

    SONUC.parent.mkdir(parents=True, exist_ok=True)
    SONUC.write_text(json.dumps({"gunluk": satirlar, "toplam_deneme": n, "nedenler": dict(toplam),
                                 "neden_aciklamalari": NEDENLER, "sgb_kaydi": sgb_toplam},
                                ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Ayrıntı: {SONUC.relative_to(KOK)}")


if __name__ == "__main__":
    main()
