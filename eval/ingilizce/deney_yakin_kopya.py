"""D4 sağlamlık denetimi: "kaynak dışı" mesajlar büyük setlerdeki bir mesajın yakın kopyası olabilir mi?

Köken birebir anahtar eşleşmesiyle belirlendi (URL silinir, rakamlar 0 yapılır). Bir harf farkı olan kopya
"kaynak dışı" sayılır. Bu betik her kaynak dışı mesajın SP24-İngilizce, UCI ve Mendeley'deki en yakın
mesaja harf 3–5 gram TF-IDF kosinüs benzerliğini hesaplar; eşiğin üstündekileri çıkarıp D4'ü yeniden ölçer.
Eşikler önceden seçildi (0,9 / 0,8 / 0,7), sonuca bakılarak ayarlanmadı.

Çıktı: eval/sonuclar/ingilizce/d4_yakin_kopya.csv
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from eval.ingilizce import veri
from eval.ingilizce.deney_ml import MODEL_ADI, SONUC, bootstrap, egit_test, olc

ESIKLER = [None, 0.9, 0.8, 0.7]


def en_yakin_benzerlik(sorgu: pd.Series, havuz: pd.Series, parca: int = 2000) -> np.ndarray:
    vek = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1, sublinear_tf=True)
    vek.fit(pd.concat([sorgu, havuz]))
    Q, H = vek.transform(sorgu), vek.transform(havuz)
    en_iyi = np.zeros(Q.shape[0])
    for i in range(0, H.shape[0], parca):
        en_iyi = np.maximum(en_iyi, (Q @ H[i:i + parca].T).max(axis=1).toarray().ravel())
    return en_iyi


def main() -> None:
    s = veri.hepsi()
    sx = veri.koken_isaretle(s["smishx"], s)
    ozgun = sx["koken"] == "Hiçbirinde yok"
    egitim = sx[~ozgun]
    test = sx[ozgun].drop_duplicates("anahtar").reset_index(drop=True)
    sp_en = s["sp24"][s["sp24"]["metin"].map(veri.ingilizce_mi)].drop_duplicates("anahtar")
    havuz = pd.concat([sp_en, s["uci"].drop_duplicates("anahtar"), s["mendeley"].drop_duplicates("anahtar")])
    havuz = havuz.drop_duplicates("anahtar")["metin"]
    test["en_yakin"] = en_yakin_benzerlik(test["metin"], havuz)

    tahmin = egit_test(egitim, test)
    satirlar = []
    for esik in ESIKLER:
        secim = np.ones(len(test), bool) if esik is None else (test["en_yakin"] < esik).to_numpy()
        t = test[secim].reset_index(drop=True)
        for m, p in tahmin.items():
            r = olc(t, p[secim])
            alt, ust = bootstrap(t, p[secim], "dengeli_dogruluk")
            satirlar.append({"esik": "yok" if esik is None else esik, "n": len(t),
                             "n_mesru": int((t["zararli"] == 0).sum()), "model": m, "model_adi": MODEL_ADI[m],
                             "dengeli_dogruluk": r["dengeli_dogruluk"], "ga95_alt": alt, "ga95_ust": ust,
                             "dogru_legitimate": r.get("dogru_legitimate")})
    d = pd.DataFrame(satirlar)
    d.to_csv(SONUC / "d4_yakin_kopya.csv", index=False)
    pd.set_option("display.width", 200)
    print("En yakın benzerlik dağılımı (sınıf başına çeyrekler):")
    print(test.groupby("sinif")["en_yakin"].describe()[["count", "25%", "50%", "75%", "max"]].round(3))
    print(d[d["model"].isin(["url_kurali", "nb", "lr", "svm"])].round(3).to_string())


if __name__ == "__main__":
    main()
