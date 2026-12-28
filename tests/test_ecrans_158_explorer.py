"""1.58 à l'écran, sur le téléphone d'un invité : les quatre onglets d'après la révélation, et le pays noté juste avant."""
from __future__ import annotations

import pytest

from app import main
from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api  # noqa: F401
from tests.test_explorer_158 import devoilee

LONG = "J'ai d'abord cru à une panne de courant, puis trois danseurs sont sortis d'un frigo et là j'ai compris que ce serait ma chanson de l'été, même si personne ne me croit. " * 2
TAILLES = ((375, 667), (390, 844))


GARDEE = {}


@pytest.fixture()
def soiree(serveur, api):
    """La même soirée d'un test à l'autre (un seul serveur par fichier)."""
    if "s" not in GARDEE:
        GARDEE["s"] = Soiree(api, n=14)
        GARDEE["s"].entrer(PRENOMS[0])
    GARDEE["s"].c = api
    return GARDEE["s"]


def telephone(navigateur, serveur, s, taille):
    f = Ecran(navigateur, {"width": taille[0], "height": taille[1]}, tactile=True)
    f.page.goto(f"{serveur}/invite/{s.jeton}")
    f.page.evaluate(f"localStorage.setItem('douze-points:{s.jeton}', '{s.tel[PRENOMS[0]]['X-Telephone']}')")
    f.page.reload()
    return f


@pytest.mark.parametrize("taille", TAILLES)
def test_1_le_pays_note_juste_avant(serveur, navigateur, soiree, taille):
    s = soiree
    with main.base(main.cfg().data) as cx:
        cx.execute("DELETE FROM note WHERE participation_id=?", (s.part[PRENOMS[0]],))
    s.noter(PRENOMS[0], {5: 12, 6: 8}, "Correct.")
    f = telephone(navigateur, serveur, s, taille)
    t = f.page
    try:
        t.get_by_role("button", name="Pays 1 ").first.click()
        fiche = t.get_by_role("dialog", name="Noter Pays 1")
        fiche.wait_for()
        assert t.locator("[data-precedent]").count() == 0                          # rien avant la première chanson
        t.get_by_role("slider").fill("15")
        fiche.locator("textarea").fill(LONG[:280])
        t.locator("[data-suite]").click()
        t.get_by_role("dialog", name="Noter Pays 2").wait_for()
        bandeau = t.get_by_role("region", name="Tu viens de noter Pays 1")
        assert "15" in bandeau.inner_text() and "panne de courant" in bandeau.inner_text()
        t.get_by_role("slider").fill("9")                                              # une voisine au-dessus et une en dessous : l'écran le plus plein
        t.wait_for_timeout(300)
        # tout tient sans défiler, et rien ne se chevauche
        bas = t.locator("[data-suite]").bounding_box()
        assert bas["y"] + bas["height"] <= taille[1], bas
        assert t.evaluate("document.documentElement.scrollWidth <= innerWidth")
        f.verifier(f"158-precedent-{taille[0]}")
        # trop long : « Déplier », la carte par-dessus, et un toucher à côté rend la note telle quelle
        bandeau.get_by_role("button", name="Déplier").click()
        carte = t.get_by_role("dialog", name="Ton mot sur Pays 1")
        carte.wait_for()
        assert LONG[:280].strip() in carte.inner_text()
        t.wait_for_timeout(300)
        f.verifier(f"158-precedent-deplie-{taille[0]}")
        t.mouse.click(taille[0] / 2, taille[1] - 20)
        carte.wait_for(state="detached")
        assert t.get_by_role("dialog", name="Noter Pays 2").count() == 1 and t.get_by_role("slider").input_value() == "9"
        bandeau.locator(".mot").click()                                             # toucher le mot l'ouvre aussi
        carte.wait_for()
        t.keyboard.press("Escape")
        carte.wait_for(state="detached")
        # « Corriger » : la note en cours est gardée, puis on revient sur le pays d'avant
        bandeau.get_by_role("button", name="Corriger la note de Pays 1").click()
        t.get_by_role("dialog", name="Noter Pays 1").wait_for()
        assert t.get_by_role("slider").input_value() == "15"
        rappel = t.get_by_role("region", name="Tu viens de noter Pays 2")
        assert "9" in rappel.inner_text() and "Tu n'as rien écrit" in rappel.inner_text()
        assert rappel.get_by_role("button", name="Déplier").count() == 0
        # page rechargée : la dernière chanson notée avant celle qu'on ouvre
        t.reload()
        t.get_by_role("button", name="Pays 7 ").click()
        court = t.get_by_role("region", name="Tu viens de noter Pays 6")
        court.wait_for()
        assert court.get_by_role("button", name="Déplier").count() == 0
    finally:
        f.contexte.close()


def test_2_la_soiree_est_devoilee(soiree):
    s = soiree
    s.noter(PRENOMS[0], {i: 20 - i for i in range(1, 15)}, "Avis court")
    s.noter(PRENOMS[1], {i: 5 + i for i in range(1, 15)}, LONG[:280])
    s.noter(PRENOMS[2], {i: 10 + (i * 7) % 9 for i in range(1, 13)})
    devoilee(s)


@pytest.mark.parametrize("taille", TAILLES)
def test_3_les_quatre_onglets(serveur, navigateur, soiree, taille):
    f = telephone(navigateur, serveur, soiree, taille)
    t = f.page
    l = taille[0]
    large = lambda: t.evaluate("document.documentElement.scrollWidth <= innerWidth")
    try:
        nav = t.get_by_role("navigation", name="Explorer la soirée")
        nav.wait_for()
        assert nav.get_by_role("button").all_inner_texts() == ["La soirée", "Les pays", "Les invités", "Le décor"]
        t.get_by_role("list", name="Podium de la soirée").wait_for()
        t.wait_for_timeout(1300)
        f.verifier(f"158-soiree-{l}")
        # toucher un pays du classement ouvre toutes ses notes
        t.get_by_role("button", name="Pays 14").click()
        pays = t.get_by_role("region", name="Les notes de Pays 14")
        pays.wait_for()
        assert pays.locator("li").count() == 2                                       # Célestine ne l'a pas notée
        assert LONG[:280].strip() in pays.inner_text() and "aucun point" in pays.inner_text() and "toi" in pays.inner_text()
        assert large()
        f.verifier(f"158-pays-{l}")
        t.get_by_role("button", name="Pays suivant").click()
        assert t.locator("[data-explorer=pays] h2").inner_text() != "Pays 14"
        t.get_by_role("button", name="Pays précédent").click()
        # d'un invité à l'autre
        pays.get_by_role("button", name="Barnabé").click()
        lui = t.get_by_role("region", name="Les notes de Barnabé")
        lui.wait_for()
        assert lui.locator("li").count() == 14 and "14 chansons notées" in lui.inner_text() and large()
        f.verifier(f"158-invites-{l}")
        t.locator("[data-choix-invite]").get_by_role("button", name="Aglaé").click()
        t.get_by_role("heading", name="Tes notes").wait_for()
        t.get_by_role("region", name="Les notes de Aglaé").get_by_role("button", name="Pays 2 ").click()
        t.get_by_role("region", name="Les notes de Pays 2").wait_for()
        # le décor, puis une autre ville
        nav.get_by_role("button", name="Le décor").click()
        decor = t.get_by_role("region", name="Le décor")
        decor.get_by_role("heading", name="Les clins d'œil à repérer").wait_for()
        ville = t.locator("[data-ville='2014-copenhague']")
        ville.locator("summary").click()
        assert "Copenhague" in ville.inner_text() and "D'où vient l'idée" in ville.inner_text() and large()
        t.evaluate("scrollTo(0, 0)")
        f.verifier(f"158-decor-{l}")
        t.evaluate("scrollTo(0, 1e6)")                                               # la dernière ville n'est pas sous les onglets
        t.wait_for_timeout(200)
        assert t.locator("[data-ville]").last.bounding_box()["y"] + 44 <= nav.bounding_box()["y"]
        nav.get_by_role("button", name="La soirée").click()
        t.get_by_role("list", name="Podium de la soirée").wait_for()
    finally:
        f.contexte.close()
