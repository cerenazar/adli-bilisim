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
        if len(h) == 5 and h[0] in ("[ ]", "[x]", "[X]"):
            sonuc[h[2]] = (h[0].lower() == "[x]", h[4])
    return sonuc


def main() -> None:
    rapor_yolu = sorted((KLASOR / "dogrulama").glob("*.json"))[-1]
    rapor = json.loads(rapor_yolu.read_text(encoding="utf-8"))
    eski = onceki_isaretler()
    gecemeyen, gecen = [], []
    for s in rapor["sonuclar"]:
        ok = s.get("baslikta_marka_var") and not s.get("hata")
        sonuc = s.get("hata") or f"{s.get('http_durum')}, başlık: {(s.get('baslik') or '(boş)')[:40]}"
        son_host = urlsplit(s.get("son_url") or "").hostname or ""
        if son_host and son_host.removeprefix("www.") != s["alan_adi"].removeprefix("www."):
            sonuc += f", yönlendirme: {son_host}"
        onay, not_ = eski.get(s["alan_adi"], (False, ""))
        satir = f"| {'[x]' if onay else '[ ]'} | {s['marka']} | {s['alan_adi']} | {re.sub(r'[|]', '/', sonuc)} | {not_} |"
        (gecen if ok else gecemeyen).append(satir)
    bas = "| Onay | Marka | Alan adı | Otomatik sonuç | Not |\n|---|---|---|---|---|\n"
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
