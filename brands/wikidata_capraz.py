"""Resmî alan adlarının bağımsız ikinci kaynakla çapraz kontrolü: Wikidata "resmî web sitesi" (P856).

Her alan adı için, resmî sitesi tam olarak bu alan adı (http/https, www'li/www'siz) olan Wikidata öğeleri
aranır. Eşleşen öğenin etiketi kurumla uyuşuyorsa bu, alan adının o kuruma ait olduğuna dair betiğimizden
bağımsız bir kanıttır. Eşleşme olmaması alan adının yanlış olduğu anlamına GELMEZ: Wikidata'da kayıtlı olmayan
ikincil alanlar ya da farklı biçimde yazılmış siteler olabilir. Son karar yine insanındır.
Sonuç: brands/dogrulama/wikidata_<tarih>.json
Kullanım: uv run python -m brands.wikidata_capraz
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

import truststore
import yaml

truststore.inject_into_ssl()

KLASOR = Path(__file__).resolve().parent
UA = "adli-bilisim-ders-projesi/0.1 (akademik, ticari olmayan)"  # Wikimedia kuralı: tanımlı kullanıcı aracısı


def sorgula(alan: str) -> list[dict]:
    siteler = " ".join(f"<{s}://{w}{alan}{t}>" for s in ("https", "http") for w in ("www.", "") for t in ("/", ""))
    sorgu = (f"SELECT ?item ?itemLabel WHERE {{ VALUES ?site {{ {siteler} }} ?item wdt:P856 ?site . "
             f"SERVICE wikibase:label {{ bd:serviceParam wikibase:language \"tr,en\". }} }}")
    istek = urllib.request.Request(
        "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": sorgu, "format": "json"}),
        headers={"User-Agent": UA})
    with urllib.request.urlopen(istek, timeout=30) as y:
        veri = json.load(y)
    return [{"qid": b["item"]["value"].rsplit("/", 1)[1], "etiket": b["itemLabel"]["value"]}
            for b in veri["results"]["bindings"]]


def main() -> None:
    markalar = yaml.safe_load((KLASOR / "markalar.yaml").read_text(encoding="utf-8"))["markalar"]
    zaman = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    yol = KLASOR / "dogrulama" / f"wikidata_{zaman[:10]}.json"
    # Ağ kesilirse önceki sağlam sonuç silinmesin: hata alan alan adı için aynı günün önceki sonucu korunur
    onceki = json.loads(yol.read_text(encoding="utf-8"))["alanlar"] if yol.exists() else {}
    sonuc = {"kontrol_utc": zaman, "kaynak": "Wikidata SPARQL, P856 (resmî web sitesi)", "alanlar": {}}
    eslesen = 0
    for m in markalar:
        for alan in m["resmi_alan_adlari"]:
            oge, hata = [], None
            for deneme in range(2):
                try:
                    oge, hata = sorgula(alan), None
                    break
                except Exception as e:  # noqa: BLE001 - ağ hatası kayda geçer
                    hata = f"{type(e).__name__}: {e}"[:200]
                    time.sleep(5)
            if hata and onceki.get(alan) and not onceki[alan].get("hata"):
                oge, hata = onceki[alan]["ogeler"], None
                print(f"  {alan}: sorgu başarısız, önceki sonuç korundu")
            sonuc["alanlar"][alan] = {"marka": m["id"], "ogeler": oge, "hata": hata}
            eslesen += bool(oge)
            print(f"{m['id']:<12} {alan:<30} {', '.join(f'{o['etiket']} ({o['qid']})' for o in oge) or hata or '-'}")
            time.sleep(1)
    yol.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{eslesen}/{len(sonuc['alanlar'])} alan adı Wikidata'da bir öğenin resmî sitesi -> {yol.relative_to(KLASOR.parent)}")


if __name__ == "__main__":
    main()
