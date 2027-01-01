"""1.76 à l'écran : la page « Calage du sachet » (PC et téléphone), l'arrivée qui suit les repères, dans la page et en soirée ; l'écran d'import."""
import json
import zipfile

import pytest

from app import main
from tests.conftest import Soiree, connecter
from tests.test_ecrans import ouvrir_pave, PC, TELEPHONE, Ecran, jouer_ici, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer, wav_long  # noqa: F401
from tests.test_sachet_cale_176 import CALE, sachet


@pytest.fixture()
def cale(api):  # noqa: F811
    connecter(api)
    assert api.put("/api/sons/ouverture_demi1", params={"titre": "Sachet"}, content=wav_long(13)).status_code == 200
    yield
    api.delete("/api/sons/ouverture_demi1")
    api.put("/api/reglages", json={"ouverture_reperes_demi1": "", "calages_a_refaire": "", "calages_musiques": ""})


HEURE = """() => { const s = document.querySelector('[data-sachet]'); if (!s) return null
  const a = s.getAnimations({ subtree: true }).filter((x) => x.effect.getTiming().duration === 13000); return [Math.min(...a.map((x) => x.currentTime)), Math.max(...a.map((x) => x.currentTime)), a[0].playbackRate] }"""


@pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)), ids=["pc", "telephone"])
def test_176_page_et_arrivee(serveur, navigateur, api, cale, taille, tactile):  # noqa: F811
    e = Ecran(navigateur, taille, tactile=tactile)
    p = e.page
    try:
        entrer(p, serveur + "/#/reglages?emission=demi1")          # une ancienne adresse mène au bon écran (1.82)
        ouvrir_pave(p, "ouverture")
        p.locator("[data-element='ouverture'] [data-caler]").click()
        p.get_by_role("heading", name="Calage du sachet · Première demi-finale").wait_for()
        for k, v in CALE.items():
            p.locator(f"#cal-{k}").fill(f"{v / 1000:.2f}")
            p.locator(f"#cal-{k}").press("Tab")
        e.verifier(f"176-calage-sachet-{taille['width']}")
        # l'animation suit les repères, avant même d'enregistrer
        p.evaluate("() => { window.__vus = []; const d = performance.now(); let t0 = 0; setInterval(() => { const h = (" + HEURE + ")(); if (!h) return; t0 ||= performance.now() - h[0]; window.__vus.push([performance.now() - t0, ...h]) }, 50) }")
        p.locator("[data-voir-arrivee]").click()
        p.locator("[data-arrivee-calage] [data-sachet]").wait_for()
        p.wait_for_timeout(7600)
        e.verifier(f"176-arrivee-{taille['width']}")
        p.locator("[data-arrivee-calage]").wait_for(state="detached", timeout=12000)
        vus = p.evaluate("window.__vus")
        # le temps entre deux moments : celui de la musique (la première image peut tarder, le premier repère remet à l'heure)
        quand = lambda visuel: next(v[0] for v in vus if v[1] >= visuel)  # noqa: E731
        moments = [quand(x) for x in (3900, 6500, 10080, 11180)]
        for a, b, voulu in zip(moments, moments[1:], (3360, 3760, 1270)):
            assert abs(b - a - voulu) < 250, (moments, [[round(z, 2) for z in v] for v in vus[::12]])
        assert max(v[2] - v[1] for v in vus) < 60                                       # toutes les couches ensemble
        p.locator("[data-enregistrer-calage]").click()
        p.get_by_text("la prochaine arrivée les prend").wait_for()
        assert sachet(api)["reperes"] == CALE
        # l'arrêt
        p.locator("[data-voir-arrivee]").click()
        p.locator("[data-arreter-arrivee]").click()
        p.locator("[data-arrivee-calage]").wait_for(state="detached")
    finally:
        e.contexte.close()


def test_176_la_soiree_prend_le_calage(serveur, navigateur, api, cale):  # noqa: F811
    """Un invité arrive pour de vrai : la carte suit le calage de l'émission de la soirée."""
    api.put("/api/reglages", json={"ouverture_reperes_demi1": CALE})
    s = Soiree(api, n=3)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission='demi1' WHERE id=?", (s.id,))
    s.entrer("Aglaé")
    e = Ecran(navigateur, PC)
    p = e.page
    try:
        entrer(p, serveur + f"/#/soiree/{s.id}")
        p.reload()
        if p.get_by_role("button", name="Passer l'ouverture").count():
            p.get_by_role("button", name="Passer l'ouverture").click()
        jouer_ici(p, "accueil")
        p.get_by_alt_text("QR code du lien des invités").wait_for()
        p.wait_for_timeout(3500)
        s.entrer("Barnabé")
        assert api.put(s.url("arrivee"), headers=s.tel["Barnabé"], content=b"").status_code == 200
        p.locator("[data-sachet]").wait_for(timeout=9000)
        p.wait_for_timeout(5500)
        allure = p.evaluate(HEURE)[2]
        assert abs(allure - 1400 / 2160) < 0.02, allure                        # entre la sortie de la carte et le visage : 1,4 s étirée sur 2,16 s
    finally:
        e.contexte.close()


def test_176_ecran_d_import_lisible(serveur, navigateur, api, tmp_path):  # noqa: F811
    connecter(api)
    z = tmp_path / "c.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("configuration.json", json.dumps({"appli": "douze-points", "version": "1.75.0", "reglages": {
            "calages_a_refaire": {"hymne_demi1": False}, "titres_fichiers": {"hymne_demi1": "Un", "attente": "Deux"}, "ouverture_reperes_demi1": json.dumps(CALE),
            "devoilement_reperes_finale": '{"jury":10160,"public":23780,"revelation":121730,"remontee":135000,"victoire":148600,"podium":155320,"fin":162000}'}}))
    e = Ecran(navigateur, TELEPHONE, tactile=True)
    p = e.page
    try:
        entrer(p, serveur + "/#/reglages")
        p.locator("[data-importer-config]").set_input_files(str(z))
        vu = p.locator("[data-import-vu]")
        vu.wait_for()
        if not vu.locator("li").first.is_visible():
            vu.get_by_role("button", name="Ce que l'import changerait").click()
        texte = vu.inner_text()
        assert "[object" not in texte and '{"' not in texte and "calé, 7 repères" in texte and "calé, 5 repères" in texte and "2 titres" in texte, texte
        e.verifier("176-import")
        vu.get_by_role("button", name="Annuler").click()
    finally:
        e.contexte.close()


@pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)), ids=["pc", "telephone"])
def test_176_paves_repliables(serveur, navigateur, api, taille, tactile):  # noqa: F811
    e = Ecran(navigateur, taille, tactile=tactile)
    p = e.page
    pave = lambda titre: p.locator("[data-pave]").filter(has=p.locator(f"[data-plier='{titre}']"))  # noqa: E731
    try:
        entrer(p, serveur + "/#/reglages")
        p.locator("[data-plier='Concours']").click()
        assert pave("Concours").get_by_role("heading").inner_text() == "Concours" and "La liste proposée" in pave("Concours").inner_text()
        assert not pave("Concours").get_by_label("Nom d'un nouveau concours").is_visible()
        p.reload()                                                                      # le choix reste
        p.locator("[data-plier='Concours'][aria-expanded='false']").wait_for()
        p.locator("[data-plier-tout]").click()
        n = p.locator("[data-plier]").count()
        assert n >= 8 and p.locator("[data-plier][aria-expanded='false']").count() == n
        # partout, seuls le titre et la description restent
        assert p.locator("[data-pave] input:visible, [data-pave] select:visible").count() == 0
        restes = p.evaluate('''() => [...document.querySelectorAll('[data-pave]')].flatMap((s) => [...s.querySelectorAll('*')].filter((e) => e.checkVisibility()
          && !e.closest('[data-garde], [data-plier]') && !('corps' in e.dataset)).map((e) => e.className))''')
        assert restes == []
        p.wait_for_timeout(300)
        e.verifier(f"176-paves-{taille['width']}")
        p.goto(serveur + "/#/reglages?emission=demi1")                                  # 1.82 : les émissions sont dans Habillage
        p.locator("[data-onglet-emission='demi1']").wait_for()
        assert p.evaluate("location.hash") == "#/habillage?emission=demi1"
        p.goto(serveur + "/#/reglages")
        p.get_by_role("button", name="Tout déplier").click()
        assert pave("Concours").get_by_label("Nom d'un nouveau concours").is_visible()
    finally:
        e.contexte.close()
