"""1.55 à l'écran : la ville choisit le pays hôte ; son drapeau passe entre le nom de la soirée et le logo, même en soirée test."""
from __future__ import annotations

from datetime import date
import io

import pytest
from playwright.sync_api import expect
from PIL import Image

from tests.conftest import connecter
from tests.test_ecrans import FAUX_AUDIO, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401
from tests.test_ecrans_hymne_128 import wav_de_demo


@pytest.mark.parametrize("taille", [(1280, 900), (390, 844)])
def test_la_ville_choisit_le_pays(serveur, navigateur, api, taille):
    connecter(api)
    e = Ecran(navigateur, {"width": taille[0], "height": taille[1]}, tactile=taille[0] < 500)
    p = e.page
    try:
        entrer(p, serveur + "/#/soirees")
        p.wait_for_timeout(800)
        for nom in ("Toutes les soirées", "Nouvelle soirée"):                # une seule soirée : l'appli l'ouvre tout droit
            if p.get_by_role("button", name=nom).count():
                p.get_by_role("button", name=nom).click()
        ville, pays = p.get_by_label("Ville du concours"), p.get_by_label("Pays hôte")
        ville.fill("Vienna")
        expect(pays).to_have_value("AT", timeout=10000)
        ville.fill("Trifouilly")
        expect(pays).to_have_value("", timeout=10000)                                      # deviné, il s'efface avec la ville
        p.get_by_text("Ville inconnue : choisis son pays.").wait_for()
        e.verifier(f"155-inconnue-{taille[0]}")
        pays.select_option("BE")
        ville.fill("Trifouilly-les-Oies")
        expect(pays).to_have_value("BE", timeout=10000)                                    # choisi à la main, il reste
        ville.fill("malmo")
        expect(pays).to_have_value("SE", timeout=10000)
        p.get_by_role("button", name="Créer, et choisir l'habillage plus tard").click()
        p.get_by_role("button", name="Modifier la soirée").click()
        bloc = p.locator("[data-modifier-soiree]")
        assert bloc.get_by_label("Pays hôte").input_value() == "SE"
        bloc.get_by_label("Ville", exact=True).fill("Vienna")
        assert bloc.get_by_label("Pays hôte").input_value() == "AT"
        assert bloc.locator("input[maxlength=\"80\"]").input_value().startswith(f"Eurovision Vienna {date.today().year}")      # le titre fabriqué suit
        e.verifier(f"155-modifier-{taille[0]}")
        bloc.get_by_role("button", name="Enregistrer les informations").click()
        bloc.get_by_text("Informations enregistrées.").wait_for()
        assert "AT" in [x["pays_hote"] for x in api.get("/api/soirees").json()]
    finally:
        e.contexte.close()


@pytest.mark.parametrize("nom, liste", [("finale", "Suède;A;T\nAutriche;B;U\nFrance;C;V\nGrèce;D;W"), ("demi1", "Suède;A;T\nEstonie;B;U\nGrèce;D;W")])
def test_le_drapeau_de_l_hote_avant_le_logo(serveur, navigateur, api, nom, liste):
    """La soirée de Vienne, liste collée sans « Hôte », copiée en soirée test et jouée sur la télé ; et une demi-finale sans l'Autriche."""
    connecter(api)
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2026, "emission": nom, "ville": "Vienna"}).json()["id"]
    assert api.put(f"/api/soirees/{sid}/chansons", json={"texte": liste}).status_code == 200
    for x in ("Aglaé", "Barnabé"):
        api.post("/api/invites", json={"prenom": x})
    ids = [i["id"] for i in api.get("/api/invites").json()][:2]
    api.put(f"/api/soirees/{sid}/attendus", json={"invites": ids})
    test = api.post(f"/api/soirees/{sid}/test").json()["id"]
    d = api.get(f"/api/soirees/{test}/ouverture").json()
    assert [p["code"] for p in d["pays"] if p["statut"] == "hote"] == (["AT"] if nom == "finale" else []) and bool(d["hote"]) == (nom == "demi1")
    geste = lambda corps: api.post(f"/api/soirees/{test}/deroule", json=corps).status_code      # noqa: E731
    e = Ecran(navigateur, {"width": 1280, "height": 720})
    e.contexte.add_init_script(FAUX_AUDIO + "\nwindow.__DOUZE_POINTS_HYMNE_FIGE = (d) => d.impact + 1500")
    p = e.page
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        assert api.post(f"/api/soirees/{test}/ouvrir").status_code == 200
        geste({"action": "aller", "cible": "accueil"})
        p.get_by_alt_text("QR code du lien des invités").wait_for(timeout=9000)
        api.post(f"/api/soirees/{test}/test/arriver")
        p.wait_for_timeout(2500)
        for a in ("maintenant", "passer", "maintenant"):                    # 1.58 : mode d'emploi, décompte, générique
            geste({"action": a})
        p.locator("[data-hymne]:not([data-hymne='chargement'])").wait_for(state="attached", timeout=60000)
        p.wait_for_timeout(1500)
        e.verifier(f"155-hote-{nom}")
        r, v, b = Image.open(io.BytesIO(p.screenshot())).convert("RGB").resize((9, 9), Image.BOX).getpixel((1, 0))
        assert r > 50 and r > 3 * max(v, b), (r, v, b)                       # la bande rouge de l'Autriche, en haut
    finally:
        e.contexte.close()
        api.put("/api/reglages", json={"ouverture_style": "terre"})
        api.delete("/api/sons/hymne")
