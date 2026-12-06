# Douze points 1.20.0 — écran télé sur le PC, télécommande sur le téléphone

Demande de Julien du 05/12/2026 au soir : diffuser la soirée depuis le PC (recopié sur la télé) et piloter depuis le
téléphone. Choix en boîtes à choix, revue d'Ultron, arbitrages de Julien le 06/12/2026 ; dossier complet :
`claude/douze-points-1.20.0-dossier.md` du projet. La normalisation des sons passe en 1.21.0, le calage du suspense des
lumières en 1.22.

## Ce que Julien a choisi

- L'image part du **PC**, recopiée sur la **télé Samsung par Miracast** (Windows + K) ; Apple TV (AirParrot) et
  navigateur de la Xbox restent possibles : la page ne dépend pas de l'appareil.
- **Télécommande dans l'appli** (pas de prise en main du PC), ouverte par un bouton de l'écran Soirée.
- Elle pilote l'**ouverture et l'accueil**, le **dévoilement** et **l'écran affiché** (soirée et écran) ; pas le son.
- Un **clic « Allumer l'écran télé »** sur le PC à chaque chargement : il débloque le son, passe en plein écran et
  garde l'écran allumé.
- La télécommande montre un **aperçu miniature** de l'écran télé.
- **L'ancien mode reste** (le téléphone de l'hôte recopié en AirPlay) ; quand un écran télé est allumé, **la télé prend
  le relais** : « Démarrer la soirée », « Écran d'accueil », « Dévoiler » et « Reprendre le dévoilement » l'envoient à
  la télé et ouvrent la télécommande (jamais de son en double).
- **Le dernier écran télé allumé gagne** : l'ancien se tait (« Écran repris ailleurs », bouton « Reprendre ici »).
- Home Assistant : **à chaque soirée démarrée, la garde HDMI 4 du salon et « Apple TV éteinte → télé éteinte » se
  mettent en pause jusqu'au lendemain 6 h**, puis reprennent seules (sinon la garde coupe la recopie Miracast au bout de
  2 s, et l'Apple TV en veille éteindrait la télé).

## Ce qui change

- **Serveur** (`app/main.py`, section « 1.20 : écran télé et télécommande ») :
  - état en mémoire `ETAT["tele"]` (`soiree_id`, `ecran` ∈ veille / eteint / projecteurs / accueil / devoilement,
    `version`, `depuis`, `maitre`, `vu`) ; au redémarrage : veille ;
  - `GET /api/tele[?onglet=…]` : l'état, `ecoule_ms` calculé par le serveur, `connecte` (écran allumé lu il y a moins
    de 5 s), `maitre` pour l'onglet qui lit ; les projecteurs passent seuls à l'accueil au bout de 3 s (même version :
    pas d'animation rejouée) ; l'écran est recalé sur la soirée (dévoilée par la régie → dévoilement ; soirée
    supprimée ou archivée → veille) ; horloge `horloge_tele` = `time.monotonic` ; la base est lue hors du verrou ;
  - `POST /api/tele` : `allumer` (onglet ; prévient aussi Home Assistant, car Windows + K suit ce clic), `afficher` (écran contrôlé contre l'état de la soirée, 409 sinon),
    `demarrer` (ouvre la soirée si elle est en brouillon, sinon rejoue seulement les projecteurs), `rejouer`,
    `devoiler` (`forcer`, `mode`, par la fonction du bouton de la régie ; déjà lancé : l'écran bascule quand même),
    `jumeaux` (termine le dévoilement ; 409 si la télé montre une autre soirée) ;
  - `_signaler_soiree` : message `{"type": "douze_points", "contrat": 1, "phase": "soiree", "soiree": n}` au webhook
    de Home Assistant, dans un autre fil, à chaque ouverture (`soiree_ouvrir`), démarrage rejoué et clic « Allumer » ;
    même « Lumières du salon » à non ; jamais d'erreur remontée (réponse ≥ 300 journalisée, sans l'adresse). Fiche Connexion de Home Assistant complétée.
- **Interface** :
  - `pages/Tele.svelte`, route `#/tele` dans `App.svelte` (ni rail, ni pilule, ni ouverture globale) : monte
    `Lancement`, `Ouverture`, `Accueil`, `Devoilement` avec la prop `tele` (aucun bouton de régie ; le clic et le
    clavier du PC restent en secours pendant le dévoilement) ;
  - `#/tele?apercu=1` : aperçu **muet** (`sons.taire()` : aucun son, aucune trace) et **en lecture seule**
    (`api.passerEnLectureSeule()` : toute écriture refusée avant le réseau) ; `Devoilement` en `tele='apercu'` ne fait
    ni pas, ni fin, ni « je regarde », ni Wake Lock ;
  - `pages/Telecommande.svelte` : aperçu (iframe 1920 × 1080 réduite), voyant et marche à suivre, blocs « Ouverture et
    accueil », « Dévoilement » (confirmation de forcer comme dans la régie ; Revenir, Suivant, Pause / Reprendre,
    Jumeaux de vote par `POST …/pas`), « Écran » (soirée pilotée, Veille, Accueil, Dévoilement) ;
  - `Soiree.svelte` : bouton « Télécommande » (soirée en préparation, en cours, en dévoilement) ; `teleAllumee()` et
    `versLaTele()` pour le relais.
- **Home Assistant** (fichiers privés, dans le coffre) : `salon_medias.yaml` v2.5 (`input_datetime.salon_garde_reprise`,
  scripts `salon_garde_pause` et `salon_garde_reprendre`, pause dans `salon_tele_garder_hdmi4` et
  `salon_apple_tv_eteinte`) ; `douze_points_lumieres.yaml` v1.5 (message « soiree » dans `dp_scene_recue`).
- Tests : `tests/test_tele_120.py` (API, sans réseau, faux Home Assistant), `tests/test_ecrans_tele_120.py` (PC
  1920 × 1080 et téléphone 390 × 844 dans deux navigateurs : allumer, démarrer, accueil, dévoiler, suivant, aperçu
  muet et sans écriture, écran repris ; ancien mode sans écran télé).

## Revue d'Ultron (phase 4)

Retenus et corrigés : pause de la garde dès « Allumer » (constat 1), une lecture à la fois et jamais une version plus
ancienne dans `Tele.svelte` (2), recalage de l'écran sur la soirée (3), 422 sur un numéro illisible (4), base lue hors
du verrou (5), horloge monotone (6), réponse de Home Assistant ≥ 300 journalisée (8), double « dévoiler » (9),
« jumeaux » sur une autre soirée refusé (10), l'aperçu n'écrit plus « mode d'emploi vu » (12). Écartés : `ecoule_ms`
gardé pour le diagnostic (7) ; la relance à l'ancienne ne renvoie pas « soirée démarrée » (11 : l'ancien mode ne
recopie pas le PC).

## Limites connues

- À 6 h, la garde HDMI 4 reprend sans rien déclencher : une télé restée sur la recopie y reste jusqu'au prochain
  changement d'entrée. Ouvrir l'écran télé pour un essai en journée met aussi la garde en pause jusqu'au lendemain
  6 h : `script.salon_garde_reprendre` la remet tout de suite.
- Le CEC de l'Apple TV peut encore éteindre la télé quand elle se met en veille (hors de Home Assistant) : régler sa
  mise en veille sur « Jamais » pour la soirée, ou l'éteindre avant de recopier.
- Plein écran et Wake Lock demandent souvent le HTTPS ; en http, F11 et la mise en veille de Windows réglée à
  « Jamais » font pareil.
- L'aperçu peut avoir quelques secondes d'écart avec la télé (chaque copie découvre les arrivées de son côté).

## Jamais essayé sur la vraie installation

La recopie Miracast du PC vers la Samsung (et le son par la barre), le plein écran et le Wake Lock sur le PC, la pause
de la garde HDMI 4 dans le vrai Home Assistant.
