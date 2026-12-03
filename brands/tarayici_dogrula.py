"""Otomatik ön kontrolden (brands/dogrula.py) geçemeyen resmî alan adlarını gerçek tarayıcıyla yeniden açar.

Ön kontrol düz HTTP isteği yapıyor; bot koruması (Cloudflare vb.) ya da JavaScript'le oluşan sayfalar yüzünden bazı
alan adlarında başlık okunamıyor. Bu betik aynı alan adlarını Docker'daki tarayıcıyla açar (`brands/tarayici.py`)
ve insan onayı için üçüncü bir kanıt kaydeder:
  - HTTP durumu, son adres, sayfa başlığı ve başlıkta kurum adı geçiyor mu,
  - son adres aynı kurumun alan adında mı kaldı,
  - TLS sertifikasının konusu ve vereni,
  - ekran görüntüsü (data/resmi_sayfa/dogrulama/<alan>/shot.png, git dışı) ve SHA-256 özetleri.
Bu da bir ön kontroldür; "resmî" kararını insan verir (brands/onay_listesi.md).

Çıktı: brands/dogrulama/tarayici_<tarih>.json
Kullanım: uv run python -m brands.tarayici_dogrula [--hepsi]
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from analyzers.url import PSL
from brands import tarayici
from brands.dogrula import katla

KLASOR = Path(__file__).resolve().parent
EKRAN = KLASOR.parent / "data" / "resmi_sayfa" / "dogrulama"


def kayitli_alan(host: str) -> str:
    """Kayıtlı alan adı (ör. www.hgs.ptt.gov.tr -> ptt.gov.tr)."""
    return PSL(host).top_domain_under_public_suffix


def degerlendir(sonuc: dict, marka: dict) -> dict:
    """Tarayıcı sonucuna kanıt alanlarını ekler: başlıkta kurum adı ve son adresin kurumda kalıp kalmadığı."""
    sozcukler = [katla(s) for s in marka["anahtar_sozcukler"]] + [katla(marka["ad"])]
    sonuc["baslikta_marka_var"] = any(k in katla(sonuc.get("baslik") or "") for k in sozcukler)
    son_host = urlsplit(sonuc.get("son_url") or "").hostname or ""
    kurum = {kayitli_alan(a) for a in marka["resmi_alan_adlari"]}
    sonuc["son_adres_kurumda"] = bool(son_host) and kayitli_alan(son_host) in kurum
    return sonuc


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--hepsi", action="store_true", help="yalnızca ön kontrolden geçemeyenleri değil, hepsini aç")
    a = p.parse_args()
    markalar = {m["id"]: m for m in yaml.safe_load((KLASOR / "markalar.yaml").read_text(encoding="utf-8"))["markalar"]}
    on = json.loads(sorted((KLASOR / "dogrulama").glob("20*.json"))[-1].read_text(encoding="utf-8"))
    hedefler = [(s["marka"], s["alan_adi"]) for s in on["sonuclar"]
                if a.hepsi or not (s.get("baslikta_marka_var") and not s.get("hata"))]
    zaman = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    rapor = {"kontrol_utc": zaman, "imaj": tarayici.IMAJ, "ekran_klasoru": str(EKRAN.relative_to(KLASOR.parent)),
             "sonuclar": {}}
    for marka_id, alan in hedefler:
        url = f"https://{alan}/" if PSL(alan).subdomain else f"https://www.{alan}/"
        s = degerlendir(tarayici.ac(url, EKRAN / alan), markalar[marka_id])
        s["marka"] = marka_id
        rapor["sonuclar"][alan] = s
        isaret = "OK " if s["baslikta_marka_var"] and s["son_adres_kurumda"] and not s.get("hata") else "?? "
        print(f"{isaret}{marka_id:<12} {alan:<26} {s.get('hata') or s.get('http_durum')} "
              f"{(s.get('baslik') or '')[:50]!r} -> {urlsplit(s.get('son_url') or '').hostname}")
    cikti = KLASOR / "dogrulama" / f"tarayici_{zaman[:10]}.json"
    cikti.write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = sum(1 for s in rapor["sonuclar"].values() if s["baslikta_marka_var"] and s["son_adres_kurumda"])
    print(f"\n{ok}/{len(hedefler)} alan adında başlıkta kurum adı var ve adres kurumda kaldı")
    print(f"Rapor: {cikti.relative_to(KLASOR.parent)}  Ekran görüntüleri: {rapor['ekran_klasoru']}/<alan>/shot.png")


if __name__ == "__main__":
    main()
