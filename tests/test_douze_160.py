"""1.62 : le « 12 » de la ville hôte : la bonne image pour chaque soirée, et son explication."""
from pathlib import Path

import pytest
from PIL import Image

from app import main
from tests.conftest import Soiree

IMAGES = Path(main.__file__).parent.parent / "frontend" / "public" / "douze"


def test_chaque_douze_a_ses_deux_images_et_son_texte():
    assert {p.name for p in IMAGES.iterdir()} == {f"{i}{s}.webp" for i in main.DOUZE for s in ("", "-petit")} and len(main.DOUZE) == 123
    for i, d in main.DOUZE.items():
        assert set(d) == {"ville", "pourquoi"} and 40 <= len(d["pourquoi"]) <= 170 and d["pourquoi"][-1] in ".?", i
        assert i in main.habillages.THEMES or i in {d[0] for d in main._DOUZE_DISPARUS.values()} or main.PAYS_DES_VILLES[main.cle_ville(d["ville"])] in main.CODES_PAYS.values(), i          # 1.69 : un thème personnel a le sien
        if i[0].isdigit() and int(i[:4]) in main.HOTES:
            assert main.PAYS_DES_VILLES[main.cle_ville(d["ville"])] == main.HOTES[int(i[:4])], i
        with Image.open(IMAGES / f"{i}.webp") as g, Image.open(IMAGES / f"{i}-petit.webp") as p:
            assert g.size == (1100, 663) and p.size == (300, 181) and g.mode == p.mode == "RGBA"
            assert g.getpixel((2, 2))[3] == 0 and g.getpixel((700, 600))[3] == 255, i          # détouré ; plein dans la barre du 2


@pytest.mark.parametrize("concours, annee, ville, pays, attendu", [
    ("Eurovision", 2027, "", "", "2027-burgas"), ("Eurovision", 2024, "Malmo", "", "2024-malmo"), ("Eurovision", 2013, "Malmö", "", "2013-malmo"),
    ("Eurovision", 2031, "malmö", "", "2024-malmo"), ("Eurovision", 2015, "Wien", "", "2015-vienne"), ("Eurovision", 2020, "", "", "2020-rotterdam"),
    ("Eurovision", 2031, "", "FR", "paris"), ("Eurovision", 2031, "", "SE", "2016-stockholm"), ("Eurovision", 2031, "Brussels", "", "bruxelles"),
    ("Eurovision", 2028, "Ottawa", "", "ottawa"), ("Eurovision", 2028, "", "CA", "ottawa"), ("Eurovision", 2022, "", "GB", "londres"),
    ("Eurovision Junior", 2024, "Madrid", "", "madrid"), ("Eurovision Junior", 2024, "", "", None), ("Eurovision", 2027, "Nice", "", "nice"), ("Eurovision", 2027, "Agen", "", "paris"),
    # 1.80 : toujours le « 12 » du pays qui organise
    ("Eurovision Asia", 2026, "Bangkok", "", "bangkok"), ("Intervision", 2025, "Moscow", "", "moscou"), ("Intervision", 2008, "Sotchi", "", "sotchi"), ("Intervision", 2031, "Kazan", "", "moscou"),
    ("Intervision", 1977, "Sopot", "", "sopot"), ("Intervision", 1968, "Karlovy Vary", "", "tchecoslovaquie"), ("Intervision", 1968, "", "", "tchecoslovaquie"),
    ("Intervision", 1967, "Bratislava", "", "bratislava"), ("Intervision", 1965, "Praha", "", "prague"), ("Eurovision", 1990, "Zagreb", "HR", "yougoslavie"),
    ("Eurovision", 1990, "", "", "yougoslavie"), ("Eurovision", 1989, "Zagreb", "", "zagreb"), ("Eurovision Junior", 1990, "Zagreb", "", "zagreb"),
    ("Eurovision", 1985, "Gothenburg", "", "goteborg"), ("Eurovision", 1980, "The Hague", "", "la-haye"), ("Eurovision", 1957, "Frankfurt", "", "francfort"), ("Eurovision", 2010, "Bærum", "", "2010-oslo"), ("Eurovision Junior", 2026, "Ta' Qali", "", "ta-qali"), ("Eurovision", 2031, "", "CH", "berne"), ("Eurovision", 2031, "", "TR", "ankara"), ("Intervision", 2026, "Riyadh", "", "riyad"),
    ("Concours", 2027, "Trifouilly", "BR", "brasilia"), ("Eurovision", 2027, "Trifouilly", "", None)])
def test_le_douze_d_une_soiree(concours, annee, ville, pays, attendu):
    d = main.douze_de({"concours": concours, "annee": annee, "ville": ville, "pays_hote": pays})
    assert (d and d["id"]) == attendu


def test_un_douze_prete_garde_le_nom_de_la_ville():
    s = {"concours": "Intervision", "annee": 2031, "ville": "Kazan", "pays_hote": ""}
    assert main.douze_de(s) == {"id": "moscou", "ville": "Kazan", "de": "Moscou"}
    assert main.douze_de({**s, "annee": 1968, "ville": "Karlovy Vary"}) == {"id": "tchecoslovaquie", "ville": "Karlovy Vary"}


def test_pourquoi_ce_douze_dit_qui_le_prete(client):
    s = Soiree(client, n=3)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET concours='Intervision', annee=1977, ville='Łódź' WHERE id=?", (s.id,))
    d = client.get(s.url("decor")).json()["douze"]
    assert d["ville"] == "Łódź" and d["pourquoi"].startswith("Un 12 prêté par Varsovie. ")


def test_chaque_pays_de_la_table_des_villes_a_son_douze():
    assert {p for p in main.VILLES if p not in main._DOUZE_PAYS} == set()
    vues = [main.cle_ville(f) for v in main.VILLES.values() for formes in v for f in {main.cle_ville(x): x for x in formes}.values()]
    assert len(vues) == len(set(vues))                                             # une écriture, une seule ville


def test_le_douze_est_donne_a_chaque_ecran(client):
    s = Soiree(client, n=3)
    lu = {"id": "2027-burgas", "ville": "Burgas"}
    for adresse in (f"/api/soirees/{s.id}", f"/api/soirees/{s.id}/ouverture", s.url("etat")):
        assert client.get(adresse).json()["douze"] == lu, adresse
    assert "sable" in client.get(s.url("decor")).json()["douze"]["pourquoi"]
    e = client.get(f"/api/soirees/{s.id}/ouverture").json()["empreinte"]
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET ville='Trifouilly' WHERE id=?", (s.id,))
    o = client.get(f"/api/soirees/{s.id}/ouverture").json()
    assert o["douze"] is None and o["empreinte"] != e                              # le film est à refaire
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET ville='', etat='brouillon' WHERE id=?", (s.id,))
    assert client.get(f"/api/soirees/{s.id}").json()["douze"] is None and client.get(s.url("etat")).json()["douze"] is None     # pas démarrée
    assert client.get(f"/api/soirees/{s.id}/ouverture").json()["douze"] == lu                                                   # le film, lui, l'a déjà
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET ville='Trifouilly', etat='ouverte' WHERE id=?", (s.id,))
    s.tout_le_monde()
    assert client.post(f"/api/soirees/{s.id}/devoiler", json={}).status_code == 200
    assert client.get(f"/api/soirees/{s.id}/devoilement").json()["douze"] is None
