# Douze points 1.19.0 — l'arrivée comme la vidéo, l'album Panini, « Qui es-tu ? » en photos

Demandes de Julien du 05/12/2026 : rapprocher l'ouverture du sachet de la vidéo de référence (essais envoyés avant de
coder, essai 2 retenu avec retouches), une page « Panini » sur l'écran du QR code, et des photos sur « Qui es-tu ? »
avec le choix de la photo de sa carte. Dossier complet : `claude/douze-points-1.19.0-arrivee-dossier.md` du projet.
La normalisation des sons passe en 1.20.0 (dossier prêt, pas lancé), le calage du suspense des lumières en 1.21.

## Ce qui change

- **Sachet** (`lib/Sachet.svelte`, refait image par image d'après la vidéo, toujours 13 s) : bande de sachets tous
  pareils qui ralentit (deux bandes « fantômes » au lieu d'un flou), le dernier s'avance, trait de lumière sur le haut,
  languette qui se soulève et **déchirure de droite à gauche** (choix de Julien ; la vidéo va de gauche à droite),
  gerbe de rayons, carte côté dos sur les lasers, retournement, tenue, puis **la carte vole se coller dans sa case**
  de l'album (`cibles`, `onpose`) et « Bienvenue … » (`[data-bienvenue]`). Plus d'écran de fin `[data-fin]`.
  Le QR code des invités reste en bas à droite, hors de l'élément animé.
- **Album Panini** (`lib/AlbumPanini.svelte`) : l'écran du QR code reste tel quel jusqu'à la première arrivée, puis
  la page de l'album le remplace : une case numérotée par invité attendu (pointillés, silhouette, prénom), la carte
  collée (photo, or pour le jury, argent pour le public, légère inclinaison), « x / n cartes collées », QR en bas à
  droite au même endroit que pendant le sachet, boutons Son, Mode d'emploi, Écran du QR code, Fermer.
- **Arrivée = photo choisie** : prendre son prénom ne suffit plus ; l'invité est « arrivé » quand il a choisi la photo
  de sa carte (colonne `participation.carte_le`), ou a noté, envoyé, ou est sur papier (`_participants.arrive`).
- **« Qui es-tu ? »** (`invite/QuiEsTu.svelte`) : grille de prénoms avec photos (anneau or ou argent ; initiale sans
  photo) ; un prénom touché ouvre « La photo de ta carte » : photo de l'album (ou « Sans photo » : initiale) ou
  **photo prise** (appareil avant, réduite à 1 600 px). Page rechargée entre les deux : le choix reste proposé.
  Choix de Julien : les téléphones de la soirée voient les photos de tous les invités.
- **Serveur** : `PUT /invite/{jeton}/api/arrivee` (corps vide = album, sinon la photo ; 415 si illisible ; jusqu'au
  dévoilement), `GET /invite/{jeton}/api/portrait/{participation_id}` ; `_reponse_portrait` : la photo d'arrivée
  d'abord, puis le portrait d'Immich. La photo prise part dans l'album Immich de la soirée avec les tags
  « Douze points » et **« Arrivée »** (description « … – arrivée de <prénom> »), gardée et renvoyée si Immich ne répond
  pas ; elle ne compte pas dans « mes photos » (colonne `photo.arrivee`).
- **Son** (`sons.js`, ouverture) : la fin suit le vol (souffle 9,9 s, « clac » 11,25 s, accord du « Bienvenue » 11,3 s).

## Tests

`tests/test_arrivee_119.py` (arrivée, téléphone exigé, photo prise → carte + Immich, Immich absent, photo illisible,
portraits sur « Qui es-tu ? », refus après le dévoilement) ; `tests/test_secret.py` (deux routes de plus) ;
`tests/test_ecrans.py` : `test_sachet_a_l_arrivee_116` (album après la première arrivée, cartes collées, QR de
l'album hors des cases), parcours de l'invité (photo prise par `set_input_files`), essai des Réglages.

Dette connue (pas de cette version) : `test_une_soiree_entiere` échoue parfois au compte à rebours du dernier vote.

Jamais essayé sur la vraie installation (ni l'appareil photo d'un vrai iPhone, ni l'envoi réel dans Immich, ni la
télé par AirPlay).
