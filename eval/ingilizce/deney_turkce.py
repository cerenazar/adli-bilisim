"""D6: Aynı köken tuzağı Türkçe verilerde de kurulur mu?

İngilizce deneyde (D1–D4) SmishX setinin meşru sınıfı 2011 sohbet mesajlarından, zararlı sınıfı 2022–23
kampanyalarından geldiği için modelin dönemi öğrendiği görüldü. Türkçe tarafta aynı hatayı yapmamak için
aynı deney Türkçe setlerle tekrarlanır.

İki eğitim kümesi, aynı test kümeleriyle karşılaştırılır:
  "Karışık köken" : meşru = TurkishSMSCollection "Normal" (gerçek, 2015–16, sohbet ağırlıklı)
                    zararlı = Oltanom train "phishing" (sentetik, 2025–26)
                    -> Hazır setleri birleştirerek veri seti kuran birinin elde edeceği küme.
  "Aynı köken"    : Oltanom train SMS (meşru + oltalama aynı üreticiden, aynı dönem)
Test kümeleri:
  Oltanom test SMS meşru  : güncel, kurum bildirimleri; oltalamayla aynı sözcükleri kullanan "zor negatifler"
  Oltanom test SMS oltalama: şablonları eğitimde geçmeyen sentetik oltalama
  IMC25 Türkçe (95)       : gerçek kullanıcı bildirimleri (zararlı; markalar ve URL'ler maskeli)
Ölçüt: sınıf başına doğruluk; meşru için özgüllük, zararlı için duyarlılık.

Kullanım: uv run python -m eval.ingilizce.deney_turkce
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import StratifiedGroupKFold

from eval.ingilizce import veri
from eval.ingilizce.deney_ml import SONUC, TOHUM, bootstrap, modeller, olc

DIS = veri.DIS


def _df(metin, sinif, kaynak) -> pd.DataFrame:
    df = veri._cerceve(kaynak, metin, sinif)
    return df


def yukle() -> dict[str, pd.DataFrame]:
    ol = {b: pd.read_parquet(DIS / "oltanom" / "data" / "messages" / f"{b}.parquet") for b in ("train", "test")}
    ol = {b: d[d["channel"] == "sms"] for b, d in ol.items()}
    esle = {"phishing": "smishing", "legitimate": "legitimate"}
    tsms = pd.read_csv(DIS / "turkishsms" / "TurkishSMSCollection.csv", sep=None, engine="python",
                       encoding_errors="replace")
    imc = pd.read_csv(DIS / "imc25" / "dataset" / "final_dataset_output.csv")
    imc = imc[imc["language"] == "Turkish"]
    tr, te = ol["train"], ol["test"]
    return {
        "oltanom_train": _df(tr["text"], tr["label"].map(esle), "oltanom"),
        "oltanom_test": _df(te["text"], te["label"].map(esle), "oltanom"),
        "tsms_normal": _df(tsms.loc[tsms["GroupText"] == "Normal", "Message"], ["legitimate"] * (tsms["GroupText"] == "Normal").sum(), "turkishsms"),
        # IMC25'te URL'ler "<URL>" ile maskeli; URL var sayılması ve modellerin gerçek URL'deki gibi bir
        # "https" parçası görmesi için yer tutucu bir adresle değiştirilir (adres gerçek değildir, açılmaz).
        "imc25_tr": _df(imc["text"].str.replace("<URL>", "https://maskeli-url", regex=False),
                        ["smishing"] * len(imc), "imc25"),
    }


def main() -> None:
    s = yukle()
    otr, ote = s["oltanom_train"], s["oltanom_test"]
    egitimler = {
        "Karışık köken (TurkishSMS meşru 2015–16 + Oltanom oltalama)":
            pd.concat([s["tsms_normal"], otr[otr["zararli"] == 1]], ignore_index=True),
        "Aynı köken (Oltanom train, meşru + oltalama)": otr,
    }
    testler = {
        "Oltanom test: meşru (güncel, zor negatif)": ote[ote["zararli"] == 0],
        "Oltanom test: oltalama (yeni şablonlar)": ote[ote["zararli"] == 1],
        "IMC25 Türkçe: gerçek bildirimler": s["imc25_tr"],
    }
    satirlar = []
    for e_ad, egitim in egitimler.items():
        # Eğitim kümesinin kendi içindeki (iyimser) başarısı: 5 katlı, şablon/anahtar grupları ayrı
        X, y = egitim["metin"].to_numpy(), egitim["zararli"].to_numpy()
        g = egitim["anahtar"].factorize()[0]
        for ad, model in modeller().items():
            p = np.zeros(len(y), dtype=int)
            for a, b in StratifiedGroupKFold(5, shuffle=True, random_state=TOHUM).split(X, y, g):
                p[b] = clone(model).fit(X[a], y[a]).predict(X[b])
            r = olc(egitim, p)
            satirlar.append({"egitim": e_ad, "test": "Kendi içinde 5 katlı ÇD", "model": ad, **r})
            m = clone(model).fit(X, y)
            for t_ad, test in testler.items():
                test = veri.ayikla(test, egitim)
                pt = m.predict(test["metin"].to_numpy())
                r = olc(test, pt)
                olcut = "ozgulluk_mesru" if test["zararli"].sum() == 0 else "duyarlilik_zararli"
                alt, ust = bootstrap(test, pt, "genel_dogruluk")
                satirlar.append({"egitim": e_ad, "test": t_ad, "model": ad, "ga95_alt": alt, "ga95_ust": ust, **r})
    df = pd.DataFrame(satirlar)
    df.to_csv(SONUC / "d6_turkce.csv", index=False)
    ozet = {k: {"n": int(len(d)), "url_orani_zararli": round(float(d.loc[d.zararli == 1, "url_var"].mean()), 3) if d.zararli.any() else None,
                "url_orani_mesru": round(float(d.loc[d.zararli == 0, "url_var"].mean()), 3) if (d.zararli == 0).any() else None}
            for k, d in s.items()}
    pd.DataFrame(ozet).T.to_csv(SONUC / "d6_turkce_setler.csv")
    pd.set_option("display.width", 250)
    print(pd.DataFrame(ozet).T)
    print(df[["egitim", "test", "model", "n", "genel_dogruluk", "dengeli_dogruluk", "ga95_alt", "ga95_ust"]].round(3).to_string())


if __name__ == "__main__":
    main()
