"""İngilizce setleri tek biçime getirir, setler arası ortak mesajları bulur.

Her set aynı sütunlara indirgenir:
  set       : smishx | sp24 | uci | mendeley
  metin     : ham mesaj metni
  sinif     : legitimate | spam | smishing   (SP24'te hepsi "malicious": sınıfı bilinmiyor)
  zararli   : 1 = spam veya smishing (SmishX makalesindeki ikili eşleme), 0 = meşru
  url_var   : metinde URL/alan adı var mı (aynı düzenli ifadeyle, tüm setlerde)
  anahtar   : karşılaştırma anahtarı (aşağıda)

Karşılaştırma anahtarı bilerek "saldırgan": küçük harf, URL ve alan adları silinir, rakamlar 0 olur,
noktalama boşluğa döner. Böylece yalnızca URL'si veya kodu farklı olan aynı kampanya mesajları da
"aynı" sayılır. Ortak mesajları test kümesinden atarken fazla atmak, az atmaktan güvenlidir.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pandas as pd

KOK = Path(__file__).resolve().parents[2]
DIS = KOK / "data" / "external"

# Alan adı sonu olarak kabul edilen yaygın uzantılar. Genel bir "\.[a-z]{2,}" kalıbı "e.g", "u.s" ya da
# "ok.lor" gibi sohbet yazımlarını da URL sanardı.
_TLD = (
    "com|net|org|info|biz|co|io|me|ly|uk|us|ca|au|de|fr|it|es|nl|ru|in|cn|tk|ml|ga|cf|gq|xyz|top|club|online|"
    "site|live|app|shop|store|link|click|vip|icu|cc|vc|lv|gd|gl|to|ws|be|ch|at|pl|se|fi|si|al|ac|tv|mobi|pro|"
    "fun|win|bet|cash|fit|asia|eu|gov|edu|mx|br|id|ph|pk|my|sg|hk|nz|za|ng|ke|tr|ae|sa|ir|gs|im|is|ai|gg|ee"
)
URL_RE = re.compile(
    r"(https?://\S+|www\.\S+|\b[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*\.(?:" + _TLD + r")\b(?:/\S*)?)",
    re.IGNORECASE,
)


def anahtar(metin: str) -> str:
    s = metin.lower()
    s = URL_RE.sub(" ", s)
    s = re.sub(r"\d+", "0", s)
    return re.sub(r"\W+", " ", s).strip()


def url_var(metin: str) -> bool:
    return bool(URL_RE.search(metin))


# İngilizce mi? SP24 çok dilli; SmishX ile kıyas için yalnızca İngilizce mesajlar alınır. Basit ve
# açıklanabilir bir sezgisel: İngilizce işlev sözcüklerinin oranı. (Dil tanıma kütüphanesi kullanılmadı.)
_EN = set(
    "the a an to of and or is are was be been has have your you we our for on in at by with from this that it "
    "please now click here account verify update order package delivery bank card payment free win claim "
    "reply stop text call today will can not if".split()
)


def ingilizce_mi(metin: str) -> bool:
    kelimeler = re.findall(r"[a-zA-Z']+", URL_RE.sub(" ", metin).lower())
    if len(kelimeler) < 3:
        return False
    tutan = sum(k in _EN for k in kelimeler)
    harf = sum(c.isascii() for c in metin) / max(1, len(metin))
    return tutan >= 2 and tutan / len(kelimeler) >= 0.12 and harf >= 0.95


def _cerceve(set_adi: str, metinler, siniflar) -> pd.DataFrame:
    df = pd.DataFrame({"set": set_adi, "metin": list(metinler), "sinif": list(siniflar)})
    df["metin"] = df["metin"].fillna("").astype(str).str.strip()
    df = df[df["metin"] != ""].reset_index(drop=True)
    df["zararli"] = (df["sinif"] != "legitimate").astype(int)
    df["url_var"] = df["metin"].map(url_var)
    df["anahtar"] = df["metin"].map(anahtar)
    return df


def smishx() -> pd.DataFrame:
    d = pd.read_csv(DIS / "smishx" / "dataset.csv")
    df = _cerceve("smishx", d["SMS"], d["label"])
    df["if_URL"] = d["if_URL"].astype(str).str.startswith("1").values
    return df


def sp24() -> pd.DataFrame:
    # Dosyanın başlığında 6 sütun adı var ama her satırda 7 alan bulunuyor: 5. alan (başlıkta adı
    # olmayan) göndericinin adı/numarası. Bu yüzden csv modülüyle okuyup sütunları açıkça adlandırıyoruz.
    csv.field_size_limit(10**8)
    with open(DIS / "sp24" / "phishing_messages.csv", encoding="utf-8", errors="replace") as f:
        r = csv.reader(f)
        next(r)
        satirlar = [s for s in r if len(s) == 7]
    d = pd.DataFrame(satirlar, columns=["id", "objectID", "hedef_no", "message", "gonderici", "time", "hata"])
    d["message"] = d["message"].str.strip()
    d = d[d["message"] != ""].reset_index(drop=True)
    df = _cerceve("sp24", d["message"], ["malicious"] * len(d))
    df["zaman"] = pd.to_numeric(d["time"], errors="coerce").values
    df["gonderici"] = d["gonderici"].values
    return df


def uci() -> pd.DataFrame:
    satirlar = [
        s.rstrip("\n").split("\t", 1)
        for s in open(DIS / "uci_smsspam" / "SMSSpamCollection", encoding="utf-8", errors="replace")
        if "\t" in s
    ]
    return _cerceve("uci", [m for _, m in satirlar], ["legitimate" if e == "ham" else "spam" for e, _ in satirlar])


def mendeley() -> pd.DataFrame:
    d = pd.read_csv(DIS / "mendeley" / "Dataset_5971.csv", encoding_errors="replace")
    esle = {"ham": "legitimate", "spam": "spam", "smishing": "smishing"}
    return _cerceve("mendeley", d["TEXT"], d["LABEL"].str.lower().map(esle))


def hepsi() -> dict[str, pd.DataFrame]:
    return {"smishx": smishx(), "sp24": sp24(), "uci": uci(), "mendeley": mendeley()}


def koken_isaretle(sx: pd.DataFrame, setler: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """SmishX'in her mesajı için hangi büyük sette birebir (anahtar düzeyinde) geçtiğini ekler."""
    sx = sx.copy()
    for ad in ("uci", "mendeley", "sp24"):
        sx[f"var_{ad}"] = sx["anahtar"].isin(set(setler[ad]["anahtar"]))
    def koken(r):
        if r["var_sp24"]:
            return "SP24 (2022–23)"
        if r["var_uci"]:
            return "UCI (2011)"
        if r["var_mendeley"]:
            return "Mendeley (yalnız)"
        return "Hiçbirinde yok"
    sx["koken"] = sx.apply(koken, axis=1)
    return sx


def ayikla(test: pd.DataFrame, *egitimler: pd.DataFrame) -> pd.DataFrame:
    """Test kümesinden eğitimde geçen mesajları atar ve kendi içindeki tekrarları teke indirir."""
    goruldu = set().union(*(set(e["anahtar"]) for e in egitimler))
    t = test[~test["anahtar"].isin(goruldu)]
    return t.drop_duplicates("anahtar").reset_index(drop=True)
