"""1.53 (demande du propriétaire du 26/12/2026) : « Voir animé » joue tous les écrans de la télé, avec une soirée inventée.

Rien n'est lu ni écrit en base : dix invités, vingt-six pays et leurs notes sont fabriqués ici, puis passent par les mêmes calculs que
la vraie soirée (main.py, `visite_lire`). L'enchaînement des écrans est dans frontend/src/lib/visite.js."""
from __future__ import annotations

import random

SOIREE = -1                                    # jamais l'identifiant d'une vraie soirée
INVITES = (("Aglaé", True), ("Barnabé", False), ("Célestine", False), ("Désiré", True), ("Isidore", False), ("Léonie", False),
           ("Octave", True), ("Philémon", False), ("Suzanne", False), ("Zoé", False))                                    # inventés
PAYS = (("Suède", ""), ("Italie", "big5"), ("Ukraine", ""), ("Grèce", ""), ("Suisse", ""), ("Finlande", ""), ("Norvège", ""), ("Estonie", ""),
        ("Portugal", ""), ("Bosnie-Herzégovine", ""), ("Islande", ""), ("Malte", ""), ("Autriche", "hote"), ("Royaume-Uni", "big5"), ("Irlande", ""),
        ("Azerbaïdjan", ""), ("Allemagne", "big5"), ("Pays-Bas", ""), ("Belgique", ""), ("Chypre", ""), ("Espagne", "big5"), ("Lettonie", ""),
        ("Serbie", ""), ("Croatie", ""), ("Tchéquie", ""), ("France", "big5"))
# les temps du dévoilement, plus courts qu'une vraie soirée (ms) ; le compte à rebours garde ses six secondes
REPERES = {"jury": 9000, "public": 17000, "revelation": 89000, "remontee": 99000, "victoire": 110000, "podium": 114500, "fin": 134500}
PODIUM_MS = 12000


def notes() -> dict[int, dict[int, int]]:
    """Les notes de chacun (en quarts de point), toujours les mêmes : quelques favoris, et des goûts différents."""
    hasard = random.Random(12)
    force = {c: hasard.uniform(6, 17) for c in range(1, len(PAYS) + 1)}
    return {i: {c: round(max(0, min(20, f + hasard.gauss(0, 2.6))) * 4) for c, f in force.items()} for i in range(1, len(INVITES) + 1)}
