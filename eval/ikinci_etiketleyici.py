"""İkinci etiketleyici (K10): örneklem hazırlama ve Cohen's kappa.

Amaç: sınıf etiketlerimizin (oltalama / mesru / bahis / reklam) tek kişinin yargısına dayanmadığını göstermek.
Zenodo setinin (Özhan, 2026) bizden açıkça iyi olduğu tek ölçüt buydu: 500 mesajda insan etiketi, kappa 0,913.

1. `ornekle`: gerçek mesajlardan (sentetikler hariç; onların sınıfı yapım gereği bellidir) sınıflara orantılı
   %20 örneklem. Her yakın kopya kampanyasından en fazla bir mesaj alınır: aynı şablonun beş kopyası uyumu
   şişirirdi. Sıra karıştırılır, bizim etiketlerimiz dosyada YOKTUR (kör etiketleme).
2. Etiketleyici `docs/Etiketleme kılavuzu.md`'ye göre `sinif` sütununu doldurur.
3. `kappa`: doldurulmuş dosyayı mesajlar.jsonl'daki sınıflarla karşılaştırır; Cohen's kappa, karışıklık matrisi
   ve anlaşmazlık listesi -> eval/sonuclar/ikinci_etiketleyici.json.

Dosya Excel'in Türkçe ayarında doğrudan açılsın diye `;` ayraçlı ve UTF-8 BOM'lu CSV yazılır.

  uv run python -m eval.ikinci_etiketleyici ornekle
  uv run python -m eval.ikinci_etiketleyici kappa data/etiketleme/ikinci_etiketleyici.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from sklearn.metrics import cohen_kappa_score, confusion_matrix

from messages.ekle import MESAJLAR, SINIFLAR, kayitlari_oku

KOK = Path(__file__).resolve().parent.parent
KAMPANYA = KOK / "eval" / "sonuclar" / "kampanya_gruplari.json"
ORNEKLEM = KOK / "data" / "etiketleme" / "ikinci_etiketleyici.csv"
SONUC = KOK / "eval" / "sonuclar" / "ikinci_etiketleyici.json"
SUTUNLAR = ["sira", "mesaj_id", "metin", "sinif", "emin_degilim", "not"]
# Etiketleyicinin yazabileceği biçimler -> sınıf
ESANLAMLI = {"oltalama": "oltalama", "o": "oltalama", "mesru": "mesru", "meşru": "mesru", "m": "mesru",
             "bahis": "bahis", "b": "bahis", "reklam": "reklam", "r": "reklam"}


def sinif(k: dict) -> str:
    return k.get("sinif") or "oltalama"  # eski kayıtlarda boş = oltalama


def kampanya_eslesmesi(yol: Path = KAMPANYA) -> dict[str, str]:
    if not yol.exists():
        return {}
    return json.loads(yol.read_text(encoding="utf-8")).get("eslesme", {})


def ornekle(kayitlar: list[dict], kampanya: dict[str, str], oran: float = 0.2, tohum: int = 0) -> list[dict]:
    rnd = random.Random(tohum)
    gercek = [k for k in kayitlar if not k.get("sentetik")]
    hedef = round(len(gercek) * oran)
    # Kampanya başına bir temsilci (rastgele); kampanyası bilinmeyen kayıt kendi grubudur
    gruplar: dict[str, list[dict]] = defaultdict(list)
    for k in gercek:
        gruplar[kampanya.get(k["mesaj_id"], k["mesaj_id"])].append(k)
    temsilciler = [rnd.choice(sorted(g, key=lambda x: x["mesaj_id"])) for _, g in sorted(gruplar.items())]
    # Sınıflara orantılı kota (tam kümedeki oranlarla), sonra her sınıftan rastgele
    oranlar = Counter(sinif(k) for k in gercek)
    secilen: list[dict] = []
    for s in SINIFLAR:
        havuz = sorted((k for k in temsilciler if sinif(k) == s), key=lambda x: x["mesaj_id"])
        kota = min(len(havuz), round(hedef * oranlar[s] / len(gercek)))
        secilen += rnd.sample(havuz, kota)
    rnd.shuffle(secilen)
    return secilen


def yaz(secilen: list[dict], yol: Path = ORNEKLEM) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    with yol.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(SUTUNLAR)
        for i, k in enumerate(secilen, 1):
            w.writerow([i, k["mesaj_id"], k["metin"], "", "", ""])


def oku(yol: Path) -> list[dict]:
    with yol.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def kappa(doldurulmus: list[dict], kayitlar: list[dict]) -> dict:
    bizim = {k["mesaj_id"]: sinif(k) for k in kayitlar}
    ciftler, bos, gecersiz = [], [], []
    for satir in doldurulmus:
        etiket = ESANLAMLI.get((satir.get("sinif") or "").strip().lower())
        if not (satir.get("sinif") or "").strip():
            bos.append(satir["mesaj_id"])
        elif etiket is None:
            gecersiz.append({"mesaj_id": satir["mesaj_id"], "yazilan": satir["sinif"]})
        else:
            ciftler.append((satir["mesaj_id"], bizim[satir["mesaj_id"]], etiket,
                            bool((satir.get("emin_degilim") or "").strip()), satir.get("not") or ""))
    if not ciftler:
        raise ValueError("doldurulmuş sınıf etiketi yok")
    a = [c[1] for c in ciftler]
    b = [c[2] for c in ciftler]
    etiketler = [s for s in SINIFLAR if s in a or s in b]
    sonuc = {
        "aciklama": "Cohen's kappa: bizim sınıf etiketimiz (mesajlar.jsonl) ile ikinci etiketleyicinin kör etiketi.",
        "n": len(ciftler), "bos": bos, "gecersiz": gecersiz,
        "uyum_orani": round(sum(x == y for x, y in zip(a, b)) / len(a), 3),
        "kappa": round(cohen_kappa_score(a, b), 3),
        "etiketler": etiketler,
        "karisiklik_matrisi": {"satir_bizim_sutun_ikinci": confusion_matrix(a, b, labels=etiketler).tolist()},
        "ikili_oltalama_digerleri_kappa": round(cohen_kappa_score(
            [x == "oltalama" for x in a], [y == "oltalama" for y in b]), 3),
        "emin_olunmayan": sum(c[3] for c in ciftler),
        "anlasmazliklar": [{"mesaj_id": c[0], "bizim": c[1], "ikinci": c[2], "emin_degil": c[3], "not": c[4]}
                           for c in ciftler if c[1] != c[2]],
    }
    return sonuc


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    alt = p.add_subparsers(dest="komut", required=True)
    o = alt.add_parser("ornekle")
    o.add_argument("--oran", type=float, default=0.2)
    o.add_argument("--tohum", type=int, default=0)
    o.add_argument("--cikti", type=Path, default=ORNEKLEM)
    k = alt.add_parser("kappa")
    k.add_argument("dosya", type=Path)
    a = p.parse_args()
    kayitlar = kayitlari_oku(MESAJLAR)
    if a.komut == "ornekle":
        if a.cikti.exists():
            raise SystemExit(f"{a.cikti} zaten var; etiketleme başladıysa üzerine yazılmaz. Silip yeniden çalıştır.")
        secilen = ornekle(kayitlar, kampanya_eslesmesi(), a.oran, a.tohum)
        yaz(secilen, a.cikti)
        print(f"{len(secilen)} mesaj -> {a.cikti}  sınıflar: {dict(Counter(sinif(k) for k in secilen))}")
    else:
        sonuc = kappa(oku(a.dosya), kayitlar)
        SONUC.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({x: sonuc[x] for x in ("n", "uyum_orani", "kappa", "ikili_oltalama_digerleri_kappa")},
                         ensure_ascii=False))


if __name__ == "__main__":
    main()
