import numpy as np

from eval import h3_degerlendirme as h


def test_metin_normallestirme_baglanti_ve_maskeleri_birlestirir():
    a = h.metni_normallestir("Odeme icin https://ptt-kargo.xyz/a tiklayin <NAMED_ENTITY>")
    b = h.metni_normallestir("Odeme icin <URL> tiklayin <TUTAR>")
    assert "ptt-kargo" not in a
    assert a.split() == b.split()


def test_olcu_karisiklik_ve_makro_f1():
    y = np.array([1, 1, 0, 0])
    p = np.array([1, 0, 0, 1])
    o = h.olcu(y, p, np.random.default_rng(0), n_boot=50)
    assert o["karisiklik"] == {"dogru_oltalama": 1, "kacan_oltalama": 1, "yanlis_alarm": 1, "dogru_mesru": 1}
    assert o["makro_f1"] == 0.5


def test_url_oznitelik_resmi_alan():
    o = h.url_oznitelik({"url": {"value": "https://www.ptt.gov.tr/"}})
    assert o["resmi"] == 1


def test_katlarda_tek_sinif_egitimde_sabit_tahmin():
    # Kaynak dışarıda bırakmada eğitim kümesi tek sınıf kalabilir: model kurulmaz, o sınıf tahmin edilir
    from sklearn.model_selection import LeaveOneGroupOut
    y = np.array([1, 1, 0, 0])
    gruplar = np.array(["a", "a", "b", "b"])
    p = h.katlarda(lambda: None, [[0], [0], [1], [1]], y, gruplar, LeaveOneGroupOut())
    assert p.tolist() == [0, 0, 1, 1]


def test_birlesik_metin_ve_iliski_ozniteligini_kullanir():
    X = [("kargo adres guncelle", {"url_sayfa=celisir": 1}), ("kargo adres guncelle tikla", {"url_sayfa=celisir": 1}),
         ("faturaniz hazir", {"url_sayfa=destekler": 1}), ("faturaniz hazir odeyin", {"url_sayfa=destekler": 1})]
    y = np.array([1, 1, 0, 0])
    m = h.Birlesik().fit(X, y)
    assert m.predict([("baska metin", {"url_sayfa=celisir": 1})]).tolist() in ([1], [0])
    assert m.predict(X).tolist() == [1, 1, 0, 0]
