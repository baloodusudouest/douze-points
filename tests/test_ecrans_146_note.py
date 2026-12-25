"""1.46 à l'écran : laisser la note à 10 demande une confirmation. Personnes inventées."""
from __future__ import annotations

from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api  # noqa: F401


def test_laisser_10_demande_une_confirmation(serveur, navigateur, api):
    s = Soiree(api, n=3)
    e = Ecran(navigateur, TELEPHONE, tactile=True)
    try:
        s.entrer(PRENOMS[0])
        jeton = s.tel[PRENOMS[0]]["X-Telephone"]
        assert api.put(s.url("arrivee"), headers={**s.tel[PRENOMS[0]], "Content-Type": "application/octet-stream"}, content=b"").status_code == 200
        p = e.page
        p.goto(f"{serveur}/invite/{s.jeton}")
        p.evaluate("([cle, v]) => localStorage.setItem(cle, v)", [f"douze-points:{s.jeton}", jeton])
        p.reload()
        if p.get_by_role("button", name="Passer l'ouverture").count():
            p.get_by_role("button", name="Passer l'ouverture").click()
        p.locator(".nu-invite-chanson").first.click()
        suite = p.locator("[data-suite]")
        suite.click()
        assert "Laisser 10 ? Confirmer" in suite.inner_text()
        e.verifier("146-8-laisser-10")
        suite.click()                                                     # confirmé : 10 est noté, chanson suivante
        p.get_by_role("dialog", name="Noter Pays 2").wait_for()
        suite.click()
        p.get_by_role("button", name="Passer sans noter").click()
        p.get_by_role("dialog", name="Noter Pays 3").wait_for()
        suite.click()
        p.get_by_role("button", name="Un cran de plus").click()           # bougé : plus de question
        assert "Terminer" in suite.inner_text()
        suite.click()
        p.locator("[data-consignes]").wait_for()
        notes = api.get(s.url("etat"), headers=s.tel[PRENOMS[0]]).json()["moi"]["notes"]
        assert sorted(n["valeur"] for n in notes.values()) == [10, 10.25]
    finally:
        e.contexte.close()
