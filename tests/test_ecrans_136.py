"""1.38.0 : le logo Jury (or) ou Public (argent) au dos de la carte qui sort (1.36 : sur le sachet) ; la carte reste or
pour le jury."""
import pytest

from tests.test_ecrans import FAUX_AUDIO, MOT_DE_PASSE, PAYSAGE, PC, Ecran, navigateur, serveur  # noqa: F401

# l'animation est figée à l'instant voulu (ms) : la mesure ne dépend pas de la vitesse de la machine
FIGER = """(t) => document.querySelector('[data-sachet]').getAnimations({ subtree: true })
  .forEach((a) => { a.pause(); a.currentTime = t })"""


@pytest.mark.parametrize("taille, nom", [(PC, "pc"), (PAYSAGE, "paysage")])
def test_logo_du_role_au_dos_de_la_carte(serveur, navigateur, taille, nom):  # noqa: F811
    ecran = Ecran(navigateur, PC)
    ecran.contexte.add_init_script(FAUX_AUDIO)
    p = ecran.page
    p.goto(serveur)
    p.get_by_role("button", name="Passer l'ouverture").click()
    p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    p.get_by_role("button", name="Se connecter").click()
    p.get_by_role("link", name="Réglages").wait_for()
    p.goto(serveur + "/#/habillage/decors")                        # 1.82 : l'arrivée est dans Habillage
    essayer = p.get_by_role("button", name="Essayer l'arrivée")
    essayer.wait_for()
    p.set_viewport_size(taille)
    for modele in ("photo", "collection", "coeur", "metal"):       # 1.50 : la carte choisie, sans avoir à enregistrer
        p.locator("[data-carte-arrivee]").select_option(modele)
        for role, mot in (("public", "Public"), ("jury", "Jury")):       # un essai sur deux en jury
            essayer.click()
            logo = p.locator("[data-logo-role]")
            logo.wait_for(state="attached")
            assert logo.count() == 1 and logo.get_attribute("data-logo-role") == role
            assert p.locator(".paquet [data-logo-role]").count() == 0    # plus rien sur les sachets
            p.evaluate(FIGER, 3250)
            ecran.verifier(f"{nom}-138-{modele}-sachet-{role}")
            p.evaluate(FIGER, 6240)                                      # la carte est de dos, à plat
            assert p.locator("[data-carte='Camille']").evaluate("e => getComputedStyle(e).opacity") == "1"
            b, d, t = (p.locator(f"[data-carte='Camille'] {x}").bounding_box() for x in ("[data-logo-role]", ".dos", ".logo-dos svg"))
            assert b["x"] >= d["x"] and b["x"] + b["width"] <= d["x"] + d["width"]
            assert t["y"] + t["height"] <= b["y"] + 2 and b["y"] + b["height"] <= d["y"] + d["height"]
            ecran.verifier(f"{nom}-138-{modele}-dos-{role}")
            p.evaluate(FIGER, 9000)
            assert p.locator("[data-carte='Camille']").get_attribute("data-role") == role
            cadre = p.locator("[data-carte='Camille'] .face").evaluate("e => getComputedStyle(e).backgroundImage")
            assert p.locator("[data-carte='Camille'] .pastille").text_content() == mot
            assert ("rgb(255, 201, 60)" in cadre or "rgb(233, 187, 76)" in cadre) is (role == "jury")    # or pour le jury seulement
            ecran.verifier(f"{nom}-138-{modele}-carte-{role}")
            p.evaluate(FIGER, 9750)                                      # le cœur s'en va (ou la carte tient encore)
            ecran.verifier(f"{nom}-150-{modele}-envol-{role}")
            p.evaluate("() => document.querySelector('[data-sachet]').getAnimations({ subtree: true }).forEach((a) => a.play())")
            p.locator("[data-sachet]").wait_for(state="detached", timeout=20000)
    ecran.contexte.close()
