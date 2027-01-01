"""1.31 à l'écran : la page « Calage de l'hymne » (ouverte depuis Réglages, retour aux Réglages, repères enregistrés),
la carte du sachet au centre des invités et les bords aux couleurs des drapeaux pendant le 12."""
from __future__ import annotations

import json

import pytest

from tests.test_ecrans import ouvrir_pave, FAUX_AUDIO, MOT_DE_PASSE, PC, Ecran, navigateur, serveur, wav_de_demo  # noqa: F401
from tests.test_ecrans_hymne_128 import TELE, soiree_finale
from tests.test_ecrans_ouverture_121 import api, lieux, ouvrir_accueil  # noqa: F401

IPHONE = {"width": 390, "height": 844}


@pytest.mark.parametrize("taille, nom", [(PC, "pc"), (IPHONE, "tel")])
def test_131_calage_depuis_les_reglages(serveur, navigateur, api, taille, nom):
    from tests.conftest import connecter
    connecter(api)
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne", "hymne_reperes": ""}).status_code == 200
    e = Ecran(navigateur, taille)
    p = e.page
    try:
        p.goto(serveur + "/#/habillage")
        p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
        p.get_by_role("button", name="Se connecter").click()
        p.locator("[data-onglet-emission='repli']").click()          # 1.75 : depuis la ligne de l'hymne
        ouvrir_pave(p, "hymne")
        lien = p.locator("[data-caler='hymne']")
        lien.scroll_into_view_if_needed()
        lien.click()
        p.locator("[data-calage]").wait_for()
        p.wait_for_function("document.querySelector('#cal-competition')?.value")          # la musique est lue, la page répond
        assert "Repères de l'appli" in p.locator("[data-calage-etat]").inner_text()
        e.verifier(f"{nom}-131-calage")
        p.locator("#cal-competition").fill("14.00")
        p.locator("#cal-competition").dispatch_event("change")
        assert "pas encore enregistrés" in p.locator("[data-calage-etat]").inner_text()
        # 1.33 (relecture) : les boutons « Ici » et « Écouter » et la frise sont de vrais éléments, qui répondent
        assert p.locator("#liste button", has_text="Ici").count() == 13 and p.locator("#mesures button").count() >= 1
        assert p.locator(".piste .drapeau").count() == 13
        assert p.locator(".piste .drapeau[data-k='competition']").evaluate("e => parseFloat(e.style.left)") > 0
        assert p.locator("#liste").evaluate("e => e.innerHTML.toLowerCase().includes('<boutonnu')") is False
        p.locator("[data-ici='competition']").click()                        # la lecture est à 0 : le repère prend 0,00
        assert p.locator("#cal-competition").input_value() == "0.00"
        p.locator("#cal-competition").fill("14.00")
        p.locator("#cal-competition").dispatch_event("change")
        p.evaluate("() => { window.__departs = []; const o = AudioBufferSourceNode.prototype.start; "
                   "AudioBufferSourceNode.prototype.start = function (...a) { window.__departs.push(a[1]); return o.apply(this, a) } }")
        p.locator("[data-ecouter='competition']").click()                    # la lecture démarre une seconde et demie avant
        p.wait_for_function("window.__departs.length >= 1", timeout=10000)   # le bouton « Écouter » a lancé le son
        p.locator("[data-enregistrer-calage]").click()
        p.locator("[data-calage-message]").filter(has_text="enregistrés").wait_for()
        assert json.loads(api.get("/api/reglages").json()["reglages"]["hymne_reperes"])["competition"] == 14000
        e.verifier(f"{nom}-131-calage-enregistre")
        p.locator("[data-retour-reglages]").click()
        p.locator("[data-onglet-emission='repli'][aria-pressed='true']").wait_for()          # 1.75 : le retour ouvre le bon onglet
        assert p.locator("[data-calage]").count() == 0
    finally:
        e.contexte.close()
        api.put("/api/reglages", json={"ouverture_style": "terre", "hymne_reperes": ""})
        api.delete("/api/sons/hymne")


@pytest.mark.parametrize("depart, attente, nom", [(61900, 700, "hymne-131-carte-du-sachet"), (95300, 900, "hymne-131-bords-des-drapeaux")])
def test_131_carte_et_bords(serveur, navigateur, api, lieux, depart, attente, nom):
    sid = soiree_finale(api)
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    tele = Ecran(navigateur, TELE)
    tele.contexte.add_init_script(FAUX_AUDIO + f"\nwindow.__DOUZE_POINTS_HYMNE_DEPART = {depart}")
    try:
        ouvrir_accueil(tele, serveur, sid)
        p = tele.page
        p.locator('[data-hymne="21"]').wait_for(state="attached", timeout=30000)
        p.wait_for_timeout(attente)
        tele.verifier(nom)
    finally:
        tele.contexte.close()
        api.put("/api/reglages", json={"ouverture_style": "terre"})
        api.delete("/api/sons/hymne")
