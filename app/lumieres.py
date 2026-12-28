"""Les lumières du salon suivent le dévoilement (1.15 ; refait en 1.43 : contrat 2).

1.43 (choix du propriétaire du 23/12/2026) : deux pilotes. Le fond animé de l'écran (frontend/src/lib/Fond.svelte) donne le
rythme aux lampes de l'espace de synchro Hue ; Home Assistant, prévenu ici, s'occupe des autres et de la mise en place.

L'appli envoie l'ÉTAT COMPLET de la scène au webhook de Home Assistant réglé dans Connexion (`ha_webhook`), si
l'interrupteur « Lumières du salon » (`lumieres_salon`) est oui :

    {"type": "douze_points", "contrat": 2, "soiree": 12, "debut_ts": 1796400000.0, "version": 7,
     "phase": "preparation" | "attente" | "classement" | "suspense" | "vainqueur" | "fin",
     "retour": "http://<adresse>/ha/lumieres-pretes/<jeton>"   (preparation seulement, si l'adresse est connue)
     "jury": true                                              (classement, pendant les points du jury)
     "pays": {"code": "SE", "couleurs": [[0, 106, 167], [254, 204, 0]], "sens": "horizontal"}
                                     (classement : le pays qui reçoit les points du public ; vainqueur : le gagnant)
     "suspense": {"debut_ts": 1796400123.4, "compte_ms": 6000},
     "pilote": "ha"}                 (1.59.1 : décor en photo et en 3D ; toutes les lampes à Home Assistant, sans la synchro)

- `preparation` : Home Assistant garde l'état du salon, règle l'espace Hue et la synchro, puis appelle `retour` (une seule
  fois) : le dévoilement part. Sans réponse, il part quand même (main.ATTENTE_LUMIERES).
- `fin` : retour à l'état gardé. Aucun nom de pays gagnant avant la victoire à l'écran.
- Jamais de prénom, de note ni de commentaire : un code de pays et des couleurs.

Fonctionnement : `scene(...)` est une fonction pure ; `Lumieres` compare la scène à la dernière signalée pour la soirée (en
mémoire, sous verrou), lui donne un numéro de version et la met dans une file de longueur 1 ; un seul fil d'envoi, en
arrière-plan (délai de 2 s) : une route ne s'arrête jamais sur le réseau. Le journal mémoire garde « envoyé / échec »,
jamais l'adresse.
"""
from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path
from typing import Callable

import httpx

CONTRAT = 1                 # messages « soirée démarrée » et « essai »
CONTRAT_SCENE = 2           # 1.43 : les scènes du dévoilement
CONTRAT_SALON = 3           # 2.0 : les étapes de la soirée (lancement, emission, preparation, fin)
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

def scene(d: dict, code_de: Callable[[dict], str], compte_ms: int, maintenant: float) -> dict | None:
    """La scène (sans numéro de version ni debut_ts) d'un dévoilement lu par `_devoilement` ; None hors dévoilement et
    pendant la préparation des lampes. Le gagnant n'est nommé qu'une fois la remontée finie à l'écran."""
    auto = d.get("auto") or {}
    if d.get("etat") != "devoilement" or auto.get("preparation_ms"):
        return None
    m, pas = d["marche"], int(d["pas"] or 0)
    premier = 1 if m["jures"] else 0
    dernier = premier + len(m["public"])
    chansons = {c["id"]: c for c in d["chansons"]}

    def pays(chanson: int) -> dict:
        code = code_de(chansons[chanson])
        return {"code": code, **drapeau(code)}

    ecoule = auto.get("ecoule_ms") or 0
    if pas <= 0:
        return {"phase": "attente"}
    revele = pas >= m["fin"]
    if not revele and m["public"] and pas == dernier:
        r = d.get("revelation") or {}
        revele = bool(r) and ecoule >= r["compte_ms"] + r["entree_ms"] + r["remontee_ms"]
        if not revele:
            return {"phase": "suspense",
                    "suspense": {"debut_ts": round(maintenant - ecoule / 1000, 1), "compte_ms": int(compte_ms)}}
    if revele:
        sc: dict = {"phase": "vainqueur"}
        if d.get("classement"):
            sc["pays"] = pays(d["classement"][0]["chanson"])
        return sc
    if pas <= premier:
        return {"phase": "classement", "jury": True}
    return {"phase": "classement", "pays": pays(m["public"][pas - premier - 1])}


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
            charge = {"type": "douze_points", "contrat": CONTRAT_SCENE, "soiree": soiree_id, "debut_ts": debut,
                      "version": self._version[soiree_id], **sc}
            self._attente = (url, charge)
            self._demarrer()
            self._reveil.notify()
            return charge

    def preparer(self, soiree_id: int, retour: str, url: str, pilote: str = "") -> dict | None:
        """1.43 : un dévoilement va commencer : Home Assistant met les lampes en place, puis appelle `retour`."""
        self.oublier(soiree_id)
        return self.signaler(soiree_id, {"phase": "preparation", **({"retour": retour} if retour else {}), **({"pilote": pilote} if pilote else {})}, url)

    def finir(self, soiree_id: int, url: str) -> dict | None:
        """1.43 : le dévoilement est fini (ou l'essai fermé) : le salon revient à son état d'avant. Une seule fois, et
        seulement si des scènes sont parties."""
        with self._verrou:
            connue = soiree_id in self._derniere
        charge = self.signaler(soiree_id, {"phase": "fin"}, url) if connue else None
        self.oublier(soiree_id)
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
