"""1.71 : la télé joue le mode d'emploi en chanson, garde sa dernière image, puis le générique ; illisible, l'ancien mode d'emploi. Personnes inventées."""
import pytest

from tests.test_chanson_171 import video
from tests.test_ecrans import ouvrir_pave, TELEPHONE, navigateur, serveur  # noqa: F401
from tests.test_ecrans_ouverture_121 import TELE, api  # noqa: F401
from tests.test_ecrans_video_170 import en_emission, fermer, page  # noqa: F401 — `fermer` : les pages, après chaque test


@pytest.mark.parametrize("casse", [False, True], ids=["elle-se-lit", "elle-ne-se-lit-pas"])
def test_chanson(serveur, navigateur, api, tmp_path, casse):  # noqa: F811
    sid = en_emission(api, "Chanson " + ("cassée" if casse else "entière"))
    # déposée par les Réglages, comme le propriétaire
    video(tmp_path / "mode emploi.webm", 6)
    reg = page(serveur, navigateur, "/#/habillage", TELEPHONE)
    reg.page.locator("[data-onglet-emission='repli']").click()
    ligne = reg.page.locator("[data-element='mode_emploi']")
    ouvrir_pave(reg.page, "mode_emploi")
    ligne.locator("[data-deposer=mode_emploi]").set_input_files(str(tmp_path / "mode emploi.webm"))
    ligne.get_by_text("« mode emploi.webm » est déposé.").wait_for(timeout=15000)
    reg.verifier("reglages-chanson" + ("-2" if casse else ""))
    tele = page(serveur, navigateur, "/#/tele", TELE, "try { delete window.VideoEncoder } catch (e) {}")
    t = tele.page
    if casse:
        t.route("**/api/videos/mode_emploi*", lambda r: r.fulfill(status=200, content_type="video/webm", body=b"rien"))
    api.post("/api/tele", json={"action": "accueil", "soiree_id": sid})
    t.locator("[data-allumer]").click()
    r = api.post(f"/api/soirees/{sid}/deroule", json={"action": "etape", "cible": "lancement"})
    assert r.status_code == 200, r.text
    api.post(f"/api/soirees/{sid}/deroule", json={"action": "continuer"})
    tel = page(serveur, navigateur, f"/#/soiree/{sid}", TELEPHONE)
    r = api.post(f"/api/soirees/{sid}/deroule", json={"action": "maintenant", "sans": True})
    assert r.status_code == 200, r.text
    if casse:
        t.locator(".mode").wait_for(timeout=30000)
        assert api.get(f"/api/soirees/{sid}/deroule").json()["phase"] == "mode_emploi"
        assert t.locator("[data-chanson]").count() == 0
    else:
        t.get_by_text("Regardez la télé !").wait_for(timeout=15000)
        t.wait_for_timeout(1500)
        tele.verifier("chanson-avant")
        t.locator('[data-chanson="joue"]').wait_for(timeout=15000)
        assert t.evaluate("document.querySelector('[data-chanson] video').muted") is False
        tel.page.get_by_text("Mode d'emploi en chanson à la télé").wait_for(timeout=5000)
        t.wait_for_timeout(1500)
        tele.verifier("chanson-tele")
        tel.verifier("chanson-telecommande")
        # (sans hymne dans ce test : la suite vient aussitôt)
        t.wait_for_function("!document.querySelector('[data-chanson]')", timeout=25000)
        assert api.get(f"/api/soirees/{sid}/deroule").json()["phase"] != "depart", "pas de décompte après elle"
    api.delete("/api/videos/mode_emploi")


def test_le_generique_suit_la_chanson_sans_trou(serveur, navigateur, api, tmp_path):  # noqa: F811
    """1.72 : le NAS met trois secondes à servir la vidéo : elle est lue d'avance, le générique part dès la fin de la chanson."""
    import time
    sid = en_emission(api, "Sans trou")
    assert api.put("/api/videos/mode_emploi", content=video(tmp_path / "c.webm", 8)).status_code == 200
    assert api.put("/api/videos/generique_finale", content=video(tmp_path / "g.webm", 6)).status_code == 200
    assert api.put("/api/sons/hymne", content=son_essai(tmp_path / "h.wav")).status_code == 200
    try:
        tele = page(serveur, navigateur, "/#/tele", TELE, "try { delete window.VideoEncoder } catch (e) {}")
        t = tele.page
        demandes = []

        def lent(r):
            demandes.append(r.request.url)
            time.sleep(3)
            r.continue_()
        t.route("**/api/videos/generique_finale*", lent)
        api.post("/api/tele", json={"action": "accueil", "soiree_id": sid})
        t.locator("[data-allumer]").click()
        assert api.post(f"/api/soirees/{sid}/deroule", json={"action": "etape", "cible": "lancement"}).status_code == 200
        api.post(f"/api/soirees/{sid}/deroule", json={"action": "continuer"})
        assert api.post(f"/api/soirees/{sid}/deroule", json={"action": "maintenant", "sans": True}).status_code == 200
        t.locator('[data-chanson="joue"]').wait_for(timeout=30000)
        t.evaluate("""() => { window.trou = null; let fin = 0
          setInterval(() => {
            if (!fin && document.querySelector('[data-chanson="finie"]')) fin = performance.now()
            const v = document.querySelector('[data-ouverture="generique"] video')
            if (fin && window.trou === null && v && v.currentTime > 0.05) window.trou = performance.now() - fin
          }, 20) }""")
        t.wait_for_function("window.trou !== null", timeout=30000)
        trou = t.evaluate("window.trou")
        print("trou :", round(trou), "ms")
        assert t.evaluate("document.querySelector('[data-ouverture] video').src").startswith("blob:")
        assert trou < 2000
        tele.verifier("generique-apres-chanson")
    finally:
        for v in ("mode_emploi", "generique_finale"):
            api.delete(f"/api/videos/{v}")
        api.delete("/api/sons/hymne")


def son_essai(chemin):
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=5", str(chemin)], check=True)
    return chemin.read_bytes()
