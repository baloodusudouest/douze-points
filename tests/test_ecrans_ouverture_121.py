"""1.21 : tests d'écran de l'ouverture « tout le monde est là » (télé 1920 × 1080, Réglages sur téléphone).

Serveur de démonstration et navigateur de tests/test_ecrans.py ; carnet remplacé par un faux avec des lieux inventés.
Deux chemins : le fond de carte en ligne remplacé par un style local vide (MapLibre joue ses zooms), puis les tuiles
coupées (repli sur la carte embarquée, critère 4). Aucune erreur de page, aucun débordement.
"""
import json
import shutil
import subprocess

import httpx
import pytest

from app import carnet, main
from tests.conftest import connecter
from tests.test_ecrans import ouvrir_pave, FAUX_AUDIO, MOT_DE_PASSE, SATELLITE_ESSAI, TELEPHONE, Ecran, navigateur, serveur, supprimer_maintenu, jouer_ici  # noqa: F401

TELE = {"width": 1920, "height": 1080}
PERSONNES = [
    {"carnet_id": "O-1", "prenom": "Anouk", "nom": "Anouk ESSAI", "lieu": {"lat": 48.11, "lon": -1.68, "precision": "maison"}},
    {"carnet_id": "O-2", "prenom": "Basile", "nom": "Basile ESSAI", "lieu": {"lat": 48.11, "lon": -1.68, "precision": "maison"}},
    {"carnet_id": "O-3", "prenom": "Capucine", "nom": "Capucine ESSAI", "lieu": {"lat": 43.3, "lon": 5.37, "precision": "ville"}},
    {"carnet_id": "O-4", "prenom": "Dorian", "nom": "Dorian ESSAI", "lieu": None},
    {"carnet_id": "O-9", "prenom": "Moi", "nom": "Moi ESSAI", "lieu": {"lat": 44.2, "lon": 0.62, "precision": "maison"}, "moi": True},
]
def _tuile_jpeg(couleur):
    """1.26 : une fausse tuile satellite (256 px, en dégradé) : aucun réseau dans les tests."""
    import io

    from PIL import Image, ImageDraw
    im = Image.new("RGB", (256, 256), couleur)
    d = ImageDraw.Draw(im)
    for i in range(0, 256, 32):
        d.line([(i, 0), (i, 255)], fill=tuple(min(255, c + 25) for c in couleur), width=2)
    sortie = io.BytesIO()
    im.save(sortie, "JPEG", quality=70)
    return sortie.getvalue()


TUILE_IGN, TUILE_EOX = _tuile_jpeg((88, 104, 62)), _tuile_jpeg((40, 70, 90))
CORS = {"Access-Control-Allow-Origin": "*"}


def router_satellite(page, vues):
    """1.26 : les tuiles satellite d'essai (le serveur de démonstration pointe vers SATELLITE_ESSAI, fermé)."""
    page.route(SATELLITE_ESSAI + "/ign/**", lambda r: (vues.append("ign"), r.fulfill(status=200, content_type="image/jpeg", body=TUILE_IGN, headers=CORS)))
    page.route(SATELLITE_ESSAI + "/eox/**", lambda r: (vues.append("eox"), r.fulfill(status=200, content_type="image/jpeg", body=TUILE_EOX, headers=CORS)))


STYLE_VIDE = {"version": 8, "sources": {}, "layers": [{"id": "fond", "type": "background", "paint": {"background-color": "#1d1b19"}}]}


@pytest.fixture()
def api(serveur):
    with httpx.Client(base_url=serveur, timeout=10) as c:
        yield c


@pytest.fixture()
def lieux():
    vrai = carnet.appeler
    carnet.appeler = lambda url, jeton: json.loads(json.dumps(PERSONNES))
    carnet.oublier()
    yield
    carnet.appeler = vrai
    carnet.oublier()


def soiree_prete(api, nom):
    """Une soirée ouverte dont tous les invités sont déjà arrivés (une note chacun) : l'accueil lance l'ouverture."""
    connecter(api)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "finale", "nom": nom}).json()["id"]
    texte = "\n".join(f"{p}\tArtiste {i}\tTitre {i}" for i, p in enumerate(["Suède", "Italie", "Ukraine", "France", "Australie", "Portugal"]))
    chansons = [x["id"] for x in api.put(f"/api/soirees/{sid}/chansons", json={"texte": texte}).json()["chansons"]]
    ids = [api.post("/api/invites", json={"carnet_id": p["carnet_id"]}).json()["id"] for p in PERSONNES[:4]]
    gens = api.put(f"/api/soirees/{sid}/attendus", json={"invites": ids}).json()["participants"]
    assert api.post(f"/api/soirees/{sid}/ouvrir").status_code == 200
    jeton = api.get(f"/api/soirees/{sid}").json()["jeton_invite"]
    for g in gens:
        tel = api.post(f"/invite/{jeton}/api/prenom", json={"participation_id": g["id"]}).json()["jeton_telephone"]
        assert api.put(f"/invite/{jeton}/api/note", headers={"X-Telephone": tel},
                       json={"chanson_id": chansons[0], "valeur": 12, "commentaire": ""}).status_code == 200
    return sid


def ouvrir_accueil(ecran, serveur, sid):
    p = ecran.page
    p.goto(serveur + f"/#/soiree/{sid}")
    p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    p.get_by_role("button", name="Se connecter").click()
    jouer_ici(p, "accueil")


def test_ouverture_avec_fond_de_carte(serveur, navigateur, api, lieux):
    sid = soiree_prete(api, "Ouverture avec carte")
    tele = Ecran(navigateur, TELE)
    tele.contexte.add_init_script(FAUX_AUDIO)
    tuiles = []
    tele.page.route("https://tiles.openfreemap.org/**", lambda r: (tuiles.append(r.request.url),
                    r.fulfill(status=200, content_type="application/json", body=json.dumps(STYLE_VIDE))))
    satellite = []
    router_satellite(tele.page, satellite)                         # 1.26 : satellite par défaut
    ouvrir_accueil(tele, serveur, sid)
    p = tele.page
    # tout le monde est là : l'ouverture part seule (pas de générique déposé : la Terre la nuit d'abord)
    p.locator('[data-ouverture="carte"]').wait_for(state="attached", timeout=8000)
    # 1.27 : le globe ; 6 pays dans la soirée, sans la France : 5 s'allument avant elle, du plus lointain au plus proche
    p.locator('[data-carte-globe="5"]').wait_for(state="attached", timeout=8000)
    assert p.locator("[data-carte-globe]").get_attribute("data-globe-complet") == "0"
    p.wait_for_timeout(4000)
    tele.verifier("ouverture-1-terre-la-nuit")
    assert api.get(f"/api/soirees/{sid}/ouverture").json()["etat"]["etape"] == "carte"
    # la carte en ligne est déjà montée pendant le globe, cachée, et préchauffe chaque lieu
    p.locator('[data-zooms="carte"]').wait_for(state="attached", timeout=5000)
    p.wait_for_function("() => +document.querySelector('[data-zooms=\"carte\"]')?.dataset.prechauffe > 0", timeout=10000)
    assert p.locator('[data-zooms="carte"]').get_attribute("data-nuit") == "satellite"
    # « Passer l'étape » : au zoom sur la France
    p.locator("[data-passer-etape]").click()
    p.locator('[data-ouverture="zooms"], [data-ouverture="convergence"]').wait_for(state="attached", timeout=15000)
    assert tuiles, "le style des tuiles a été demandé"
    # la vue de la France : le globe reste au-dessus, puis fondu enchaîné
    p.locator('[data-voile="fondu"]').wait_for(state="attached", timeout=8000)
    assert "ign" in satellite                                      # photos aériennes de la France sur la carte en ligne
    p.wait_for_timeout(400)
    tele.verifier("ouverture-1b-fondu-vers-la-france")
    # toutes les maisons, les visages chez eux ; même adresse : un seul repère avec deux photos
    p.locator('[data-ouverture="convergence"]').wait_for(state="attached", timeout=20000)
    p.locator("[data-groupe]").first.wait_for(timeout=10000)
    p.wait_for_timeout(1500)
    assert p.locator("[data-voile]").count() == 0
    groupes = p.locator("[data-groupe]").evaluate_all("els => els.map(e => e.dataset.groupe)")
    assert any("," in g for g in groupes), groupes
    tele.verifier("ouverture-2-toutes-les-maisons")
    p.locator('[data-zooms="carte"][data-phase="faisceaux"], [data-zooms="carte"][data-phase="tour"]').wait_for(state="attached", timeout=8000)
    p.wait_for_timeout(1200)
    tele.verifier("ouverture-3-faisceaux")
    # le tour : drapeaux en couronne, visages en cercle intérieur
    p.locator('[data-zooms="carte"][data-phase="tour"]').wait_for(state="attached", timeout=10000)
    p.locator("[data-drapeau-tour]").first.wait_for(state="attached", timeout=3000)
    assert p.locator("[data-drapeau-tour]").count() >= 3
    assert p.locator("[data-visage-tour]").count() >= 3
    p.wait_for_timeout(3000)
    tele.verifier("ouverture-3a-tour-drapeaux-et-visages")
    # tout se mêle et forme le 12 doré, dans l'ouverture (plus de coupure avant le 12)
    p.locator('[data-zooms="carte"][data-phase="douze"]').wait_for(state="attached", timeout=8000)
    p.wait_for_timeout(2500)
    tele.verifier("ouverture-3b-le-12-dore")
    # puis le mode d'emploi
    p.get_by_role("region", name="Mode d'emploi").wait_for(timeout=10000)
    assert p.locator("[data-ouverture]").count() == 0
    assert api.get(f"/api/soirees/{sid}/ouverture").json()["etat"]["etape"] == "fini"
    tele.verifier("ouverture-4-mode-d-emploi")
    # rechargée : pas relancée (une fois par soirée)
    p.reload()
    jouer_ici(p, "accueil")
    p.get_by_alt_text("QR code du lien des invités").wait_for()
    p.wait_for_timeout(3500)
    assert p.locator("[data-ouverture]").count() == 0
    tele.contexte.close()


def test_ouverture_sans_internet_et_sauts(serveur, navigateur, api, lieux):
    sid = soiree_prete(api, "Ouverture sans Internet")
    tele = Ecran(navigateur, TELE)
    tele.contexte.add_init_script(FAUX_AUDIO)
    tele.page.route("https://tiles.openfreemap.org/**", lambda r: r.abort())
    ouvrir_accueil(tele, serveur, sid)
    p = tele.page
    p.locator('[data-ouverture="carte"]').wait_for(state="attached", timeout=8000)
    # 1.27 : pas de carte en ligne : le globe va jusqu'au bout (choix du propriétaire)
    p.locator('[data-carte-globe][data-globe-complet="1"]').wait_for(state="attached", timeout=9000)
    p.locator("[data-passer-etape]").click()                       # au zoom sur la France
    p.wait_for_timeout(2500)
    tele.verifier("ouverture-5-france-sans-internet")
    p.locator('[data-ouverture="convergence"]').wait_for(state="attached", timeout=5000)   # toutes les maisons
    p.wait_for_timeout(5500)
    tele.verifier("ouverture-6-maisons-et-faisceaux-sans-internet")
    p.locator("[data-passer-etape]").click()                       # le 12 doré
    p.wait_for_timeout(2900)
    tele.verifier("ouverture-6b-le-12-sans-internet")
    p.get_by_role("region", name="Mode d'emploi").wait_for(timeout=8000)
    # rejouée depuis l'accueil (icône)
    p.get_by_role("button", name="Fermer le mode d'emploi").click()
    p.locator("[data-rejouer-ouverture]").click()
    p.locator("[data-ouverture]").first.wait_for(state="attached", timeout=5000)
    assert api.get(f"/api/soirees/{sid}/ouverture").json()["etat"]["version"] >= 2
    p.locator("[data-passer-tout]").click()
    tele.verifier("ouverture-7-rejouee")
    tele.contexte.close()


def test_reglages_video_et_essai(serveur, navigateur, api, lieux):
    tel = Ecran(navigateur, TELEPHONE, tactile=True)
    tel.contexte.add_init_script(FAUX_AUDIO)
    tel.page.route("https://tiles.openfreemap.org/**", lambda r: r.abort())
    p = tel.page
    p.goto(serveur + "/#/habillage")
    p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    p.get_by_role("button", name="Se connecter").click()
    p.locator("[data-onglet-emission='repli']").click()
    repli = p.locator("[data-element='generique']")          # 1.75 : dans « Habillage des émissions »
    ouvrir_pave(p, "generique")
    assert "Aucune vidéo" in repli.locator("[data-fichier]").inner_text()
    repli.locator("[data-deposer=generique]").set_input_files(
        {"name": "generique.mp4", "mimeType": "video/mp4", "buffer": b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 4000})
    repli.get_by_text("« generique.mp4 » est déposé.").wait_for(timeout=10000)
    assert "generique.mp4" in repli.locator("[data-fichier]").inner_text()
    p.locator("[data-onglet-emission='finale']").click()
    ouvrir_pave(p, "generique")
    assert "Vient du repli" in repli.inner_text()
    tel.verifier("reglages-ouverture")
    # « Essayer l'ouverture » avec les invités inventés : le générique (illisible) passe à la carte, puis tout passer
    p.goto(serveur + "/#/habillage/decors")
    p.locator("[data-essayer-ouverture]").click()
    p.locator("[data-ouverture]").first.wait_for(state="attached", timeout=8000)
    p.locator('[data-ouverture="carte"]').wait_for(state="attached", timeout=12000)
    tel.verifier("reglages-essai-carte")
    p.locator("[data-passer-tout]").click()
    p.get_by_text("posé(s) chez nous").wait_for(timeout=5000)
    p.goto(serveur + "/#/habillage?emission=repli")
    ouvrir_pave(p, "generique")
    supprimer_maintenu(p, repli.get_by_role("button", name="Retirer"))
    repli.get_by_text("est retiré.").wait_for()
    tel.verifier("reglages-essai-fini")
    tel.contexte.close()


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg absent")
def test_generique_visible_a_l_ecran(serveur, navigateur, api, lieux, tmp_path):
    """1.21.1 : le générique se voit (en 1.21.0, la vidéo était lue hors de la page : le son sans l'image)."""
    video = tmp_path / "generique.webm"
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=25:duration=3",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=3", "-c:v", "libvpx", "-b:v", "300k",
                    "-c:a", "libvorbis", "-shortest", str(video)], check=True, capture_output=True)
    connecter(api)
    assert api.put("/api/videos/generique", content=video.read_bytes()).json()["format"] == "webm"
    sid = soiree_prete(api, "Ouverture avec générique")
    tele = Ecran(navigateur, TELE)
    tele.contexte.add_init_script(FAUX_AUDIO)
    tele.page.route("https://tiles.openfreemap.org/**", lambda r: r.abort())
    ouvrir_accueil(tele, serveur, sid)
    p = tele.page
    p.locator('[data-ouverture="generique"]').wait_for(state="attached", timeout=8000)
    v = p.locator('[data-ouverture="generique"] video')
    v.wait_for(timeout=5000)
    p.wait_for_function("() => { const v = document.querySelector('[data-ouverture=\"generique\"] video'); return v && v.currentTime > 0.5 }", timeout=8000)
    boite = v.bounding_box()
    assert boite and boite["width"] >= 1900 and boite["height"] >= 1000          # plein écran, dans la page
    tele.verifier("ouverture-0-generique")
    p.locator('[data-ouverture="carte"]').wait_for(state="attached", timeout=10000)     # la vidéo finie : la carte
    api.delete("/api/videos/generique")
    tele.contexte.close()
