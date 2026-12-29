"""1.69.1 : Réglages › « Un habillage » : l'arrivée gardée par habillage, et les trois essais joués avec l'habillage choisi. Une photo lente ne
retient plus les écrans dessinés à plat : « Stop voting now! », le jury et ceux qui ont mis 12 points sont là."""
import json

from tests.conftest import PRENOMS
from tests.test_ecrans import FAUX_AUDIO, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer, wav_long  # noqa: F401
from tests.test_ecrans_habillages_151 import AUTRES, Grande
from tests.test_ecrans_hymne_128 import wav_de_demo

TEMPS = {"jury": 6000, "public": 12000, "revelation": 30000, "remontee": 39000, "victoire": 48000, "podium": 54000, "fin": 60000}


def test_un_habillage_et_ses_essais(serveur, navigateur, api):  # noqa: F811
    assert api.put("/api/sons/devoilement", content=wav_long(61)).status_code == 200
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"devoilement_reperes": TEMPS, "arrivees": None, "ouverture_style": "hymne"}).status_code == 200
    s = Grande(api)
    assert api.post(f"/api/soirees/{s.id}/ouvrir").status_code == 200
    n = len(s.chansons)
    for k, x in enumerate((*PRENOMS, *AUTRES)):
        s.noter(x, {i: ((i * (k + 3)) % 41) / 2 for i in range(1, n + 1)})
    assert all(s.envoyer(x).status_code == 200 for x in (*PRENOMS, *AUTRES))
    assert api.post(f"/api/soirees/{s.id}/devoiler", json={"forcer": True}).status_code == 200
    api.post(f"/api/soirees/{s.id}/terminer")
    e = Ecran(navigateur, {"width": 1600, "height": 900})
    e.contexte.add_init_script(FAUX_AUDIO)
    p = e.page
    try:
        entrer(p, serveur + "/#/reglages")
        bloc = p.locator("[data-par-habillage]")
        quel = p.locator("[data-quel-habillage]")
        quel.locator("option[value='lot-et-garonne']").wait_for(state="attached")
        quel.select_option("")
        assert bloc.locator("[data-carte-arrivee]").count() == 7                                       # Cœurs : pas d'arrivée à lui
        bloc.locator("[data-carte-arrivee=metal] input").check()
        bloc.locator("[data-enregistrer-bloc=arrivee]").click()
        bloc.get_by_text("Enregistré.", exact=True).wait_for()
        quel.select_option("lot-et-garonne")
        assert bloc.locator("[data-carte-arrivee=decor] input").is_checked()
        assert json.loads(api.get("/api/reglages").json()["reglages"]["arrivees"]) == {"": "metal"}
        e.verifier("1691-reglages")
        # l'arrivée : la sienne, puis un sachet, sans rien enregistrer
        p.get_by_role("button", name="Essayer l'arrivée").click()
        p.locator('[data-spectacle="arrivee"].pret[data-moment="0"]').wait_for(timeout=15000)
        p.wait_for_timeout(5000)
        e.verifier("1691-essai-arrivee")
        p.locator("[data-spectacle]").wait_for(state="detached", timeout=20000)
        bloc.locator("[data-carte-arrivee=coeur] input").check()
        p.get_by_role("button", name="Essayer l'arrivée").click()
        p.locator("[data-sachet]").wait_for(timeout=9000)
        p.locator("[data-sachet]").wait_for(state="detached", timeout=20000)
        # l'ouverture, avec des invités inventés
        p.evaluate("() => { const t0 = performance.now(); window.__DOUZE_POINTS_HYMNE_FIGE = (d) => d.titre + Math.min(2600, performance.now() - t0) }")
        p.locator("[data-essayer-ouverture]").click()
        p.locator("[data-hymne]:not([data-hymne='chargement'])").wait_for(timeout=30000)
        p.wait_for_timeout(5000)
        e.verifier("1691-essai-ouverture")
        p.keyboard.press("Escape")
        p.reload()
        quel.locator("option[value='lot-et-garonne']").wait_for(state="attached")
        quel.select_option("lot-et-garonne")
        # le dévoilement d'une soirée en Cœurs, joué en Lot-et-Garonne ; un portrait ne répond jamais
        p.route(f"**/invites/{s.part[PRENOMS[1]]}/portrait*", lambda r: None)
        p.get_by_label("Soirée finie à rejouer").select_option(str(s.id))
        p.locator("[data-essayer-devoilement]").click()
        for m, nom, attente in ((5, "stop", 1500), (6, "jury", 3500), (7, "public", 2600), (9, "remontee", 5000), (11, "podium", 2000)):
            p.locator(f'[data-spectacle="devoilement"].pret[data-moment="{m}"]').wait_for(timeout=4500 if m == 5 else 40000)
            p.wait_for_timeout(attente)
            e.verifier(f"1691-essai-{nom}")
        p.locator('[data-spectacle="jumeaux"].pret[data-moment="19"]').wait_for(timeout=40000)            # « Tout le monde debout ! », dans le même dessin
        p.get_by_role("button", name="Fermer").click()
        p.locator("[data-essayer-devoilement]").wait_for()
        assert api.get(f"/api/soirees/{s.id}").json()["habillage"] is None
    finally:
        print(e.erreurs)
        e.contexte.close()
        api.put("/api/reglages", json={"arrivees": ""})


def test_les_arrivees_gardees(api):
    mettre = lambda v: api.put("/api/reglages", json={"arrivees": v})            # noqa: E731
    assert mettre({"lot-et-garonne": "decor"}).status_code == 200 and mettre({"": "coeur"}).status_code == 200
    assert json.loads(api.get("/api/reglages").json()["reglages"]["arrivees"]) == {"": "coeur", "lot-et-garonne": "decor"}
    assert mettre('{"2024":"photo"}').json()["reglages"]["arrivees"] == '{"2024":"photo"}'               # une sauvegarde remplace tout
    for faux in ({"x": "autre"}, {"X Y": "photo"}, [], "{", 3):
        assert mettre(faux).status_code == 400, faux
    assert mettre("").json()["reglages"]["arrivees"] == ""
    assert api.post("/api/devoilement/essai/99999", json={"habillage": "coeurs"}).status_code == 404
    assert api.get("/api/ouverture/essai?habillage=inconnu").status_code == 422
    d = api.get("/api/ouverture/essai?habillage=lot-et-garonne").json()
    assert d["habillage"]["id"] == "lot-et-garonne" and d["douze"]["id"] == "lot-et-garonne"
