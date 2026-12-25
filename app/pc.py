"""1.47 : le programme du PC (partie 3 de « la soirée en cinq étapes »).

Le PC interroge l'appli chaque seconde (POST /ha/pc, jeton propre) ; l'appli lui rend au plus un ordre parmi trois
(`recopier` : ouvrir l'écran de la télé et lancer AirParrot 3 ; `ecran` : l'écran seul ; `couper`), avec un numéro et une date
de péremption : un PC réveillé trop tard ne recopie jamais son écran en pleine émission. Le programme n'ouvre aucun port et
n'exécute rien d'autre. Seule l'empreinte du jeton est gardée."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from pathlib import Path

VERSION = "1"              # du programme, pas de l'appli : à augmenter seulement quand pc_programme.cmd change
MODELE = Path(__file__).with_name("pc_programme.cmd")
ORDRES = ("recopier", "ecran", "couper")
PEREMPTION_S = 45.0        # un ordre pas encore pris au bout de ce temps ne part plus
VU_S = 12.0                # un geste dure plusieurs secondes sans nouvelle : au-delà, le PC est dit absent
GESTE_S = 75.0             # … sauf pendant un geste (navigateur, puis AirParrot)
BILLET_S = 90.0
REVEIL_S = 240.0           # 1.48 : un PC réveillé démarre et ouvre la session en moins de quatre minutes, sinon on le dit


def empreinte(jeton: str) -> str:
    return hashlib.sha256(jeton.encode()).hexdigest()


def programme(adresse: str, jeton: str) -> bytes:
    """Le fichier à double-cliquer, fins de ligne Windows. L'adresse vient de l'Anneau : jamais de guillemet dedans."""
    if any(c in adresse for c in "'\"`$\r\n") or not adresse.startswith(("http://", "https://")):
        raise ValueError("adresse")
    texte = (MODELE.read_text(encoding="utf-8").replace("@@ADRESSE@@", adresse.rstrip("/")).replace("@@JETON@@", jeton)
             .replace("@@VERSION@@", VERSION))
    return texte.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")


class Poste:
    """L'état du PC, en mémoire : ce qu'il a dit, l'ordre en attente, les billets de l'écran."""

    def __init__(self, horloge):
        self.horloge = horloge
        self.vu = float("-inf")
        self.dit: dict = {}
        self.ordre: dict | None = None
        self.billets: dict[str, float] = {}
        self.reveil_le = float("-inf")     # 1.48 : l'heure du dernier réveil demandé

    def present(self) -> bool:
        delai = GESTE_S if self.dit.get("etat") == "en_cours" else VU_S
        return self.horloge() - self.vu < delai

    def ordonner(self, quoi: str) -> None:
        assert quoi in ORDRES
        t = self.horloge()
        numero = max(int(t * 1000), (self.ordre or {}).get("numero", 0) + 1)
        self.ordre = {"numero": numero, "quoi": quoi, "expire": t + PEREMPTION_S, "pris": False}

    def annuler(self) -> None:
        self.ordre = None
        self.reveil_le = float("-inf")

    def se_reveille(self) -> bool:
        return not self.present() and self.horloge() - self.reveil_le < REVEIL_S

    def a_refaire(self) -> bool:
        """1.48 : le PC vient de répondre après un réveil, session ouverte, et l'ordre a eu le temps de périmer."""
        o, t = self.ordre, self.horloge()
        return bool(o and not o["pris"] and t >= o["expire"] and t - self.reveil_le < REVEIL_S and not self.dit.get("verrouille"))

    def tour(self, dit: dict, veille: bool) -> dict:
        """Le PC parle, l'appli répond."""
        t = self.horloge()
        self.vu = t
        self.dit = {"version": str(dit.get("version") or "")[:20], "verrouille": dit.get("verrouille") is True,
                    "numero": dit.get("numero") if isinstance(dit.get("numero"), int) else 0,
                    "etat": dit.get("etat") if dit.get("etat") in ("en_cours", "fait", "echec") else "",
                    "detail": str(dit.get("detail") or "")[:200]}
        o, rendu = self.ordre, {"numero": 0, "veille": veille}
        if o and self.dit["numero"] == o["numero"]:
            o["pris"] = True
        if o and not o["pris"] and t < o["expire"]:
            rendu.update(numero=o["numero"], ordre=o["quoi"])
            if o["quoi"] != "couper":
                rendu["billet"] = self.billet()
        return rendu

    def billet(self) -> str:
        """Usage unique : ouvre l'écran de la télé sans mot de passe, avec une session qui ne sert qu'à lui."""
        t = self.horloge()
        self.billets = {b: e for b, e in self.billets.items() if e > t}
        b = secrets.token_urlsafe(24)
        self.billets[b] = t + BILLET_S
        return b

    def depenser(self, billet: str) -> bool:
        t, bon = self.horloge(), None
        for b, e in self.billets.items():
            if hmac.compare_digest(b.encode(), billet.encode()) and e > t:
                bon = b
        if bon:
            del self.billets[bon]
        return bon is not None

    def public(self, installe: bool) -> dict:
        o, d = self.ordre, self.dit
        etat = ""
        if o:
            etat = d.get("etat", "") if d.get("numero") == o["numero"] else "perime" if self.horloge() >= o["expire"] else "attente"
        return {"installe": installe, "present": installe and self.present(), "reveil": installe and self.se_reveille(), "verrouille": bool(d.get("verrouille")),
                "ancien": bool(d.get("version")) and d["version"] != VERSION, "ordre": o["quoi"] if o else "", "etat": etat,
                "detail": d.get("detail", "") if etat == "echec" else ""}
