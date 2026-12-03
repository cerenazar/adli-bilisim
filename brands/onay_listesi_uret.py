"""brands/onay_listesi.md dosyasını en son otomatik kontrol raporundan üretir.

Her resmî alan adı için otomatik ön kontrolün (brands/dogrula.py) sonucunu ve insan onay kutusunu listeler.
Daha önce işaretlenmiş kutular (`[x]`) ve notlar korunur.
Kullanım: uv run python -m brands.onay_listesi_uret
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

KLASOR = Path(__file__).resolve().parent
LISTE = KLASOR / "onay_listesi.md"


def onceki_isaretler() -> dict[str, tuple[bool, str]]:
    """alan adı -> (onaylı mı, not)"""
    if not LISTE.exists():
        return {}
    sonuc = {}
    for satir in LISTE.read_text(encoding="utf-8").splitlines():
        h = [x.strip() for x in satir.strip().strip("|").split("|")]
        if len(h) >= 5 and h[0] in ("[ ]", "[x]", "[X]"):
            sonuc[h[2]] = (h[0].lower() == "[x]", h[-1])
    return sonuc


def main() -> None:
    rapor_yolu = sorted((KLASOR / "dogrulama").glob("20*.json"))[-1]  # wikidata_*.json hariç
    rapor = json.loads(rapor_yolu.read_text(encoding="utf-8"))
    eski = onceki_isaretler()
    wd_yollar = sorted((KLASOR / "dogrulama").glob("wikidata_*.json"))
    wd = json.loads(wd_yollar[-1].read_text(encoding="utf-8")) if wd_yollar else {"alanlar": {}}
    tr_yollar = sorted((KLASOR / "dogrulama").glob("tarayici_*.json"))
    tr = json.loads(tr_yollar[-1].read_text(encoding="utf-8")) if tr_yollar else {"sonuclar": {}}
    gecemeyen, gecen = [], []
    for s in rapor["sonuclar"]:
        ok = s.get("baslikta_marka_var") and not s.get("hata")
        sonuc = s.get("hata") or f"{s.get('http_durum')}, başlık: {(s.get('baslik') or '(boş)')[:40]}"
        son_host = urlsplit(s.get("son_url") or "").hostname or ""
        if son_host and son_host.removeprefix("www.") != s["alan_adi"].removeprefix("www."):
            sonuc += f", yönlendirme: {son_host}"
        if (t := tr["sonuclar"].get(s["alan_adi"])) and not ok:
            sonuc += " · **tarayıcı:** " + (t.get("hata") or f"{t.get('http_durum')}, başlık: {(t.get('baslik') or '(boş)')[:40]}"
                                          + ("" if t.get("son_adres_kurumda") else ", son adres kurum dışında")
                                          + (f", sertifika: {t['sertifika']['konu']}" if t.get("sertifika") else ""))
            sonuc += " ✓" if t.get("baslikta_marka_var") and t.get("son_adres_kurumda") and not t.get("hata") else ""
        onay, not_ = eski.get(s["alan_adi"], (False, ""))
        ogeler = (wd["alanlar"].get(s["alan_adi"]) or {}).get("ogeler") or []
        wd_metin = "; ".join(f"{o['etiket']} ({o['qid']})" for o in ogeler[:3]) or "-"
        satir = (f"| {'[x]' if onay else '[ ]'} | {s['marka']} | {s['alan_adi']} | {re.sub(r'[|]', '/', sonuc)} | "
                 f"{wd_metin} | {not_} |")
        (gecen if ok else gecemeyen).append(satir)
    bas = "| Onay | Marka | Alan adı | Otomatik sonuç | Wikidata resmî sitesi (P856) | Not |\n|---|---|---|---|---|---|\n"
    toplam = len(gecen) + len(gecemeyen)
    onayli = sum(1 for v in eski.values() if v[0])
    LISTE.write_text(
        "# Resmî alan adları: insan onayı listesi\n\n"
        f"Otomatik ön kontrol: `{rapor_yolu.relative_to(KLASOR.parent)}` ({rapor['kontrol_utc']}), "
        f"{toplam} alan adı. Bu dosya `uv run python -m brands.onay_listesi_uret` ile üretilir; işaretler ve notlar "
        f"yeniden üretimde korunur. Şu an onaylı: {onayli}/{toplam}.\n\n"
        "Ön kontrol: DNS, HTTPS, yönlendirme ve sayfa başlığında marka adı (`brands/dogrula.py`). **Son kararı insan "
        "verir**: alan adını adres çubuğuna elle yaz (arama sonucundan tıklama), sayfanın kurumun sitesi olduğunu ve "
        "sertifikanın kuruma ait olduğunu kontrol et, mümkünse kurumun Vikipedi sayfasındaki resmî site bağlantısıyla "
        "karşılaştır; `[ ]` → `[x]`. Şüphe varsa Not sütununa yaz.\n\n"
        f"**Wikidata sütunu** bağımsız ikinci kaynaktır (`brands/wikidata_capraz.py`, "
        f"{wd.get('kontrol_utc', 'yok')}): resmî sitesi (P856) tam olarak bu alan adı olan Wikidata öğeleri. Doğru "
        "kurum görünüyorsa alan adı iki bağımsız kaynakla desteklenir. `-` alan adının yanlış olduğunu göstermez "
        "(ikincil alanlar genelde Wikidata'da yoktur); bunlara tarayıcıda daha dikkatli bak.\n\n"
        + (f"**Tarayıcı** sonucu üçüncü kanıttır (`brands/tarayici_dogrula.py`, {tr['kontrol_utc']}): ön kontrolden "
           "geçemeyen alan adları gerçek tarayıcıyla açıldı. ✓: başlıkta kurum adı var ve son adres kurumun alan "
           f"adında kaldı. Ekran görüntüleri: `{tr['ekran_klasoru']}/<alan adı>/shot.png`.\n\n" if tr_yollar else "")
        +
        f"## 1. Otomatik kontrolden geçemeyenler ({len(gecemeyen)})\n"
        "Bot koruması, boş başlık ya da başlıkta marka adının farklı yazılması; alan adının yanlış olduğu anlamına "
        "gelmez, ama mutlaka elle bakılmalı.\n\n" + bas + "\n".join(gecemeyen) + "\n\n"
        f"## 2. Otomatik kontrolden geçenler ({len(gecen)})\n"
        "Başlıkta marka adı görüldü. Hızlı bir göz kontrolü yeter; kısa adlı markalara özellikle bak (01.12.2026'da "
        "başlığında \"OK\" geçen bir ekmek firmasının sitesi yanlışlıkla eşleşmişti).\n\n" + bas + "\n".join(gecen) + "\n",
        encoding="utf-8")
    print(f"{LISTE.relative_to(KLASOR.parent)}: {toplam} alan adı, {len(gecemeyen)} elle bakılacak, onaylı {onayli}")


if __name__ == "__main__":
    main()
