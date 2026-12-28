"""1.58 à l'écran : toute la salle arrive d'un coup (soirée test) : chaque photo vole jusqu'à sa place, puis vient le mode d'emploi."""
from __future__ import annotations

import pytest

from tests.conftest import connecter
from tests.test_ecrans import FAUX_AUDIO, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401

NOMS = ["Aglaé", "Barnabé", "Célestine", "Dorothée", "Edmond", "Firmin", "Gaspard", "Hortense"]
CIBLES = """() => [...document.querySelectorAll('[data-coeur-carte]')].map((x) => ({ nom: x.dataset.coeurCarte,
  x: parseFloat(x.style.getPropertyValue('--vx')) + innerWidth / 2, y: parseFloat(x.style.getPropertyValue('--vy')) + innerHeight / 2 }))"""
PLACES = """() => Object.fromEntries([...document.querySelectorAll('[data-case]')].map((x) => { const r = x.querySelector('.coeur').getBoundingClientRect()
  return [x.querySelector('.nom').textContent, [r.left + r.width / 2, r.top + r.height / 2]] }))"""


@pytest.mark.parametrize("apres", [0, 1400])
def test_toute_la_salle_arrive_d_un_coup(serveur, navigateur, api, apres):
    connecter(api)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2026, "emission": "finale", "ville": "Vienne"}).json()["id"]
    api.put(f"/api/soirees/{sid}/chansons", json={"texte": "Suède;A;T\nFrance;B;U"})
    for x in NOMS:
        assert api.post("/api/invites", json={"prenom": x}).status_code in (200, 409)
    ids = [i["id"] for i in api.get("/api/invites").json() if i["prenom"] in NOMS]
    assert len(ids) == len(NOMS) and api.put(f"/api/soirees/{sid}/attendus", json={"invites": ids}).status_code == 200
    test = api.post(f"/api/soirees/{sid}/test").json()["id"]
    phase = lambda: api.get(f"/api/soirees/{test}/deroule").json()["phase"]                                   # noqa: E731
    e = Ecran(navigateur, {"width": 1280, "height": 720})
    e.contexte.add_init_script(FAUX_AUDIO)
    p = e.page
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        for a in ("lancer", "continuer"):
            assert api.post(f"/api/soirees/{test}/deroule", json={"action": a}).status_code == 200
        p.locator("[data-case]").first.wait_for(timeout=15000)
        p.wait_for_timeout(1500 + apres)                                    # quel que soit le moment entre deux lectures de la salle
        assert api.post(f"/api/soirees/{test}/test/arriver").status_code == 200
        p.locator("[data-sachet]").wait_for(timeout=9000)
        p.wait_for_timeout(10200)                                           # juste avant l'envol
        assert phase() == "accueil"                                         # le mode d'emploi attend la fin des cartes
        cibles, places = p.evaluate(CIBLES), p.evaluate(PLACES)
        assert len(cibles) == len(NOMS) == len(places)
        for c in cibles:
            x, y = places[c["nom"]]
            assert abs(c["x"] - x) < 3 and abs(c["y"] - y) < 3, (c, x, y)
        p.locator("[data-sachet]").wait_for(state="detached", timeout=9000)
        assert p.locator("[data-case].pleine").count() == len(NOMS)
        p.get_by_role("region", name="Mode d'emploi").wait_for(timeout=9000)
        assert phase() == "mode_emploi" and api.get(f"/api/soirees/{test}/deroule").json()["reste_ms"] > 24000      # il garde ses trente secondes
    finally:
        e.contexte.close()
