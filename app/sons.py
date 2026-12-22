"""1.21 : tous les sons de l'hôte au même niveau (dossier douze-points-1.19.0-dossier.md, renuméroté 1.21.0).

Choix du propriétaire (05/12/2026) : normalisation **au dépôt avec ffmpeg**, **toujours** (pas d'exception par son), les sons
fabriqués par l'appli calés sur le même niveau (lib/sons.js, table CALAGE). Cible : −16 LUFS intégrés, crête vraie
−1,5 dBTP. Deux passes `loudnorm` (mesure, puis correction linéaire : la dynamique du son ne change pas — Ultron).
Un son très court (< 0,4 s, mesure peu fiable — Ultron) : gain de crête (crête à −3 dBFS).
1.34.2 (22/12/2026) : un son de moins de 3,5 s ne passe plus par le filtre `loudnorm` (il travaille par fenêtres de 3 s ;
sur le NAS, deux sons de 1 s et 2,3 s étaient refusés, les mêmes suivis de silence jusqu'à 4 s acceptés) : mesure, puis
simple gain et limiteur. Si `loudnorm` échoue sur un son plus long, le même gain simple prend le relais.
L'original est gardé à côté (<données>/sons/originaux/<nom>.<ext>) : une autre cible plus tard reste possible.

Sécurité (Ultron) : ffmpeg ne reçoit que des chemins écrits par l'appli, en liste d'arguments (jamais de shell),
`-nostdin`, délai de 30 s par passe, durée lue bornée (DUREE_MAX), un seul passage à la fois (verrou).
Sans ffmpeg (poste de développement) : le fichier est gardé tel quel, `nivele` faux.
"""
from __future__ import annotations

import json
import logging
import math
import re
import shutil
import subprocess
import threading
from pathlib import Path

CIBLE_I = -16.0
CIBLE_TP = -1.5
CIBLE_LRA = 11.0
COURT_S = 0.4
CRETE_COURT = -3.0
SANS_LOUDNORM_S = 3.5    # 1.34.2 : en dessous, gain simple (loudnorm travaille par fenêtres de 3 s)
LIMITE_MAX = 6.0         # dB que le limiteur peut raboter au plus sur les pointes d'un son court
DUREE_MAX = 360          # secondes lues au plus (5 Mo de mp3 ≈ 5 min ; la musique d'attente boucle)
DELAI = 30
SILENCE = -70.0          # en dessous : rien à mettre au niveau (silence)
VERROU = threading.Lock()
log = logging.getLogger("douze-points")


class SonIllisible(Exception):
    """Le fichier ne se lit pas, ou n'est que du silence : rien n'est remplacé."""


def disponible() -> bool:
    return bool(shutil.which("ffmpeg"))


def _ffmpeg(*args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", *args], capture_output=True, text=True,
                              timeout=DELAI, check=False)
    except subprocess.TimeoutExpired as e:
        raise SonIllisible("Le fichier met trop de temps à se lire.") from e


def duree(chemin: Path) -> float:
    r = _ffmpeg("-i", str(chemin), "-t", str(DUREE_MAX), "-f", "null", "-")
    temps = re.findall(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr)
    if r.returncode != 0 or not temps:
        raise SonIllisible("Ce fichier ne se lit pas comme un son.")
    h, m, s = temps[-1]
    return int(h) * 3600 + int(m) * 60 + float(s)


def mesurer(chemin: Path) -> dict:
    """Première passe : la mesure de loudnorm (JSON en fin de sortie d'erreur)."""
    r = _ffmpeg("-i", str(chemin), "-t", str(DUREE_MAX), "-vn",
                "-af", f"loudnorm=I={CIBLE_I}:TP={CIBLE_TP}:LRA={CIBLE_LRA}:print_format=json", "-f", "null", "-")
    trouve = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if r.returncode != 0 or not trouve:
        raise SonIllisible("Ce fichier ne se lit pas comme un son.")
    m = json.loads(trouve[-1])
    try:
        if float(m["input_i"]) < SILENCE:
            raise SonIllisible("Ce fichier n'est que du silence.")
    except ValueError as e:                     # « -inf »
        raise SonIllisible("Ce fichier n'est que du silence.") from e
    return m


def _crete(chemin: Path) -> float:
    r = _ffmpeg("-i", str(chemin), "-t", str(DUREE_MAX), "-af", "volumedetect", "-f", "null", "-")
    trouve = re.findall(r"max_volume:\s*(-?[\d.]+|-inf) dB", r.stderr)
    if r.returncode != 0 or not trouve or trouve[-1] == "-inf" or float(trouve[-1]) < SILENCE:
        raise SonIllisible("Ce fichier n'est que du silence.")
    return float(trouve[-1])


def _ecrire(entree: Path, sortie: Path, filtre: str) -> None:
    r = _ffmpeg("-y", "-i", str(entree), "-t", str(DUREE_MAX), "-vn", "-af", filtre, "-ar", "48000", "-ac", "2",
                "-c:a", "aac", "-b:a", "160k", "-f", "mp4", str(sortie))
    if r.returncode != 0 or not sortie.is_file() or sortie.stat().st_size == 0:
        sortie.unlink(missing_ok=True)
        # 1.34.2 : la fin du message de ffmpeg au journal du serveur (sans elle, une panne sur le NAS reste muette)
        log.warning("Mise au niveau refusée par ffmpeg (code %s) : %s", r.returncode, " | ".join(r.stderr.splitlines()[-4:])[-600:])
        raise SonIllisible("Le son n'a pas pu être mis au niveau.")


def _gain_simple(m: dict) -> str | None:
    """1.34.2 : le filtre d'un gain constant vers la cible, d'après la mesure ; les pointes sont limitées (6 dB au plus).
    None si la mesure n'est pas un nombre."""
    try:
        niveau, crete = float(m["input_i"]), float(m["input_tp"])
    except (KeyError, ValueError):
        return None
    if not (math.isfinite(niveau) and math.isfinite(crete)):
        return None
    gain = min(CIBLE_I - niveau, CIBLE_TP - crete + LIMITE_MAX)
    filtre = f"volume={gain:.2f}dB"
    if crete + gain > CIBLE_TP:
        filtre += f",alimiter=limit={10 ** (CIBLE_TP / 20):.4f}:attack=2:release=50:level=false"
    return filtre


def _niveler_crete(entree: Path, sortie: Path, d: float) -> dict:
    crete = _crete(entree)
    _ecrire(entree, sortie, f"volume={CRETE_COURT - crete:.2f}dB")
    return {"methode": "crete", "crete": crete, "duree": round(d, 2)}


def niveler(entree: Path, sortie: Path) -> dict:
    """Met `entree` au niveau dans `sortie` (m4a, AAC 160 kb/s, 48 kHz). Rend la mesure (avant). SonIllisible sinon."""
    with VERROU:
        d = duree(entree)
        if d < COURT_S:
            return _niveler_crete(entree, sortie, d)
        m = mesurer(entree)
        simple = _gain_simple(m)
        if d >= SANS_LOUDNORM_S:
            filtre = (f"loudnorm=I={CIBLE_I}:TP={CIBLE_TP}:LRA={CIBLE_LRA}:measured_I={m['input_i']}:"
                      f"measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
                      f"offset={m['target_offset']}:linear=true:print_format=summary")
            try:
                _ecrire(entree, sortie, filtre)
                return {"methode": "loudnorm", "entree_i": float(m["input_i"]), "duree": round(d, 2)}
            except SonIllisible:
                if not simple:
                    raise
        if not simple:
            return _niveler_crete(entree, sortie, d)
        _ecrire(entree, sortie, simple)
        return {"methode": "gain", "entree_i": float(m["input_i"]), "duree": round(d, 2)}


def mesure_i(chemin: Path) -> float:
    """Le niveau intégré (LUFS) d'un fichier : pour les tests et scripts/mesurer_sons.py."""
    return float(mesurer(chemin)["input_i"])


def niveler_anciens(dossier: Path, noms, types) -> list[str]:
    """Au démarrage : les sons de l'hôte déposés avant la 1.21 (pas d'original gardé) sont mis au niveau une fois,
    l'original rangé dans originaux/. Échec : le fichier reste tel quel (noté dans le journal du serveur)."""
    if not disponible() or not dossier.is_dir():
        return []
    originaux = dossier / "originaux"
    faits = []
    for nom in noms:
        fichier = next((dossier / f"{nom}.{ext}" for ext in types if (dossier / f"{nom}.{ext}").is_file()), None)
        if not fichier or any((originaux / f"{nom}.{ext}").is_file() for ext in types):
            continue
        originaux.mkdir(parents=True, exist_ok=True)
        garde = originaux / fichier.name
        shutil.copy2(fichier, garde)
        provisoire = dossier / f".niveau-{nom}.m4a"
        try:
            niveler(garde, provisoire)
        except SonIllisible as e:
            log.warning("Son « %s » laissé tel quel : %s", nom, e)
            garde.unlink(missing_ok=True)
            provisoire.unlink(missing_ok=True)
            continue
        fichier.unlink(missing_ok=True)
        provisoire.replace(dossier / f"{nom}.m4a")
        faits.append(nom)
    return faits
