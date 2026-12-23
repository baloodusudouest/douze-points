"""1.39.0 : la photo apéro envoyée, la vidéo de l'ouverture se refait toute seule sur l'écran de l'hôte ouvert sur le PC,
onglet à l'arrière-plan compris : seul « tous ensemble » est refait quand le film était prêt, sinon le film entier."""
import io
import json
import shutil
import subprocess
import time

import pytest
from PIL import Image

from tests.conftest import connecter
from tests.test_ecrans import FAUX_AUDIO, MOT_DE_PASSE, PC, TELEPHONE, Ecran, navigateur, serveur, wav_de_demo  # noqa: F401
from tests.test_ecrans_hymne_128 import FINALE, STATUTS, _jpeg
from tests.test_ecrans_ouverture_121 import PERSONNES, api, lieux  # noqa: F401

FPS = 4
PETIT = f"window.__DOUZE_POINTS_TOURNAGE = {{ largeur: 320, hauteur: 180, fps: {FPS}, debit: 300000 }}"
CACHE = "Object.defineProperty(document, 'hidden', { get: () => true })"
SANS_VIDEO = "try { delete window.VideoEncoder } catch (e) {}"          # un téléphone ne tourne pas
APERO = (20, 220, 40)


def soiree(api, nom):  # noqa: F811
    connecter(api)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2026, "emission": "finale", "nom": nom}).json()["id"]
    texte = "\n".join(f"{i + 1};{p};Artiste {i};Titre {i};;;;{STATUTS.get(p, '')}" for i, p in enumerate(FINALE))
    api.put(f"/api/soirees/{sid}/chansons", json={"texte": texte})
    ids = [api.post("/api/invites", json={"carnet_id": p["carnet_id"]}).json()["id"] for p in PERSONNES[:4]]
    api.put(f"/api/soirees/{sid}/attendus", json={"invites": ids})
    return sid


def entrer(serveur, navigateur, chemin, taille=PC, cache=False, telephone=False):  # noqa: F811
    e = Ecran(navigateur, taille)
    for s in (FAUX_AUDIO, PETIT) + ((CACHE,) if cache else ()) + ((SANS_VIDEO,) if telephone else ()):
        e.contexte.add_init_script(s)
    e.page.goto(serveur + chemin)
    e.page.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    e.page.get_by_role("button", name="Se connecter").click()
    return e


def film_a_jour(api, sid, delai=240):  # noqa: F811
    fin = time.monotonic() + delai
    while time.monotonic() < fin:
        f = api.get(f"/api/soirees/{sid}/ouverture").json()["film"]
        if f["a_jour"]:
            return f
        time.sleep(0.3)
    raise AssertionError("le film ne s'est pas fait tout seul")


def images(chemin):
    """Chaque image du film, décodée (aucune erreur de décodage tolérée), et la durée du son."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(chemin), "-map", "0:v", "-fps_mode", "passthrough",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True)
    assert not r.stderr, r.stderr[:300]
    pas = 320 * 180 * 3
    return [Image.frombytes("RGB", (320, 180), r.stdout[i:i + pas]) for i in range(0, len(r.stdout), pas)]


def paquets(chemin, piste):
    s = subprocess.run(["ffprobe", "-v", "error", "-select_streams", piste, "-show_entries", "packet=pts_time,data_hash",
                        "-show_data_hash", "md5", "-of", "json", str(chemin)], check=True, capture_output=True, text=True).stdout
    return [(p["pts_time"], p["data_hash"]) for p in json.loads(s)["packets"]]


@pytest.fixture
def hymne(serveur, api, lieux):  # noqa: F811
    connecter(api)
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    yield
    api.put("/api/reglages", json={"ouverture_style": "terre"})
    api.delete("/api/sons/hymne")


@pytest.mark.skipif(not shutil.which("ffprobe"), reason="ffprobe absent")
def test_photo_apero_raccordee(serveur, navigateur, api, hymne, tmp_path):  # noqa: F811
    sid = soiree(api, "Apéro raccordé")
    pc = entrer(serveur, navigateur, f"/#/soiree/{sid}")
    tel = None
    try:
        p = pc.page
        p.locator("[data-preparer-film]").click()
        p.locator('[data-tournage="fini"]').wait_for(state="attached", timeout=240000)
        p.get_by_role("button", name="Fermer").click()
        avant = tmp_path / "avant.webm"
        avant.write_bytes(api.get(f"/api/soirees/{sid}/ouverture/film").content)
        pc.contexte.close()
        # le téléphone envoie la photo ; le PC n'est pas encore ouvert : l'écran le dit
        tel = entrer(serveur, navigateur, f"/#/soiree/{sid}", TELEPHONE, telephone=True)
        tel.page.locator('[data-film-ouverture-reglage="pret"]').wait_for(timeout=10000)
        tel.contexte.close()
        assert api.put(f"/api/soirees/{sid}/apero", content=_jpeg(APERO)).status_code == 200
        # le PC, à l'arrière-plan, sur un autre écran de la régie
        pc = entrer(serveur, navigateur, "/#/reglages", cache=True)
        pc.page.evaluate("() => { window.__n = 0; const v = VideoEncoder.prototype.encode;"
                         "VideoEncoder.prototype.encode = function (...a) { window.__n++; return v.apply(this, a) } }")
        t0 = time.monotonic()
        film_a_jour(api, sid)
        print("raccord :", round(time.monotonic() - t0, 1), "s")
        assert 30 <= pc.page.evaluate("window.__n") < 70                 # 8 s sur 100, pas le film entier
        apres = tmp_path / "apres.webm"
        apres.write_bytes(api.get(f"/api/soirees/{sid}/ouverture/film").content)
        a, b = paquets(avant, "v"), paquets(apres, "v")
        assert len(a) == len(b) and [x[0] for x in a] == [x[0] for x in b]            # même nombre, mêmes instants
        change = [i for i in range(len(a)) if a[i][1] != b[i][1]]
        r = api.get(f"/api/soirees/{sid}/ouverture").json()["film"]["reperes"]
        assert change and min(change) >= int(r["convergence"] * FPS) - 1 and max(change) <= int(r["plongee"] * FPS) + 1
        assert paquets(avant, "a") == paquets(apres, "a")                             # la musique n'a pas bougé
        for f in (avant, apres):
            t = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "packet=pts_time,size,flags", "-of", "csv=p=0", str(f)], capture_output=True, text=True)
            l = t.stdout.split()
            print("DIAG", f.name, len(l), l[:3], l[-4:], "min", min(int(x.split(",")[1]) for x in l), "err", t.stderr[:200])
            for piste in ("0:v", "0:a"):
                t = subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(f), "-map", piste, "-f", "null", "-"], capture_output=True, text=True)
                print("DIAG", piste, t.returncode, t.stderr[:300])
            t = subprocess.run(["ffmpeg", "-v", "trace", "-i", str(f), "-map", "0:v", "-f", "null", "-"], capture_output=True, text=True)
            L = t.stderr.splitlines(); k = [i for i, x in enumerate(L) if "Opus packet header" in x]
            print("DIAG trace", len(k), [L[max(0, i - 3):i + 2] for i in k[:2]])
        print("DIAG", subprocess.run("google-chrome --version; ffmpeg -version | head -1", shell=True, capture_output=True, text=True).stdout)
        w = tmp_path / "t.webm"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=d=2:s=320x180:r=4", "-f", "lavfi", "-i", "sine=d=2", "-c:v", "libvpx-vp9", "-c:a", "libopus", str(w)])
        print("DIAG temoin", subprocess.run(["ffmpeg", "-v", "error", "-i", str(w), "-map", "0:v", "-f", "null", "-"], capture_output=True, text=True).stderr)
        ia, ib = images(avant), images(apres)
        assert len(ib) == len(b)
        milieu = int((r["convergence"] + 5) * FPS)
        assert all(abs(x - y) < 45 for x, y in zip(ib[milieu].getpixel((160, 72)), APERO))      # la photo est là
        assert not all(abs(x - y) < 45 for x, y in zip(ia[milieu].getpixel((160, 72)), APERO))
        assert api.get(f"/api/soirees/{sid}/ouverture/film/tournage").json()["demande"] is False
    finally:
        pc.contexte.close()


def test_film_entier_tout_seul_sur_l_ecran_tele(serveur, navigateur, api, hymne):  # noqa: F811
    """Aucun film prêt : l'écran télé (seul ouvert sur le PC) le tourne en entier, sans rien afficher."""
    sid = soiree(api, "Apéro sans film")
    tele = entrer(serveur, navigateur, "/#/tele")
    tel = entrer(serveur, navigateur, f"/#/soiree/{sid}", TELEPHONE, telephone=True)
    try:
        tel.page.locator('[data-film-ouverture-reglage="aucun"]').wait_for(timeout=10000)
        assert api.put(f"/api/soirees/{sid}/apero", content=_jpeg(APERO)).status_code == 200
        tel.page.reload()
        tel.page.locator("[data-film-en-cours]").wait_for(timeout=30000)
        tel.verifier("139-telephone-en-cours")
        assert tele.page.locator("[data-film-auto]").count() == 0
        film_a_jour(api, sid)
        tel.page.locator('[data-film-ouverture-reglage="pret"]').wait_for(timeout=10000)
        tele.verifier("139-tele")
    finally:
        tel.contexte.close()
        tele.contexte.close()
