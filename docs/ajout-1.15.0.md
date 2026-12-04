# Ajout de la 1.15.0 — les lumières du salon suivent le dévoilement

Demande de l'hôte du 04/12/2026 : pendant le dévoilement recopié sur la télé, les lumières de la pièce jouent le
dévoilement (drapeau du pays en tête, suspense du dernier vote, vainqueur). Dossier validé en deux portes, après une
revue adverse (16 points) et un conseil (5 avis, relecture croisée). Le dossier complet, avec les noms des lampes,
est dans le coffre privé ; cette page ne garde que ce qui concerne l'appli.

## Choix

- Seulement le dévoilement de Douze points (pas la vraie diffusion du concours : aucun flux de résultats fiable).
- **État complet** (« scène ») à chaque changement, pas une suite d'événements (verdict du conseil) : Home Assistant
  applique la dernière scène reçue ; les pièges d'ordre, de doublon et d'envoi perdu disparaissent.
- Couleurs des drapeaux **dans l'appli** (`app/drapeaux.json` : 1 à 3 couleurs et le sens, vertical ou horizontal ;
  repli rose / bleu / violet pour un pays absent). Blanc adouci (255, 235, 210) ; le noir est gardé (Home Assistant
  éteint la lampe).
- Suspense en durée fixe en 1.15, calé sur le début de la révélation et le compte à rebours de 6 s ; le calage sur le
  dernier point (un « jalon » envoyé par la télé) attend une mesure en répétition (1.16).
- Interrupteur « Lumières du salon » (Réglages › Home Assistant), oui par défaut ; rien ne part sans l'adresse du
  webhook (`DOUZE_POINTS_HA_WEBHOOK` ou Réglages, jamais dans une sauvegarde).

## Contrat 1 (POST JSON sur l'adresse du webhook)

```json
{"type": "douze_points", "contrat": 1, "soiree": 12, "debut_ts": 1796400000.0, "version": 7,
 "phase": "classement",
 "leader": {"code": "SE", "couleurs": [[0, 106, 167], [254, 204, 0]], "sens": "horizontal"},
 "suspense": {"debut_ts": 1796400123.4, "compte_ms": 6000}}
```

- `phase` : `attente` (pas 0), `classement` (jury puis chaque pays du public), `suspense` (dernier pays du public
  atteint, pas encore révélé ; `leader` = le pays en tête **avant** le dernier vote), `vainqueur` (podium ; premier
  du classement du serveur, égalités départagées).
- `leader` : absent tant que personne n'a de point. Même tri que la télé (le plus de points, à égalité le premier
  passé) ; notre pays (hors points) n'est jamais en tête.
- `debut_ts` : fixé au premier envoi du dévoilement (en mémoire ; un redémarrage en donne un nouveau, Home Assistant
  repart de l'ambiance de départ) ; `version` croît à chaque scène.
- Jamais un prénom, une note ni un commentaire.
- Essai de la fiche Connexion « Home Assistant » : `{"type": "douze_points", "contrat": 1, "phase": "essai"}`, que
  Home Assistant ignore en le disant sur son témoin (le webhook répond 200 même quand il refuse).

## Fonctionnement

- `app/lumieres.py` : `scene()` (pure, testée seule), `Lumieres.signaler()` (comparaison à la dernière scène de la
  soirée, en mémoire, sous verrou ; l'appli tourne avec un seul processus), file de longueur 1 et un seul fil d'envoi
  (délai 2 s) : aucune route n'attend le réseau, Home Assistant éteint ne coûte rien au dévoilement.
- `main.py` (section « 1.15 ») : `_signaler_lumieres` après chaque lecture du dévoilement (régie, télé, téléphones des
  invités : en automatique, le pas n'avance qu'à la lecture) et après « dévoiler » et chaque pas ; rien hors de l'état
  `devoilement` (soirée dévoilée, archive rejouée).
- Tests : `tests/test_lumieres_115.py` (faux Home Assistant, lecteurs en parallèle, Home Assistant lent ou éteint,
  aucune donnée personnelle, file de longueur 1, table des drapeaux et repli).
