"""Etiketlerin insan onayı (H2): yerel bir sayfada sayfa ve mesaj etiketlerini onayla / düzelt.

Üçlü üçlü değil, PARÇA parça onaylanır; bir sayfa birden çok üçlüde kullanılır:
  1. Sayfa: taklit edilen marka + sayfanın istediği veriler (ekran görüntüsüne bakılarak)
     -> data/etiketler/sayfa_onayli.jsonl (dataset/olustur.py bunu taslağın ve sayfa modülünün önüne koyar)
  2. Mesaj: sınıf + iddia edilen marka + tema (metne bakılarak)
     -> data/etiketler/mesaj_onayli.jsonl
Mesajı ve (varsa) sayfası onaylanan üçlü, `uv run python -m dataset.olustur` sonrasında `insan_onayi: true` olur.
Çelişki etiketleri onaylı parçalardan hesaplandığı için ayrıca onaylanmaz.

Karar dosyalarına yalnızca EKLENİR; aynı parça için son karar geçerlidir (geri dönüp düzeltmek güvenli).
Her kararda o anki otomatik öneri de saklanır: "önerilerin yüzde kaçı insan tarafından düzeltildi" ölçülebilsin.

Güvenlik: oltalama sayfası AÇILMAZ, html.txt gösterilmez; yalnızca izole ortamda alınmış ekran görüntüsü
(shot.png) sunulur. Sunucu yalnızca 127.0.0.1'de dinler ve Host başlığını denetler. Bağlantılar düz metin.

  uv run python -m dataset.onay            # tarayıcıda http://127.0.0.1:8765 açılır; Ctrl+C ile kapat
  uv run python -m dataset.onay --ozet     # kaç parça onaylandı, kaçı düzeltildi
"""
from __future__ import annotations

import argparse
import json
import os
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from analyzers.metin import TEMA_SOZLUGU
from analyzers.sayfa import VERI_DESENLERI, markalar
from messages.ekle import MESAJLAR, SINIFLAR, kayitlari_oku

KOK = Path(__file__).resolve().parent.parent
UCLU_DOSYALARI = [KOK / "data" / "dataset" / f for f in ("ucluler.jsonl", "tema_ucluler.jsonl", "mesru_ucluler.jsonl")]
TASLAK = KOK / "data" / "etiketler" / "sayfa_taslak.jsonl"
SAYFA_KARAR = KOK / "data" / "etiketler" / "sayfa_onayli.jsonl"
MESAJ_KARAR = KOK / "data" / "etiketler" / "mesaj_onayli.jsonl"
# Yapay zekâ ön incelemesi (insan kararı DEĞİL): öneriye katılım / itiraz ve gerekçe; ekranda ipucu olarak durur
AJAN_INCELEME = KOK / "data" / "etiketler" / "mesaj_ajan_inceleme.jsonl"

TEMALAR = sorted(TEMA_SOZLUGU) + ["diger", "diger_dolandiricilik"]
VERILER = list(VERI_DESENLERI)


def _oku(yol: Path) -> list[dict]:
    if not yol.exists():
        return []
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]


def _son(kayitlar: list[dict], anahtar: str) -> dict[str, dict]:
    return {k[anahtar]: k for k in kayitlar}


def marka_secenekleri() -> list[dict]:
    return [{"id": "yok", "ad": "— Hiçbir markayı taklit etmiyor / marka yok —"}] + sorted(
        ({"id": m["id"], "ad": m["ad"]} for m in markalar()), key=lambda m: m["ad"].casefold())


def baglam(r: dict) -> dict:
    """Mesajın nereden geldiği: onaylayan kişi metni bağlamıyla değerlendirebilsin. Oltalama bağlantısı burada YOK;
    kaynak_url Şikâyetvar / haber / forum sayfasının adresidir."""
    b = {"ozet": r.get("kaynak_ozeti"), "url": r.get("kaynak_url"), "not": r.get("kaynak_notu") or r.get("not"),
         "gonderen": r.get("gonderen_gorunen") or r.get("gonderen_takma_adi"), "alinti": r.get("alinti"),
         "tarih": r.get("imc25_zaman") or r.get("gorulme_tarihi") or r.get("toplama_ayi"),
         "saldiri_yolu": r.get("saldiri_yolu")}
    if r.get("imc25"):
        b["setin_etiketi"] = f"IMC25 dolandırıcılık türü: {r['imc25'].get('scam_type')}"
    elif r.get("bulwark"):
        bw = r["bulwark"]
        b["setin_etiketi"] = f"Bulwark etiketi: {bw.get('label')} / {bw.get('category')}"
    if r.get("sentetik_icin"):
        b["sentetik"] = (f"{r.get('uretici')} ({r.get('istem_surumu')}) SGB kaydı {r['sentetik_icin'].get('sgb_id')} "
                         "olan oltalama sayfası için yazdı; sınıfı yapım gereği oltalama, marka o sayfanınki.")
    if r.get("kaynak_turu") == "kendi_telefon":
        b["ozet"] = b["ozet"] or "Senin telefonundan (ekran görüntüsünden metne çevrildi)"
    return {k: v for k, v in b.items() if v not in (None, "", "None", [])}


def kuyruk(uclu_dosyalari: list[Path] = UCLU_DOSYALARI, taslak: Path = TASLAK,
           sayfa_karar: Path = SAYFA_KARAR, mesaj_karar: Path = MESAJ_KARAR,
           mesaj_dosyasi: Path = MESAJLAR, ajan_dosyasi: Path = AJAN_INCELEME) -> dict:
    """Onaylanacak parçalar: üçlülerde geçen her tekil sayfa ve mesaj, önerisi ve (varsa) insan kararıyla."""
    taslaklar = _son(_oku(taslak), "yakalama_id")
    sk = {k: v for k, v in _son(_oku(sayfa_karar), "yakalama_id").items() if v.get("etiketleyen") == "insan"}
    mk = _son(_oku(mesaj_karar), "mesaj_id")
    sayfalar: dict[str, dict] = {}
    mesajlar: dict[str, dict] = {}
    kayit = {r["mesaj_id"]: r for r in kayitlari_oku(mesaj_dosyasi)} if mesaj_dosyasi.exists() else {}
    for yol in uclu_dosyalari:
        for u in _oku(yol):
            p, m = u["page"], u["message"]
            if p.get("is_live") and p.get("yakalama_id") and p["yakalama_id"] not in sayfalar:
                yid = p["yakalama_id"]
                t = taslaklar.get(yid) or {}
                # Öneri insan kararı DEĞİL: daha önce karar verilmişse bile öneri, otomatik olandır
                oneri_marka = p["page_brand"] if p.get("page_brand_kaynagi") != "insan" else (
                    u["analiz"]["sayfa"] or {}).get("sayfa_markasi")
                sayfalar[yid] = {
                    "id": yid, "tur": "resmi" if u["match_level"] == "M" else "oltalama",
                    "host": u["url"].get("host"), "baslik": p.get("baslik"),
                    "screenshot": p.get("screenshot"),
                    "oneri": {"page_brand": oneri_marka or "yok",
                              "kaynak": p.get("page_brand_kaynagi") if p.get("page_brand_kaynagi") != "insan"
                              else "sayfa_modulu",
                              "istenen_veriler": sorted(p.get("istenen_veriler") or [])},
                    "taslak": {k: t[k] for k in ("kategori", "gerekce", "guven") if k in t},
                    "karar": sk.get(yid),
                }
            if m["mesaj_id"] not in mesajlar:
                mid = m["mesaj_id"]
                oneri_sinif = "oltalama" if u["labels"]["is_phishing"] else "mesru"
                mesajlar[mid] = {
                    "id": mid, "metin": m["text"], "kaynak": m.get("source_type"), "sentetik": u["synthetic"],
                    "url": u["url"].get("value") if u["url"].get("kaynak") == "mesaj" else None,
                    "duzey": u["match_level"],
                    "oneri": {"sinif": oneri_sinif,
                              "iddia_edilen_marka": m.get("claimed_brand") or "yok",
                              "kaynak": m.get("claimed_brand_kaynagi"),
                              "tema": m.get("theme") or "diger"},
                    "karar": mk.get(mid), "baglam": baglam(kayit[mid]) if mid in kayit else {},
                }
    # Karar verildikten sonra üçlülerden düşen parçalar (sınıfı değişen mesaj, markası değişen sayfa) kuyrukta kalsın
    for yid, k in sk.items():
        if yid not in sayfalar and k.get("screenshot"):
            sayfalar[yid] = {"id": yid, "tur": k.get("tur", "oltalama"), "host": k.get("host"),
                             "baslik": k.get("baslik"), "screenshot": k["screenshot"],
                             "oneri": dict(k.get("oneri") or {}), "taslak": {}, "karar": k, "uclude_yok": True}
    eksik = set(mk) - set(mesajlar)
    if eksik and mesaj_dosyasi.exists():
        for r in kayitlari_oku(mesaj_dosyasi):
            if r["mesaj_id"] in eksik:
                mesajlar[r["mesaj_id"]] = {"id": r["mesaj_id"], "metin": r["metin"], "kaynak": r.get("kaynak_turu"),
                                          "sentetik": r.get("sentetik", False), "url": None, "duzey": None,
                                          "oneri": dict(mk[r["mesaj_id"]].get("oneri") or {}),
                                          "karar": mk[r["mesaj_id"]], "uclude_yok": True, "baglam": baglam(r)}
    # Daha önce insan kararıyla gelen değerler öneri yerine geçmesin: öneriyi karardaki kayıttan geri al
    for mid, m in mesajlar.items():
        if m["karar"] and m["karar"].get("oneri"):
            m["oneri"] = {**m["oneri"], **m["karar"]["oneri"]}
    for yid, s in sayfalar.items():
        if s["karar"] and s["karar"].get("oneri"):
            s["oneri"] = {**s["oneri"], **s["karar"]["oneri"]}
    ajan = _son(_oku(ajan_dosyasi), "mesaj_id")
    for mid, m in mesajlar.items():
        m["ajan"] = ajan.get(mid)
    oncelik = {"emin_degilim": 0, "itiraz": 1}
    guven = {"yuksek": 0, "orta": 1, "dusuk": 2}

    def mesaj_sirasi(m):
        a = m.get("ajan") or {}
        return (oncelik.get(a.get("durum"), 2), guven.get(a.get("guven"), 3), m["sentetik"], m["id"])

    return {"sayfalar": sorted(sayfalar.values(), key=lambda s: (s["tur"], s["id"])),
            "mesajlar": sorted(mesajlar.values(), key=mesaj_sirasi),
            "secenekler": {"markalar": marka_secenekleri(), "temalar": TEMALAR, "siniflar": list(SINIFLAR),
                           "veriler": VERILER}}


class KararHatasi(ValueError):
    pass


def karar_dogrula(k: dict, q: dict) -> dict:
    """Tarayıcıdan gelen kararı denetler ve dosyaya yazılacak kaydı döndürür."""
    markalar_ = {m["id"] for m in q["secenekler"]["markalar"]}
    simdi = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if k.get("tur") == "sayfa":
        s = next((s for s in q["sayfalar"] if s["id"] == k.get("id")), None)
        if not s:
            raise KararHatasi("bilinmeyen sayfa")
        marka = k.get("page_brand")
        if not (marka in markalar_ or (isinstance(marka, str) and marka.startswith("diger:") and len(marka) > 6)):
            raise KararHatasi("geçersiz marka")
        veriler = k.get("istenen_veriler")
        if not isinstance(veriler, list) or not set(veriler) <= set(VERILER):
            raise KararHatasi("geçersiz veri listesi")
        oneri = {"page_brand": s["oneri"]["page_brand"], "istenen_veriler": s["oneri"]["istenen_veriler"]}
        return {"yakalama_id": s["id"], "page_brand": marka, "istenen_veriler": sorted(set(veriler)),
                "etiketleyen": "insan", "zaman_utc": simdi, "not": str(k.get("not") or "")[:500],
                "screenshot": s["screenshot"], "host": s["host"], "baslik": s["baslik"], "tur": s["tur"],
                "oneri": oneri, "degisti": {"page_brand": marka != oneri["page_brand"],
                                            "istenen_veriler": sorted(set(veriler)) != oneri["istenen_veriler"]}}
    if k.get("tur") == "mesaj":
        m = next((m for m in q["mesajlar"] if m["id"] == k.get("id")), None)
        if not m:
            raise KararHatasi("bilinmeyen mesaj")
        if k.get("sinif") not in SINIFLAR:
            raise KararHatasi("geçersiz sınıf")
        if k.get("iddia_edilen_marka") not in markalar_:
            raise KararHatasi("geçersiz marka")
        if k.get("tema") not in TEMALAR:
            raise KararHatasi("geçersiz tema")
        oneri = {a: m["oneri"][a] for a in ("sinif", "iddia_edilen_marka", "tema")}
        yeni = {a: k[a] for a in oneri}
        return {"mesaj_id": m["id"], **yeni, "etiketleyen": "insan", "zaman_utc": simdi,
                "not": str(k.get("not") or "")[:500], "oneri": oneri,
                "degisti": {a: yeni[a] != oneri[a] for a in oneri}}
    raise KararHatasi("bilinmeyen tür")


def karar_yaz(kayit: dict, yol: Path) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    with open(yol, "a", encoding="utf-8") as f:
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def ozet(q: dict) -> dict:
    def say(liste, alanlar):
        k = [x["karar"] for x in liste if x["karar"]]
        return {"toplam": len(liste), "onaylanan": len(k),
                "duzeltilen": {a: sum(bool(c.get("degisti", {}).get(a)) for c in k) for a in alanlar}}
    return {"sayfa": say(q["sayfalar"], ("page_brand", "istenen_veriler")),
            "mesaj": say(q["mesajlar"], ("sinif", "iddia_edilen_marka", "tema"))}


SAYFA_HTML = (Path(__file__).with_name("onay.html"))


def sunucu(port: int, ac: bool) -> None:
    izinli_host = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Isleyici(BaseHTTPRequestHandler):
        def log_message(self, *a):          # konsolu kirletme
            pass

        def _gonder(self, kod: int, govde: bytes, tur: str) -> None:
            self.send_response(kod)
            self.send_header("Content-Type", tur)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self'; "
                             "style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'")
            self.send_header("Content-Length", str(len(govde)))
            self.end_headers()
            self.wfile.write(govde)

        def _json(self, kod: int, veri) -> None:
            self._gonder(kod, json.dumps(veri, ensure_ascii=False).encode(), "application/json; charset=utf-8")

        def _host_ok(self) -> bool:
            if self.headers.get("Host") not in izinli_host:
                self._gonder(403, b"yasak", "text/plain")
                return False
            return True

        def do_GET(self):
            if not self._host_ok():
                return
            if self.path == "/":
                return self._gonder(200, SAYFA_HTML.read_bytes(), "text/html; charset=utf-8")
            if self.path == "/api/kuyruk":
                q = kuyruk()
                return self._json(200, {**q, "ozet": ozet(q)})
            if self.path.startswith("/shot/"):
                yid = self.path.removeprefix("/shot/")
                s = next((s for s in kuyruk()["sayfalar"] if s["id"] == yid), None)
                yol = (KOK / s["screenshot"]) if s and s.get("screenshot") else None
                if yol and yol.is_file() and yol.name == "shot.png":
                    return self._gonder(200, yol.read_bytes(), "image/png")
                return self._gonder(404, b"yok", "text/plain")
            self._gonder(404, b"yok", "text/plain")

        def do_POST(self):
            if not self._host_ok():
                return
            if self.path != "/api/karar":
                return self._gonder(404, b"yok", "text/plain")
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if n > 20_000:
                    raise KararHatasi("çok büyük")
                kayit = karar_dogrula(json.loads(self.rfile.read(n)), kuyruk())
            except (KararHatasi, json.JSONDecodeError, ValueError) as e:
                return self._json(400, {"hata": str(e)})
            karar_yaz(kayit, SAYFA_KARAR if "yakalama_id" in kayit else MESAJ_KARAR)
            q = kuyruk()
            self._json(200, {"tamam": True, "ozet": ozet(q)})

    # Port doluysa (başka bir projenin sunucusu) sıradaki boş portu dene; başka süreç kapatılmaz
    for aday in range(port, port + 20):
        try:
            httpd = HTTPServer(("127.0.0.1", aday), Isleyici)
            break
        except OSError:
            print(f"Port {aday} dolu, {aday + 1} deneniyor…", flush=True)
    else:
        raise SystemExit(f"{port}–{port + 19} arası portların hepsi dolu; --port ile başka bir port ver.")
    port = aday
    izinli_host.clear()
    izinli_host.update({f"127.0.0.1:{port}", f"localhost:{port}"})
    adres = f"http://127.0.0.1:{port}"
    print(f"Onay sayfası: {adres}  (kapatmak için Ctrl+C)", flush=True)
    print(f"Kararlar: {SAYFA_KARAR.relative_to(KOK)}, {MESAJ_KARAR.relative_to(KOK)}", flush=True)
    if ac:
        webbrowser.open(adres)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nKapatıldı. Üçlüleri güncellemek için: uv run python -m dataset.olustur")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--tarayici-acma", action="store_true")
    ap.add_argument("--ozet", action="store_true")
    a = ap.parse_args()
    if a.ozet:
        print(json.dumps(ozet(kuyruk()), ensure_ascii=False, indent=1))
        return
    sunucu(a.port, not a.tarayici_acma)


if __name__ == "__main__":
    main()
