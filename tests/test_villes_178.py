"""1.78 : les villes en photo. Chaque scène connue du serveur l'est de l'écran, avec ses photos ; une fiche ne cite que des photos qui existent."""
import json
import re
from pathlib import Path

from app import habillages

RACINE = Path(__file__).parent.parent / "frontend"
SPECTACLES = RACINE / "src/lib/spectacles"
FICHES = {f.stem: f.read_text(encoding="utf-8") for f in (SPECTACLES / "villes").glob("*.js") if f.stem != "objets"}
PHOTOS = json.loads((SPECTACLES / "villes/photos.json").read_text(encoding="utf-8"))
SEUILS = json.loads((SPECTACLES / "seuils.json").read_text(encoding="utf-8"))


def test_chaque_scene_est_connue_des_deux_cotes():
    index = (SPECTACLES / "index.js").read_text(encoding="utf-8")
    assert set(re.findall(r"^  '([a-z0-9-]+)': (?:\{|ville\(|monde\()", index, re.M)) == set(habillages.SCENES)
    fonds = (RACINE / "src/lib/mondes/photo.js").read_text(encoding="utf-8")
    for scene in habillages.SCENES:
        m = re.search(rf"'{scene}': {{ attente: \[([^\]]+)\], fort: '([^']+)'", fonds)
        assert m, scene
        for nom in (*re.findall(r"'([^']+)'", m[1]), m[2]):
            assert (RACINE / "public/spectacles" / scene / f"{nom}.webp").is_file(), (scene, nom)
    assert {d["decor"]["scene"] for d in habillages.FOURNIS.values() if d["decor"].get("scene")} == set(habillages.SCENES)


def test_une_fiche_ne_cite_que_ses_photos():
    assert set(FICHES) == set(PHOTOS) == set(SEUILS) and len(FICHES) == 23
    for ville, fiche in FICHES.items():
        noms = PHOTOS[ville]
        assert f"nom: '{ville}'" in fiche and len(noms) == 12
        assert all((RACINE / "public/spectacles" / ville / f"{n}.webp").is_file() for n in noms), ville
        numeros = {n[:2] for n in noms}
        assert set(re.findall(r"(?:photo|nuit|jour|grain|derriere): '(\d\d)'", fiche)) <= numeros, ville
        porte = next(n for n in noms if n.startswith("02"))
        u0, v0, u1, v1 = SEUILS[ville][porte]
        assert 0 <= u0 < u1 <= 1 and 0 <= v0 < v1 <= 1, ville
