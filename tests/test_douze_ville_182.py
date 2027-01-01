"""1.82 : le « 12 » d'une ville qui n'a pas le sien : dit à la création, compté dans l'habillage, fait avec ChatGPT, déposé, détouré. Images inventées."""
import io
import json

import numpy as np
import pytest
from PIL import Image

from app import douze_ville, main
from tests.conftest import Soiree, connecter

MODELE = "frontend/public/gabarits/12-gabarit.png"


def faux_12(fond=(0, 255, 0), matiere=(150, 70, 40), ext="PNG"):
    """Ce que rend ChatGPT : le modèle dans une matière, sur un fond presque uni, un peu plus petit et décalé."""
    a = np.asarray(Image.open(MODELE).convert("RGB")).astype(float)
    k = ((a[..., 0]) / 255)[..., None]
    bruit = np.random.default_rng(3).normal(0, 4, a.shape)
    im = Image.fromarray(np.clip(k * np.array(matiere) + (1 - k) * np.array(fond) + bruit, 0, 255).astype("uint8"))
    plan = Image.new("RGB", (1536, 1024), fond)
    plan.paste(im.resize((1229, 819)), (100, 60))
    b = io.BytesIO()
    plan.save(b, ext)
    return b.getvalue()


@pytest.mark.parametrize("fond", ((0, 255, 0), (255, 0, 255)))
def test_le_fond_s_en_va(tmp_path, fond):
    douze_ville.ranger(tmp_path, "lille", "Lille", faux_12(fond, ext="JPEG"), "Des briques.")
    im = Image.open(tmp_path / "douze/lille.webp").convert("RGBA")
    a, ref = np.asarray(im).astype(int), np.asarray(Image.open("frontend/public/douze/paris.webp").convert("RGBA"))[..., 3] > 127
    assert im.size == (1100, 663) and Image.open(tmp_path / "douze/lille-petit.webp").size == (300, 181)
    plein = a[..., 3] > 127
    assert (plein & ref).sum() / (plein | ref).sum() > 0.88, "à la même place que les autres"
    assert a[0, 0, 3] == 0 and a[330, 490, 3] == 0, "le coin, et l'espace entre le 1 et le 2"
    bord = a[(a[..., 3] > 30)]
    assert (np.abs(bord[:, :3] - np.array((150, 70, 40))).max(axis=1) > 90).mean() < 0.01, "aucun liseré de la couleur du fond"
    assert douze_ville.trouver(tmp_path, "lille")["pourquoi"] == "Des briques."


def test_une_image_qui_ne_va_pas(tmp_path):
    def image(f):
        b = io.BytesIO()
        f.save(b, "PNG")
        return b.getvalue()
    for octets, mot in ((b"rien", "ne se lit pas"), (image(Image.new("RGB", (900, 600), (200, 200, 200))), "ni vert ni magenta"), (image(Image.new("RGB", (900, 600), (0, 255, 0))), "pas le « 12 »")):
        with pytest.raises(douze_ville.ImageRefusee, match=mot):
            douze_ville.ranger(tmp_path, "lille", "Lille", octets)
    assert douze_ville.trouver(tmp_path, "lille") is None and douze_ville.trouver(tmp_path, "../x") is None


def test_de_la_creation_au_depot(client):
    connecter(client)
    lire = lambda **q: client.get("/api/douze", params=q).json()  # noqa: E731
    r = lire(ville="Lille", pays_hote="FR", concours="Eurovision", annee=2027)
    assert r["douze"] == {"id": "paris", "ville": "Lille", "de": "Paris"} and r["manque"] == {"cle": "lille", "ville": "Lille", "pays": "FR", "de": "Paris"}
    assert lire(ville="Burgas", pays_hote="BG", concours="Eurovision", annee=2027)["manque"] is None
    assert lire(ville="", pays_hote="FR")["manque"] is None and lire(ville="Trifouilly")["manque"]["de"] == ""
    # la soirée : un manque de plus, le même dans la télécommande
    s = Soiree(client, n=2, ouvrir=False)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET ville='Lille', pays_hote='FR', emission='finale', annee=2027, concours='Eurovision' WHERE id=?", (s.id,))
    finale = lambda: next(x for x in client.get("/api/emissions").json()["emissions"] if x["cle"] == "finale")  # noqa: E731
    compte = lambda: client.get(f"/api/soirees/{s.id}/deroule").json()["habillage_emission"]["manques"]  # noqa: E731
    f = finale()
    assert f["manques"] == compte() == 8 and f["decor"]["douze"]["manque"]["cle"] == "lille"
    texte = client.get("/api/douze/lille/demande", params={"ville": "Lille", "pays": "France"}).json()["texte"]
    assert "Lille (France)" in texte and "12-gabarit.png" in texte and "lille.png" in texte and "#00FF00" in texte and "Cherche sur le web" in texte
    # une image refusée ne change rien ; la bonne prend sa place
    assert client.put("/api/douze/lille", params={"ville": "Lille"}, content=b"rien").status_code == 415 and finale()["manques"] == 8
    assert client.put("/api/douze/autre", params={"ville": "Lille"}, content=faux_12()).status_code == 404
    r = client.put("/api/douze/lille", params={"ville": "Lille", "pourquoi": "Des briques des Flandres."}, content=faux_12())
    d = r.json()["douze"]
    assert r.status_code == 200 and d["id"].startswith("v-lille-") and d["ville"] == "Lille"
    assert finale()["manques"] == compte() == 7 and finale()["decor"]["douze"]["montre"] == d
    assert main._pourquoi_12(d["id"]) == "Des briques des Flandres." and "« 12 » de Lille déposé" in json.dumps(client.get("/api/journal").json(), ensure_ascii=False)
    # les invités voient l'image sans être connectés ; eux ne déposent rien
    client.cookies.clear()
    for n in (d["id"], d["id"] + "-petit"):
        assert client.get(f"/douze/{n}.webp").headers["content-type"] == "image/webp", n
    assert client.get("/douze/v-nantes-1.webp").status_code == 404
    assert client.put("/api/douze/lille", params={"ville": "Lille"}, content=faux_12()).status_code == 401
    connecter(client)
    assert client.delete("/api/douze/lille").status_code == 200 and finale()["manques"] == 8


def test_le_12_voyage_avec_la_configuration(client):
    connecter(client)
    assert client.put("/api/douze/lille", params={"ville": "Lille", "pourquoi": "Des briques."}, content=faux_12()).status_code == 200
    zip_ = client.get("/api/configuration/export").content
    client.delete("/api/douze/lille")
    r = client.post("/api/configuration/import", content=zip_)
    assert r.status_code == 200 and [(f["sorte"], f["nom"], f["etat"]) for f in r.json()["fichiers"]] == [("douze", "lille", "nouveau")], r.text
    assert client.post(f"/api/configuration/import/{r.json()['jeton']}").json()["erreurs"] == []
    assert douze_ville.trouver(main.cfg().data, "lille")["pourquoi"] == "Des briques."


def test_un_12_abime_n_arrete_pas_l_import(client):
    import zipfile
    connecter(client)
    assert client.put("/api/douze/lille", params={"ville": "Lille"}, content=faux_12()).status_code == 200
    avant, apres = zipfile.ZipFile(io.BytesIO(client.get("/api/configuration/export").content)), io.BytesIO()
    with zipfile.ZipFile(apres, "w") as z:
        for n in avant.namelist():
            z.writestr(n, b"RIFF0000WEBPabime" if n == "douze/lille.webp" else avant.read(n))
    client.delete("/api/douze/lille")
    r = client.post("/api/configuration/import", content=apres.getvalue()).json()
    r = client.post(f"/api/configuration/import/{r['jeton']}")
    assert r.status_code == 200 and len(r.json()["erreurs"]) == 1 and "ne se lit pas" in r.json()["erreurs"][0]


def test_la_fiche_abimee_ou_partie(client):
    connecter(client)
    assert client.put("/api/douze/lille", params={"ville": "Lille"}, content=faux_12()).status_code == 200
    fiche = main.cfg().data / "douze" / "lille.json"
    fiche.write_text("[]")
    assert douze_ville.trouver(main.cfg().data, "lille")["ville"] == "lille"
    fiche.unlink()
    assert douze_ville.tous(main.cfg().data) == ["lille"] and [n for n, _ in main._fichiers_config() if "douze" in n] == ["douze/lille.webp"]


def test_une_autre_ecriture_de_la_ville(client):
    connecter(client)
    assert client.put("/api/douze/gent", params={"ville": "Gent"}, content=faux_12()).status_code == 200
    assert main._douze_depose("gand")["id"].startswith("v-gent-")
    assert client.put("/api/douze/gent", params={"ville": "Gand"}, content=faux_12()).status_code == 200


def test_les_autres_villes_ont_leur_place(client):
    """Une émission unique à Lille, sans place dans les trois émissions : son « 12 » à faire se voit quand même dans l'onglet."""
    connecter(client)
    s = Soiree(client, n=2, ouvrir=False)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET ville='Lille', pays_hote='FR', emission='unique', annee=2027, concours='Eurovision' WHERE id=?", (s.id,))
    villes = lambda: [v["douze"]["manque"]["cle"] for v in client.get("/api/emissions").json()["villes"]]  # noqa: E731
    assert villes() == ["lille"]
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission='finale' WHERE id=?", (s.id,))
    assert villes() == []


def test_le_logo_officiel_a_cote_du_12(client):
    connecter(client)
    lire = lambda: client.get("/api/douze", params={"ville": "Lille", "pays_hote": "FR", "concours": "Eurovision", "annee": 2027}).json()["logo"]  # noqa: E731
    assert lire() == {"cle": "esc-2027", "version": ""} and client.get("/api/douze", params={"concours": "Soirée karaoké", "annee": 2027}).json()["logo"] is None
    assert client.get("/api/logos-editions/esc-2027").status_code == 404
    assert client.put("/api/logos-editions/esc-2027", content=b"<svg/>").status_code == 415
    for faux in ("esc-3027", "ESC-2027", "..%2Fx", "autre-2027"):
        assert client.put(f"/api/logos-editions/{faux}", content=faux_12()).status_code in (404, 405), faux
    assert client.put("/api/logos-editions/esc-2027", content=faux_12()).status_code == 200
    assert lire()["version"] and client.get("/api/logos-editions/esc-2027").headers["content-type"] == "image/png"
    client.cookies.clear()
    assert client.get("/api/logos-editions/esc-2027").status_code == client.put("/api/logos-editions/esc-2027", content=faux_12()).status_code == 401


def test_le_logo_officiel_se_pose_tout_seul(client):
    connecter(client)
    creer = lambda annee: client.post("/api/soirees", json={"concours": "Eurovision", "annee": annee, "emission": "finale", "ville": "Lille"}).json()["id"]  # noqa: E731
    logo = lambda i: client.get(f"/api/soirees/{i}").json()["images"]["logo"]  # noqa: E731
    a, autre = creer(2027), creer(2026)
    assert not logo(a)
    client.put("/api/logos-editions/esc-2027", content=faux_12())
    assert (mis := logo(a)) and not logo(autre), "la soirée en préparation le prend, pas celle d'une autre édition"
    client.put("/api/logos-editions/esc-2027", content=faux_12(matiere=(10, 20, 90)))
    assert logo(a) == mis, "un logo déjà là reste"
    assert logo(creer(2027))
