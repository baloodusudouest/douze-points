"""1.82 (demande du propriétaire du 01/01/2027) : le « 12 » d'une ville qui n'a pas le sien, fait par l'hôte avec ChatGPT et déposé depuis l'onglet Habillage.

Il reste dans `<données>/douze/` : <clé>.webp, <clé>-petit.webp, <clé>.json ({ ville, pourquoi }). Mêmes tailles que ceux de l'appli
(frontend/public/douze). L'image arrive sur un aplat vert ou magenta, comme le demande le texte donné à l'IA : le fond part ici. Sans FastAPI."""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageOps
except ImportError:  # pragma: no cover
    Image = None

CLE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
GRAND, PETIT, MARGE = (1100, 663), (300, 181), 14
OCTETS_MAX = 15 * 1024 * 1024
COTE_MAX = 6000


class ImageRefusee(ValueError):
    pass


def cle(ville_simple: str) -> str:
    """`ville_simple` : la ville sans accents ni majuscules (main.cle_ville)."""
    return re.sub(r"[^a-z0-9]+", "-", ville_simple).strip("-")[:60]


def detourer(octets: bytes):
    """L'image RGBA recadrée sur le « 12 », fond retiré. Une image déjà transparente garde sa transparence."""
    try:
        im = Image.open(io.BytesIO(octets))
        if max(im.size) > COTE_MAX:
            raise ImageRefusee("Image trop grande.")
        im = ImageOps.exif_transpose(im).convert("RGBA")
    except ImageRefusee:
        raise
    except Exception as e:  # noqa: BLE001
        raise ImageRefusee("Cette image ne se lit pas : il faut un png, un jpeg ou un webp.") from e
    im.thumbnail((2200, 2200))
    a = np.asarray(im).astype(np.float32)
    rvb, alpha = a[..., :3], a[..., 3] / 255
    h, l = alpha.shape
    bord = np.concatenate([a[:6].reshape(-1, 4), a[-6:].reshape(-1, 4), a[:, :6].reshape(-1, 4), a[:, -6:].reshape(-1, 4)])
    if np.median(bord[:, 3]) > 128:
        r, v, b = np.median(bord[:, :3], axis=0)
        if v - max(r, b) > 90:
            exces = rvb[..., 1] - np.maximum(rvb[..., 0], rvb[..., 2])
            canaux, plein = (1,), v - max(r, b)
        elif min(r, b) - v > 90:
            exces = np.minimum(rvb[..., 0], rvb[..., 2]) - rvb[..., 1]
            canaux, plein = (0, 2), min(r, b) - v
        else:
            raise ImageRefusee("Le fond n'est ni vert ni magenta : redemande l'image avec un fond uni, comme dans le texte.")
        alpha = alpha * (1 - np.clip((exces / plein - 0.12) / 0.58, 0, 1))
        rvb = rvb.copy()
        for c in canaux:                       # le reflet du fond sur le bord s'en va avec lui
            rvb[..., c] -= np.clip(exces, 0, None)
    dedans = alpha > 0.5
    part = float(dedans.mean())
    ys, xs = np.where(dedans)
    # quelques points perdus ne comptent pas dans le cadre
    if not 0.06 < part < 0.8:
        raise ImageRefusee("Je ne trouve pas le « 12 » sur son fond uni : redemande l'image avec le modèle.")
    x0, x1, y0, y1 = (int(np.percentile(xs, 0.05)), int(np.percentile(xs, 99.95)) + 1, int(np.percentile(ys, 0.05)), int(np.percentile(ys, 99.95)) + 1)
    if not 1.2 < (x1 - x0) / max(1, y1 - y0) < 2.3:
        raise ImageRefusee("Ce « 12 » n'a pas les proportions du modèle : redemande l'image en joignant le modèle.")
    jeu = round((x1 - x0) * 0.008)
    x0, y0, x1, y1 = max(0, x0 - jeu), max(0, y0 - jeu), min(l, x1 + jeu), min(h, y1 + jeu)
    sortie = np.dstack([np.clip(rvb, 0, 255), alpha * 255]).round().astype(np.uint8)[y0:y1, x0:x1]
    return Image.fromarray(sortie, "RGBA")


def ranger(donnees: Path, ident: str, ville: str, octets: bytes, pourquoi: str = "") -> None:
    im = detourer(octets)
    k = min((GRAND[0] - 2 * MARGE) / im.width, (GRAND[1] - 2 * MARGE) / im.height)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    grand = Image.new("RGBA", GRAND)
    grand.paste(im, ((GRAND[0] - im.width) // 2, (GRAND[1] - im.height) // 2))
    dossier = Path(donnees) / "douze"
    dossier.mkdir(parents=True, exist_ok=True)
    for nom, image in ((f"{ident}-petit", grand.resize(PETIT, Image.LANCZOS)), (ident, grand)):          # le grand en dernier : c'est lui qui dit « là »
        essai = dossier / f".{nom}.part"
        image.save(essai, "WEBP", quality=88, method=6)
        essai.replace(dossier / f"{nom}.webp")
    (dossier / f"{ident}.json").write_text(json.dumps({"ville": ville, "pourquoi": pourquoi}, ensure_ascii=False), encoding="utf-8")


def trouver(donnees: Path, ident: str) -> dict | None:
    """{ ville, pourquoi, version } ; None : pas déposé."""
    f = Path(donnees) / "douze" / f"{ident}.webp"
    if not CLE.fullmatch(ident or "") or not f.is_file():
        return None
    try:
        d = json.loads((f.parent / f"{ident}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    d = d if isinstance(d, dict) else {}
    return {"ville": str(d.get("ville") or ident), "pourquoi": str(d.get("pourquoi") or ""), "version": f"{f.stat().st_mtime_ns // 1_000_000:x}"}


def tous(donnees: Path) -> list[str]:
    return sorted(p.stem for p in (Path(donnees) / "douze").glob("*.webp") if not p.stem.endswith("-petit") and trouver(donnees, p.stem))


def retirer(donnees: Path, ident: str) -> bool:
    la = trouver(donnees, ident) is not None
    for nom in (f"{ident}.webp", f"{ident}-petit.webp", f"{ident}.json"):
        (Path(donnees) / "douze" / nom).unlink(missing_ok=True)
    return la


def demande(ville: str, pays: str, ident: str) -> str:
    """Le texte à donner à ChatGPT avec le modèle : une recherche sur la ville, puis l'image (mêmes règles que tous les autres « 12 »)."""
    lieu = f"{ville} ({pays})" if pays else ville
    return f"""Je t'envoie une image modèle, 12-gabarit.png : un « 12 » blanc sur fond vert. Je veux ce même « 12 » pour {lieu}.

1. La recherche
Cherche sur le web ce qui n'appartient qu'à {ville} : un savoir-faire, une matière, un bâtiment, une spécialité, un paysage. Donne-moi trois idées en une ligne chacune, avec ta source, puis choisis toi-même la plus reconnaissable. Il faut une seule matière ou un seul objet répété, qui peut remplir les chiffres (par exemple des carreaux, du verre taillé, des rouages, des fleurs serrées, du bois sculpté).

2. L'image
Crée une seule image : le « 12 » fait de cette matière, comme un vrai objet en volume photographié en studio.
- Format paysage 1536 × 1024 pixels, PNG, nommé {ident}.png.
- Le « 12 » garde exactement la silhouette, la taille et la place du modèle : vu bien de face, centré, chiffres droits, jamais penchés. La matière remplit la silhouette ; de petits détails peuvent dépasser de quelques pixels, pas plus.
- Une légère profondeur, visible à droite et en bas.
- Lumière de studio douce qui vient d'en haut à gauche, photo réaliste, très nette, matières riches. On doit lire « 12 » au premier coup d'œil, même en tout petit.
- Fond : un aplat vert pur uni #00FF00, sans dégradé, sans sol, sans ombre portée et sans reflet de couleur sur l'objet. S'il y a du vert dans ta matière, prends un fond magenta pur uni #FF00FF à la place. La couleur du fond n'apparaît nulle part dans le « 12 ».
- Le trou au-dessus de la barre du 2 et l'espace entre le 1 et le 2 montrent le fond, rien d'autre.
- Aucun autre texte, aucune lettre, aucun autre chiffre, aucun logo, aucun drapeau, aucun blason, aucune marque, aucun filigrane, aucune personne.
Avant de me la donner, vérifie : même silhouette que le modèle, fond uni, aucun texte. Sinon, refais-la.

3. La phrase
Écris en français, en deux phrases simples et 200 caractères au plus, pourquoi ce « 12 » est fait ainsi, pour quelqu'un qui ne connaît pas {ville}."""
