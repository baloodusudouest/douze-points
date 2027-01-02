"""1.84 : les films du mode d'emploi arrivent sans écran de téléphone et sans « 12 » ; l'appli les y pose d'avance. De vrais petits films, fabriqués
ici par ffmpeg : 320 × 180, quatre groupes de 30 images. Tout est inventé."""
import shutil
import subprocess

import cv2
import numpy as np
import pytest

from app import assemblage as A
from app import main
from tests.conftest import Soiree, connecter
from tests.test_habillage_emissions_175 import emission
from tests.test_onglet_habillage_182 import LG, dans, habiller

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg absent")
FILM = f"mode_emploi_demi1--{LG}"
GRIS, FOND = 90, [21, 19, 17]


def image_douze(bgr):
    return cv2.imencode(".webp", np.dstack([np.full((60, 120, 3), bgr, np.uint8), np.full((60, 120), 255, np.uint8)]))[1].tobytes()


def encoder(sortie, images, son=True):
    h, l = images[0].shape[:2]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{l}x{h}", "-r", "30", "-i", "-",
                    *(["-f", "lavfi", "-t", str(len(images) / 30), "-i", "sine=440"] if son else []), "-vf", A.COULEURS, *A.X264, "-crf", "18",
                    *(["-c:a", "aac"] if son else []), str(sortie)], input=b"".join(i.tobytes() for i in images), check=True)


def film(sortie, emission="demi1", decor=LG, tel=True):
    """Le téléphone aux images 30 à 59, un « 12 » bleu (celui du film) aux images 90 à 119, et rien ailleurs."""
    images = [np.full((180, 320, 3), GRIS, np.uint8) for _ in range(120)]
    for n in range(30, 60):
        images[n][20:115, 20:70] = FOND[::-1]
    encoder(sortie, images)
    places = {str(n): [[1, 0, 0, 1, 20, 20]] for n in range(30, 60)} if tel else {}
    A.etiqueter(sortie, {"version": 1, "sorte": "film", "emission": emission, "decor": decor, "nom": "Essai", "images": 120, "fps": 30, "largeur": 320, "hauteur": 180,
                         "telephone": {"largeur": 50, "hauteur": 95, "rayon": 4, "fond": FOND, "places": places},
                         "douze": {"rapport": 0.5, "lueurs": [], "places": {str(n): [[100, 0, 0, 100, 200, 90, 1, -1]] for n in range(90, 120)}}},
                {"douze.webp": image_douze((255, 0, 0))})
    return sortie.read_bytes()


def telephone(sortie, emission="demi1", affichage="fusion", bgr=(0, 0, 255)):
    encoder(sortie, [np.full((190, 100, 3), bgr, np.uint8)] * 120, son=False)
    A.etiqueter(sortie, {"version": 1, "sorte": "telephone", "emission": emission, "affichage": affichage, "images": 120, "fps": 30, "largeur": 100, "hauteur": 190})
    return sortie.read_bytes()


def point(f, n, x, y):
    v = cv2.VideoCapture(str(f))
    v.set(cv2.CAP_PROP_POS_FRAMES, n)
    ok, im = v.read()
    assert ok
    return im[y, x].astype(int)


def proche(a, b):
    return np.abs(a - np.array(b)).max() <= 14


def tout_assembler():
    faits = 0
    while main._tour_assemblage():
        faits += 1
        assert faits < 20
    return faits


@pytest.fixture
def ordinaire(tmp_path):
    """Dépose une vidéo ordinaire, sans étiquette."""
    encoder(tmp_path / "o.mp4", [np.zeros((180, 320, 3), np.uint8)] * 60)

    def poser(client, nom):
        r = client.put(f"/api/videos/{nom}", content=(tmp_path / "o.mp4").read_bytes())
        assert r.status_code == 200, r.text
    return poser


def deposer(client, octets, titre="Essai"):
    return client.put("/api/films", params={"titre": titre}, content=octets)


# ---------------------------------------------------------------- le module
def test_poser_le_telephone_et_le_douze(tmp_path):
    film(tmp_path / "f.mp4")
    telephone(tmp_path / "t.mp4")
    vert = (image_douze((0, 255, 0)), "vert")
    un = A.assembler(tmp_path / "f.mp4", "f", tmp_path / "un.mp4", tmp_path / "p", (tmp_path / "t.mp4", "t"), None)
    deux = A.assembler(tmp_path / "f.mp4", "f", tmp_path / "deux.mp4", tmp_path / "p", (tmp_path / "t.mp4", "t"), vert)
    assert un == {"refaits": 2, "gardes": 0, "groupes": 2} and deux == {"refaits": 1, "gardes": 1, "groupes": 2}, "une autre ville ne refait pas le téléphone"
    for f, douze in (("un.mp4", (255, 0, 0)), ("deux.mp4", (0, 255, 0))):
        f = tmp_path / f
        assert proche(point(f, 45, 45, 60), (0, 0, 255)) and proche(point(f, 45, 200, 90), (GRIS,) * 3)
        assert proche(point(f, 105, 200, 90), douze) and proche(point(f, 105, 45, 60), (GRIS,) * 3) and proche(point(f, 10, 45, 60), (GRIS,) * 3)
        d = main.montage.decrire(f)
        assert abs(d["duree"] - 4) < 0.1 and d["son"] and (d["largeur"], d["hauteur"]) == (320, 180)


def test_un_passage_refait_garde_ses_images(tmp_path):
    """Chaque image est d'un gris à elle : ni retard ni avance, pour le film comme pour le téléphone."""
    gris = [40 + (n * 7) % 30 * 5 for n in range(120)]
    encoder(tmp_path / "f.mp4", [np.full((180, 320, 3), g, np.uint8) for g in gris])
    A.etiqueter(tmp_path / "f.mp4", {"version": 1, "sorte": "film", "emission": "demi1", "decor": "", "images": 120, "fps": 30, "largeur": 320, "hauteur": 180,
                                     "telephone": {"largeur": 50, "hauteur": 95, "rayon": 4, "fond": [0, 0, 0], "places": {str(n): [[1, 0, 0, 1, 20, 20]] for n in (35, 50, 65, 89)}}})
    encoder(tmp_path / "t.mp4", [np.full((190, 100, 3), n, np.uint8) for n in range(120)], son=False)
    A.etiqueter(tmp_path / "t.mp4", {"version": 1, "sorte": "telephone", "emission": "demi1", "affichage": "fusion", "images": 120, "fps": 30, "largeur": 100, "hauteur": 190})
    A.assembler(tmp_path / "f.mp4", "f", tmp_path / "s.mp4", tmp_path / "p", (tmp_path / "t.mp4", "t"), None)
    v = cv2.VideoCapture(str(tmp_path / "s.mp4"))
    lues = [v.read()[1] for _ in range(120)]
    assert [n for n in range(120) if abs(int(lues[n][90, 250, 1]) - gris[n]) > 2] == []
    assert [n for n in (35, 50, 65, 89) if abs(int(lues[n][60, 45, 1]) - min(255, gris[n] + n)) > 3] == []


def test_les_passages_intacts_sont_recopies(tmp_path):
    film(tmp_path / "f.mp4")
    telephone(tmp_path / "t.mp4")
    A.assembler(tmp_path / "f.mp4", "f", tmp_path / "s.mp4", tmp_path / "p", (tmp_path / "t.mp4", "t"), None)
    avant, apres = (A._decouper(A._flux(tmp_path / x)) for x in ("f.mp4", "s.mp4"))
    assert [a == b for a, b in zip(avant, apres)] == [True, False, True, False]
    assert not list((tmp_path / "p").glob(".travail*"))


def test_les_entetes_sont_ceux_des_films(tmp_path):
    """L'encodeur d'ici écrit les mêmes en-têtes que celui des films livrés (1920 × 1080) : seuls les passages touchés se refont."""
    encoder(tmp_path / "v.mp4", [np.zeros((1080, 1920, 3), np.uint8)] * 2, son=False)
    assert A._reglage(A._flux(tmp_path / "v.mp4")).hex() == A.ENTETES


def test_une_etiquette_abimee(tmp_path):
    encoder(tmp_path / "v.mp4", [np.zeros((180, 320, 3), np.uint8)] * 30)
    assert A.etiquette(tmp_path / "v.mp4") is None, "une vidéo ordinaire n'en a pas"
    with open(tmp_path / "v.mp4", "ab") as f:
        f.write((8 + 16 + 4).to_bytes(4, "big") + b"uuid" + A.SIGNE + b"zut!")
    with pytest.raises(main.montage.MontageErreur):
        A.etiquette(tmp_path / "v.mp4")


# ---------------------------------------------------------------- l'appli
@pytest.fixture
def films(client, tmp_path):
    connecter(client)
    return {"film": film(tmp_path / "f.mp4"), "fusion": telephone(tmp_path / "a.mp4"), "onglets": telephone(tmp_path / "b.mp4", affichage="onglets", bgr=(0, 255, 255))}


def test_le_fichier_dit_ou_il_va(client, films, tmp_path):
    r = deposer(client, films["film"])
    assert r.status_code == 200 and r.json()["nom"] == FILM and "Lot-et-Garonne" in r.json()["dit"]
    assert deposer(client, films["onglets"]).json()["dit"].startswith("Écran « Onglets »")
    assert client.get("/api/emissions").json()["telephones"]["ecrans"][1]["la"] == ["demi1"]
    encoder(tmp_path / "v.mp4", [np.zeros((180, 320, 3), np.uint8)] * 60)
    assert deposer(client, (tmp_path / "v.mp4").read_bytes()).status_code == 415
    assert "Lot-et-Garonne" in client.put("/api/videos/mode_emploi_finale", content=films["film"]).json()["detail"]
    assert client.put("/api/videos/mode_emploi_demi1", content=films["fusion"]).status_code == 415
    assert client.put(f"/api/videos/{FILM}", content=films["film"]).status_code == 200, "la case du film marche aussi"
    assert deposer(client, film(tmp_path / "x.mp4", decor="inconnu")).status_code == 415


def test_rien_de_vide_a_la_tele(client, films, ordinaire):
    """Tant que le film n'est pas prêt, la vidéo en cœurs passe ; prêt, il joue ; l'écran choisi en manque : un autre écran, jamais un trou."""
    s = Soiree(client, n=3)
    connecter(client)
    emission(s, "demi1")
    habiller(s, LG)
    ordinaire(client, "mode_emploi_demi1")
    deposer(client, films["film"])
    etat = lambda: dans(client, "demi1", LG)[1]["mode_emploi"]  # noqa: E731
    assert main._chanson(s.id)["nom"] == "mode_emploi_demi1" and tout_assembler() == 0
    assert etat()["manque"]["cause"] == "assemblage" and "Fusion" in etat()["manque"]["dit"]
    deposer(client, films["fusion"])
    assert etat()["film"]["fichier"]["assemblage"]["etat"] == "attente" and etat()["manque"] is None
    assert tout_assembler() >= 1 and tout_assembler() == 0
    c = main._chanson(s.id)
    assert c["nom"] == FILM and etat()["film"]["fichier"]["assemblage"]["etat"] == "pret"
    lu = client.get(f"/api/videos/{FILM}", params={"v": c["version"]}).content
    assert lu == (main._dossier_assembles() / f"{c['version']}.mp4").read_bytes()
    assert client.get(f"/api/videos/{FILM}", params={"telecharger": True}).content == films["film"], "« Récupérer » rend le fichier déposé"
    client.put("/api/reglages", json={"ecran_note": "onglets"})
    assert main._chanson(s.id)["version"] == c["version"] and "Onglets" in etat()["manque"]["dit"]
    deposer(client, films["onglets"])
    tout_assembler()
    assert main._chanson(s.id)["version"] != c["version"] and client.put("/api/reglages", json={"ecran_note": "x"}).status_code == 400


def test_le_douze_de_la_ville(client, films, monkeypatch, tmp_path):
    """Une autre ville : sa version se prépare ; en attendant, celle avec le « 12 » du film."""
    (tmp_path / "malmo.webp").write_bytes(image_douze((0, 255, 0)))
    monkeypatch.setattr(main, "_image_douze", lambda ident: tmp_path / "malmo.webp" if "malmo" in ident else None)
    s = Soiree(client, n=3)
    connecter(client)
    emission(s, "demi1")
    habiller(s, LG)
    deposer(client, films["film"])
    deposer(client, films["fusion"])
    tout_assembler()
    avant = main._chanson(s.id)["version"]
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET ville='Malmö', pays_hote='SE', annee=2024, date=? WHERE id=?", (main.date.today().isoformat(), s.id))
    assert main._chanson(s.id)["version"] == avant
    assert tout_assembler() == 1 and main._chanson(s.id)["version"] != avant


def test_une_preparation_ratee_ne_bloque_rien(client, films, monkeypatch):
    deposer(client, films["film"])
    deposer(client, films["fusion"])
    monkeypatch.setattr(A, "_passage", lambda *a, **k: (_ for _ in ()).throw(main.montage.MontageErreur("raté")))
    assert main._tour_assemblage() == FILM and main._tour_assemblage() == "", "pas de nouvel essai tout de suite"
    assert main._dire_assemblage(FILM)["etat"] == "echec" and main._film_pret(FILM) is None


def test_le_menage_garde_l_utile(client, films):
    deposer(client, films["film"])
    deposer(client, films["fusion"])
    tout_assembler()
    bon = main._film_pret(FILM)[0]
    for i in range(main.ASSEMBLES_GARDES + 5):
        (main._dossier_assembles() / f"{i:020x}.mp4").write_bytes(b"x")
    main._tour_assemblage()
    assert bon.is_file() and len(list(main._dossier_assembles().glob("*.mp4"))) == main.ASSEMBLES_GARDES + 1 and main._fichier_video(FILM)


def test_avant_le_devoilement_a_une_place_par_decor(client, ordinaire):
    connecter(client)
    coeurs, sien = "avant_devoilement_demi1", f"avant_devoilement_demi1--{LG}"
    ordinaire(client, coeurs)
    a = dans(client, "demi1", LG)[1]["avant"]
    assert a["places"]["video"] == sien and a["manque"]["geste"] == "Déposer" and a["etat"] == "propre"
    ordinaire(client, sien)
    a = dans(client, "demi1", LG)[1]["avant"]
    assert a["manque"] is None and a["fichier"]["nom"] == sien and main._fichier_video(coeurs), "la vidéo en cœurs reste"
    assert main._avant_devoilement("demi1", LG)["nom"] == sien and main._avant_devoilement("demi1", "")["nom"] == coeurs
    assert main._avant_devoilement("demi1", "2024-malmo")["nom"] == coeurs


def test_l_apercu_montre_le_douze_de_la_soiree(client, films, monkeypatch, tmp_path):
    """1.84.1 : « Essayer », « Voir » et la vignette jouent la même version que la soirée, même si celle du film n'est pas prête."""
    (tmp_path / "malmo.webp").write_bytes(image_douze((0, 255, 0)))
    monkeypatch.setattr(main, "_image_douze", lambda ident: tmp_path / "malmo.webp" if "malmo" in ident else None)
    s = Soiree(client, n=3)
    connecter(client)
    emission(s, "demi1")
    habiller(s, LG)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET ville='Malmö', pays_hote='SE', annee=2024, date=? WHERE id=?", (main.date.today().isoformat(), s.id))
    deposer(client, films["film"])
    deposer(client, films["fusion"])
    assert main._tour_assemblage() == FILM, "celle de la soirée d'abord"
    assert main._film_pret(FILM) is None, "celle du film n'est pas encore faite"
    voulue = main._chanson(s.id)["version"]
    fichier = dans(client, "demi1", LG)[1]["mode_emploi"]["film"]["fichier"]
    vue = client.get("/api/visite", params={"emission": "demi1", "entier": True, "habillage": LG}).json()["son"]["videos"]["mode_emploi"]
    assert vue == {"nom": FILM, "version": voulue} and fichier["adresse"].endswith(f"?v={voulue}")
    (tmp_path / "lu.mp4").write_bytes(client.get(f"/api/videos/{FILM}").content)
    assert proche(point(tmp_path / "lu.mp4", 105, 200, 90), (0, 255, 0))
    tout_assembler()
    assert client.get("/api/visite", params={"emission": "demi1", "entier": True, "habillage": LG}).json()["son"]["videos"]["mode_emploi"]["version"] == voulue
    assert dans(client, "demi1", LG)[1]["mode_emploi"]["film"]["fichier"]["assemblage"]["etat"] == "pret"


def test_le_repli_se_complete_aussi(client, monkeypatch, tmp_path):
    """1.85 : une émission sans vidéo prend celle du repli, avec l'écran réglé et le « 12 » de sa soirée ; rien ne passe avant d'être prêt."""
    connecter(client)
    (tmp_path / "burgas.webp").write_bytes(image_douze((0, 255, 0)))
    monkeypatch.setattr(main, "_image_douze", lambda ident: tmp_path / "burgas.webp" if "burgas" in ident else None)
    r = deposer(client, film(tmp_path / "f.mp4", "repli", ""))
    assert r.status_code == 200 and r.json()["nom"] == "mode_emploi", r.text
    assert client.get("/api/emissions").json()["telephones"]["voulues"] == ["demi1", "demi2", "finale", "repli"]
    s = Soiree(client, n=1, ouvrir=False)
    emission(s, "finale")
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET annee=2027, concours='Eurovision', ville='Burgas', pays_hote='BG' WHERE id=?", (s.id,))
    assert main._chanson(s.id) is None, "sans téléphone : le mode d'emploi dessiné"
    r = deposer(client, telephone(tmp_path / "t.mp4", "repli"))
    assert r.status_code == 200 and r.json()["dit"].endswith("repli"), r.text
    assert [x["nom"] for x in main._a_assembler()][0] == "mode_emploi" and main._a_assembler()[0]["douze"] == "2027-burgas"
    assert tout_assembler() == 2, "celle de Burgas, et celle du « 12 » du film"
    assert main._chanson(s.id)["nom"] == "mode_emploi"
    f, _ = main._film_pret("mode_emploi", "2027-burgas")
    assert proche(point(f, 45, 45, 60), (0, 0, 255)) and proche(point(f, 105, 200, 90), (0, 255, 0))
    refus = deposer(client, film(tmp_path / "g.mp4", "repli", LG))
    assert refus.status_code == 415, "le repli n'a pas de décor"
