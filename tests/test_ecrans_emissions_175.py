"""1.75 à l'écran : un son et un mode d'emploi par émission dans les Réglages, son calage, la télé qui prend la musique de sa soirée, la
nouvelle soirée préremplie (PC et téléphone). Personnes inventées."""
import re

import pytest

from app import main
from tests.conftest import Soiree
from tests.test_catalogue_173 import ecrire
from tests.test_ecrans import PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer, wav_long  # noqa: F401
from tests.test_ecrans_catalogue_173 import github  # noqa: F401
from tests.test_emissions_175 import COL

ESPION = """window.__JOUES = []; const P = AudioBufferSourceNode.prototype, d = P.start
  P.start = function () { if (this.loop) __JOUES.push(Math.round(this.buffer.duration)); return d.apply(this, arguments) }"""


@pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)))
def test_reglages_et_calage(serveur, navigateur, api, tmp_path, taille, tactile):  # noqa: F811
    wav = tmp_path / "Hymne finale.wav"
    wav.write_bytes(wav_long(12))
    api.put("/api/reglages", json={"hymne_decalage_ms": 0, "hymne_reperes": {"titre": 4000}})
    f = Ecran(navigateur, taille, tactile=tactile)
    p = f.page
    try:
        entrer(p, serveur + "/#/reglages")
        p.locator("[data-afficher-sons]").click()
        assert p.locator("#liste-sons > li").count() in (5, 6)
        bloc = p.locator('[data-par-emission="hymne"]')
        bloc.locator("summary").click()
        assert bloc.get_by_text("Pas de fichier, et pas de repli").count() == 3
        bloc.get_by_label(re.compile("Remplacer par un fichier : .* · Finale$")).set_input_files(str(wav))
        bloc.get_by_text("Il joue avec le calage du repli").wait_for(timeout=15000)
        bloc.get_by_text("(1 déposé)").wait_for()
        bloc.scroll_into_view_if_needed()
        f.verifier(f"175-sons-{taille['width']}")
        modes = p.locator("[data-modes-emploi]")
        assert modes.locator("[data-depot-video]").count() == 4
        modes.scroll_into_view_if_needed()
        f.verifier(f"175-modes-{taille['width']}")
        p.locator("[data-ouvrir-calage]").click()
        p.locator("[data-calage-emissions]").get_by_role("link", name="Finale", exact=True).click()
        p.get_by_role("heading", name="Calage de l'hymne · Finale").wait_for()
        p.get_by_text("Calage du repli", exact=True).wait_for()
        p.wait_for_function("document.querySelector('#cal-titre')?.value === '4.00'")          # on part du calage du repli
        f.verifier(f"175-calage-{taille['width']}")
        p.locator("#cal-titre").fill("5")
        p.locator("#cal-titre").press("Tab")
        p.locator("[data-enregistrer-calage]").click()
        p.locator("[data-calage-message]").wait_for()
        r = api.get("/api/reglages").json()["reglages"]
        assert '"titre":5000' in r["hymne_reperes_finale"] and r["hymne_reperes"] == '{"titre":4000}'
        p.locator("[data-calage-emissions]").get_by_role("link", name="Seconde demi-finale").click()
        p.locator("[data-calage-sans-fichier]").wait_for()
        f.verifier(f"175-calage-sans-{taille['width']}")
    finally:
        f.contexte.close()
        api.delete("/api/sons/hymne_finale")
        api.put("/api/reglages", json={"hymne_reperes": "", "hymne_reperes_finale": ""})


def test_la_tele_joue_la_musique_de_sa_soiree(serveur, navigateur, api):  # noqa: F811
    assert api.put("/api/sons/attente", content=wav_long(20)).status_code == 200
    assert api.put("/api/sons/attente_demi1", content=wav_long(33)).status_code == 200
    a, b = Soiree(api, n=3), Soiree(api, n=3)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission='demi1' WHERE id=?", (a.id,))
        cx.execute("UPDATE soiree SET emission='finale' WHERE id=?", (b.id,))
    f = Ecran(navigateur, {"width": 1280, "height": 720})
    f.contexte.add_init_script(ESPION)
    p = f.page
    try:
        api.post("/api/tele", json={"action": "afficher", "ecran": "accueil", "soiree_id": a.id})
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        p.wait_for_function("window.__JOUES.length > 0", timeout=20000)
        assert p.evaluate("window.__JOUES") == [33], "jamais le repli, ni le son de l'appli, avant elle"
        api.post("/api/tele", json={"action": "afficher", "ecran": "accueil", "soiree_id": b.id})
        p.wait_for_function("window.__JOUES.at(-1) === 20", timeout=20000)
        f.verifier("175-tele")
    finally:
        f.contexte.close()
        api.delete("/api/sons/attente")
        api.delete("/api/sons/attente_demi1")


@pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)))
def test_nouvelle_soiree_preremplie(serveur, navigateur, api, github, taille, tactile):  # noqa: F811
    lignes = [{"year": a, "status": "held", "host_country_id": "se", "host_city": "Malmö", "final_date": f"{a}-05-10"} for a in range(1956, 2026)]
    lignes.append({"year": 2031, "status": "held", "host_country_id": "at", "host_city": "Vienna", "sf1_date": "2031-05-12", "final_date": "2031-05-16"})
    github.fichiers["contestInfo.csv"] = ecrire(lignes, COL)
    f = Ecran(navigateur, taille, tactile=tactile)
    p = f.page
    try:
        entrer(p, serveur + "/#/soirees")
        form = p.locator("[data-nouvelle-soiree]")
        bouton = p.get_by_role("button", name=re.compile("[Nn]ouvelle soirée"))
        form.or_(bouton).first.wait_for()
        if not form.count():
            bouton.first.click()
        form.wait_for()
        ville, jour = form.get_by_label("Ville du concours"), form.get_by_label("Date de la soirée")
        form.get_by_role("spinbutton", name="Année").fill("2031")
        p.wait_for_function("document.querySelector('[data-date-edition]')?.textContent.includes('a lieu le')", timeout=10000)
        assert ville.input_value() == "Vienne" and jour.input_value() == "2031-05-16"
        assert form.locator("[data-pays-hote]").get_attribute("data-pays-hote") == "AT"
        f.verifier(f"175-preremplie-{taille['width']}")
        form.locator("select").nth(1).select_option("demi1")
        p.wait_for_function("document.querySelector('[data-nouvelle-soiree] input[type=date]').value === '2031-05-12'")
        # une édition passée : la ville, mais pas sa date pour une soirée à venir
        form.locator("select").nth(1).select_option("finale")
        form.get_by_role("spinbutton", name="Année").fill("2024")
        p.wait_for_function("document.querySelector('[data-date-edition]')?.textContent.includes('a eu lieu')", timeout=10000)
        assert ville.input_value().startswith("Malm") and jour.input_value() == ""
        # ce que l'hôte a tapé reste
        ville.fill("Ma ville")
        form.get_by_role("spinbutton", name="Année").fill("2031")
        p.wait_for_function("document.querySelector('[data-date-edition]')?.textContent.includes('a lieu le')", timeout=10000)
        assert ville.input_value() == "Ma ville" and jour.input_value() == "2031-05-16"
    finally:
        f.contexte.close()
