"""1.44.1 à l'écran : la musique d'attente se tait pendant le sachet d'un invité, et reprend là où elle en était."""
from __future__ import annotations

from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer, wav_long  # noqa: F401

ESPION = """window.__DOUZE_POINTS_SONS = []; window.__ATTENTE = []; const P = AudioBufferSourceNode.prototype, d = P.start, s = P.stop
  P.start = function (t, ou) { if (this.loop) __ATTENTE.push(['joue', ou || 0, performance.now() / 1000]); return d.apply(this, arguments) }
  P.stop = function () { if (this.loop) __ATTENTE.push(['stop', 0, performance.now() / 1000]); return s.apply(this, arguments) }"""


def test_la_musique_d_attente_se_tait_pendant_le_sachet(serveur, navigateur, api):
    assert api.put("/api/sons/attente", content=wav_long(50)).status_code == 200
    s = Soiree(api, n=3)

    def arrive(prenom):
        s.entrer(prenom)
        r = api.put(s.url("arrivee"), headers={**s.tel[prenom], "Content-Type": "application/octet-stream"}, content=b"")
        assert r.status_code == 200, r.text

    e = Ecran(navigateur, {"width": 1280, "height": 720})
    e.contexte.add_init_script(ESPION)
    p = e.page
    journal = lambda: p.evaluate("window.__ATTENTE")  # noqa: E731
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").wait_for()
        with p.expect_response("**/api/sons/attente"):                          # déjà connecté : le fichier de l'hôte est chargé
            p.goto("about:blank")
            p.goto(serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        p.wait_for_timeout(1500)
        assert api.post("/api/tele", json={"action": "afficher", "ecran": "accueil", "soiree_id": s.id}).status_code == 200
        p.wait_for_function("() => window.__ATTENTE.length === 1", timeout=9000)
        p.wait_for_timeout(3500)
        arrive(PRENOMS[0])
        p.locator("[data-sachet]").wait_for(timeout=9000)
        p.wait_for_timeout(1200)
        assert [x[0] for x in journal()] == ["joue", "stop"], journal()        # coupée dès l'arrivée du sachet
        arrive(PRENOMS[1])                                                     # un second invité pendant l'animation
        p.locator(f"[data-carte^='{PRENOMS[1]}']").wait_for(timeout=20000)
        p.wait_for_timeout(4000)                                               # une lecture de l'état au moins (3 s)
        assert len(journal()) == 2, journal()                                  # rien entre deux sachets, ni pendant
        p.locator("[data-sachet]").wait_for(state="detached", timeout=20000)
        p.wait_for_function("() => window.__ATTENTE.length === 3", timeout=1500)
        (_, d0, t0), (_, _, t1), (quoi, ou, _) = journal()
        assert quoi == "joue" and abs(ou - (d0 + t1 - t0 - 0.65)) < 0.6, journal()      # là où elle en était (fondu : 0,5 s + 0,15)
        p.wait_for_timeout(3500)
        assert len(journal()) == 3, journal()
        e.verifier("musique-attente-reprise")
    finally:
        e.contexte.close()
