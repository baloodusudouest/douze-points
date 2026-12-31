"""1.46 : le déroulé de la soirée, tenu par le serveur (refonte « la soirée en cinq étapes », décision du 24/12/2026).

Une soirée avance de phase en phase ; la frise du téléphone, du PC et l'écran télé ne font que montrer la phase. Elle est
gardée en base (table `deroule`) : un redémarrage du serveur ou un écran rechargé retrouve la soirée où elle en était,
sans rien rejouer. Ce module ne lit ni n'écrit rien : il dit seulement quelle phase suit (testé seul)."""
from __future__ import annotations

ETAPES = ("programmation", "lancement", "emission", "devoilement", "conclusion")
# phase → (étape de la frise, écran de la télé ; None : l'écran n'est pas touché)
PHASES = {
    "programmation": ("programmation", None),
    "preparation": ("lancement", "preparation"),
    "accueil": ("lancement", "accueil"),
    "mode_emploi": ("lancement", "accueil"),         # 1.58 : tout le monde est là : « Comment ça marche », pendant que le film se finit
    "depart": ("lancement", "accueil"),              # le décompte avant le générique
    "ouverture": ("lancement", "accueil"),
    "bascule": ("lancement", "emission"),            # partie 2 : « On passe à la télé dans 10 s »
    "emission": ("emission", "emission"),
    "preparation_devoilement": ("devoilement", "preparation"),
    "devoilement": ("devoilement", "devoilement"),
    "jumeaux": ("devoilement", None),                # l'écran du dévoilement montre lui-même les jumeaux
    "conclusion": ("conclusion", "veille"),
}
AVANT_DEVOILEMENT = ("preparation", "accueil", "depart", "ouverture", "mode_emploi", "bascule", "emission",
                    "preparation_devoilement")

# 1.47 : « Étape précédente » (Dépannage). Un dévoilement annulé rend la soirée ouverte : les points figés sont effacés.
# 1.58 : le mode d'emploi vient avant le générique (demande du propriétaire du 28/12/2026)
PRECEDENTE = {"preparation": "programmation", "accueil": "preparation", "mode_emploi": "accueil", "depart": "mode_emploi", "ouverture": "depart",
              "bascule": "ouverture", "emission": "ouverture",
              "preparation_devoilement": "emission", "devoilement": "emission", "jumeaux": "preparation_devoilement",
              "conclusion": "jumeaux"}

# 1.49 : une étape déjà passée, touchée dans la frise : la phase où la soirée reprend
RETOUR = {"programmation": "programmation", "lancement": "preparation", "emission": "emission", "devoilement": "jumeaux"}


def allers(phase: str, etat: str, fermee: bool, prete: bool, notee: bool, manquants: list[str]) -> dict[str, dict]:
    """Pour chaque autre étape de la frise : peut-on y aller, et ce que le propriétaire lit avant de confirmer (ou pourquoi non)."""
    ici = ETAPES.index(PHASES[phase][0])
    fige = "Le dévoilement s'arrête, ses points seront recalculés. " if etat in ("devoilement", "devoilee") else ""
    reste = "Les notes, les classements et les arrivées restent."
    oui, non = (lambda t: {"possible": True, "dit": t}), (lambda t: {"possible": False, "dit": t})
    sortie = {}
    for k, e in enumerate(ETAPES):
        if k == ici:
            continue
        if fermee:
            sortie[e] = non("Cette soirée est clôturée : elle ne change plus d'étape.")
        elif e == "programmation":
            sortie[e] = oui(f"{fige}La soirée repasse en préparation et la télé se met en veille. {reste}")
        elif e == "lancement" and k < ici:
            sortie[e] = oui(f"{fige}La télé revient au début du lancement : l'accueil, puis le générique. {reste}")
        elif e == "emission" and k < ici:
            sortie[e] = oui(f"{fige}La télé repasse à l'émission. {reste}")
        elif e == "devoilement" and k < ici:
            sortie[e] = oui("La télé remontre les jumeaux de vote.")
        elif phase == "programmation" and not prete:
            sortie[e] = non("Il faut d'abord au moins une chanson et un invité.")
        elif e == "lancement":
            sortie[e] = oui("La soirée démarre : le PC, la télé et les lumières se préparent.")
        elif e == "emission":
            sortie[e] = oui("La télé passe tout de suite à l'émission, sans le mode d'emploi ni le générique.")
        elif e == "devoilement":
            qui = " et ".join([", ".join(manquants[:-1])] * (len(manquants) > 1) + manquants[-1:])
            sortie[e] = (non("La soirée n'est pas lancée : personne n'a pu noter.") if etat == "brouillon" else
                         non("Personne n'a noté : rien à dévoiler.") if not notee else
                         oui("La télé quitte l'émission et prépare le dévoilement."
                             + (f" Il manque le classement de {qui} : ce qui est déjà noté comptera." if manquants else "")))
        else:
            sortie[e] = (oui("Fin de soirée : la télé se met en veille, le salon revient comme avant.") if etat == "devoilee" else
                         non("Le dévoilement n'est pas encore passé."))
    return sortie


def depart(etat: str, ouverture_jouee: bool, cloturee: bool) -> str:
    """La phase d'une soirée qui n'a pas encore de ligne (ouverte par un ancien bouton, ou avant la 1.46)."""
    if etat == "ouverte":
        return "emission" if ouverture_jouee else "accueil"
    return recaler("jumeaux", etat, cloturee)


def recaler(phase: str, etat: str, cloturee: bool) -> str:
    """L'état de la soirée a toujours raison (dévoilée par un bouton de dépannage, clôturée, archivée…)."""
    if etat == "brouillon":
        return "programmation"
    if etat == "devoilement":
        return "devoilement"
    if etat == "archivee" or cloturee:
        return "conclusion"
    if etat == "devoilee":
        return "conclusion" if phase == "conclusion" else "jumeaux"
    return phase if phase in AVANT_DEVOILEMENT else "accueil"


def suivante(phase: str, ecoule: float, *, tous_la: bool, attendre: bool, ecran: bool, ouverture_finie: bool,
             depart_s: float, mode_s: float, pret: bool = False, bascule_s: float | None = None, sans: bool = False,
             sachets: bool = False, film: bool = False, plus_s: float = 0.0,
             film_reste: float | None = None, marge_s: float = 5.0, retard_s: float = 30.0,
             chanson_s: float | None = None, chanson_finie: bool = False) -> str | None:
    """La phase où passer toute seule, ou None. Sans écran télé allumé, rien ne part seul : personne ne le verrait.
    `pret` : Home Assistant voit la recopie à la télé ; `bascule_s` : None quand personne ne peut ouvrir l'émission ;
    `sans` : commencée sans attendre les absents ; `sachets` : une carte d'arrivée est encore à l'écran ; `film` : le film de
    l'ouverture se prépare (on l'attend `plus_s` de plus, jamais davantage).
    1.69.2 (demande du propriétaire du 30/12/2026) : `film_reste` : ce qu'il lui faut encore, en secondes, si on sait l'estimer. « Tout le monde
    est là » part avant la fin, dès que son décompte la couvre avec `marge_s` d'avance ; mal estimé, le décompte attend `retard_s` au plus.
    1.71 (demande du propriétaire du 30/12/2026) : `chanson_s` : la durée du mode d'emploi en chanson, None sans elle. Elle remplace le mode
    d'emploi et « Tout le monde est là » : finie (la télé le dit), le générique part, ou attend son film `plus_s` au plus."""
    if phase == "preparation" and pret and ecran:
        return "accueil"
    # 1.72 (demande du propriétaire du 31/12/2026) : « preparation_devoilement » ne finit jamais toute seule. À la soirée du 30/12, Home
    # Assistant voyait l'Apple TV en AirPlay avant que l'image soit à la télé : c'est l'hôte qui lance, quand le salon tape des mains.
    if phase == "accueil" and tous_la and ecran and not attendre and not sachets:
        return "mode_emploi"
    if phase in ("mode_emploi", "depart") and not tous_la and not sans:      # un invité ajouté entre-temps : on l'attend
        return "accueil"
    if phase == "mode_emploi" and chanson_s is not None:
        limite = chanson_s + plus_s
        return "ouverture" if ecran and ((chanson_finie and not film) or ecoule >= limite) else None
    if phase == "mode_emploi" and ecran and ecoule >= mode_s + (
            plus_s if film and not (film_reste is not None and film_reste <= depart_s - marge_s) else 0.0):
        return "depart"
    if phase == "depart" and ecran and not attendre and ecoule >= depart_s + (retard_s if film else 0.0):
        return "ouverture"
    if phase == "ouverture" and ouverture_finie:
        return "emission" if bascule_s is None else "bascule"
    if phase == "bascule" and (bascule_s is None or ecoule >= bascule_s):
        return "emission"
    return None
