"""1.37.0 : le logo de l'évènement (déposé dans la soirée) sur le sachet qui s'ouvre, à la place du « 12 ». Logos inventés."""
import io

import pytest
from PIL import Image, ImageDraw

from tests.test_ecrans import FAUX_AUDIO, MOT_DE_PASSE, PAYSAGE, PC, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_136 import FIGER


def logo_invente(taille, couleur) -> bytes:
    im = Image.new("RGBA", taille, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    l, h = taille
    d.ellipse((l * .04, h * .1, l * .04 + h * .8 if l > h else l * .96, h * .9), outline=couleur, width=max(6, min(taille) // 14))
    d.rectangle((l * .5, h * .4, l * .95, h * .6), fill=couleur)
    t = io.BytesIO()
    im.save(t, "PNG")
    return t.getvalue()


LOGOS = {"clair": logo_invente((900, 300), (255, 255, 255, 255)), "sombre": logo_invente((600, 400), (8, 8, 8, 255)),
         "haut": logo_invente((300, 700), (255, 120, 200, 255))}


@pytest.mark.parametrize("taille, nom", [(PC, "pc"), (PAYSAGE, "paysage")])
def test_logo_de_l_evenement_sur_le_sachet(serveur, navigateur, taille, nom):  # noqa: F811
    ecran = Ecran(navigateur, PC)
    ecran.contexte.add_init_script(FAUX_AUDIO)
    p = ecran.page
    p.goto(serveur)
    p.get_by_role("button", name="Passer l'ouverture").click()
    p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    p.get_by_role("button", name="Se connecter").click()
    p.get_by_role("link", name="Réglages").wait_for()
    for sorte, png in (("aucun", None), *LOGOS.items()):
        r = p.request
        s = r.post(f"{serveur}/api/soirees", data={"concours": "Eurovision", "annee": 2027, "emission": "finale",
                                                   "nom": f"Eurovision Song Contest Villeneuve 2027 {sorte}"}).json()
        sid = s["id"]
        r.put(f"{serveur}/api/soirees/{sid}/chansons", data={"texte": "Pays 1\tA\tT\nPays 2\tB\tU\nPays 3\tC\tV"})
        if png:
            assert r.put(f"{serveur}/api/soirees/{sid}/image/logo", data=png).ok
        ids = [r.post(f"{serveur}/api/invites", data={"prenom": f"{x} {nom} {sorte}"}).json()["id"] for x in ("Ondine", "Prosper")]
        gens = r.put(f"{serveur}/api/soirees/{sid}/attendus", data={"invites": ids}).json()["participants"]
        assert r.post(f"{serveur}/api/soirees/{sid}/ouvrir").ok
        jeton = r.get(f"{serveur}/api/soirees/{sid}").json()["jeton_invite"]
        p.set_viewport_size(taille)
        p.goto(f"{serveur}/#/soiree/{sid}")
        p.reload()
        if p.get_by_role("button", name="Passer l'ouverture").count():
            p.get_by_role("button", name="Passer l'ouverture").click()
        p.get_by_role("button", name="Écran d'accueil").click()
        p.get_by_alt_text("QR code du lien des invités").wait_for()
        p.wait_for_timeout(1500)
        tel = r.post(f"{serveur}/invite/{jeton}/api/prenom", data={"participation_id": gens[0]["id"]}).json()["jeton_telephone"]
        assert r.put(f"{serveur}/invite/{jeton}/api/arrivee", data=b"", headers={"X-Telephone": tel}).ok
        p.locator("[data-sachet]").wait_for(timeout=8000)
        p.evaluate(FIGER, 3250)
        milieu = p.locator(".paquet.milieu")
        if not png:
            assert p.locator("[data-logo-sachet]").count() == 0 and milieu.locator(".gros12").count() == 1
        else:
            logo = p.locator("[data-logo-sachet]")
            assert p.locator(".paquet").count() == 21 == p.locator(".paquet .cartouche img").count()   # 1.37.1 : toute la bande
            assert p.locator(".paquet .gros12").count() == 0
            assert logo.count() == 1 and milieu.locator(".gros12").count() == 0
            p.wait_for_function("() => document.querySelector('[data-logo-sachet] img').naturalWidth > 0", timeout=3000)
            nat, vu = logo.locator("img").evaluate("i => [i.naturalWidth / i.naturalHeight, i.offsetWidth / i.offsetHeight]")
            assert abs(nat - vu) < 0.05 * nat                        # entier, à son format
            b, a, t = (milieu.locator(x).bounding_box() for x in (".cartouche", ".alu", "small"))
            assert b["x"] >= a["x"] and b["x"] + b["width"] <= a["x"] + a["width"]
            assert b["y"] >= a["y"] + a["height"] * 0.07             # sous la languette qui se déchire
            assert t["y"] + t["height"] <= a["y"] + a["height"] * 0.95
            assert milieu.locator("[data-logo-role]").count() == 0   # 1.38 : le rôle est au dos de la carte
            plaque = logo.evaluate("e => e.style.background")
            assert bool(plaque) is (sorte == "sombre")
        ecran.verifier(f"{nom}-137-{sorte}")
        if png:
            p.evaluate(FIGER, 2300)                                  # la bande presque arrêtée
            ecran.verifier(f"{nom}-1371-bande-{sorte}")
    # le logo ne se charge pas : retour au « 12 »
    p.evaluate("() => document.querySelector('[data-logo-sachet] img').dispatchEvent(new Event('error'))")
    p.locator(".paquet.milieu .gros12").wait_for()
    assert p.locator(".paquet .cartouche").count() == 0
    ecran.contexte.close()
