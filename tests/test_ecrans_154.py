"""1.54.0 à l'écran : sous le total d'un pays, la photo de ceux qui lui ont mis 12 points, jurés et public."""
from __future__ import annotations

import pytest

from tests.conftest import connecter
from tests.test_ecrans import Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api  # noqa: F401
from tests.test_ecrans_visite_153 import PREUVES, ouvrir

DANS = """() => [...document.querySelectorAll('.pays-public, .grande .milieu')].every((b) => { const r = b.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight && r.right <= innerWidth })"""


@pytest.mark.parametrize("nom", ["Cœurs", "2026 Vienne"])
def test_les_douze_points_ont_un_visage(serveur, navigateur, api, nom):
    connecter(api)
    d = api.get("/api/visite").json()["devoilement"]
    noms = {c["id"]: c["pays"] for c in d["chansons"]}
    douze = {noms[c]: {i["prenom"] for i in d["invites"] for p in i["points"] if p["chanson"] == c and p["points"] == 12} for c in noms}
    assert sum(map(len, douze.values())) == len(d["invites"])                      # chacun en donne un
    jures = {i["prenom"] for i in d["invites"] if i["jury"]}
    e = Ecran(navigateur, {"width": 1920, "height": 1080})
    p = e.page
    try:
        bloc, tele = ouvrir(e, serveur, nom)
        bloc.get_by_role("button", name="Plein écran").click()
        p.evaluate("(v) => { const s = document.querySelector('[data-visite-ecran]'); s.value = v; s.dispatchEvent(new Event('change', { bubbles: true })) }",
                   str(list(PREUVES).index("public")))
        cadre = p.locator("[data-visite] iframe").element_handle().content_frame()
        vus, pris = {}, 0
        for _ in range(900):
            lu = cadre.evaluate("() => { const b = document.querySelector('.pays-public'); return b && [b.querySelector('.nom-pays').textContent, [...b.querySelectorAll('[data-donneurs] .nom')].map((x) => x.textContent), b.querySelectorAll('[data-donneurs] .bord.jury').length] }")
            if lu and lu[0] not in vus:
                vus[lu[0]] = set(lu[1])
                assert lu[2] == len(vus[lu[0]] & jures)
                if lu[1] and pris < 3:
                    p.wait_for_timeout(2100)
                    assert cadre.evaluate(DANS), lu
                    e.verifier(f"154-{nom.split()[0]}-{lu[0]}".replace("œ", "oe"))
                    pris += 1
            if cadre.evaluate("() => !!document.querySelector('.compte')"):
                break
            p.wait_for_timeout(100)
        assert pris and all(vus[x] == douze[x] for x in vus), (vus, douze)
        tele.locator(".grande .vainqueur").wait_for(timeout=40000)
        p.wait_for_timeout(1600)
        gagnant = tele.locator(".grande .vainqueur").inner_text()
        dernier = noms[d["marche"]["public"][-1]]
        assert set(tele.locator(".grande [data-donneurs] .nom").all_inner_texts()) == (douze[dernier] if gagnant == dernier else set())
        assert cadre.evaluate(DANS)
        e.verifier(f"154-{nom.split()[0]}-victoire".replace("œ", "oe"))
    finally:
        e.contexte.close()


@pytest.mark.parametrize("ou", ["un-pays", "le-dernier"])
def test_dix_visages_et_les_jures(serveur, navigateur, api, ou):
    """Tout le monde donne 12 au même pays : ils tiennent tous ; les jurés sont là, devant ; le dernier pays les montre en gagnant."""
    connecter(api)
    v = api.get("/api/visite").json()
    d = v["devoilement"]
    cible = d["marche"]["public"][-1] if ou == "le-dernier" else next(c["id"] for c in d["chansons"] if c["pays"] == "Pays-Bas")      # vu dans la visite
    for i in d["invites"]:
        a, b = next(p for p in i["points"] if p["points"] == 12), next((p for p in i["points"] if p["chanson"] == cible), None)
        a["chanson"], autre = cible, a["chanson"]
        if b and b is not a:
            b["chanson"] = autre
    d["classement"].sort(key=lambda x: x["chanson"] != cible)
    e = Ecran(navigateur, {"width": 1280, "height": 720})
    p = e.page
    p.route("**/api/visite", lambda r: r.fulfill(json=v))
    try:
        bloc, tele = ouvrir(e, serveur, "Cœurs")
        bloc.get_by_role("button", name="Plein écran").click()
        p.evaluate("(v) => { const s = document.querySelector('[data-visite-ecran]'); s.value = v; s.dispatchEvent(new Event('change', { bubbles: true })) }",
                   str(list(PREUVES).index("public" if ou == "un-pays" else "vainqueur")))
        tele.locator("[data-donneurs='10']").wait_for(timeout=40000)
        p.wait_for_timeout(2300)
        noms = tele.locator("[data-donneurs] .nom").all_inner_texts()
        jures = {i["prenom"] for i in d["invites"] if i["jury"]}
        assert set(noms[:len(jures)]) == jures and tele.locator("[data-donneurs] .bord.jury").count() == len(jures)
        cadre = p.locator("[data-visite] iframe").element_handle().content_frame()
        assert cadre.evaluate(DANS)
        e.verifier(f"154-dix-{ou}")
    finally:
        e.contexte.close()
