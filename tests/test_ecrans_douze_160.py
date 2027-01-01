"""1.62 à l'écran : le « 12 » de la ville hôte, dans le générique, à la télé, sur les cartes et sur les téléphones."""
from __future__ import annotations

import io

from PIL import Image

import pytest

from app import main
from tests.test_ecrans import FAUX_AUDIO, MOT_DE_PASSE, PC, TELEPHONE, Ecran, navigateur, serveur, wav_de_demo  # noqa: F401
from tests.test_ecrans_hymne_128 import _jpeg, soiree_finale
from tests.test_ecrans_ouverture_121 import api, lieux, ouvrir_accueil  # noqa: F401

FIGE = """
window.quand = 'montee'; window.__DOUZE_POINTS_SPECTACLE = { sans: true }
window.__DOUZE_POINTS_HYMNE_FIGE = (d) => ({ ensemble: d.invites.ensemble + 1500, montee: d.montee + 900, noir: d.noir + 900, accord: d.accord + 1600 })[window.quand]"""


def poser(sid, **champs):
    with main.base(main.cfg().data) as cx:
        cx.execute(f"UPDATE soiree SET {', '.join(f'{c}=?' for c in champs)} WHERE id=?", (*champs.values(), sid))


@pytest.mark.parametrize("nom, habillage, annee, ville", [
    ("coeurs", "", 2026, ""), ("malmo", "2024-malmo", 2024, "Malmö"), ("monde", "2023-liverpool", 2031, "Reykjavik"),
    ("photo", "2014-copenhague-photo", 2014, "Copenhague"), ("sans", "", 2031, "Trifouilly"),
    ("pierre", "2014-copenhague", 2014, "Copenhague"), ("pierre-mots", "2014-copenhague", 2014, "Copenhague")])
def test_le_generique(serveur, navigateur, api, lieux, nom, habillage, annee, ville):
    sid = soiree_finale(api)
    poser(sid, habillage=habillage or None, annee=annee, ville=ville, logo="", **({"apero": ""} if nom == "pierre-mots" else {}))
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne", "signature": "  Sur une idée d'Aglaé,  réalisation Octave "}).status_code == 200
    e = Ecran(navigateur, {"width": 1920, "height": 1080})
    e.contexte.add_init_script(FAUX_AUDIO + FIGE)
    p = e.page
    try:
        ouvrir_accueil(e, serveur, sid)
        p.locator("[data-hymne]:not([data-hymne='chargement'])").wait_for(state="attached", timeout=15000)
        for quand in ("ensemble", "montee", "noir", "accord"):
            p.evaluate("q => { window.quand = q }", quand)
            p.wait_for_timeout(500)
            e.verifier(f"160-generique-{nom}-{quand}")
            # 1.67 : les cœurs vont jusqu'au « 12 » (le coin au-dessus du « 1 » était noir) ; dans la pierre, la photo est au milieu et la couronne devant ses bords
            vue = Image.open(io.BytesIO(p.screenshot())).convert("RGB")
            if nom == "coeurs" and quand == "accord":
                coin = list(vue.crop((585, 200, 690, 270)).getdata())
                assert sum(max(c) > 150 for c in coin) / len(coin) > 0.25
            if nom == "pierre" and quand == "ensemble":
                photo = lambda x, y: all(abs(a - b) < 14 for a, b in zip(vue.getpixel((x, y)), (200, 150, 60)))  # noqa: E731
                assert photo(960, 430) and photo(400, 430) and photo(1520, 430) and not photo(360, 150) and not photo(1560, 700)
    finally:
        e.contexte.close()
        api.put("/api/reglages", json={"ouverture_style": "terre", "signature": ""})
        api.delete("/api/sons/hymne")


@pytest.mark.parametrize("nom, annee, ville", [("bakou", 2012, "Bakou"), ("longue", 2031, "Andorre-la-Vieille"), ("courte", 2010, "Oslo"),
                                               ("pretee", 1985, "Göteborg"), ("disparu", 1990, "Zagreb")])
def test_a_la_tele_et_sur_les_telephones(serveur, navigateur, api, lieux, nom, annee, ville):
    sid = soiree_finale(api)
    poser(sid, annee=annee, ville=ville, logo="", apero="")
    lue = api.get(f"/api/soirees/{sid}").json()
    with main.base(main.cfg().data) as cx:                                              # il manque quelqu'un : l'accueil reste
        g = cx.execute("SELECT id FROM participation WHERE soiree_id=? ORDER BY id", (sid,)).fetchone()["id"]
        cx.execute("DELETE FROM note WHERE participation_id=?", (g,))
        cx.execute("UPDATE participation SET jeton_telephone=NULL, arrive_le=NULL, carte_le=NULL, etat='attendu' WHERE id=?", (g,))
    e = Ecran(navigateur, {"width": 1920, "height": 1080})
    e.contexte.add_init_script(FAUX_AUDIO)
    p = e.page
    try:
        ouvrir_accueil(e, serveur, sid)
        logo = p.locator(f"img[data-douze='{lue['douze']['id']}']")
        logo.wait_for(timeout=12000)
        p.wait_for_timeout(2500)
        q, t = logo.bounding_box(), p.locator("h1").bounding_box()
        assert q["x"] >= 0 and q["y"] >= 0 and q["y"] + q["height"] <= t["y"] + 2
        e.verifier(f"160-accueil-{nom}")
        if nom == "bakou":                                                          # un invité arrive : le sachet, la carte de dos
            r = api.post(f"/invite/{lue['jeton_invite']}/api/prenom", json={"participation_id": g})
            assert api.put(f"/invite/{lue['jeton_invite']}/api/arrivee", content=_jpeg((60, 120, 200)), headers={"X-Telephone": r.json()["jeton_telephone"]}).status_code == 200
            p.locator("[data-sachet]").wait_for(timeout=9000)
            assert p.locator("[data-sachet] img[data-douze]").count() >= 1
            for k in range(9):
                p.wait_for_timeout(450)
                e.verifier(f"160-sachet-{k}")
    finally:
        e.contexte.close()
    for taille in (TELEPHONE, PC):
        f = Ecran(navigateur, taille, tactile=taille is TELEPHONE)
        t = f.page
        try:
            t.goto(f"{serveur}/invite/{lue['jeton_invite']}")
            t.locator("[data-clins]").click()
            bloc = t.locator("[data-pourquoi-douze]")
            bloc.get_by_role("heading", name="Pourquoi ce 12 ?").wait_for()
            assert bloc.locator("img").evaluate("i => i.decode().then(() => i.naturalWidth)") == 300
            t.wait_for_timeout(400)
            assert t.evaluate("document.documentElement.scrollWidth <= innerWidth")
            f.verifier(f"160-decor-{nom}-{taille['width']}")
            if taille is TELEPHONE:
                poser(sid, etat="brouillon")
                t.locator("[data-pas-commencee] svg").wait_for(timeout=9000)                       # avant le début : le « 12 » classique
                assert t.locator("[data-douze]").count() == 0
                t.wait_for_timeout(1200)
                f.verifier(f"160-attente-{nom}")
                poser(sid, etat="ouverte")
        finally:
            f.contexte.close()


def test_la_telecommande_montre_l_image_de_la_tele(serveur, navigateur, api, lieux):
    """Avec un décor en 3D, l'image envoyée par la télé ; quand elle n'en envoie plus, la page réduite, comme avant."""
    sid = soiree_finale(api)
    assert api.post("/api/tele", json={"action": "allumer", "onglet": "tele"}).status_code == 200
    f = Ecran(navigateur, TELEPHONE, tactile=True)
    t = f.page
    try:
        t.goto(f"{serveur}/#/soiree/{sid}")
        t.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
        t.get_by_role("button", name="Se connecter").click()
        t.locator("[data-ouvrir-telecommande]").click()
        t.locator("iframe[title=\"Aperçu de l'écran télé\"]").wait_for()
        for _ in range(20):                              # la première demande de la télécommande peut suivre l'affichage
            if api.get("/api/tele?onglet=tele").json()["regarde"]:
                break
            t.wait_for_timeout(250)
        assert api.get("/api/tele?onglet=tele").json()["regarde"] is True
        assert api.post("/api/tele/vue?onglet=tele", content=_jpeg((30, 90, 200))).status_code == 200
        vue = t.locator("[data-vue-tele]")
        vue.wait_for(timeout=5000)
        assert t.locator("iframe").count() == 0 and vue.evaluate("i => i.decode().then(() => i.naturalWidth > 0)")
        f.verifier("160-telecommande")
        t.locator("iframe").wait_for(timeout=12000)
    finally:
        f.contexte.close()
