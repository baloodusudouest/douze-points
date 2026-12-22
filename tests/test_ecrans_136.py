"""1.36.0 : le logo Jury (or) ou Public (argent) sur le sachet, posé avant la déchirure ; la carte reste or pour le jury."""
import pytest

from tests.test_ecrans import FAUX_AUDIO, MOT_DE_PASSE, PAYSAGE, PC, Ecran, navigateur, serveur  # noqa: F401

# l'animation est figée à l'instant voulu (ms) : la mesure ne dépend pas de la vitesse de la machine
FIGER = """(t) => document.querySelector('[data-sachet]').getAnimations({ subtree: true })
  .forEach((a) => { a.pause(); a.currentTime = t })"""
OPACITE = "() => Number(getComputedStyle(document.querySelector('.roles')).opacity)"


@pytest.mark.parametrize("taille, nom", [(PC, "pc"), (PAYSAGE, "paysage")])
def test_logo_du_role_sur_le_sachet(serveur, navigateur, taille, nom):  # noqa: F811
    ecran = Ecran(navigateur, PC)
    ecran.contexte.add_init_script(FAUX_AUDIO)
    p = ecran.page
    p.goto(serveur)
    p.get_by_role("button", name="Passer l'ouverture").click()
    p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    p.get_by_role("button", name="Se connecter").click()
    p.get_by_role("link", name="Réglages").click()
    essayer = p.get_by_role("button", name="Essayer l'arrivée")
    essayer.wait_for()
    p.set_viewport_size(taille)
    for role, mot in (("public", "Public"), ("jury", "Jury")):       # un essai sur deux en jury
        essayer.click()
        logo = p.locator("[data-logo-role]")
        logo.wait_for(state="attached")
        assert logo.count() == 1 and logo.get_attribute("data-logo-role") == role
        assert logo.inner_text().strip() == mot
        p.evaluate(FIGER, 2300)
        assert p.evaluate(OPACITE) == 0                              # la bande file encore : rien
        p.evaluate(FIGER, 3250)                                      # la déchirure commence à 3,43 s
        assert p.evaluate(OPACITE) == 1
        assert p.locator(".languette").evaluate("e => getComputedStyle(e).opacity") == "0"
        b, s = logo.bounding_box(), p.locator(".paquet.milieu .alu").bounding_box()
        assert b["x"] >= s["x"] and b["x"] + b["width"] <= s["x"] + s["width"]
        assert b["y"] + b["height"] <= s["y"] + s["height"]
        titre = p.locator(".paquet.milieu small").bounding_box()
        assert titre["y"] + titre["height"] <= b["y"] + 1            # il ne couvre pas le nom de la soirée
        ecran.verifier(f"{nom}-136-logo-{role}")
        p.evaluate(FIGER, 9000)
        assert p.locator("[data-carte='Camille']").get_attribute("data-role") == role
        cadre = p.locator("[data-carte='Camille'] .face").evaluate("e => getComputedStyle(e).backgroundImage")
        assert ("rgb(233, 187, 76)" in cadre) is (role == "jury")    # or pour le jury seulement
        ecran.verifier(f"{nom}-136-carte-{role}")
        p.evaluate("() => document.querySelector('[data-sachet]').getAnimations({ subtree: true }).forEach((a) => a.play())")
        p.locator("[data-sachet]").wait_for(state="detached", timeout=20000)
    ecran.contexte.close()
