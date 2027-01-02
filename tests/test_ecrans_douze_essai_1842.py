"""1.84.2 à l'écran : « Essayer sur cet appareil » montre le « 12 » de la prochaine soirée sur tous ses écrans, pas celui du décor. Tout est inventé."""
import pytest

from app import main
from tests.conftest import Soiree
from tests.test_ecrans import PC, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401
from tests.test_ecrans_essai_177 import rituel  # noqa: F401

LG = "lot-et-garonne"


@pytest.mark.parametrize("decor", (LG, "", "2026-vienne"), ids=["lot-et-garonne", "coeurs", "vienne"])
def test_le_douze_de_la_soiree_partout(serveur, navigateur, api, rituel, decor):  # noqa: F811
    s = Soiree(api, n=2, ouvrir=False)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission='demi1', habillage=?, annee=2027, concours='Eurovision', ville='Burgas', pays_hote='BG' WHERE id=?", (decor or None, s.id))
    e = Ecran(navigateur, PC)
    p = e.page
    vus = []
    p.on("request", lambda r: vus.append(r.url.split("/douze/")[1]) if "/douze/" in r.url else None)
    try:
        entrer(p, f"{serveur}/#/habillage?emission=demi1")
        p.locator(f"[data-decor-essai='{decor or 'coeurs'}']").wait_for()
        vus.clear()
        p.locator("[data-essayer-ici]").click()
        p.locator("[data-montrer='accueil']").wait_for(timeout=20000)
        p.wait_for_timeout(2500)
        e.verifier(f"1842-accueil-{decor or 'coeurs'}")
        cadre = p.frame_locator("iframe[src*='visite=1']")
        choix = p.locator("[data-montrer-ecran]")
        douze = next(o.get_attribute("value") for o in choix.locator("option").all() if "le 12" in o.text_content())
        choix.select_option(douze)
        p.locator("[data-montrer-rester]").click()
        p.wait_for_timeout(6500)
        e.verifier(f"1842-hymne-{decor or 'coeurs'}")
        assert any(v.startswith("2027-burgas") for v in vus), vus
        logos = cadre.locator("[data-douze]").evaluate_all("(l) => l.map((x) => x.dataset.douze)")
        assert all(x == "2027-burgas" for x in logos), logos
    finally:
        e.contexte.close()
        api.delete(f"/api/soirees/{s.id}")


def test_le_serveur_dit_le_meme_partout(api):  # noqa: F811
    s = Soiree(api, n=2, ouvrir=False)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission='demi1', habillage=?, annee=2027, concours='Eurovision', ville='Burgas', pays_hote='BG' WHERE id=?", (LG, s.id))
    lire = lambda **q: [v["douze"] and v["douze"]["id"] for d in [api.get("/api/visite", params=q).json()] for v in (d["soiree"], d["devoilement"], d["ouverture"])]  # noqa: E731
    try:
        assert lire(emission="demi1", habillage=LG, entier=True) == lire(emission="demi1") == ["2027-burgas"] * 3
        assert lire() == [None] * 3, "« Voir animé » garde le « 12 » de chaque décor"
        api.put(f"/api/soirees/{s.id}/douze", json={"choix": "decor"})
        assert lire(emission="demi1", habillage=LG) == [LG] * 3, "le choix de l'hôte"
    finally:
        api.delete(f"/api/soirees/{s.id}")
