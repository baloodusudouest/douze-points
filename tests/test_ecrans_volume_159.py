"""1.59 : les habillages à photo jouent la soirée en volume (WebGL, ici sans carte graphique et en tout petit) : chaque moment du
dévoilement a sa scène, l'arrivée remplace le sachet, l'ouverture suit l'hymne, et rien ne casse."""
import io
import shutil
import time

import pytest
from PIL import Image

playwright = pytest.importorskip("playwright.sync_api")

from tests.conftest import PRENOMS  # noqa: E402
from tests.test_ecrans import FAUX_AUDIO, Ecran, serveur  # noqa: F401,E402
from tests.test_ecrans_141 import api, entrer, wav_long  # noqa: F401,E402
from tests.test_ecrans_139 import film_a_jour, images  # noqa: E402
from tests.test_ecrans_habillages_151 import AUTRES, Grande  # noqa: E402
from tests.test_ecrans_hymne_128 import _jpeg, wav_de_demo  # noqa: E402

VOLUME = """window.__DOUZE_POINTS_SPECTACLE = { largeur: 320, samples: 0, lent: false };"""
# sans carte graphique, une scène met une à deux secondes à venir : des moments plus longs que dans les autres tests
LENTS = {"jury": 9000, "public": 17000, "revelation": 36000, "remontee": 45000, "victoire": 54000, "podium": 60000, "fin": 70000}
SANS_CARTE = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]


@pytest.fixture(scope="module")
def chrome3d():
    with playwright.sync_playwright() as p:
        try:
            chrome = shutil.which("google-chrome")
            nav = p.chromium.launch(args=SANS_CARTE, **({"executable_path": chrome} if chrome else {}))
        except Exception as e:
            pytest.skip(f"pas de navigateur pour les tests d'écran : {e}")
        yield nav
        nav.close()


@pytest.mark.parametrize("edition", ["2024-malmo-photo", "2014-copenhague-photo", "2024-malmo-3d", "2014-copenhague-3d", "rome-photo", "2021-rotterdam-photo", "paris-photo", "2010-oslo-3d", "2018-lisbonne-3d"])
def test_la_soiree_en_volume(serveur, chrome3d, api, edition):
    assert api.put("/api/sons/devoilement", content=wav_long(71)).status_code == 200
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"devoilement_reperes": LENTS, "ouverture_style": "hymne"}).status_code == 200
    s = Grande(api)
    assert api.post("/api/tele", json={"action": "afficher", "ecran": "veille"}).status_code == 200
    assert api.put(f"/api/soirees/{s.id}/habillage", json={"habillage": edition}).status_code == 200
    geste = lambda a, **k: api.post(f"/api/soirees/{s.id}/deroule", json={"action": a, **k})            # noqa: E731
    e = Ecran(chrome3d, {"width": 1280, "height": 720})
    e.contexte.add_init_script(FAUX_AUDIO + VOLUME)
    dits = []
    e.page.on("console", lambda m: dits.append(m.text[:300]) if m.type in ("error", "warning") and "volume" in m.text else None)
    p, vue = e.page, lambda n: e.verifier(f"159-{edition}-{n}")                                       # noqa: E731
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        p.locator("[data-veille]").wait_for()
        assert geste("lancer").status_code == 200
        assert geste("continuer").status_code == 200
        p.get_by_alt_text("QR code du lien des invités").wait_for(timeout=9000)
        p.locator("[data-case]").first.wait_for()
        p.wait_for_timeout(6000)                                          # la 3D se charge pendant l'accueil
        vue("01-accueil")
        s.noter(PRENOMS[0], {1: 14})
        p.locator('[data-spectacle="arrivee"][data-moment="0"]').wait_for(timeout=15000)
        assert p.locator("[data-sachet]").count() == 0
        p.wait_for_timeout(7000)
        vue("02-arrivee")
        p.locator("[data-arrivee]").wait_for(state="detached", timeout=20000)
        for x in (*PRENOMS[1:], *AUTRES):
            s.noter(x, {1: 12})
        p.get_by_role("region", name="Mode d'emploi").wait_for(timeout=90000)
        p.evaluate("() => { window.__DOUZE_POINTS_HYMNE_FIGE = () => 100 }")
        assert geste("passer").status_code == 200
        p.locator("[data-depart]").wait_for(timeout=9000)
        assert geste("maintenant").status_code == 200
        p.locator("[data-hymne]:not([data-hymne='chargement'])").wait_for(timeout=60000)
        for n, t in (("ce-soir", "d.coups[0] + 1500"), ("titre", "d.titre + 2600"), ("hote", "d.impact + 2400"), ("logo", "d.montee + 1500"), ("competition", "d.competition + 1500"), ("defile", "d.cartonsA[3] + 700"),
                     ("groupe", "d.cartonsA.at(-1) + 1500"), ("les-invites", "d.invites.titre + 900"), ("invite", "d.invites.cartes + 5200"), ("ensemble", "d.invites.ensemble + 3000"), ("douze", "d.accord + 1200")):
            p.evaluate(f"() => {{ const t0 = performance.now(); window.__DOUZE_POINTS_HYMNE_FIGE = (d) => {t} + Math.min(900, performance.now() - t0) - 900 }}")          # le passage d'une scène à l'autre se joue
            p.wait_for_timeout(2500)
            vue(f"03-{n}")
        assert geste("passer").status_code == 200
        p.locator("[data-emission]").wait_for(timeout=9000)
        n = len(s.chansons)
        for k, x in enumerate((*PRENOMS, *AUTRES)):
            s.noter(x, {i: ((i * (k + 3)) % 41) / 2 for i in range(1, n + 1)}, commentaire="Avis inventé")
        assert all(s.envoyer(x).status_code == 200 for x in (*PRENOMS, *AUTRES))
        assert geste("devoiler").status_code == 200
        p.locator("[data-preparation-tele]").wait_for(timeout=9000)
        assert geste("partir").status_code == 200
        for m, nom in ((5, "stop"), (6, "jury"), (7, "public"), (8, "rebours"), (9, "remontee"), (10, "vainqueur"), (11, "podium")):
            p.locator(f'[data-spectacle="devoilement"][data-moment="{m}"]').wait_for(timeout=60000)
            p.wait_for_timeout(1600)
            assert dits == []
            vue(f"04-{m:02}-{nom}")
            if m == 6:                                                    # la télé l'apprend à sa prochaine lecture
                api.get("/api/tele?regarde=1")
            if m == 7:                                                    # 1.62 : la télécommande regarde : la télé envoie sa scène
                fin = time.monotonic() + 9
                while not api.get("/api/tele?regarde=1").json()["vue"] and time.monotonic() < fin:
                    p.wait_for_timeout(300)
                petite = Image.open(io.BytesIO(api.get("/api/tele/vue").content))
                assert petite.size == (640, 360) and petite.convert("L").getextrema()[1] > 120
        # la suite de la soirée est aux écrans habituels
        p.get_by_role("heading", name="Tout le monde debout !").wait_for(timeout=60000)
        assert p.locator("[data-spectacle]").count() == 0
        p.wait_for_timeout(1500)
        vue("05-debout")
    finally:
        print(dits, e.erreurs)          # lu quand le test échoue
        e.contexte.close()


@pytest.mark.parametrize("edition", ["2024-malmo-photo", "lot-et-garonne"])
def test_le_generique_se_filme_en_volume(serveur, chrome3d, api, tmp_path, edition):
    """Le PC tourne le film image par image, avec son moteur à lui, puis le rend ; aucune panne de la 3D."""
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    s = Grande(api)
    assert api.put(f"/api/soirees/{s.id}/habillage", json={"habillage": edition}).status_code == 200
    e = Ecran(chrome3d, {"width": 1400, "height": 900})
    dits = []
    e.page.on("console", lambda m: dits.append(m.text[:300]) if "volume" in m.text else None)
    e.contexte.add_init_script(FAUX_AUDIO + VOLUME + "window.__DOUZE_POINTS_TOURNAGE = { largeur: 320, hauteur: 180, fps: 1, debit: 300000 };")
    try:
        p = e.page
        entrer(p, serveur + f"/#/soiree/{s.id}")
        p.locator("[data-preparer-film]").click()
        p.locator('[data-tournage="fini"]').wait_for(state="attached", timeout=300000)
        film = api.get(f"/api/soirees/{s.id}/ouverture").json()["film"]
        assert film["a_jour"] and dits == [] and e.erreurs == []
        # 1.59.1 : le film était prêt avant l'arrivée et l'apéro : le PC y remet les deux photos, sans tout refaire
        assert api.post(f"/api/soirees/{s.id}/ouvrir").status_code == 200
        s.entrer(PRENOMS[0])
        avant = tmp_path / "avant.webm"
        avant.write_bytes(api.get(f"/api/soirees/{s.id}/ouverture/film").content)
        adresse = f"/invite/{s.jeton}/api/arrivee"
        assert api.put(adresse, content=_jpeg((20, 40, 230)), headers=s.tel[PRENOMS[0]]).status_code == 200
        assert api.get(f"/api/soirees/{s.id}/ouverture").json()["film"]["raccord"] == "invites"
        p.evaluate("() => { window.__n = new Set(); const v = VideoEncoder.prototype.encode; VideoEncoder.prototype.encode = function (...a) { window.__n.add(a[0].timestamp); return v.apply(this, a) } }")
        assert api.put(f"/api/soirees/{s.id}/apero", content=_jpeg((20, 220, 40))).status_code == 200
        film = film_a_jour(api, s.id)
        n, entier = p.evaluate("window.__n.size"), len(images(avant))
        assert 30 <= n <= 0.6 * entier, (n, entier)                    # images distinctes : le raccord peut se reprendre, jamais tout le film
        assert dits == [] and e.erreurs == []
        chemin = tmp_path / "film.webm"
        chemin.write_bytes(api.get(f"/api/soirees/{s.id}/ouverture/film").content)
        vues, r = images(chemin), film["reperes"]
        proche = lambda i, c: sum(all(abs(x - y) < 60 for x, y in zip(q, c)) for q in i.getdata()) / (320 * 180)            # noqa: E731
        assert proche(vues[int(r["convergence"] + 5)], (20, 220, 40)) > 0.15                                              # l'apéro, en grand
        bleu = lambda film: max(proche(i, (20, 40, 230)) for i in film[int(r["zooms"]):int(r["convergence"])])               # noqa: E731
        if edition == "lot-et-garonne":          # sa photo est dans un rond, et reste à la source de sa rivière
            total = lambda film: sum(proche(i, (20, 40, 230)) for i in film[int(r["zooms"]):int(r["convergence"])])            # noqa: E731
            assert total(vues) > total(images(avant)) + 0.02
        else:
            assert bleu(vues) > 0.01 > 3 * bleu(images(avant))                                                            # l'invité, dans son cadre
    finally:
        e.contexte.close()
        api.put("/api/reglages", json={"ouverture_style": "terre"})
        api.delete("/api/sons/hymne")
