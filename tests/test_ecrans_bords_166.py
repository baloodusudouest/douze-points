"""1.66 (remarque du propriétaire du 29/12/2026) : sur iPhone, un long titre de chanson élargissait la liste et la page des invités
débordait ; le cadre et la liste n'avaient plus le même bord. Tout s'aligne maintenant, à gauche comme à droite."""
import io

from PIL import Image

from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api  # noqa: F401
from tests.test_ecrans_arrivees_161 import Reprise


def test_memes_bords_sur_la_page_des_invites(serveur, navigateur, api):  # noqa: F811
    s = Soiree(Reprise(api), n=3, ouvrir=False)
    s.c = api
    long = "Une chanson au titre vraiment interminable, chantée par un groupe au nom plus long encore"
    texte = "\n".join(f"{p}\t{long} {i}\t{long}" for i, p in enumerate(("Suède", "Italie", "France")))
    assert api.put(f"/api/soirees/{s.id}/chansons", json={"texte": texte}).status_code == 200
    t = io.BytesIO()
    Image.new("RGB", (900, 500), (160, 30, 160)).save(t, "PNG")
    assert api.put(f"/api/soirees/{s.id}/image/banniere", content=t.getvalue()).status_code == 200
    assert api.post(f"/api/soirees/{s.id}/ouvrir").status_code == 200
    e = Ecran(navigateur, TELEPHONE, tactile=True)
    p = e.page
    try:
        p.goto(f"{serveur}/invite/{s.jeton}")
        p.get_by_role("button", name=PRENOMS[0]).click()
        p.locator('[data-source=album]').click()
        p.get_by_role("button", name="C'est moi").click()
        cadre, lignes = p.get_by_text("Note chaque chanson sur 20"), p.locator("main ol > li")
        cadre.wait_for()
        assert "compte. Comme au concours" in cadre.inner_text()
        b = [cadre.bounding_box(), *(lignes.nth(i).bounding_box() for i in range(3)), p.locator("main header").bounding_box(), p.locator("[data-banniere]").bounding_box()]
        assert len({round(x["x"]) for x in b}) == 1 and len({round(x["x"] + x["width"]) for x in b}) == 1, b
        assert round(b[0]["x"]) == round(TELEPHONE["width"] - b[0]["x"] - b[0]["width"])                       # même marge des deux côtés
        assert cadre.evaluate("e => getComputedStyle(e).textAlign") == "justify"
        e.verifier("166-bords-invite")
    finally:
        e.contexte.close()
        api.delete(f"/api/soirees/{s.id}")
