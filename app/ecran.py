"""1.8 : la vignette d'écran d'un selfie de duo, montrée sur la télé (écran des jumeaux de vote).

Un selfie d'iPhone pèse plusieurs mégaoctets et arrive parfois en HEIC, que le navigateur d'une télé ne lit pas
(conseil 1.8.0). À la réception, on en fait une copie JPEG réduite, tournée dans le bon sens. L'original part à Immich
comme avant ; la vignette reste sur le NAS jusqu'à l'archivage de la soirée."""
from __future__ import annotations

import io
import logging
import threading
from pathlib import Path

COTE = 1600          # plus grand côté, en pixels
COTE_IMAGE = 2400    # 1.13.1 : logo, bannière ou poster déposés en HEIC
QUALITE = 82
SEUIL_ALLEGER = 512 * 1024   # 1.22.1 : au-delà, un logo, une bannière ou un poster est réduit en WebP
QUALITE_WEBP = 85

try:
    from PIL import Image, ImageOps
except ImportError:  # pragma: no cover — image sans Pillow : pas de vignette, la carte garde « 📸 immortalisés »
    Image = None

try:
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover — sans OpenCV : la place du visage vient d'Immich
    cv2 = None

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except Exception:  # noqa: BLE001 — pas de HEIC : JPEG, PNG et WebP restent lus
    pass


def vignette(source: Path, cible: Path, cote: int = COTE) -> bool:
    """Écrit `cible` (JPEG réduit à `cote` px) d'après `source`. Rend False si l'image ne se lit pas : jamais d'erreur.
    1.9 : sert aussi à la photo apéro (2400 px)."""
    if Image is None:
        return False
    try:
        with Image.open(source) as im:
            im = ImageOps.exif_transpose(im)
            im.thumbnail((cote, cote))
            if im.mode not in ("RGB", "L"):
                im = im.convert("RGB")
            provisoire = cible.with_name("." + cible.name + ".part")
            im.save(provisoire, "JPEG", quality=QUALITE, optimize=True)
            provisoire.replace(cible)
        return True
    except Exception as e:  # noqa: BLE001
        logging.getLogger("douze-points").warning("Vignette d'écran impossible : %s", type(e).__name__)
        return False


CADRAGE = 2                  # 1.66 : change quand la façon de cadrer change : les photos déjà choisies se recadrent, le film refait le passage des invités
MODELE_VISAGES = Path(__file__).parent / "modeles" / "visages-yunet-2023mar.onnx"      # YuNet (licence MIT, modeles/LISEZMOI.md)
_VERROU_VISAGES = threading.Lock()


def visages(im) -> list[tuple[float, float, float, float]]:
    """1.66 : les visages d'une image RGB, du plus grand au plus petit (gauche, haut, droite, bas en fractions). Calculé ici, sur le NAS.
    Liste vide si rien n'est trouvé ou si OpenCV manque."""
    if cv2 is None or not MODELE_VISAGES.is_file():
        return []
    try:
        petit = im.copy()
        petit.thumbnail((640, 640))
        l, h = petit.size
        with _VERROU_VISAGES:
            _, r = cv2.FaceDetectorYN.create(str(MODELE_VISAGES), "", (l, h), 0.6).detect(np.asarray(petit)[:, :, ::-1].copy())
    except Exception as e:  # noqa: BLE001
        logging.getLogger("douze-points").warning("Visages illisibles : %s", type(e).__name__)
        return []
    v = [(float(x) / l, float(y) / h, float(x + a) / l, float(y + b) / h) for x, y, a, b in (r[:, :4] if r is not None else [])]
    return sorted(v, key=lambda c: -(c[2] - c[0]) * (c[3] - c[1]))


def _le_bon(trouves: list, cadre) -> tuple | None:
    """Le visage trouvé qui correspond à celui d'Immich. Immich le place parfois trop haut (vu le 29/12/2026) : sa largeur et sa place
    en largeur comptent plus que sa hauteur. None si aucun n'est assez proche."""
    cx, cy, lc = (cadre[0] + cadre[2]) / 2, (cadre[1] + cadre[3]) / 2, cadre[2] - cadre[0]
    ecart = lambda c: abs((c[0] + c[2]) / 2 - cx) + 0.35 * abs((c[1] + c[3]) / 2 - cy) + 0.5 * abs(c[2] - c[0] - lc)             # noqa: E731
    bon = min(trouves, key=ecart)
    return bon if ecart(bon) < 0.25 or len(trouves) == 1 else None


def cadrer(contenu: bytes, cible: Path, cadre: tuple[float, float, float, float] | None, cote: int = 1024, seulement_visage: bool = False) -> bool:
    """1.61 : un carré autour du visage, pour les cœurs, les ronds et l'arrivée. La photo n'est jamais déformée. 1.66 (remarque du
    propriétaire du 29/12/2026) : le visage est cherché dans la photo ; `cadre` (Immich : gauche, haut, droite, bas en fractions) dit
    lequel, et sert seul si rien n'est trouvé ; sans l'un ni l'autre, le carré du haut. Plusieurs visages de même taille sans `cadre` :
    ils tiennent tous. `seulement_visage` : False, sans rien écrire, quand aucun visage n'est trouvé. Rend False si l'image ne se lit pas."""
    if Image is None:
        return False
    try:
        with Image.open(io.BytesIO(contenu)) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            l, h = im.size
            trouves = visages(im)
            if seulement_visage and not trouves:
                return False
            if trouves and cadre:
                cadre = _le_bon(trouves, cadre) or cadre
            elif trouves:
                grand = trouves[0][3] - trouves[0][1]
                proches = [c for c in trouves if c[3] - c[1] >= 0.6 * grand]
                cadre = trouves[0] if len(proches) == 1 else tuple(f(c[k] for c in proches) for k, f in ((0, min), (1, min), (2, max), (3, max)))
            if cadre:
                # le visage prend presque la moitié du carré : les cheveux passent sous le creux du cœur, le menton au-dessus de sa pointe
                lv, hv = (cadre[2] - cadre[0]) * l, (cadre[3] - cadre[1]) * h
                c = min(l, h, max(hv * 2.1, lv * (2.1 if lv < hv * 1.3 else 1.45)))
                x, y = (cadre[0] + cadre[2]) / 2 * l - c / 2, (cadre[1] + cadre[3]) / 2 * h - c * 0.48
            else:
                c = min(l, h)
                x, y = (l - c) / 2, (h - c) * 0.2
            x, y = min(max(x, 0), l - c), min(max(y, 0), h - c)
            im = im.crop((round(x), round(y), round(x + c), round(y + c))).resize((cote, cote), Image.LANCZOS)
            provisoire = cible.with_name("." + cible.name + ".part")
            im.save(provisoire, "JPEG", quality=88, optimize=True)
            provisoire.replace(cible)
        return True
    except Exception as e:  # noqa: BLE001
        logging.getLogger("douze-points").warning("Photo d'arrivée impossible : %s", type(e).__name__)
        return False


def alleger(source: Path, cible: Path, cote: int = COTE_IMAGE) -> bool:
    """1.22.1 (audit du 12/12/2026) : copie WebP réduite à `cote` px d'un logo, d'une bannière ou d'un poster lourd.

    Avant, ces images étaient gardées telles quelles jusqu'à 6 Mo et servies à chaque téléphone d'invité au moment où
    tous scannent le QR code. Le WebP garde la transparence d'un logo PNG (le JPEG la perdrait). Une image animée
    n'est pas touchée. Rend False si l'image ne se lit pas ou est animée : l'appelant garde alors l'original."""
    if Image is None:
        return False
    try:
        with Image.open(source) as im:
            if getattr(im, "n_frames", 1) > 1:
                return False
            im = ImageOps.exif_transpose(im)
            im.thumbnail((cote, cote))
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")
            provisoire = cible.with_name("." + cible.name + ".part")
            im.save(provisoire, "WEBP", quality=QUALITE_WEBP, method=4)
            provisoire.replace(cible)
        return True
    except Exception as e:  # noqa: BLE001
        logging.getLogger("douze-points").warning("Image non allégée (original gardé) : %s", type(e).__name__)
        return False


# 1.33.3 (remarque du propriétaire du 21/12/2026) : un logo détouré noir sur le fond sombre de l'appli ne se voit pas. À l'import,
# on mesure ses couleurs ; si elles sont trop proches du fond, on garde la couleur d'une plaque à poser dessous.
FOND_APPLI = (21, 19, 17)          # #151311, le fond sombre des écrans
CONTRASTE_LISIBLE = 3.0            # en dessous, la couleur se perd dans le fond
CONTRASTE_PLAQUE = 4.5             # entre la couleur dominante du logo et la plaque
CLAIR, SOMBRE = (242, 236, 226), (26, 18, 38)


def _lumiere(rvb) -> float:
    def c(x):
        x /= 255
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, v, b = rvb
    return 0.2126 * c(r) + 0.7152 * c(v) + 0.0722 * c(b)


def contraste(a, b) -> float:
    la, lb = _lumiere(a), _lumiere(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def plaque_logo(chemin: Path) -> str:
    """Rend la couleur (#rrggbb) de la plaque à poser sous un logo détouré, ou « » quand il se lit tel quel : image sans
    transparence (le fond fait partie du logo), ou couleurs assez contrastées avec le fond sombre de l'appli.
    La couleur dominante est celle des pixels opaques ; la plaque est claire pour un logo sombre, sombre pour un logo
    clair, teintée d'un peu de la couleur du logo, avec au moins 4,5:1 entre les deux. Jamais d'erreur."""
    if Image is None:
        return ""
    try:
        with Image.open(chemin) as im:
            im = ImageOps.exif_transpose(im)
            if "A" not in im.getbands() and "transparency" not in im.info:
                return ""
            im = im.convert("RGBA")
            im.thumbnail((96, 96))
            brut = im.tobytes()
            pixels = [tuple(brut[i:i + 4]) for i in range(0, len(brut), 4)]
    except Exception as e:  # noqa: BLE001
        logging.getLogger("douze-points").warning("Logo non mesuré (aucune plaque) : %s", type(e).__name__)
        return ""
    if not pixels:
        return ""
    transparents = sum(1 for p in pixels if p[3] < 128)
    opaques = [p[:3] for p in pixels if p[3] >= 200]
    if transparents < 0.05 * len(pixels) or len(opaques) < max(12, 0.01 * len(pixels)):
        return ""
    perdus = sum(1 for p in opaques if contraste(p, FOND_APPLI) < CONTRASTE_LISIBLE)
    if perdus < 0.5 * len(opaques):
        return ""
    # la couleur dominante : le paquet de couleurs (16 niveaux par canal) le plus fourni, moyenné
    paquets: dict = {}
    for p in opaques:
        paquets.setdefault((p[0] >> 4, p[1] >> 4, p[2] >> 4), []).append(p)
    membres = max(paquets.values(), key=len)
    dominante = tuple(round(sum(m[i] for m in membres) / len(membres)) for i in range(3))
    choix = max((CLAIR, SOMBRE), key=lambda c: contraste(c, dominante))
    if contraste(choix, dominante) < CONTRASTE_PLAQUE:
        choix = max(((255, 255, 255), (0, 0, 0)), key=lambda c: contraste(c, dominante))
    teinte = tuple(round(c * 0.88 + d * 0.12) for c, d in zip(choix, dominante))
    if contraste(teinte, dominante) >= CONTRASTE_PLAQUE:
        choix = teinte
    return "#%02x%02x%02x" % choix
