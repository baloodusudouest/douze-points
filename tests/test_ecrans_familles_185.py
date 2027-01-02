"""1.85 à l'écran : les décors par famille de concours, l'édition en premier, et ceux qui sont prévus en filigrane. Rien de réel."""
import pytest

from tests.test_ecrans import PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401


DEUX = pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)), ids=["pc", "telephone"])


@DEUX
def test_les_familles(serveur, navigateur, api, taille, tactile):  # noqa: F811
    e = Ecran(navigateur, taille, tactile=tactile)
    p = e.page
    large = taille["width"]
    try:
        entrer(p, f"{serveur}/#/habillage/decors")
        burgas = p.locator("[data-decor='2027-burgas']")
        burgas.wait_for()
        assert burgas.inner_text().split("\n")[:2] == ["Burgas 2027", "La houle"]
        assert p.locator("[data-etat=en-cours]").count() == 0, "l'Eurovision est complet"
        e.verifier(f"185-decors-{large}")
        p.locator("[data-mode=volume]").click()
        assert p.locator("[data-decor='2027-burgas-3d']").inner_text().split("\n")[:2] == ["Burgas 2027", "La nuit des Kukeri"]
        # l'Intervision : rien à toucher encore, mais tout se voit
        p.locator("[data-concours=intervision]").click()
        prevus = p.locator("[data-etat=en-cours]")
        prevus.first.wait_for()
        assert prevus.count() == 10 and p.locator("[data-decor]").count() == 0
        assert "Moscou 2025" in prevus.first.inner_text() and "En cours" in prevus.first.inner_text() and "Le circuit" in prevus.first.inner_text()
        p.wait_for_function("[...document.querySelectorAll('[data-etat=en-cours] img')].slice(0, 3).every((i) => i.complete && i.naturalWidth)")
        e.verifier(f"185-intervision-{large}")
        p.locator("[data-concours=asia]").click()
        assert prevus.count() == 1 and "Bangkok 2026" in prevus.first.inner_text()
        p.locator("[data-concours=junior]").click()
        p.locator("[data-rien-prevu]").wait_for()
        p.locator("[data-concours=esc]").click()
        burgas.wait_for()
    finally:
        e.contexte.close()
