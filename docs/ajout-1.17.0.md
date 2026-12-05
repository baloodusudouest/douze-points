# Douze points 1.17.0 — QR code pendant l'arrivée, retardataires, grille papier, prompt des demi-finales

Demandes de Julien du 05/12/2026 au soir (choix en boîtes à choix, « go » donné). Dossier complet :
`claude/douze-points-1.17.0-dossier.md` du projet. La normalisation des sons (dossier 1.18.0) n'est pas lancée.

## Ce qui change

- **QR code pendant l'arrivée** : `lib/Sachet.svelte` reçoit `qr` ; le QR des invités est rendu en bas à droite,
  **hors** de l'élément animé `.voile` (bloc frère, aucune animation, opacité ni transformation), min(26 vh, 20 vw),
  fond blanc, « Scanne pour noter ». Les cartes et l'écran de fin laissent ce coin libre. QR qui ne se charge pas
  (adresse des invités inconnue) : le cadre disparaît.
- **Un invité de plus pendant la soirée** (jusqu'au dévoilement) : le formulaire d'ajout (prénom ou carnet) revient
  dans la soirée ouverte. Nouvelle route `POST /api/soirees/{id}/attendus/{invite_id}` qui ajoute **sans jamais
  retirer** : le formulaire passe par elle avant et pendant la soirée. Défaut trouvé par le test d'écran avant la
  livraison : avec la liste complète (`PUT …/attendus`), un ajout pendant la soirée aurait retiré tous ceux qui
  n'avaient pas encore noté (la liste des invités n'était chargée qu'avant la soirée).
- **Grille papier** : colonne `participation.papier`, route `POST /api/soirees/{id}/papier` (brouillon ou ouverte).
  Marqué : retiré de la liste des prénoms des téléphones, prise refusée (409), le téléphone qui le tenait perd la main
  (notes gardées), compté comme arrivé sur l'écran du QR code (sachet). Chez l'hôte : pastilles « Grille papier » avant
  la soirée ; pendant, « Note sur papier » / « Plus de papier » sur la ligne, badge, « Sur papier », « Saisir sa
  grille » en bouton plein, bandeau « Grille papier à recopier : … », mention dans l'aperçu « Forcer le dévoilement »
  (`/forcer` rend `papier`).
- **Prompt de la liste** (`pages/PromptListe.svelte`, prop `emission`) : en demi-finale, seulement les pays en
  compétition, jamais les « Big 5 » ni le pays organisateur (vu le 05/12/2026 : l'IA les avait mis sans votes),
  rang « de cette demi-finale » ; en finale, tous les finalistes, eux compris.

## Tests

`tests/test_papier_117.py` (papier, retardataire, ajout unitaire qui ne retire personne, refus après dévoilement) ;
`tests/test_ecrans.py` : QR (position, taille, immobile, hors animation, chargé, non recouvert, PC et paysage),
`test_papier_et_retardataire_117` (badge, rappel, téléphones, ajout, sachet, prompt de demi-finale) ;
`test_soiree.py` (aperçu « forcer » avec `papier`).

Jamais essayé sur la vraie installation : scan du QR depuis le canapé pendant l'animation en AirPlay, un vrai
retardataire, une vraie grille papier, le nouveau prompt dans une vraie IA.
