"""1.53 : « Voir animé » joue tous les écrans de la télé, avec une soirée inventée : chacun arrive, rien ne casse, et rien n'est écrit."""
import os
import re
from pathlib import Path

import pytest

from tests.conftest import connecter
from tests.test_ecrans import TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401

SCENES = re.findall(r"cle: '([\w-]+)', nom: (?:'[^']*'|\"[^\"]*\"), s:", (Path(__file__).parent.parent / "frontend/src/lib/visite.js").read_text(encoding="utf-8"))
HYMNE = ("titre", "defile", "groupe", "invites", "ensemble", "douze")
# ce qui prouve l'écran, et le temps à attendre pour le voir installé (ms)
PREUVES = {"controle": ("[data-controle]", 600), "preparation": ("[data-preparation-tele]", 600), "accueil": (".accueil .qr img", 600), "arrivee": ("[data-sachet]", 7500),
           "arrivees": ("[data-sachet]", 8500), "mode-emploi": ("section[aria-label=\"Mode d'emploi\"], [role=region][aria-label=\"Mode d'emploi\"]", 2500), "depart": ("[data-depart]", 1500), **{f"hymne-{x}": ("[data-hymne]:not([data-hymne='chargement'])", 3000) for x in HYMNE}, "hymne-groupe": ("[data-hymne]:not([data-hymne='chargement'])", 1200),
           "emission": ("[data-emission]", 600), "attente": ("[data-preparation-tele]", 600),
           "stop": ("[data-stop-vote]", 3000), "jury": ("text=Le jury a parlé", 2500), "public": (".pays-public", 1900), "compte": (".compte", 2500), "remontee": ("[data-remontee], .pleine", 5500),
           "vainqueur": (".grande .vainqueur", 900), "podium": (".fin-soiree .m1", 2500), "notre-pays": (".notre.grand", 900), "debout": ("[data-debout]", 1500), "jumeaux": ("text=Les jumeaux de vote", 5500)}
LESQUELS = {"coeurs": "Cœurs", "2026": "2026 Vienne", "2025": "2025 Bâle", "2016": "2016 Stockholm", "2024": "2024 Malmö", "2014": "2014 Copenhague", "2013": "2013 Malmö", "2012": "2012 Bakou", "2011": "2011 Düsseldorf", "2010": "2010 Oslo"}
A_FAIRE = os.environ.get("VISITES", "coeurs,2026").split(",")


def ouvrir(e, serveur, nom):
    p = e.page
    entrer(p, serveur + "/#/habillage/decors")
    bloc = p.locator("[data-par-habillage]")
    annee, _, ville = nom.partition(" ")
    p.locator("[data-decor]", has_text=f"{ville} {annee}" if annee.isdigit() else nom).first.click()
    p.locator("[data-voir-anime]").click()
    bloc.locator("[data-visite]").wait_for()
    return bloc, p.frame_locator("[data-visite] iframe")


def test_l_ordre_des_ecrans():
    assert set(PREUVES) >= {s for s in SCENES}


@pytest.mark.parametrize("lequel", A_FAIRE)
def test_tous_les_ecrans(serveur, navigateur, api, lequel):
    connecter(api)
    avant = (api.get("/api/tele").json()["version"], len(api.get("/api/soirees").json()), api.get("/api/journal").json()["total"])
    e = Ecran(navigateur, {"width": 1600, "height": 1000})
    p, ecrits = e.page, []
    p.on("request", lambda r: ecrits.append(r.url) if r.method != "GET" and r.frame != p.main_frame else None)
    try:
        bloc, tele = ouvrir(e, serveur, LESQUELS[lequel])
        choix = bloc.locator("[data-visite-ecran]")
        noms = choix.locator("option").all_inner_texts()
        assert len(noms) == len(PREUVES)
        cles = list(PREUVES)
        for k, cle in enumerate(cles):
            if k:
                choix.select_option(str(k))
            assert bloc.locator("[data-visite]").get_attribute("data-visite") == cle
            preuve, attente = PREUVES[cle]
            tele.locator(preuve).first.wait_for(state="attached", timeout=15000)
            p.wait_for_timeout(attente)
            e.verifier(f"153-{lequel}-{k + 1:02}-{cle}")
            assert bloc.locator("[data-visite]").get_attribute("data-visite") in (cle, *cles[k + 1:k + 2]), cle
        assert tele.locator("body").evaluate("getComputedStyle(document.documentElement).getPropertyValue('--e-nuit')") or lequel == "coeurs"
        assert p.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--e-nuit')") == ""                 # la régie garde son allure
    finally:
        e.contexte.close()
    assert ecrits == []
    assert (api.get("/api/tele").json()["version"], len(api.get("/api/soirees").json()), api.get("/api/journal").json()["total"]) == avant


@pytest.mark.parametrize("nom", ["Cœurs", "2026 Vienne", "2021 Rotterdam"])
def test_le_decor_s_arrete_a_now(serveur, navigateur, api, nom):
    """1.67 : à « now! », plus rien ne bouge dans le décor."""
    connecter(api)
    e = Ecran(navigateur, {"width": 1600, "height": 1000})
    try:
        bloc, tele = ouvrir(e, serveur, nom)
        bloc.locator("[data-visite-ecran]").select_option(str(list(PREUVES).index("stop")))
        tele.locator("[data-stop-vote]").wait_for(state="attached", timeout=15000)
        toile = tele.locator("canvas[data-coeurs]").first
        # la lumière du dernier mot s'éteint encore un peu : on compte les points qui changent franchement
        lire = lambda: toile.evaluate("c => { const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; const r = []; for (let i = 0; i < d.length; i += 404) r.push(d[i], d[i + 1], d[i + 2]); return r }")  # noqa: E731
        bouge = lambda x, y: sum(abs(i - j) > 12 for i, j in zip(x, y)) / len(x)  # noqa: E731
        e.page.wait_for_timeout(700)
        a = lire()
        e.page.wait_for_timeout(500)
        assert bouge(a, lire()) > 0.01
        e.page.wait_for_timeout(5600)
        a = lire()
        e.page.wait_for_timeout(700)
        assert tele.locator("[data-stop-vote]").count() and bouge(a, lire()) < 0.004
    finally:
        e.contexte.close()


def test_la_visite_avance_seule(serveur, navigateur, api):
    """Sur le téléphone, sans toucher : des derniers points au podium, puis les jumeaux."""
    e = Ecran(navigateur, TELEPHONE)
    try:
        bloc, tele = ouvrir(e, serveur, "2024 Malmö")
        vue = bloc.locator("[data-visite]")
        vue.scroll_into_view_if_needed()
        e.verifier("153-telephone")
        bloc.locator("[data-visite-ecran]").select_option(str(list(PREUVES).index("compte")))
        tele.locator(".compte").first.wait_for(state="attached", timeout=9000)
        tele.locator("[data-remontee]").wait_for(timeout=12000)
        tele.locator(".grande .vainqueur").wait_for(timeout=25000)
        tele.locator(".fin-soiree .m1").wait_for(timeout=12000)
        tele.locator(".notre.grand").wait_for(timeout=20000)
        tele.locator("[data-debout]").wait_for(timeout=15000)
        tele.locator("[data-debout]").wait_for(state="detached", timeout=15000)
        bloc.locator("[data-visite=jumeaux]").wait_for(timeout=3000)
        bloc.locator("[data-visite-avant]").click()
        tele.locator("[data-debout]").wait_for(timeout=9000)
    finally:
        e.contexte.close()
