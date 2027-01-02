"""1.84.2 à l'écran : « Essayer sur cet appareil » montre le « 12 » de la prochaine soirée sur tous ses écrans, pas celui du décor. Tout est inventé."""
import pytest

from app import main
from tests.conftest import Soiree
from tests.test_ecrans import PC, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401
from tests.test_ecrans_essai_177 import rituel, wav_long  # noqa: F401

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


def test_l_invite_lit_les_clins_d_oeil(serveur, navigateur, api, rituel):  # noqa: F811
    """Le film des écrans des invités ouvre l'épingle : le décor, le « 12 » de la soirée et les clins d'œil."""
    s = Soiree(api, n=2, ouvrir=False)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission='demi1', habillage=?, annee=2027, concours='Eurovision', ville='Burgas', pays_hote='BG' WHERE id=?", (LG, s.id))
    e = Ecran(navigateur, PC)
    p = e.page
    try:
        entrer(p, f"{serveur}/#/habillage?emission=demi1")
        p.locator(f"[data-decor-essai='{LG}']").wait_for()
        p.locator("[data-essayer-ici]").click()
        p.locator("[data-montrer='accueil']").wait_for(timeout=20000)
        choix = p.locator("[data-montrer-ecran]")
        choix.select_option(next(o.get_attribute("value") for o in choix.locator("option").all() if "clins d" in o.text_content()))
        feuille = p.frame_locator("iframe[src*='film=decor']").locator("[data-clins-feuille]")
        feuille.get_by_text("Les clins d'œil à repérer").wait_for(timeout=15000)
        assert "2027-burgas" in feuille.locator("[data-pourquoi-douze] img").get_attribute("src")
        p.wait_for_timeout(1500)
        e.verifier("1842-clins")
        p.wait_for_function("document.querySelector('[data-montrer]').dataset.montrer === 'invite-classement'", timeout=40000)
    finally:
        e.contexte.close()
        api.delete(f"/api/soirees/{s.id}")


ESPION_ATTENTE = """(() => { window.__departs = 0; const v = AudioBufferSourceNode.prototype.start
  AudioBufferSourceNode.prototype.start = function (...a) { if (this.buffer && Math.abs(this.buffer.duration - 8) < 0.3) window.__departs++; return v.apply(this, a) } })()"""


@pytest.mark.parametrize("emission", ("demi1", "demi2", "finale"))
def test_la_musique_des_jumeaux_ne_repart_pas(serveur, navigateur, api, rituel, emission):  # noqa: F811
    """Elle repartait de zéro à chaque lecture de l'état, environ une fois par seconde."""
    assert api.put(f"/api/sons/attente_{emission}", content=wav_long(8)).status_code == 200
    e = Ecran(navigateur, PC)
    e.contexte.add_init_script(ESPION_ATTENTE)
    p = e.page
    try:
        entrer(p, f"{serveur}/#/habillage?emission={emission}")
        p.locator("[data-essayer-ici]").click()
        p.locator("[data-montrer='accueil']").wait_for(timeout=20000)
        p.locator("[data-montrer-rester]").click()
        choix = p.locator("[data-montrer-ecran]")
        choix.select_option(next(o.get_attribute("value") for o in choix.locator("option").all() if "jumeaux de vote" in o.text_content()))
        p.wait_for_timeout(2500)
        departs = lambda: sum(f.evaluate("window.__departs ?? 0") for f in p.frames)          # noqa: E731 (le cadre emprunte le son de la page)
        avant = departs()
        assert avant >= 1, "la musique d'attente joue"
        p.wait_for_timeout(5000)
        assert departs() - avant <= 1, "au plus le bouclage du morceau"
    finally:
        e.contexte.close()
        if emission != "demi1":
            api.delete(f"/api/sons/attente_{emission}")


def test_burgas_garde_son_decor_et_ses_drapeaux_au_podium(serveur, navigateur, api, rituel):  # noqa: F811
    """L'heure du décor passait sous zéro juste après l'ouverture de la page : le dessin échouait, tout repassait en cœurs."""
    e = Ecran(navigateur, PC)
    p, dits = e.page, []
    p.on("console", lambda m: dits.append(m.text) if "retour aux cœurs" in m.text else None)
    s = Soiree(api, n=2, ouvrir=False)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission='demi1', habillage='2027-burgas', annee=2027, concours='Eurovision', ville='Burgas', pays_hote='BG' WHERE id=?", (s.id,))
    try:
        entrer(p, f"{serveur}/#/habillage?emission=demi1")
        p.locator("[data-decor-essai='2027-burgas']").wait_for()
        p.locator("[data-essayer-ici]").click()
        p.locator("[data-montrer='accueil']").wait_for(timeout=20000)
        choix = p.locator("[data-montrer-ecran]")
        choix.select_option(next(o.get_attribute("value") for o in choix.locator("option").all() if "Le podium" in o.text_content()))
        p.locator("[data-montrer-rester]").click()
        cadre = next(f for f in p.frames if "visite=1" in f.url)
        # la marche du vainqueur : le bleu, le rouge et le vert de l'Azerbaïdjan
        cadre.wait_for_function("""() => { const c = document.querySelector('canvas[data-coeurs]'); if (c?.dataset.scene !== 'podium') return false
          const g = c.getContext('2d'), lu = (v) => [...g.getImageData(c.width * 0.44, c.height * v, 1, 1).data], [b, r, t] = [0.33, 0.4, 0.47].map(lu)
          return b[2] > b[0] + 40 && r[0] > r[1] + 60 && t[1] > t[2] + 30 }""", timeout=20000)
        e.verifier("1842-podium-burgas")
        assert dits == []
    finally:
        e.contexte.close()
        api.delete(f"/api/soirees/{s.id}")
