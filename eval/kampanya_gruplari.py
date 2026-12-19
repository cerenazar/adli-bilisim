"""Neredeyse aynı mesajları kampanya gruplarına ayırır (değerlendirmede sızıntıyı önlemek için).

Neden: Aynı oltalama şablonu (örneğin "PTT: adres bilgileriniz eksik…") farklı kişilere küçük
değişikliklerle gider. Bu kopyalardan biri eğitimde, öteki testte olursa model ezber yapar ve başarım
şişer. Bu betik her mesaja bir `kampanya_id` verir; çapraz doğrulamada GroupKFold bu kimlikle yapılır.

Yöntem:
1. Metin normalleştirilir: küçük harf, bağlantılar <URL>, rakam dizileri 0, maske etiketleri tek biçim.
2. Karakter 4-gram TF-IDF vektörleri, kosinüs benzerliği.
3. Benzerliği eşiğin (varsayılan 0,80) üstündeki çiftler birleştirilir (bağlı bileşenler).
Sentetik kayıtlar dışarıda kalır.

Kullanım: uv run python -m eval.kampanya_gruplari [--esik 0.8]
Çıktı: eval/sonuclar/kampanya_gruplari.json (özet + mesaj_id → kampanya_id eşlemesi)
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

KOK = Path(__file__).resolve().parents[1]
MESAJLAR = KOK / "data" / "messages" / "mesajlar.jsonl"
CIKTI = KOK / "eval" / "sonuclar" / "kampanya_gruplari.json"

URL = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|net|org|xyz|top|cc|help|info|online|site|lol|me|tr|io|co|app|link|click|shop)\S*", re.I)


def normallestir(metin: str) -> str:
    m = metin.lower()
    m = URL.sub(" <url> ", m)
    m = re.sub(r"<[a-z_]+(?::[^>]*)?>", " <maske> ", m)
    m = re.sub(r"\d+", "0", m)
    return re.sub(r"\s+", " ", m).strip()


def kayitlar(yol: Path = MESAJLAR) -> list[dict]:
    out = []
    for s in yol.read_text(encoding="utf-8").splitlines():
        if not s.strip():
            continue
        k = json.loads(s)
        if k.get("kaynak_turu") == "sentetik" or k.get("sentetik"):
            continue
        out.append(k)
    return out


def grupla(metinler: list[str], esik: float = 0.8) -> list[int]:
    """Her metin için grup numarası döndürür (bağlı bileşenler, birleştir-bul)."""
    if not metinler:
        return []
    X = TfidfVectorizer(analyzer="char_wb", ngram_range=(4, 4), sublinear_tf=True).fit_transform(
        [normallestir(m) for m in metinler])
    S = cosine_similarity(X, dense_output=False).tocoo()
    ebeveyn = list(range(len(metinler)))

    def bul(i: int) -> int:
        while ebeveyn[i] != i:
            ebeveyn[i] = ebeveyn[ebeveyn[i]]
            i = ebeveyn[i]
        return i

    for i, j, v in zip(S.row, S.col, S.data):
        if i < j and v >= esik:
            ebeveyn[bul(i)] = bul(j)
    kok_no: dict[int, int] = {}
    return [kok_no.setdefault(bul(i), len(kok_no)) for i in range(len(metinler))]


def main(esik: float = 0.8, yol: Path = MESAJLAR, cikti: Path = CIKTI) -> dict:
    ks = kayitlar(yol)
    gruplar = grupla([k["metin"] for k in ks], esik)
    boy = Counter(gruplar)
    uyeler: dict[int, list[dict]] = {}
    for k, g in zip(ks, gruplar):
        uyeler.setdefault(g, []).append(k)
    cok = {g: u for g, u in uyeler.items() if len(u) > 1}
    sinif_karisik = [g for g, u in cok.items() if len({x.get("sinif", "oltalama") for x in u}) > 1]
    kaynak_asan = [g for g, u in cok.items() if len({x.get("kaynak_turu") for x in u}) > 1]
    ozet = {
        "esik": esik, "mesaj": len(ks), "grup": len(boy),
        "tekil_mesaj": sum(1 for v in boy.values() if v == 1),
        "cok_uyeli_grup": len(cok), "cok_uyeli_gruptaki_mesaj": sum(len(u) for u in cok.values()),
        "sinif_bazinda_cok_uyeli_mesaj": dict(Counter(x.get("sinif", "oltalama") for u in cok.values() for x in u)),
        "sinifi_karisik_grup": len(sinif_karisik), "kaynak_asan_grup": len(kaynak_asan),
        "en_buyuk_gruplar": [
            {"kampanya_id": f"K{g:04d}", "boy": len(u), "sinif": sorted({x.get("sinif", "oltalama") for x in u}),
             "kaynak": sorted({x.get("kaynak_turu") for x in u}), "ornek_mesaj": u[0]["mesaj_id"]}
            for g, u in sorted(cok.items(), key=lambda t: -len(t[1]))[:15]],
        # Mesaj metni yazılmaz: bu dosya git'e girer, metin ham veridir (kimlik yeterli, metin data/ altında)
        "sinifi_karisik_ornekler": [[(x["mesaj_id"], x.get("sinif", "oltalama")) for x in uyeler[g]]
                                    for g in sinif_karisik[:10]],
        "eslesme": {k["mesaj_id"]: f"K{g:04d}" for k, g in zip(ks, gruplar)},
    }
    cikti.parent.mkdir(parents=True, exist_ok=True)
    cikti.write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
    return ozet


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--esik", type=float, default=0.8)
    o = main(ap.parse_args().esik)
    print(json.dumps({k: v for k, v in o.items() if k != "eslesme"}, ensure_ascii=False, indent=1))
