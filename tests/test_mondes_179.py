"""1.79 : les mondes tout en 3D. Chacun a son fichier, sa police et tout ce que la régie lui demande ; aucun ne reste « En cours »."""
import json
import re
from pathlib import Path

from app import habillages

RACINE = Path(__file__).parent.parent / "frontend"
MONDES = RACINE / "src/lib/spectacles/mondes"
FICHES = {f.stem: f.read_text(encoding="utf-8") for f in MONDES.glob("*-3d.js")}
ATTENDU = ("nom", "pal", "typo", "ciel", "geo", "mat", "N", "cadre", "vol", "eclat", "draps", "chiffre", "mises", "style", "place", "tas", "chemin", "base", "autour", "decor")


def test_un_fichier_par_monde():
    index = (RACINE / "src/lib/spectacles/index.js").read_text(encoding="utf-8")
    lignes = dict(re.findall(r"^  '([a-z0-9-]+)': monde\('([^']+)'", index, re.M))
    assert set(lignes) == set(FICHES) and len(FICHES) == 17
    paquets = json.loads((RACINE / "package.json").read_text(encoding="utf-8"))["dependencies"]
    for police in re.findall(r"monde\(.*@fontsource/([a-z0-9-]+)/", index):
        assert f"@fontsource/{police}" in paquets, police
    for nom, titre in lignes.items():
        assert nom in habillages.SCENES
        assert re.search(rf"f: '{re.escape(titre)}'", FICHES[nom]), (nom, titre)              # la police chargée est celle qu'on dessine


def test_un_monde_donne_tout_a_la_regie():
    for nom, fiche in FICHES.items():
        manque = [c for c in ATTENDU if not re.search(rf"[\s{{,]{c}(?::|\()", fiche)]
        assert not manque, (nom, manque)
        n = re.search(r"\bN: ([0-9][0-9e.]*)", fiche)
        assert n is None or float(n[1]) <= 5200, nom                                           # les tables d'aléas s'arrêtent là


def test_plus_rien_en_cours_en_3d():
    vides = [(lieu["id"], mode["nom"]) for lieu in habillages.LIEUX for mode in lieu.get("volume", []) if not mode["habillage"]]
    assert vides == []


def test_chaque_decor_dit_ou_mettre_les_photos_des_invites():
    """1.79.1 : sans `cotePhotos`, les photos de l'hymne se posent sur le visage de l'invité."""
    dossier = RACINE / "src/lib/spectacles"
    index = (dossier / "index.js").read_text(encoding="utf-8")
    seuls = re.findall(r"^  '[a-z0-9-]+': \{ module: \(\) => import\('\./([a-z0-9-]+)\.js'\)", index, re.M)
    assert len(seuls) >= 6
    for fichier in [*seuls, "ville", "mondes/regie"]:
        assert "  cotePhotos(" in (dossier / f"{fichier}.js").read_text(encoding="utf-8"), fichier
