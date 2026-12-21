"""1.33.3, partie serveur : le titre du générique sur trois lignes et la plaque sous un logo détouré illisible.
Logos inventés, générés ici ; aucun réseau."""
from __future__ import annotations

import io

from PIL import Image, ImageDraw

from app import ecran, main
from tests.conftest import connecter


def png(couleur, fond=(0, 0, 0, 0)) -> bytes:
    """Un logo de 120 × 80 : un disque et une barre `couleur` sur fond `fond` (transparent par défaut)."""
    im = Image.new("RGBA", (120, 80), fond)
    d = ImageDraw.Draw(im)
    d.ellipse((10, 10, 70, 70), fill=couleur)
    d.rectangle((75, 30, 110, 50), fill=couleur)
    t = io.BytesIO()
    im.save(t, "PNG")
    return t.getvalue()


def nouvelle(client, **champs):
    connecter(client)
    corps = {"concours": "Eurovision", "annee": 2014, "emission": "finale", "ville": "Copenhagen", **champs}
    return client.post("/api/soirees", json=corps).json()["id"]


def test_titre_sur_trois_lignes(client):
    sid = nouvelle(client, nom="")
    d = client.get(f"/api/soirees/{sid}/ouverture").json()
    assert d["nom"] == "Eurovision Copenhagen 2014, finale"            # le nom reste celui des autres écrans
    assert d["titre_lignes"] == ["Eurovision Song Contest", "Copenhagen 2014", "Finale"]


def test_une_partie_manque_la_ligne_disparait(client):
    connecter(client)
    sans_ville = client.post("/api/soirees", json={"concours": "Eurovision", "annee": 2014, "emission": "finale"}).json()["id"]
    assert client.get(f"/api/soirees/{sans_ville}/ouverture").json()["titre_lignes"] == ["Eurovision Song Contest", "2014", "Finale"]
    unique = client.post("/api/soirees", json={"concours": "Eurovision Asia", "annee": 2026, "emission": "unique",
                                               "ville": "Bangkok"}).json()["id"]
    assert client.get(f"/api/soirees/{unique}/ouverture").json()["titre_lignes"] == ["Eurovision Asia", "Bangkok 2026"]
    demi = client.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "demi1"}).json()["id"]
    assert client.get(f"/api/soirees/{demi}/ouverture").json()["titre_lignes"][-1] == "Première demi-finale"


def test_titre_ecrit_par_l_hote_reste_tel_quel(client):
    sid = nouvelle(client, nom="Soirée des copains")
    d = client.get(f"/api/soirees/{sid}/ouverture").json()
    assert d["titre_lignes"] == ["Soirée des copains"] and d["nom"] == "Soirée des copains"


def test_le_film_change_avec_le_titre_ou_la_plaque(client):
    sid = nouvelle(client, nom="")
    avant = client.get(f"/api/soirees/{sid}/ouverture").json()["empreinte"]
    assert client.put(f"/api/soirees/{sid}/image/logo", content=png((0, 0, 0, 255))).status_code == 200
    assert client.get(f"/api/soirees/{sid}/ouverture").json()["empreinte"] != avant


def test_plaque_sous_un_logo_noir_detoure(client):
    sid = nouvelle(client)
    r = client.put(f"/api/soirees/{sid}/image/logo", content=png((0, 0, 0, 255)))
    assert r.status_code == 200
    plaque = r.json()["images"]["logo_plaque"]
    assert plaque.startswith("#") and len(plaque) == 7
    rvb = tuple(int(plaque[i:i + 2], 16) for i in (1, 3, 5))
    assert ecran.contraste(rvb, (0, 0, 0)) >= 4.5                      # lisible : logo noir sur plaque claire
    # gardée, rendue partout où l'image est connue : soirée, ouverture, téléphone des invités
    assert client.get(f"/api/soirees/{sid}").json()["images"]["logo_plaque"] == plaque
    o = client.get(f"/api/soirees/{sid}/ouverture").json()
    assert o["logo_plaque"] == plaque and o["logo"]
    jeton = client.get(f"/api/soirees/{sid}").json()["jeton_invite"]
    client.cookies.clear()
    assert client.get(f"/invite/{jeton}/api/etat").json()["images"]["logo_plaque"] == plaque
    connecter(client)
    # retiré : plus de plaque
    assert client.delete(f"/api/soirees/{sid}/image/logo").status_code == 200
    assert client.get(f"/api/soirees/{sid}").json()["images"]["logo_plaque"] == ""


def test_pas_de_plaque_pour_un_logo_deja_lisible(client):
    sid = nouvelle(client)
    coloree = client.put(f"/api/soirees/{sid}/image/logo", content=png((240, 120, 40, 255)))
    assert coloree.json()["images"]["logo_plaque"] == ""
    assert client.get(f"/api/soirees/{sid}/ouverture").json()["logo_plaque"] == ""
    blanc = client.put(f"/api/soirees/{sid}/image/logo", content=png((255, 255, 255, 255)))
    assert blanc.json()["images"]["logo_plaque"] == ""
    # un logo sans transparence : son fond fait partie du logo, même noir
    plein = client.put(f"/api/soirees/{sid}/image/logo", content=png((255, 255, 255, 255), fond=(0, 0, 0, 255)))
    assert plein.json()["images"]["logo_plaque"] == ""


def test_plaque_sombre_pour_un_logo_clair_et_bleu_nuit(client, tmp_path):
    # un bleu nuit (presque noir) : plaque claire ; mesure directe sur fichier
    f = tmp_path / "nuit.png"
    f.write_bytes(png((20, 24, 70, 255)))
    plaque = ecran.plaque_logo(f)
    rvb = tuple(int(plaque[i:i + 2], 16) for i in (1, 3, 5))
    assert sum(rvb) > 600 and ecran.contraste(rvb, (20, 24, 70)) >= 4.5


def test_logo_depose_avant_la_1_33_3_recoit_sa_plaque_au_demarrage(client):
    sid = nouvelle(client)
    client.put(f"/api/soirees/{sid}/image/logo", content=png((0, 0, 0, 255)))
    import sqlite3
    cx = sqlite3.connect(main.cfg().data / "douze-points.db")
    cx.execute("UPDATE soiree SET logo_plaque=NULL")
    cx.commit()
    cx.close()
    main._plaques_en_retard()
    assert client.get(f"/api/soirees/{sid}").json()["images"]["logo_plaque"].startswith("#")
