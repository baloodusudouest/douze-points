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
    "depart": ("lancement", "accueil"),              # tout le monde est là : le décompte avant le générique
    "ouverture": ("lancement", "accueil"),
    "mode_emploi": ("lancement", "accueil"),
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
PRECEDENTE = {"preparation": "programmation", "accueil": "preparation", "depart": "preparation", "ouverture": "accueil",
              "mode_emploi": "ouverture", "bascule": "mode_emploi", "emission": "mode_emploi",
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
            sortie[e] = oui("La télé passe tout de suite à l'émission, sans le générique ni le mode d'emploi.")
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
             depart_s: float, mode_s: float, pret: bool = False, bascule_s: float | None = None) -> str | None:
    """La phase où passer toute seule, ou None. Sans écran télé allumé, rien ne part seul : personne ne le verrait.
    `pret` : Home Assistant voit la recopie à la télé ; `bascule_s` : None quand personne ne peut ouvrir l'émission."""
    if phase == "preparation" and pret and ecran:
        return "accueil"
    if phase == "preparation_devoilement" and pret and ecran:
        return "devoilement"
    if phase == "accueil" and tous_la and ecran and not attendre:
        return "depart"
    if phase == "depart":
        if not tous_la:                              # un invité ajouté pendant le décompte : on l'attend
            return "accueil"
        if ecran and ecoule >= depart_s:
            return "ouverture"
    if phase == "ouverture" and ouverture_finie:
        return "mode_emploi"
    if phase == "mode_emploi" and ecoule >= mode_s:
        return "emission" if bascule_s is None else "bascule"
    if phase == "bascule" and (bascule_s is None or ecoule >= bascule_s):
        return "emission"
    return None
