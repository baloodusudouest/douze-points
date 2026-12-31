"""1.72.1 (retour du propriétaire du 31/12/2026) : les bruitages du dévoilement dans la vidéo de l'album.

À la télé, la cloche des points et le feutre de « Stop voting » sont fabriqués en direct (frontend/src/lib/sons.js), par-dessus la
musique : aucun fichier ne les porte. Ici, les mêmes sons, rendus d'avance au même niveau (`bruits/*.ogg`,
scripts/fabriquer_bruitages.py), posés aux mêmes instants : ceux des pas du dévoilement sur la musique."""
from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np

from . import montage

DOSSIER = Path(__file__).parent / "bruits"
TAUX = 48000
POSE_S = 1.35                 # TOTAL_POSE (Devoilement.svelte) : le total s'affiche, la cloche tinte
CLOCHES = 7


def nom_cloche(points: int) -> str:
    """La même hauteur que `cloche` dans sons.js."""
    if points <= 0:
        return "cloche-vide"
    degre = max(0, min(9, math.floor(math.log2(1 + points) * 2 + 0.5)))
    return f"cloche-{min(CLOCHES - 1, math.floor(degre * 0.75))}"


def moments(d: dict) -> list[tuple[float, str]]:
    """[(seconde sur la musique, son)] pour un dévoilement (_devoilement) : le feutre au départ, puis une cloche par pays du public ; le
    dernier vote n'en a pas (la musique fait la révélation), comme à la télé."""
    m, debuts, jures = d["marche"], d["bords"]["debuts"], set(d["marche"]["jures"])
    premier, sortie = (2 if jures else 1), [(0.0, "feutre")]
    for k, chanson in enumerate(m["public"][:-1]):
        lot = [p["points"] for i in d["invites"] if i["id"] not in jures for p in i["points"] if p["chanson"] == chanson]
        t = debuts[premier + k] + POSE_S
        sortie.append((t, nom_cloche(sum(lot))))
        if 12 in lot:
            sortie.append((t, "cloche-douze"))
    return sortie


def _lire(nom: str) -> np.ndarray:
    brut = montage._lancer(["ffmpeg", "-nostdin", "-v", "error", "-i", str(DOSSIER / f"{nom}.ogg"), "-f", "s16le", "-ac", "1", "-ar", str(TAUX), "-"], 60)
    return np.frombuffer(brut, np.int16)


def piste(quand: list[tuple[float, str]], duree: float, sortie: Path) -> None:
    """Un fichier wav (mono) de `duree` secondes avec tous les sons à leur place."""
    son, lus = np.zeros(int(duree * TAUX), np.int16), {}
    for t, nom in quand:
        if nom not in lus:
            lus[nom] = _lire(nom)
        a = int(round(t * TAUX))
        b = min(len(son), a + len(lus[nom]))
        if 0 <= a < b:
            son[a:b] = np.clip(son[a:b].astype(np.int32) + lus[nom][:b - a], -32768, 32767)
    with wave.open(str(sortie), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAUX)
        w.writeframes(son.tobytes())
