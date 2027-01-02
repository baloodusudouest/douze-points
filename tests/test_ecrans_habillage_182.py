"""1.82 à l'écran : l'onglet « Habillage » (déroulé, décors, sons communs), « Importer l'habillage », les 27 moments, et à la télé le mode d'emploi filmé
dans le décor, avec son vrai secours. Tout est inventé."""
import json
import subprocess
import time
from pathlib import Path

import pytest

from app import main
from tests.conftest import Soiree
from tests.test_ecrans import PC, TELEPHONE, Ecran, navigateur, ouvrir_pave, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer, wav_long  # noqa: F401
from tests.test_ecrans_ouverture_121 import TELE
from tests.test_ecrans_video_170 import en_emission, fermer, page  # noqa: F401

LG, FILM = "lot-et-garonne", "mode_emploi_demi1--lot-et-garonne"
DEUX = pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)), ids=["pc", "telephone"])


def video(chemin, secondes, couleur="0x3040c0"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={couleur}:s=320x180:r=10:d={secondes}", "-f", "lavfi", "-i", f"sine=frequency=330:duration={secondes}",
                    "-c:v", "libvpx", "-b:v", "60k", "-c:a", "libopus", str(chemin)], check=True)
    return chemin.read_bytes()


@pytest.fixture()
def garni(api, tmp_path):  # noqa: F811
    """La première demi-finale a tout, calé ; elle se joue en Lot-et-Garonne."""
    film = video(tmp_path / "f.webm", 4)
    for n in ("mode_emploi", "generique", "avant_devoilement"):
        assert api.put(f"/api/videos/{n}_demi1", content=film).status_code == 200
    for n, s in (("attente", 5), ("ouverture", 14), ("hymne", 30), ("devoilement", 40)):
        assert api.put(f"/api/sons/{n}_demi1", content=wav_long(s)).status_code == 200
    api.put("/api/reglages", json={"hymne_reperes_demi1": {"titre": 5000}, "devoilement_reperes_demi1": {"public": 24000}, "ouverture_reperes_demi1": dict(main.REPERES_OUVERTURE)})
    a, b = Soiree(api, n=2, ouvrir=False), Soiree(api, n=2, ouvrir=False)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission='demi1', habillage=?, annee=2027, concours='Eurovision', nom='Demi inventée 2027' WHERE id=?", (LG, a.id))
        cx.execute("UPDATE soiree SET emission='finale', annee=2027, concours='Eurovision', nom='Finale inventée 2027' WHERE id=?", (b.id,))
    yield a, b, film
    for s in (a, b):
        api.delete(f"/api/soirees/{s.id}")
    for n in ("mode_emploi_demi1", "generique_demi1", "avant_devoilement_demi1", FILM):
        api.delete(f"/api/videos/{n}")
    for n in ("attente", "ouverture", "hymne", "devoilement"):
        api.delete(f"/api/sons/{n}_demi1")
    api.put("/api/reglages", json={"hymne_reperes_demi1": "", "devoilement_reperes_demi1": "", "ouverture_reperes_demi1": "", "calages_a_refaire": "", "calages_musiques": "", "decors_videos": ""})


@DEUX
def test_le_deroule(serveur, navigateur, api, garni, tmp_path, taille, tactile):  # noqa: F811
    e = Ecran(navigateur, taille, tactile=tactile)
    p = e.page
    orange = lambda: [x.get_attribute("data-element") for x in p.locator("[data-manque]:not([data-manque=''])").all()]  # noqa: E731
    try:
        entrer(p, f"{serveur}/#/habillage?emission=demi1")
        p.locator(f"[data-decor-essai='{LG}']").wait_for()
        assert orange() == ["mode_emploi", "avant"]
        onglet = p.locator("[data-onglet-emission=demi1]")
        assert onglet.get_attribute("data-manques") == "2" and "2 manquent, dont 1 film à faire" in onglet.inner_text()
        assert p.locator("[data-element]:not([data-element=logo])").count() == 9
        # cinq entrées au menu, toutes touchables
        liens = p.get_by_role("navigation", name="Sections").locator("a")
        assert liens.count() == 5 and all(b["height"] >= 40 and b["width"] >= 40 for b in (x.bounding_box() for x in liens.all()))
        e.verifier(f"182-deroule-{taille['width']}")
        # déposer le film depuis le bouton orange
        p.locator("[data-deposer-vite=mode_emploi]").set_input_files({"name": "Rituel LG.webm", "mimeType": "video/webm", "buffer": garni[2]})
        p.get_by_text("« Rituel LG.webm » est déposé.").wait_for(timeout=15000)
        assert orange() == ["avant"] and api.get(f"/api/videos/{FILM}").status_code == 200
        ouvrir_pave(p, "mode_emploi")
        assert p.locator(f"[data-film-decor='{LG}']").count() == 1
        # la vidéo d'avant va avec tous les décors : plus rien en orange
        ouvrir_pave(p, "avant")
        p.locator("[data-decor-video]").select_option("tous")
        p.wait_for_function("!document.querySelector(\"[data-manque]:not([data-manque=''])\")")
        assert "Tout est prêt" in onglet.inner_text()
        e.verifier(f"182-deroule-pret-{taille['width']}")
        # 1.85 : « Ouvrir » montre les moments et les fichiers ensemble ; l'appareil s'en souvient
        p.locator("[data-ouvrir=hymne]").click()
        p.reload()
        p.locator("[data-ouvrir=hymne][aria-expanded=true]").wait_for()
        assert p.locator("[data-moment=hymne-titre]").count() == 1 and p.locator("[data-detail=hymne]").count() == 1 and p.locator("[data-moment=podium]").count() == 0
        # le repli n'a jamais de manque
        p.locator("[data-onglet-emission=repli]").click()
        assert orange() == [] and "Sert de secours" in p.locator("[data-onglet-emission=repli]").inner_text()
    finally:
        e.contexte.close()


def test_les_28_moments_s_ouvrent_au_bon_endroit(serveur, navigateur, api, garni):  # noqa: F811
    e = Ecran(navigateur, PC)
    p = e.page
    try:
        entrer(p, f"{serveur}/#/habillage?emission=demi1")
        p.locator("[data-ouvrir-tout]").click()
        p.locator("[data-moment=podium]").wait_for()
        dans = [x.get_attribute("data-moment") for x in p.locator("[data-moment]").all()]
        seuls = ["attente", "ouverture", "mode_emploi", "generique", "avant", "jumeaux"]
        assert len(dans) + len(seuls) == 28 == len(set(dans)) + len(seuls)
        assert api.get("/moments/telephones/noter.webp").status_code == 200
        voulus = [(f"[data-lire={k}]", m) for k, m in zip(seuls, ("accueil", "arrivee", "mode-emploi", "generique", "attente", "jumeaux"))]
        voulus += [(f"[data-moment={m}]", m) for m in ("hymne-defile", "hymne-douze", "public", "podium", "invite-paroles")]
        for bouton, moment in voulus:
            p.locator(bouton).click()
            p.locator(f"[data-montrer='{moment}']").wait_for(timeout=20000)
            p.wait_for_timeout(1200)
            assert p.locator(f"[data-montrer='{moment}']").count() == 1, moment
            if moment in ("mode-emploi", "generique", "attente"):
                p.wait_for_function("(() => { const v = document.querySelector('.video.joue video'); return v && v.currentTime > 0.2 })()", timeout=10000)
            e.verifier(f"182-lecteur-{moment}")
            p.get_by_role("button", name="Fermer", exact=True).click()
            p.locator("[data-montrer]").wait_for(state="detached")
    finally:
        e.contexte.close()


@DEUX
def test_importer_l_habillage(serveur, navigateur, api, garni, taille, tactile):  # noqa: F811
    a, b, _ = garni
    e = Ecran(navigateur, taille, tactile=tactile)
    p = e.page
    try:
        entrer(p, f"{serveur}/#/habillage/importer?soiree={b.id}")
        p.locator('[data-officiel="2027-burgas"]').wait_for()
        p.locator('[data-ton-choix="2027-burgas"]').wait_for()                     # proposé d'avance
        assert p.locator("[data-emission=demi2]").is_disabled() and "Pas encore créée" in p.locator("[data-emission=demi2]").inner_text()
        # déjà pris : à la fin, avec le nom, et possible
        cartes = [x.get_attribute("data-habillage") for x in p.locator("[data-importer] li [data-habillage]").all()]
        assert cartes[-1] == LG and "Déjà pris : Demi inventée 2027" in p.locator(f"[data-habillage='{LG}']").inner_text()
        assert p.locator("[data-habillage=coeurs]").get_attribute("data-pris") == "non"
        e.verifier(f"182-importer-{taille['width']}")
        p.locator(f"[data-habillage='{LG}']").click()
        p.locator("[data-deja-pris]").wait_for()
        p.locator("[data-version=volume]").click()
        p.locator("[data-prendre-officiel]").click()
        p.locator("[data-importer-decor]").click()
        p.locator('[data-choix-habillage="2027-burgas-3d"]').wait_for()
        assert api.get(f"/api/soirees/{b.id}").json()["habillage"]["id"] == "2027-burgas-3d"
        # de la soirée, « Changer » y revient ; la demi-finale n'a pas d'officiel
        p.locator("[data-changer-habillage]").click()
        p.locator("[data-emission=demi1]").click()
        p.locator(f"[data-ton-choix='{LG}']").wait_for()
        assert p.locator("[data-officiel]").count() == 0
    finally:
        e.contexte.close()


def test_creer_puis_importer(serveur, navigateur, api):  # noqa: F811
    e = Ecran(navigateur, PC)
    p = e.page
    ident = 0
    try:
        entrer(p, serveur + "/#/soirees")
        form, bouton = p.locator("[data-nouvelle-soiree]"), p.get_by_role("button", name="Nouvelle soirée")
        form.or_(bouton).first.wait_for()
        if not form.count():
            bouton.click()
        form.get_by_role("spinbutton", name="Année").fill("2026")
        form.get_by_label("Titre de l'évènement").fill("Finale inventée 2026")
        p.locator("[data-creer=importer]").click()
        p.locator('[data-officiel="2026-vienne"]').wait_for()
        ident = int(p.locator("[data-importer]").get_attribute("data-importer"))
        p.locator("[data-revenir-soiree]").click()
        p.locator("[data-choix-habillage=coeurs]").wait_for()                     # parti sans choisir : la soirée existe, en cœurs
        assert api.get(f"/api/soirees/{ident}").json()["nom"] == "Finale inventée 2026"
    finally:
        e.contexte.close()
        if ident:
            api.request("DELETE", f"/api/soirees/{ident}", json={"confirmation": True})


@DEUX
def test_decors_et_sons_communs(serveur, navigateur, api, garni, taille, tactile):  # noqa: F811
    e = Ecran(navigateur, taille, tactile=tactile)
    p = e.page
    try:
        entrer(p, serveur + "/#/habillage/decors")
        p.locator(f"[data-par-habillage='{LG}']").wait_for()                       # celui d'une soirée à venir
        assert [p.locator(f"[data-mode={m}] span").inner_text() for m in ("graphique", "volume", "photo")] == ["20", "19", "27"]
        p.locator("[data-film=demi1][data-etat=manque]").wait_for()
        p.locator(f"[data-deposer-film='{FILM}']").set_input_files({"name": "x.webm", "mimeType": "video/webm", "buffer": garni[2]})
        p.locator("[data-film=demi1][data-etat=la]").wait_for(timeout=15000)
        e.verifier(f"182-decors-{taille['width']}")
        p.locator("[data-mode=photo]").click()
        p.locator("[data-decor='londres-photo']").click()
        p.get_by_text("Pas de version graphique pour cette ville").wait_for()
        p.locator("[data-vue=sons]").click()
        case = p.locator("[data-case=hymne-demi1]")
        case.wait_for()
        assert "Son de l'émission" in case.inner_text() and "Calage fait" in case.inner_text()
        assert p.locator("[data-qui-joue-quoi] tbody tr").count() == 5
        case.click()
        p.get_by_role("button", name="Arrêter : Hymne").wait_for()
        p.get_by_role("button", name="Écouter : Cloche du 12").click()
        p.get_by_role("button", name="Écouter : Hymne, Le rituel").wait_for()
        e.verifier(f"182-sons-{taille['width']}")
    finally:
        e.contexte.close()


def test_les_anciennes_adresses(serveur, navigateur, api):  # noqa: F811
    e = Ecran(navigateur, PC)
    p = e.page
    try:
        entrer(p, serveur + "/#/reglages")
        p.get_by_role("heading", name="Réglages", exact=True).wait_for()
        for de, vers, preuve in (("#/reglages?emission=demi2", "#/habillage?emission=demi2", "[data-onglet-emission=demi2][aria-pressed=true]"),
                                 ("#/reglages/calage_finale", "#/habillage/calage_finale", "[data-calage-emissions]"),
                                 ("#/reglages/calage-sachet_demi1", "#/habillage/calage-sachet_demi1", "[data-calage-emissions]"),
                                 ("#/reglages/calage-devoilement", "#/habillage/calage-devoilement", "[data-calage-emissions]")):
            p.evaluate("(h) => { location.hash = h }", de)
            p.locator(preuve).wait_for()
            assert p.evaluate("location.hash") == vers
        p.goto(serveur + "/#/reglages")
        p.get_by_role("heading", name="Concours").wait_for()
        assert p.locator("main a[href*='reglages?'], main a[href*='reglages/calage']").count() == 0
    finally:
        e.contexte.close()
    restes = [f"{f}:{k}" for f in Path("frontend/src").rglob("*") if f.suffix in (".svelte", ".js") and f.name != "App.svelte" for k, x in enumerate(f.read_text().split("\n"), 1)
              if "#/reglages?" in x or "#/reglages/calage" in x]
    assert restes == []


@pytest.mark.parametrize("casse", [False, True], ids=["le-film-passe", "illisible"])
def test_le_mode_d_emploi_dans_le_decor(serveur, navigateur, api, tmp_path, casse):  # noqa: F811
    sid = en_emission(api, "Décor " + ("illisible" if casse else "filmé"))
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET emission='demi1', habillage=? WHERE id=?", (LG, sid))
    assert api.put("/api/videos/mode_emploi_demi1", content=video(tmp_path / "c.webm", 14, "0xc03040")).status_code == 200
    assert api.put(f"/api/videos/{FILM}", content=video(tmp_path / "d.webm", 14)).status_code == 200
    tele = page(serveur, navigateur, "/#/tele", TELE, "try { delete window.VideoEncoder } catch (e) {}")
    t = tele.page
    try:
        if casse:
            t.route(f"**/api/videos/{FILM}*", lambda r: r.fulfill(status=200, content_type="video/webm", body=b"rien"))
        api.post("/api/tele", json={"action": "accueil", "soiree_id": sid})
        t.locator("[data-allumer]").click()
        assert api.post(f"/api/soirees/{sid}/deroule", json={"action": "etape", "cible": "lancement"}).status_code == 200
        api.post(f"/api/soirees/{sid}/deroule", json={"action": "continuer"})
        assert api.post(f"/api/soirees/{sid}/deroule", json={"action": "maintenant", "sans": True}).status_code == 200
        if not casse:
            t.locator(f"[data-chanson-nom='{FILM}']").wait_for(timeout=30000)
            t.locator(f"[data-chanson-nom='{FILM}'][data-chanson=joue]").wait_for(timeout=15000)
            t.wait_for_function("document.querySelector('[data-chanson] video').currentTime > 1", timeout=9000)
        else:
            debut = time.monotonic()                        # le film cassé ne reste qu'un instant : on attend son remplaçant
            t.locator("[data-chanson-nom=mode_emploi_demi1]").wait_for(timeout=30000)
            t.wait_for_function("document.querySelector('[data-chanson] video')?.currentTime > 0.3", timeout=12000)
            print("secours :", round(time.monotonic() - debut, 1), "s")
            assert "film_decor_illisible" in json.dumps(api.get("/api/journal").json())
        tele.verifier("182-tele-" + ("secours" if casse else "film"))
    finally:
        for n in ("mode_emploi_demi1", FILM):
            api.delete(f"/api/videos/{n}")


@DEUX
def test_le_12_de_la_ville(serveur, navigateur, api, taille, tactile):  # noqa: F811
    from tests.test_douze_ville_182 import faux_12
    e = Ecran(navigateur, taille, tactile=tactile)
    p = e.page
    ident = 0
    try:
        entrer(p, serveur + "/#/soirees")
        form, bouton = p.locator("[data-nouvelle-soiree]"), p.get_by_role("button", name="Nouvelle soirée")
        form.or_(bouton).first.wait_for()
        if not form.count():
            bouton.click()
        form.get_by_role("spinbutton", name="Année").fill("2027")
        form.get_by_label("Ville du concours").fill("Burgas")
        p.locator("[data-logo-ville='2027-burgas'][data-logo-manque='']").wait_for()
        form.get_by_label("Ville du concours").fill("Lille")
        p.locator("[data-logo-ville=paris][data-logo-manque=lille]").wait_for()
        p.locator("[data-logo-officiel='']").wait_for()
        api.put("/api/logos-editions/esc-2027", content=faux_12())
        form.get_by_label("Ville du concours").fill("Lill")
        form.get_by_label("Ville du concours").fill("Lille")
        p.locator("[data-logo-officiel=esc-2027] img").wait_for()
        p.locator("[data-logo-ville=paris][data-logo-manque=lille]").wait_for()
        assert "Paris prête le sien" in p.locator("[data-logo-ville]").inner_text()
        if not tactile:                                                                # à côté du titre
            a, b = form.get_by_label("Titre de l'évènement").bounding_box(), p.locator("[data-logo-ville]").bounding_box()
            assert b["x"] >= a["x"] + a["width"] and abs(b["y"] - a["y"]) < 60
        p.wait_for_function("document.querySelector('[data-logo-ville] img').naturalWidth === 300")
        p.locator("[data-logo-ville]").scroll_into_view_if_needed()
        e.verifier(f"182-ville-{taille['width']}")
        p.locator("[data-creer=plus-tard]").click()
        p.locator("[data-choix-habillage]").wait_for()
        ident = next(s["id"] for s in api.get("/api/soirees").json() if s["ville"] == "Lille")
        p.goto(f"{serveur}/#/habillage?emission=finale")
        pave = p.locator("[data-element=douze][data-manque=douze]")
        pave.wait_for()
        p.locator("[data-element=logo][data-logo-officiel=esc-2027]").wait_for()
        e.verifier(f"182-logos-{taille['width']}")
        # une émission unique n'a pas d'onglet : la ville est sous le déroulé
        with main.base(main.cfg().data) as cx:
            cx.execute("UPDATE soiree SET emission='unique' WHERE id=?", (ident,))
        p.reload()
        p.locator("[data-villes-sans-12] [data-ville=lille]").scroll_into_view_if_needed()
        e.verifier(f"182-autres-villes-{taille['width']}")
        with main.base(main.cfg().data) as cx:
            cx.execute("UPDATE soiree SET emission='finale' WHERE id=?", (ident,))
        p.reload()
        p.locator("[data-ouvrir=douze]").click()
        with p.expect_download() as d:
            p.locator("[data-gabarit]").click()
        assert d.value.suggested_filename == "12-gabarit.png"
        p.locator("[data-copier-demande]").click()
        p.get_by_role("status").filter(has_text="opié").or_(p.get_by_role("status").filter(has_text="Sélectionné")).first.wait_for()
        e.verifier(f"182-douze-{taille['width']}")
        p.locator("[data-deposer-douze]").set_input_files({"name": "x.png", "mimeType": "image/png", "buffer": b"rien"})
        p.get_by_role("alert").filter(has_text="ne se lit pas").wait_for()
        p.locator("[data-pourquoi]").fill("Des briques des Flandres.")
        p.locator("[data-deposer-douze]").set_input_files({"name": "lille.png", "mimeType": "image/png", "buffer": faux_12()})
        p.locator("[data-element=douze][data-manque='']").wait_for(timeout=20000)
        p.wait_for_function("document.querySelector('[data-detail=douze] img')?.naturalWidth === 1100")
        e.verifier(f"182-douze-fait-{taille['width']}")
    finally:
        e.contexte.close()
        api.delete("/api/douze/lille")
        api.delete("/api/logos-editions")
        if ident:
            api.request("DELETE", f"/api/soirees/{ident}", json={"confirmation": True})
