"""1.51 (demande du propriétaire du 26/12/2026) : l'habillage des écrans de la télé, choisi pour chaque soirée.

Un habillage est une donnée (couleurs, décor, motif, police, carte, sachet), jamais du code : un fichier JSON de app/habillages/.
Vide : « Cœurs », l'allure de la 1.50 (frontend/src/lib/habillage.js, DEPART). Au début du dévoilement, il est copié dans la soirée :
une soirée jouée ne change plus d'allure. Un habillage illisible ou disparu : « Cœurs », la soirée continue."""
import json
from pathlib import Path

DOSSIER = Path(__file__).parent / "habillages"
COEURS = {"id": "", "nom": "Cœurs", "description": "La trame de cœurs de l'appli."}


def _charger() -> dict[str, dict]:
    sortie = {}
    for f in sorted(DOSSIER.glob("*.json"), reverse=True):
        sortie[f.stem] = json.loads(f.read_text(encoding="utf-8"))
    return sortie


FOURNIS = _charger()


def liste() -> list[dict]:
    """Ce qui se choisit : « Cœurs » d'abord, puis les éditions, de la plus récente à la plus ancienne."""
    return [COEURS, *({"id": k, "nom": d["nom"], "description": d["description"]} for k, d in FOURNIS.items())]


def connu(identifiant: str) -> bool:
    return identifiant == "" or identifiant in FOURNIS


def resolu(s) -> dict | None:
    """L'habillage d'une soirée, prêt pour l'écran : { id, donnees }, ou None (« Cœurs »)."""
    identifiant = s["habillage"] or ""
    if not identifiant:
        return None
    donnees = None
    if s["habillage_fige"]:
        try:
            donnees = json.loads(s["habillage_fige"])
        except ValueError:
            donnees = None
    donnees = donnees or FOURNIS.get(identifiant)
    return {"id": identifiant, "donnees": donnees} if donnees else None


def fige(s) -> str | None:
    """La copie gardée dans la soirée au début du dévoilement."""
    r = resolu(s)
    return json.dumps(r["donnees"], ensure_ascii=False) if r else None
