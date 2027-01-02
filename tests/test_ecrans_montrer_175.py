"""1.75 : « Montrer l'application » : tous les écrans et leurs sons sur le téléphone, sans rien écrire ni toucher la télé. Invités inventés."""
import pytest

from tests.conftest import Soiree, connecter
from tests.test_chanson_171 import video
from tests.test_ecrans import PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer, wav_long  # noqa: F401


# chaque son lancé, dans la page ou dans son cadre : [durée du fichier, position]
ESPION = """window.__LUS = window.__LUS || []; const P = AudioBufferSourceNode.prototype, d = P.start
  P.start = function (t, ou) { try { window.top.__LUS.push([Math.round(this.buffer.duration), Math.round(ou || 0)]) } catch (e) {} return d.apply(this, arguments) }"""


@pytest.fixture()
def fichiers(api, tmp_path):  # noqa: F811
    connecter(api)
    for nom, contenu in (("attente", wav_long(50)), ("hymne", wav_long(99)), ("devoilement_finale", wav_long(170))):
        assert api.put(f"/api/sons/{nom}", content=contenu).status_code == 200, nom
    for nom, s in (("mode_emploi_finale", 3), ("generique", 3)):
        assert api.put(f"/api/videos/{nom}", content=video(tmp_path / f"{nom}.webm", s)).status_code == 200
    yield
    for nom in ("attente", "hymne", "devoilement_finale"):
        api.delete(f"/api/sons/{nom}")
    for nom in ("mode_emploi_finale", "generique"):
        api.delete(f"/api/videos/{nom}")


def ouvrir(api, navigateur, serveur, taille, tactile):  # noqa: F811
    """Depuis la soirée test, là où l'hôte le cherche."""
    r = api.post(f"/api/soirees/{Soiree(api, n=3).id}/test", json={})
    assert r.status_code == 200, r.text
    e = Ecran(navigateur, taille, tactile=tactile)
    e.contexte.add_init_script(ESPION)
    p, ecrits = e.page, []
    entrer(p, f"{serveur}/#/soiree/{r.json()['id']}")
    p.locator("[data-bandeau-test]").wait_for()
    p.wait_for_timeout(800)
    e.verifier(f"175-montrer-bandeau-{taille['width']}")
    p.on("request", lambda r: ecrits.append(r.url) if r.method != "GET" or r.url.endswith("/visite/cartes") else None)      # ni écriture, ni vraie photo
    p.locator("[data-montrer-appli]").click()
    p.locator("[data-montrer]:not([data-montrer='chargement'])").wait_for(timeout=15000)
    return e, p, p.frame_locator("[data-montrer] iframe"), ecrits


def test_tout_se_deroule_avec_le_son(serveur, navigateur, api, fichiers):  # noqa: F811
    e, p, tele, ecrits = ouvrir(api, navigateur, serveur, TELEPHONE, True)
    avant = (api.get("/api/tele").json()["version"], len(api.get("/api/soirees").json()))
    lus = lambda: p.evaluate("window.__LUS")  # noqa: E731
    boite, choix = p.locator("[data-montrer]"), p.locator("[data-montrer-ecran]")
    aller = lambda nom: choix.select_option(label=next(o for o in choix.locator("option").all_inner_texts() if nom in o))  # noqa: E731
    try:
        noms = choix.locator("option").all_inner_texts()
        assert any("Mode d'emploi en chanson" in n for n in noms) and any("Le générique" in n for n in noms)
        aller("Accueil et QR code")
        tele.locator(".accueil .qr img").wait_for(timeout=15000)
        p.wait_for_function("window.__LUS.some((x) => x[0] === 50)", timeout=10000)
        e.verifier("175-montrer-accueil")
        # les vidéos se jouent dans la page, avec le son, puis la suite vient seule
        aller("Mode d'emploi en chanson")
        p.wait_for_function("(() => { const v = document.querySelector('[data-montrer] video'); return v && !v.muted && v.currentTime > 0.5 })()", timeout=10000)
        e.verifier("175-montrer-chanson")
        p.wait_for_function("document.querySelector('[data-montrer]').dataset.montrer === 'depart'", timeout=15000)
        aller("Le générique")
        p.wait_for_function("document.querySelector('[data-montrer]').dataset.montrer === 'hymne-titre'", timeout=20000)
        tele.locator("[data-hymne-son='1']").wait_for(timeout=20000)
        aller("L'hymne : les invités")
        p.wait_for_function("window.__LUS.some((x) => x[0] === 99 && x[1] >= 50)", timeout=20000)
        e.verifier("175-montrer-hymne")
        aller("On veut les notes")
        p.wait_for_function("(() => { const n = window.__LUS.length; return window.__LUS.at(-1)[0] > 20 && window.__LUS.at(-1)[0] < 30 && n })()", timeout=15000)
        aller("Les points du jury")
        p.wait_for_function("window.__LUS.some((x) => x[0] === 170)", timeout=15000)
        assert lus()[-1][0] == 170 and 9 <= lus()[-1][1] <= 13, lus()[-3:]          # au vrai repère du jury (10 s), pas celui de la visite
        aller("Le vainqueur")
        p.wait_for_function("window.__LUS.at(-1)[0] === 170 && window.__LUS.at(-1)[1] >= 148", timeout=15000)
        e.verifier("175-montrer-vainqueur")
        # changer d'écran : une seule musique à la fois ; rester dessus : il recommence au lieu de passer
        p.locator("[data-montrer-rester]").click()
        aller("Compte à rebours")
        p.wait_for_timeout(8000)
        assert boite.get_attribute("data-montrer") == "compte"
        p.locator("[data-montrer-rester]").click()
        p.locator("[data-montrer-avant]").click()
        assert boite.get_attribute("data-montrer") == "public"
        p.locator("[data-montrer-apres]").click()
        assert boite.get_attribute("data-montrer") == "compte"
        # téléphone couché : l'écran seul, les boutons au toucher
        p.set_viewport_size({"width": 844, "height": 390})
        p.wait_for_timeout(4600)
        assert p.locator("[data-montrer] footer").evaluate("e => getComputedStyle(e).opacity") == "0"
        e.verifier("175-montrer-couche")
        p.locator("[data-montrer] .scene").click(position={"x": 400, "y": 180})
        p.wait_for_timeout(400)
        assert p.locator("[data-montrer] footer").evaluate("e => getComputedStyle(e).opacity") == "1"
        e.verifier("175-montrer-couche-boutons")
        p.get_by_role("button", name="Fermer").click()
        assert boite.count() == 0 and p.evaluate("window.__DOUZE_POINTS_CONTEXTE") is None
        assert ecrits == []
    finally:
        e.contexte.close()
    assert (api.get("/api/tele").json()["version"], len(api.get("/api/soirees").json())) == avant


def test_sur_le_pc_sans_aucun_fichier(serveur, navigateur, api):  # noqa: F811
    connecter(api)
    e, p, tele, ecrits = ouvrir(api, navigateur, serveur, PC, False)
    try:
        noms = p.locator("[data-montrer-ecran] option").all_inner_texts()
        assert not any("chanson" in n or "générique" in n for n in noms)
        p.keyboard.press("ArrowRight")
        p.keyboard.press("ArrowRight")
        tele.locator(".accueil .qr img").wait_for(timeout=15000)
        e.verifier("175-montrer-pc")
        p.keyboard.press("Escape")
        assert p.locator("[data-montrer]").count() == 0 and ecrits == []
    finally:
        e.contexte.close()


@pytest.mark.parametrize("taille,tactile", ((TELEPHONE, True), (PC, False)))
def test_le_cote_invite(serveur, navigateur, api, fichiers, taille, tactile):  # noqa: F811
    """La vraie page des invités : on note, on lit, on range, on envoie ; rien ne part au serveur, la télé se tait."""
    e, p, tele, ecrits = ouvrir(api, navigateur, serveur, taille, tactile)
    try:
        p.locator("[data-montrer-ecran]").select_option(label=next(o for o in p.locator("[data-montrer-ecran] option").all_inner_texts() if "Accueil et QR" in o))
        p.wait_for_function("window.__LUS.some((x) => x[0] === 50)", timeout=10000)
        p.locator('[data-montrer-cote="invite"]').click()
        i, etapes = p.frame_locator("[data-demo-invite]"), p.locator("[data-invite-etape]")
        # 1. le prénom, les portraits dessinés, puis la photo
        i.get_by_text("Qui es-tu ?").wait_for(timeout=15000)
        assert i.locator("[data-qui] img").count() == 10
        lus = p.evaluate("window.__LUS.length")
        e.verifier(f"175-invite-qui-{taille['width']}")
        i.locator("[data-qui='Zoé']").click()
        i.get_by_role("button", name="C'est moi").click()
        i.get_by_text("Note chaque chanson sur 20").wait_for()
        # 2. noter
        p.locator("[data-invite-apres]").click()
        d = i.get_by_role("dialog", name="Noter Portugal")
        d.wait_for(timeout=15000)
        d.locator('[data-lire]').wait_for()
        e.verifier(f"175-invite-noter-{taille['width']}")
        i.get_by_label("Un cran de plus").click()
        i.locator("[data-suite]").click()
        i.get_by_role("dialog", name="Noter Bosnie-Herzégovine").wait_for()
        i.get_by_role("button", name="Retour à la liste").click()
        i.get_by_text("10,25").wait_for()
        assert "Chansons 9/26" in i.locator("nav").inner_text()
        # 3. les paroles : un texte de l'appli
        p.locator("[data-invite-apres]").click()
        i.get_by_text("Douze étoiles au-dessus de la mer").wait_for(timeout=15000)
        e.verifier(f"175-invite-paroles-{taille['width']}")
        # 4. le classement se range, puis s'envoie
        p.locator("[data-invite-apres]").click()
        lignes = i.locator("ol .rang")
        lignes.nth(25).wait_for(timeout=15000)
        un, deux = (lignes.nth(k).locator(".nom").inner_text() for k in (0, 1))
        lignes.nth(1).locator("[data-poignee]").press("ArrowUp")
        i.get_by_text("Suivre mes notes").wait_for()
        assert [lignes.nth(k).locator(".nom").inner_text() for k in (0, 1)] == [deux, un]
        e.verifier(f"175-invite-classement-{taille['width']}")
        i.get_by_role("button", name="Envoyer mon classement").click()
        i.get_by_role("alertdialog").get_by_role("button", name="Envoyer mon classement").click()
        i.get_by_text("Vote envoyé, et brouillé").wait_for()
        # 5. envoyé, et on peut encore modifier
        etapes.select_option("4")
        i.get_by_text("Vote envoyé, et brouillé").wait_for(timeout=15000)
        e.verifier(f"175-invite-envoye-{taille['width']}")
        i.get_by_role("button", name="Rouvrir pour modifier").click()
        i.get_by_role("button", name="Envoyer mon classement").wait_for()
        p.wait_for_timeout(300)
        assert p.evaluate("window.__LUS.length") == lus, "la télé se tait pendant ce temps"
        # retour à la télé : l'écran d'avant, et sa musique
        p.locator('[data-montrer-cote="tele"]').click()
        tele.locator(".accueil .qr img").wait_for(timeout=15000)
        p.wait_for_function(f"window.__LUS.length > {lus}", timeout=10000)
        p.get_by_role("button", name="Fermer").click()
        assert ecrits == []
    finally:
        e.contexte.close()
