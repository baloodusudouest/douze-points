"""1.69 : l'habillage « Lot-et-Garonne », dessiné à plat, joue tous les écrans de la télé : la visite, puis l'accueil d'une vraie soirée."""
import re

import pytest

from app import main
from tests.conftest import PRENOMS, connecter
from tests.test_ecrans import FAUX_AUDIO, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401
from tests.test_ecrans_habillages_151 import Grande
from tests.test_ecrans_visite_153 import PREUVES, ouvrir

# le moment joué à chaque écran (spectacles/donnees.js, M) ; None : dans l'hymne, sur sa toile à lui ; et quand le regarder (ms)
MOMENTS = {"controle": (13, 1800), "preparation": (13, 2200), "accueil": (14, 1800), "arrivee": (0, 7500), "arrivees": (0, 7500), "mode-emploi": (15, 3000), "depart": (16, 2500),
           "hymne-titre": (None, 6000), "hymne-defile": (None, 1500), "hymne-groupe": (None, 1200), "hymne-invites": (None, 6000), "hymne-ensemble": (None, 2500), "hymne-douze": (None, 3500),
           "emission": (17, 2200), "attente": ("chant", 1800), "stop": (5, 5200), "jury": (6, 4500), "public": (7, 2200), "compte": (8, 2500), "remontee": (9, 6000), "vainqueur": (10, 2500), "podium": (11, 7500),
           "notre-pays": (18, 5200), "debout": (19, 2200), "jumeaux": (20, 2800)}


def ecoute(p):
    dits = []
    p.on("console", lambda m: dits.append(m.text[:300]) if m.type == "warning" and "volume" in m.text else None); p.on("pageerror", lambda x: dits.append(str(x)))
    return dits


def test_la_visite_joue_les_vingt_cinq_ecrans(serveur, navigateur, api):
    assert list(MOMENTS) == list(PREUVES)
    connecter(api)
    e = Ecran(navigateur, {"width": 1600, "height": 1000})
    p, dits = e.page, ecoute(e.page)
    try:
        bloc, tele = ouvrir(e, serveur, "Lot-et-Garonne")
        for k, (cle, (moment, attente)) in enumerate(MOMENTS.items()):
            if k:
                bloc.locator("[data-visite-ecran]").select_option(str(k))
            if moment == "chant":                      # 1.72 : « On veut les notes ! », le même écran dans tous les habillages
                tele.locator("[data-chant]").first.wait_for(timeout=15000)
                p.wait_for_timeout(500)
                lignes = tele.locator("[data-chant] .mots span")
                assert lignes.evaluate_all("l => l.every((x) => x.offsetHeight < parseFloat(getComputedStyle(x).fontSize) * 1.6 && x.offsetWidth < innerWidth)")
            elif moment is None:
                tele.locator("[data-hymne]:not([data-hymne='chargement'])").first.wait_for(timeout=15000)
            else:
                tele.locator(f'[data-spectacle].pret[data-moment="{moment}"]').first.wait_for(timeout=15000)
            p.wait_for_timeout(attente)
            e.verifier(f"169-{k + 1:02}-{cle}")
            assert dits == [], cle
    finally:
        e.contexte.close()


def test_l_accueil_d_une_vraie_soiree(serveur, navigateur, api):
    s = Grande(api)
    assert api.post("/api/tele", json={"action": "afficher", "ecran": "veille"}).status_code == 200
    assert api.put(f"/api/soirees/{s.id}/habillage", json={"habillage": "lot-et-garonne"}).status_code == 200
    geste = lambda a: api.post(f"/api/soirees/{s.id}/deroule", json={"action": a})            # noqa: E731
    e = Ecran(navigateur, {"width": 1280, "height": 720})
    e.contexte.add_init_script(FAUX_AUDIO)
    p, dits = e.page, ecoute(e.page)
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        assert geste("lancer").status_code == 200 and geste("continuer").status_code == 200
        p.locator('[data-spectacle="accueil"].pret[data-moment="14"]').wait_for(timeout=20000)
        s.noter(PRENOMS[0], {1: 14})
        p.locator('[data-spectacle="accueil"][data-moment="0"]').wait_for(timeout=15000)
        assert p.locator("[data-sachet]").count() == 0 and p.get_by_role("status", name=re.compile(f"Bienvenue {PRENOMS[0]}")).count() == 1
        p.locator('[data-spectacle="accueil"][data-moment="14"]').wait_for(timeout=20000)          # puis l'accueil, sans refaire l'écran
        p.wait_for_timeout(1500)
        assert p.locator("[data-qr-coin]").count() == 0          # le QR code est dans le dessin
        e.verifier("169-accueil-un")
        assert dits == []
    finally:
        e.contexte.close()


def test_le_douze_de_la_ville_passe_avant_celui_du_decor(api):
    """1.82.1 (demande du propriétaire du 01/01/2027)."""
    s = Grande(api)
    ligne = {"concours": "Eurovision", "annee": 2024, "ville": "Malmö", "pays_hote": ""}
    assert main.douze_de({**ligne, "habillage": "lot-et-garonne"}) == {"id": "2024-malmo", "ville": "Malmö"}
    burgas = {**ligne, "annee": 2027, "ville": "Burgas", "habillage": "lot-et-garonne"}
    assert main.douze_de(burgas)["id"] == "2027-burgas" and main._douze_manque(burgas) is None
    assert main.douze_de({**burgas, "ville": "Agen"}) == {"id": "paris", "ville": "Agen", "de": "Paris"}          # la capitale prête, pas le décor
    # le choix de l'hôte, dans tous les décors
    assert main.douze_de({**burgas, "douze_choix": "pays"}) == {"id": "sofia", "ville": "Burgas", "de": "Sofia"}
    for decor in ("2024-malmo", "2024-malmo-3d", "2024-malmo-photo"):
        assert main.douze_de({**burgas, "habillage": decor})["id"] == "2027-burgas"
        assert main.douze_de({**burgas, "habillage": decor, "douze_choix": "decor"}) == {"id": "2024-malmo", "ville": "Burgas", "de": "Malmö"}
    assert main.douze_de({**burgas, "habillage": "rome-photo", "douze_choix": "decor"})["id"] == "rome"
    assert main.douze_de({**burgas, "habillage": "", "douze_choix": "decor"}) is None          # Cœurs : celui de l'appli
    assert main._douze_manque({**burgas, "ville": "Agen"})["de"] == "Paris" and main._douze_manque({**burgas, "ville": "Agen", "douze_choix": "pays"}) is None
    # rien de connu : celui du décor
    inconnu = {"concours": "Concours", "annee": 0, "ville": "", "pays_hote": "", "habillage": "lot-et-garonne"}
    assert main.douze_de(inconnu) == {"id": "lot-et-garonne", "ville": "Lot-et-Garonne"}
    assert main.douze_de({**inconnu, "ville": "Trifouilly"}) == {"id": "lot-et-garonne", "ville": "Trifouilly", "de": "Lot-et-Garonne"}
    assert main.douze_de({**ligne, "habillage": ""})["id"] == "2024-malmo" and s.id
