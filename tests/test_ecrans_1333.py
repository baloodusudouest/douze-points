"""1.33.3 : trois remarques du propriétaire (21/12/2026) sur l'ouverture.
1. Le générique du film avait un éclair gris clair sur les cuivres, et le titre changeait de mise en page en plein
   fondu (une ligne cassée en deux, puis une seule) : « 2014 » était d'abord dessiné en Georgia avant l'arrivée de Gloock.
2. Le titre est sur trois lignes : « Eurovision Song Contest », « Copenhagen 2014 », « Finale ».
3. Un logo détouré noir se perdait dans le fond sombre : une plaque claire est posée dessous ; un logo lisible ne change pas.
Le film d'essai est tourné par le navigateur (petit, 6 images par seconde), puis relu image par image avec ffmpeg.
Personnes et logos inventés."""
from __future__ import annotations

import io
import os
import shutil
import subprocess

import pytest
from PIL import Image, ImageDraw

from tests.conftest import connecter
from tests.test_ecrans import FAUX_AUDIO, MOT_DE_PASSE, PC, TELEPHONE, Ecran, navigateur, serveur, wav_de_demo  # noqa: F401
from tests.test_ecrans_film_122 import PETIT as _PETIT, style_local  # noqa: F401
from tests.test_ecrans_ouverture_121 import PERSONNES, api, lieux, ouvrir_accueil  # noqa: F401

np = pytest.importorskip("numpy")
TELE = {"width": 1280, "height": 720}
PAYS = ["Suède", "Italie", "Ukraine", "France", "Australie", "Portugal"]
FILM = "window.__DOUZE_POINTS_TOURNAGE = { largeur: 480, hauteur: 270, fps: 6, debit: 400000 }"


def logo_png(couleur) -> bytes:
    im = Image.new("RGBA", (300, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((20, 20, 180, 180), fill=couleur)
    d.rectangle((190, 80, 280, 120), fill=couleur)
    t = io.BytesIO()
    im.save(t, "PNG")
    return t.getvalue()


def soiree_copenhague(api, logo=None, ouverte=True):
    """« Eurovision Copenhagen 2014, finale » : le titre est fabriqué par l'appli (pas écrit par l'hôte)."""
    connecter(api)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2014, "emission": "finale",
                                         "ville": "Copenhagen"}).json()["id"]
    texte = "\n".join(f"{p}\tArtiste {i}\tTitre {i}" for i, p in enumerate(PAYS))
    chansons = [x["id"] for x in api.put(f"/api/soirees/{sid}/chansons", json={"texte": texte}).json()["chansons"]]
    if logo:
        assert api.put(f"/api/soirees/{sid}/image/logo", content=logo).status_code == 200
    if not ouverte:
        return sid
    ids = [api.post("/api/invites", json={"carnet_id": p["carnet_id"]}).json()["id"] for p in PERSONNES[:4]]
    gens = api.put(f"/api/soirees/{sid}/attendus", json={"invites": ids}).json()["participants"]
    assert api.post(f"/api/soirees/{sid}/ouvrir").status_code == 200
    jeton = api.get(f"/api/soirees/{sid}").json()["jeton_invite"]
    for g in gens:
        tel = api.post(f"/invite/{jeton}/api/prenom", json={"participation_id": g["id"]}).json()["jeton_telephone"]
        assert api.put(f"/invite/{jeton}/api/note", headers={"X-Telephone": tel},
                       json={"chanson_id": chansons[0], "valeur": 12, "commentaire": ""}).status_code == 200
    return sid


def clair(img) -> "np.ndarray":
    a = np.asarray(img.convert("RGB"), dtype=float)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def bord(img) -> float:
    """Luminance moyenne du pourtour de l'image (le fond, sans le texte du centre)."""
    lum = clair(img)
    h, l = lum.shape
    masque = np.ones_like(lum, bool)
    masque[int(h * 0.2):int(h * 0.8), int(l * 0.1):int(l * 0.9)] = False
    return float(lum[masque].mean())


def bandes(img, seuil=90):
    """Les bandes de lignes qui portent du texte clair : [(haut, bas), …]."""
    lum = clair(img)
    lignes = (lum > seuil).sum(axis=1) >= 2
    lignes[int(len(lignes) * 0.8):] = False          # le bas de l'image (crédits, barre d'avancement) n'est pas le titre
    sortie, debut = [], None
    for i, v in enumerate(list(lignes) + [False]):
        if v and debut is None:
            debut = i
        elif not v and debut is not None:
            sortie.append([debut, i - 1])
            debut = None
    fusion = []
    for b in sortie:                       # deux bandes séparées d'une seule ligne vide sont une seule (accents, points)
        if fusion and b[0] - fusion[-1][1] <= 1:
            fusion[-1][1] = b[1]
        else:
            fusion.append(b)
    return [tuple(b) for b in fusion]


def au_centre(image):
    """1.48 : la place du titre, sans les cœurs du décor autour."""
    l, h = image.size
    return image.crop((int(l * 0.3), int(h * 0.24), int(l * 0.7), int(h * 0.76)))


def png_de(octets) -> Image.Image:
    return Image.open(io.BytesIO(octets))


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg absent")
def test_film_sans_eclair_titre_a_trois_lignes_et_plaque(serveur, navigateur, api, lieux, tmp_path):
    connecter(api)
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne", "fond_carte": "dessin"}).status_code == 200
    sid = soiree_copenhague(api, logo_png((0, 0, 0, 255)))
    pc = Ecran(navigateur, PC)
    pc.contexte.add_init_script(FAUX_AUDIO)
    pc.contexte.add_init_script(FILM)
    style_local(pc)
    p = pc.page
    try:
        p.goto(serveur + f"/#/soiree/{sid}")
        p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
        p.get_by_role("button", name="Se connecter").click()
        p.locator("[data-preparer-film]").click()
        p.locator('[data-tournage="fini"]').wait_for(state="attached", timeout=300000)
        pc.verifier("film1333-fini")
        film = tmp_path / "film.webm"
        film.write_bytes(api.get(f"/api/soirees/{sid}/ouverture/film").content)
        images = tmp_path / "images"
        images.mkdir()
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(film), "-t", "14", "-vsync", "0", str(images / "%04d.png")], check=True)
        fps = 6
        n = len(list(images.glob("*.png")))
        assert n >= 14 * fps - 2
        cadre = lambda t: Image.open(images / f"{int(round(t * fps)) + 1:04d}.png")      # noqa: E731
        if os.environ.get("CAPTURES"):
            for t in (1, 2, 3, 4, 5, 12):
                cadre(t).save(os.path.join(os.environ["CAPTURES"], f"film1333-{t}s.png"))

        # 1. aucun éclair : le bord reste sombre et change en douceur sur les 3,5 premières secondes
        fonds = [bord(cadre(i / fps)) for i in range(0, int(3.5 * fps))]
        assert max(fonds) < 70, f"fond trop clair : {max(fonds):.0f}"
        sauts = [abs(a - b) for a, b in zip(fonds, fonds[1:])]                       # 1.48 : une onde de cœurs, jamais un éclair
        assert max(sauts) < 25, f"le fond saute : {max(sauts):.0f}"

        # 2. le titre : une seule mise en page, sur trois lignes, de la fin du fondu jusqu'au drapeau
        reperes = api.get(f"/api/soirees/{sid}/ouverture").json()["film"]["reperes"]
        assert reperes is not None
        mises = [bandes(au_centre(cadre(t / 100))) for t in range(420, 690, 17)]        # 4,2 s à 6,9 s
        assert all(len(m) == 3 for m in mises), mises
        premiere = mises[0]
        for m in mises:
            assert all(abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) <= 1 for a, b in zip(m, premiere)), mises
        # fin du fondu, une fois les cœurs écartés (4 s à 4,2 s) : jamais plus de trois lignes (pas deux titres l'un sur l'autre)
        assert all(len(bandes(au_centre(cadre(t / 100)))) <= 3 for t in range(400, 420, 17))
        # rien ne dépasse du cadre
        image = cadre(5.0)
        blanc = np.asarray(image.convert("RGB")).min(axis=2)                       # le crème des textes ; les cœurs du bord sont colorés
        assert blanc[:, :3].max() < 190 and blanc[:, -3:].max() < 190

        # 3. la plaque claire sous le logo noir (10,5 s à 13 s)
        centre = clair(cadre(12.0))
        h, l = centre.shape
        zone = centre[int(h * 0.3):int(h * 0.7), int(l * 0.3):int(l * 0.7)]
        assert (zone > 180).mean() > 0.25, "plaque absente sous le logo noir"
        assert (zone < 40).mean() > 0.03, "le logo noir doit se voir sur la plaque"
    finally:
        pc.contexte.close()
        api.put("/api/reglages", json={"ouverture_style": "terre"})
        api.delete("/api/sons/hymne")


def capture_hymne(navigateur, serveur, sid, depart, taille=TELE):
    tele = Ecran(navigateur, taille)
    tele.contexte.add_init_script(FAUX_AUDIO + f"\nwindow.__DOUZE_POINTS_HYMNE_DEPART = {depart}")
    try:
        ouvrir_accueil(tele, serveur, sid)
        p = tele.page
        p.locator('[data-ouverture="carte"]').wait_for(state="attached", timeout=20000)
        p.locator("canvas[data-hymne]:not([data-hymne='chargement'])").wait_for(state="attached", timeout=15000)
        p.wait_for_timeout(250)
        octets = p.locator("canvas[data-hymne]").screenshot()
        tele.verifier(f"hymne1333-{depart}")
        return png_de(octets)
    finally:
        tele.contexte.close()


def test_en_direct_meme_titre_meme_plaque(serveur, navigateur, api, lieux):
    """L'animation en direct est la même scène que le film : pas d'éclair sur le coup de 2 s, titre à trois lignes,
    plaque sous le logo noir ; et aucune plaque sous un logo coloré déjà lisible."""
    connecter(api)
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    try:
        # une soirée neuve à chaque capture : l'ouverture ne part qu'une fois par soirée
        noir = lambda: soiree_copenhague(api, logo_png((0, 0, 0, 255)))      # noqa: E731
        premiere = noir()
        assert api.get(f"/api/soirees/{premiere}/ouverture").json()["logo_plaque"].startswith("#")
        assert bord(capture_hymne(navigateur, serveur, premiere, 2000)) < 70           # le coup de cuivres de 2,0 s
        titre = capture_hymne(navigateur, serveur, noir(), 5000)
        assert len(bandes(au_centre(titre.resize((640, 360))))) == 3
        avec = clair(capture_hymne(navigateur, serveur, noir(), 11800))
        h, l = avec.shape
        assert (avec[int(h * 0.3):int(h * 0.7), int(l * 0.3):int(l * 0.7)] > 180).mean() > 0.25

        # un logo coloré, déjà lisible : aucune plaque, donc rien de clair au centre
        connecter(api)
        colore = soiree_copenhague(api, logo_png((230, 90, 40, 255)))
        assert api.get(f"/api/soirees/{colore}/ouverture").json()["logo_plaque"] == ""
        sans = clair(capture_hymne(navigateur, serveur, colore, 11800))
        assert (sans[int(h * 0.3):int(h * 0.7), int(l * 0.3):int(l * 0.7)] > 180).mean() < 0.08
    finally:
        api.put("/api/reglages", json={"ouverture_style": "terre"})
        api.delete("/api/sons/hymne")


@pytest.mark.parametrize("taille", [PC, TELEPHONE], ids=["pc", "iphone"])
def test_page_des_invites_logo_noir_sur_plaque(serveur, navigateur, api, lieux, taille):
    """La page « Ça commence bientôt » (iPhone) et la vue de l'hôte (PC) : le logo noir est sur sa plaque, sans débordement."""
    connecter(api)
    sid = soiree_copenhague(api, logo_png((0, 0, 0, 255)), ouverte=False)
    jeton = api.get(f"/api/soirees/{sid}").json()["jeton_invite"]
    ecran = Ecran(navigateur, taille, tactile=taille is TELEPHONE)
    ecran.contexte.add_init_script(FAUX_AUDIO)
    p = ecran.page
    try:
        p.goto(serveur + f"/invite/{jeton}")
        p.get_by_role("button", name="Passer l'ouverture").click()
        p.get_by_text("Ça commence bientôt.").wait_for()
        plaque = p.locator("[data-logo-plaque]")
        plaque.wait_for(timeout=5000)
        fond = plaque.evaluate("e => getComputedStyle(e).backgroundColor")
        r, v, b = (int(x) for x in fond[fond.index("(") + 1:-1].split(",")[:3])
        assert min(r, v, b) > 180                                       # plaque claire sous un logo noir
        assert plaque.locator("img").evaluate("i => i.decode().then(() => i.naturalWidth > 0)")
        boite = plaque.bounding_box()
        assert boite["x"] >= 0 and boite["x"] + boite["width"] <= taille["width"]
        ecran.verifier("invite1333")
    finally:
        ecran.contexte.close()
