"""La base SQLite de Douze points : une connexion par appel, mode WAL."""
from __future__ import annotations

import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

CONCOURS_DE_DEPART = ("Eurovision", "Eurovision Asia")

SCHEMA = """
CREATE TABLE IF NOT EXISTS soiree(
  id INTEGER PRIMARY KEY, concours TEXT NOT NULL, annee INTEGER NOT NULL, emission TEXT NOT NULL,
  date TEXT, nom TEXT NOT NULL, logo TEXT,
  etat TEXT NOT NULL DEFAULT 'brouillon',          -- brouillon, ouverte, devoilement, devoilee, archivee
  jeton_invite TEXT NOT NULL UNIQUE, chanson_en_cours INTEGER,
  mode_devoilement TEXT NOT NULL DEFAULT 'court', ordre_devoilement TEXT, pas_devoilement INTEGER NOT NULL DEFAULT 0,
  forcee INTEGER NOT NULL DEFAULT 0, tous_envoye_le TEXT, cree_le TEXT NOT NULL, ouverte_le TEXT, devoilee_le TEXT);
CREATE TABLE IF NOT EXISTS chanson(
  id INTEGER PRIMARY KEY, soiree_id INTEGER NOT NULL REFERENCES soiree(id) ON DELETE CASCADE,
  ordre INTEGER NOT NULL, pays TEXT NOT NULL, code_pays TEXT, artiste TEXT, titre TEXT,
  rang_officiel INTEGER, qualifie INTEGER);
CREATE TABLE IF NOT EXISTS invite(
  id INTEGER PRIMARY KEY, prenom TEXT NOT NULL, actif INTEGER NOT NULL DEFAULT 1, cree_le TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS participation(
  id INTEGER PRIMARY KEY, soiree_id INTEGER NOT NULL REFERENCES soiree(id) ON DELETE CASCADE,
  invite_id INTEGER NOT NULL REFERENCES invite(id), jeton_telephone TEXT,
  etat TEXT NOT NULL DEFAULT 'attendu',            -- attendu, en_cours, envoye, ecarte
  classement_main INTEGER NOT NULL DEFAULT 0, arrive_le TEXT, envoye_le TEXT,
  UNIQUE(soiree_id, invite_id));
CREATE TABLE IF NOT EXISTS note(
  participation_id INTEGER NOT NULL REFERENCES participation(id) ON DELETE CASCADE,
  chanson_id INTEGER NOT NULL REFERENCES chanson(id) ON DELETE CASCADE,
  valeur INTEGER NOT NULL, commentaire TEXT NOT NULL DEFAULT '', modifie_le TEXT NOT NULL,
  PRIMARY KEY(participation_id, chanson_id));
CREATE TABLE IF NOT EXISTS classement(
  participation_id INTEGER NOT NULL REFERENCES participation(id) ON DELETE CASCADE,
  chanson_id INTEGER NOT NULL REFERENCES chanson(id) ON DELETE CASCADE, rang INTEGER NOT NULL,
  PRIMARY KEY(participation_id, chanson_id));
CREATE TABLE IF NOT EXISTS points(
  soiree_id INTEGER NOT NULL REFERENCES soiree(id) ON DELETE CASCADE,
  participation_id INTEGER NOT NULL, chanson_id INTEGER NOT NULL, rang INTEGER NOT NULL, points INTEGER NOT NULL,
  PRIMARY KEY(participation_id, chanson_id));
CREATE TABLE IF NOT EXISTS reglage(
  cle TEXT PRIMARY KEY, valeur TEXT NOT NULL);      -- 1.0 : réglages de l'appli (pas de la note…)
CREATE TABLE IF NOT EXISTS concours(
  id INTEGER PRIMARY KEY, nom TEXT NOT NULL UNIQUE COLLATE NOCASE, actif INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS alias_pays(
  cle TEXT PRIMARY KEY, code TEXT NOT NULL);         -- 0.9 : un nom de pays inconnu, relié à un pays par l'hôte
CREATE TABLE IF NOT EXISTS journal(
  id INTEGER PRIMARY KEY, date TEXT NOT NULL, action TEXT NOT NULL, cible TEXT, detail TEXT);
"""


def fichier(data: Path) -> Path:
    return data / "douze-points.db"


ATTENTE = 30          # 1.7.1 : secondes d'attente de son tour d'écriture (avant : 10)


def ouvrir(data: Path) -> sqlite3.Connection:
    cx = sqlite3.connect(fichier(data), timeout=ATTENTE)
    cx.row_factory = sqlite3.Row
    # 1.62 : au tout premier passage en WAL, SQLite n'attend pas son tour (« database is locked » tout de suite) : on réessaie
    for essai in range(50):
        try:
            cx.execute("PRAGMA journal_mode=WAL")
            break
        except sqlite3.OperationalError:
            if essai == 49:
                cx.close()
                raise
            time.sleep(0.1)
    cx.execute("PRAGMA foreign_keys=ON")
    return cx


def preparer(data: Path) -> None:
    cx = ouvrir(data)
    try:
        cx.executescript(SCHEMA)
        # 0.3 : images de l'évènement. `logo` existait ; bannière et poster s'ajoutent aux bases déjà créées.
        colonnes = {r["name"] for r in cx.execute("PRAGMA table_info(soiree)")}
        # 1.33.3 : logo_plaque = couleur de la plaque posée sous un logo détouré trop proche du fond (NULL : pas encore
        # calculée ; vide : le logo se lit tel quel)
        for colonne in ("banniere", "poster", "ville", "logo_plaque"):      # 0.4 : ville où le concours est organisé
            if colonne not in colonnes:
                cx.execute(f"ALTER TABLE soiree ADD COLUMN {colonne} TEXT")
        # 0.4 : la liste des concours se règle dans l'appli. Une base neuve part avec ces deux-là.
        # 0.5 : un invité choisi dans carnet garde le numéro de sa fiche (jamais son nom complet)
        if "carnet_id" not in {r["name"] for r in cx.execute("PRAGMA table_info(invite)")}:
            cx.execute("ALTER TABLE invite ADD COLUMN carnet_id TEXT")
        if "personne_id" not in {r["name"] for r in cx.execute("PRAGMA table_info(invite)")}:   # 1.5 : identifiant maison
            cx.execute("ALTER TABLE invite ADD COLUMN personne_id TEXT")
        # 1.19 : l'invité a fini d'arriver (photo de sa carte choisie : celle de l'album ou une photo prise)
        # (`arrive_le`, plus ancien, est rempli dès que le prénom est pris : on ne change pas son sens)
        if "carte_le" not in {r["name"] for r in cx.execute("PRAGMA table_info(participation)")}:
            cx.execute("ALTER TABLE participation ADD COLUMN carte_le TEXT")
        # 1.18 : une chanson a été ajoutée pendant la soirée après l'envoi de cet invité (bandeau sur son téléphone)
        if "chanson_ajoutee" not in {r["name"] for r in cx.execute("PRAGMA table_info(participation)")}:
            cx.execute("ALTER TABLE participation ADD COLUMN chanson_ajoutee INTEGER NOT NULL DEFAULT 0")
        # 1.17 : l'invité note sur une grille papier (l'hôte recopie sa grille ; son prénom n'est plus proposé aux téléphones)
        if "papier" not in {r["name"] for r in cx.execute("PRAGMA table_info(participation)")}:
            cx.execute("ALTER TABLE participation ADD COLUMN papier INTEGER NOT NULL DEFAULT 0")
        # 1.5 : envoi de la soirée vers carnet en attente d'un nouvel essai
        cx.execute("CREATE TABLE IF NOT EXISTS envoi_carnet(soiree_id INTEGER PRIMARY KEY, essais INTEGER NOT NULL DEFAULT 0, "
                   "erreur TEXT NOT NULL DEFAULT '', le TEXT NOT NULL)")
        # 1.8 : le pas automatique du public (heure du dernier changement de pas, pause, dernière régie qui regarde) ;
        # la vignette d'écran d'un selfie de duo
        colonnes = {r["name"] for r in cx.execute("PRAGMA table_info(soiree)")}
        for colonne, sorte in (("pas_le", "REAL"), ("pause_auto", "INTEGER NOT NULL DEFAULT 0"), ("vu_le", "REAL")):
            if colonne not in colonnes:
                cx.execute(f"ALTER TABLE soiree ADD COLUMN {colonne} {sorte}")
        # 1.6 : photos de la soirée, gardées ici jusqu'à leur arrivée complète dans Immich ; album Immich de la soirée
        if "immich_album" not in {r["name"] for r in cx.execute("PRAGMA table_info(soiree)")}:
            cx.execute("ALTER TABLE soiree ADD COLUMN immich_album TEXT")
        cx.execute("CREATE TABLE IF NOT EXISTS photo(id INTEGER PRIMARY KEY, "
                   "soiree_id INTEGER NOT NULL REFERENCES soiree(id) ON DELETE CASCADE, participation_id INTEGER NOT NULL, "
                   "duo_participation_id INTEGER, fichier TEXT NOT NULL, type TEXT NOT NULL, taille INTEGER NOT NULL, "
                   "recue_le TEXT NOT NULL, immich_id TEXT, dans_album INTEGER NOT NULL DEFAULT 0, "
                   "decrite INTEGER NOT NULL DEFAULT 0, taguee INTEGER NOT NULL DEFAULT 0, envoyee_le TEXT, "
                   "essais INTEGER NOT NULL DEFAULT 0, erreur TEXT NOT NULL DEFAULT '')")
        if "ecran" not in {r["name"] for r in cx.execute("PRAGMA table_info(photo)")}:      # 1.8 : vignette pour la télé
            cx.execute("ALTER TABLE photo ADD COLUMN ecran TEXT")
        # 1.9 : clôture (résultat officiel complet), rang officiel et qualifiés d'une demi, photo apéro, journal figé
        if "apero" not in {r["name"] for r in cx.execute("PRAGMA table_info(photo)")}:
            cx.execute("ALTER TABLE photo ADD COLUMN apero INTEGER NOT NULL DEFAULT 0")
        # 1.19 : la photo prise à l'arrivée (photo de la carte, envoyée dans l'album Immich avec le tag « Arrivée »)
        if "arrivee" not in {r["name"] for r in cx.execute("PRAGMA table_info(photo)")}:
            cx.execute("ALTER TABLE photo ADD COLUMN arrivee INTEGER NOT NULL DEFAULT 0")
        colonnes = {r["name"] for r in cx.execute("PRAGMA table_info(soiree)")}
        if "heure" not in colonnes:            # 1.35 : heure de la soirée « HH:MM », facultative (NULL : pas d'heure)
            cx.execute("ALTER TABLE soiree ADD COLUMN heure TEXT")
        if "apero" not in colonnes:
            cx.execute("ALTER TABLE soiree ADD COLUMN apero TEXT")
        if "rappel_pour" not in colonnes:        # 1.48 : le rappel « Tout est prêt ? » déjà envoyé, pour cette date et cette heure
            cx.execute("ALTER TABLE soiree ADD COLUMN rappel_pour TEXT")
        if "jour_dit" not in colonnes:           # 1.58 : « jour de soirée » déjà dit à Home Assistant, pour cette date
            cx.execute("ALTER TABLE soiree ADD COLUMN jour_dit TEXT")
        if "ouverture_le" not in colonnes:       # 1.21 : l'ouverture « tout le monde est là » jouée (une fois par soirée)
            cx.execute("ALTER TABLE soiree ADD COLUMN ouverture_le TEXT")
        if "film_demande" not in colonnes:       # 1.39 : film de l'ouverture à refaire tout seul (jeton de la demande ; NULL : rien)
            cx.execute("ALTER TABLE soiree ADD COLUMN film_demande TEXT")
        if "cloturee_le" not in colonnes:
            cx.execute("ALTER TABLE soiree ADD COLUMN cloturee_le TEXT")
            # reprise (conseil 1.9.0) : les soirées déjà dévoilées ont déjà été envoyées à carnet : clôturées d'office,
            # sans journal (aucune ne revient dans « À traiter »)
            cx.execute("UPDATE soiree SET cloturee_le=COALESCE(devoilee_le, cree_le) WHERE etat IN ('devoilee','archivee')")
        colonnes = {r["name"] for r in cx.execute("PRAGMA table_info(chanson)")}
        for colonne in ("officiel_rang", "officiel_qualifie"):
            if colonne not in colonnes:
                cx.execute(f"ALTER TABLE chanson ADD COLUMN {colonne} INTEGER")
        # 1.12 : « notre pays », sans points (figé au dévoilement ; les soirées déjà dévoilées restent à 0)
        if "hors_points" not in colonnes:
            cx.execute("ALTER TABLE chanson ADD COLUMN hors_points INTEGER NOT NULL DEFAULT 0")
        # 1.29 : le film de l'ouverture envoyé dans l'album Immich de la soirée à la clôture
        cx.execute("CREATE TABLE IF NOT EXISTS film_immich(soiree_id INTEGER PRIMARY KEY REFERENCES soiree(id) ON DELETE CASCADE, "
                   "le TEXT NOT NULL, immich_id TEXT, dans_album INTEGER NOT NULL DEFAULT 0, decrit INTEGER NOT NULL DEFAULT 0, "
                   "tague INTEGER NOT NULL DEFAULT 0, envoye_le TEXT, essais INTEGER NOT NULL DEFAULT 0, erreur TEXT NOT NULL DEFAULT '')")
        # 1.72 : la vidéo du dévoilement, dans le même album
        cx.execute("CREATE TABLE IF NOT EXISTS video_immich(soiree_id INTEGER PRIMARY KEY REFERENCES soiree(id) ON DELETE CASCADE, "
                   "le TEXT NOT NULL, immich_id TEXT, dans_album INTEGER NOT NULL DEFAULT 0, decrit INTEGER NOT NULL DEFAULT 0, "
                   "tague INTEGER NOT NULL DEFAULT 0, visages INTEGER NOT NULL DEFAULT 0, envoye_le TEXT, essais INTEGER NOT NULL DEFAULT 0, "
                   "erreur TEXT NOT NULL DEFAULT '')")
        # 1.72.1 : envoyée avec ses bruitages ; `ancien` : celle sans bruitages, à retirer de l'album quand la nouvelle y est
        for colonne, sorte in (("bruitages", "INTEGER NOT NULL DEFAULT 0"), ("ancien", "TEXT")):
            if colonne not in {r["name"] for r in cx.execute("PRAGMA table_info(video_immich)")}:
                cx.execute(f"ALTER TABLE video_immich ADD COLUMN {colonne} {sorte}")
        # 1.30 : les visages des présents posés sur le film (étape de plus, après les tags)
        if "photo_arrivee" not in {r["name"] for r in cx.execute("PRAGMA table_info(invite)")}:     # 1.61 : photo d'Immich choisie
            cx.execute("ALTER TABLE invite ADD COLUMN photo_arrivee TEXT")
        if "cadrage" not in {r["name"] for r in cx.execute("PRAGMA table_info(invite)")}:     # 1.66 : façon dont sa photo choisie est cadrée
            cx.execute("ALTER TABLE invite ADD COLUMN cadrage INTEGER NOT NULL DEFAULT 0")
        if "cartes_version" not in {r["name"] for r in cx.execute("PRAGMA table_info(invite)")}:     # 1.65 : ses photos taguées ont changé
            cx.execute("ALTER TABLE invite ADD COLUMN cartes_version INTEGER NOT NULL DEFAULT 0")
        if "visages" not in {r["name"] for r in cx.execute("PRAGMA table_info(film_immich)")}:
            cx.execute("ALTER TABLE film_immich ADD COLUMN visages INTEGER NOT NULL DEFAULT 0")
        # 1.72 : le « petit plus » d'une chanson (NULL : aucun ; vide : un plus sans raison ; sinon ses raisons, séparées par des virgules),
        # les chansons qu'un invité veut retrouver, et les liens d'écoute venus de la liste collée
        if "plus" not in {r["name"] for r in cx.execute("PRAGMA table_info(note)")}:
            cx.execute("ALTER TABLE note ADD COLUMN plus TEXT")
        cx.execute("CREATE TABLE IF NOT EXISTS envie(participation_id INTEGER NOT NULL REFERENCES participation(id) ON DELETE CASCADE, "
                   "chanson_id INTEGER NOT NULL REFERENCES chanson(id) ON DELETE CASCADE, PRIMARY KEY(participation_id, chanson_id))")
        for colonne in ("lien_youtube", "lien_spotify", "lien_apple"):
            if colonne not in colonnes:
                cx.execute(f"ALTER TABLE chanson ADD COLUMN {colonne} TEXT")
        # 1.74 : une traduction faite par l'IA du PC, par texte (l'empreinte des paroles d'origine), gardée d'une soirée à l'autre
        cx.execute("CREATE TABLE IF NOT EXISTS traduction(empreinte TEXT PRIMARY KEY, texte TEXT NOT NULL, modele TEXT NOT NULL, le TEXT NOT NULL)")
        # 1.28 : « big5 » ou « hote » (qualifiés d'office), donné par la liste collée (colonne Statut)
        if "statut" not in colonnes:
            cx.execute("ALTER TABLE chanson ADD COLUMN statut TEXT NOT NULL DEFAULT ''")
        cx.execute("CREATE TABLE IF NOT EXISTS journal_soiree(soiree_id INTEGER NOT NULL REFERENCES soiree(id) ON DELETE CASCADE, "
                   "version INTEGER NOT NULL, le TEXT NOT NULL, contenu TEXT NOT NULL, PRIMARY KEY(soiree_id, version))")
        # 1.46 : le déroulé de la soirée et l'écran télé, gardés en base (un redémarrage ne perd plus la soirée en cours)
        cx.execute("CREATE TABLE IF NOT EXISTS deroule(soiree_id INTEGER PRIMARY KEY REFERENCES soiree(id) ON DELETE CASCADE, "
                   "phase TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1, depuis REAL NOT NULL, "
                   "attendre INTEGER NOT NULL DEFAULT 0, sans INTEGER NOT NULL DEFAULT 0)")
        cx.execute("CREATE TABLE IF NOT EXISTS tele(id INTEGER PRIMARY KEY CHECK(id=1), soiree_id INTEGER, ecran TEXT NOT NULL, "
                   "version INTEGER NOT NULL, maitre TEXT)")
        # 1.47 : le programme du PC : l'empreinte de son jeton, jamais le jeton
        cx.execute("CREATE TABLE IF NOT EXISTS pc(id INTEGER PRIMARY KEY CHECK(id=1), empreinte TEXT NOT NULL, cree_le REAL NOT NULL)")
        # 2.0 : l'appli de l'Apple TV où passe l'émission (NULL : la première de APPLIS_EMISSION)
        if "appli_emission" not in {r["name"] for r in cx.execute("PRAGMA table_info(soiree)")}:
            cx.execute("ALTER TABLE soiree ADD COLUMN appli_emission TEXT")
        # 1.49 : une soirée test : rien ne part ailleurs, effacée au bout de sept jours
        if "test" not in {r["name"] for r in cx.execute("PRAGMA table_info(soiree)")}:
            cx.execute("ALTER TABLE soiree ADD COLUMN test INTEGER NOT NULL DEFAULT 0")
        # 1.55 : le code du pays où le concours est organisé, choisi par l'hôte (NULL : d'après la ville, app/villes.json)
        if "pays_hote" not in {r["name"] for r in cx.execute("PRAGMA table_info(soiree)")}:
            cx.execute("ALTER TABLE soiree ADD COLUMN pays_hote TEXT")
        # 1.82.1 : le « 12 » choisi par l'hôte : ville, pays ou decor (NULL : ville)
        if "douze_choix" not in {r["name"] for r in cx.execute("PRAGMA table_info(soiree)")}:
            cx.execute("ALTER TABLE soiree ADD COLUMN douze_choix TEXT")
        # 1.51 : les habillages collés par l'hôte (Réglages › Habillages)
        cx.execute("CREATE TABLE IF NOT EXISTS habillage(id TEXT PRIMARY KEY, nom TEXT NOT NULL, donnees TEXT NOT NULL, cree_le TEXT NOT NULL)")
        # 1.52 : un habillage à l'essai (1) attend la fin de sa soirée test ; `bilan` : ce que l'hôte veut y changer, par section
        for colonne, sorte in (("essai", "INTEGER NOT NULL DEFAULT 0"), ("bilan", "TEXT")):
            if colonne not in {r["name"] for r in cx.execute("PRAGMA table_info(habillage)")}:
                cx.execute(f"ALTER TABLE habillage ADD COLUMN {colonne} {sorte}")
        # 1.51 : l'habillage des écrans de la télé (NULL ou vide : « Cœurs ») et sa copie, figée au début du dévoilement
        for colonne in ("habillage", "habillage_fige"):
            if colonne not in {r["name"] for r in cx.execute("PRAGMA table_info(soiree)")}:
                cx.execute(f"ALTER TABLE soiree ADD COLUMN {colonne} TEXT")
        # 0.5 : jury ou public. `invite.jury` se règle dans l'appli ; `participation.jury` est figé au dévoilement.
        for table in ("invite", "participation"):
            if "jury" not in {r["name"] for r in cx.execute(f"PRAGMA table_info({table})")}:
                cx.execute(f"ALTER TABLE {table} ADD COLUMN jury INTEGER NOT NULL DEFAULT 0")
        # 0.5 : les vrais votes du concours, saisis après coup (points du jury et du public pour chaque chanson)
        for colonne in ("officiel_jury", "officiel_public"):
            if colonne not in {r["name"] for r in cx.execute("PRAGMA table_info(chanson)")}:
                cx.execute(f"ALTER TABLE chanson ADD COLUMN {colonne} INTEGER")
        # 1.0 : les notes passent des demi-points aux quarts de point (le pas de la note se règle : 1, ½ ou ¼).
        # Faite une seule fois : la ligne « echelle_notes » le retient.
        if not cx.execute("SELECT 1 FROM reglage WHERE cle='echelle_notes'").fetchone():
            cx.execute("UPDATE note SET valeur = valeur * 2")
            cx.execute("INSERT INTO reglage(cle, valeur) VALUES('echelle_notes', '4')")
        cx.execute("INSERT OR IGNORE INTO reglage(cle, valeur) VALUES('pas_note', '0.5')")
        if not cx.execute("SELECT 1 FROM concours").fetchone():
            cx.executemany("INSERT INTO concours(nom) VALUES(?)", [(nom,) for nom in CONCOURS_DE_DEPART])
        cx.commit()
    finally:
        cx.close()


@contextmanager
def base(data: Path):
    """Une transaction : validée à la sortie, annulée si une erreur remonte.

    1.7.1 : la transaction prend le tour d'écriture dès le début (BEGIN IMMEDIATE) et attend son tour jusqu'à
    ATTENTE secondes. Avant, elle lisait d'abord puis écrivait : quand un autre téléphone avait écrit entre-temps,
    SQLite refusait tout de suite (« database is locked », erreurs 500 avec 7 téléphones qui notent en même temps)."""
    cx = ouvrir(data)
    cx.isolation_level = None            # transactions menées à la main
    try:
        cx.execute("BEGIN IMMEDIATE")
        yield cx
        cx.execute("COMMIT")
    except BaseException:
        if cx.in_transaction:
            cx.execute("ROLLBACK")
        raise
    finally:
        cx.close()


@contextmanager
def lecture(data: Path):
    """1.8 : une lecture seule, sans prendre le tour d'écriture (BEGIN simple). Pour les relectures de chaque seconde
    (télé, téléphones) : elles ne font plus la queue derrière les écritures. Ne jamais écrire dedans."""
    cx = ouvrir(data)
    cx.isolation_level = None
    try:
        cx.execute("BEGIN")
        yield cx
    finally:
        if cx.in_transaction:
            cx.execute("ROLLBACK")
        cx.close()


def sauvegarder(data: Path, nom: str) -> Path:
    """Copie cohérente de la base (API de sauvegarde de SQLite), faite au lancement d'un dévoilement."""
    dossier = data / "sauvegardes"
    dossier.mkdir(parents=True, exist_ok=True)
    cible = dossier / nom
    source, copie = ouvrir(data), sqlite3.connect(cible)
    try:
        source.backup(copie)
    finally:
        copie.close()
        source.close()
    return cible
