"""Mesaj kayıt aracı: oltalama mesajını maskeleyip tekilleştirerek kaydeder (H2).

Her mesaj data/messages/mesajlar.jsonl dosyasına bir satır olarak yazılır. Kayıt sırasında:
  1. Kişisel veriler maskelenir: TCKN (resmî sağlama algoritmasıyla doğrulanan 11 hane), cep telefonu,
     IBAN, kart numarası, e-posta, "Sayın AD SOYAD" kalıbı. Ne maskelendiği kayda yazılır.
     Dolandırıcının yerleştirdiği bu bilgiler analiz için gereksizdir (CLAUDE.md, KVKK bölümü).
  2. URL'ler ayrılır (defang geri alınır), mesajın iddia ettiği marka ve tema metin modülünden ÖNERİ olarak
     eklenir (etiketleyen: otomatik_oneri). Son etiketi insan verir.
  3. Tekillik: normalleştirilmiş metnin SHA-256 özeti. Aynı mesaj ikinci kez eklenmez.
  4. Ekran görüntüsünden yazıya geçirildiyse görüntünün SHA-256 özeti ve UTC zamanı tutulur.
     Paylaşan kişinin kullanıcı adı ve gönderi bağlantısı TUTULMAZ; yalnızca kaynak türü ve ay.

Kullanım:
  uv run python -m messages.ekle --metin "PTT: Gonderiniz..." --kaynak sikayetvar --kanal sms --ay 2026-11
  uv run python -m messages.ekle --metin "..." --kaynak x_ekran --dosya ekran.png
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

from analyzers.metin import analiz_et, bitisik_anahtarlar, normallestir
from analyzers.url import refang

KOK = Path(__file__).resolve().parent.parent
MESAJLAR = KOK / "data" / "messages" / "mesajlar.jsonl"
KAYNAK_TURLERI = ("x_ekran", "sikayetvar", "haber", "forum", "imc25", "gonullu", "sentetik", "diger")
KANALLAR = ("sms", "whatsapp", "eposta", "bilinmiyor")

# --- Maskeleme ----------------------------------------------------------------------------------

E_POSTA = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
IBAN = re.compile(r"\bTR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.I)
KART = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
CEP = re.compile(r"(?<![\d+])(?:\+?90[\s-]?)?0?5\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)")
ON_BIR_HANE = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
HITAP = re.compile(r"\b(Say[ıi]n|Sn\.?|De[ğg]erli|Merhaba)\s+((?:[A-ZÇĞİÖŞÜ][a-zçğıöşüA-ZÇĞİÖŞÜ]+\.?\s?){1,3})")
# Dolandırıcıların mesaja koyduğu avukat adları gerçek kişilere ait olabilir: "Av.LEVENT KOC"
AVUKAT = re.compile(r"\b(Av\.|Avukat)\s*((?:[A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşü]+\s?){1,3})")
# Hitaptan sonra gelen ama kişi adı olmayan sözcükler ("Sayın Müşterimiz")
AD_DEGIL = {"musterimiz", "musteri", "kullanici", "kullanicimiz", "abonemiz", "abone", "uyemiz", "vatandasimiz",
            "vatandas", "yetkili", "ilgili", "alici", "aliciya", "hesap", "kart", "sahibi", "aday", "sevgili",
            "degerli", "uye", "musterilerimiz", "kullanicilarimiz", "veli", "hasta", "mukellef", "sigortali"}


def tckn_gecerli(s: str) -> bool:
    """T.C. kimlik numarası sağlama algoritması (10. ve 11. hane kontrolü)."""
    if len(s) != 11 or not s.isdigit() or s[0] == "0":
        return False
    d = [int(c) for c in s]
    on = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    return on == d[9] and sum(d[:10]) % 10 == d[10]


def maskele(metin: str) -> tuple[str, list[str]]:
    """(maskeli metin, uygulanan maske türleri)"""
    turler: list[str] = []

    def degistir(desen: re.Pattern, jeton: str, kosul=lambda m: True):
        nonlocal metin

        def f(m: re.Match) -> str:
            if not kosul(m):
                return m.group(0)
            turler.append(jeton)
            return f"<{jeton}>"
        metin = desen.sub(f, metin)

    degistir(E_POSTA, "EPOSTA")
    degistir(IBAN, "IBAN")
    degistir(KART, "KART")
    degistir(ON_BIR_HANE, "TCKN", lambda m: tckn_gecerli(m.group(0)))
    degistir(CEP, "TELEFON")

    def hitap(m: re.Match) -> str:
        sozcukler = m.group(2).split()
        ilk = normallestir(sozcukler[0]).rstrip(".")
        if ilk in AD_DEGIL or ilk in bitisik_anahtarlar():  # "Sayın Müşterimiz", "Sn. Binance kullanıcısı"
            return m.group(0)
        turler.append("AD")
        return f"{m.group(1)} <AD> "
    metin = HITAP.sub(hitap, metin).replace("<AD>  ", "<AD> ")

    def avukat(m: re.Match) -> str:
        turler.append("AD")
        return f"{m.group(1)} <AD> "
    metin = AVUKAT.sub(avukat, metin).replace("<AD>  ", "<AD> ")
    return metin, sorted(set(turler))


def metin_ozeti(metin: str) -> str:
    """Tekillik için: maskeli metnin defang'ı geri alınmış, normalleştirilmiş, boşluksuz biçiminin SHA-256 özeti
    ("hxxps://a[.]xyz" ile "https://a.xyz" aynı mesajdır)."""
    return hashlib.sha256(re.sub(r"\s+", "", normallestir(refang(metin))).encode()).hexdigest()


# --- Kayıt --------------------------------------------------------------------------------------

def kayitlari_oku(yol: Path = MESAJLAR) -> list[dict]:
    if not yol.exists():
        return []
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]


def kayit_olustur(metin: str, kaynak_turu: str, kanal: str = "bilinmiyor", ay: str | None = None,
                  gonderen_turu: str = "bilinmiyor", sentetik: bool = False, dosya: Path | None = None,
                  not_: str | None = None, ek: dict | None = None) -> dict:
    if kaynak_turu not in KAYNAK_TURLERI:
        raise ValueError(f"kaynak türü {KAYNAK_TURLERI} içinden olmalı")
    if kanal not in KANALLAR:
        raise ValueError(f"kanal {KANALLAR} içinden olmalı")
    if sentetik != (kaynak_turu == "sentetik"):
        raise ValueError("sentetik mesajın kaynak türü 'sentetik' olmalı (ve tersi)")
    maskeli, maskeler = maskele(metin.strip())
    analiz = analiz_et(maskeli)
    simdi = datetime.now(UTC)
    kayit = {
        "metin": maskeli,
        "maskeler": maskeler,
        "kaynak_turu": kaynak_turu,
        "kanal": kanal,
        "gonderen_turu": gonderen_turu,
        "toplama_ayi": ay or simdi.strftime("%Y-%m"),
        "sentetik": sentetik,
        "urller": analiz.urller,
        "oneri": {"iddia_edilen_marka": analiz.iddia_edilen_marka, "tema": analiz.tema,
                  "gizleme": analiz.gizleme, "etiketleyen": "otomatik_oneri"},
        "eklenme_utc": simdi.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "metin_ozeti": metin_ozeti(maskeli),
    }
    if dosya:
        kayit["kaynak_dosya_sha256"] = hashlib.sha256(dosya.read_bytes()).hexdigest()
    if not_:
        kayit["not"] = not_
    if ek:
        kayit.update(ek)
    return kayit


def ekle(kayit: dict, yol: Path = MESAJLAR) -> tuple[dict, bool]:
    """Kaydı ekler; aynı metin zaten varsa eklemez. (kayıt, yeni_mi)"""
    mevcut = kayitlari_oku(yol)
    for k in mevcut:
        if k["metin_ozeti"] == kayit["metin_ozeti"]:
            return k, False
    kayit = {"mesaj_id": f"M{len(mevcut) + 1:04d}", **kayit}
    yol.parent.mkdir(parents=True, exist_ok=True)
    with yol.open("a", encoding="utf-8") as f:
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    return kayit, True


def main() -> None:
    p = argparse.ArgumentParser(description="Oltalama mesajını maskeleyip kaydet")
    p.add_argument("--metin", required=True)
    p.add_argument("--kaynak", required=True, choices=KAYNAK_TURLERI)
    p.add_argument("--kanal", default="bilinmiyor", choices=KANALLAR)
    p.add_argument("--gonderen", default="bilinmiyor", help="alfanumerik | kisa_kod | gsm | bilinmiyor")
    p.add_argument("--ay", help="mesajın görüldüğü ay, YYYY-AA")
    p.add_argument("--dosya", type=Path, help="yazıya geçirilen ekran görüntüsü (yalnızca özeti tutulur)")
    p.add_argument("--not", dest="not_", help="kısa not (kişisel bilgi yazmayın)")
    a = p.parse_args()
    kayit, yeni = ekle(kayit_olustur(a.metin, a.kaynak, a.kanal, a.ay, a.gonderen, a.kaynak == "sentetik",
                                     a.dosya, a.not_))
    print(("Eklendi " if yeni else "Zaten var ") + kayit["mesaj_id"], "| maskeler:", kayit["maskeler"] or "-",
          "| öneri:", kayit["oneri"]["iddia_edilen_marka"], kayit["oneri"]["tema"], "| URL:", kayit["urller"])
    if "AD" not in kayit["maskeler"]:
        print("Hatırlatma: metinde kişi adı varsa <AD> ile elle maskeleyin.")


if __name__ == "__main__":
    main()
