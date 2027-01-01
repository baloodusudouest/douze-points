"""1.81 : chaque pays qui a chanté a son nom, son drapeau, ses couleurs et un « 12 » ; les éditions préremplies ; les logos des éditions."""
import io
import json
import re
import zipfile

import pytest
from PIL import Image

from app import catalogue, logos, lumieres, main, paroles
from tests.conftest import Soiree

RACINE = main.Path(main.__file__).parent.parent / "frontend"
DISPARUS = {"YU", "CS", "XT", "SU", "DD"}


def test_chaque_pays_est_complet():
    js = (RACINE / "src/lib/pays.js").read_text(encoding="utf-8")
    noms = json.loads(re.search(r"export const NOMS = (\{.*?\n\})", js, re.S)[1])
    for code in {*catalogue.NOMS, *main.VILLES, *DISPARUS}:
        assert code in noms and code in lumieres.DRAPEAUX and code in main._DOUZE_PAYS, code
        assert main._DOUZE_PAYS[code] in main.DOUZE, code
    for code, nom in catalogue.NOMS.items():
        assert main.CODES_PAYS[main.cle_pays(nom)] == code, nom
    assert {f.stem.upper() for f in (RACINE / "src/drapeaux").glob("*.svg")} == DISPARUS == set(re.findall(r"'([A-Z]{2})'", re.search(r"export const DISPARUS = \[(.*?)\]", js)[1]))


@pytest.mark.parametrize("nom, code", [("Macedonia", "MK"), ("F.Y.R. Macedonia", "MK"), ("The Netherlands", "NL"), ("Holland", "NL"), ("Great Britain", "GB"), ("Wales", "GB"),
                                       ("Pays de Galles", "GB"), ("Bosnia & Herzegovina", "BA"), ("Allemagne de l’Ouest", "DE"), ("Allemagne de l'Est", "DD"), ("URSS", "SU"),
                                       ("Yougoslavie", "YU"), ("Serbia & Montenegro", "CS"), ("Tchécoslovaquie", "XT"), ("Serbie", "RS"), ("Tchéquie", "CZ")])
def test_les_noms_d_une_liste_collee(nom, code):
    assert main.CODES_PAYS[main.cle_pays(nom)] == code


def test_les_langues():
    assert paroles.langue('English ("Franglais")') == "franglais" and paroles.langue("Surzhyk") == "sourjyk" and paroles.langue("Korean") == "coréen"


def test_les_editions_sont_coherentes():
    for sorte, annees in main.EDITIONS.items():
        for annee, (ville, pays, jour) in annees.items():
            assert jour.startswith(annee) and main.date.fromisoformat(jour), (sorte, annee)
            assert main.PAYS_DES_VILLES[main.cle_ville(ville)] == pays or pays == "XT", (sorte, annee)
            assert main.douze_de({"concours": {"junior": "Eurovision Junior", "asie": "Eurovision Asia"}.get(sorte, sorte), "annee": int(annee), "ville": ville, "pays_hote": pays}), (sorte, annee)
    assert len(main.EDITIONS["junior"]) == 24 and len(main.EDITIONS["intervision"]) == 10


def test_une_nouvelle_soiree_se_preremplit(client):
    Soiree(client, n=3)
    lire = lambda a, c: client.get(f"/api/editions/{a}", params={"concours": c}).json()  # noqa: E731
    assert lire(2023, "Eurovision Junior") == {"ville": "Nice", "pays_hote": "FR", "dates": {"finale": "2023-11-26"}}
    assert lire(2026, "Eurovision Asia")["ville"] == "Bangkok" and lire(1968, "Intervision")["pays_hote"] == "XT"
    assert lire(1971, "Intervision") == lire(2023, "Concours du village") == {"ville": "", "pays_hote": "", "dates": {}}


def test_l_eurovision_1990_se_cree_avec_la_yougoslavie(client):
    Soiree(client, n=3)
    r = client.post("/api/soirees", json={"concours": "Eurovision", "annee": 1990, "emission": "finale", "ville": "Zagreb", "pays_hote": "YU"})
    assert r.status_code == 200
    with main.base(main.cfg().data) as cx:
        s = main._soiree(cx, r.json()["id"])
    assert main.code_hote(s) == "YU" and main.douze_de(s)["id"] == "yougoslavie"


@pytest.mark.parametrize("concours, annee, ville, pays, hote", [
    ("Eurovision", 1990, "Zagreb", "HR", "YU"), ("Eurovision", 1990, "", "", "YU"), ("Eurovision", 1990, "Paris", "FR", "FR"), ("Eurovision", 1991, "Zagreb", "", "HR"),
    ("Intervision", 1967, "Bratislava", "", "XT"), ("Intervision", 1979, "Sopot", "", "PL"), ("Eurovision Junior", 1990, "Zagreb", "", "HR")])
def test_le_pays_hote_de_l_epoque(concours, annee, ville, pays, hote):
    assert main.code_hote({"concours": concours, "annee": annee, "ville": ville, "pays_hote": pays}) == hote


# ---------------------------------------------------------------- les logos des éditions
def image(couleur=(200, 30, 60), sorte="PNG") -> bytes:
    f = io.BytesIO()
    Image.new("RGB", (40, 30), couleur).save(f, sorte)
    return f.getvalue()


def paquet(**fichiers) -> bytes:
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w") as z:
        for nom, contenu in fichiers.items():
            z.writestr(nom, contenu)
    return f.getvalue()


def test_les_logos_des_editions(client):
    s = Soiree(client, n=3)                                                  # Eurovision 2027
    assert client.get(f"/api/soirees/{s.id}").json()["logo_edition"] == ""
    assert client.post(f"/api/soirees/{s.id}/logo-edition").status_code == 404
    lot = paquet(**{"dossier/esc-2027.jpg": image(), "../../junior-2012.png": image(), "esc-1985.png": b"pas une image", "lisez-moi.txt": b"x", "esc-27.png": image()})
    r = client.put("/api/logos-editions", content=lot).json()
    assert (r["recus"], r["ignores"], r["editions"]) == (2, 3, ["esc-2027", "junior-2012"])
    dossier = main.cfg().data / "logos"
    assert {p.name for p in dossier.iterdir()} == {"esc-2027.png", "junior-2012.png"}          # l'extension suit le contenu ; jamais hors du dossier
    vu = client.get(f"/api/soirees/{s.id}").json()
    assert vu["logo_edition"].startswith("esc-2027.png-") and client.get(f"/api/soirees/{s.id}/logo-edition").content == image()
    assert client.post(f"/api/soirees/{s.id}/logo-edition").status_code == 200
    assert client.get(f"/api/soirees/{s.id}/image/logo").content == image()
    neuf = image((0, 0, 200), "JPEG")
    assert client.put("/api/logos-editions", content=paquet(**{"ESC-2027.JPG": neuf})).json()["recus"] == 1
    assert {p.name for p in dossier.iterdir()} == {"esc-2027.jpg", "junior-2012.png"}
    assert client.delete("/api/logos-editions").json() == {"retires": 2}
    assert client.get(f"/api/soirees/{s.id}/image/logo").status_code == 200                    # celui de la soirée reste


def test_les_logos_voyagent_avec_la_configuration(client):
    Soiree(client, n=3)
    client.put("/api/logos-editions", content=paquet(**{"esc-1985.png": image(), "asia-2026.jpg": image(sorte="JPEG")}))
    zipe = client.get("/api/configuration/export").content
    assert {"logos/esc-1985.png", "logos/asia-2026.jpg"} <= set(zipfile.ZipFile(io.BytesIO(zipe)).namelist())
    client.delete("/api/logos-editions")
    client.put("/api/logos-editions", content=paquet(**{"esc-1985.webp": image((1, 2, 3), "WEBP"), "junior-2012.png": image()}))
    vu = client.post("/api/configuration/import", content=zipe).json()
    assert {f["nom"]: f["etat"] for f in vu["fichiers"] if f["sorte"] == "logos"} == {"esc-1985": "remplace", "asia-2026": "nouveau"}
    r = client.post(f"/api/configuration/import/{vu['jeton']}", json={}).json()
    assert r["erreurs"] == [] and "logos/esc-1985.png" in r["fichiers"]
    assert {p.name for p in (main.cfg().data / "logos").iterdir()} == {"esc-1985.png", "asia-2026.jpg", "junior-2012.png"}
    assert (main.cfg().data / "logos/esc-1985.png").read_bytes() == image()


@pytest.mark.parametrize("nom, contenu", [("logos/esc-1985.png", b"pas une image"), ("logos/../esc-1985.png", image()), ("logos/autre.png", image())])
def test_un_logo_douteux_refuse_tout_l_import(client, nom, contenu):
    Soiree(client, n=3)
    zipe = paquet(**{"configuration.json": json.dumps({"appli": main.APPLI, "reglages": {}}), nom: contenu})
    assert client.post("/api/configuration/import", content=zipe).status_code == 415 and not (main.cfg().data / "logos").exists()


def test_un_mauvais_fichier_de_logos(client):
    Soiree(client, n=3)
    assert client.put("/api/logos-editions", content=b"rien").status_code == 415
    assert client.put("/api/logos-editions", content=paquet(**{"photo.png": image()})).status_code == 422


def test_les_logos_demandent_la_connexion(client):
    assert client.get("/api/logos-editions").status_code == 401 and client.put("/api/logos-editions", content=b"x").status_code == 401
    assert client.post("/api/soirees/1/logo-edition").status_code == 401


@pytest.mark.parametrize("concours, famille", [("eurovision", "esc"), ("eurovision junior", "junior"), ("junior eurovision", "junior"), ("eurovision asie", "asia"),
                                               ("intervision", "intervision"), ("concours du village", "")])
def test_la_famille_d_un_concours(concours, famille):
    assert logos.famille(concours) == famille
