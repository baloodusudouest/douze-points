# Douze points 1.21.0 — l'ouverture « tout le monde est là » et les sons au même niveau

Demande de Julien du 11/12/2026 : quand tout le monde est connecté, la télé lance le générique (vidéo déposée dans les
réglages), puis des faisceaux lumineux partent des pays de la soirée vers la France, aux couleurs de leurs drapeaux,
puis des zooms sur la maison de chaque invité avec sa photo, qui convergent vers chez lui, l'animation du 12 et les
règles. Même adresse : un seul faisceau avec toutes les photos. Choix en boîtes à choix, revue d'Ultron ; dossier
complet : `claude/douze-points-1.21.0-ouverture-dossier.md` du projet. La normalisation des sons (ancien dossier
`claude/douze-points-1.19.0-dossier.md`) sort dans la même version, à la demande de Julien. Va avec **carnet 3.9.0**.

## Ce que Julien a choisi

- Carte : **Europe embarquée** (hors ligne) pour les faisceaux, **tuiles OpenStreetMap sans clé** (OpenFreeMap,
  MapLibre GL, bâtiments en 3D) pour les zooms ; pas Google Maps (clé et facturation, Internet obligatoire, adresses chez
  Google).
- Lieux : **carnet donne un point, jamais l'adresse écrite** (carnet 3.9 : géocodage Nominatim, une fois par adresse) ;
  « chez nous » = **Réglages › Ma fiche** de carnet ; zoom **jusqu'à la maison** (la commune si le numéro n'est pas
  trouvé) ; invités **un par un, puis tous** ; invité sans lieu : **photo posée chez nous**.
- Musique de la carte : **un son déposé par l'hôte** (aucun : silence). Générique : **400 Mo au plus**.
- Sons : **mis au niveau au dépôt avec ffmpeg**, **toujours**, sons fabriqués **calés sur le même niveau**.

## Ce qui change

- **Serveur** (`app/main.py`, section « 1.21 : l'ouverture “tout le monde est là” ») :
  - `GET /api/soirees/{id}/ouverture` (session, `no-store`) : pays de la soirée avec les couleurs de `drapeaux.json`,
    invités (photo de la carte d'arrivée), `groupes` (même point = même adresse, du plus loin de chez nous au plus
    proche ; `grouper_lieux`), `sans_lieu`, `chez_moi`, générique, son « carte », style des tuiles, état ;
  - `POST …/ouverture/lancer` : la séquence part **une seule fois par soirée** (colonne `soiree.ouverture_le`) ;
    `rejouer` la relance (icône de l'accueil) ; jamais après l'ouverture de la soirée ;
  - `POST …/ouverture/etape` : l'écran qui la joue annonce son étape (version périmée ignorée) ;
  - `POST /api/tele` action `ouverture` (`etape`, `tout`, `rejouer`) ; `GET /api/tele` rend `ouverture` ;
  - `GET /api/ouverture/essai[?soiree_id=]` : Réglages › « Essayer l'ouverture » (invités et lieux inventés, ou ceux
    d'une soirée), rien d'écrit ;
  - vidéo : `GET/PUT/DELETE /api/videos/generique` (mp4 ou webm, 400 Mo, reçue en flux par morceaux dans un fichier
    temporaire du dossier de données puis renommée, lue avec Range) ;
  - fiche Connexion « Fonds de carte (OpenStreetMap) » (`DOUZE_POINTS_TUILES`, facultative ; vide : pas de zoom) ;
  - `app/carnet.py` : `lieu` (vérifié) et `moi()` ; le lieu ne sort jamais vers la recherche de la régie.
- **Sons** (`app/sons.py`) : deux passes `loudnorm` (−16 LUFS, crête −1,5 dBTP), gain de crête sous 0,4 s, original
  gardé dans `sons/originaux/`, illisible ou silence : 400 et rien de remplacé, anciens sons mis au niveau une fois au
  démarrage. `Dockerfile` : ffmpeg. `lib/sons.js` : son `carte` (fichier seulement, arrêt en fondu), table `CALAGE` et
  limiteur des sons fabriqués, `rendreHorsLigne` ; `scripts/mesurer_sons.py` refait la mesure.
- **Interface** : `lib/OuvertureSoiree.svelte` (étapes), `lib/CarteFaisceaux.svelte` (canvas, faisceaux en bandes aux
  couleurs du drapeau), `lib/ZoomInvites.svelte` (MapLibre, importé à part), `lib/ZoomsPlats.svelte` (repli sans fond
  de carte en ligne), `lib/PhotoGroupe.svelte`, `lib/dessinCarte.js`, `lib/ouverture.js` (calculs testés par node),
  `lib/generique.js` (vidéo amorcée aux clics « Démarrer la soirée » et « Allumer l'écran télé »), `lib/monde.json`
  (Natural Earth 1:50m simplifié, `scripts/fabriquer_monde.mjs`). `Accueil.svelte` lance l'ouverture avant le mode
  d'emploi ; l'aperçu de la télécommande dit seulement l'étape. `Telecommande.svelte` : « Passer l'étape », « Passer
  l'ouverture », « Jouer l'ouverture maintenant ». `Reglages.svelte` : section « Ouverture », générique, essai.
- Tests : `test_ouverture_121.py`, `test_niveau_121.py`, `test_calage_sons_121.py`, `test_ouverture_js.py`,
  `test_ecrans_ouverture_121.py` (style de tuiles local vide pour MapLibre, tuiles coupées pour le repli).

## Vie privée

Points des maisons : session de l'hôte seulement, jamais aux téléphones, à `/health`, à la fiche ni au magazine.
Nominatim (dans carnet) reçoit chaque adresse une fois ; le fournisseur de tuiles voit les zones zoomées depuis l'écran
télé. Accepté par Julien le 11/12/2026.

## Jamais essayé sur la vraie installation

Tout : tuiles OpenFreeMap depuis le PC de la télé, WebGL en recopie Miracast, lecture d'un gros générique avec le son,
points réels de carnet 3.9, mise au niveau des sons déjà déposés au premier démarrage.
