"""Açık kaynaklardan (Şikayetvar, Ekşi Sözlük, haber) toplanan SMS alıntılarını mesaj kayıtlarına aktarır.

Girdi: messages/raw/aday_metinler.jsonl (GitHub'a gitmez). Her satır:
  {"url": ..., "kaynak_turu": "sikayetvar|forum|haber", "platform": "sikayetvar|eksi|<site>",
   "tarih": "YYYY-MM-DD" | "YYYY-MM" | null, "sms": "<alıntılanan SMS>", "alinti": "tam|kismi",
   "link_var": true|false, "not": "...", "alan_adlari": ["..."], "sinif": "mesru"}   # sinif isteğe bağlı   # alan_adlari isteğe bağlı: şikâyette adı
                                                                    # geçen ama SMS alıntısında olmayan alan adları

Metinler arama motoru dizininden okundu; kaynak sitelere otomatik istek gönderilmedi. Yalnızca şikâyetçinin
tırnak içinde aktardığı SMS alınır; kişinin kendi anlatımı alınmaz. "kismi": alıntı kesik ya da site tarafından
kısmen yıldızlanmış. Kullanıcı adı tutulmaz; kaynak adresi delil zinciri için saklanır.

Geri arama mesajları ("yontem": "geri_arama", karar 20.12.2026): bağlantı içermeyen, alıcıyı bir numarayı
aramaya çağıran dolandırıcılık SMS'leri ("uzlaştırma dosyanızın … son günüdür, arayın"). Sınıfları oltalamadır;
kayda "saldiri_yolu": "geri_arama" yazılır. Saldırının sayfa ayağı SMS'te değil telefonda verildiği için üçlü
değil iki aşamalı kayıttır: şikâyetçi aramada verilen alan adını yazmışsa "aramada_alan_adlari" ile eklenir ve
`aramada_verilen_alan_adlari` alanına girer (SGB kanıtı bunlar için de aranır). Mesajdaki sabit hat ve cep
numaraları takma ada çevrilir (ekle.py).

Meşru mesajlar: Şikâyetçinin aktardığı kurumun kendi SMS'i ("sinif": "mesru"). Amaç, meşru sınıfın da oltalama
ile aynı kaynak türünden gelmesi (K9 kaynak kestirmesi). Meşru mesajda tutar da maskelenir (ekle.py).

Dönem: 2024 ve sonrası "ana", öncesi "eski" (meşru sınıf 2024–2026 olduğu için eski mesajlar asıl testte ayrı
raporlanır). Tarihi bilinmeyen "bilinmiyor". "tarih" yalnızca yıl da olabilir ("2026").
Not: ekle.py tarihsiz kayıtta toplama_ayi'na bugünün ayını yazar; bu yüzden zaman analizinde toplama_ayi değil
"donem" ve "gorulme_tarihi" alanları kullanılmalıdır.
SGB kanıtı: Mesajdaki ya da şikâyette adı geçen alan adı yerel SGB veritabanında (data/sgb.sqlite; önce
`collector.sgb_ara` ile aranır) varsa kimliği, kategorisi ve listelenme tarihi `sgb_kanit` alanına yazılır.
Bu, mesajın oltalama olduğuna dair kaynaktan bağımsız bir kanıttır. Kısaltıcılar (is.gd, tinyurl…) eşleştirilmez.
Kurum kanıtı: Alan adı bir kurumun resmî duyurusunda sahte diye anılmışsa (messages/kurum_teyitleri.json) duyuru
`kurum_kanit` alanına yazılır. İkinci bağımsız kanıt; dosyaya yalnızca kurumun kendi sitesinde okunan duyurular girer.

Yeniden çalıştırma: Aynı metin zaten kayıtlıysa yeni kayıt açılmaz; aday dosyasında düzeltilen alanlar (tarih,
not, alan adları) mevcut kayda işlenir, mesaj kimliği korunur.
Kullanım: uv run python -m messages.metin_aktar
"""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from messages.ekle import KOK, MESAJLAR, ekle, kayit_olustur, kayitlari_oku

ADAYLAR = KOK / "messages" / "raw" / "aday_metinler.jsonl"
ANA_DONEM_BASI = 2024
SGB_DB = KOK / "data" / "sgb.sqlite"
KURUM_TEYITLERI = KOK / "messages" / "kurum_teyitleri.json"
KISALTICILAR = frozenset({"is.gd", "tinyurl.com", "lc.cx", "bit.ly", "t.ly", "cutt.ly", "shorturl.at", "rb.gy",
                          "t.co", "goo.gl", "ow.ly", "s.id"})
GUNCELLENEN_ALANLAR = ("alinti", "kaynak_url", "platform", "gorulme_tarihi", "donem", "link_var", "kaynak_notu",
                       "sikayette_gecen_alan_adlari", "sgb_kanit", "kurum_kanit", "saldiri_yolu",
                       "aramada_verilen_alan_adlari")
SALDIRI_YOLLARI = ("geri_arama",)


def donem(tarih: str | None) -> str:
    if not tarih or not tarih[:4].isdigit():
        return "bilinmiyor"
    return "ana" if int(tarih[:4]) >= ANA_DONEM_BASI else "eski"


def _host(adres: str) -> str:
    adres = adres.strip().lower()
    if "://" not in adres:
        adres = "http://" + adres
    return (urlsplit(adres).hostname or "").removeprefix("www.")


def sgb_kanit(alanlar: list[str], db_yolu: Path = SGB_DB) -> list[dict]:
    """Alan adlarını SGB kayıtlarıyla eşleştirir (aynı ad ya da biri diğerinin alt alan adı)."""
    hostlar = {h for h in map(_host, alanlar) if h and "." in h and h not in KISALTICILAR}
    if not hostlar or not db_yolu.exists():
        return []
    con = sqlite3.connect(db_yolu)
    bulunan: dict[int, dict] = {}
    for h in sorted(hostlar):
        parcalar = h.split(".")
        ustler = [".".join(parcalar[i:]) for i in range(len(parcalar) - 1)]   # h ve üst alan adları
        sorgu = ("SELECT id, url, desc, date FROM sgb_kayit WHERE type IN ('domain','url') AND ("
                 + " OR ".join(["lower(url) = ?"] * len(ustler)) + " OR lower(url) LIKE ?)")
        for sid, url, desc, tarih in con.execute(sorgu, (*ustler, f"%.{h}")):
            if _host(url) in ustler or _host(url).endswith("." + h):
                bulunan[sid] = {"sgb_id": sid, "url": url, "desc": desc, "tarih": (tarih or "")[:10],
                                "eslesen_alan": h}
    con.close()
    return sorted(bulunan.values(), key=lambda k: k["sgb_id"])


def _ilgili(h: str, alan: str) -> bool:
    """Aynı ad ya da biri diğerinin alt alan adı ("ngpmit.cc" ~ "kgm.ngpmit.cc")."""
    return alan == h or alan.endswith("." + h) or h.endswith("." + alan)


def kurum_kanit(alanlar: list[str], yol: Path = KURUM_TEYITLERI) -> list[dict]:
    """Alan adlarını resmî kurum duyurularında sahte diye adı geçen alan adlarıyla eşleştirir."""
    if not yol.exists():
        return []
    teyitler = json.loads(yol.read_text(encoding="utf-8"))
    hostlar = {h for h in map(_host, alanlar) if h and "." in h and h not in KISALTICILAR}
    return [t | {"eslesen_alan": h} for t in teyitler for h in sorted(hostlar) if _ilgili(h, _host(t["alan"]))]


def yerinde_guncelle(guncel: dict[str, dict], yol: Path = MESAJLAR) -> int:
    """metin_ozeti -> kayıt. Var olan kayıtların aktarıcıya ait alanlarını günceller; değişen kayıt sayısını döner."""
    kayitlar = kayitlari_oku(yol)
    degisen = 0
    for k in kayitlar:
        yeni = guncel.get(k["metin_ozeti"])
        if not yeni or k.get("toplama_yontemi") != "arama_motoru_dizini":
            continue
        once = json.dumps(k, sort_keys=True, ensure_ascii=False)
        for alan in GUNCELLENEN_ALANLAR:
            if alan in yeni or alan in k:  # yeni alanlar (saldiri_yolu) eski kayıtlara boş değerle eklenmez
                k[alan] = yeni.get(alan)
        k["toplama_ayi"] = yeni["toplama_ayi"]
        if json.dumps(k, sort_keys=True, ensure_ascii=False) != once:
            degisen += 1
    if degisen:
        yol.write_text("".join(json.dumps(k, ensure_ascii=False) + "\n" for k in kayitlar), encoding="utf-8")
    return degisen


def main(yol: Path = ADAYLAR, db_yolu: Path = SGB_DB, mesajlar: Path = MESAJLAR,
         teyit_yolu: Path = KURUM_TEYITLERI) -> None:
    satirlar = [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]
    sayac: Counter = Counter()
    zaten_var: dict[str, dict] = {}
    for a in satirlar:
        ek = {"alinti": a["alinti"], "kaynak_url": a["url"], "platform": a.get("platform"),
              "gorulme_tarihi": a.get("tarih"), "donem": donem(a.get("tarih")), "link_var": a.get("link_var"),
              "toplama_yontemi": "arama_motoru_dizini", "kaynak_notu": a.get("not"),
              "sikayette_gecen_alan_adlari": a.get("alan_adlari") or []}
        yontem = a.get("yontem")
        if yontem is not None:
            if yontem not in SALDIRI_YOLLARI or a.get("sinif", "oltalama") != "oltalama":
                raise ValueError(f"yontem {SALDIRI_YOLLARI} içinden olmalı ve yalnızca oltalama mesajında kullanılır")
            ek["saldiri_yolu"] = yontem
            ek["aramada_verilen_alan_adlari"] = a.get("aramada_alan_adlari") or []
        ek_alanlar = list(a.get("alan_adlari") or []) + list(a.get("aramada_alan_adlari") or [])
        tarih = a.get("tarih") or ""
        ay = tarih[:7] if len(tarih) >= 7 else None
        kayit = kayit_olustur(a["sms"], a["kaynak_turu"], "sms", ay, ek=ek, sinif=a.get("sinif", "oltalama"))
        kayit["sgb_kanit"] = sgb_kanit([u for u in kayit["urller"] if u.lower() != "<url>"] + ek_alanlar, db_yolu)
        if kayit["sgb_kanit"]:
            sayac[("sgb_kanitli",)] += 1
        kayit["kurum_kanit"] = kurum_kanit([u for u in kayit["urller"] if u.lower() != "<url>"] + ek_alanlar,
                                           teyit_yolu)
        if kayit["kurum_kanit"]:
            sayac[("kurum_kanitli",)] += 1
        _, yeni = ekle(kayit, mesajlar)
        if not yeni:
            zaten_var[kayit["metin_ozeti"]] = kayit
        sayac[(a["kaynak_turu"], ek["donem"], "yeni" if yeni else "zaten_var")] += 1
    degisen = yerinde_guncelle(zaten_var, mesajlar) if zaten_var else 0
    print(f"{len(satirlar)} aday, {degisen} mevcut kayıt güncellendi")
    for k, n in sorted(sayac.items()):
        print("  ", *k, n)


if __name__ == "__main__":
    main()
