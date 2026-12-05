# Douze points 1.16.0 — l'ouverture du sachet à chaque arrivée

Demande de Julien du 05/12/2026 (choix en boîtes à choix, revue adverse ; pas de Conseil : un seul champ ajouté au
contrat de carnet). Le calage du suspense des lumières, prévu « en 1.16 » par la 1.15.0, passe en 1.17.

## 1. But

Quand un invité choisit son prénom, la télé (écran du QR code) le salue : un sachet métallisé au « 12 » s'ouvre et sa
carte sort (photo, prénom, Jury ou Public). Remplace le carillon de l'arrivée.

## 2. Écrans

- Télé seule (`pages/Accueil.svelte`) ; rien ne change sur les téléphones.
- `lib/Sachet.svelte`, 4 s : carrousel (0 – 0,8 s), le sachet s'avance et se déchire (0,8 – 1,7 s), les cartes
  sortent (1,7 – 2,5 s) et se retournent du dos à la face (2,5 – 3,1 s), éclat, tenue, effacement (3,7 – 4 s).
- Plusieurs arrivées dans une même lecture (3 s) : un sachet, les cartes en éventail (6 par rang, 12 au plus ; au-delà
  un autre sachet). Une arrivée pendant une animation attend (file).
- Sachet : le « 12 » de l'appli. Jamais de logo de concours ni de diffuseur.
- Réglages › Sons : son « Ouverture du sachet » (remplaçable) et bouton « Essayer l'arrivée » (invité inventé).
- Mouvements réduits : fondu des cartes seulement.

## 3. Données et flux

- carnet ≥ 3.8 : `immich_id` dans `GET /douze-points/personnes`. Douze points le garde en mémoire (liste de 10 min),
  jamais en base, jamais rendu à un navigateur (`/api/carnet/personnes` le retire).
- `GET /api/soirees/{id}/invites/{participation_id}/portrait` (session de l'hôte) : `carnet_id` de l'invité → `immich_id`
  → `GET /api/people/{immich_id}/thumbnail` chez Immich (délai 3 s). Gardé 1 h (absence comprise), échec 1 min,
  64 vignettes au plus. 404 : la carte montre l'initiale.
- Permission Immich facultative `person.read` (`immich.PERMISSIONS_PORTRAITS`) : son absence ne rend pas la fiche
  Connexion rouge, mais elle est dite dans le message.
- Son `ouverture` (`SONS`, `lib/sons.js`), fabriqué par le navigateur (souffle, froissement, déchirure, scintillement,
  accord de ré) ; un fichier de l'hôte le remplace (rangé dans `<données>/sons/`, jamais dans le dépôt).
- « Tout le monde est là » (son et mode d'emploi) attend la fin de la dernière animation.

## 4. Écarts avec le dossier validé

- Pas de champ `portrait` dans `_participants` : il aurait fait lire carnet à chaque lecture de la soirée (toutes les
  3 s). La carte essaie l'adresse du portrait et garde l'initiale sur un 404.
- `person.read` n'est pas ajoutée à `PERMISSIONS` (qui rendrait la fiche rouge et bloquerait l'envoi des photos) mais à
  une liste facultative.

## 5. Revue adverse (verdicts)

Retenus : permission absente signalée ; portrait jamais servi aux invités ; pas de colonne en base ; mode d'emploi
après l'animation ; transformations et opacité seulement, un seul flou ; 6 cartes par rang ; mémoire limitée.
Rejetés : son bloqué (déjà traité par `BoutonSon`) ; musique de la vidéo d'origine en son par défaut (protégée).
Trouvé par les tests : `/api/carnet/personnes` aurait rendu `immich_id` au navigateur (corrigé). Trouvé à l'image :
l'opacité animée sur l'élément en 3D l'aplatissait (dos invisible, face à l'envers) ; `.carte` porte l'opacité,
`.tourne` le retournement.

## 6. Critères de fin

Tests : `tests/test_portrait_116.py` (portrait, absence, panne, 403, mémoire, porte des invités, identifiant jamais
rendu, permission facultative, son remplaçable) ; `tests/test_ecrans.py::test_sachet_a_l_arrivee_116` (PC et paysage :
déjà-là non salués, deux arrivées = un sachet et deux cartes, photo et initiale, `tous_la` après l'animation) et
« Essayer l'arrivée » dans `test_reglages_webhook_et_restaurer`.

Jamais essayé sur la vraie installation : l'animation sur la télé en recopie AirPlay, le son, un fichier déposé par
l'hôte, `person.read` sur la vraie clé, un vrai portrait d'Immich.
