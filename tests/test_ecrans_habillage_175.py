"""1.75 à l'écran : « Habillage des émissions » (Réglages, PC et téléphone), la vidéo avant le dévoilement, « Essayer cette émission » à la télé et
sur l'appareil, la ligne de la soirée. Fichiers fabriqués, personnes inventées."""
import re

import pytest

from app import auth, main
from tests.conftest import Soiree, connecter
from tests.test_chanson_171 import video
from tests.test_ecrans import ouvrir_pave, PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer, wav_long  # noqa: F401
from tests.test_ecrans_ouverture_121 import TELE

SONS = ("attente", "ouverture_demi1", "hymne", "hymne_demi1", "devoilement", "chant_demi1")
VIDEOS = ("generique", "mode_emploi", "avant_devoilement", "avant_devoilement_demi1")
# les sons lancés en boucle, et tous les sons, par leur durée
ESPION = """window.__BOUCLES = []; window.__SONS = []; const P = AudioBufferSourceNode.prototype, d = P.start
  P.start = function () { (this.loop ? window.__BOUCLES : window.__SONS).push(Math.round(this.buffer.duration)); return d.apply(this, arguments) }"""


@pytest.fixture(autouse=True)
def propre(api):  # noqa: F811
    def vider():
        for n in SONS:
            api.delete(f"/api/sons/{n}")
        for n in VIDEOS:
            api.delete(f"/api/videos/{n}")
        api.put("/api/reglages", json={"noms_habillages": "", "hymne_reperes": "", "hymne_reperes_demi1": "", "calages_a_refaire": "", "calages_musiques": ""})
        api.post("/api/tele/essai-fini")
        with main.base(main.cfg().data) as cx:                          # les soirées d'avant ne bloquent pas l'essai
            cx.execute("UPDATE soiree SET etat='revelee' WHERE etat IN ('ouverte','devoilement')")
        api.post("/api/tele", json={"action": "veille"})
    connecter(api)
    vider()
    yield
    vider()


@pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)), ids=["pc", "telephone"])
def test_la_section(serveur, navigateur, api, tmp_path, taille, tactile):  # noqa: F811
    nom = taille["width"]
    assert api.put("/api/sons/hymne", params={"titre": "Hymne d'avant"}, content=wav_long(9)).status_code == 200
    assert api.put("/api/reglages", json={"hymne_reperes": {"titre": 4000}}).status_code == 200
    e = Ecran(navigateur, taille, tactile=tactile)
    p = e.page
    ligne = lambda k: p.locator(f"[data-element='{k}']")  # noqa: E731

    def poser(k, fichier):
        ouvrir_pave(p, k)
        ligne(k).locator(f"[data-deposer='{k}']").set_input_files(str(fichier))
        ligne(k).get_by_text(f"« {fichier.name} » est déposé.").wait_for(timeout=20000)
    try:
        entrer(p, serveur + "/#/habillage?emission=demi1")
        p.locator("[data-onglet-emission='demi1'][aria-pressed='true']").wait_for()
        assert [x.get_attribute("data-element") for x in p.locator("[data-element]").all()] == ["attente", "ouverture", "mode_emploi", "generique", "hymne", "avant", "devoilement", "jumeaux", "telephones"]
        ouvrir_pave(p, "hymne")
        assert ligne("hymne").get_attribute("data-etat") == "repli" and "Hymne d'avant.wav · 9 s" in ligne("hymne").inner_text()
        assert ligne("hymne").locator("[data-caler]").get_attribute("href") == "#/habillage/calage"
        # un son, deux vidéos, un nom
        son = tmp_path / "Sachet - Demi 1.wav"
        son.write_bytes(wav_long(3))
        poser("ouverture", son)
        film = tmp_path / "Notes - Demi 1.webm"
        video(film, 3)
        poser("avant", film)
        hymne = tmp_path / "Hymne - Demi 1.wav"
        hymne.write_bytes(wav_long(11))
        poser("hymne", hymne)
        assert p.locator("[data-prets]").get_attribute("data-prets") == "3"
        ligne("hymne").locator("[data-calage-de='herite']").wait_for()
        api.put("/api/reglages", json={"hymne_reperes_demi1": {"titre": 5000}})
        hymne.write_bytes(wav_long(12))
        poser("hymne", hymne)
        ligne("hymne").locator("[data-calage-de='a_refaire']").wait_for()
        assert "celui du repli sert en attendant" in ligne("hymne").inner_text()
        p.locator("[data-nom-habillage]").fill("La forêt")
        p.locator("[data-nom-habillage]").press("Enter")
        p.locator("[data-onglet-emission='demi1']", has_text="La forêt").wait_for()
        p.locator("[data-habillage-emissions]").scroll_into_view_if_needed()
        e.verifier(f"175-habillage-{nom}")
        ligne("devoilement").scroll_into_view_if_needed()
        e.verifier(f"175-habillage-bas-{nom}")
        # l'icône récupère le fichier déposé
        with p.expect_download() as d:
            ouvrir_pave(p, "ouverture")
            ligne("ouverture").locator("[data-recuperer='son']").click()
        assert d.value.suggested_filename.startswith("Sachet - Demi 1") and open(d.value.path(), "rb").read() == wav_long(3)
        # voir, puis le mauvais genre de fichier, puis retirer
        ouvrir_pave(p, "avant")
        ligne("avant").get_by_role("button", name="Voir").click()
        ligne("avant").locator("video").wait_for()
        ligne("generique").locator("[data-deposer-vite]").set_input_files(str(son))
        ligne("generique").get_by_role("alert").filter(has_text="Il faut une vidéo ici").wait_for()
        retirer = ligne("avant").get_by_role("button", name="Retirer", exact=True)
        if tactile:
            retirer.tap()
            p.wait_for_timeout(700)
            ligne("avant").get_by_role("button", name="Valider").tap()
        else:
            retirer.click(delay=1700)
        ligne("avant").get_by_text("est retiré.").wait_for()
        assert ligne("avant").get_attribute("data-etat") == "appli" and p.locator("[data-prets]").get_attribute("data-prets") == "2"
        # la télé est éteinte : l'essai à la télé dit pourquoi, l'essai ici reste possible
        assert p.locator("[data-essayer-emission]").is_disabled() and "n'est pas allumé" in p.locator("[data-essai-raison]").inner_text()
        p.locator("[data-essayer-ici]").click()
        p.locator("[data-montrer='accueil']").wait_for(timeout=15000)
        p.wait_for_timeout(1500)
        e.verifier(f"175-essai-ici-{nom}")
        p.locator("[data-montrer-apres]").click()
        p.locator("[data-montrer='arrivee']").wait_for()
        p.get_by_role("button", name="Fermer", exact=True).click()
        assert p.locator("[data-montrer]").count() == 0
    finally:
        e.contexte.close()


def test_la_ligne_de_la_soiree(serveur, navigateur, api):  # noqa: F811
    s = Soiree(api, n=2, ouvrir=False)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission='demi2' WHERE id=?", (s.id,))
    api.put("/api/sons/hymne_demi2", content=wav_long(4))
    e = Ecran(navigateur, TELEPHONE, tactile=True)
    p = e.page
    try:
        entrer(p, f"{serveur}/#/soiree/{s.id}")
        lien = p.locator("[data-habillage-emission='demi2']")
        lien.wait_for()
        assert re.sub(r"\s+", " ", lien.inner_text()) == "Habillage : La fièvre 7 manquent"
        lien.scroll_into_view_if_needed()
        e.verifier("175-ligne-soiree")
        lien.click()
        p.locator("[data-onglet-emission='demi2'][aria-pressed='true']").wait_for()
        p.wait_for_function("document.querySelector('[data-habillage-emissions]').getBoundingClientRect().top < 200")
    finally:
        e.contexte.close()
        api.delete("/api/sons/hymne_demi2")


def soiree_a_l_emission(api):  # noqa: F811
    s = Soiree(api, n=3)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission='demi1' WHERE id=?", (s.id,))
    sid = api.post(f"/api/soirees/{s.id}/test", json={}).json()["id"]
    api.post("/api/tele", json={"action": "accueil", "soiree_id": sid})
    return sid


@pytest.mark.parametrize("cas", ["lue", "cassee", "sans"])
def test_la_video_avant_le_devoilement(serveur, navigateur, api, tmp_path, cas):  # noqa: F811
    if cas != "sans":
        assert api.put("/api/videos/avant_devoilement_demi1", content=video(tmp_path / "a.webm", 3)).status_code == 200
    sid = soiree_a_l_emission(api)
    e = Ecran(navigateur, TELE)
    e.contexte.add_init_script(ESPION)
    t = e.page
    if cas == "cassee":
        t.route("**/api/videos/avant_devoilement*", lambda r: r.fulfill(status=200, content_type="video/webm", body=b"rien"))
    try:
        entrer(t, serveur + "/#/tele")
        t.locator("[data-allumer]").click()
        r = api.post(f"/api/soirees/{sid}/deroule", json={"action": "etape", "cible": "emission"})
        assert r.status_code == 200, r.text
        api.post(f"/api/soirees/{sid}/test/voter")
        t.wait_for_timeout(2500)
        assert t.locator("[data-avant-video]").count() == 0, "pas avant l'étape"
        r = api.post(f"/api/soirees/{sid}/deroule", json={"action": "devoiler", "sans": True})
        assert r.status_code == 200, r.text
        assert api.get(f"/api/soirees/{sid}/deroule").json()["phase"] == "preparation_devoilement"
        if cas != "lue":
            t.locator("[data-chant]").first.wait_for(timeout=20000)
            t.wait_for_function("window.__BOUCLES.length > 0", timeout=20000)
            assert t.locator("[data-avant-video]").count() == 0 and 3 not in t.evaluate("window.__BOUCLES")
            e.verifier(f"175-avant-{cas}")
            return
        t.locator("[data-avant-video='joue']").wait_for(timeout=15000)
        assert t.locator("[data-chant]").count() == 0 and t.evaluate("window.__BOUCLES.at(-1)") == 3
        # une boucle, sans fin : après deux tours et demi, elle joue toujours, et rien ne part tout seul
        t.wait_for_timeout(7500)
        assert t.evaluate("(() => { const v = document.querySelector('[data-avant-video] video'); return v.loop && !v.paused && !v.ended })()")
        assert api.get(f"/api/soirees/{sid}/deroule").json()["phase"] == "preparation_devoilement"
        assert t.evaluate("window.__BOUCLES.filter((x) => x === 3).length") == 1, "le son boucle sans être relancé"
        e.verifier("175-avant-lue")
        # l'hôte lance : fondu, puis le dévoilement, sans repasser par le chant de l'appli
        t.evaluate("""window.__CHANT = 0; new MutationObserver(() => { if (document.querySelector('[data-chant]')) window.__CHANT++ })
                      .observe(document.body, { childList: true, subtree: true })""")
        r = api.post(f"/api/soirees/{sid}/deroule", json={"action": "partir", "sans": True})
        assert r.status_code == 200, r.text
        t.locator("[data-tele-devoilement]").wait_for(timeout=20000)
        t.locator("[data-avant-video]").wait_for(state="detached", timeout=20000)
        assert t.evaluate("window.__CHANT") == 0
        e.verifier("175-avant-partie")
    finally:
        e.contexte.close()


def test_essayer_a_la_tele(serveur, navigateur, api, tmp_path):  # noqa: F811
    for nom, s in (("attente", 50), ("hymne_demi1", 41), ("devoilement", 170)):
        assert api.put(f"/api/sons/{nom}", content=wav_long(s)).status_code == 200
    assert api.put("/api/videos/generique", content=video(tmp_path / "g.webm", 12)).status_code == 200
    assert api.put("/api/videos/avant_devoilement_demi1", content=video(tmp_path / "a.webm", 12)).status_code == 200
    avant = len(api.get("/api/soirees").json())
    e = Ecran(navigateur, TELE)
    e.contexte.add_init_script(ESPION)
    # comme au salon : l'écran ouvert par le programme du PC, sans mot de passe (auth.COOKIE_ECRAN)
    e.contexte.add_cookies([{"name": auth.COOKIE_ECRAN, "value": main.ETAT["sessions"].creer_ecran(), "url": serveur}])
    t, refus = e.page, []
    t.on("response", lambda r: refus.append((r.status, r.url)) if r.status in (401, 403) else None)
    try:
        t.goto(serveur + "/#/tele")
        t.locator("[data-allumer]").click()
        t.wait_for_timeout(1500)
        assert api.post("/api/emissions/demi1/essai").status_code == 200
        vus = []
        boite = t.locator("[data-montrer]")
        boite.wait_for(timeout=15000)
        for _ in range(600):
            if not boite.count():
                break
            try:
                k = boite.get_attribute("data-montrer", timeout=500)
            except Exception:  # noqa: BLE001 — l'essai vient de finir
                break
            if k not in vus:
                vus.append(k)
                if k in ("hymne-titre", "attente", "vainqueur"):
                    t.wait_for_timeout(1500)
                    e.verifier(f"175-essai-{k}")
            t.wait_for_timeout(200)
        assert [k for k in vus if k != "chargement"] == ["accueil", "arrivee", "mode-emploi", "generique", "hymne-titre", "hymne-defile", "attente", "stop", "vainqueur", "podium"], vus
        assert refus == []
        t.wait_for_timeout(1000)
        etat = api.get("/api/tele").json()
        assert not etat.get("essai") and etat["ecran"] == "veille" and len(api.get("/api/soirees").json()) == avant
        # la télé a toujours son son après l'essai
        assert t.evaluate("window.__DOUZE_POINTS_CONTEXTE") is None
        s = soiree_a_l_emission(api)
        t.wait_for_function("window.__BOUCLES.includes(50)", timeout=20000)
        assert s
    finally:
        e.contexte.close()
