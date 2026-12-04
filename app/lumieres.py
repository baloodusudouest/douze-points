"""1.15 : les lumières du salon suivent le dévoilement (dossier 1.15.0, verdict du conseil du 04/12/2026).

Pendant le dévoilement, l'appli envoie l'ÉTAT COMPLET de la scène (contrat 1) au webhook de Home Assistant réglé dans
Réglages (`ha_webhook`), si l'interrupteur « Lumières du salon » (`lumieres_salon`) est oui :

    {"type": "douze_points", "contrat": 1, "soiree": 12, "debut_ts": 1796400000.0, "version": 7,
     "phase": "attente" | "classement" | "suspense" | "vainqueur",
     "leader": {"code": "SE", "couleurs": [[0, 106, 167], [254, 204, 0]], "sens": "horizontal"} | absent,
     "suspense": {"debut_ts": 1796400123.4, "compte_ms": 6000}   (phase suspense seulement)}

Home Assistant applique la dernière scène reçue et ignore une version plus ancienne pour le même `debut_ts`. Jamais
de prénom, de note ni de commentaire : un code de pays et des couleurs. En suspense, le pays en tête est celui
d'AVANT le dernier vote (les traces de Home Assistant gardent la charge).

Fonctionnement (corrigé après Ultron et le conseil) :
- `scene(...)` calcule la scène d'après le dévoilement lu (fonction pure, testée seule) ;
- `Lumieres.signaler(...)` compare la scène à la dernière signalée pour la soirée (en mémoire, sous verrou : l'appli
  tourne avec un seul processus) ; si elle a changé, elle reçoit un numéro de version et part dans une file de
  longueur 1 (la dernière scène écrase celle qui attendait) ;
- un seul fil d'envoi, en arrière-plan, poste la scène (délai de 2 s) : une route ne s'arrête jamais sur le réseau,
  et Home Assistant éteint ou lent ne coûte rien au dévoilement. Le journal mémoire garde « envoyé / échec », jamais
  l'adresse.
"""
from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path
from typing import Callable

import httpx

CONTRAT = 1
DELAI_ENVOI = 2.0
# Repli d'un pays absent de la table : les couleurs de l'ambiance Eurovision du salon (rose, bleu, violet)
REPLI = {"c": [[255, 40, 160], [40, 80, 255], [150, 40, 220]], "s": "vertical"}
SENS = {"v": "vertical", "h": "horizontal"}

journal_log = logging.getLogger("douze_points.lumieres")
# Ultron (phase 4) : httpx écrit l'adresse complète au niveau INFO ; l'adresse du webhook ne doit jamais être journalisée
logging.getLogger("httpx").setLevel(logging.WARNING)


def _charger_drapeaux() -> dict[str, dict]:
    brut = json.loads((Path(__file__).parent / "drapeaux.json").read_text(encoding="utf-8"))
    return {k: v for k, v in brut.items() if not k.startswith("_")}


DRAPEAUX = _charger_drapeaux()


def drapeau(code: str) -> dict:
    """Les couleurs (1 à 3, RVB) et le sens du drapeau d'un pays ; le repli pour un code inconnu ou vide."""
    d = DRAPEAUX.get((code or "").upper())
    if not d:
        return {"couleurs": [list(c) for c in REPLI["c"]], "sens": REPLI["s"]}
    return {"couleurs": [list(c) for c in d["c"]], "sens": SENS[d["s"]]}


# ---------------------------------------------------------------- la scène, d'après le dévoilement lu

def _lots(d: dict) -> tuple[dict, dict]:
    """Points du jury et du public reçus par chaque chanson (mêmes règles que Devoilement.svelte)."""
    jures = set(d["marche"]["jures"])
    jury: dict[int, int] = {c["id"]: 0 for c in d["chansons"]}
    public: dict[int, int] = {c["id"]: 0 for c in d["chansons"]}
    for inv in d["invites"]:
        cible = jury if inv["id"] in jures else public
        for p in inv["points"]:
            if p["chanson"] in cible:
                cible[p["chanson"]] += p["points"]
    return jury, public


def totaux_au_pas(d: dict, pas: int) -> dict[int, int]:
    """Les totaux affichés par la télé à un pas donné : pas 1 = tout le jury (s'il y en a un), puis un pays du public
    par pas. Pas 0 : rien n'a été donné."""
    jury, public = _lots(d)
    totaux = {c["id"]: 0 for c in d["chansons"]}
    reste = pas
    if d["marche"]["jures"]:
        if reste <= 0:
            return totaux
        for c, v in jury.items():
            totaux[c] += v
        reste -= 1
    for c in d["marche"]["public"][:max(0, reste)]:
        totaux[c] += public[c]
    return totaux


def leader_au_pas(d: dict, pas: int) -> dict | None:
    """Le pays en tête de la télé à ce pas : le plus de points, à égalité le premier passé (même tri que la télé).
    Au podium : le premier du classement du serveur (égalités départagées). Notre pays (hors points) n'est jamais en
    tête ; pas de leader tant que personne n'a de point."""
    chansons = {c["id"]: c for c in d["chansons"]}
    if pas >= d["marche"]["fin"]:
        if not d.get("classement"):
            return None
        return chansons.get(d["classement"][0]["chanson"])
    totaux = totaux_au_pas(d, pas)
    en_lice = [c for c in d["chansons"] if not c.get("hors_points")]
    if not en_lice:
        return None
    meilleur = sorted(en_lice, key=lambda c: (-totaux[c["id"]], c["ordre"]))[0]
    return meilleur if totaux[meilleur["id"]] > 0 else None


def scene(d: dict, code_de: Callable[[dict], str], compte_ms: int, maintenant: float) -> dict | None:
    """La scène (sans numéro de version ni debut_ts) d'un dévoilement lu par `_devoilement` ; None hors dévoilement.
    Phase « suspense » dès que le dernier pas du public est atteint et pas encore révélé (au rattrapage aussi)."""
    if d.get("etat") != "devoilement":
        return None
    m, pas = d["marche"], int(d["pas"] or 0)
    dernier = (1 if m["jures"] else 0) + len(m["public"])
    if pas <= 0:
        phase, leader = "attente", None
    elif pas >= m["fin"]:
        phase, leader = "vainqueur", leader_au_pas(d, pas)
    elif m["public"] and pas == dernier:
        phase, leader = "suspense", leader_au_pas(d, pas - 1)      # le pays en tête AVANT le dernier vote
    else:
        phase, leader = "classement", leader_au_pas(d, pas)
    sc: dict = {"phase": phase}
    if leader is not None:
        code = code_de(leader)
        sc["leader"] = {"code": code, **drapeau(code)}
    if phase == "suspense":
        ecoule = (d.get("auto") or {}).get("ecoule_ms") or 0
        sc["suspense"] = {"debut_ts": round(maintenant - ecoule / 1000, 1), "compte_ms": int(compte_ms)}
    return sc


def _signature(sc: dict) -> str:
    """Ce qui distingue deux scènes : tout sauf le début du suspense (Ultron, phase 4). Il est recalculé à chaque
    lecture d'après l'heure et dérive quand la régie ne regarde plus (horloge figée) : il ne doit jamais faire partir
    une nouvelle version. Le debut_ts envoyé reste celui de la première scène de suspense."""
    s = dict(sc)
    if "suspense" in s:
        s["suspense"] = {"compte_ms": s["suspense"]["compte_ms"]}
    return json.dumps(s, sort_keys=True)


# ---------------------------------------------------------------- l'envoi

def poster_httpx(url: str, charge: dict) -> int:
    r = httpx.post(url, json=charge, timeout=DELAI_ENVOI)
    return r.status_code


class Lumieres:
    """Signale les scènes et les envoie par un seul fil, file de longueur 1. `poster` est remplacé dans les tests."""

    def __init__(self, poster: Callable[[str, dict], int] = poster_httpx, horloge: Callable[[], float] = time.time):
        self.poster = poster
        self.horloge = horloge
        self._verrou = threading.Lock()
        self._reveil = threading.Condition(self._verrou)
        self._derniere: dict[int, str] = {}          # soirée → signature de la dernière scène signalée
        self._debut: dict[int, float] = {}           # soirée → debut_ts du dévoilement (en mémoire)
        self._version: dict[int, int] = {}
        self._attente: tuple[str, dict] | None = None
        self._fil: threading.Thread | None = None
        self._en_cours = False
        self.envois: list[dict] = []                 # les 50 derniers : {soiree, version, phase, ok} (jamais l'adresse)

    def signaler(self, soiree_id: int, sc: dict | None, url: str) -> dict | None:
        """Retient la scène si elle a changé et la met en file. Rend la charge mise en file, sinon None."""
        if sc is None or not url:
            return None
        sig = _signature(sc)
        with self._verrou:
            if self._derniere.get(soiree_id) == sig:
                return None
            self._derniere[soiree_id] = sig
            debut = self._debut.setdefault(soiree_id, round(self.horloge(), 1))
            self._version[soiree_id] = self._version.get(soiree_id, 0) + 1
            charge = {"type": "douze_points", "contrat": CONTRAT, "soiree": soiree_id, "debut_ts": debut,
                      "version": self._version[soiree_id], **sc}
            self._attente = (url, charge)
            self._demarrer()
            self._reveil.notify()
            return charge

    def oublier(self, soiree_id: int) -> None:
        """Fin du dévoilement : la prochaine fois, un nouveau debut_ts (Home Assistant repart de zéro)."""
        with self._verrou:
            self._derniere.pop(soiree_id, None)
            self._debut.pop(soiree_id, None)
            self._version.pop(soiree_id, None)

    def _demarrer(self) -> None:
        if self._fil is None or not self._fil.is_alive():
            self._fil = threading.Thread(target=self._boucle, name="lumieres", daemon=True)
            self._fil.start()

    def _boucle(self) -> None:
        while True:
            with self._verrou:
                # Ultron (phase 4) : une scène posée juste quand l'attente expire n'est jamais perdue
                if not self._reveil.wait_for(lambda: self._attente is not None, timeout=60):
                    self._fil = None                 # rien depuis une minute : le fil s'arrête, il sera relancé
                    return
                url, charge = self._attente
                self._attente = None
                self._en_cours = True
            try:
                code = self.poster(url, charge)
                ok = 200 <= int(code) < 300
            except Exception as e:                   # réseau, délai dépassé : le dévoilement continue sans lumières
                journal_log.warning("Lumières du salon : envoi impossible (%s)", type(e).__name__)
                ok = False
            with self._verrou:
                self.envois.append({"soiree": charge["soiree"], "version": charge["version"],
                                    "phase": charge["phase"], "ok": ok})
                del self.envois[:-50]
                self._en_cours = False

    def attendre(self, delai: float = 5.0) -> None:
        """Tests : attend que la file soit vide et qu'aucun envoi ne soit en cours."""
        fin = time.time() + delai
        while time.time() < fin:
            with self._verrou:
                if self._attente is None and not self._en_cours:
                    return
            time.sleep(0.01)
