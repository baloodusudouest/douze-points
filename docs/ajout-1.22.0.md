# Douze points 1.22.0 — le film de l'ouverture, préparé avant la soirée

Retour de Julien du 12/12/2026 (vidéo d'écran de l'essai de la 1.21.2) : les cartes ne sont toujours pas préchargées
(images blanches entre deux lieux, écran vide à la plongée finale) ; il faudrait que la vidéo soit faite **en amont de
la soirée** pour que les animations soient fluides. Dossier complet : `claude/douze-points-1.22.0-film-dossier.md` du
projet.

## Ce que Julien a choisi

- **Fabrication sur le PC** : un bouton « Préparer la vidéo » dans la soirée ; le navigateur du PC tourne le film image
  par image (chaque image attend ses cartes) et l'envoie au NAS. Rien de lourd sur le NAS.
- **Contenu : de la carte à la plongée** : les faisceaux, les invités lieu par lieu, la convergence, le vol des photos
  vers chez nous et la plongée sur la maison. Le **générique reste une vidéo à part** avant ; le **12 reste animé en
  direct** après (ses projecteurs).
- **La musique de la carte est dans le film** (mélangée au tournage, en boucle sur la durée, fondu de sortie).
- **Film périmé** : badge « Vidéo à refaire » dans la soirée, et à l'ouverture **l'animation en direct** (1.21) tant
  qu'il n'est pas refait.

## Ce qui change

- **Serveur** (`app/main.py`, section « 1.22 : le film de l'ouverture ») :
  - `empreinte_film(d)` : empreinte (20 caractères) de ce que montre le film : pays et couleurs, invités (prénom, jury
    ou public), lieux et groupes, invités sans lieu, chez nous, notre pays, version de la musique de la carte, fond de
    carte. Rendue dans `GET …/ouverture` (`empreinte`) avec l'état du film (`film` : `present`, `a_jour`, `duree`,
    `reperes`, `fait_le`, `taille`, `incompletes`, `version`) ;
  - `PUT /api/soirees/{id}/ouverture/film?empreinte=&duree=&reperes=&incompletes=` (session) : reçu en flux, **WebM
    seulement**, 400 Mo au plus, rangé dans `<données>/films/ouverture-<id>.webm` avec son `.json` ;
  - `GET` (plages d'octets) et `DELETE` ; supprimé avec la soirée.
- **Interface** :
  - `pages/FilmOuverture.svelte` (soirée en préparation et en cours) : état (aucun, Prêt, **Vidéo à refaire**),
    « Préparer la vidéo » / « Refaire la vidéo », « Voir », « Retirer » ;
  - `lib/Tournage.svelte` : carte MapLibre cachée à la taille du film (1920 × 1080, `preserveDrawingBuffer`,
    `pixelRatio` 1), 30 images par seconde ; pour chaque image : caméra calculée (`planFilm`, `cameraA`), `jumpTo`,
    attente de la carte calme (`idle`, 10 s au plus, sinon l'image compte « incomplète »), puis composition sur un
    canevas : carte, traits, photos, chez nous, fondu final, mention des fonds de carte. Encodage **WebCodecs** (VP9,
    sinon VP8 ; Opus pour la musique), conteneur **webm-muxer**, envoi avec barre de progression. Onglet caché : le
    tournage se met en pause et le dit ;
  - `lib/sceneFaisceaux.js` : la scène des faisceaux sortie de `CarteFaisceaux.svelte`, partagée entre le direct et le
    tournage ; `lib/dessinPhotos.js` : photos (cadre or jury, argent public, initiale sans photo), maison, traits,
    mention des fonds de carte, dessinés sur le canevas ;
  - `lib/ouverture.js` : `mercator`, `inverse`, `vol` (le vol de `flyTo` de MapLibre, van Wijk et Nuij, courbe 1,42),
    `planFilm`, `cameraA`, `repereSuivant`, `etapeDuFilm` ;
  - `lib/OuvertureSoiree.svelte` : film à jour → lu à la place des étapes carte, zooms, convergence et plongée, par le
    même élément vidéo amorcé que le générique ; les étapes sont annoncées d'après les repères du film ; « Passer › »
    saute au repère suivant, puis au 12 ; film illisible (rien en 8 s, erreur) → l'animation en direct ;
  - `lib/generique.js` : `prendre(version, adresse)` lit aussi le film ; `courant()` (« Toucher pour le son » ne
    relance plus la vidéo au début).
- Dépendance : `webm-muxer` 5.1.4.

## Ce que le film ne montre pas

- **Les photos prises à l'arrivée** : le film est fait avant la soirée, avec les photos connues à ce moment (portrait
  d'Immich, sinon l'initiale). Une photo prise à l'arrivée ne rend pas le film « à refaire » (sinon il le serait
  toujours au moment de l'ouverture) ; refaire le film pendant la soirée les prend.

## Tests

- `tests/test_film_122.py` : empreinte stable et sensible, dépôt, lecture, plages d'octets, à refaire après un invité de
  plus, retrait, refus (empreinte, durée, repères, MP4, trop lourd annoncé ou en cours d'envoi), réservé à l'hôte,
  supprimé avec la soirée.
- `tests/test_ecrans_film_122.py` : tournage réel dans le navigateur (en petit, fond de carte local vide), fichier
  vérifié par ffprobe (VP9 ou VP8, Opus, durée), lecture à l'ouverture sur la télé, sauts aux repères, puis « Vidéo à
  refaire ».
- `ouverture.test.mjs` : vol, plan, caméra, repères.

**Jamais essayé sur la vraie installation** (vraies tuiles OpenFreeMap, PC de Julien, durée du tournage en 1920 ×
1080, lecture sur la télé par Miracast).
