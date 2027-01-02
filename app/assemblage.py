"""1.84 (demande du propriétaire du 02/01/2027) : les films du mode d'emploi arrivent sans écran de téléphone et sans « 12 » ; le NAS les pose
d'avance, pour qu'une ville ou un écran de note qui change ne demande jamais de refaire un film.

**Un seul fichier par film.** Un film est un mp4 ordinaire, suivi d'une boîte `uuid` que les lecteurs ignorent : une archive zip avec
`film.json` (les places, image par image), `douze.webp` (le « 12 » du film, pour le repli) et `masques.mp4` (ce qui passe devant). Une vidéo de
téléphone est un mp4 du même genre, avec une étiquette sans place.

**Rien n'est réencodé sauf les passages concernés.** Le film est encodé par groupes de `GROUPE` images qui se suffisent (pas d'images B). Le
NAS refait les groupes où se voit un téléphone ou un « 12 », garde les autres à l'octet près, et recopie le son. Chaque passage refait est gardé :
changer de ville ne recalcule pas le téléphone.

Ce module ne connaît ni la base ni les soirées. Tout échec lève `montage.MontageErreur` ; l'appli joue alors une autre vidéo."""
from __future__ import annotations

import hashlib
import io
import json
import os
import secrets
import subprocess
import zipfile
from pathlib import Path

import cv2
import numpy as np

from .montage import MontageErreur, _lancer

SIGNE = b"12points-films-1"                 # les seize octets de la boîte uuid
GROUPE = 30                                 # images par groupe, dans les films comme ici
FORMAT = 1                                  # à augmenter si le dessin change : tout se refait
ETIQUETTE_MAX = 40 * 1024 * 1024
PASSAGE_MAX_S = 3600
CRF = 18                                    # la qualité ; un film peut dire la sienne (« crf »). `stitchable` : elle n'entre pas dans les en-têtes
X264 = ["-c:v", "libx264", "-preset", "veryfast", "-x264-params", "stitchable=1", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p", "-bf", "0", "-g", str(GROUPE),
        "-keyint_min", str(GROUPE), "-sc_threshold", "0", "-flags", "+cgop", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-color_range", "tv", "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:chroma_sample_loc_type=1"]          # ffmpeg 7 ne garde pas les options d'avant
# Les en-têtes des films livrés : ce que l'encodeur doit écrire ici aussi, sinon tout le film est à refaire au lieu de quelques passages
ENTETES = "67640029acb403c0113f2e02d404040694000003000400000300f03c60ca807c68ef3cb0"
EXACT = "flags=bicubic+accurate_rnd+full_chroma_int+full_chroma_inp"        # sans lui, chaque passage assombrit l'image de deux ou trois valeurs
COULEURS = f"scale=in_range=pc:out_range=tv:out_color_matrix=bt709:{EXACT},setsar=1"


# ---------------------------------------------------------------- l'étiquette
def _boites(f, fin: int):
    """Les boîtes du premier niveau d'un mp4 : (type, début du contenu, fin)."""
    place = 0
    while place + 8 <= fin:
        f.seek(place)
        entete = f.read(16)
        taille, debut = int.from_bytes(entete[:4], "big"), place + 8
        if taille == 1:
            taille, debut = int.from_bytes(entete[8:16], "big"), place + 16
        elif taille == 0:
            taille = fin - place
        if taille < debut - place or place + taille > fin:
            return
        yield entete[4:8], debut, place + taille
        place += taille


def _archive(fichier: Path) -> bytes | None:
    with open(fichier, "rb") as f:
        for sorte, debut, fin in _boites(f, fichier.stat().st_size):
            if sorte == b"uuid" and fin - debut > 16:
                f.seek(debut)
                if f.read(16) == SIGNE:
                    if fin - debut > ETIQUETTE_MAX:
                        raise MontageErreur("Étiquette trop lourde.")
                    return f.read(fin - debut - 16)
    return None


def etiquette(fichier: Path) -> dict | None:
    """Ce que dit l'étiquette d'un film ou d'un téléphone, ou None : une vidéo ordinaire."""
    try:
        octets = _archive(fichier)
    except OSError as e:
        raise MontageErreur(f"Étiquette illisible : {type(e).__name__}.") from e
    return None if octets is None else lire(octets)


def lire(octets: bytes) -> dict:
    """L'étiquette, d'après son archive (le contenu de la boîte, sans la signature)."""
    try:
        with zipfile.ZipFile(io.BytesIO(octets)) as z:
            d = json.loads(z.read("film.json"))
    except (KeyError, ValueError, zipfile.BadZipFile) as e:
        raise MontageErreur(f"Étiquette illisible : {type(e).__name__}.") from e
    if not isinstance(d, dict) or d.get("version") != 1 or d.get("sorte") not in ("film", "telephone"):
        raise MontageErreur("Étiquette d'une autre version de l'appli.")
    return d


def etiqueter(fichier: Path, d: dict, pieces: dict[str, bytes] | None = None) -> None:
    """Pose l'étiquette à la fin d'un mp4 (les films sont faits hors de l'appli ; sert aussi aux essais)."""
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("film.json", json.dumps(d, separators=(",", ":"), ensure_ascii=False))
        for nom, octets in (pieces or {}).items():
            z.writestr(nom, octets, zipfile.ZIP_STORED)
    contenu = SIGNE + tampon.getvalue()
    with open(fichier, "ab") as f:
        f.write((len(contenu) + 8).to_bytes(4, "big") + b"uuid" + contenu)


def _piece(fichier: Path, nom: str) -> bytes | None:
    octets = _archive(fichier)
    with zipfile.ZipFile(io.BytesIO(octets or b"")) as z:
        return z.read(nom) if nom in z.namelist() else None


# ---------------------------------------------------------------- les images
def _lire_images(fichier: Path, debut: int, nombre: int, fps: int, large: int, haut: int, gris: bool = False):
    """Les images `debut` … d'une vidéo, en BGR (ou en gris), l'une après l'autre. Chacune une seule fois : sans
    `passthrough`, ffmpeg arrondit le repère et double la première, et tout le passage a une image de retard."""
    c, px = ("gray", 1) if gris else ("bgr24", 3)
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{max(0.0, (debut - 0.25) / fps):.5f}", "-i", str(fichier), "-frames:v", str(nombre), "-fps_mode", "passthrough",
                          "-an", *([] if gris else ["-vf", f"scale=in_color_matrix=bt709:in_range=tv:out_range=pc:{EXACT}"]), "-f", "rawvideo", "-pix_fmt", c, "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        taille = large * haut * px
        for _ in range(nombre):
            octets = p.stdout.read(taille)
            if len(octets) < taille:
                raise MontageErreur("La vidéo s'arrête avant la fin du passage.")
            yield np.frombuffer(octets, np.uint8).reshape((haut, large) if gris else (haut, large, 3))
    finally:
        p.stdout.close()
        p.kill()
        p.wait()


def _poser(image: np.ndarray, sprite: np.ndarray, m, masque: np.ndarray | None, fond=None) -> None:
    """Pose `sprite` (BGRA, alpha prémultiplié, flottants) dans `image` par la matrice `m` (sprite vers image). `masque` : ce qui reste visible.
    `fond` : la couleur que le film a déjà sous le sprite : l'écart s'ajoute, ce qui passe devant à moitié transparent reste juste."""
    h, l = sprite.shape[:2]
    M = np.array([[m[0], m[2], m[4]], [m[1], m[3], m[5]]], np.float64)
    coins = M @ np.array([[0, l, l, 0], [0, 0, h, h], [1, 1, 1, 1]], np.float64)
    H, L = image.shape[:2]
    x0, y0 = max(0, int(np.floor(coins[0].min())) - 1), max(0, int(np.floor(coins[1].min())) - 1)
    x1, y1 = min(L, int(np.ceil(coins[0].max())) + 2), min(H, int(np.ceil(coins[1].max())) + 2)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    M[0, 2] -= x0
    M[1, 2] -= y0
    echelle = float(np.sqrt(abs(M[0, 0] * M[1, 1] - M[0, 1] * M[1, 0])))
    if echelle < 0.02:
        return
    s = sprite
    while echelle < 0.6:                                   # réduire d'abord : sinon les bords scintillent
        s = cv2.resize(s, (max(1, s.shape[1] // 2), max(1, s.shape[0] // 2)), interpolation=cv2.INTER_AREA)
        rx, ry = s.shape[1] / l, s.shape[0] / h
        echelle = float(np.sqrt(abs(M[0, 0] * M[1, 1] - M[0, 1] * M[1, 0]) / (rx * ry)))
    rx, ry = s.shape[1] / l, s.shape[0] / h
    # cv2 compte les pixels par leur centre, le canvas par leur coin
    A = np.array([[M[0, 0] / rx, M[0, 1] / ry, 0], [M[1, 0] / rx, M[1, 1] / ry, 0]], np.float64)
    A[:, 2] = [M[0, 2] + 0.5 * (A[0, 0] + A[0, 1]) - 0.5, M[1, 2] + 0.5 * (A[1, 0] + A[1, 1]) - 0.5]
    w = cv2.warpAffine(s, A, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = w[:, :, 3:4]
    zone = image[y0:y1, x0:x1].astype(np.float32)
    v = 1.0
    if masque is not None:
        v = cv2.resize(masque, (L, H), interpolation=cv2.INTER_LINEAR)[y0:y1, x0:x1, None].astype(np.float32) / 255
    if fond is not None:
        zone += v * (w[:, :, :3] - a * np.array(fond[::-1], np.float32))
    else:
        zone = zone * (1 - a * v) + w[:, :, :3] * v
    image[y0:y1, x0:x1] = np.clip(zone + 0.5, 0, 255).astype(np.uint8)


def _premultiplier(bgra: np.ndarray) -> np.ndarray:
    f = bgra.astype(np.float32)
    f[:, :, 3] /= 255
    f[:, :, :3] *= f[:, :, 3:4]
    return f


class _Douze:
    """Le « 12 » à poser, à la taille de celui du film : même largeur au plus, même hauteur au plus."""

    def __init__(self, octets: bytes, d: dict):
        im = cv2.imdecode(np.frombuffer(octets, np.uint8), cv2.IMREAD_UNCHANGED)
        if im is None or im.ndim != 3:
            raise MontageErreur("Image du « 12 » illisible.")
        if im.shape[2] == 3:
            im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
        if not (im[:, :, 3] > 8).any():
            raise MontageErreur("Image du « 12 » vide.")
        self.im, self.h, self.l = im, im.shape[0], im.shape[1]
        self.echelle = min(1.0 / self.l, float(d.get("rapport") or 1) / self.h)            # largeur 1 dans le repère du film
        self.sprite, self.lueurs, self.table = _premultiplier(im), {}, d.get("lueurs") or []

    def _lueur(self, k: int, taille: float) -> tuple[np.ndarray, int]:
        """L'ombre du canvas : l'alpha flouté, de sa couleur. Calculée une fois, à la plus grande taille vue."""
        if k not in self.lueurs:
            rvb, op, flou = self.table[k]
            px = max(taille, 60.0) * self.echelle                       # pixels d'écran pour un pixel de l'image
            sigma = max(0.5, flou / 2 / px)
            r = max(1, min(8, int(sigma // 6)))                         # floue en petit : pareil à l'œil, bien plus vite
            bord = int(sigma * 2.6) + 2
            a = cv2.copyMakeBorder(self.im[:, :, 3], bord, bord, bord, bord, cv2.BORDER_CONSTANT, value=0).astype(np.float32) / 255
            petit = cv2.GaussianBlur(cv2.resize(a, (max(1, a.shape[1] // r), max(1, a.shape[0] // r)), interpolation=cv2.INTER_AREA), (0, 0), sigma / r)
            a = cv2.resize(petit, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR) * op
            self.lueurs[k] = (np.dstack([a * rvb[2], a * rvb[1], a * rvb[0], a]).astype(np.float32), bord)
        return self.lueurs[k]

    def poser(self, image: np.ndarray, place: list, masque) -> None:
        m, (op, k) = place[:6], place[6:8]
        taille = float(np.sqrt(abs(m[0] * m[3] - m[1] * m[2])))
        sprites = ([self._lueur(int(k), taille)] if k >= 0 else []) + [(self.sprite, 0)]
        e = self.echelle
        for s, bord in sprites:
            dx, dy = -(self.l / 2 + bord) * e, -(self.h / 2 + bord) * e
            M = [m[0] * e, m[1] * e, m[2] * e, m[3] * e, m[0] * dx + m[2] * dy + m[4], m[1] * dx + m[3] * dy + m[5]]
            _poser(image, s if op >= 0.999 else s * np.float32(op), M, masque)


# ---------------------------------------------------------------- le travail
def _groupes(d: dict, avec_douze: bool, avec_tel: bool) -> list[tuple[int, int]]:
    """Les groupes d'images à refaire, réunis en passages [a, b[ (numéros de groupe)."""
    pris = set()
    for cle, actif in (("telephone", avec_tel), ("douze", avec_douze)):
        if actif:
            pris |= {int(n) // GROUPE for n in (d.get(cle) or {}).get("places", {})}
    sortie: list[list[int]] = []
    for g in sorted(pris):
        if sortie and sortie[-1][1] == g:
            sortie[-1][1] = g + 1
        else:
            sortie.append([g, g + 1])
    return [(a, b) for a, b in sortie]


def _decouper(flux: bytes) -> list[bytes]:
    """Un flux H.264 « annexe B » coupé au début de chaque groupe (juste avant son SPS)."""
    debuts, place = [], 0
    while (place := flux.find(b"\x00\x00\x01", place)) >= 0:
        if flux[place + 3] & 31 == 7:
            debuts.append(place - 1 if place and flux[place - 1] == 0 else place)
        place += 3
    return [flux[a:b] for a, b in zip(debuts, [*debuts[1:], len(flux)])]


def _reglage(groupe: bytes) -> bytes:
    """Les en-têtes SPS et PPS d'un groupe : deux encodages ne se mettent bout à bout que s'ils sont les mêmes."""
    parties = [p.rstrip(b"\x00") for p in groupe.split(b"\x00\x00\x01")[1:6]]
    return b"|".join(p for p in parties if p and p[0] & 31 in (7, 8))


def _flux(fichier: Path) -> bytes:
    return _lancer(["ffmpeg", "-nostdin", "-v", "error", "-i", str(fichier), "-map", "0:v:0", "-c", "copy", "-bsf:v", "h264_mp4toannexb", "-f", "h264", "-"], 300)


class _Masques:
    """Ce qui reste visible du téléphone ou du « 12 » quand quelque chose passe devant ; lu une fois, gardé sur le disque."""

    def __init__(self, film: Path, d: dict, dossier: Path):
        self.rang, self.images = {}, None
        liste = (d.get("masques") or {}).get("images") or []
        if not liste:
            return
        l, h = d["masques"]["largeur"], d["masques"]["hauteur"]
        brut = dossier / "masques.mp4"
        brut.write_bytes(_piece(film, "masques.mp4") or b"")
        sortie = dossier / "masques.raw"
        _lancer(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(brut), "-f", "rawvideo", "-pix_fmt", "gray", str(sortie)], 300)
        if sortie.stat().st_size != l * h * len(liste):
            raise MontageErreur("Masques incomplets.")
        self.images = np.memmap(sortie, np.uint8, "r", shape=(len(liste), h, l))
        self.rang = {(s, int(n), int(k)): i for i, (s, n, k) in enumerate(liste)}

    def de(self, sorte: str, n: int, k: int):
        i = self.rang.get((sorte, n, k))
        return None if i is None else self.images[i]


def _rang_telephone(temps: list, n: int) -> int:
    """L'image de la vidéo du téléphone à montrer à l'image `n` du film : la même, sauf entre les repères de `temps`."""
    for (a, x), (b, y) in zip(temps, temps[1:]):
        if a <= n < b and b > a:
            return round(x + (y - x) * (n - a) / (b - a))
    return n


def _passage(film: Path, d: dict, a: int, b: int, telephone: Path | None, douze: _Douze | None, masques: _Masques, sortie: Path, arreter) -> None:
    L, H, fps, tel = d["largeur"], d["hauteur"], d["fps"], d.get("telephone") or {}
    debut, fin = a * GROUPE, min(b * GROUPE, d["images"])
    places_t, places_d = tel.get("places", {}) if telephone else {}, (d.get("douze") or {}).get("places", {}) if douze else {}
    ecran = None
    if telephone and any(str(n) in places_t for n in range(debut, fin)):
        vues = [_rang_telephone(tel.get("temps") or [], n) for n in range(debut, fin) if str(n) in places_t]
        e = etiquette(telephone) or {}
        ecran = {"l": e["largeur"], "h": e["hauteur"], "a": max(0, min(vues)), "b": min(e["images"] - 1, max(vues))}
        forme = np.zeros((ecran["h"] * 2, ecran["l"] * 2), np.uint8)            # les coins ronds, lissés
        r = round(tel["rayon"] * 2 * ecran["l"] / tel["largeur"])
        cv2.rectangle(forme, (r, 0), (forme.shape[1] - r - 1, forme.shape[0] - 1), 255, -1)
        cv2.rectangle(forme, (0, r), (forme.shape[1] - 1, forme.shape[0] - r - 1), 255, -1)
        for x in (r, forme.shape[1] - r - 1):
            for y in (r, forme.shape[0] - r - 1):
                cv2.circle(forme, (x, y), r, 255, -1)
        ecran["forme"] = cv2.resize(forme, (ecran["l"], ecran["h"]), interpolation=cv2.INTER_AREA).astype(np.float32)[:, :, None] / 255
        ecran["lecteur"], ecran["rang"], ecran["image"] = _lire_images(telephone, ecran["a"], ecran["b"] - ecran["a"] + 1, fps, ecran["l"], ecran["h"]), ecran["a"] - 1, None
    encodeur = subprocess.Popen(["nice", "-n", "15", "ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{L}x{H}", "-r", str(fps), "-i", "-",
                                 "-vf", COULEURS, *X264, "-crf", str(int(d.get("crf") or CRF)), "-f", "h264", str(sortie)], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    lecture = _lire_images(film, debut, fin - debut, fps, L, H)
    try:
        for n, brute in enumerate(lecture, debut):
            if arreter and arreter():
                raise MontageErreur("Interrompu.")
            image, cle = brute, str(n)
            if cle in places_t and ecran:
                voulu = max(ecran["a"], min(ecran["b"], _rang_telephone(tel.get("temps") or [], n)))
                while ecran["rang"] < voulu:
                    ecran["image"], ecran["rang"] = next(ecran["lecteur"]), ecran["rang"] + 1
                image = image.copy() if image is brute else image
                s = np.dstack([ecran["image"].astype(np.float32) * ecran["forme"], ecran["forme"]])
                k = tel["largeur"] / ecran["l"]
                for i, m in enumerate(places_t[cle]):               # deux pendant un volet : la scène qui part et celle qui arrive
                    _poser(image, s, [m[0] * k, m[1] * k, m[2] * k, m[3] * k, m[4], m[5]], masques.de("telephone", n, i), tel["fond"])
            if cle in places_d:
                image = image.copy() if image is brute else image
                for i, place in enumerate(places_d[cle]):
                    douze.poser(image, place, masques.de("douze", n, i))
            encodeur.stdin.write(image.tobytes())
        encodeur.stdin.close()
        if encodeur.wait(600):
            raise MontageErreur("L'encodeur a échoué.")
    except (BrokenPipeError, subprocess.TimeoutExpired, StopIteration) as e:
        raise MontageErreur(type(e).__name__) from e
    finally:
        lecture.close()
        if ecran:
            ecran["lecteur"].close()
        if encodeur.poll() is None:
            encodeur.kill()
            encodeur.wait()


def empreinte(*pieces) -> str:
    return hashlib.sha256("|".join(map(str, (FORMAT, *pieces))).encode()).hexdigest()[:20]


def assembler(film: Path, cle_film: str, sortie: Path, passages: Path, telephone: tuple[Path, str] | None, douze: tuple[bytes, str] | None, arreter=None) -> dict:
    """Le film avec le téléphone et le « 12 » dedans. `cle_film`, et la seconde valeur de `telephone` et de `douze` : ce qui change quand le fichier
    change. `douze` None : celui du film. Rend { refaits, gardes, groupes } (passages refaits, repris, groupes touchés)."""
    d = etiquette(film)
    if not d or d["sorte"] != "film":
        raise MontageErreur("Ce film n'a pas d'étiquette.")
    passages.mkdir(parents=True, exist_ok=True)
    travail = passages / f".travail-{secrets.token_hex(4)}"
    travail.mkdir()
    bilan = {"refaits": 0, "gardes": 0, "groupes": 0}
    try:
        groupes = _decouper(_flux(film))
        attendus = -(-d["images"] // GROUPE)
        if len(groupes) != attendus:
            raise MontageErreur(f"Film mal découpé : {len(groupes)} groupes au lieu de {attendus}.")
        masques = image = None
        places = {c: (d.get(c) or {}).get("places", {}) for c in ("telephone", "douze")}
        reglage, tout = _reglage(groupes[0]), False
        liste = _groupes(d, True, telephone is not None)
        while True:
            for a, b in liste:
                ici = lambda c: any(a * GROUPE <= int(n) < b * GROUPE for n in places[c])  # noqa: B023, E731
                cle = empreinte(cle_film, a, b, telephone[1] if telephone and ici("telephone") else "", (douze[1] if douze else "film") if ici("douze") else "")
                garde = passages / f"{cle}.h264"
                if not garde.exists():
                    if masques is None:
                        masques = _Masques(film, d, travail)
                        image = _Douze(douze[0] if douze else _piece(film, "douze.webp") or b"", d.get("douze") or {}) if places["douze"] else None
                    _passage(film, d, a, b, telephone[0] if telephone else None, image, masques, travail / "passage.h264", arreter)
                    os.replace(travail / "passage.h264", garde)
                    bilan["refaits"] += 1
                else:
                    os.utime(garde)
                    bilan["gardes"] += 1
                neufs = _decouper(garde.read_bytes())
                if len(neufs) != b - a:
                    garde.unlink(missing_ok=True)
                    raise MontageErreur("Passage mal découpé.")
                groupes[a:b] = neufs
                bilan["groupes"] += b - a
            if tout or all(_reglage(g) == reglage for g in groupes):
                break
            # l'encodeur du NAS n'écrit pas les mêmes en-têtes que celui des films : tout passe par lui, une fois, plus lent mais juste
            tout, liste = True, [(a, min(a + 20, attendus)) for a in range(0, attendus, 20)]
        (travail / "film.h264").write_bytes(b"".join(groupes))
        temporaire = travail / "sortie.mp4"
        _lancer(["ffmpeg", "-nostdin", "-y", "-v", "error", "-r", str(d["fps"]), "-f", "h264", "-i", str(travail / "film.h264"), "-i", str(film), "-map", "0:v:0", "-map", "1:a:0?",
                 "-c", "copy", "-movflags", "+faststart", str(temporaire)], PASSAGE_MAX_S)
        sortie.parent.mkdir(parents=True, exist_ok=True)
        os.replace(temporaire, sortie)
        return bilan
    except OSError as e:
        raise MontageErreur(type(e).__name__) from e
    finally:
        for f in travail.glob("*"):
            f.unlink(missing_ok=True)
        travail.rmdir()
