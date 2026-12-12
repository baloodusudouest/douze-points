"""1.8 : la vignette d'écran d'un selfie de duo, montrée sur la télé (écran des jumeaux de vote).

Un selfie d'iPhone pèse plusieurs mégaoctets et arrive parfois en HEIC, que le navigateur d'une télé ne lit pas
(conseil 1.8.0). À la réception, on en fait une copie JPEG réduite, tournée dans le bon sens. L'original part à Immich
comme avant ; la vignette reste sur le NAS jusqu'à l'archivage de la soirée."""
from __future__ import annotations

import logging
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
