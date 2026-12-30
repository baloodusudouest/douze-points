# Reprise — Douze points

À lire en premier. Mis à jour le 30/12/2026, version 1.71.1.

> **1.71.1** : `_devoilement` compte aussi un invité sans aucun point (`ordre_devoilement`, pas seulement `points`) ; `_video_apercu` n'échoue jamais ; `_chanson` relit une durée manquée.

> **1.71.0** : mode d'emploi en chanson. Vidéo `<données>/videos/mode_emploi.<ext>` (jamais dans le dépôt), `_chanson` (durée lue par ffprobe), `deroule.suivante(chanson_s, chanson_finie)` : `mode_emploi` → `ouverture` sans passer par `depart`. L'étape commence par `CHANSON_AVANT_S` (« Regardez la télé ! »). La télé dit `finie` ou `panne` à `POST …/deroule/chanson` avec la version de l'étape. `ModeEmploiChanson.svelte` (lecture, dernière image gardée jusqu'au générique, état `chanson` dans `Accueil.svelte`), `DepotChanson.svelte` (Réglages).

> **1.70.0** : dévoilement en vidéo. Serveur (main.py, « 1.70 ») : `_geler` (le calcul des points, commun au lancement et à l'aperçu), `_video_apercu` (copie de la base en mémoire, rien d'écrit), `_empreinte_video` (tout ce qui se voit ; augmenter `format` si le dessin change), fichiers `films/devoilement-<id>.webm/.json`, `/api/ouverture/a-tourner` rend `devoilement`, `_video_etat` pour la télécommande. Navigateur : `filmDevoilement.js` (tournage), `devoilementCoeurs.js` (l'écran « Cœurs » redessiné sur un canvas : **à tenir pareil que `Devoilement.svelte`, `StopVote`, `DernierVote`, `Donneurs` et `Fond`**), `VideoDevoilement.svelte` (lecture calée sur `msMusique`, `onpanne` : retour au direct). Réglage `devoilement_video`.
>
> **1.69.2** : `Sachet.svelte` `autour(age)` : la place de la carte dans la trame de cœurs, en vh. `_film_reste` (main.py) estime la fin du tournage d'après les 12 dernières secondes ; `deroule.suivante` s'en sert.
>
> **1.69.1** : `dessin.js` `place` : largeur maximale des textes de l'appli (`tx.T`) dans un décor à plat. `Spectacle.svelte` : à plat, portraits attendus 400 ms puis rechargés. `ReglagesHabillage.svelte` : réglages et essais d'un habillage ; `arrivees` (JSON : habillage → arrivée, « decor » pour sa mise en scène), lu par `arriveeDe` (`arrivees/temps.js`) ; les essais prennent `habillage` (`_habillage_essai`, `_porter`). `_film_d_avance` : le film demandé d'avance ; `invite_arrivee` le redemande à chaque photo.

> **1.69.0** : habillage « Lot-et-Garonne », un décor **dessiné à plat** (`plat: true` dans `spectacles/index.js` `SCENES`, `creerPlat`, canvas 2D, pas de three.js). `spectacles/lot-et-garonne/` : `dessin.js` (moment → scène, couleurs des invités par rang d'identifiant), `outils.js` (chemins, courants, textes ; contexte et soirée posés par `poser`), `carte.js` (rivières, points, remontée, jumeaux), `pont.js` (accueil, arrivées, mode d'emploi, podium), `hymne.js` (défilé, « 12 », écluse), `fleuves.js` (tracés). Un décor à plat joue aussi les moments 13 à 21 de `M` : `AccueilDessin.svelte` (accueil et arrivées, un seul écran), `EcranDessin.svelte` (`Tele`, `EcranJumeaux`), `Devoilement` (`vueNotre`). `Spectacle` : `version` relit données et images sans arrêter l'écran. `habillages.THEMES` : les thèmes personnels ; `douze_de` prend leur « 12 ». Piège : esbuild écrit mal `?.()` dans la valeur par défaut d'un paramètre.

> **1.68.0** : `mondes/lisbonne.js` `filaments` (champ couché ou `face`), peints par lots de couleurs voisines ; `matiere` reçoit `ch` en plein écran. `Sachet.svelte` : carte « photo » pour toute édition.
>
> **1.67.0** : `coeurs.contour(peindre)` (cœurs au contour d'une image) ; un trou `plein: true` (photo, carte) n'assombrit pas le décor des éditions ; `mondes/commun.js` `fenetre` ouvre le creux d'un décor (Copenhague, Vienne) à la taille des trous, `ouvre` et `serti` la pilotent dans le film, `encadrer` y pose la photo ; `drapeauJuste.js` : un drapeau jamais étiré ; réglage `signature` ; `Sachet.svelte` `plan` range les cartes. Textes des éditions : `habillage.js` `contourDe` donne `--e-contour` (choix du propriétaire, « blanc, contour violet »), `titres.css` cerne tout `data-trou` quand `html[data-monde]`, sauf dans une `data-boite` ou un tableau ; le canvas (générique) fait pareil dans `texte()`. Un trou `serre` n'assombrit plus le décor.
>
> **1.66.0** : `ecran.visages` (YuNet, `app/modeles/`), `ecran.cadrer` cadre sur le visage trouvé ; `ecran.CADRAGE` à augmenter si la façon de cadrer change (recadre les photos choisies, refait le passage du film).
> **1.65.0** : `immich.pour_arrivee` rend un objet (`photos`, `reconnues`, `taguees`) ; `_taguer_pour` pose le tag `hymne_tag` et fait monter `invite.cartes_version`, qui entre dans `arrivees` (donc l'empreinte du film, pas le socle).
> **1.64.0** : décors tout en 3D, `spectacles/malmo-notice.js` et `copenhague-papier.js` (outils : `maquette.js`, `papier.js`), `photos: []` dans `SCENES` ; les vues d'attente (`public/spectacles/<scène>/`) sortent des scènes elles-mêmes.
> **1.63.0** : la grille des habillages vient de `app/modes.json` (lieu, trois modes, nom, phrase, image dans `frontend/public/modes/`, `habillage` vide = « En cours »). Un habillage fait : remplir `habillage` et c'est tout.

**1.62.1** (29/12/2026) : ordre des photos d'un invité : prise pendant la soirée, sinon choisie dans la régie, sinon fiche Immich (à l'entrée, la choisie d'abord) ; démarrage plus solide.

**1.62.0** : `douze_de(s)` (`app/main.py`, textes `app/douze.json`) choisit le « 12 » de la ville ; `lib/douze.svelte.js` le garde pour l'écran (`poserDouze`) et dessine le logo entier (`peindreDouze`) ; `Logo.svelte` le montre partout. Images : `frontend/public/douze/<id>.webp` et `<id>-petit.webp`, toutes cadrées pareil. La télé dit `joue=1` à `/api/tele` (arrivée, ouverture) : `_tele_joue()` retient le tournage (`attendre` dans la réponse d'`avance`). `POST/GET /api/tele/vue` : la scène 3D pour la télécommande (`envoyerVue`), en mémoire. `pc_programme.cmd` v2 : `Un-Seul-Ecran`.

> **État (29/12/2026) — 1.61.0** : arrivées en grand spectacle. `carte_arrivee` accepte `coffre`, `coulee`, `alterne` (`CARTES_ARRIVEE`). `frontend/src/lib/arrivees/` : `temps.js` (tous les temps ; `REVELE`, `quiEst`, `dureeDe`, `genreDe`), `moteur.js` (WebGL 2 sans three.js ; `creer`, `precharger`, `SCENES`), `coffre.js` et `coulee.js` (un dessin par scène, `decors`, `DISQUE` : d'où part l'envol), `commun.js` (outils des dessins), `son.js` (fabriqué, calé sur `temps.js`). Écran : `lib/ArriveeSpectacle.svelte` ; mêmes appels que `Sachet` plus `onpanne` (Accueil : `enPanne`, le sachet pour toute la page) et `ondebut` (la vraie fin dite au serveur). Le grand spectacle passe devant la scène d'un habillage à photo. **Une scène de plus** : un module (`fragment`, `decors`, `DISQUE`), une ligne dans `SCENES`, `REVELE`, `GENRES`, `CARTES` (Réglages) et `CARTES_ARRIVEE`, ses images dans `public/arrivees/` (1920 × 1086) avec la place du visage vide. Prévues : À rebours, La Vallée, La Plaque qui chante. Photo d'arrivée : colonne `invite.photo_arrivee`, fichier `<data>/photos_arrivee/<invite>.jpg`, `immich.pour_arrivee` (tirage et note), `ecran.cadrer`, `ARRIVEES_PROPOSEES` (seules les photos proposées se lisent) ; `…/portrait?arrivee=1` : elle passe devant celle du téléphone. Page `PhotosArrivee.svelte`. Essais : `window.__DOUZE_POINTS_ARRIVEE = { largeur, vitesse, sans }` ; `tests/test_arrivees_161.py`, `tests/test_ecrans_arrivees_161.py` (`ARRIVEE_ESSAI` : une image à la place du visage dessiné).

> **1.59.1** : trois empreintes du film : `empreinte`, `empreinte_base` (sans l'apéro), `empreinte_socle` (ni apéro ni photos d'arrivée) ; `film.raccord` = faux, vrai (« tous ensemble ») ou `"invites"` (`filmHymne.raccorder` part de `d.invites.cartes`). `D.defile` est une liste de voitures (listes de rangs, `voituresDe`), leur heure passe par `allure`. `invite/Attente.svelte` : la page d'avant la soirée. Lampes : `_avec_pilote`. Deux vérifications de `tests/test_ecrans_1333.py` (bandes de texte du film) ne passent plus depuis un moment ; elles sont sautées sans numpy, donc aussi sur GitHub : à refaire.

> **État (28/12/2026) — 1.59.0** : habillages à photo, joués en volume. `decor.nom: "photo"` et `decor.scene` (`habillages.SCENES`, `spectacles/index.js` `SCENES`, `mondes/photo.js` `FONDS`, photos dans `frontend/public/spectacles/<scène>/`). `lib/spectacles/` : `train.js` (le socle : rendu, scènes de base, `charger(D, A)`), `malmo2024.js`, `copenhague2014.js` (classe `Spectacle`, une méthode `sN` par moment et `tN` pour ses textes, numéros dans `M`, 12 = le fond sans rien), `donnees.js` (soirée → `D`), `temps.js` (musique du dévoilement → moment et heure), `direct.svelte.js` (un seul moteur par page, `etat.panne`), `textes.js`. Écrans : `Spectacle.svelte` (par-dessus l'écran habituel, qui reste monté et reprend si la 3D casse), `Arrivee.svelte` (à la place de `Sachet`), `sceneHymne.enVolume` (direct et film). three.js n'est chargé que là. Une scène ne dépend que de son heure ; ses durées sont celles des maquettes, `temps.js` et `enVolume` étirent. Tests sans carte graphique : `window.__DOUZE_POINTS_SPECTACLE = { largeur, samples, lent, sans }` (`tests/test_ecrans_volume_159.py`). Suite : photos détourées des invités (remplacer `encadre` dans `index.js`, `A.detoures` met du monde aux fenêtres), les autres villes, le film de la révélation, les « 12 » par ville.

> **État (28/12/2026) — 1.58.0** : première partie de « trois types d'habillage ». Ordre des phases (`app/deroule.py`) : accueil → `mode_emploi` → `depart` → `ouverture` → `bascule` ou `emission` ; `suivante(..., sachets, film, plus_s)`. La télé dit la durée de chaque sachet (`POST …/deroule/sachet` {ms}, dans `ECRAN_PERMIS`) : le serveur n'entre dans le mode d'emploi qu'une fois les cartes finies ; ne pas recalculer ces durées côté serveur. Film : `app/montage.py` (ffmpeg, mise au format puis collage sans réencoder le générique), dossier `<data>/montage`, `_film_en_fond`, `film.entier`, un film gardé par habillage (`ouverture-<id>--<empreinte>.webm`, trois au plus). `app/clins.json` : un texte par habillage fourni, **à compléter pour tout nouvel habillage** (`tests/test_clins_158.py` le vérifie). Téléphone : `invite/Clins.svelte`, `TexteDecor.svelte`, `Explorer.svelte` (onglets, `GET api/notes` et `api/decors` ; `notes` fermé avant `devoilee`), `Precedent.svelte` (pays noté juste avant). Place des textes : `Trame.svelte` (`lignes`) mesure chaque ligne d'un `data-trou` ; `ecartement` (`coeurs.js`) connaît `serre` (ligne), `rond`, `droit` (tableau), `o` (opacité) ; `data-trou="voile"` : un dessin posé sur le décor. Dans le générique, `places()`, `image()` et `rond()` de `sceneHymne.js`. `format` 12 : génériques à refaire. Suite : habillages dessinés et en photo, découpe des photos des invités, film de la révélation avec « C'est prêt » (il lui faut un dessin image par image, les écrans actuels du dévoilement sont en HTML). Jamais essayé sur la vraie installation.

> **État (28/12/2026) — 1.57.0** : `GET /externe/calendrier` (`main.py`, à côté de `/externe/soirees`), lu par Registre 0.15.0 : soirées datées, `test=0`, invités `{prenom, personne_id}` (identifiant retrouvé chez carnet s'il manque). Changer sa forme casse `app/soirees.py` de Registre. Tests : `tests/test_calendrier_157.py`.

> **État (27/12/2026) — 1.53.0** : la visite (« Voir animé »). `lib/VisiteHabillage.svelte` (régie) met dans un cadre `#/tele?visite=1` (`pages/Visite.svelte`) : les vrais écrans, `tele='visite'` (muet, lecture seule, mais tout se joue). `lib/api.js` : `visiter(v)` fait répondre `lib/visite.js` à la place du serveur, `image(chemin)` pour les images. `SCENES` : l'ordre et les temps ; **un nouvel écran de la télé s'ajoute là**, et dans `PREUVES` (`tests/test_ecrans_visite_153.py`). Données : `GET /api/visite` (`app/visite.py`, `_visite` dans `main.py`), calculées par les mêmes fonctions qu'une vraie soirée ; `tests/test_visite_153.py` compare les formes. Régie et cadre se parlent par `postMessage` (même origine). `CarteHymne.allerA(partie)`. Styles fournis retirés (`tests/donnees/` en garde deux pour les tests ; `natif` et `nuance` servent encore aux habillages collés). `habillages.ia(d)` : clé `ia` facultative. Mondes `malmo13.js` (« papillons »), `bakou.js` (« flammes »), `dusseldorf.js` (« battements »), `oslo.js` (« spheres ») ; remontées `vol`, `brasier`, `bulles` (un niveau par pays), `battement` (un chemin). 1.56 : `pages/Grille.svelte` : une page A4 par invité (`@page grille`) ; `invitation.py` : titres des chansons (`CLINS`, `titres_de`, consigne de l'IA). 1.54.0 : `lib/Donneurs.svelte` (photos de ceux qui ont mis 12, `pages/Devoilement.svelte` et `DernierVote.svelte`) ; `hymne.js` ne coupe plus la musique (`planDefile` rend `debut` et `temps`) ; pays hôte (1.55) : `soiree.pays_hote`, sinon la ville (`app/villes.json`, `lib/VillePays.svelte`), sinon l'année (`HOTES`) : `code_hote(s)` ; `sons.consignes` joue la musique d'attente pendant le mode d'emploi. `GET /api/visite/cartes` (1.53.1) : photos du tag `hymne_tag`, sans personne. Contrôles GitHub partagés entre six machines : `PARTIE` (`tests/conftest.py`, `tests.yml`) ; un test long qui s'ajoute se place là.

> **État (26/12/2026) — 1.52.0** : essai d'un habillage. `habillage.essai` (1 : à l'essai) et `habillage.bilan` (JSON par section). `POST /api/habillages/essayer` ({texte, remplace, modele}) crée la soirée test (`_creer_test`, ou `_test_invente` sans vraie soirée) ; `GET …/{id}/essai`, `POST …/{id}/valider`, `POST …/{id}/bilan` rend `habillages.suite()` (`SECTIONS` : ce qui se commente et les clés qui agissent dessus). Une version corrigée a un nouvel identifiant : l'écran de la télé ne relit pas un habillage de même identifiant. Écran : `lib/EssaiHabillage.svelte`, `lib/ChoixHabillage.svelte` (dans `Soiree.svelte`, plus dans `ModifierSoiree`), `lib/copier.js`. 2016 Stockholm : `lib/mondes/stockholm.js` (« graines »), remontée et médaillon `pissenlit`. 2015 Vienne : `vienne15.js` (« ponts »), `pont`. 2014 Copenhague : `copenhague.js` (« prisme »), `diamant`.

> **État (26/12/2026) — 1.51.0** : habillages. **Un habillage est une donnée** : `app/habillages/*.json` (éditions), table `habillage` (collés, `perso-…`) ; `app/habillages.py` : `resolu`, `fige`, `complet` (joint `natif`, les couleurs d'origine du monde emprunté), `extraire`, `controler` (`SCHEMA`), `convertir` (empreintes version 1), `prompt` et `correction` (`regles.txt`, `prompt.txt`). `soiree.habillage` ; `soiree.habillage_fige` : copie posée au dévoilement, ou dès le choix pour un habillage collé. Écran : `lib/habillage.js` (`E`, `C`, `ID` changent en direct : ne jamais les copier au chargement d'un module ; `sous(h, f)` dessine dans un autre habillage), `lib/decors.js` (nom de décor → monde), `lib/mondes/*.js` (un fichier par monde, outils dans `commun.js`). **Un habillage collé** : le monde est peint avec ses couleurs d'origine et `pinceau(toile)` traduit chaque couleur (`nuance`) ; un SVG passe ses couleurs par `nuance()`. Une couleur de drapeau dans un monde se dessine sous `enVrai`. **Nouvelle édition** : un JSON, un monde, une ligne dans `DECORS` et `REMONTEES` (`decors.js`), dans `MONDES` (`habillages.py`), dans `EDITIONS` des tests. Secours : `secours()` (erreur, ou 30 images de plus de 60 ms) et `POST …/habillage/coeurs`. Reste : 2019 Tel-Aviv et 2020 Rotterdam pourraient être rapprochés de leurs guides ; une vidéo d'ouverture gardée par habillage (aujourd'hui, une seule par soirée).

> **État (26/12/2026) — 1.50.0** : remontée de `DernierVote` : `jauge` = { rangees, ligne } en rangées de cœurs (`rangeesDe`, `hautDrapeau`, `RANGEES` dans `coeurs.js`), dessinée par `Fond.svelte` ; `.repere.tete` et `.repere.prochain`. `ModeEmploi` : les deux téléphones animés, sur `Trame`. `EcranJumeaux` : `debout` (secondes, seulement quand le podium vient de finir : `vientDeFinir`) ; `photos.possibles` (Immich réglé) à côté de `photos.actives` (envoi permis, faux en soirée test). `Sachet.svelte` (sachet, décor, temps) et ses cartes `CarteDecoupee` (photo, collection), `CarteCoeur`, `CarteMetal` : réglage `carte_arrivee`. `sons.generique(phase)` : l'hymne en boucle pendant `mode_emploi` et `bascule`. `MODE_EMPLOI_S` remplace les deux durées des Réglages. `lib/tenir.js` : un nom trop long rétrécit. Podium : `marcheDe` rend 'allee' entre deux marches. L'import d'une empreinte graphique est mis de côté (26/12/2026) : prompt, essais et code gardés dans le coffre.

> **État (25/12/2026) — 1.49.0** : soirée test (`soiree.test`, `POST /api/soirees/{id}/test` la copie, `/test/arriver` et `/test/voter`, `effacer_tests` chaque heure). **Tout nouvel envoi vers un autre service doit exclure `test=1`** (photos : `PAS_UN_TEST`). Frise touchée : geste `etape` (`cible`), `deroule.allers` dit ce qui est possible et la phrase à confirmer, `deroule.RETOUR` la phase de reprise. Suite : conclusion (coller les vrais résultats) et retraits ; le Bac à sable est remplacé ici par la soirée test.

> **1.48.2** : photo apéro entière dans l'hymne (`photoEncadree`, `tailleEntiere`) ; allées de petits cœurs entre les drapeaux des Big 5 (`allee`) ; film au format 10.

> **1.48.1** : Plex dans `APPLIS_EMISSION` (noms exacts de l'Apple TV) ; rien à changer dans Home Assistant.

> **État (25/12/2026) — 1.48.0** : tous les écrans de la télé en cœurs. `lib/coeurs.js` (pur : `champTrame(ch, h, { couleur, taille, trous, ondes, or, fond })`, palettes, `passer`), `lib/Trame.svelte` (le seul décor : `dessin(h, age)`, `cle` ; mesure les éléments `data-trou` du parent ; `data-scene`), `lib/titres.css`. Un nouvel écran de télé : `Trame` puis ses textes dans un `data-trou`. Dévoilement : `sceneCoeurs(t, plan)` et `departsOndes` (`fond.js`), `grand` (`Devoilement.svelte`) = direct ou PC, pas `serre` ; `DernierVote` (`coeurs`, `bind:jauge`). Fond plus clair pendant le dévoilement (0,5 à 0,55) : la Sync Box allume les lampes avec le bord de l'image. `sceneHymne.js` réécrit : liste de `moments` ; `format` 9 (film à refaire) ; `__DOUZE_POINTS_HYMNE_FIGE` fige une image pour les tests. Portraits lus par l'écran télé : dans `ECRAN_PERMIS`. Serveur : `_maison_dire` (« reveil », « rappel » : contrat 3, sans réponse), `Poste.se_reveille/a_refaire`, `ETAT["controle"]` et `GET|POST /api/soirees/{id}/controle`, écran `controle`, `_rappeler` (`soiree.rappel_pour`). Suite : conclusion (coller les vrais résultats) et retraits.

> **État (25/12/2026) — 1.47.0** : partie 3, le programme du PC. `app/pc_programme.cmd` (cmd + PowerShell 5.1 en un fichier ; `@@ADRESSE@@`, `@@JETON@@`, `@@VERSION@@` remplis au téléchargement ; `-Service` : la boucle, `-Essai` : les fonctions seules pour le test), `app/pc.py` (`Poste` en mémoire, `VERSION` du programme à augmenter quand le `.cmd` change), table `pc` (empreinte de la clé). Routes : `/api/pc`, `/api/pc/programme`, `/api/pc/essai` (hôte), `POST /ha/pc` (en-tête `X-Jeton-PC`), `GET /ha/pc/ecran/{billet}` (usage unique, pose `auth.COOKIE_ECRAN`). `ECRAN_PERMIS` (`main.py`) : tout nouvel appel fait par l'écran télé doit y être ajouté, sinon 401 dans le navigateur du PC (`test_ecrans_147_pc.py` le voit). `/?ecran=auto#/tele` s'allume sans clic. Geste `relancer` ; `_salon_demander(..., essai)` : un second essai, pas plus. `reculer` (`_reculer`, `deroule.PRECEDENTE`, `precedente` dans l'état ; `debut` : tout au début). Bascule vers l'émission confirmée chez le propriétaire (france.tv, 25/12). Suite : 1.48.0.

> **État (25/12/2026) — 1.46.0** : partie 1 de « la soirée en cinq étapes ». `app/deroule.py` (phases, sans lecture ni écriture) ; dans `main.py`, `_deroule_ligne/_poser/_avancer/_public`, `GET|POST /api/soirees/{id}/deroule` (`vu` = version vue, 409 si elle a changé) ; `DEPART_S` = 30. L'écran télé reçoit `deroule` dans `/api/tele` et ne décide plus de rien ; `Accueil.svelte` sans `deroule` (« Jouer sur cet appareil ») garde l'ancienne logique. Écrans : `Frise.svelte`, `Pilote.svelte`. **Partie 2 publiée avec la partie 1** (la 1.45.0 est gardée : branche `archive-1.45.0`, image `1.45.0` ; une base passée par la 1.46.0 reste lisible par la 1.45.0, essayé) : contrat 3 (`_salon_demander`, `POST /ha/salon/{jeton}`, `lumieres.CONTRAT_SALON`), phase `bascule`, `soiree.appli_emission` ; demande `douze_points_lumieres.yaml` v3.0. Suite : 2) fait ; 3) programme du PC (AirParrot 3 : l'ouvrir puis Ctrl+L, essayé chez le propriétaire) et contrôle « Tout est prêt ? » ; 4) bascule vers l'émission (ouvrir l'appli pendant la recopie, puis fermer AirParrot ; on arrive sur l'accueil de l'appli) ; 5) retraits.

> **État (24/12/2026) — 1.45.0** : `coeurs.js` `champFete(ch, s, ondes)` dessiné par `sceneHymne.final` (« 12 points, la soirée ») ; `format` 8 dans `empreinte_film` (film à refaire) ; `TrameAttente` dans `data-preparation` ; message « soiree » avec `lumieres` (`_signaler_soiree(id, lumieres_salon)`). Refonte de la soirée en cinq étapes à venir : dossier dans le coffre.

> **État (24/12/2026) — 1.44.1** : `Accueil.svelte` : `musiqueAttente(tous)` seul à lancer ou couper « attente » (sachet, file, ouverture : silence) ; `sons.arreter` rend la position du fichier, reprise par `boucle(nom, { depuis, montee })`.
>
> **État (24/12/2026) — 1.44.0** : trame de cœurs. `lib/coeurs.js` (pur : `champAttente`, `champCouleurs`, `champRebours(ch, t, h)`, `front(k)`, masques des chiffres en hexadécimal ; `peintreCoeurs(toile)` dessine), `lib/fond.js` (`partCoeurs(t, plan)` : stop, rebours, podium et leurs fondus ; `departsOndes`), second canvas `data-coeurs` de `Fond.svelte` par-dessus le drapeau, `TrameAttente.svelte` (veille de `Tele.svelte`). `CompteRebours` : `coeurs` masque son chiffre quand le fond le dessine (musique en marche).
>
> **État (24/12/2026) — 1.43.2** : `DernierVote.svelte` : un seul `Tween` (`compteur`) donne `points` et `manque` ; `affiche` reste la cible de l'étape (place, sons).
>
> **État (24/12/2026) — 1.43.1** : `serre` (`Devoilement.svelte`) = régie sur un petit écran (hauteur ≤ 500 ou largeur < 1100) : seule à garder les panneaux au bord ; la régie et l'essai sur PC ont les marges de la télé.
>
> **État (23/12/2026) — 1.43.0** : lumières du dévoilement. `lib/fond.js` (fonctions pures : `planFond`, `etatFond(t, plan)`, `tissu`, `bandes`, `peintreFond` ; force ≥ 0,6 hors compte à rebours : seuil vu sur la vraie Sync Box) et `lib/Fond.svelte` (canvas 640 × 360 derrière le contenu, 320 × 180 avec `leger`, `data-fond`, `data-drapeaux`) ; panneaux sombres : classe `sur-fond` de `Devoilement.svelte` (`surFond` = en direct et lampes prêtes), propriété `fond` de `StopVote` et `CompteRebours`, `.cadre` d'`EcranJumeaux` ; laisser environ 15 % libres au bord (la box en fait la moyenne). Le serveur donne `d.bords` (`debuts`, `reperes`, `drapeaux`). Remontée : `caseDe` rend les lignes de SA colonne. `lumieres.py` : `CONTRAT_SCENE` = 2, `scene()` (pays qui reçoit ; vainqueur seulement après `revelation`), `preparer`, `finir`. `main.py` : `pas_le` dans le futur pendant la mise en place (`_attente_lumieres`, `auto.preparation_ms`, `musique_ms` None), `_preparer_lumieres`, `POST /ha/lumieres-pretes/<jeton>` avance `pas_le` à +1,3 s, `_finir_lumieres` aux trois fins. L'essai a la clé `-<id>`. Côté Home Assistant : `douze_points_lumieres.yaml` v2.0. Jamais essayé sur la vraie installation.

> **État (23/12/2026) — 1.42.1** : `Devoilement.svelte` : snippet `reperes` (temps restant, consignes du téléphone) rendu dans la ligne de la légende (`data-ligne-haut`) quand le tableau est là, sinon à gauche des boutons. Drapeaux : `lib/Drapeau.svelte` (image ; `seul` sans marge) partout, `drapeau()` de `pays.js` (émoji) seulement dans les `<option>`. `sons.feutre(ecoule)` : `TRAITS_FEUTRE` suit les délais des animations de `StopVote.svelte`. Jamais essayé sur la vraie installation.

> **État (23/12/2026) — 1.42.0** : « Essayer le dévoilement ». Serveur (`main.py`, section « 1.42 ») : `ETAT["essais_devoilement"][soiree_id]` (etat, pas, pas_le, pause, vu_le) posé par-dessus la soirée (`_soiree_essai`), jamais écrit en base ; mêmes règles que le vrai (`_pas_auto`, et `_action_pas` sorti de la route `/pas`) ; seulement `devoilee` ou `archivee`. Écran : `Devoilement.svelte` prop `essai` → `racine` des adresses ; monté par `Reglages.svelte` ; `sons.preparerMusique()` attend le décodage. Un redémarrage du conteneur arrête l'essai. Jamais essayé sur la vraie installation.

> **État (23/12/2026) — 1.41.1** : `SONS` réduit à `attente`, `ouverture`, `carte`, `hymne`, `devoilement` ; `SONS_RETIRES` : les sept sons remplacés par la musique, fabriqués par `lib/sons.js` seulement (secours sans musique, archive rejouée), routes en 404, sautés à l'import ; fichiers laissés sur le disque ; `NOMS_SONS` les garde pour les anciennes lignes du Journal. `GET /api/sons` cache `carte` sans `terre_en_choix`. Jamais essayé sur la vraie installation.

> **État (23/12/2026) — 1.41.0** : la musique du dévoilement mène tout. Serveur (`main.py`) : `REPERES_DEVOILEMENT` (ms : `jury`, `public`, `revelation`, `remontee`, `victoire`, `podium`, `fin`), réglage `devoilement_reperes` (JSON, `_reperes_devoilement` : dans l'ordre, 6,5 s au moins avant la remontée), `_debuts(m)` (début de chaque pas sur la musique ; temps du public partagé entre tous les pays sauf le dernier), `_duree_pas`, `_pas_auto` → `auto.musique_ms` (None en pause ; à la reprise le pas repart du début), `_temps_revelation`. Plus de mode manuel ni de `duree_*` d'étape ; le podium vient du serveur, la télé n'envoie plus « suivant » à la victoire. Télé : `sons.suivreMusique(ms)` à chaque lecture (recalée au-delà de 0,35 s), `sons.musiquePrete()`, `sons.cloche()` (mi bémol mineur, la gamme de la musique du propriétaire) ; `Devoilement.svelte` : `enMusique()`, `revenirAttente()` ; `lib/StopVote.svelte` (pas 0 en direct ; une archive rejouée garde l'ancien écran et les anciens sons). `dernier.js` `caler(plan, ms)` remplace `echelle`. `CalageHymne.svelte` a une propriété `sorte` (`#/reglages/calage-devoilement`). `PAS_NOTE` = 0,25, constante. Piège : `GET /api/reglages` rend les valeurs dans `reglages` (Accueil et Devoilement les lisaient au premier niveau). Tests : `conftest.REPERES_1_40` (anciens temps) et `REPERES_AU_TOUCHER`. Fichiers gardés par son : `<données>/sons_gardes/<nom>/<empreinte>.<ext>` et `.json`, `_garder_son`, `_gardes`, routes `/api/sons/<nom>/gardes/<empreinte>` (GET, DELETE) et `/choisir` (POST). La musique n'est pas dans le dépôt (origine à vérifier) : le propriétaire la dépose. À suivre : son du sachet, second hymne (calage par fichier). Jamais essayé sur la vraie installation.

> **État (23/12/2026) — 1.40.0** : `lib/hymne.js` `planDefile` : un carton par pays (`mesures: 1`), puis un seul carton `groupe` avec tous les `big5` / `hote` (deux au moins), de `GROUPE_MIN` à `GROUPE_MAX` mesures ; `cartonsA` et `cartonA` comptent les mesures (plus un carton = une mesure). `sceneHymne.js` : deux rangées au-delà de trois drapeaux. `empreinte_film` : format 7 (films à refaire). Sons : `jury` (`REPLI` sur `douze` sans fichier), joué une fois par `sonsDuPas`. Jamais essayé sur la vraie installation.

> **État (23/12/2026) — 1.39.0** : film refait tout seul après la photo apéro. Serveur (`main.py`, section « 1.39 ») : `apero_deposer` → `_demander_film` (`soiree.film_demande`, jeton neuf par photo ; hymne seulement) ; `a-tourner` attend 8 s au plus (un onglet caché ralentit ses minuteries) ; suivi en mémoire `ETAT["tournages"]` (une page à la fois, `TOURNAGE_MUET_S`, `TOURNAGE_ESSAIS`) ; `_demande_servie` au dépôt d'un film à jour ; `empreinte_base` (sans la photo apéro) gardée dans le `.json` du film → `film.raccord`. Interface : `lib/FilmAuto.svelte` (monté par `App`, régie et `#/tele`, jamais l'aperçu ; `lib/ordinateur.js` écarte téléphones et http), `lib/filmHymne.js` (sorti de `Tournage.svelte` : `tournerHymne`, `raccorder`, `entier`), `lib/webm.js` (relit nos WebM). Pièges : le raccord se fait entre deux images clés, jamais sur une image à cartes postales (tirées au hasard) ; aucune `setTimeout` dans la boucle d'images. Jamais essayé sur la vraie installation.

> **État (23/12/2026) — 1.38.0** : `Sachet.svelte` : le devant des sachets est le snippet `devant(ouvrant)`, commun aux 21 paquets (logo de l'évènement ou « 12 ») ; `data-logo-sachet` seulement sur celui du milieu. Le logo du rôle (`.role`, `data-logo-role`) est au dos de chaque carte (`.dos .int`) ; plus de `.roles` ni d'animation sur le sachet (1.36). Jamais essayé sur la vraie installation.

> **État (23/12/2026) — 1.37.0** : `Sachet.svelte` reçoit `logo` et `plaque` (`Accueil` : `image('logo')`, `soiree.images.logo_plaque` ; `Reglages` : `soireeAuLogo`), cartouche `.cartouche` (`data-logo-sachet`) dans le paquet `--k: 0` des trois bandes, repli sur le « 12 » (`logoCasse`). Aucun changement du serveur. Tests `test_ecrans_137.py`. Jamais essayé sur la vraie installation.

> **État (23/12/2026) — 1.36.0** : `lib/Sachet.svelte` : `roles` (dérivé des cartes), `.roles` / `.role` (`data-logo-role` « jury » ou « public ») dans le seul paquet du milieu, animation `roles` (posé de 19 à 22,5 % des 13 s, déchirure à 26,4 %) ; `.roles.deux` si le sachet est partagé. `Reglages.svelte` : `essaiJury` alterne à chaque essai. Aucun changement du serveur. Tests `test_ecrans_136.py` (animation figée par `getAnimations().currentTime`). Jamais essayé sur la vraie installation.

> **État (22/12/2026) — 1.35.0** : colonne `soiree.heure` (« HH:MM » ou NULL ; `base.preparer`), `main._date_soiree` / `_heure_soiree` (422), `POST` et `PUT /api/soirees` (date et heure : avant le dévoilement), `_resume` rend `heure`. Champs date et heure : création (`pages/Soiree.svelte`) et `ModifierSoiree.svelte`. `invitation.heure_en_clair` et `billet.js` `heureEnClair` / `quandBillet` : même règle (« 20 h 30 », « 20 h »). L'accroche de l'IA sans l'heure est rejetée (`_motif_heure`). Socle 0.18.0 recopié (`diffuser_maison.py --journal`) ; `_noter(..., maintenir=)` dans `changer_reglages`. Titre, date, heure : annuleur `soiree` (`_defaire_soiree`, `SOIREE_ANNULABLE`). `tools/controle_boutons.py` reste celui de l'appli (liste des `BoutonNu` vérifiée) ; `Rail.svelte` pas recopié (0.17.5, sans effet à 4 entrées). Tests `test_serveur_0135.py`, `test_ecrans_134.py`. Jamais essayé sur la vraie installation.

> **État (22/12/2026) — 1.34.2** : correctif Éclair. `app/sons.py` : son de moins de `SANS_LOUDNORM_S` (3,5 s) → `_gain_simple` (volume + `alimiter`, méthode `gain`), aussi en relais si `loudnorm` échoue ; moins de 0,4 s : gain de crête, inchangé ; stderr de ffmpeg au journal. `Reglages.svelte` : `sonsMessageDe`, `sonsErreur`, message sur la ligne (`data-message-son`). `scripts/essai_sons_image.py` lancé par `docker.yml` dans l'image. **Cause exacte inconnue** : l'ancienne méthode accepte les sons courts dans l'image (ffmpeg 5.1.9, contrôle GitHub) et sur les postes de test ; seul le NAS les refusait. Si un refus revient, lire au journal du conteneur « Mise au niveau refusée par ffmpeg ». Jamais essayé sur la vraie installation.

> **État (21/12/2026) — 1.34.1** : correctif Éclair, `app/ia_panne.py` (phrases d'une panne de l'IA du PC) utilisé par la fiche `ia-du-pc` ; le nom du modèle n'est jamais écrit sur la fiche. Secours par le câble : `DOUZE_POINTS_OLLAMA_URL_SECOURS`, `ia_adresses.py` (sonde courte puis une seule demande ; mémoire de 5 min au niveau du module : les tests la vident). Stack à compléter. Jamais essayé sur la vraie installation.
>
> **État (21/12/2026) — 1.34.0** : « Inviter ». `pages/Inviter.svelte` (ouvert par l'état `inviter` de `Soiree.svelte`, bouton `data-inviter`, retour « La soirée ») : message à gauche (`data-message-invitation`, tons en bascule, `composer(ton, version)`), billet à droite (`lib/billet.js` : `dessinerBillet` sur un canvas 1080 × 1500, `chargerImage`, `dateLongue` ; QR = `/api/soirees/<id>/qr.svg` du serveur, aucune bibliothèque de plus). Serveur : `app/invitation.py` (`MODELES` 4 tons × 10, `contexte_de`, `consigne`, `composer`, `appeler_ollama`), route `POST /api/soirees/<id>/invitation`, fiche Connexion `ia-du-pc`, `Config.ollama_url` / `ollama_modele` (variables `DOUZE_POINTS_OLLAMA_URL` et `DOUZE_POINTS_OLLAMA_MODELE`, les deux ou pas d'IA), `titre_lignes` dans `GET /api/soirees/<id>`. L'IA n'écrit que l'accroche (`[QUI]`, `[LIEN]` remplacés ici, aucun prénom ni lien envoyé ; réponse rejetée si adresse, `[QUI]` manquant ou prénom hors du bloc ; budget 30 s, route asynchrone). Socle 0.17.9 : `button.svelte` recopié, classes locales `aria-pressed:bg-primary` retirées. Pas d'heure de soirée (date seulement), pas de réveil du PC. Tests `test_serveur_0134.py`, `test_ecrans_134.py` (QR décodé avec OpenCV s'il est installé). Piège : un test d'écran qui change la config du serveur de démonstration la remet en `finally`. Jamais essayé sur la vraie installation.
>
> **État (21/12/2026) — 1.33.3** : générique sans éclair ni changement de mise en page. `chargerHymne.chargerPolice` charge toujours Gloock (chiffres compris) avant le premier dessin (avant, avec la police déposée, « 2014 » passait de Georgia à Gloock en plein fondu : le titre se coupait en deux lignes puis une) ; plus de `flash` sur les coups de cuivres ni au titre (`sceneHymne.ouverture`). Titre sur trois lignes : `titre_lignes(s)` (`main.py`, `NOMS_CONCOURS`, `ETAPES`) rendu dans `/ouverture` ; `ligneesDuTitre` (`sceneHymne.js`) ; un titre écrit par l'hôte reste une ligne. Logo détouré illisible : `ecran.plaque_logo` à l'import, `soiree.logo_plaque` (NULL : pas mesuré, vide : aucune), `images.logo_plaque`, `Embleme` (`plaque`, `data-logo-plaque`), `contenirSurPlaque` (hymne), affiche de l'Accueil, Fiche, Images ; `_plaques_en_retard` mesure les anciens logos au démarrage. Tests `test_serveur_01333.py`, `test_ecrans_1333.py` (film d'essai relu avec ffmpeg). Piège : une ouverture ne part qu'une fois par soirée : une soirée neuve par capture. Jamais essayé sur la vraie installation.
>
> **État (20/12/2026) — 1.33.0** : charte commune 0.17.0 (socle 0.17.1), vue hôte seulement. `App.svelte` : `Rail` (À traiter, Soirées = écran principal, Connexion, Réglages), `Changelog` en fenêtre ; `pages/EcranConnexion.svelte` (enveloppe `Services`, fiches par service, `lib/connexion/ReglagesLien.svelte` pour le webhook secret `{regle, fin}` et les lumières, `ExtrasCarnet.svelte` pour l'envoi vers le carnet) ; `lib/SaisieVraisVotes.svelte` (formulaire commun À traiter et Soirées) ; `pages/Soiree.svelte` (liste non repliable, « Passées » repliable au-delà de 5, `BoutonMaintenu` pour supprimer) ; `Grille.svelte` (colonne « Mon mot » large) ; `lib/components/ui/button/bouton-nu.svelte` pour les vues invités, télé et cérémonie (classes `nu-<fichier>-<classe>` globales : le CSS scopé n'atteint pas la racine d'un composant). Serveur : `app/maison.py` + `app/journal.py` (Journal commun, annuleurs), `REGLAGES_SECRETS`, garde d'origine, `/api/etat`, `/api/changelog`, `/api/a-traiter` sans soirées clôturées. Pièges : `Repliable` fige son seuil au montage (passer `pret={charges}` pour une liste lue en asynchrone) ; le « Valider » du `BoutonMaintenu` ignore les 600 premières ms (garde) ; un test d'écran qui échoue par délai se relance seul. Relecture d'Ultron : `CalageHymne` rend ses listes en Svelte (`{#each}`, `Button`, gestes dans `gestes`) ; `controle_boutons.py` n'autorise que `ui/button/button.svelte`, `BoutonNu` seulement dans `tools/boutons_nus_permis.txt` ; la CI refuse `css_unused_selector` (sélecteurs d'état d'un composant nu : `:global(.nu-x[aria-pressed='true'])` tout dans le `:global`) ; Réglages : `BLOCS`, `brouillon(bloc)`, `enregistrer(bloc)`, `prendre(r, bloc)` (un « Enregistrer » par bloc, `data-enregistrer-bloc`) ; `BoutonMaintenu` pour tout retrait ; dates en `dateCourte`. Jamais essayé sur la vraie installation.
>
> **État (19/12/2026) — 1.32.0** : listes repliables (socle 0.15.0) — `lib/components/Repliable.svelte` dans la régie (Soiree, ModifierSoiree, ATraiter, AlerteDrapeaux) et Réglages (concours, invités, différences, import) ; liste complète dans CHANGELOG. Tests d'écran : `ouvrir_liste(page, titre)` ouvre un `Repliable` avant de chercher dedans. Jamais essayé sur la vraie installation : l'affichage sur PC et iPhone réels.
>
> **État (19/12/2026) — 1.31.0** : `pages/CalageHymne.svelte` (`#/reglages/calage`, routé dans `App.svelte` par `sous`) ; réglage `hymne_reperes` (texte JSON, `_reperes_hymne`, rendu dans `hymne.reperes` de l'ouverture) ; `lib/hymne.js` : `HYMNE_BASE` (repères de l'appli, calés par Julien), `HYMNE` (joué), `appliquerReperes`, `reperesDeBase`, `export let MESURE` ; `sceneHymne` : `carteSachet` (centre des invités), `bordsScintillants` (pendant le 12). Repères des écrans de `HYMNE` calés par Julien (d'abord sur la page autonome « Calage de l'hymne », artifact 19851442-db13-4641-894b-de00ad39ed76) ; `HYMNE.coupe` et `MESURE_AUDIO` gardent les raccords de la musique sur les mesures du fichier ; `MESURE` est celle des écrans. Jamais essayé sur la vraie installation.
>
> **État (19/12/2026) — 1.30.0** : `Config.terre_en_choix` (variable `DOUZE_POINTS_TERRE_EN_CHOIX`, faux sur la vraie installation, vrai par défaut dans les tests d'avant la 1.30) ; `_style_ouverture()` (hymne sans la variable), `_hymne_manquant()` (`ouverture/lancer` rend `manque: "hymne"` sans marquer la soirée ; `a-traiter.hymne_manquant`) ; `GET /api/session` ajoute `terre_en_choix` (pas un réglage, jamais sauvegardé). Export / import : `/api/configuration/…` (`_fichiers_config`, `_lire_import`, `IMPORTS` en mémoire, une demi-heure ; `_remplacer_son` et `_ecrire_police` partagés avec les dépôts). Réglages : section « Exporter ou importer la configuration », `<details data-terre-en-sommeil>` en bas, liste des sons repliable (`voirSons`). `immich.au_hasard` : 24 photos `withPeople`, triées par nombre de personnes ; `_visages_du_film` (étape `visages` de `_envoyer_film`, `immich.visages` / `immich.ajouter_visage`, permissions facultatives `face.read`, `face.create`). `HYMNE.competition` (13 020 ms) : « En compétition ce soir ». Tests `test_130.py`, `test_ecrans_130.py`. Jamais essayé sur la vraie installation.
>
> **État (19/12/2026) — 1.29.0** : table `film_immich` (base.py) ; `cloturer` → `_film_vers_album` (film à jour seulement, une fois) ; `envoyer_photos` envoie ensuite les films (`_envoyer_film`, `TAG_FILM` « Ouverture », le fichier reste) ; À traiter affiche `r.film`. `ModeEmploi.svelte` : `COMMENTAIRES`, `comDe`, `.com`, `.com-ligne`, `.saisie-com`. `sceneHymne.final` : « points, la soirée » + nom. Jamais essayé sur la vraie installation.

> **État (19/12/2026) — 1.28.4** : `HYMNE.titre` 3640 (nom de la soirée), `impact` 7050 = drapeau du pays hôte (`drapeauFlottant`, 140 bandes), `montee` 10510 = logo. Jamais essayé sur la vraie installation.

> **État (19/12/2026) — 1.28.3** : `HYMNE.montee` 10510, `HYMNE.mesuresInvites` 12, `debutsInvites(d, n)` (48 temps) ; `sceneHymne` : entrées de 120 ms autour du temps, `AVANCE` 160 ms du défilé, `tailleEntiere` + `PLACES` (4, en fractions de L × H) ; `_pays_de_la_soiree` rend `titre` ; `CARTES_PAR_INVITE` 4 ; `CarteHymne.latence()` (outputLatency + baseLatency). Piège : mesurer un film avant de croire à un décalage (ici, fondus trop longs). Jamais essayé sur la vraie installation.

> **État (19/12/2026) — 1.28.2** : `chargerPolice` : FontFace avec `unicodeRange: 'U+0000-002F, U+003A-10FFFF'` (chiffres en Gloock : la version d'essai d'Arsenica les barre) ; crédit Zetafonts dessiné pendant le 12 si `FAMILLE !== 'Gloock'`. Jamais essayé sur la vraie installation.

> **État (19/12/2026) — 1.28.1** : police de l'hymne : `_type_police`, `_fichier_police`, routes `/api/polices…`, `hymne.police` (mtime) dans `_medias_ouverture` ; `chargerHymne.chargerPolice` (FontFace « Police hymne », sinon Gloock de `@fontsource/gloock`) → `famille` ; `sceneHymne` : `FAMILLE`, `couleurTitre(fond)` (rose si contraste ≥ 3:1, sinon crème). Réglages : bloc « Police des textes ». Jamais essayé sur la vraie installation.

> **État (19/12/2026) — 1.28.0** : hymne d'ouverture. `lib/hymne.js` (`HYMNE` : repères mesurés du fichier du 19/12, `MESURE`, `planDefile` : cartons et `delta` de mesures, regroupement Big 5 + hôte par 2-3 à la fin ; `morceaux(delta)` : retrait d'abord dans la relance puis la première vague, ajout en répétant la relance avant les 4 mesures de fin ; `deroule(pays, decalage)` ; `assembler` : raccords à fondu de 12 ms), `chargerHymne.js`, `sceneHymne.js` (tout ne dépend que de t), `CarteHymne.svelte` (`data-hymne`, `data-hymne-son`, `__DOUZE_POINTS_HYMNE_DEPART` pour les tests), `Tournage.tournerHymne`, `sons.contexte()` / `sortieGenerale()`, son `hymne` (`SANS_FABRIQUE`). `OuvertureSoiree` : `hymne` = réglage + fichier ; pas de carte en ligne ni de musique de la carte. Serveur : `chanson.statut`, `lire_statut`, `statuts_devines`, `BIG5`, réglages `ouverture_style` / `hymne_decalage_ms` / `hymne_tag`, routes `…/ouverture/cartes` et `/api/ouverture/vignettes/{photo}` (`VIGNETTES` : seulement les photos tirées), `immich.tag_id`, `au_hasard`, `vignette`, `PERMISSIONS_CARTES`. Jamais essayé sur la vraie installation.

> **État (18/12/2026) — 1.27.0** : ouverture « La Terre la nuit ». `ouverture.js` : `NUIT`, `deroule({ nPays, nLieux, zooms, enLigne, tour })` ({debut, fin} par phase, `duree` 60 000, `parPays`, `parZoom`), `paysDuPlusLoin`, `rayonDeCamera`, `ortho`, `cameraGlobe`, `globeDesMaisons`, `cercleVisages`, `planNuit` (film). `sceneGlobe.js` (`creerSceneGlobe({ …, complet })`), `douze12.js` (`ciblesDouze`, `dessinerMelange`, `dessinerDouze`), `CarteGlobe.svelte` (`horloge`, `complet`, `data-carte-globe`, `data-globe-complet`). `OuvertureSoiree` : `horloge` { temps, avancerA } partagée (t0 à l'étape carte), `d`, `camFrance`, `globeComplet` (pas de carte en ligne → le globe va au bout, `{#key}`), 12 dans l'ouverture (`douze` → `fini`), voile gardé sur `convergence`. `ZoomInvites` réécrit : props `camFrance`, `d`, `horloge`, `zoomsMaisons` ; phases `france`, `zooms`, `maisons`, `faisceaux`, `tour`, `douze` (canvas `[data-douze-final]`) ; `[data-visage-tour]` ; filtre de nuit `satellite.nuitDe` ; effacement des marqueurs par leur enfant (MapLibre écrit l'opacité du marqueur). `Tournage` : globe puis `planNuit`, `composer` en nuit, 12 compris. Serveur : réglage `zooms_maisons`, `_medias_ouverture.zooms_maisons`, `_pays_de_la_soiree` + `artiste`, empreinte `format: 6`. Anciennes `CarteFaisceaux`, `ZoomsPlats`, `sceneFaisceaux` retirées (`planFilm`, `minutage` gardés pour leurs tests). Jamais essayé sur la vraie installation.

> **État (18/12/2026) — 1.26.1** : `drapeaux.chargerDrapeaux` : SVG relu avec `width="640" height="480"` (blob), rendu dans un canvas `LARGEUR_DRAPEAU` × `HAUTEUR_DRAPEAU` ; `dessinerDrapeau` découpe ce canvas. Piège : un SVG sans largeur ni hauteur vaut 300 × 150 pour `drawImage`. Jamais essayé sur la vraie installation.

> **État (18/12/2026) — 1.26.0** : minute pile (`ouverture.js` : `MINUTE`, `ENTREE_DOUZE`, `ZOOM_MIN/MAX`, `TOUR_MIN`, `PLONGEE_FRANCE` (déplacé ici), `dureeFaisceaux`, `apresZooms`, `minutage`, `toursDe`, `cadrePays` ; `planFilm(…, nPays, minute)` ; prop `minute` de `ZoomInvites` et `ZoomsPlats`, calculée dans `OuvertureSoiree`). Musique : `sons.boucle(nom, { depuis })`, `sons.arreter(nom, { fondu })` ; arrêt à `fini` seulement. Satellite : réglage `fond_carte` (`FONDS_CARTE`), `_medias_ouverture` donne `fond_carte` et `satellite` {france, monde} (config `satellite_france`, `satellite_monde`), empreinte `format: 5` + `fond` ; `lib/satellite.js` (`styleSatellite`, `styleCarte` (null = hors ligne → `onechec`), `mosaique`, `fondsFaisceaux`, `dessinerMosaique`, `creditSatellite`) ; `terres(…, { remplir: false })` ; `creerSceneFaisceaux({ fonds })` ; `OuvertureSoiree.fonds` préparés pendant le générique (4 s d'attente au plus à l'étape carte, `data-fond`). Tests : serveur de démonstration `SATELLITE_ESSAI` (adresse fermée) ; `router_satellite` sert de fausses tuiles. Jamais essayé sur la vraie installation.

> **État (18/12/2026) — 1.25.0** : tour à 360° autour de la maison après le vol des photos. `ouverture.js` : `APPROCHE_TOUR` 1500, `TOUR` 8000, `ZOOM_TOUR` 16,2, `PITCH_TOUR` 60, `cameraTour`, `couronne(maison, n, L)` (rayon 21 % de L au zoom du tour), `echelleDrapeau(y, H)`, `eclatDrapeaux` ; `planFilm(…, camFrance, nPays)` → `tour` {debut, fin, approche}, mouvement `tour: true` (cap + 360 × doux), repère `tour`. `drapeaux.js` : `urlDrapeau`, `chargerDrapeaux`, `dessinerDrapeau` (film). `ZoomInvites.tourner` : phase `tour`, marqueurs `pitchAlignment/rotationAlignment: viewport`, taille et zIndex par la profondeur à chaque image ; `passer()` pendant le tour : la plongée. Serveur : repère `tour` gardé, empreinte `format: 4`. Pas de tour dans `ZoomsPlats`. Jamais essayé sur la vraie installation.

> **État (18/12/2026) — 1.24.2** : faisceaux élargis aux vraies couleurs (`dessinCarte.faisceau` : ruban de bandes jointives `source-over` sur liseré sombre, halo unique `lighter`, option `k` = échelle d'écran passée par `sceneFaisceaux`, `Math.max(0.6, min(1.6, L / 1440))` ; arrivés 4,5 px à 0,75) ; `rvb` du noir → 105 ; empreinte du film `format: 3`. Jamais essayé sur la vraie installation.

> **État (18/12/2026) — 1.24.1** : prêt pour Immich 4 (3.4.3 et 4.0.0). `immich.envoyer_image(cfg, chemin, type_mime, quand)` n'envoie plus `deviceAssetId` ni `deviceId` (paramètre `identifiant` retiré ; seul appelant : `main.py`, envoi des photos). Doublon = statut « duplicate » rendu par Immich (contenu) + `immich_id` gardé en base. Aucune recherche `search/metadata` ni `nextPage` dans l'appli. Test `test_envoi_sans_identifiant_d_appareil`. Jamais essayé sur la vraie installation.

> **État (18/12/2026) — 1.24.0** : vue de la France entre les faisceaux et les zooms (demande de Julien). `ouverture.js` : `FONDU_FRANCE` (1 s), `VUE_FRANCE` (3 s), `cameraFrance(cadre, L)` (caméra MapLibre au cadre exact de la carte embarquée), `allumagePoints`, `eclatPoint` ; `FONDU_ENTREE` = alias ; `planFilm(…, camFrance)` rend `france` {debut, fin, points}. `ZoomInvites` : props `cadreFrance`, `onfrance` ; phase `france` (`voirLaFrance` : jumpTo, `calme(1500)`, `onfrance`, fondu, points `[data-point-adresse]` en marqueurs, `eteindrePoints` au premier vol ou à la convergence ; le dessin animé est dans un enfant : MapLibre place le marqueur par son `transform`). `OuvertureSoiree` : `voile` ('plein' → 'fondu' → '') garde `CarteFaisceaux` au-dessus jusqu'à `onfrance` (garde 6 s), `data-voile`. `ZoomsPlats` : `vueFrance` avant les zooms. `Tournage` : carte posée et plan sur `cameraFrance`, points dans `composer`. `dessinCarte.pointAdresse`. Serveur : empreinte du film `format: 2` (films déjà tournés à refaire). Jamais essayé sur la vraie installation.

> **État (13/12/2026) — 1.23.0** : contrat 4, « À traiter » lu par l'Anneau (`maison.py` 0.12.0). Serveur : `_tuiles_a_traiter()` et `A_TRAITER` (`main.py`, après `monter_services`), une tuile `a-cloturer` « Soirées à clôturer » = `a_traiter()["nombre"]` (même calcul que l'écran) ; `A_TRAITER.oublier()` par un middleware après tout geste d'écriture réussi sur `/api/`. Interface : `AllerALaTuile` dans `pages/ATraiter.svelte`, `id="a-cloturer"` sur la liste « À clôturer », routeur de `App.svelte` coupé au « ? ». Tests : `test_a_traiter_123.py`, `test_ecrans_a_traiter_123.py`. Jamais essayé sur la vraie installation.

> **1.22.1 (12 décembre 2026)** : logo, bannière et poster de plus de 512 Ko rangés en WebP 2400 px (les déjà déposés ne changent pas) ; garde du socle 0.12.5, une adresse `/api`, `/ha`, `/externe` inconnue répond 404 (audit « 20 signes »). Jamais essayé sur la vraie installation.

## Où on en est

- **1.34.0 (21/12/2026)** : voir l'état ci-dessus (écran Inviter : message pour tous, billet nominatif, IA du PC facultative). Jamais essayé sur la vraie installation.

- **1.33.3 (21/12/2026)** : voir l'état ci-dessus (générique, titre sur trois lignes, plaque sous un logo détouré). Films à refaire. Jamais essayé sur la vraie installation.

- **1.33.2 (21/12/2026)** : « Préparer / Refaire la vidéo » dit pourquoi il ne peut pas tourner (page en http, navigateur sans WebCodecs, pas de fond de carte) ; bouton du socle 0.17.8. Jamais essayé sur la vraie installation.

- **1.22.0 (12/12/2026)** : `docs/ajout-1.22.0.md`. Film de l'ouverture tourné sur le PC. Serveur, section « 1.22 » de
  `main.py` : `empreinte_film`, `_etat_film`, `FILM_MAX`, `_dossier_films` (`<données>/films`), routes
  `PUT/GET/DELETE …/ouverture/film` ; `_donnees_ouverture` rend `empreinte` et `film` ; `_medias_ouverture` rend
  `son_carte_version`. Interface : `pages/FilmOuverture.svelte` (dans `Soiree.svelte`, brouillon et ouverte),
  `lib/Tournage.svelte` (WebCodecs + `webm-muxer` ; réglage d'essai `window.__DOUZE_POINTS_TOURNAGE` = largeur,
  hauteur, fps, debit), `lib/sceneFaisceaux.js` (sorti de `CarteFaisceaux`), `lib/dessinPhotos.js`, `ouverture.js`
  (`vol`, `planFilm`, `cameraA`, `repereSuivant`, `etapeDuFilm`), `OuvertureSoiree` (`film`, `lancerFilm`,
  `sauterFilm`, `repliDirect`, `data-zooms-mode="film"`), `generique.js` (`prendre(version, adresse)`, `courant()`).
  Le film garde les photos connues au tournage (pas celles prises à l'arrivée). **Jamais essayé sur la vraie
  installation.** Bac à sable pas mis à jour. Prochaine : 1.23 calage du suspense des lumières. Reste ouvert : en
  direct (sans film), les cartes restent mal préchargées sur les vraies tuiles.

- **1.21.2 (11/12/2026, soir)** : `SONS` et `lib/sons.js` sans `carillon` ni `tous_la` (FABRIQUES, CALAGE, NOMS) ;
  `Accueil.svelte` : `essayerOuverture()` (appelé par `surveiller` et par `suivant` quand le dernier sachet finit),
  `soireeOuverte` ; bannière en `object-fit: contain` (Fiche, Invite).

- **1.21.1 (11/12/2026, soir)** : retours de l'essai. `OuvertureSoiree` : vidéo accrochée par l'action `accrocher`
  (avant : jamais dans la page) ; `ZoomInvites` monté dès le début dans `.calque.cache` (prop `actif` à l'étape des
  zooms), `prechauffer()` sur `vuesAPrechauffer` (`ouverture.js`, avec `capDuLieu`, `PLONGEE`), `demarrer()` attend le
  préchauffage 1,5 s au plus ; `plonger()` (flyTo sur chez nous, puis `.fondu`) ; `ZoomsPlats` : phase `plongee` ;
  `.entree-douze` (zoom fondu du 12). Tests : `test_generique_visible_a_l_ecran`, `data-prechauffe`, phase `plongee`.

- **1.21.0 (11/12/2026)** : `docs/ajout-1.21.0.md`. Ouverture « tout le monde est là » + sons au même niveau.
  Serveur, section « 1.21 » de `main.py` : `OUVERTURE_ETAPES`, `OUVERTURE_GESTES` (etape, tout, rejouer),
  `_ouverture` (état en mémoire : version, etape, saut, geste), `grouper_lieux` (même point = même adresse ; tri du plus
  loin au plus proche de `chez_moi` ; un invité au point de chez nous compte sans lieu), `_pays_de_la_soiree`
  (`lumieres.drapeau`), `_donnees_ouverture`, routes `GET …/ouverture`, `POST …/ouverture/lancer` (colonne
  `soiree.ouverture_le`), `POST …/ouverture/etape`, `GET /api/ouverture/essai`, vidéos (`VIDEOS`, `VIDEO_MAX`,
  `_type_video`, envoi en flux), action télé `ouverture`, `_tele_etat` rend `ouverture`, fiche `cartes`
  (`Config.tuiles` ← `DOUZE_POINTS_TUILES`). `carnet.py` : `_lieu`, `moi()`. Sons : `app/sons.py` (`niveler`,
  `niveler_anciens`, `mesure_i`) ; `son_deposer` passe par `niveau.niveler` (sauté si ffmpeg absent :
  `niveau.disponible`), `_original_son`, `nivele` dans `/api/sons`. Interface : `lib/OuvertureSoiree.svelte` (étapes,
  `commande` = `etat.ouverture` de l'écran télé, `passerEtape`/`passerTout`), `CarteFaisceaux`, `ZoomInvites`
  (MapLibre ; conteneur à taille écrite en dur : MapLibre pose `position: relative`), `ZoomsPlats`, `PhotoGroupe`,
  `dessinCarte.js`, `ouverture.js` (+ `ouverture.test.mjs`), `generique.js`, `monde.json`
  (`scripts/fabriquer_monde.mjs`) ; `Accueil.svelte` (`lancerOuverture`, `jouerOuverture`, `$effect` sur
  `ouvertureTele`), `Tele.svelte` (`ouvertureTele`), `Lancement.svelte` (`generique.amorcer`), `Telecommande.svelte`,
  `Reglages.svelte`. `sons.js` : `carte` (BOUCLES + `SANS_FABRIQUE`, non répété), `CALAGE` + `limiter`,
  `rendreHorsLigne` ; `scripts/mesurer_sons.py`. Connexion passe en tuiles (4 services). CI : ffmpeg installé.
  **Jamais essayé sur la vraie installation.** Bac à sable pas mis à jour. Prochaine : 1.22 calage du suspense des
  lumières. Reste ouvert : l'aperçu de la télécommande ne montre que le nom de l'étape (pas la carte) ; tuiles qui
  échouent après le chargement du style : carte vide sous les photos (pas de repli).

- **1.20.0 (06/12/2026)** : `docs/ajout-1.20.0.md`. Écran télé et télécommande. Serveur, section « 1.20 » de
  `main.py` : `ETAT["tele"]`, `_tele`, `_tele_changer`, `_tele_etat` (projecteurs → accueil après `PROJECTEURS_S`,
  recalage sur la soirée : dévoilement ou veille, `connecte` d'après `maitre` + `vu`, `horloge_tele` monotone), `GET`/`POST /api/tele` (`ACTIONS_TELE`,
  `ETATS_DE_L_ECRAN`), `_signaler_soiree` (+ appels dans `soiree_ouvrir`, `demarrer`, `allumer`), `_en_fond` (remplacé dans les tests).
  Interface : `pages/Tele.svelte` (route `#/tele` dans `App.svelte`, `?apercu=1` = `sons.taire()` +
  `api.passerEnLectureSeule()`), `pages/Telecommande.svelte`, prop `tele` dans `Lancement`, `Accueil`, `Devoilement`
  ('ecran' | 'apercu'), `EcranJumeaux` ; `Soiree.svelte` : `teleAllumee`, `versLaTele`, bouton `[data-ouvrir-telecommande]`.
  Home Assistant (coffre) : `salon_medias.yaml` v2.5, `douze_points_lumieres.yaml` v1.5 (message « soiree »).
  **Jamais essayé sur la vraie installation** (Miracast, plein écran, Wake Lock, pause de la garde). Bac à sable pas
  mis à jour. Prochaine : 1.21.0 normalisation des sons (dossier `claude/douze-points-1.19.0-dossier.md` du projet,
  renuméroté 1.21.0, pas lancé). Dette : suite complète parfois rouge sur 4 tests d'écran de `test_ecrans.py` quand
  la machine est chargée (verts seuls et en suite complète relancée, 06/12/2026).

- **1.19.0 (06/12/2026)** : `docs/ajout-1.19.0.md`. `lib/Sachet.svelte` refait (props `cibles` { id: { x, y, l, r } }
  par rapport au centre de l'écran, `onpose(ids)` à 86,6 %, `[data-bienvenue]`, plus de `[data-fin]`) ;
  `lib/AlbumPanini.svelte` (`gens`, `colles`, `pose`, `bind:cases`, `data-case`, `data-r`, snippet `droite`) ;
  `Accueil.svelte` : `album` passe à vrai à la première arrivée, `suivant` async (`lancement`, `tick`, `mesurer`),
  `poser`, arrivée = `g.arrive`. `invite/QuiEsTu.svelte` + `arriver` dans `Invite.svelte`. Serveur : colonnes
  `participation.carte_le`, `photo.arrivee` ; `invite_arrivee`, `invite_portrait`, `_reponse_portrait`,
  `_recevoir_photo`, `TAG_ARRIVEE`. Prochaine : 1.20.0 normalisation des sons (dossier
  `claude/douze-points-1.19.0-dossier.md` du projet, renuméroté 1.20.0, pas lancé). Bac à sable pas mis à jour.

- **1.18.0 (05/12/2026)** : `docs/ajout-1.18.0.md`. Section « 1.18 : modifier une soirée » de `main.py` (`MODIFIABLE`,
  `soiree_modifier`, `chanson_ajouter`, `chanson_notes`, `chanson_retirer`, `soiree_ordre`, `_renumeroter`) ; colonne
  `participation.chanson_ajoutee` (remise à 0 par `invite_envoyer`, rendue par `_ma_copie`). `pages/ModifierSoiree.svelte`,
  crayon dans `Soiree.svelte`, bandeau `[data-chanson-ajoutee]` dans `invite/Invite.svelte`, `api.del`.
  Dette : `test_une_soiree_entiere` parfois rouge au compte à rebours du dernier vote (cascade sur les suivants).
- **1.17.0 (05/12/2026)** : `docs/ajout-1.17.0.md`. `Sachet.svelte` prop `qr` (bloc `.qr-arrivee` frère du voile,
  `qrCasse`) ; `Accueil.svelte` : `la` et `presents` comptent `papier`. `Soiree.svelte` : snippet `formulaireAjout`
  (avant et pendant la soirée), `marquerPapier`, `aPapier`, `papiersARecopier`. Serveur : `attendu_ajouter`
  (`POST …/attendus/{invite_id}`), `papier` (`POST …/papier`), colonne `participation.papier`, `_participants.papier`,
  page invités sans les papiers, `invite_prenom` 409, `/forcer` → `papier`. `PromptListe.svelte` prop `emission`.
  (La « modification de soirée » demandée le même soir est faite en 1.18.0.)
- **1.16.1 (05/12/2026)** : `lib/Sachet.svelte` passe à 13 s (découpage de la vidéo de référence, commentaire en tête,
  `@keyframes` en % de 13 s : 1 % = 130 ms), prop `titre` (écran de fin `[data-fin]`), `.carte.jury` = or (variables
  `--cadre`, `--fond`, `--dos`, `--encre`, `--pastille`, `--halo`), argent par défaut, `data-role`. `Accueil.svelte` :
  `annoncer` regroupe tout ce qui attend dans le dernier sachet en file. `sons.js` : `FABRIQUES.ouverture` sur 13 s.
  `main.py` : `_essai_immich` et la fiche Immich vident `PORTRAITS`. Dossier en attente : `claude/douze-points-1.17.0-dossier.md`
  (normalisation des sons, pas encore lancée).
- **1.16.0 (05/12/2026)** : ouverture du sachet à chaque arrivée (`docs/ajout-1.16.0.md`).
  - `lib/Sachet.svelte` (cartes `{ id, prenom, jury, portrait }`, `onfini`, `forcerSon`) : `.carte` = opacité et
    montée, `.tourne` = retournement (une opacité sur l'élément en 3D l'aplatit). Joue `sons.jouer('ouverture')`.
  - `Accueil.svelte` : `sonsDesArrivees` → `annoncer` (groupes de 12 au plus, `file`, `courant`, `suivant`) ;
    `tousLaAttend` ; le mode d'emploi attend `!courant && !file.length`. `Reglages.svelte` : « Essayer l'arrivée ».
  - Serveur, section « 1.16 » de `main.py` : `PORTRAITS`, `_portrait_de`, `portrait_invite` ; `immich.portrait`,
    `PERMISSIONS_PORTRAITS`, `sans_portraits` dans `verifier` ; `carnet.personnes` garde `immich_id`, retiré de
    `/api/carnet/personnes`. `SONS` += `ouverture`.
  - À faire par Julien : `person.read` sur la clé Immich de Douze points ; carnet 3.8.0 déployé ; déposer son extrait
    dans Réglages › Sons › Ouverture du sachet. **Jamais essayé sur la vraie installation.** Bac à sable pas mis à jour.
- **1.15.0 (04/12/2026)** : lumières du salon pendant le dévoilement (`docs/ajout-1.15.0.md`).
  - `app/lumieres.py` : `drapeau(code)` (table `app/drapeaux.json`, repli `REPLI`), `totaux_au_pas`, `leader_au_pas`
    (même tri que `Devoilement.svelte` ; podium = `classement[0]`), `scene(d, code_de, compte_ms, maintenant)`,
    `Lumieres` (signaler sous verrou, version, `debut_ts` en mémoire, `oublier`, un seul fil, file de longueur 1,
    `envois` sans adresse, `attendre` pour les tests).
  - `main.py`, section « 1.15 » : `LUMIERES`, `_signaler_lumieres(s, d)` (GET `/devoilement`, `/invite/…/devoilement`),
    `_signaler_lumieres_soiree(id)` (après `devoiler` et `POST /pas`) ; réglage `lumieres_salon` ; fiche Connexion
    `home-assistant` (`_essai_home_assistant`).
  - Côté Home Assistant : package privé `douze_points_lumieres.yaml` (coffre). Contrat 1 : ne changer un champ qu'en
    passant au contrat 2 des deux côtés.
  - **Jamais essayé sur la vraie installation.** À faire : répétition de bout en bout (une soirée du Bac à sable contre
    la vraie Home Assistant, en automatique, écran verrouillé une fois) ; 1.16 : jalon du dernier point envoyé par la
    télé, après mesure. Bac à sable pas mis à jour.
- **1.14.0 (22/11/2026)** : `faits` (pays dont le public est passé) dans `Devoilement.svelte` et `Spectacle.svelte`
  (classe `fait` sur le total, rond rose) ; `points.TRANCHES` en liens de parenté (Jumeaux, Frères ou sœurs, Cousins,
  Cousins éloignés). **Jamais essayé sur la vraie installation.**
- **1.13.1 (22/11/2026)** : `image_deposer` accepte le HEIC (`_format_photo`, conversion `ecran.vignette` en JPEG,
  `ecran.COTE_IMAGE`) ; `Images.svelte` (accept, extension .heic au glisser-déposer). `Soiree.svelte` : `basculer`
  optimiste, `fileAttendus` (envois en file, `demarrer` l'attend). GET soirées, soirée, invités en `lecture()`.
  `lire_collage` : ordre de passage en tête de ligne (rangement si complet et sans doublon). **Jamais essayé sur la
  vraie installation.**
- **1.13.0 (22/11/2026)** : « ? » du collage (`pages/PromptListe.svelte`, monté dans `Soiree.svelte` avec
  l'intitulé en `children`) ; `lire_collage` lit jury, public, rang (`_nombre_colle`), saute l'en-tête et les « ``` » ;
  `chansons_remplacer` les écrit dans `officiel_*`. Tests : `tests/test_collage_113.py`. **Jamais essayé sur la vraie
  installation.** Bac à sable pas mis à jour.
- **1.12.0 (22/11/2026)** : notre pays, sans points (`docs/ajout-1.12.0.md`).
  - Réglage `notre_pays` (FR par défaut, vide = aucun). `main.py`, section « 1.12 » : `CODES_PAYS`
    (`app/pays_codes.json`, refait par `python tools/pays_codes.py` après toute modification de `lib/pays.js`),
    `code_de`, `exclues(s, chansons)` (réglage avant le dévoilement, colonne `chanson.hors_points` ensuite),
    `_avec_marque`, `_notre_pays_bilan`. `devoiler` pose `hors_points` et appelle `points_du_classement(ordre, hors)`.
    `_devoilement` : `classement` sans notre pays, `notre_pays` ; `_marche` ne l'appelle pas et dit `notre_pays` ;
    `_duree_pas` : podium + `NOTRE_PAYS_S`. `_fiche` / `_resultat` : comparaisons avec `resultat.sans_exclues` et
    `points.rerang`. Contrat du journal : `chansons[].hors_points`, `notre_pays` (exemples refaits).
  - Interface : `lib/NotrePays.svelte` ; `pointsDuClassement` (`lib/pays.js`) dans `invite/Invite.svelte` et
    `invite/SaisieGrille.svelte` ; `Devoilement.svelte` (`d.notres`, `vueNotre` au bout de `duree_podium`) ;
    `Spectacle.svelte` (`n.notres`) ; `Fiche.svelte` (`rangSansNous`) ; `Reglages.svelte` (section Notre pays) ;
    `Grille.svelte`, `Soiree.svelte`, `VraisVotes.svelte`.
  - **Jamais essayé sur la vraie installation.** Bac à sable pas mis à jour (choix de Julien : plus tard).

- **1.11.0 (20/11/2026)** : `docs/ajout-1.11.0.md`, `docs/conseil-1.11.0.md`.
  - Sons de la télé : `lib/sons.js` (seul module audio ; `installer()` dans `App.svelte`, `regler()` sur chaque écran
    de la télé, `jouer`, `boucle`/`arreter`, `enchainer`, `ecouterSon`, `decoder` ; `window.__DOUZE_POINTS_SONS` note
    les sons demandés pour les tests). **Ne jamais l'importer depuis `src/invite/`** (`tests/test_sons_invite_111.py`
    parcourt les imports). `lib/BoutonSon.svelte` (haut-parleur, « Activer le son ») dans `Accueil` et `Devoilement`.
  - Serveur (`main.py`, section « 1.11 ») : `SONS`, `SON_MAX`, `_type_son`, routes `/api/sons…`, fichiers dans
    `<données>/sons/` ; réglages `sons`, `volume_sons`.
  - Compte à rebours : `COMPTE_REBOURS` (6 s) dans `duree_revelation` ; `_pas_auto` rend `auto.ecoule_ms` (temps passé
    dans le pas effectif) ; `POST /pas` ignore `suivant` sans `depuis` pendant le compte. `lib/CompteRebours.svelte`
    monté par `Devoilement` (`aller(n, ecoule)`, `compte`, `finCompte`, voile) ; `Spectacle` : `regardezTele`,
    `compte_ms`, remontée en `revelation_ms - compte_ms`.
  - Classement du téléphone : `HAUTEUR = 72`, `feuille` (id de la chanson montrée) dans `invite/Invite.svelte`.
  - **Jamais essayé sur la vraie installation** : aucun son entendu sur une vraie télé (ni en recopie AirPlay, ni le
    bouton silencieux de l'iPhone, ni un fichier mp3/m4a de l'hôte lu par Safari), le compte à rebours sur la télé,
    la feuille du commentaire sous un vrai doigt. La fanfare est écrite de mémoire : à écouter. Bac à sable pas mis à
    jour ici.

- **1.10.3 (20/11/2026)** : petit écran en paysage. `Accueil.svelte` : barre des boutons sortie du flux fixe (elle a sa place sous la grille), QR code `height: min(50vh, 70vw); max-height: 100%` dans une rangée `minmax(0,1fr)`. `ModeEmploi.svelte` : `.tel` à l'échelle (`--l`, `font-size: calc(var(--l) / 24)`, tout en em, rangées du classement en 1,9 em). Test : fin du bloc « mode d'emploi » de `test_une_soiree_entiere` (paysage). **Jamais essayé sur la vraie installation.**
- **1.10.2 (20/11/2026)** : copies communes du socle 0.11.1 (titre « Pour le relier » quand le réglage est dans l'appli).
- **1.10.1 (20/11/2026)** : copies communes du socle 0.11.0 (guide facultatif des fiches).
- **1.10.0 (20/11/2026)** : fiches « Connexion » communes (contrat 3, socle 0.10.0) : `SERVICES` dans `main.py` (section « fiches Connexion »), `maison.monter_services` après la garde, écran `$lib/services/Services.svelte` (commun, signé : ne pas le retoucher ici). Ancienne `/api/services` à retirer en 1.11.0. **Jamais essayé sur la vraie installation.**
- **1.9.0 (20/11/2026)** : `docs/ajout-1.9.0.md`, `docs/conseil-1.9.0.md`.
  - Réglages (`REGLAGES_DEFAUTS`, `DUREES`, `reglages.json`) : `devoilement_auto`, `duree_*`. Changer de mode remet
    `pas_le` des dévoilements en cours.
  - `_duree_pas`, `duree_revelation(nb)`, `_pas_auto` (toutes les étapes, `auto.terminer` après le podium, `auto.mode`),
    `/regard` termine le dévoilement quand le podium a eu son temps, `POST /pas` `suivant` + `depuis`, `devoiler` lance
    l'horloge. `terminer` idempotent, sans carnet.
  - Clôture : `soiree.cloturee_le`, `chanson.officiel_rang`, `chanson.officiel_qualifie`, `journal_soiree`, `GET
    /api/a-traiter`, `POST /api/soirees/<id>/cloturer`, `_resultat()` (contrat `resultat.VERSION_CONTRAT` = 1),
    `_figer_images` (`/data/journaux/<soirée>/<version>/`), routes `/externe/soirees…` (`_porte_externe`). Contrat :
    `docs/journal-exemple*.json`, refaits par `python tools/journal_exemple.py` (un test compare les clés).
  - Photo apéro : `PUT /api/soirees/<id>/apero`, sorte d'image `apero`, ligne `photo` (participation 0, `apero=1`),
    tag « Apéro ». `ecran.vignette(…, cote)`.
  - Interface : `pages/ATraiter.svelte` (entrée « À traiter » dans `App.svelte`, pastille), `Reglages.svelte` (section
    Dévoilement), `Images.svelte` (photo apéro), `Fiche.svelte` (écarts, palmarès), `lib/dernier.js` (`echelle`,
    `dureePlan`, `notesExemple`), `DernierVote` (`maxMs`, `onfini`), `Devoilement` (réglages, `finRevelation`, fin
    auto du podium, « Suite dans N s »), `Spectacle` (`revelation_ms`), `EcranJumeaux` (`dureeSelfie`),
    `invite/Invite.svelte` (notation 6b : `voisins`, snippet `voisine`), `lib/ModeEmploi.svelte` + `Accueil.svelte`.
  - **Jamais essayé sur la vraie installation** : tout. Bac à sable pas mis à jour (choix de Julien ; il a la 1.7.1).
    Gazette 0.28.0 (le magazine) se construit sur le contrat `docs/journal-exemple.json`.
- **1.8.0 (20/11/2026)** : `docs/ajout-1.8.0.md`, `docs/conseil-1.8.0.md`.
  - Serveur (`main.py`, section « 1.8 ») : `horloge()` (remplacée en test), `_pas_auto(s, marche, t)` → pas effectif +
    `auto {actif, pause, prochain_dans, duree}` (dans `_devoilement`), `POST /pas` par actions, `POST /regard`
    (`vu_le`, `GARDE_REGIE` 4 s), colonnes `soiree.pas_le`, `pause_auto`, `vu_le`. `invite_devoilement` rend `auto` et,
    au dernier pas, `gagnant`. `base.lecture()` pour `devoilement`, `invite_devoilement`, `invite_etat`, `jumeaux_regie`,
    `photo_ecran` (ne jamais écrire dedans).
  - Selfies : `app/ecran.py` (`vignette`, Pillow + pillow-heif), colonne `photo.ecran`, `_jumeaux` rend `photo`,
    `GET /api/soirees/<id>/photos/<id>`, `_effacer_vignettes` à l'archivage, `nettoyer_photos` les connaît.
  - Interface : `lib/dernier.js` (`colonnes`, `caseDe`, `placesAutres`, `avance`, `dureeEntree`), `lib/DernierVote.svelte`
    (phase d'entrée, drapeaux seuls, deux colonnes, avance, égalité, `gagnant`), `pages/Devoilement.svelte` (`agir`,
    `appliquer`, `relire` à l'échéance, regard, Wake Lock, barre de temps, Pause, bouton des jumeaux sous le podium),
    `invite/Spectacle.svelte` (actions, regard et Wake Lock pour l'hôte), `pages/EcranJumeaux.svelte` (file, en grand
    6 s, carte), `invite/SaisieGrille.svelte` (branché dans `Invite.svelte` en mode saisie, `passer()`).
  - **Jamais essayé sur la vraie installation** : le défilement sur la télé en recopie AirPlay, le Wake Lock sur l'iPhone
    de l'hôte, un vrai selfie d'iPhone (HEIC ou JPEG) sur la télé, la saisie sur iPhone. Bac à sable pas encore mis à
    jour (choix de Julien : plus tard ; Douze points 1.8.0, commit à reporter dans `applis.yaml`).
  - Plus tard (conseil) : Home Assistant au changement de pays et au vainqueur, générique de fin des selfies, selfies
    dans Gazette et carnet, avance gardée en base, rejouer une soirée en accéléré dans le Bac à sable (`horloge`).
- **1.7.1 (20/11/2026)** : `app/base.py`, `base()` en `BEGIN IMMEDIATE` (`isolation_level = None`, `COMMIT` / `ROLLBACK` à la main), `ATTENTE = 30` s. Corrige les 500 « database is locked » (plusieurs téléphones qui écrivent). Tests : `tests/test_verrou_171.py`. **Jamais essayé sur la vraie installation** (vu dans le Bac à sable seulement). À venir : 1.8.0 (public automatique, pays en lice, photo du duo à l'écran, bouton des jumeaux sous le podium, saisie de grille directe), visuels validés le 20/11/2026.
- **1.7.0 (19/11/2026)** : animation du dernier vote du public (`lib/dernier.js` pur et testé par node, `lib/DernierVote.svelte`) montée au dernier pas du public par `pages/Devoilement.svelte` (télé, `dernierPas`, `animerDernier` posé dans `aller()` quand on vient du pas d'avant, totaux = `cumul(pas)`) et `invite/Spectacle.svelte` (téléphone, `animerDernier` posé dans `lire()` quand ce téléphone a vu le pas d'avant). Rythme réel `RYTHME` ; tests d'écran accélérés par `window.__DOUZE_POINTS_RYTHME`. **Jamais essayé sur la vraie installation** : la télé en recopie AirPlay (fluidité), de vrais iPhone.
- **1.6.2 (19/11/2026)** : `invite/Jumeaux.svelte` reçoit `photos` ; le jumeau s'affiche toujours (`Invite.svelte`), « Immortaliser » seulement si Immich est réglé. Test dans `test_ecrans.py`.
- **1.6.1 (19/11/2026)** : points du public appelés de la chanson la plus mal placée par le jury à la mieux placée (`main._marche`, avant : points du public croissants). Sans jury : points reçus croissants. Tests dans `tests/test_devoilement_telephones.py`. `pages/EcranJumeaux.svelte` : prénoms l'un sous l'autre, jamais coupés (capture de Julien).
- **1.6.0 (19/11/2026)** : jumeaux de vote et photos de la soirée vers Immich (`docs/ajout-1.6.0.md`, conseil `docs/conseil-1.6.0.md`). `app/points.py` : `jumeaux`, `duos`, `tranche` (purs). `app/immich.py` : un appel par fonction, `CLIENT` remplacé par un faux Immich dans les tests. `main.py`, section « 1.6 » : `_jumeaux` (participants qui ont des points), `invite_photo` (corps brut écrit au fil de l'eau, `X-Duo`), `envoyer_photos` (verrou, étapes `immich_id` → `dans_album` → `decrite` → `taguee`), `_boucle_immich` (tâche `envoi-immich`, 600 s), `nettoyer_photos` (démarrage), `GET /api/soirees/<id>/jumeaux`, `POST /api/photos/envoyer` ; `etat.photos`, `resultats.jumeaux`, carnet `donnees.jumeau` / `donnees.album`. Interface : `invite/Photo.svelte` (XHR, sans `capture` + `multiple` ; `capture="user"` pour Immortaliser), `invite/Jumeaux.svelte`, `pages/EcranJumeaux.svelte` (après « Terminer »), section de la Fiche. Rien sur l'appareil connecté à la régie. Tests : `tests/test_photos_16.py`, `test_ecrans.py` (photo, jumeau, immortalisés). **Jamais essayé sur la vraie installation** : voir « Essais à faire sur place ».
- **1.5.0 (19/11/2026)** : la soirée dévoilée part à carnet 3.1. `main.py`, section « 1.5 » : `ENVOYER_CARNET` (= `carnet.envoyer`, remplacé dans les tests), `_corps_soiree` (d'après `_fiche` : moyenne, classement = rang du groupe de la chanson n° 1 de l'invité, top3, remarques (commentaires, 5 au plus, triés par points donnés puis note) ; identifiant `invite.personne_id`, sinon retrouvé par `carnet_id` dans la liste de carnet), `envoyer_soiree` (appelé par `terminer`), table `envoi_carnet` (nouvel essai, `renvoyer_a_carnet`, `_boucle_carnet` toutes les 10 min), route `POST /api/carnet/envoyer`. `invite_ajouter` garde `personne_id`. Interface : `#/soiree/<id>` (App.svelte, Soiree.svelte), bloc « Envoi vers carnet » (Réglages). Tests : `tests/test_carnet_15.py`. Jamais essayé sur la vraie installation.

- **1.4.0 (18/11/2026)** : santé des tâches de fond (socle 0.9.0, `app/maison.py` recopié, ne pas le modifier). `main.cycle` lance `maison.planifier_copie("douze-points", [base.fichier(data)], <data>/copies, "01:20")` (tâche asyncio annulée à l'arrêt) ; aucune autre tâche déclarée (pas de boucle de fond ni de tâche longue). `/health` fusionne `maison.sante(request, jeton_commun=maison.jetons(), session_ok=...)`. Un seul worker uvicorn (registre en mémoire). Tests : `tests/test_sante_taches.py` ; `test_sante_inchangee` et `test_sante_publique_sans_aucun_nom` relisent les anciens champs et acceptent les nouveaux. **Jamais essayé sur la vraie installation** (ni la copie de nuit, ni la remise en place d'une copie).
- **1.3.0 (17/11/2026)** : écarts et affinités (fiche + téléphones après le dévoilement), grille papier à imprimer, « Saisir sa grille » par l'hôte, correction d'un libellé soirée ouverte. Voir CHANGELOG et `docs/dossier.md` (Ajouts de la 1.3.0).
  - `app/points.py` : `affinites()` (pur, testé seul) ; `app/main.py` : `_fiche` → `affinites`, `invite_resultats` → `affinites`, `POST /api/soirees/<id>/saisie`, `chanson_corriger` (pays vide 422, chanson inconnue 404).
  - Frontend : `lib/Affinites.svelte`, `pages/Grille.svelte`, `pages/Soiree.svelte` (boutons Grille papier, Saisir sa grille, crayon des libellés), `invite/Invite.svelte` (mode saisie : `sessionStorage`, bandeau « Grille papier de … »).
  - **Jamais essayé sur la vraie installation** : impression réelle de la grille, ouverture de l'onglet de saisie sur iPhone (Safari et les fenêtres ouvertes par une page), affinités avec de vraies notes.
- **1.2.0 (16/11/2026)** : réglages dans l'appli, sauvegarde et restauration ; anciens noms retirés. Module `app/maison.py` au contrat 2 (copie du socle, ne pas le modifier ici).
  - `app/config.py` : `maison.mot_de_passe()` seul (« MAISON_PASSWORD est absent ou trop court… »), `carnet_jeton = maison.jeton_a_envoyer()` seul. Plus de champs `adresse` ni `ha_webhook` dans `Config`.
  - `app/main.py`, bloc « réglages d'usage (1.2) » : `pas_note` reste dans la table `reglage` ; `ha_webhook` est dans `/data/reglages.json` (`maison.Reglages`, repris une fois de `DOUZE_POINTS_HA_WEBHOOK`, ligne `reglage_repris` au journal avec le nom de la variable, jamais la valeur). `GET/PUT /api/reglages` (400 si mauvais type), `GET/POST /api/restaurer` (faux Anneau dans les tests : `main.LIRE_ANNEAU`), `GET /externe/sauvegarde` (jeton commun ; `EXCLUS_SAUVEGARDE = ("ha_webhook",)`).
  - `main.adresse()` : l'annuaire de l'Anneau seul, toujours l'adresse locale ; sans Anneau : pas de QR code (409, message `SANS_ADRESSE`).
  - `frontend/src/pages/Reglages.svelte` : sections « Notification Home Assistant » et « Restaurer les réglages ».
  - Tests : `tests/test_reglages.py`, `tests/test_maison.py`, écran `test_reglages_webhook_et_restaurer` (PC et iPhone).
  - **Déploiement en deux temps** : d'abord la nouvelle image avec la stack actuelle (les réglages sont repris des anciennes variables au premier démarrage), vérifier Réglages, puis la nouvelle stack sans les anciennes lignes (`DOUZE_POINTS_PASSWORD`, `DOUZE_POINTS_CARNET_JETON`, `DOUZE_POINTS_ADRESSE`, `DOUZE_POINTS_HA_WEBHOOK`). Attention : la 1.2 ne lit plus `DOUZE_POINTS_PASSWORD` ni `DOUZE_POINTS_CARNET_JETON` : `MAISON_PASSWORD` et `MAISON_JETON` doivent être dans la stack avant la nouvelle image, et la tuile « Douze points » de l'Anneau doit avoir son adresse locale, sinon pas de QR code.
  - **Jamais essayé sur la vraie installation** (ni la reprise, ni la collecte par l'Anneau, ni la restauration).
- **1.1.0 (16/11/2026)** : variables communes (module `app/maison.py`, copie du socle 0.5.0 : ne pas le modifier ici, `python tools/diffuser_maison.py ../douze-points` depuis le socle). `config.charger` lit `MAISON_PASSWORD` (repli `DOUZE_POINTS_PASSWORD`) et le jeton pour carnet par `maison.jeton_a_envoyer("DOUZE_POINTS_CARNET_JETON")` ; `main.adresse()` + `ANNUAIRE` donnent l'adresse des invités (tuile « Douze points », toujours la locale, repli `DOUZE_POINTS_ADRESSE`). Aucune porte ne reçoit de jeton d'une autre appli ; pas de lecture seule. Jamais essayé sur la vraie installation : les nouvelles variables ne sont pas encore dans la stack (tout passe par les anciens noms). Tests : `tests/test_maison.py`.
- Dossier v0.3 (`docs/dossier.md`, avec les décisions prises en codant en fin de fichier), conseil passé (`docs/conseil.md`).
- **Une soirée se joue de bout en bout** : préparer, écran d'accueil et QR code, ouvrir, noter et classer sur les téléphones, envoyer, forcer, dévoiler en paysage, résultats sur les téléphones, archiver, rejouer.
- **Jamais essayé sur la vraie installation**, ni sur un vrai iPhone : tout a été vu dans le navigateur des tests (PC, 390 × 844, 844 × 390). Le glisser au doigt, la recopie d'écran et le partage de l'image depuis Safari en http restent à constater.
- Atlas est à jour (1.6.12) : service dans `data/homelab.yml`, tuile dans `data/anneau-services.yaml`, fiche et flux. **Le déploiement sur le NAS reste à faire par l'hôte** (stack Portainer, adresse locale de la tuile « Douze points » dans services.yaml de l'Anneau). Atlas est à recopier depuis le coffre pour la 1.2 (variables retirées).

## Où est quoi

- `app/points.py` : le calcul seul (classement d'un invité, barème, départage du groupe).
- `app/base.py` : schéma SQLite, sauvegarde de la base (au dévoilement).
- `/data/reglages.json` : réglages d'usage hors base (webhook de Home Assistant).
- `/data/sons/` (1.11) : les fichiers de son de l'hôte (`<nom>.<ext>`, un par son), hors sauvegarde des réglages.
- `frontend/src/lib/sons.js` (1.11) : tous les sons, sur la télé et les Réglages seulement.
- `app/main.py` : la régie sous `/api/…` (mot de passe commun), la porte invité sous `/invite/<jeton>/api/…` (en-tête `X-Telephone` : le jeton personnel du téléphone).
- `frontend/src/pages/` : la régie (`Soiree`, `Accueil`, `Devoilement`) ; `frontend/src/invite/Invite.svelte` : le téléphone des invités ; `main.js` choisit selon l'adresse.
- `tests/test_ecrans.py` : une soirée entière dans un navigateur (`CAPTURES=/un/dossier` garde des captures).
- `app/carnet.py` : lecture de carnet (prénoms et noms), remplacée par un faux dans les tests.
- `frontend/src/pages/Fiche.svelte` : la fiche de la soirée ; `Services.svelte` : l'écran Connexion.
- `tests/test_secret.py` : avant la fin du dévoilement, la porte invité ne rend rien des autres. **Toute nouvelle adresse sous `/invite/` doit y être ajoutée**, sinon le test échoue.

## Prochaine étape

1. Déployée sur le NAS le 16/11/2026 (1.2.0) : mettre la 1.3.0 (tirer `:latest`, redémarrer, aucune variable nouvelle), puis essais sur place (grille imprimée, saisie depuis l'iPhone).
2. Soirée d'essai avec de vrais invités.
3. Notification par Home Assistant quand tous ont envoyé (master doc à relire et compléter).

Fait depuis la 0.3 : concours réglables, ville et titre fabriqué, carnet, jury et public, podium, fiche de la soirée avec vrais votes, suppression.

Petits manques connus : aucun noté (l'ordre du dévoilement reste tiré au sort, choix de l'hôte du 17/11/2026).

## Essais à faire sur place avant la première soirée

- **1.6 (photos)** : créer la clé Immich « douze-points » (permissions dans le README), poser `DOUZE_POINTS_IMMICH_CLE`, Connexion › Vérifier ; sur un iPhone d'invité en http : l'icône 📷 propose Photothèque / Prendre une photo, plusieurs photos partent (format reçu : HEIC ou JPEG, poids) ; « Immortaliser » ouvre bien l'appareil en selfie ; verrouiller l'écran pendant un envoi ; dans Immich : album « AAAA-MM-JJ titre », date des photos, description, tags « Douze points » et « Jumeaux de vote » ; arrêter Immich, envoyer, le redémarrer : la photo arrive au tour suivant ; sur la télé (iPhone de l'hôte recopié) : pas d'icône photo, écran des jumeaux lisible.
- un téléphone qui n'est pas du foyer ouvre l'appli sur le Wi-Fi de la maison ;
- le dévoilement sur l'iPhone en paysage, recopié sur la télé ;
- la notification par Home Assistant.

## Points ouverts

Voir `docs/dossier.md` § 7 : service de notification, logo de l'affiche, source du futur import.

## Échéance

Soirée d'essai avec de vrais invités en février ou mars 2027 ; demi-finales les 11 et 13 mai 2027, finale le 15 mai.
## État (20/12/2026) — 1.33.1 : « Toutes les soirées » en bouton à contour (remarque de Julien), bouton du socle 0.17.3. Jamais essayé sur la vraie installation.

## État (23/11/2026) — 1.14.2 : listes déroulantes lisibles en sombre (`frontend/src/app.css`, bloc « Listes déroulantes (socle 0.12.2) » : `select option, select optgroup` aux couleurs `--popover`). Jamais essayé sur la vraie installation.

## État (22/11/2026) — 1.14.1 : barre d'onglets collée en bas sur iPhone (`App.svelte`, classes du socle 0.12.1 : `fixed inset-x-0 bottom-0 … pb-[calc(0.375rem+env(safe-area-inset-bottom))]`, `md:right-auto md:justify-start`). Jamais essayé sur la vraie installation.

