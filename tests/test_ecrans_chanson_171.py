"""1.71 : la télé joue le mode d'emploi en chanson, garde sa dernière image, puis le générique ; illisible, l'ancien mode d'emploi. Personnes inventées."""
import pytest

from tests.test_chanson_171 import video
from tests.test_ecrans import TELEPHONE, navigateur, serveur  # noqa: F401
from tests.test_ecrans_ouverture_121 import TELE, api  # noqa: F401
from tests.test_ecrans_video_170 import en_emission, fermer, page  # noqa: F401 — `fermer` : les pages, après chaque test


@pytest.mark.parametrize("casse", [False, True], ids=["elle-se-lit", "elle-ne-se-lit-pas"])
def test_chanson(serveur, navigateur, api, tmp_path, casse):  # noqa: F811
    sid = en_emission(api, "Chanson " + ("cassée" if casse else "entière"))
    # déposée par les Réglages, comme le propriétaire
    video(tmp_path / "mode emploi.webm", 6)
    reg = page(serveur, navigateur, "/#/reglages", TELEPHONE)
    reg.page.locator("[data-chanson-fichier]").set_input_files(str(tmp_path / "mode emploi.webm"))
    reg.page.get_by_text("servira de mode d'emploi").wait_for(timeout=15000)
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
        t.locator('[data-chanson="finie"]').wait_for(timeout=15000)
        t.wait_for_function("!document.querySelector('[data-chanson]')", timeout=15000)
        assert api.get(f"/api/soirees/{sid}/deroule").json()["phase"] != "depart", "pas de décompte après elle"
    api.delete("/api/videos/mode_emploi")
