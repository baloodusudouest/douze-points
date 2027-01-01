"""1.81 (choix du propriétaire du 01/01/2027) : les logos des éditions, importés par l'hôte en un seul fichier zip.

Ils restent dans `<données>/logos/`, jamais dans le dépôt : ce sont des images sous droits. Un fichier par édition, nommé
`<famille>-<année>.<ext>` : esc-1985.png, junior-2012.jpg, asia-2026.webp, intervision-2025.png. Module sans FastAPI."""
from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

NOM = re.compile(r"(esc|junior|asia|intervision)-((?:19|20)\d\d)\.(png|jpe?g|webp)", re.I)
IMAGE_MAX = 6 * 1024 * 1024
ZIP_MAX = 200 * 1024 * 1024
FICHIERS_MAX = 400


def famille(concours_simple: str) -> str:
    """`concours_simple` : le nom du concours sans accents ni majuscules (`cle_pays`)."""
    c = concours_simple
    if "intervision" in c:
        return "intervision"
    if "eurovision" not in c:
        return ""
    return "junior" if "junior" in c else "asia" if re.search("asia|asie", c) else "esc"


def tous(donnees: Path) -> dict[str, Path]:
    """« esc-1985 » → son fichier."""
    return {p.stem: p for p in sorted((Path(donnees) / "logos").glob("*")) if NOM.fullmatch(p.name)}


def trouver(donnees: Path, concours_simple: str, annee) -> Path | None:
    f = famille(concours_simple)
    return tous(donnees).get(f"{f}-{int(annee or 0)}") if f else None


def ranger(donnees: Path, cle: str, image: bytes, ext: str) -> None:
    """Pose l'image d'une édition (« esc-1985 ») ; celle d'avant est remplacée, quel que soit son format."""
    dossier = Path(donnees) / "logos"
    dossier.mkdir(parents=True, exist_ok=True)
    essai = dossier / f".{cle}.tmp"
    essai.write_bytes(image)
    for ancien in dossier.glob(f"{cle}.*"):
        ancien.unlink()
    essai.replace(dossier / f"{cle}.{ext}")


def importer(donnees: Path, contenu: bytes, format_image) -> dict:
    """Range les images reconnues ; une édition déjà là est remplacée. Rien du nom reçu n'est gardé (ni dossier, ni extension) : il est refait.
    ValueError : ce n'est pas un zip."""
    try:
        z = zipfile.ZipFile(io.BytesIO(contenu))
    except zipfile.BadZipFile as e:
        raise ValueError("zip") from e
    recus, ignores = set(), 0
    with z:
        for x in [i for i in z.infolist() if not i.is_dir()][:FICHIERS_MAX]:
            m = NOM.fullmatch(x.filename.replace("\\", "/").rsplit("/", 1)[-1])
            if not m or x.file_size > IMAGE_MAX:
                ignores += 1
                continue
            try:
                with z.open(x) as f:
                    image = f.read(IMAGE_MAX + 1)
            except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError, EOFError):        # abîmé, chiffré, compression inconnue
                ignores += 1
                continue
            vrai = format_image(image[:16]) if len(image) <= IMAGE_MAX else None
            if not vrai:
                ignores += 1
                continue
            cle = f"{m[1].lower()}-{m[2]}"
            ranger(donnees, cle, image, vrai[0])
            recus.add(cle)
    return {"recus": len(recus), "ignores": ignores}


def vider(donnees: Path) -> int:
    fichiers = list(tous(donnees).values())
    for p in fichiers:
        p.unlink(missing_ok=True)
    return len(fichiers)
