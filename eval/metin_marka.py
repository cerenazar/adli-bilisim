"""Metin modülünün marka çıkarımını hazır veri setlerinin etiketleriyle ölçer.

  - Oltanom (sentetik): her mesajın `claimed_sender` alanı, yani mesajın adına konuştuğu kurum.
  - IMC25 (gerçek, 95 Türkçe satır): `named_entity` alanı. Metindeki marka adları çoğu zaman
    <NAMED_ENTITY> ile maskelenmiş olduğundan duyarlılığın üst sınırı düşüktür; bu bir veri sınırlılığı.

Yöntem notu: Kurallar Oltanom'un train bölümüne bakılarak geliştirilir; test bölümü yalnızca son
ölçüm için çalıştırılır (`--bolum test`). Oltanom'un test şablonları eğitimde geçmediği için bu ayrım
anlamlıdır.

Ölçütler (marka bulunması gereken mesajlarda):
  kesinlik   = doğru marka / marka iddia edilen mesaj
  duyarlılık = doğru marka / tüm mesaj
  F1         = ikisinin harmonik ortalaması
Kullanım: uv run python -m eval.metin_marka --bolum train [--hatalar 30]
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import pandas as pd

from analyzers.metin import analiz_et

KOK = Path(__file__).resolve().parent.parent
OLTANOM = KOK / "data" / "external" / "oltanom" / "data" / "messages"
IMC25 = KOK / "data" / "external" / "imc25" / "dataset" / "final_dataset_output.csv"
TURKISHSMS = KOK / "data" / "external" / "turkishsms" / "TurkishSMSCollection.csv"
SONUC = KOK / "eval" / "sonuclar"

# Oltanom claimed_sender -> marka tabanı kimliği
OLTANOM_ESLEME = {
    "e-Devlet": "edevlet", "Türk Telekom": "turktelekom", "Vodafone": "vodafone", "Türk Hava Yolları": "thy",
    "Gelir İdaresi Başkanlığı": "gib", "MNG Kargo": "mng", "Turkcell": "turkcell", "Ziraat Bankası": "ziraat",
    "Sürat Kargo": "surat", "Yurtiçi Kargo": "yurtici", "Yapı Kredi": "yapikredi", "SGK": "sgk",
    "İş Bankası": "isbank", "n11": "n11", "Enpara": "enpara", "Aras Kargo": "aras", "Trendyol": "trendyol",
    "Halkbank": "halkbank", "QNB": "qnb", "Akbank": "akbank", "Amazon": "amazon", "HepsiJET": "hepsijet",
    "Garanti BBVA": "garanti", "Netflix": "netflix", "Hepsiburada": "hepsiburada", "PTT": "ptt",
    "DenizBank": "denizbank", "VakıfBank": "vakifbank", "WhatsApp": "whatsapp", "Instagram": "instagram",
    "e-Nabız": "enabiz", "HGS": "hgs", "Sahibinden": "sahibinden", "AFAD": "afad", "UYAP": "uyap",
    "Emniyet Genel Müdürlüğü": "egm", "MHRS": "mhrs", "BİM": "bim", "A101": "a101", "Migros": "migros",
}
# IMC25 named_entity (küçük harf) -> marka kimliği; tabanda olmayanlar "kapsam dışı" sayılır
IMC25_ESLEME = {
    "binance": "binance", "denizbank": "denizbank", "halkbank": "halkbank", "halk bank": "halkbank",
    "paribu": "paribu", "vodafone": "vodafone", "isbank": "isbank", "cepteteb": "teb", "akbank": "akbank",
    "yapikredi": "yapikredi", "vkfbnk": "vakifbank", "vakifbank": "vakifbank", "hgs": "hgs",
    "e-devlet": "edevlet", "trendyol": "trendyol",
    # 02.12.2026'da tabana eklenen kurumlar
    "boyner büyük mağazacılık as": "boyner", "okx": "okx", "superonline": "superonline",
}


def olc(dogru: list[str | None], tahmin: list[str | None]) -> dict:
    tahmin = [t if isinstance(t, str) else None for t in tahmin]  # pandas None'ı NaN yapıyor
    n = len(dogru)
    iddia = sum(t is not None for t in tahmin)
    isabet = sum(t is not None and t == d for d, t in zip(dogru, tahmin))
    k = isabet / iddia if iddia else 0.0
    r = isabet / n if n else 0.0
    return {"mesaj": n, "iddia_edilen": iddia, "dogru": isabet, "kesinlik": round(k, 3),
            "duyarlilik": round(r, 3), "f1": round(2 * k * r / (k + r), 3) if k + r else 0.0}


def oltanom(bolum: str, hata_sayisi: int) -> dict:
    df = pd.read_parquet(OLTANOM / f"{bolum}.parquet")
    df["beklenen"] = df.claimed_sender.map(OLTANOM_ESLEME)
    eslesmeyen = sorted(set(df.claimed_sender[df.beklenen.isna()].dropna()))
    df = df[df.beklenen.notna()].copy()
    df["tahmin"] = [analiz_et(t).iddia_edilen_marka for t in df.text]
    sonuc = {"genel": olc(list(df.beklenen), list(df.tahmin)), "eslenmeyen_kurumlar": eslesmeyen}
    for etiket in ("phishing", "legitimate"):
        alt = df[df.label == etiket]
        sonuc[etiket] = olc(list(alt.beklenen), list(alt.tahmin))
    for kanal in sorted(df.channel.unique()):
        alt = df[df.channel == kanal]
        sonuc[f"kanal_{kanal}"] = olc(list(alt.beklenen), list(alt.tahmin))
    marka_bazinda = {}
    for marka, alt in df.groupby("beklenen"):
        marka_bazinda[marka] = olc(list(alt.beklenen), list(alt.tahmin))
    sonuc["marka_bazinda"] = dict(sorted(marka_bazinda.items(), key=lambda kv: kv[1]["f1"]))
    hatalar = df[df.tahmin != df.beklenen]
    sonuc["hata_turleri"] = Counter(f"{b} -> {t}" for b, t in zip(hatalar.beklenen, hatalar.tahmin)).most_common(25)
    sonuc["hata_ornekleri"] = [{"beklenen": r.beklenen, "tahmin": r.tahmin, "metin": r.text[:200]}
                               for r in hatalar.sample(min(hata_sayisi, len(hatalar)), random_state=0).itertuples()]
    return sonuc


def imc25() -> dict:
    df = pd.read_csv(IMC25, low_memory=False)
    df = df[df.language.astype(str).str.lower().isin(["tr", "turkish"])].copy()
    df["varlik"] = df.named_entity.astype(str).str.strip().str.lower()
    df["beklenen"] = df["varlik"].map(IMC25_ESLEME)
    kapsam = df[df.beklenen.notna()].copy()
    kapsam["tahmin"] = [analiz_et(t).iddia_edilen_marka for t in kapsam.text.astype(str)]
    disarida = df[df.beklenen.isna()]
    disarida_tahmin = [analiz_et(t).iddia_edilen_marka for t in disarida.text.astype(str)]
    gizleme = sum(bool(analiz_et(t).gizleme) for t in df.text.astype(str))
    return {
        "turkce_satir": len(df),
        "kapsamda": olc(list(kapsam.beklenen), list(kapsam.tahmin)),
        "kapsam_disi_satir": len(disarida),
        "kapsam_disinda_marka_iddiasi": Counter(t for t in disarida_tahmin if t).most_common(),
        "gizleme_bulunan_satir": gizleme,
        "hatalar": [{"beklenen": r.beklenen, "tahmin": r.tahmin, "metin": str(r.text)[:200]}
                    for r in kapsam[kapsam.tahmin != kapsam.beklenen].itertuples()],
    }


def kisisel_mesajlar() -> dict:
    """Kişiler arası gerçek SMS'lerde (TurkishSMSCollection "Normal", 2015-2016) marka iddiası sayısı.
    Burada marka geçmesi beklenmez; çıkan her iddia ya gerçek bir marka anılması ("PTT ile mi
    gönderdiniz?") ya da sıradan bir sözcüğün yanlışlıkla marka sanılmasıdır. İkincisi elle sayılır."""
    df = pd.read_csv(TURKISHSMS, sep=";", on_bad_lines="skip")
    df = df[df.GroupText == "Normal"]
    iddialar = []
    for t in df.Message.astype(str):
        a = analiz_et(t)
        if a.iddia_edilen_marka:
            iddialar.append({"marka": a.iddia_edilen_marka,
                             "kanit": [k.sozcuk for k in a.marka_adaylari[0].kanitlar], "metin": t[:120]})
    return {"mesaj": len(df), "marka_iddiasi": len(iddialar), "iddialar": iddialar}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--bolum", default="train", choices=["train", "validation", "test"])
    p.add_argument("--hatalar", type=int, default=20)
    a = p.parse_args()
    sonuc = {"oltanom_bolum": a.bolum, "oltanom": oltanom(a.bolum, a.hatalar), "imc25": imc25(),
             "kisisel_mesajlar": kisisel_mesajlar()}
    SONUC.mkdir(parents=True, exist_ok=True)
    yol = SONUC / f"metin_marka_{a.bolum}.json"
    yol.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")
    o = sonuc["oltanom"]
    print(f"Oltanom/{a.bolum}  genel: {o['genel']}")
    print(f"  oltalama: {o['phishing']}\n  meşru   : {o['legitimate']}")
    for k in [k for k in o if k.startswith("kanal_")]:
        print(f"  {k}: {o[k]}")
    print("  en zayıf 8 marka:", {m: v["f1"] for m, v in list(o["marka_bazinda"].items())[:8]})
    print("  en sık hatalar:", o["hata_turleri"][:12])
    i = sonuc["imc25"]
    print(f"IMC25 Türkçe ({i['turkce_satir']} satır) kapsamda: {i['kapsamda']}")
    print(f"  kapsam dışı {i['kapsam_disi_satir']} satırda iddia: {i['kapsam_disinda_marka_iddiasi']}")
    print(f"  gizleme bulunan satır: {i['gizleme_bulunan_satir']}")
    k = sonuc["kisisel_mesajlar"]
    print(f"Kişisel SMS ({k['mesaj']}): {k['marka_iddiasi']} marka iddiası -> elle incele: "
          + "; ".join(f"{x['marka']}: {x['metin'][:40]}" for x in k["iddialar"][:5]))
    print(f"Ayrıntı: {yol.relative_to(KOK)}")


if __name__ == "__main__":
    main()
