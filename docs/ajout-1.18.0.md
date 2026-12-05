# Douze points 1.18.0 — modifier une soirée

Demande de Julien du 05/12/2026 au soir : corriger un oubli (chanson, logo…) sans supprimer et recréer la soirée.
Choix en boîtes à choix ; dossier complet : `claude/douze-points-1.18.0-dossier.md` du projet. La normalisation des
sons passe en 1.19.0 (dossier prêt, pas lancé), le calage du suspense des lumières en 1.20.

## Ce qui change

- Bouton crayon **« Modifier la soirée »** à côté du titre (`pages/ModifierSoiree.svelte`) :
  - **Informations** (concours, émission, ville, année, titre ; titre vide = refait) jusqu'au dévoilement, puis le
    titre seul. `PUT /api/soirees/{id}`.
  - **Chansons** jusqu'au dévoilement : ajouter à sa place (`POST …/chansons/ajouter`, `apres`), retirer avec
    confirmation du nombre de notes effacées (`GET /api/chansons/{id}/notes`, `DELETE /api/chansons/{id}`), monter /
    descendre (`PUT …/ordre`, liste complète exigée : une liste périmée est refusée).
- Soirée ouverte : une chanson ajoutée **rouvre les classements envoyés** (`participation.chanson_ajoutee`, bandeau
  « Une chanson a été ajoutée » sur leur téléphone jusqu'au renvoi ; `tous_envoye_le` remis à vide).
- Retirer : notes et places dans les classements effacées par les clés étrangères, ordre renuméroté, chanson en cours
  oubliée, un invité envoyé sans plus aucune note repasse « en cours ».
- Le sous-titre de la soirée montre la ville. `lib/api.js` : `api.del`.
- Les images se changeaient déjà à tout moment ; le libellé d'une chanson aussi.

## Tests

`tests/test_modifier_118.py` (infos puis titre seul, ajout à sa place, rouverture et renvoi, retrait et notes,
ordre, tout figé après le dévoilement) ; `tests/test_ecrans.py::test_modifier_la_soiree_118` (PC et iPhone, bandeau
sur le téléphone).

Dette connue (pas de cette version) : `test_une_soiree_entiere` échoue parfois au compte à rebours du dernier vote
(attente de 3 s) et fait échouer en cascade les tests d'écran suivants (connexion qui attend « Nouvelle soirée »).

Jamais essayé sur la vraie installation.
