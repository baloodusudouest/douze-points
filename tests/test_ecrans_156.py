"""1.56 à l'écran : la grille papier sur une seule page A4 par invité, avec la bannière, le logo et le poster ; note, rang, commentaire."""
from __future__ import annotations

import io
import os
import re

import pytest
from PIL import Image, ImageDraw

from tests.conftest import connecter
from tests.test_ecrans import Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401
from tests.test_ecrans_hymne_128 import FINALE


def dessin(l, h, couleur, clair=False):
    im = Image.new("RGBA", (l, h), (0, 0, 0, 0) if clair else couleur)
    ImageDraw.Draw(im).ellipse((l * 0.1, h * 0.1, l * 0.9, h * 0.9), fill=(255, 255, 255, 255) if clair else (255, 200, 90, 255))
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def ecrire(n, images, pdf):
    if os.environ.get("CAPTURES"):
        with open(f"{os.environ['CAPTURES']}/156-{n}-{images}.pdf", "wb") as f:
            f.write(pdf)


IMAGES = {"banniere": dessin(1600, 400, (43, 16, 85, 255)), "logo": dessin(500, 300, None, clair=True), "poster": dessin(600, 850, (229, 85, 159, 255))}


@pytest.mark.parametrize("n, images", [(26, True), (26, False), (37, True), (8, True)])
def test_une_page_par_invite(serveur, navigateur, api, n, images):
    connecter(api)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2014, "emission": "finale", "ville": "Copenhague"}).json()["id"]
    pays = (FINALE + ["Danemark", "Hongrie", "Islande", "Lettonie", "Moldavie", "Monténégro", "Roumanie", "Slovénie", "Tchéquie", "Géorgie", "Saint-Marin"])[:n]
    longue = "Un groupe au nom vraiment très long feat. Quelqu'un d'autre;Une chanson dont le titre ne finit jamais"
    texte = "\n".join(f"{p};{longue if k == 3 else f'Artiste {k};Titre {k}'}" for k, p in enumerate(pays))
    assert api.put(f"/api/soirees/{sid}/chansons", json={"texte": texte}).status_code == 200
    for prenom in ("Aglaé", "Barnabé"):
        api.post("/api/invites", json={"prenom": prenom})
    api.put(f"/api/soirees/{sid}/attendus", json={"invites": [i["id"] for i in api.get("/api/invites").json()][:2]})
    for sorte, octets in IMAGES.items() if images else ():
        assert api.put(f"/api/soirees/{sid}/image/{sorte}", content=octets).status_code in (200, 201)
    e = Ecran(navigateur, {"width": 1280, "height": 900})
    p = e.page
    try:
        p.add_init_script(f"sessionStorage.setItem('douze-points:soiree', '{sid}')")
        entrer(p, serveur + "/#/soirees")
        p.wait_for_timeout(800)
        if not p.get_by_role("button", name="Grille papier").count():
            p.get_by_role("button", name=re.compile("Copenhague 2014")).first.click()
        p.get_by_role("button", name="Grille papier").first.click()
        vierge = p.get_by_role("region", name="Grille vierge")
        vierge.wait_for()
        p.wait_for_timeout(700)
        assert p.locator("section.page").count() == 3
        assert vierge.locator(".chanson").count() == n and vierge.locator(".case").count() == 2 * n and vierge.locator(".mot").count() == n
        assert "Mon classement" not in p.inner_text("body") and vierge.locator("img.banniere, img.logo, img.poster").count() == (3 if images else 0)
        if images:
            assert vierge.locator("img.logo").get_attribute("data-plaque") == "oui"          # blanc sur du papier blanc : une plaque
            assert vierge.locator("img.poster").get_attribute("data-plaque") is None
        coupes = p.evaluate("() => [...document.querySelectorAll('.page strong, .page .sous, .page h1, .page .ecrit')].filter((x) => x.scrollWidth > x.clientWidth + 1).map((x) => x.textContent)")
        assert coupes == []
        assert p.evaluate("() => { const h = [...document.querySelectorAll('.page:last-child .chanson')].map((x) => x.getBoundingClientRect().height); return Math.max(...h) - Math.min(...h) }") < 1      # lignes égales
        pdf = p.pdf(prefer_css_page_size=True, print_background=True)
        ecrire(n, images, pdf)
        assert len(re.findall(rb"/Type\s*/Page[^s]", pdf)) == 3                               # une page par invité, et la vierge
        e.verifier(f"156-{n}-{images}")
    finally:
        e.contexte.close()


def test_l_apercu_sur_iphone(serveur, navigateur, api):
    connecter(api)
    e = Ecran(navigateur, {"width": 390, "height": 844}, tactile=True)
    p = e.page
    try:
        entrer(p, serveur + "/#/soirees")
        p.wait_for_timeout(800)
        if not p.get_by_role("button", name="Grille papier").count():
            p.get_by_role("button", name=re.compile("Copenhague 2014")).first.click()
        p.get_by_role("button", name="Grille papier").first.click()
        p.get_by_role("region", name="Grille vierge").wait_for()
        p.wait_for_timeout(500)
        assert p.locator("section.page").first.bounding_box()["width"] <= 390
        e.verifier("156-iphone")
    finally:
        e.contexte.close()
