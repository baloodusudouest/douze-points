"""Douze points : les soirées de concours de chansons à la maison (FastAPI + interface Svelte compilée).

Deux portes :
- la régie, sous /api/…, derrière le mot de passe commun (cookie de l'appli ou cookie « maison_session ») ;
- la porte invité, sous /invite/<jeton>/api/…, ouverte par le jeton de la soirée (QR code). Elle ne rend
  jamais la note, le commentaire ou le classement d'un autre invité, ni un total, avant la fin du dévoilement.

1.33 (socle 0.17.1, charte 0.17.0) : /api/etat, /api/changelog, Journal commun (app/journal.py : /api/journal…, l'ancienne
table `journal` est reprise sans perte), secrets jamais renvoyés (`ha_webhook` : {regle, fin}), même origine exigée
pour toute écriture sous /api/, réglages d'un lien sur les fiches de Connexion.

1.35 (socle 0.18.0) : heure de la soirée (colonne soiree.heure, « HH:MM », facultative), reprise dans l'invitation.
"""
from __future__ import annotations

import asyncio
import contextlib
import contextvars
import csv
import hashlib
import hmac
import io
import json
import logging
import math
import os
import random
import re
import secrets
import shutil
import sqlite3
import threading
import time
import uuid
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
import urllib.error

import httpx

import segno
from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response

from . import __version__, assemblage, auth, bruitages, carnet, catalogue, deroule, douze_ville, ecran, habillages, ia_adresses, ia_panne, immich, invitation, liens, logos, lumieres, maison, montage, paroles, pc, resultat, visite
from . import journal as historique
from . import sons as niveau
from .auth import COMMUN, DUREE, Sessions, en_https
from .base import base, fichier, lecture, preparer, sauvegarder
from .config import APPLI, Config, charger
from .points import (ECHELLE, affinites, classement_groupe, classement_par_notes, duos, inserer, jumeaux, place_aux_notes, rerang,
                     points_du_classement)

ETAT: dict = {}
NOMS_VIDEOS = {"generique": "générique de repli", "generique_demi1": "générique de la première demi-finale",
               "generique_demi2": "générique de la seconde demi-finale", "generique_finale": "générique de la finale", "mode_emploi": "mode d'emploi de repli",
               "mode_emploi_demi1": "mode d'emploi de la première demi-finale", "mode_emploi_demi2": "mode d'emploi de la seconde demi-finale",
               "mode_emploi_finale": "mode d'emploi de la finale",
               "avant_devoilement": "vidéo avant le dévoilement, repli", "avant_devoilement_demi1": "vidéo avant le dévoilement de la première demi-finale",
               "avant_devoilement_demi2": "vidéo avant le dévoilement de la seconde demi-finale", "avant_devoilement_finale": "vidéo avant le dévoilement de la finale"}


def _dire_video(nom: str) -> str:
    """« mode_emploi_demi1--lot-et-garonne » : le mode d'emploi de la première demi-finale, décor Lot-et-Garonne."""
    de, _, decor = nom.partition("--")
    return NOMS_VIDEOS.get(de, de) + (f", décor {habillages.FOURNIS.get(decor, {}).get('nom', decor)}" if decor else "")


PUBLIQUES = ("/api/connexion", "/api/session")
# 1.47 : ce que l'écran télé ouvert par le programme du PC peut lire et dire (session `auth.COOKIE_ECRAN`), rien de plus
ECRAN_PERMIS = {
    "GET": re.compile(r"/api/(tele|reglages|sons(/[a-z_]+[12]?)?|visite|videos/(generique|mode_emploi|avant_devoilement)(_demi1|_demi2|_finale)?|videos/mode_emploi_(demi1|demi2|finale)--[a-z0-9-]+|ouverture/a-tourner"
                      r"|soirees/\d+(/(ouverture(/cartes|/film)?|devoilement(/apercu|/film)?|jumeaux|qr\.svg|image/[a-z]+|photos/[\w.-]+"
                      r"|invites/\d+/portrait))?)"),
    "POST": re.compile(r"/api/(tele(/(vue|essai-fini))?|soirees/\d+/(ouverture/(etape|film(/tournage)?)|devoilement/film/tournage|(regard|terminer|pas|deroule/(sachet|chanson))))"),
    # 1.82 : il filme déjà l'ouverture et le dévoilement (lib/FilmAuto.svelte) ; sans ce droit, le film tourné était refusé à l'arrivée
    "PUT": re.compile(r"/api/soirees/\d+/(ouverture|devoilement)/film"),
}


def _ecran_permis(request: Request) -> bool:
    motif = ECRAN_PERMIS.get("GET" if request.method == "HEAD" else request.method)
    return bool(motif and motif.fullmatch(request.url.path)
                and ETAT["sessions"].ecran_valide(request.cookies.get(auth.COOKIE_ECRAN)))


EMISSIONS = ("demi1", "demi2", "finale", "unique")
LIBELLES = {"demi1": "première demi-finale", "demi2": "seconde demi-finale", "finale": "finale", "unique": ""}
IMAGES = ("logo", "banniere", "poster", "apero")        # 1.9 : la photo apéro (déposée par /apero)


def titre_evenement(concours: str, annee: int, emission: str, ville: str = "") -> str:
    """Le titre fabriqué quand l'hôte n'en écrit pas : « Eurovision Burgas 2027, finale ».
    La même règle est écrite dans frontend/src/lib/pays.js (titreEvenement) : les deux vont ensemble."""
    debut = " ".join(x for x in (concours, ville, str(annee)) if x)
    return f"{debut}, {LIBELLES[emission]}" if LIBELLES.get(emission) else debut


NOMS_CONCOURS = {"Eurovision": "Eurovision Song Contest"}
ETAPES = {"demi1": "Première demi-finale", "demi2": "Seconde demi-finale", "finale": "Finale", "unique": ""}


def titre_lignes(s) -> list[str]:
    """1.33.3 : le titre du générique de l'ouverture, une information par ligne : le concours (« Eurovision Song
    Contest »), la ville et l'année, l'étape. Une ligne sans valeur disparaît. Si l'hôte a écrit son propre titre (il
    n'est plus celui que l'appli fabrique), il reste tel quel, sur une seule ligne (coupée à l'écran si elle est longue)."""
    fabrique = titre_evenement(s["concours"], s["annee"], s["emission"], s["ville"] or "")[:80]
    if s["nom"] != fabrique:
        return [s["nom"]] if s["nom"] else []
    lignes = [NOMS_CONCOURS.get(s["concours"], s["concours"]), " ".join(x for x in (s["ville"] or "", str(s["annee"])) if x),
              ETAPES.get(s["emission"], "")]
    return [x for x in lignes if x]
IMAGE_MAX = 6 * 1024 * 1024
# Formats acceptés, reconnus à leurs premiers octets (jamais au nom du fichier). Pas de SVG : il peut porter du script.
SIGNATURES = ((b"\x89PNG\r\n\x1a\n", "png", "image/png"), (b"\xff\xd8\xff", "jpg", "image/jpeg"))
COMMENTAIRE_MAX = 280


def maintenant() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def cfg() -> Config:
    return ETAT["cfg"]


# 1.8 : l'horloge du pas automatique, en secondes (remplacée dans les tests pour simuler le temps)
def horloge() -> float:
    return time.time()


ANNUAIRE = maison.Annuaire()
SANS_ADRESSE = ("Aucune adresse pour les invités : l'Anneau ne répond pas, ou sa tuile « Douze points » n'a pas "
                "d'adresse locale. Pas de QR code ni de lien tant qu'elle manque.")


def adresse() -> str:
    """Adresse de Douze points pour les téléphones des invités (QR code, lien), lue dans l'Anneau (tuile
    « Douze points »). Toujours l'adresse locale : les invités ne sont pas sur Tailscale, même quand la régie est
    ouverte par lui. 1.2 : plus de variable de repli ; sans Anneau, pas de QR code (message clair)."""
    return ANNUAIRE.adresse("Douze points", prive=False)


# ================================================================ réglages d'usage (1.2)
# `pas_note` reste dans la table `reglage` de la base (1.0) ; les autres sont dans /data/reglages.json
# (maison.Reglages) : repris une fois de l'ancienne variable de la stack au premier démarrage, puis seul l'écran
# Réglages fait foi.
REGLAGES_DEFAUTS = {"ha_webhook": "",
                    # 1.41 (choix du propriétaire, 23/12/2026) : le dévoilement est toujours automatique et suit les repères de sa
                    # musique (REPERES_DEVOILEMENT). 1.50 : plus aucun temps réglable (MODE_EMPLOI_S)
                    # 1.50 : la carte d'un invité qui arrive (choix du propriétaire, 25/12/2026 : la photo, cœur découpé dedans)
                    "carte_arrivee": "photo",
                    "ecran_note": "fusion",        # 1.83 : l'écran de note des invités : le nouveau, ou l'un des deux d'avant (demande du propriétaire, 02/01/2027)
                    "paroles_toutes": False,       # 1.74 : traduire aussi les éditions sans soirée, quand le PC est allumé et libre
                    "devoilement_video": True,     # 1.70 : le dévoilement filmé d'avance par le PC ; non : toujours en direct
                    "arrivees": "",                # 1.69.1 : l'arrivée choisie pour chaque habillage (JSON : identifiant → choix) ; « decor » : sa mise en scène
                    # 1.11 : les sons sur la télé (choix du propriétaire, 20/11/2026), oui par défaut, volume de 0 à 100
                    "sons": True, "volume_sons": 70,
                    # 1.12 : notre pays (code à deux lettres) : noté, commenté, classé, mais sans points (choix du propriétaire,
                    # 21/11/2026) ; vide : aucun pays exclu
                    "notre_pays": "FR",
                    # 1.15 : les lumières du salon suivent le dévoilement (webhook de Home Assistant), oui par défaut ;
                    # rien ne part sans l'adresse du webhook
                    "lumieres_salon": True,
                    # 1.26 : fond de carte de l'ouverture : « satellite » (photos IGN en France, Sentinel-2 ailleurs, noms
                    # des villes) ou « dessin » (la carte dessinée et le plan OpenStreetMap) ; satellite par défaut
                    # (choix du propriétaire, 18/12/2026)
                    "fond_carte": "satellite",
                    # 1.27 : ouverture « Terre la nuit » : zooms un par un sur la maison de chaque invité avant la vue
                    # de toutes les maisons ; non par défaut, comme la maquette choisie (le propriétaire, 18/12/2026)
                    "zooms_maisons": False,
                    # 1.28 : l'ouverture jouée après le générique : « terre » (La Terre la nuit, 1.27) ou « hymne »
                    # (le son « hymne » de l'hôte, ses quatre parties : ce soir, défilé des drapeaux, invités, 12) ;
                    # décalage des affichages sur la musique (ms) ; tag Immich des photos « carte postale » des invités
                    "ouverture_style": "terre", "hymne_decalage_ms": 0, "hymne_tag": "12points",
                    "signature": "",                # 1.67 : la ligne en bas du « 12 », à la fin de l'ouverture (qui a eu l'idée, qui l'a faite)
                    "hymne_reperes": "",            # 1.31 : repères des écrans calés par l'hôte (JSON), vide : ceux de l'appli
                    "devoilement_reperes": "",      # 1.41 : pareil pour le dévoilement (Réglages › Calage)
                    # 1.75 : le calage du fichier propre à une émission ; vide : celui du repli (les deux réglages ci-dessus)
                    "ouverture_reperes": "",        # 1.76 : pareil pour l'arrivée d'un invité (le sachet)
                    **{f"{r}_{e}": "" for r in ("hymne_reperes", "devoilement_reperes", "ouverture_reperes") for e in ("demi1", "demi2", "finale")},
                    # 1.75 : « Habillage des émissions », en texte JSON : le nom de chaque habillage ; le nom des fichiers déposés ; les calages
                    # à refaire (sa musique a changé) ; le calage de chaque musique gardée (son → empreinte → repères), repris si elle revient
                    "noms_habillages": "", "titres_fichiers": "", "calages_a_refaire": "", "calages_musiques": "",
                    "decors_videos": ""}          # 1.82 : le décor d'une vidéo d'avant le dévoilement (vide : Cœurs)
STYLES_OUVERTURE = ("terre", "hymne")


def _style_ouverture() -> str:
    """1.30 : l'ouverture jouée. Sans DOUZE_POINTS_TERRE_EN_CHOIX : toujours l'hymne (le réglage est ignoré)."""
    return (_reglage_auto("ouverture_style") or "terre") if cfg().terre_en_choix else "hymne"


def _hymne_manquant(emission: str | None = None) -> bool:
    """1.30 : l'hymne est la seule ouverture et son fichier n'est pas déposé : pas d'ouverture, un avertissement. 1.75 : `emission` : celle de
    la soirée ; None : manque-t-il pour une émission au moins (ni son fichier, ni le repli) ?"""
    if _style_ouverture() != "hymne" or cfg().terre_en_choix:
        return False
    return not all(_son_de("hymne", e) for e in (EMISSIONS_A_PART if emission is None else (emission,)))
FONDS_CARTE = ("satellite", "dessin")
ECRANS_NOTE = ("fusion", "onglets", "historique")
CARTES_ARRIVEE = ("photo", "collection", "coeur", "metal", "coffre", "coulee", "alterne")      # 1.61 : les trois dernières, en grand spectacle
MODE_EMPLOI_S = 30.0         # 1.50 : le mode d'emploi sur la télé, figé à la valeur du propriétaire (réglable de la 1.9 à la 1.49)
REGLAGES_VARIABLES = {"ha_webhook": "DOUZE_POINTS_HA_WEBHOOK"}
# 1.33 (charte § 3.9) : l'adresse du webhook de Home Assistant (son identifiant vaut secret) n'est JAMAIS renvoyée au
# navigateur : l'API rend {"regle": bool, "fin": "…"} (maison.Reglages(secrets=…)).
REGLAGES_SECRETS = ("ha_webhook",)
# Jamais dans une sauvegarde (maison.est_secret l'écarte déjà ; la liste le dit en clair).
EXCLUS_SAUVEGARDE = ("ha_webhook",)
# Les noms affichés des réglages (Réglages, Journal, Restaurer) : une seule table, rendue par GET /api/reglages (« noms »).
# Les réglages retirés en 1.41 (pas de la note, manuel ou automatique, temps des étapes) y restent : d'anciennes lignes du
# Journal et d'anciennes sauvegardes les citent.
REGLAGES_NOMS = {
    "pas_note": "Pas de la note", "ha_webhook": "Adresse du webhook de Home Assistant", "devoilement_auto": "Dévoilement automatique",
    "duree_depart": "Temps du départ", "duree_jury": "Temps du jury", "duree_public": "Temps par pays du public",
    "duree_revelation": "Durée maximum de la révélation", "duree_podium": "Temps du podium", "duree_selfie": "Selfie en grand",
    "duree_mode_emploi": "Mode d'emploi sur la télé", "sons": "Sons sur la télé", "volume_sons": "Volume des sons",
    "lumieres_salon": "Lumières du salon", "notre_pays": "Notre pays", "fond_carte": "Fond de carte de l'ouverture",
    "zooms_maisons": "Zooms un par un de l'ouverture", "ouverture_style": "Ouverture après le générique",
    "hymne_decalage_ms": "Décalage de l'hymne", "hymne_tag": "Tag des cartes postales", "signature": "Signature sous le 12", "hymne_reperes": "Repères de l'hymne",
    "devoilement_reperes": "Repères du dévoilement", "carte_arrivee": "Carte d'arrivée", "ecran_note": "Écran de note des invités", "arrivees": "Arrivées par habillage", "devoilement_video": "Dévoilement en vidéo", "paroles_toutes": "Traduire les paroles de toutes les éditions",
    "noms_habillages": "Noms des habillages des émissions", "titres_fichiers": "Noms des fichiers déposés", "calages_a_refaire": "Calages à refaire",
    "calages_musiques": "Calages des musiques gardées", "decors_videos": "Décors des vidéos d'avant le dévoilement", "ouverture_reperes": "Repères du sachet",
    **{f"{r}_{e}": f"{n}, {l}" for r, n in (("hymne_reperes", "Repères de l'hymne"), ("devoilement_reperes", "Repères du dévoilement"), ("ouverture_reperes", "Repères du sachet"))
       for e, l in (("demi1", "première demi-finale"), ("demi2", "seconde demi-finale"), ("finale", "finale"))}}
PAS_NOTE = 0.25              # 1.41 (choix du propriétaire, 23/12/2026) : toujours au quart de point, plus de réglage
LIRE_ANNEAU = None          # tests : un faux Anneau pour maison.lire_sauvegarde (argument lire=)
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _lire_generation(c: Config) -> int:
    try:
        return int((c.data / "session_generation").read_text().strip())
    except (OSError, ValueError):
        return 0


@asynccontextmanager
async def cycle(app: FastAPI):
    c = ETAT.get("cfg") or charger()
    c.data.mkdir(parents=True, exist_ok=True)
    preparer(c.data)
    # 1.33 : le Journal commun s'ouvre d'abord. Si sa base ne s'ouvre pas, l'appli démarre quand même (journal absent,
    # routes en 503, aucun geste empêché)
    ETAT["journal"] = app.state.journal = None
    try:
        ETAT["journal"] = app.state.journal = historique.Journal(c.data / "journal.db")
        ETAT["journal"].annuleur("reglage", _defaire_reglage)
        ETAT["journal"].annuleur("soiree", _defaire_soiree)
    except (OSError, sqlite3.Error) as exc:
        logging.getLogger("douze-points").warning("journal indisponible (%s)", maison.message_erreur(exc))
    reglages = maison.Reglages(c.data / "reglages.json", REGLAGES_DEFAUTS, REGLAGES_VARIABLES, REGLAGES_SECRETS)
    for k in reglages.repris:      # le nom de la clé seulement, jamais sa valeur
        _noter("reglage_repris", f"Réglage « {REGLAGES_NOMS.get(k, 'inconnu')} » repris de la stack (une seule fois).",
               "automatique", detail=f"Réglage repris de la stack : {REGLAGES_NOMS.get(k, 'inconnu')}")
    ETAT.update(cfg=c, reglages=reglages, sessions=Sessions(APPLI, c.password, _lire_generation(c)),
                debits=defaultdict(deque))
    # 1.33 : le dossier de données s'essaie d'abord (au démarrage puis toutes les heures) ; un refus fait échouer le tour,
    # jamais le démarrage
    maison.TACHES.declarer(TACHE_DONNEES, PERIODE_DONNEES_S)
    try:
        with maison.TACHES.tour(TACHE_DONNEES):
            verifier_donnees()
    except OSError:
        pass                                   # déjà dit : ETAT["donnees_ecriture"] vaut False, la tâche est en erreur
    # 1.4 (socle 0.9.0) : copie cohérente de douze-points.db chaque nuit (heure de Paris, maison.HEURES_COPIE)
    # vers <data>/copies ; c'est la seule tâche de fond de l'appli (tâche « copie-des-bases » dans /health).
    copie = asyncio.create_task(maison.planifier_copie(APPLI, [fichier(c.data)], c.data / "copies",
                                                       maison.HEURES_COPIE[APPLI]))
    envois = asyncio.create_task(_boucle_carnet())     # 1.5 : nouvel essai des soirées pas encore reçues par carnet
    # 1.6 : photos de la soirée vers Immich (nouvel essai toutes les 10 min), après ménage des fichiers orphelins
    nettoyer_photos()
    asyncio.get_running_loop().run_in_executor(None, _plaques_en_retard)     # 1.33.3 : logos déposés avant la 1.33.3
    # 1.21 : les sons de l'hôte déposés avant la 1.21 sont mis au niveau une fois (dans un fil : ffmpeg prend du temps)
    asyncio.get_running_loop().run_in_executor(None, _niveler_anciens)
    _caler_connus()                                    # 1.76
    _videos_oubliees()                                 # 1.72 : celles des soirées clôturées avant
    maison.TACHES.declarer(TACHE_IMMICH, PERIODE_IMMICH)
    photos = asyncio.create_task(_boucle_immich())
    taches = [copie, envois, photos, asyncio.create_task(_boucle_rappels()), asyncio.create_task(_boucle_tests()), asyncio.create_task(_boucle_paroles()), asyncio.create_task(_boucle_assemblage()), asyncio.create_task(surveiller_donnees())]
    j = ETAT["journal"]
    if j is not None:
        taches.append(asyncio.create_task(j.planifier_purge()))
        if ETAT.get("reprise_synchrone"):          # tests : tout est repris avant la première requête
            _reprendre_ancien_historique(j)
        else:
            taches.append(asyncio.create_task(_reprendre_en_fond(j)))     # le démarrage n'attend pas
    try:
        yield
    finally:
        for tache in taches:     # arrêt propre des boucles
            tache.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await tache


def _plaques_en_retard() -> None:
    """1.33.3 : les logos déposés avant la 1.33.3 n'ont pas de plaque calculée (NULL) : une mesure, une fois."""
    try:
        with base(cfg().data) as cx:
            restants = cx.execute("SELECT id, logo FROM soiree WHERE logo IS NOT NULL AND logo_plaque IS NULL").fetchall()
        for r in restants:
            plaque = ecran.plaque_logo(cfg().data / "images" / r["logo"])
            with base(cfg().data) as cx:
                cx.execute("UPDATE soiree SET logo_plaque=? WHERE id=? AND logo=?", (plaque, r["id"], r["logo"]))
    except Exception as e:  # noqa: BLE001 — jamais un échec au démarrage pour une plaque
        logging.getLogger("douze-points").warning("Plaques de logos non calculées : %s", type(e).__name__)


app = FastAPI(title=APPLI, version=__version__, lifespan=cycle, docs_url=None, redoc_url=None)


# ================================================================ sécurité

def _origine_permise(request: Request) -> None:
    """Origin / Sec-Fetch-Site ne doivent pas montrer un autre site (appliqué par la garde à toute écriture sous /api/,
    sauf /api/connexion). Sec-Fetch-Site est posé par le navigateur lui-même : fiable même derrière Tailscale Serve ou un
    relais qui réécrit Host. Sans lui (vieux navigateur, programme), on compare Origin et Host."""
    site = request.headers.get("sec-fetch-site")
    if site:
        if site not in ("same-origin", "none"):
            raise HTTPException(403, "Demande venue d'un autre site : refusée.")
        return
    origine = request.headers.get("origin")
    if origine:
        hote = origine.split("://", 1)[-1].split("/", 1)[0]
        if hote != request.headers.get("host"):
            raise HTTPException(403, "Demande venue d'un autre site : refusée.")


# 1.33 : d'où vient le geste, pour le Journal : l'écran de l'hôte (/api/…), un téléphone d'invité ou une autre appli
# (/invite/…, /externe/…), ou une tâche de fond (hors requête : « automatique »)
_ORIGINE: contextvars.ContextVar[str] = contextvars.ContextVar("douze_points_origine", default="automatique")


@app.middleware("http")
async def garde(request: Request, appel):
    chemin = request.url.path
    if chemin.startswith("/api/"):
        if chemin not in PUBLIQUES and not ETAT["sessions"].connecte(request.cookies) and not _ecran_permis(request):
            return JSONResponse({"detail": "Connexion nécessaire."}, status_code=401)
        # 1.33 : toute écriture venue d'un autre site est refusée, quelle que soit la route (session par cookie)
        if request.method not in ("GET", "HEAD", "OPTIONS") and chemin != "/api/connexion":
            try:
                _origine_permise(request)
            except HTTPException as exc:
                return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    elif chemin.startswith("/invite/") and "/api/" in chemin:
        # Porte invité : un plafond de demandes par téléphone (ou par adresse), sur une minute glissante
        # 1.3.3 : plafond par téléphone (en-tête X-Telephone, ou adresse) ET plafond par adresse (20 téléphones) :
        # changer d'en-tête à chaque demande ne contourne plus la limite ; la table est purgée
        adresse = request.client.host if request.client else "?"
        debits, t, limite = ETAT["debits"], time.monotonic(), cfg().limite_invite
        if len(debits) > 2000:
            for k in [k for k, f in debits.items() if not f or t - f[-1] > 60]:
                del debits[k]
        files = [(debits[("tel", request.headers.get("x-telephone") or adresse)], limite),
                 (debits[("adresse", adresse)], limite * 20)]
        for file, plafond in files:
            while file and t - file[0] > 60:
                file.popleft()
            if len(file) >= plafond:
                return JSONResponse({"detail": "Trop de demandes : attends un instant."}, status_code=429)
        for file, _ in files:
            file.append(t)
    jeton_origine = _ORIGINE.set("ecran" if chemin.startswith("/api/") else "externe")
    try:
        reponse = await appel(request)
    finally:
        _ORIGINE.reset(jeton_origine)
    if "/api/" in chemin:
        reponse.headers["Cache-Control"] = "no-store"
    return reponse


class LectureSeule(Exception):
    """Écriture refusée : l'appli tourne en lecture seule (Config.lecture_seule ; aucune variable ne la pose encore)."""


def exiger_ecriture(quoi: str = "") -> None:
    """À appeler en tête de toute route ou tout annuleur qui écrit chez un service extérieur. Douze points n'a pas de
    mode lecture seule : la garde existe pour le Journal commun, elle ne refuse rien tant que Config.lecture_seule est faux."""
    if ETAT["cfg"].lecture_seule:
        raise LectureSeule(f"Mode lecture seule : rien n'est écrit{' dans ' + quoi if quoi else ''}.")


@app.exception_handler(LectureSeule)
async def _lecture_seule(_: Request, exc: LectureSeule):
    return JSONResponse({"detail": str(exc)}, status_code=409)


# ================================================================ fiches « Connexion » (1.10.0, contrat 3, socle 0.10.0)
# GET /api/maison/services et POST /api/maison/services/{id}/verifier (session ou ANNEAU_CLE) : écran commun
# $lib/services/Services.svelte, et fiche « État » de l'Anneau. Essais légers : carnet relit la liste des fiches
# (lecture), Immich lit sa version et les permissions de la clé. Rien n'est écrit.

def _essai_carnet():
    return True, f"{len(carnet.personnes(cfg(), frais=True))} personnes lues."


def _essai_immich():
    PORTRAITS.clear()        # 1.16.1 : une permission ajoutée (lire les personnes) se voit dès la prochaine arrivée
    v = immich.verifier(cfg())
    detail = (f"Immich {v['version']}. " if v.get("version") else "") + (v.get("message") or "Clé et permissions en ordre.")
    return bool(v.get("ok")), detail


SERVICES = maison.Services(APPLI)
SERVICES.ajouter(
    "carnet", "carnet", genre="maison", cible="carnet",
    lit="Le prénom et le nom des fiches, pour choisir les invités en tapant leur nom, (1.16, carnet ≥ 3.8) la "
        "personne d'Immich liée, pour le portrait de la carte d'arrivée, et (1.21, carnet ≥ 3.9) le point de "
        "l'adresse de chaque fiche et la fiche « Ma fiche », pour les zooms de l'ouverture (jamais l'adresse écrite, "
        "rien d'écrit dans la base). Rien d'autre.",
    ecrit="Chaque soirée que tu clôtures : note moyenne, classement et podium de chaque invité, rangés sur sa fiche et "
          "dans le coffre Contacts. Un envoi raté est réessayé toutes les 10 minutes.",
    regle=lambda: carnet.regle(cfg()), reglage="DOUZE_POINTS_CARNET_URL et MAISON_JETON",
    essai=_essai_carnet, geste={"id": "renvoyer", "nom": "Renvoyer les soirées clôturées"})
SERVICES.ajouter(
    "immich", "Immich",
    lit="La version d'Immich, les permissions de la clé, et (1.16) le portrait des invités reliés à carnet pour leur "
        "carte d'arrivée sur la télé (la permission de lire les personnes).",
    ecrit="Les photos de la soirée, dans un album « AAAA-MM-JJ titre de la soirée », avec une description et les "
          "tags « Douze points » (et « Jumeaux de vote » pour les duos).",
    regle=lambda: immich.regle(cfg()), reglage="DOUZE_POINTS_IMMICH_URL et DOUZE_POINTS_IMMICH_CLE",
    essai=_essai_immich, reglages_lien=[("hymne_tag", REGLAGES_NOMS["hymne_tag"])])


def _essai_home_assistant():
    """1.15 : un vrai envoi depuis le conteneur, avec une phase « essai » que Home Assistant ignore ; son témoin
    (« Ignorée … : phase « essai » inconnue ») et son compteur de scènes reçues prouvent que l'envoi est arrivé
    (le webhook répond 200 même quand il refuse : la réponse seule ne prouve rien)."""
    url = str(_reglage_auto("ha_webhook") or "")
    code = lumieres.poster_httpx(url, {"type": "douze_points", "contrat": lumieres.CONTRAT, "phase": "essai"})
    return 200 <= code < 300, (f"Home Assistant a répondu {code}. Regarde le témoin du salon : il doit dire "
                               "« Ignorée … phase « essai » inconnue ».")


SERVICES.ajouter(
    "home-assistant", "Home Assistant",
    lit="Rien.",
    ecrit="Si « Lumières du salon » est oui : la mise en place des lampes au lancement du dévoilement, puis à chaque étape "
          "les couleurs du drapeau du pays qui reçoit des points, le vainqueur, et le retour à l'état d'avant. À chaque soirée démarrée : son numéro seul, qui met en pause la garde "
          "HDMI du salon jusqu'à 6 h. Jamais un prénom, une note ni un commentaire.",
    regle=lambda: bool(_reglage_auto("ha_webhook")), reglage="l'adresse du webhook, réglée plus bas sur cette fiche",
    essai=_essai_home_assistant,
    reglages_lien=[("ha_webhook", REGLAGES_NOMS["ha_webhook"]), ("lumieres_salon", "Lumières du salon pendant le dévoilement")])


def _essai_cartes():
    """1.21 : le style des tuiles se lit-il depuis le NAS ? (indice seulement : c'est l'écran télé qui charge les
    tuiles ; sans elles, l'ouverture garde la carte embarquée et saute les zooms)."""
    url = cfg().tuiles
    if not url:
        return False, "Aucun fond de carte réglé : l'ouverture se joue sans zoom."
    r = httpx.get(url, timeout=6, follow_redirects=True)
    r.raise_for_status()
    return True, "Le style des tuiles répond depuis le NAS. Les tuiles elles-mêmes sont lues par l'écran télé."


SERVICES.ajouter(
    "cartes", "Fonds de carte (OpenStreetMap)",
    lit="Rien côté serveur. L'écran télé lit les tuiles OpenStreetMap (OpenFreeMap, sans clé ni compte) pour "
        "les zooms de l'ouverture ; le fournisseur voit les zones zoomées. La carte "
        "d'Europe et les faisceaux sont embarqués dans l'appli et marchent sans Internet.",
    ecrit="Rien.", regle=lambda: bool(cfg().tuiles), reglage="DOUZE_POINTS_TUILES (facultatif)",
    essai=_essai_cartes)
def _modeles_du_pc(url: str) -> list[str]:
    r = httpx.get(f"{url}/api/tags", timeout=httpx.Timeout(5, connect=ia_adresses.CONNEXION_S))
    r.raise_for_status()
    try:
        return [str(m.get("name", "")) for m in r.json()["models"]]
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("liste des modèles absente") from exc


def _essai_ia_du_pc():
    """1.34 : l'IA du PC répond-elle, et le modèle réglé y est-il ? (GET /api/tags ; rien n'est demandé au modèle).
    1.34.1 : avec une adresse de secours, le Wi-Fi puis le câble sont essayés et la phrase dit lequel répond."""
    c = cfg()
    adresses = ia_adresses.Adresses(c.ollama_url, c.ollama_url_secours)
    voie = ""
    if adresses.secours:
        choisie, essais = adresses.verifier(_modeles_du_pc, toutes=True)
        if choisie is None:
            return False, str(ia_adresses.DeuxCoupees(essais[-1][2])) + "."
        url, noms, exc = choisie
        voie = ", " + adresses.voie(url)
        if url == adresses.principale and essais[-1][2] is not None:
            voie += " (le câble ne répond pas)"
    else:
        try:
            noms, exc = _modeles_du_pc(adresses.principale), None
        except (httpx.HTTPError, httpx.InvalidURL, OSError, ValueError) as e:
            noms, exc = None, e
    if exc is not None:
        return False, ia_panne.phrase(exc) + voie + "."
    complet = lambda m: m if ":" in m else m + ":latest"      # noqa: E731 — « x » et « x:latest » sont le même modèle
    if complet(c.ollama_modele) not in [complet(n) for n in noms]:
        return False, ia_panne.MODELE_ABSENT + voie + "."
    return True, "Le PC répond et le modèle réglé y est" + voie + "."


def _lire_github(adresse_: str) -> bytes:       # remplacé dans les tests : jamais de réseau
    """1.73 : un fichier public de GitHub. Ni clé, ni compte, ni redirection ; taille bornée."""
    with httpx.stream("GET", adresse_, timeout=8, follow_redirects=False, headers={"User-Agent": f"douze-points/{__version__}"}) as r:
        r.raise_for_status()
        morceaux, taille = [], 0
        for m in r.iter_bytes():
            taille += len(m)
            if taille > catalogue.TAILLE_MAX:
                raise ValueError("fichier trop gros")
            morceaux.append(m)
    return b"".join(morceaux)


def _catalogue() -> catalogue.Catalogue:
    if "catalogue" not in ETAT:
        ETAT["catalogue"] = catalogue.Catalogue(cfg().data / "catalogue", lambda a: _lire_github(a))
    return ETAT["catalogue"]


def _telecharger_github(adresse_: str, chemin: Path) -> None:       # remplacé dans les tests
    """1.74 : l'archive publique des paroles, écrite au fil de l'eau, taille bornée."""
    with httpx.stream("GET", adresse_, timeout=30, follow_redirects=False, headers={"User-Agent": f"douze-points/{__version__}"}) as r:
        r.raise_for_status()
        taille = 0
        with open(chemin, "wb") as f:
            for m in r.iter_bytes():
                taille += len(m)
                if taille > paroles.ARCHIVE_MAX:
                    raise ValueError("archive trop grosse")
                f.write(m)


def _paroles() -> paroles.Paroles:
    if "paroles" not in ETAT:
        ETAT["paroles"] = paroles.Paroles(cfg().data / "paroles", lambda a, c: _telecharger_github(a, c))
    return ETAT["paroles"]


def _essai_catalogue():
    c = _catalogue()
    c.rafraichir(force=True)
    if c.echecs:
        return False, (f"GitHub : {len(c.echecs)} fichier(s) sur {len(catalogue.TOUJOURS)} pas relus. "
                       + ("La dernière copie sert en attendant." if c.lignes("historique") else "Aucune copie pour l'instant."))
    annees = [int(r["year"]) for n in ("historique", "courant") for r in c.lignes(n) if str(r["year"]).isdigit()]
    return True, f"{len(annees)} chansons lues, de {min(annees)} à {max(annees)}."


SERVICES.ajouter(
    "catalogue-eurovision", "Éditions de l'Eurovision (GitHub)",
    lit="Les chansons, l'ordre de passage, les vrais votes, les liens YouTube et Spotify, les paroles et les informations de chaque édition, dans "
        "quatre dépôts publics (eurovision-ranker, eurovision-scraper, EurovisionAPI, eurovision-songs-audio-features), sans clé ni compte. "
        "La dernière copie est gardée sur le NAS.",
    ecrit="Rien.", regle=lambda: True, reglage="aucun", essai=_essai_catalogue)


SERVICES.ajouter(
    "ia-du-pc", "IA du PC (Ollama)",
    lit="Rien.",
    ecrit="Rien dans l'IA : elle reçoit seulement, pour écrire le message d'invitation, le nom de la soirée, sa date et son heure, les "
          "prénoms des invités attendus et qui est au jury ou dans le public. Jamais le lien des invités, une note ni un "
          "commentaire. PC éteint ou IA absente : dix messages tout prêts par ton.",
    regle=lambda: bool(cfg().ollama_url and cfg().ollama_modele),
    reglage="DOUZE_POINTS_OLLAMA_URL et DOUZE_POINTS_OLLAMA_MODELE",
    essai=_essai_ia_du_pc)
# Monté APRÈS la garde : le dernier middleware ajouté passe en premier.
maison.monter_services(app, SERVICES, lambda r: "sessions" in ETAT and ETAT["sessions"].connecte(r.cookies))


@app.middleware("http")
async def _meme_origine_des_fiches(request: Request, appel):
    """1.33 : « Vérifier » d'une fiche (POST /api/maison/services/{id}/verifier) est une écriture comme les autres : le
    contrôle de même origine de la garde passe AVANT la route du socle (ajouté après `monter_services`, donc plus extérieur).
    L'Anneau appelle depuis son serveur : aucun en-tête de navigateur, donc rien à refuser."""
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.url.path.startswith(maison.CHEMIN_SERVICES + "/"):
        try:
            _origine_permise(request)
        except HTTPException as exc:
            return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
    return await appel(request)


def _tuiles_a_traiter() -> list[dict]:
    """Contrat 4 (1.23.0, revu en 1.33) : les tuiles de l'écran « À traiter », lues par l'Anneau. Même calcul que l'écran
    (`a_traiter()`, la route `/api/a-traiter`) : les soirées dévoilées pas encore clôturées, puis ce qui bloque la prochaine
    soirée (l'hymne qui manque) et le dossier de données qui refuse l'écriture. Ce que l'hôte n'a plus à décider n'y est pas."""
    r = a_traiter()
    return [{"id": "a-cloturer", "nom": "Soirées à clôturer", "nombre": r["nombre"]},
            {"id": "hymne", "nom": "Hymne manquant", "nombre": len(r["hymne"])},
            {"id": ID_TUILE_DONNEES, "nom": "Dossier de données", "nombre": len(r["donnees"])}]


A_TRAITER = maison.monter_a_traiter(app, _tuiles_a_traiter,
                                    lambda r: "sessions" in ETAT and ETAT["sessions"].connecte(r.cookies), lien="#/a-traiter")


@app.middleware("http")
async def _oublier_a_traiter(request, appel):
    """Après tout geste qui écrit et réussit (dévoilement, vrais votes, clôture, suppression…), l'Anneau doit voir
    le nouveau nombre tout de suite : le calcul gardé 60 s est oublié."""
    reponse = await appel(request)
    if request.method not in ("GET", "HEAD", "OPTIONS") and request.url.path.startswith("/api/") and reponse.status_code < 400:
        A_TRAITER.oublier()
    return reponse


# ================================================================ Journal commun (1.33, charte § 11)
# Un seul historique, `journal.db`, routes du socle (GET /api/journal, POST /api/journal/{id}/annuler…). Une ligne par
# chose faite, en phrase française complète. Origine : « ecran » (un geste de l'hôte), « automatique » (une tâche de
# fond, la nuit, les essais), « externe » (un téléphone d'invité, une autre appli : /invite, /externe). L'origine vient
# de l'adresse de la requête (la garde pose _ORIGINE) ; hors requête : « automatique ». Jamais de secret ni de prénom
# dans une ligne. Sont annulables (« seulement si inchangé ») : les réglages, leur restauration et (1.35) le titre, la date
# et l'heure d'une soirée.
# L'ancienne table `journal` de la base (action, cible, détail) n'est plus écrite : elle est reprise sans perte.

NOMS_SONS = {"attente": "musique d'attente", "point": "points reçus", "douze": "douze points", "tambour": "tambour",
             "depasse": "pays dépassé", "fanfare": "fanfare du gagnant", "applaudissements": "applaudissements",
             "ouverture": "ouverture du sachet", "carte": "musique de la carte", "hymne": "hymne d'ouverture", "jury": "points du jury",
             "devoilement": "musique du dévoilement", "chant": "« On veut les notes ! »"}


def _noter(quoi: str, phrase: str, origine: str | None = None, service: str | None = None, avant: dict | None = None,
           apres: dict | None = None, annulable: bool = False, detail: str | None = None, maintenir: bool = False):
    """Écrit au Journal commun ; rend le numéro de la ligne (None si le journal est absent ou en panne : une panne du
    journal n'empêche jamais le geste, il est déjà fait)."""
    j = ETAT.get("journal")
    if j is None:
        return None
    try:
        return j.ecrire(quoi, phrase, origine or _ORIGINE.get(), service, avant=avant, apres=apres, annulable=annulable,
                        detail=detail, maintenir=maintenir)
    except Exception as exc:                                       # noqa: BLE001
        logging.getLogger("douze-points").warning("geste fait, mais non noté au journal (%s)", maison.message_erreur(exc))
        return None


def _dc(iso) -> str:
    """Date courte de la charte (« 20 déc. 2026 ») pour une phrase du Journal."""
    try:
        return historique.date_courte(iso)
    except ValueError:
        return str(iso)


def _soiree_nommee(cx, cible) -> str:
    """« Finale de démonstration » entre guillemets, ou « une soirée » si elle n'existe plus."""
    try:
        r = cx.execute("SELECT nom FROM soiree WHERE id=?", (int(cible),)).fetchone()
    except (TypeError, ValueError, sqlite3.Error):
        r = None
    return f"« {r['nom']} »" if r else "une soirée"


def _sons(cible) -> str:
    de, _, emission = str(cible).rpartition("_")
    if emission in EMISSIONS_A_PART and de in NOMS_SONS:          # 1.75
        return f"{NOMS_SONS[de]}, {NOMS_EMISSIONS[emission]}"
    return NOMS_SONS.get(str(cible), "un son")


# action → (phrase d'après (soirée nommée, cible, détail), service, origine imposée ou None)
PHRASES = {
    "reglage": (lambda s, c, d: f"Réglage modifié : {REGLAGES_NOMS.get(c, 'un réglage')}.", None, None),
    "reglage_repris": (lambda s, c, d: f"Réglage « {REGLAGES_NOMS.get(c, 'inconnu')} » repris de la stack (une seule fois).", None, "automatique"),
    "reglages_restaures": (lambda s, c, d: f"Réglages restaurés depuis la sauvegarde du {_dc(c)}.", None, None),
    "son_nivele": (lambda s, c, d: f"Son « {_sons(c)} » mis au niveau.", None, "automatique"),
    "son_remplace": (lambda s, c, d: f"Son « {_sons(c)} » remplacé par un fichier.", None, None),
    "son_retire": (lambda s, c, d: f"Son « {_sons(c)} » : retour au son de l'appli.", None, None),
    "son_garde_supprime": (lambda s, c, d: f"Un fichier gardé pour le son « {_sons(c)} » supprimé.", None, None),
    "police_deposee": (lambda s, c, d: "Police de l'hymne déposée.", None, None),
    "police_retiree": (lambda s, c, d: "Police de l'hymne retirée : Gloock revient.", None, None),
    "video_deposee": (lambda s, c, d: f"Vidéo « {_dire_video(c)} » déposée.", None, None),
    "video_retiree": (lambda s, c, d: f"Vidéo « {_dire_video(c)} » retirée.", None, None),
    "douze_depose": (lambda s, c, d: f"Le « 12 » de {(d or {}).get('ville', c)} déposé.", None, None),
    "douze_choisi": (lambda s, c, d: f"« 12 » de {s} : celui {({'ville': 'de la ville', 'pays': 'du pays', 'decor': 'du décor'}).get((d or {}).get('choix'), '?')}.", None, None),
    "douze_retire": (lambda s, c, d: f"Le « 12 » de {(d or {}).get('ville', c)} retiré.", None, None),
    "film_decor_illisible": (lambda s, c, d: f"La télé n'a pas pu lire « {_dire_video(c)} » : la vidéo en cœurs a pris la suite.", None, "automatique"),
    "concours_retire": (lambda s, c, d: f"Concours « {(d or {}).get('nom', '?')} » retiré de la liste proposée.", None, None),
    "image_retiree": (lambda s, c, d: f"Image « {(d or {}).get('sorte', '?')} » retirée de {s}.", None, None),
    "film_retire": (lambda s, c, d: f"Film de l'ouverture de {s} retiré.", None, None),
    "invite_retire": (lambda s, c, d: "Un invité retiré de la liste (gardé dans les archives).", None, None),
    "habillage_choisi": (lambda s, c, d: f"Habillage de la télé de {s} : « {(d or {}).get('nom', '?')} ».", None, None),
    "habillage_garde": (lambda s, c, d: f"Habillage « {(d or {}).get('nom', '?')} » ajouté.", None, None),
    "habillage_essaye": (lambda s, c, d: f"Habillage « {(d or {}).get('nom', '?')} » essayé dans une soirée test.", None, None),
    "habillage_supprime": (lambda s, c, d: f"Habillage « {(d or {}).get('nom', '?')} » supprimé.", None, None),
    "configuration_exportee": (lambda s, c, d: "Configuration exportée dans un fichier.", None, None),
    "configuration_importee": (lambda s, c, d: "Configuration importée depuis un fichier.", None, None),
    "soiree_creee": (lambda s, c, d: f"Soirée {s} créée.", None, None),
    "soiree_modifiee": (lambda s, c, d: f"Soirée {s} modifiée.", None, None),
    "chanson_ajoutee": (lambda s, c, d: f"Chanson ajoutée à {s}.", None, None),
    "chanson_retiree": (lambda s, c, d: f"Chanson retirée de {s}.", None, None),
    "ordre_modifie": (lambda s, c, d: f"Ordre de passage de {s} modifié.", None, None),
    "papier": (lambda s, c, d: f"Un invité de {s} note sur papier." if (d or {}).get("papier") else
               f"Un invité de {s} ne note plus sur papier.", None, None),
    "saisie_papier": (lambda s, c, d: f"Grille papier recopiée pour un invité de {s}.", None, None),
    "prenom_libere": (lambda s, c, d: f"Un prénom libéré dans {s} : le téléphone qui le tenait perd la main.", None, None),
    "soiree_ouverte": (lambda s, c, d: f"Soirée {s} ouverte aux invités.", None, None),
    "ouverture": (lambda s, c, d: f"Ouverture de {s} rejouée." if (d or {}).get("rejouee") else f"Ouverture de {s} jouée.", None, None),
    "film_devoilement": (lambda s, c, d: f"Vidéo du dévoilement de {s} prête.", None, None),
    "film_ouverture": (lambda s, c, d: f"Film de l'ouverture de {s} tourné.", None, None),
    "soiree_lancee": (lambda s, c, d: f"Lancement de {s}.", None, None),
    "etape_precedente": (lambda s, c, d: f"{s} : retour à une étape précédente (Dépannage).", None, None),
    "commencee_sans": (lambda s, c, d: f"{s} commencée sans attendre {(d or {}).get('absents', 0)} invité(s).", None, None),
    "fin_de_soiree": (lambda s, c, d: f"Fin de soirée de {s}.", None, None),
    "devoilement_lance": (lambda s, c, d: f"Dévoilement de {s} lancé.", None, None),
    "defilement_en_pause": (lambda s, c, d: f"Défilement du dévoilement de {s} mis en pause : plus personne ne regardait.", None, "automatique"),
    "devoilement_termine_seul": (lambda s, c, d: f"Dévoilement de {s} terminé seul.", None, "automatique"),
    "soiree_cloturee": (lambda s, c, d: f"Soirée {s} clôturée : résultat officiel n° {(d or {}).get('version', '?')}.", None, None),
    "soiree_supprimee": (lambda s, c, d: f"Soirée {(d or {}).get('nom') and '« ' + d['nom'] + ' »' or s} supprimée ; "
                                         "une copie de la base est gardée dans les sauvegardes.", None, None),
    "carnet_envoye": (lambda s, c, d: f"Soirée {s} envoyée à carnet.", "carnet", "automatique"),
    "carnet_en_attente": (lambda s, c, d: f"Soirée {s} gardée : nouvel envoi à carnet dans 10 minutes.", "carnet", "automatique"),
    "photo_apero": (lambda s, c, d: f"Photo de l'apéro de {s} déposée.", None, None),
    "arrivee": (lambda s, c, d: f"Un invité de {s} est arrivé (carte d'arrivée).", None, "externe"),
    "photo_arrivee": (lambda s, c, d: "Photo d'arrivée d'un invité choisie dans Immich.", "immich", None),
    "photo_taguee": (lambda s, c, d: "Une photo d'invité ajoutée au générique (tag posé dans Immich).", "immich", None),
    "photo_detaguee": (lambda s, c, d: "Une photo d'invité retirée du générique (tag enlevé dans Immich).", "immich", None),
    "photo_recue": (lambda s, c, d: f"Photo reçue d'un invité de {s}.", None, "externe"),
    "photo_en_attente": (lambda s, c, d: "Une photo n'est pas partie dans Immich : nouvel essai dans 10 minutes.", "immich", "automatique"),
    "album_cree": (lambda s, c, d: f"Album Immich créé pour {s}.", "immich", "automatique"),
    "photo_perdue": (lambda s, c, d: "Une photo est abandonnée après trop d'essais ratés.", "immich", "automatique"),
    "generique_attend": (lambda s, c, d: f"Le générique de {s} attend son film ({'collage du générique' if (d or {}).get('etat') == 'montage' else 'le PC le tourne encore'}).", None, "automatique"),
    "video_remplacee": (lambda s, c, d: f"Vidéo du dévoilement de {s} remplacée dans l'album par celle avec les bruitages." if not (d or {}).get("refus") else
                        f"Vidéo du dévoilement de {s} ajoutée avec les bruitages ; Immich n'a pas voulu retirer l'ancienne ({d['refus']}).", "immich", "automatique"),
    "video_vers_album": (lambda s, c, d: f"Vidéo du dévoilement de {s} envoyée dans l'album.", "immich", "automatique"),
    "film_vers_album": (lambda s, c, d: f"Film de l'ouverture de {s} envoyé dans l'album.", "immich", "automatique"),
    "film_visages": (lambda s, c, d: f"Visages reconnus posés sur le film de {s}.", "immich", "automatique"),
}


def _phrase(cx, action: str, cible: str, detail: dict | None) -> tuple[str, str | None, str | None]:
    """(phrase, service, origine imposée) d'un geste de l'ancien vocabulaire (action, cible, détail)."""
    faire, service, origine = PHRASES.get(action) or (None, None, None)
    if faire is None:
        return f"{str(action).replace('_', ' ').capitalize()}.", None, None
    return faire(_soiree_nommee(cx, cible), cible, detail), service, origine


def journal(cx, action: str, cible: str = "", detail: dict | None = None) -> None:
    """Écrit un geste au Journal commun (l'ancienne signature est gardée : `cx` sert à nommer la soirée). Jamais de
    prénom, de note ni de secret : des numéros seulement, dans le détail replié."""
    phrase, service, origine = _phrase(cx, action, cible, detail)
    technique = json.dumps(detail, ensure_ascii=False, sort_keys=True) if detail else None
    _noter(action, phrase, origine, service, detail=f"Geste « {action} »" + (f" · {technique}" if technique else ""))


# ---- reprise de l'ancienne table `journal` : sans perte, sans doublon (une clé PAR ligne, jamais de marque globale)

def _cle_reprise(r: dict) -> str:
    """Clé stable d'une ancienne ligne : son numéro, son action, sa date et son texte (empreinte). Une base restaurée en
    arrière réutilise des numéros pour d'autres lignes : sans l'empreinte, celles-ci seraient prises pour déjà reprises."""
    graine = "\x1f".join(str(r.get(k) or "") for k in ("id", "action", "date", "cible", "detail"))
    return f"douze-points-{r['id']}-{hashlib.sha1(graine.encode()).hexdigest()[:12]}"


def _ligne_ancienne(cx, r: dict) -> dict:
    """Une ligne de l'ancienne table → une ligne du Journal commun (non annulable, jamais purgée)."""
    try:
        detail = json.loads(r.get("detail") or "{}")
    except ValueError:
        detail = {}
    if not isinstance(detail, dict):
        detail = {}
    action, cible = str(r.get("action") or ""), str(r.get("cible") or "")
    phrase, service, origine = _phrase(cx, action, cible, detail)
    if action == "reglage":
        phrase = f"Réglage modifié : {REGLAGES_NOMS.get(cible, 'un réglage')}."
        detail = {k: v for k, v in detail.items() if cible != "ha_webhook"}
    technique = json.dumps(detail, ensure_ascii=False, sort_keys=True) if detail else ""
    return {"phrase": phrase, "le": r.get("date"), "origine": origine or "ecran", "service": service,
            "detail": f"Ancien historique, geste « {action} »" + (f" · {technique}" if technique else "")}


def _cles_migrees(j) -> set[str]:
    """Les clés de reprise déjà posées dans journal.db (table `migrations` du module commun)."""
    try:
        c = sqlite3.connect(f"file:{j.chemin}?mode=ro", uri=True, timeout=5)
        try:
            return {r[0] for r in c.execute("SELECT cle FROM migrations")}
        finally:
            c.close()
    except sqlite3.Error:
        return set()


def _lignes_a_reprendre(j) -> list[dict]:
    deja = _cles_migrees(j)
    with lecture(cfg().data) as cx:
        anciennes = [dict(r) for r in cx.execute("SELECT id, date, action, cible, detail FROM journal ORDER BY id")]
        return [{**_ligne_ancienne(cx, r), "_cle": _cle_reprise(r)} for r in anciennes if _cle_reprise(r) not in deja]


def _reprendre_lot(j, lot: list[dict]) -> int:
    return sum(j.migrer([{k: v for k, v in x.items() if k != "_cle"}], x["_cle"]) for x in lot)


TAILLE_LOT_REPRISE = 200


def _reprendre_ancien_historique(j) -> int:
    """Reprise sans perte d'un seul tenant (tests, petites bases) : chaque ancienne ligne entre au Journal commun, NON
    annulable et jamais purgée. Toute erreur est notée, jamais bloquante. Rend le nombre de lignes reprises."""
    try:
        return _reprendre_lot(j, _lignes_a_reprendre(j))
    except Exception as exc:                                       # noqa: BLE001
        logging.getLogger("douze-points").warning("reprise de l'ancien historique ratée (%s)", maison.message_erreur(exc))
        return 0


async def _reprendre_en_fond(j, lot: int = TAILLE_LOT_REPRISE) -> int:
    """La même reprise, hors du démarrage : par lots, dans un fil, l'appli répond (/health) pendant ce temps."""
    repris = 0
    try:
        restantes = await asyncio.to_thread(_lignes_a_reprendre, j)
        for i in range(0, len(restantes), lot):
            repris += await asyncio.to_thread(_reprendre_lot, j, restantes[i:i + lot])
            await asyncio.sleep(0)
    except asyncio.CancelledError:
        raise
    except Exception as exc:                                       # noqa: BLE001
        logging.getLogger("douze-points").warning("reprise de l'ancien historique ratée (%s)", maison.message_erreur(exc))
    return repris


def _defaire_reglage(avant, apres) -> None:
    """Annuleur du Journal (réglages et restauration) : remet les anciennes valeurs SEULEMENT si les valeurs actuelles
    sont encore celles de la ligne. Permis en lecture seule : les réglages sont internes à l'appli (charte § 8)."""
    avant, apres = dict(avant or {}), dict(apres or {})
    if not apres:
        raise historique.PlusAnnulable("Cette ligne ne peut plus être annulée.")
    # 1.41 : une ligne d'avant la 1.41 peut citer un réglage retiré (pas de la note, temps des étapes) : plus rien à remettre
    if any(k not in REGLAGES_DEFAUTS for k in apres):
        raise historique.PlusAnnulable("Ce réglage n'existe plus : rien n'a été remis.")
    try:
        ETAT["reglages"].changer_si(apres, avant)
    except maison.ValeurChangee as exc:
        raise historique.PlusAnnulable("Ce réglage a changé depuis : rien n'a été remis.") from exc
    except (TypeError, ValueError) as exc:
        raise historique.PlusAnnulable("Ce réglage ne peut plus être remis.") from exc


SOIREE_ANNULABLE = {"nom": "titre", "date": "date", "heure": "heure"}       # colonne → nom dans la phrase du Journal


def _defaire_soiree(avant, apres) -> None:
    """Annuleur du Journal (titre, date, heure d'une soirée) : remet les anciennes valeurs SEULEMENT si les valeurs
    actuelles sont encore celles de la ligne ; la date et l'heure ne bougent plus une fois le dévoilement commencé."""
    avant, apres = dict(avant or {}), dict(apres or {})
    cles = [k for k in SOIREE_ANNULABLE if k in apres]
    if not cles or "soiree" not in apres:
        raise historique.PlusAnnulable("Cette ligne ne peut plus être annulée.")
    with base(cfg().data) as cx:
        s = cx.execute("SELECT * FROM soiree WHERE id=?", (apres["soiree"],)).fetchone()
        if not s or any(s[k] != apres[k] for k in cles):
            raise historique.PlusAnnulable("Cette soirée a changé depuis : rien n'a été remis.")
        if {"date", "heure"} & set(cles) and s["etat"] not in MODIFIABLE:
            raise historique.PlusAnnulable("Le dévoilement a commencé : la date et l'heure ne changent plus.")
        for k in cles:                                  # colonnes de SOIREE_ANNULABLE seulement
            cx.execute(f"UPDATE soiree SET {k}=? WHERE id=?", (avant.get(k), s["id"]))


# ================================================================ public

@app.get("/health")
def sante(request: Request):
    """Pour la tuile de l'Anneau : des nombres, aucun nom. 1.4 : + version_socle, taches, copie_base (socle 0.9.0) ;
    messages d'erreur des tâches seulement avec le jeton commun MAISON_JETON ou une session."""
    with base(cfg().data) as cx:
        archivees = cx.execute("SELECT COUNT(*) FROM soiree WHERE etat IN ('devoilee','archivee') AND test=0").fetchone()[0]
        en_cours = cx.execute("SELECT id FROM soiree WHERE etat IN ('ouverte','devoilement') AND test=0 ORDER BY id DESC").fetchone()
        attendus = cx.execute("SELECT COUNT(*) FROM participation WHERE soiree_id=? AND etat IN ('attendu','en_cours')",
                              (en_cours["id"],)).fetchone()[0] if en_cours else 0
    sessions = ETAT.get("sessions")
    return {"ok": True, "version": __version__, "soirees": archivees,
            "soiree_en_cours": bool(en_cours), "classements_attendus": attendus,
            **maison.sante(request, jeton_commun=maison.jetons(),
                           session_ok=bool(sessions and sessions.connecte(request.cookies)))}


# ================================================================ dossier de données et changelog (1.33)

def _essai_ecriture(dossier) -> str:
    """Écrit un fichier d'essai puis l'efface. « ok » ; « ecriture » : l'écriture est refusée (volume plein, en lecture
    seule, parti) ; « effacement » : l'écriture passe mais le fichier d'essai ne s'efface pas (le dossier reste utilisable)."""
    essai = dossier / ".essai-ecriture"
    try:
        essai.write_text("ok")
    except OSError:
        return "ecriture"
    try:
        essai.unlink()
    except OSError:
        return "effacement"
    return "ok"


def _inscriptible(dossier) -> bool:
    resultat = _essai_ecriture(dossier)
    if resultat == "effacement":
        logging.getLogger("douze-points").warning("le dossier de données accepte l'écriture mais pas l'effacement du fichier d'essai")
    return resultat != "ecriture"


TACHE_DONNEES = "ecriture-du-dossier"
PERIODE_DONNEES_S = 3600
ID_TUILE_DONNEES = "donnees"


def verifier_donnees() -> bool:
    """Essaie d'écrire dans le dossier de données (fichier d'essai créé puis retiré) et garde le résultat dans ETAT.
    Au démarrage, puis toutes les heures (tâche « ecriture-du-dossier »). Un refus devient une tuile « À traiter », ET
    le tour échoue (OSError) : la tâche passe en erreur dans /health. Un fichier d'essai qui ne s'efface pas n'est pas
    un refus d'écriture (avertissement seulement)."""
    c = ETAT.get("cfg")
    if c is None:
        return False
    avant = ETAT.get("donnees_ecriture")
    ok = _inscriptible(c.data)
    ETAT["donnees_ecriture"] = ok
    if avant is not ok:
        A_TRAITER.oublier()                  # l'« À traiter » se recalcule à la prochaine lecture
    if not ok:
        logging.getLogger("douze-points").warning("le dossier de données refuse l'écriture")
        raise OSError("le dossier de données refuse l'écriture")
    return ok


async def surveiller_donnees(dormir=asyncio.sleep, tours: int | None = None) -> None:
    """Boucle d'une heure (tâche régulière du registre TACHES) ; `dormir` et `tours` servent aux tests."""
    fait = 0
    while tours is None or fait < tours:
        await dormir(PERIODE_DONNEES_S)
        try:
            async with maison.TACHES.tour_async(TACHE_DONNEES):
                await asyncio.to_thread(verifier_donnees)
        except Exception as exc:                                  # noqa: BLE001 — la boucle ne meurt pas
            logging.getLogger("douze-points").warning("essai d'écriture du dossier de données raté (%s)", maison.message_erreur(exc))
        fait += 1


@app.get("/api/etat")
def etat_donnees():
    """1.33 : {donnees_ecriture, lecture_seule}. `donnees_ecriture` faux : le dossier de données refuse l'écriture
    (tuile « À traiter » `donnees`). Douze points n'a pas de mode lecture seule : `lecture_seule` vaut faux."""
    return {"donnees_ecriture": bool(ETAT.get("donnees_ecriture", True)), "lecture_seule": cfg().lecture_seule,
            "origine_lecture_seule": ""}


CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"    # dans l'image : /app/CHANGELOG.md (Dockerfile)


@app.get("/api/changelog")
def changelog():
    """Les 10 dernières versions (Markdown brut, jamais d'HTML) : {"version", "versions": [{version, date, titre, texte}]}."""
    return {"version": __version__, "versions": maison.lire_changelog(cfg().changelog or CHANGELOG, 10)}


# ================================================================ connexion (régie)

@app.get("/api/session")
def session(request: Request):
    s = ETAT["sessions"]
    if not s.connecte(request.cookies) and s.ecran_valide(request.cookies.get(auth.COOKIE_ECRAN)):
        return {"connecte": True, "ecran": True, "version": __version__}          # 1.47 : l'écran télé seul
    return {"connecte": s.connecte(request.cookies), "version": __version__,
            "adresse": adresse(), "notification": bool(ETAT["reglages"].get("ha_webhook")),
            "carnet": carnet.regle(cfg()),
            "terre_en_choix": cfg().terre_en_choix}      # 1.30 : variable de la stack, pas un réglage (jamais sauvegardé)


@app.post("/api/connexion")
async def connexion(request: Request, corps: dict = Body(...)):
    s = ETAT["sessions"]
    if cfg().attente_connexion:
        await asyncio.sleep(s.attente())
    if not s.verifier_mot_de_passe(str(corps.get("mot_de_passe", ""))):
        raise HTTPException(401, "Mot de passe incorrect.")
    r = JSONResponse({"ok": True})
    r.set_cookie(s.cookie, s.creer(), max_age=DUREE, httponly=True, samesite="strict", secure=en_https(request))
    return r


@app.post("/api/deconnexion")
def deconnexion():
    s = ETAT["sessions"]
    s.generation += 1
    try:
        (cfg().data / "session_generation").write_text(str(s.generation))
    except OSError:
        pass  # volume en lecture seule : la déconnexion vaut jusqu'au prochain redémarrage
    r = JSONResponse({"ok": True})
    r.delete_cookie(s.cookie)
    r.delete_cookie(COMMUN)      # « Se déconnecter » ferme aussi la connexion commune
    return r


# ================================================================ lectures communes

def _soiree(cx, soiree_id: int):
    s = cx.execute("SELECT * FROM soiree WHERE id=?", (soiree_id,)).fetchone()
    if not s:
        raise HTTPException(404, "Soirée inconnue.")
    return s


def _chansons(cx, soiree_id: int) -> list[dict]:
    return [dict(r) for r in cx.execute(
        "SELECT id, ordre, pays, code_pays, artiste, titre, officiel_jury, officiel_public, officiel_rang, officiel_qualifie, "
        "hors_points, statut, lien_youtube, lien_spotify, lien_apple FROM chanson WHERE soiree_id=? ORDER BY ordre", (soiree_id,))]


# ================================================================ 1.12 : notre pays, sans points
# Choix du propriétaire (21/11/2026) : comme au concours, on ne vote pas pour son propre pays. Les invités notent, commentent
# et classent notre pays comme les autres ; ses points glissent à la chanson suivante de leur classement. Il sort du
# tableau des points, du dernier vote du public et du podium ; un écran « Et notre pays ? » suit le podium (moyenne
# du groupe, place aux notes). Notre pays est lu dans les réglages tant que la soirée est ouverte, puis figé au
# dévoilement (colonne chanson.hors_points) : les soirées déjà dévoilées ne bougent pas.
CODES_PAYS: dict[str, str] = json.loads((Path(__file__).parent / "pays_codes.json").read_text(encoding="utf-8"))


def notre_pays() -> str:
    return str(_reglage_auto("notre_pays") or "").upper()


def code_de(c: dict) -> str:
    """Le code à deux lettres d'une chanson : son drapeau, sinon son nom (même table que l'interface)."""
    code = (c.get("code_pays") or CODES_PAYS.get(cle_pays(str(c.get("pays") or "")), "")).upper()
    return code if re.fullmatch(r"[A-Z]{2}", code) else ""


def exclues(s, chansons: list[dict]) -> set[int]:
    """Les chansons de notre pays : d'après le réglage avant le dévoilement, d'après la base ensuite."""
    if s["etat"] in ("brouillon", "ouverte"):
        code = notre_pays()
        return {c["id"] for c in chansons if code and code_de(c) == code}
    return {c["id"] for c in chansons if c.get("hors_points")}


def _avec_marque(chansons: list[dict], hors: set[int]) -> list[dict]:
    return [{**c, "hors_points": c["id"] in hors} for c in chansons]


def _notre_pays_bilan(chansons: list[dict], hors: set[int], notes: dict[int, dict[int, int]]) -> list[dict]:
    """« Et notre pays ? » : pour chaque chanson exclue, la moyenne des notes du groupe (sur 20), la place qu'elle
    aurait eue d'après les moyennes, et le nombre de chansons notées."""
    sommes: dict[int, list[int]] = defaultdict(list)
    for n in notes.values():
        for c, v in n.items():
            sommes[c].append(v)
    moyennes = {c["id"]: (sum(sommes[c["id"]]) / len(sommes[c["id"]]) / ECHELLE if sommes[c["id"]] else None)
                for c in chansons}
    return [{"chanson": c, "moyenne": None if moyennes.get(c) is None else round(moyennes[c], 2),
             "place_notes": place_aux_notes(moyennes, c), "sur": sum(1 for v in moyennes.values() if v is not None),
             "notes": len(sommes[c])} for c in sorted(hors, key=lambda x: next(ch["ordre"] for ch in chansons if ch["id"] == x))]


def _notes(cx, participation_id: int) -> dict[int, int]:
    return {r["chanson_id"]: r["valeur"] for r in
            cx.execute("SELECT chanson_id, valeur FROM note WHERE participation_id=?", (participation_id,))}


# 1.72 (demande du propriétaire du 31/12/2026) : le « petit plus », pour départager deux chansons à la même note, et pourquoi
PLUS = ("artiste", "scenique", "voix", "melodie", "costumes", "langue", "emotion")


def lire_plus(v) -> str | None:
    """Ce que le téléphone envoie (null, ou une liste de raisons, vide permise) → ce qui est gardé."""
    if v is None or v is False:
        return None
    if not isinstance(v, list) or any(x not in PLUS for x in v):
        raise HTTPException(422, "Raison inconnue.")
    return ",".join(x for x in PLUS if x in v)


def dire_plus(v: str | None) -> list[str] | None:
    return None if v is None else [x for x in v.split(",") if x in PLUS]


def _plus(cx, participation_id: int) -> set[int]:
    return {r["chanson_id"] for r in cx.execute("SELECT chanson_id FROM note WHERE participation_id=? AND plus IS NOT NULL", (participation_id,))}


def _ordre(cx, participation, chansons: list[dict]) -> list[int]:
    """Le classement d'un invité : le sien s'il a déplacé une chanson, sinon celui de ses notes."""
    notes, plus = _notes(cx, participation["id"]), _plus(cx, participation["id"])
    passage = {c["id"]: c["ordre"] for c in chansons}
    if not participation["classement_main"]:
        return classement_par_notes(notes, passage, plus)
    ordre = [r["chanson_id"] for r in cx.execute(
        "SELECT chanson_id FROM classement WHERE participation_id=? ORDER BY rang", (participation["id"],))
        if r["chanson_id"] in notes]
    for c in classement_par_notes(notes, passage, plus):      # filet : une chanson notée absente de l'ordre
        ordre = inserer(ordre, c, notes, plus)
    return ordre


def _ecrire_ordre(cx, participation_id: int, ordre: list[int]) -> None:
    cx.execute("DELETE FROM classement WHERE participation_id=?", (participation_id,))
    cx.executemany("INSERT INTO classement(participation_id, chanson_id, rang) VALUES(?,?,?)",
                   [(participation_id, c, i + 1) for i, c in enumerate(ordre)])


def _participants(cx, soiree_id: int) -> list[dict]:
    """Qui est attendu, arrivé, a envoyé : jamais de note."""
    lignes = cx.execute(
        "SELECT p.id, i.prenom, i.jury, i.actif, p.etat, p.jeton_telephone IS NOT NULL AS pris, p.papier, p.carte_le, "
        "(SELECT COUNT(*) FROM note n WHERE n.participation_id=p.id) AS notees "
        "FROM participation p JOIN invite i ON i.id=p.invite_id WHERE p.soiree_id=? ORDER BY i.prenom COLLATE NOCASE",
        (soiree_id,))
    return [{"id": r["id"], "prenom": r["prenom"], "jury": bool(r["jury"]), "actif": bool(r["actif"]), "etat": r["etat"], "pris": bool(r["pris"]),
             "notees": r["notees"], "papier": bool(r["papier"]),       # 1.17 : grille papier
             # 1.19 : arrivé = photo de sa carte choisie sur son téléphone (ou déjà des notes, une grille papier, un envoi)
             "arrive": bool(r["carte_le"]) or r["notees"] > 0 or bool(r["papier"]) or r["etat"] == "envoye"}
            for r in lignes]


def _images(s) -> dict:
    """Pour chaque image de l'évènement : absente (None), ou le nom de son fichier (il change à chaque dépôt,
    ce qui sert de version pour que les écrans rechargent la nouvelle)."""
    # 1.33.3 : « logo_plaque » = la couleur de la plaque posée sous un logo détouré trop proche du fond (vide : aucune)
    sortie = {sorte: s[sorte] for sorte in IMAGES}
    plaque = s["logo_plaque"] if "logo_plaque" in s.keys() else ""
    sortie["logo_plaque"] = (plaque or "") if s["logo"] else ""
    return sortie


def _habillage(s, cx=None, codes=None) -> dict | None:
    """1.51 : l'habillage d'une soirée, avec les codes de ses pays si on les lit (2021 Rotterdam les pose sur sa carte)."""
    h = habillages.resolu(s)
    if h and codes is None and cx is not None:
        codes = [c["code"] for c in _pays_de_la_soiree([dict(r) for r in cx.execute("SELECT * FROM chanson WHERE soiree_id=? ORDER BY ordre", (s["id"],))])]
    return {**h, "pays": codes} if h and codes else h


def _resume(s) -> dict:
    return {"id": s["id"], "concours": s["concours"], "annee": s["annee"], "emission": s["emission"],
            "date": s["date"], "heure": s["heure"], "cree_le": s["cree_le"], "nom": s["nom"], "ville": s["ville"], "pays_hote": code_hote(s), "etat": s["etat"],
            "images": _images(s), "habillage": _habillage(s), "douze": douze_a_l_ecran(s), "test": bool(s["test"]), "effacee_le": _fin_du_test(s) if s["test"] else ""}


def _format_image(contenu: bytes):
    if contenu[:4] == b"RIFF" and contenu[8:12] == b"WEBP":
        return "webp", "image/webp"
    for debut, extension, type_mime in SIGNATURES:
        if contenu.startswith(debut):
            return extension, type_mime
    return None


def _servir_image(s, sorte: str):
    if sorte not in IMAGES or not s[sorte]:
        raise HTTPException(404, "Pas d'image.")
    fichier = cfg().data / "images" / s[sorte]
    if not fichier.is_file():
        raise HTTPException(404, "Pas d'image.")
    return FileResponse(fichier, headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"})


# ================================================================ régie : invités

@app.get("/api/invites")
def invites():
    with lecture(cfg().data) as cx:        # 1.13.1 : lecture seule
        return [{"id": r["id"], "prenom": r["prenom"], "actif": r["actif"], "jury": bool(r["jury"])}
                for r in cx.execute("SELECT id, prenom, actif, jury FROM invite ORDER BY prenom COLLATE NOCASE")]


def _prenom(corps: dict) -> str:
    prenom = " ".join(str(corps.get("prenom", "")).split())[:40]
    if not prenom:
        raise HTTPException(422, "Il faut un prénom.")
    return prenom


@app.post("/api/invites")
def invite_ajouter(corps: dict = Body(...)):
    """Un prénom tapé à la main, ou une personne choisie dans carnet (`carnet_id`). De carnet, Douze points ne
    garde que le prénom (avec l'initiale du nom si le prénom est déjà pris) et le numéro de la fiche."""
    carnet_id = str(corps.get("carnet_id") or "")
    with base(cfg().data) as cx:
        pris = lambda p: cx.execute("SELECT 1 FROM invite WHERE prenom=? COLLATE NOCASE AND actif=1", (p,)).fetchone()
        if carnet_id:
            deja = cx.execute("SELECT id FROM invite WHERE carnet_id=?", (carnet_id,)).fetchone()
            if deja:        # déjà venu : le même invité, remis dans la liste s'il en avait été retiré
                cx.execute("UPDATE invite SET actif=1 WHERE id=?", (deja["id"],))
                return {"id": deja["id"]}
            personne = next((p for p in _carnet(carnet.personnes) if p["carnet_id"] == carnet_id), None)
            if not personne:
                raise HTTPException(404, "Cette personne n'est plus dans carnet.")
            prenom = personne["prenom"][:40]
            if pris(prenom) and carnet.initiale(personne):
                prenom = f"{prenom} {carnet.initiale(personne)}."[:40]
        else:
            prenom = _prenom(corps)
        if pris(prenom):
            raise HTTPException(409, "Ce prénom est déjà dans la liste : ajoute une initiale pour les distinguer.")
        personne_id = (personne.get("personne_id") or None) if carnet_id else None    # 1.5 : identifiant maison
        return {"id": cx.execute("INSERT INTO invite(prenom, carnet_id, personne_id, cree_le) VALUES(?,?,?,?)",
                                 (prenom, carnet_id or None, personne_id, maintenant())).lastrowid}


def _carnet(lecture, *suite):
    """Un appel à carnet, avec une réponse claire s'il ne répond pas."""
    try:
        return lecture(cfg(), *suite)
    except Exception as e:      # carnet arrêté, jeton refusé, réseau : la soirée se prépare quand même à la main
        raise HTTPException(502, f"carnet ne répond pas ({type(e).__name__}) : ajoute le prénom à la main.")


@app.get("/api/carnet/personnes")
def carnet_personnes(q: str = ""):
    """Les personnes de carnet dont le prénom ou le nom commence par ce qui est tapé (huit au plus)."""
    if not carnet.regle(cfg()):
        return {"relie": False, "personnes": []}
    # 1.16 : l'identifiant Immich reste dans le serveur (il ne sert qu'au portrait de la carte d'arrivée) ; 1.21 : le lieu aussi
    return {"relie": True, "personnes": [{k: v for k, v in p.items() if k not in ("immich_id", "lieu")}
                                         for p in _carnet(carnet.chercher, q[:60])]}


@app.get("/api/services")
def services(verifier: bool = False):
    """ANCIENNE forme de l'écran Connexion (jusqu'à 1.9.0), gardée en 1.10.0 seulement : à retirer en 1.11.0.
    L'écran lit maintenant /api/maison/services (contrat 3)."""
    c = {"id": "carnet", "nom": "carnet", "regle": carnet.regle(cfg()), "ok": None, "detail": "",
         "lit": "Le prénom et le nom des fiches, pour choisir les invités en tapant leur nom. Rien d'autre.",
         "ecrit": "Rien.", "reglage": "DOUZE_POINTS_CARNET_URL, et le jeton commun MAISON_JETON"}
    if c["regle"] and verifier:
        try:
            c.update(ok=True, detail=f"{len(carnet.personnes(cfg(), frais=True))} personnes lues.")
        except Exception as e:
            c.update(ok=False, detail=f"carnet ne répond pas ({type(e).__name__}).")
    # 1.6 : Immich, pour les photos de la soirée
    i = {"id": "immich", "nom": "Immich", "regle": immich.regle(cfg()), "ok": None, "detail": "",
         "lit": "La version d'Immich et les permissions de la clé.",
         "ecrit": "Les photos de la soirée, dans un album « AAAA-MM-JJ titre de la soirée », avec une description "
                  "et les tags « Douze points » (et « Jumeaux de vote » pour les duos). Le tag des cartes postales, sur les photos d'invités que tu choisis.",
         "reglage": "DOUZE_POINTS_IMMICH_CLE (permissions : " + ", ".join(immich.PERMISSIONS + immich.PERMISSIONS_PORTRAITS) + "), "
                    "DOUZE_POINTS_IMMICH_URL"}
    if i["regle"] and verifier:
        PORTRAITS.clear()    # 1.16.1 : une permission ajoutée (person.read) se voit dès la prochaine arrivée
        v = immich.verifier(cfg())
        i.update(ok=v.get("ok"), detail=(f"Immich {v['version']}. " if v.get("version") else "") + (v.get("message") or
                                                                                                  "Clé et permissions en ordre."))
    return [c, i]


@app.put("/api/invites/{invite_id}")
def invite_modifier(invite_id: int, corps: dict = Body(...)):
    with base(cfg().data) as cx:
        if "prenom" in corps:
            cx.execute("UPDATE invite SET prenom=? WHERE id=?", (_prenom(corps), invite_id))
        if "jury" in corps:       # membre du jury ; les autres sont le public
            cx.execute("UPDATE invite SET jury=? WHERE id=?", (1 if corps["jury"] else 0, invite_id))
        if "actif" in corps:      # retiré de la liste, gardé dans les archives
            cx.execute("UPDATE invite SET actif=? WHERE id=?", (1 if corps["actif"] else 0, invite_id))
            if not corps["actif"]:
                journal(cx, "invite_retire", "", None)
    return {"ok": True}


# ================================================================ régie : concours

def tous_reglages(cx) -> dict:
    """Les réglages SANS leurs secrets (`publics`) : pour comparer, sauvegarder, exporter, journaliser. Jamais pour une
    réponse d'API (voir `vue_reglages`)."""
    return ETAT["reglages"].publics()


def vue_reglages(cx) -> dict:
    """Ce que l'API rend (charte § 3.9) : comme `tous_reglages`, mais chaque secret devient {"regle": bool, "fin": "…"},
    jamais sa valeur. `noms` : le nom affiché de chaque réglage ; `secrets` : les clés secrètes."""
    return {"reglages": ETAT["reglages"].vue(),
            "noms": REGLAGES_NOMS, "reperes_devoilement": REPERES_DEVOILEMENT, "secrets": list(REGLAGES_SECRETS), "lecture_seule": cfg().lecture_seule}


def _ha_webhook(v) -> str | None:
    """Secret (§ 3.9) : vide ne change rien, `None` efface, un texte remplace (jamais le masque affiché)."""
    if v is None:
        return None
    if not isinstance(v, str):
        raise HTTPException(400, "L'adresse du webhook de Home Assistant est un texte.")
    v = v.strip()
    if v and not re.match(r"^https?://\S+$", v):
        raise HTTPException(400, "L'adresse du webhook de Home Assistant commence par http:// ou https://, ou reste vide.")
    return v


REPERES_CLES = ("cesoir", "titre", "impact", "montee", "competition", "drop", "finDefile", "cartes", "finCartes",
                 "ensemble", "noir", "accord", "sting")


def _arrivees(v) -> str:
    """1.69.1 : l'arrivée de chaque habillage, en texte JSON. Un dictionnaire s'ajoute à ce qui est gardé (l'écran n'en change qu'un) ;
    un texte (sauvegarde, import) remplace tout."""
    entier = v is None or isinstance(v, str)
    try:
        v = json.loads(v or "{}") if entier else v
        garde = {} if entier else json.loads(_reglage_auto("arrivees") or "{}")
    except ValueError:
        raise HTTPException(400, "Les arrivées par habillage sont illisibles.")
    if not isinstance(v, dict) or len(v) > 200 or not all(re.fullmatch(r"[a-z0-9-]{0,80}", k) and c in (*CARTES_ARRIVEE, "decor") for k, c in v.items()):
        raise HTTPException(400, "Les arrivées par habillage sont illisibles.")
    tout = {**garde, **v}
    return json.dumps(tout, sort_keys=True, separators=(",", ":")) if tout else ""


def _json_plat(v, cle: str) -> str:
    """1.75 : un réglage de l'habillage des émissions, objet JSON ou son texte. Un objet s'ajoute à ce qui est gardé ; un texte remplace tout."""
    entier = v is None or isinstance(v, str)
    try:
        v = json.loads(v or "{}") if entier else v
        garde = {} if entier else _lu_json(cle)
        tout = {**garde, **v}
        texte = json.dumps(tout, sort_keys=True, ensure_ascii=False, separators=(",", ":")) if tout else ""
    except (ValueError, TypeError):
        raise HTTPException(400, f"{REGLAGES_NOMS[cle]} : illisible.")
    if len(texte) > 200_000 or not all(isinstance(k, str) and isinstance(x, dict if cle == "calages_musiques" else bool if cle == "calages_a_refaire" else str)
                                       for k, x in tout.items()):
        raise HTTPException(400, f"{REGLAGES_NOMS[cle]} : illisible.")
    return texte


def _lu_json(cle: str) -> dict:
    try:
        d = json.loads(_reglage_auto(cle) or "{}")
    except (TypeError, ValueError):
        d = {}
    return d if isinstance(d, dict) else {}


def _poser_json(cle: str, d: dict) -> None:
    ETAT["reglages"].changer({cle: json.dumps(d, sort_keys=True, ensure_ascii=False, separators=(",", ":")) if d else ""})


def _reperes_hymne(v) -> str:
    """1.31 : les repères calés, gardés en texte JSON (un réglage reste simple : il part dans la sauvegarde de
    l'Anneau et l'export) ; vide : ceux de l'appli. Seuls des nombres de millisecondes dans la durée de l'hymne."""
    if v in (None, "", {}):
        return ""
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            raise HTTPException(400, "Les repères de l'hymne sont illisibles.")
    if not isinstance(v, dict):
        raise HTTPException(400, "Les repères de l'hymne sont illisibles.")
    def ms(x):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= 120000:
            raise HTTPException(400, "Un repère de l'hymne est faux (millisecondes entre 0 et 120 000).")
        return int(round(x))
    propres = {k: ms(v[k]) for k in REPERES_CLES if k in v}
    if "coups" in v:
        if not isinstance(v["coups"], list) or len(v["coups"]) > 20:
            raise HTTPException(400, "Les coups de « Ce soir » sont faux.")
        propres["coups"] = [ms(c) for c in v["coups"]]
    return json.dumps(propres, separators=(",", ":")) if propres else ""


# 1.41 : les repères du dévoilement, en millisecondes de sa musique (choix du propriétaire du 23/12/2026) : fin de « Stop voting »
# = `jury`, fin du jury = `public`, fin du public = `revelation` (compte à rebours, puis les pays en lice), `remontee` du dernier
# pays, `victoire`, `podium`, puis `fin` (les jumeaux de vote). Le temps du public est partagé entre les pays.
REPERES_DEVOILEMENT = {"jury": 10000, "public": 23000, "revelation": 122000, "remontee": 135000, "victoire": 149650,
                       "podium": 154650, "fin": 168000}
ECART_REPERES = {"remontee": 6500}          # après la révélation : le compte à rebours (6 s) et le temps de voir les pays
ECART_MIN = 500
REPERE_MAX = 3_600_000


def _reperes_devoilement(v, entier: bool = False) -> str:
    """Les repères calés par l'hôte (Réglages › Calage), en texte JSON ; vide : ceux de l'appli. Toujours dans l'ordre.
    1.75 : `entier` (une émission) : gardés même égaux à ceux de l'appli, car vide y veut dire « comme le repli »."""
    if v in (None, "", {}):
        return ""
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            raise HTTPException(400, "Les repères du dévoilement sont illisibles.")
    if not isinstance(v, dict):
        raise HTTPException(400, "Les repères du dévoilement sont illisibles.")
    tous = dict(REPERES_DEVOILEMENT)
    for k in tous:
        if k in v:
            x = v[k]
            if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= REPERE_MAX:
                raise HTTPException(400, "Un repère du dévoilement est faux (millisecondes, une heure au plus).")
            tous[k] = int(round(x))
    avant = 0
    for k, x in tous.items():
        if x < avant + ECART_REPERES.get(k, ECART_MIN):
            if k in ECART_REPERES:
                raise HTTPException(400, "La remontée commence au moins 6,5 s après la révélation (le compte à rebours dure 6 s).")
            raise HTTPException(400, "Les repères du dévoilement doivent se suivre : jury, public, révélation, remontée, victoire, podium, fin.")
        avant = x
    return json.dumps(tous, separators=(",", ":")) if entier or tous != REPERES_DEVOILEMENT else ""


# 1.76 (demande du propriétaire du 01/01/2027) : l'arrivée d'un invité, calée sur la musique du sachet, en millisecondes : il se déchire, la
# carte sort, le visage apparaît, le cœur s'envole, il se pose. Mêmes temps et mêmes écarts que lib/sachet.js, qui en fait l'horloge de l'animation.
REPERES_OUVERTURE = {"dechire": 3430, "sort": 3900, "visage": 6500, "envol": 10080, "pose": 11180}
ECARTS_OUVERTURE = {"dechire": 500, "sort": 200, "visage": 1500, "envol": 600, "pose": 300}
# les trois sachets du propriétaire (empreinte du fichier) : repères validés par lui le 01/01/2027, posés une seule fois
CALAGES_CONNUS = {
    "2480f709624d1997": {"dechire": 3430, "sort": 3900, "visage": 7260, "envol": 11020, "pose": 12290},
    "b92198870c99c496": {"dechire": 3430, "sort": 3900, "visage": 7290, "envol": 11070, "pose": 12330},
    "532742c65053fdd2": {"dechire": 3430, "sort": 3900, "visage": 7130, "envol": 10920, "pose": 12180}}


def _reperes_ouverture(v, entier: bool = False) -> str:
    """`entier` (une émission) : gardés même égaux à ceux de l'appli, car vide y veut dire « comme le repli »."""
    if v in (None, "", {}):
        return ""
    try:
        v = json.loads(v) if isinstance(v, str) else v
    except ValueError:
        raise HTTPException(400, "Les repères du sachet sont illisibles.")
    if not isinstance(v, dict):
        raise HTTPException(400, "Les repères du sachet sont illisibles.")
    tous, avant = {**REPERES_OUVERTURE, **{k: v[k] for k in REPERES_OUVERTURE if k in v}}, 0
    for k, x in tous.items():
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= 30000:
            raise HTTPException(400, "Un repère du sachet est faux (30 secondes au plus).")
        tous[k] = x = int(round(x))
        if x < avant + ECARTS_OUVERTURE[k]:
            raise HTTPException(400, "Les repères du sachet doivent se suivre : il se déchire, la carte sort, le visage (1,5 s plus tard au moins), l'envol, la pose.")
        avant = x
    return json.dumps(tous, separators=(",", ":")) if entier or tous != REPERES_OUVERTURE else ""


def _caler_connus() -> None:
    """Au démarrage et après un import : un sachet connu, jamais calé, reçoit ses repères. Jamais deux fois : l'hôte peut les effacer."""
    for e in EMISSIONS_A_PART:
        son, reglage = f"ouverture_{e}", f"ouverture_reperes_{e}"
        musiques, joue = _lu_json("calages_musiques"), _son_joue(son)
        if joue not in CALAGES_CONNUS or joue in musiques.get(son, {}) or _reglage_auto(reglage):
            continue
        calage = json.dumps(CALAGES_CONNUS[joue], separators=(",", ":"))
        ETAT["reglages"].changer({reglage: calage})
        _poser_json("calages_musiques", {**musiques, son: {**musiques.get(son, {}), joue: calage}})
        _poser_json("calages_a_refaire", {k: v for k, v in _lu_json("calages_a_refaire").items() if k != son})


def _calage(reglage: str, son: str, emission: str) -> str:
    """1.75 : le calage du fichier joué pour cette émission : le sien s'il a été calé, sinon celui du repli."""
    propre = _reglage_auto(f"{reglage}_{emission}") if _nom_son(son, emission) != son else ""
    return str(propre or _reglage_auto(reglage) or "")


PODIUM_DE_PLUS, PODIUM_BIEN = 4000, 11000          # 1.84.2 : ms gardées après la musique, et la durée à partir de laquelle rien ne s'ajoute


def reperes_devoilement(emission: str = "") -> dict:
    """Les repères joués. 1.84.2 (choix du propriétaire, 02/01/2027) : un podium court dure quatre secondes de plus que la musique, le temps
    de voir le vainqueur ; la musique d'attente revient pendant ce temps (`_fin_musique`)."""
    r = _reperes_cales(emission)
    return {**r, "fin": max(r["fin"], min(r["fin"] + PODIUM_DE_PLUS, r["podium"] + PODIUM_BIEN))}


def _fin_musique(emission: str = "") -> int:
    """Où l'hôte a calé la fin de la musique du dévoilement."""
    return _reperes_cales(emission)["fin"]


def _reperes_cales(emission: str = "") -> dict:
    """Ceux de l'hôte, sinon ceux de l'appli. Un réglage illisible ne casse jamais le dévoilement."""
    try:
        return {**REPERES_DEVOILEMENT, **json.loads(_calage("devoilement_reperes", "devoilement", emission) or "{}")}
    except (TypeError, ValueError):
        return dict(REPERES_DEVOILEMENT)


def changer_reglages(cx, corps: dict, restauration: str = "", importe: bool = False) -> dict:
    """Vérifie tout avant d'écrire (une valeur fausse : 400, rien n'est changé). Clés inconnues ignorées.
    Le Journal garde les valeurs d'avant et d'après (pour annuler), jamais l'adresse du webhook. `restauration` : la date de
    la sauvegarde qu'on remet (la ligne du Journal le dit)."""
    if not isinstance(corps, dict):
        raise HTTPException(400, "Réglages attendus sous forme d'objet.")
    propres = {}
    if "ha_webhook" in corps:
        propres["ha_webhook"] = _ha_webhook(corps["ha_webhook"])
    if "sons" in corps:                                   # 1.11 : sons sur la télé
        if not isinstance(corps["sons"], bool):
            raise HTTPException(400, "Les sons sont oui ou non (vrai ou faux).")
        propres["sons"] = corps["sons"]
    if "volume_sons" in corps:
        v = corps["volume_sons"]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != int(v) or not 0 <= v <= 100:
            raise HTTPException(400, "Le volume des sons va de 0 à 100.")
        propres["volume_sons"] = int(v)
    if "lumieres_salon" in corps:                         # 1.15 : lumières du salon pendant le dévoilement
        if not isinstance(corps["lumieres_salon"], bool):
            raise HTTPException(400, "Les lumières du salon sont oui ou non (vrai ou faux).")
        propres["lumieres_salon"] = corps["lumieres_salon"]
    if "fond_carte" in corps:                             # 1.26 : satellite ou dessin
        if corps["fond_carte"] not in FONDS_CARTE:
            raise HTTPException(400, "Le fond de carte est « satellite » ou « dessin ».")
        propres["fond_carte"] = corps["fond_carte"]
    if "carte_arrivee" in corps:                          # 1.50
        if corps["carte_arrivee"] not in CARTES_ARRIVEE:
            raise HTTPException(400, "L'arrivée est « photo », « collection », « coeur », « metal », « coffre », « coulee » ou « alterne ».")
        propres["carte_arrivee"] = corps["carte_arrivee"]
    if "ecran_note" in corps:                             # 1.83
        if corps["ecran_note"] not in ECRANS_NOTE:
            raise HTTPException(400, "L'écran de note est « fusion », « onglets » ou « historique ».")
        propres["ecran_note"] = corps["ecran_note"]
    if "paroles_toutes" in corps:                         # 1.74
        if not isinstance(corps["paroles_toutes"], bool):
            raise HTTPException(422, "Oui ou non.")
        propres["paroles_toutes"] = corps["paroles_toutes"]
    if "devoilement_video" in corps:                      # 1.70
        if not isinstance(corps["devoilement_video"], bool):
            raise HTTPException(400, "Le dévoilement en vidéo est oui ou non (vrai ou faux).")
        propres["devoilement_video"] = corps["devoilement_video"]
    if "arrivees" in corps:                               # 1.69.1
        propres["arrivees"] = _arrivees(corps["arrivees"])
    if "ouverture_style" in corps:                        # 1.28 : La Terre la nuit ou l'hymne
        if corps["ouverture_style"] not in STYLES_OUVERTURE:
            raise HTTPException(400, "L'ouverture est « terre » ou « hymne ».")
        propres["ouverture_style"] = corps["ouverture_style"]
    if "hymne_decalage_ms" in corps:                      # 1.28 : recalage des affichages sur l'hymne
        v = corps["hymne_decalage_ms"]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not -5000 <= v <= 5000:
            raise HTTPException(400, "Le décalage de l'hymne va de −5000 à 5000 ms.")
        propres["hymne_decalage_ms"] = int(v)
    if "hymne_reperes" in corps:                          # 1.31 : Réglages › Calage de l'hymne
        propres["hymne_reperes"] = _reperes_hymne(corps["hymne_reperes"])
    if "devoilement_reperes" in corps:                    # 1.41 : Réglages › Calage du dévoilement
        propres["devoilement_reperes"] = _reperes_devoilement(corps["devoilement_reperes"])
    for e in EMISSIONS_A_PART:                            # 1.75 : le calage de chaque émission
        if (k := f"hymne_reperes_{e}") in corps:
            propres[k] = _reperes_hymne(corps[k])
        if (k := f"devoilement_reperes_{e}") in corps:
            propres[k] = _reperes_devoilement(corps[k], entier=True)
        if (k := f"ouverture_reperes_{e}") in corps:
            propres[k] = _reperes_ouverture(corps[k], entier=True)
    if "ouverture_reperes" in corps:                      # 1.76 : Réglages › Calage du sachet
        propres["ouverture_reperes"] = _reperes_ouverture(corps["ouverture_reperes"])
    for k in ("titres_fichiers", "calages_a_refaire", "calages_musiques", "decors_videos"):
        if k in corps:
            propres[k] = _json_plat(corps[k], k)
    if "noms_habillages" in corps:
        noms = json.loads(_json_plat(corps["noms_habillages"], "noms_habillages") or "{}")
        noms = {k: " ".join(x.split())[:40] for k, x in noms.items() if k in HABILLAGES_EMISSIONS}
        propres["noms_habillages"] = json.dumps({k: x for k, x in noms.items() if x and x != HABILLAGES_EMISSIONS[k][1]}, sort_keys=True, ensure_ascii=False) \
            if any(x and x != HABILLAGES_EMISSIONS[k][1] for k, x in noms.items()) else ""
    if not restauration and not importe:                  # un calage enregistré à la main vaut pour la musique jouée : plus rien à refaire
        faits = [_son_du_calage(k) for k in propres if _son_du_calage(k)]
        if faits and "calages_a_refaire" not in corps:
            propres["calages_a_refaire"] = json.dumps(reste, sort_keys=True) if (reste := {k: v for k, v in _lu_json("calages_a_refaire").items() if k not in faits}) else ""
            musiques = _lu_json("calages_musiques")
            for son in faits:
                if (joue := _son_joue(son)):
                    musiques[son] = {**musiques.get(son, {}), joue: propres[_reglage_du_calage(son)]}
            propres["calages_musiques"] = json.dumps(musiques, sort_keys=True) if musiques else ""
    if "hymne_tag" in corps:                              # 1.28 : tag Immich des photos « carte postale »
        v = " ".join(str(corps["hymne_tag"] or "").split())[:60]
        propres["hymne_tag"] = v
    if "signature" in corps:                              # 1.67
        propres["signature"] = " ".join(str(corps["signature"] or "").split())[:90]
    if "zooms_maisons" in corps:                          # 1.27 : zooms un par un sur chaque maison
        if not isinstance(corps["zooms_maisons"], bool):
            raise HTTPException(400, "Les zooms un par un sont oui ou non (vrai ou faux).")
        propres["zooms_maisons"] = corps["zooms_maisons"]
    if "notre_pays" in corps:                             # 1.12 : notre pays, sans points
        v = corps["notre_pays"]
        if v is None:
            v = ""
        if not isinstance(v, str) or not re.fullmatch(r"[A-Za-z]{2}|", v.strip()):
            raise HTTPException(400, "Notre pays est un code à deux lettres (FR), ou vide.")
        propres["notre_pays"] = v.strip().upper()
    avant_publics = tous_reglages(cx)
    secret_change = ""
    if propres:
        try:
            avant_tout, apres_tout = ETAT["reglages"].changer_avec_avant(propres)
        except (TypeError, ValueError) as e:
            raise HTTPException(400, f"Réglage refusé : {e}.")
        for k in REGLAGES_SECRETS:
            if apres_tout.get(k) != avant_tout.get(k):
                secret_change = "remplacée" if apres_tout.get(k) else "effacée"
    # 1.33 : une ligne annulable (« seulement si inchangé ») avec les clés changées et leurs valeurs d'avant et d'après ;
    # un secret ne laisse AUCUNE valeur et n'est pas annulable
    apres_publics = tous_reglages(cx)
    changes = [k for k in apres_publics if apres_publics[k] != avant_publics.get(k)]
    if changes:
        noms = ", ".join(REGLAGES_NOMS.get(k, k) for k in changes)
        debut = f"Réglages restaurés depuis la sauvegarde du {_dc(restauration)}" if restauration else "Réglages modifiés"
        # 1.35 : annuler effacerait une valeur saisie là où il n'y avait rien (repères de l'hymne, tag, notre pays) :
        # l'écran demande alors l'appui maintenu
        efface = any(avant_publics.get(k) in (None, "") and apres_publics[k] not in (None, "") for k in changes)
        _noter("reglage", f"{debut} : {noms}.", "ecran", avant={k: avant_publics.get(k) for k in changes},
               apres={k: apres_publics[k] for k in changes}, annulable=True, maintenir=efface)
    if secret_change:
        _noter("reglage-secret", f"{REGLAGES_NOMS['ha_webhook']} : {secret_change}.", "ecran")
    return vue_reglages(cx)


@app.get("/api/reglages")
def reglages_lire():
    with base(cfg().data) as cx:
        return vue_reglages(cx)


@app.put("/api/reglages")
def reglages_ecrire(corps: dict = Body(...)):
    """`pas_note` : 1, 0.5 ou 0.25 (les notes déjà données restent telles quelles ; les suivantes suivent le pas).
    `ha_webhook` : adresse du webhook de Home Assistant (secret : vide ne change rien, `null` efface). Rend comme GET."""
    with base(cfg().data) as cx:
        return changer_reglages(cx, corps)


# ---------------------------------------------------------------- 1.11 : les fichiers de son de l'hôte
# Les sons sont fabriqués par la télé (frontend/src/lib/sons.js, Web Audio) ; chacun peut être remplacé par un
# fichier de l'hôte, rangé dans <données>/sons/<nom>.<ext>. Un fichier n'est pas un réglage : il n'est pas dans la
# sauvegarde des réglages. Le type est reconnu aux premiers octets, jamais au nom du fichier.
# 1.21.2 : « carillon » (un invité arrive) et « tous_la » (tout le monde est là) retirés à la demande du propriétaire : le
# sachet salue chaque arrivée (1.16), l'ouverture « tout le monde est là » prend la suite (1.21)
SONS_COMMUNS = ("attente",
        "ouverture",                     # 1.16 : ouverture du sachet (carte d'arrivée sur l'écran du QR code)
        "carte",                         # 1.21 : musique de la carte (« La Terre la nuit », en sommeil : cachée des Réglages)
        "chant",                         # 1.72 : « On veut les notes ! », avant le dévoilement (batterie fabriquée par l'appli sinon)
        "hymne",                         # 1.28 : hymne d'ouverture (fichier de l'hôte seulement, repères dans lib/hymne.js)
        "devoilement")                   # 1.41 : la musique du dévoilement (fichier de l'hôte, repères REPERES_DEVOILEMENT)
# 1.75 (choix du propriétaire du 31/12/2026) : un fichier par émission pour ces cinq sons, « <nom>_<émission> » ; celui d'avant sert de
# repli, puis le son de l'appli quand il existe. Une soirée hors demi-finales et finale prend le repli.
SONS_PAR_EMISSION = ("attente", "ouverture", "chant", "hymne", "devoilement")
EMISSIONS_A_PART = ("demi1", "demi2", "finale")
NOMS_EMISSIONS = {"demi1": "première demi-finale", "demi2": "seconde demi-finale", "finale": "finale"}
SONS = (*SONS_COMMUNS, *(f"{n}_{e}" for n in SONS_PAR_EMISSION for e in EMISSIONS_A_PART))
# 1.41.1 (demande du propriétaire du 23/12/2026) : la musique du dévoilement remplace ces sons. Ils ne servent plus que de
# secours (pas de musique, archive rejouée), toujours ceux de l'appli : plus de dépôt. Les fichiers déjà déposés restent
# dans <données>/sons/ et sons_gardes/, sans être joués ni exportés.
SONS_RETIRES = ("point", "douze", "jury", "tambour", "depasse", "fanfare", "applaudissements")
SON_MAX = 5 * 1024 * 1024
TYPES_SON = {"mp3": "audio/mpeg", "m4a": "audio/mp4", "ogg": "audio/ogg", "wav": "audio/wav"}


# ================================================================ 1.16 : portrait de la carte d'arrivée

PORTRAITS: dict[str, tuple[float, float, bytes | None, str]] = {}   # carnet_id → (le, durée, octets ou None, type)
PORTRAIT_DUREE = 3600        # un portrait (ou son absence avérée) est gardé une heure
PORTRAIT_ECHEC = 60          # carnet ou Immich en panne : on réessaie au bout d'une minute
PORTRAIT_MAX = 64            # vignettes gardées en mémoire au plus


def _garder_portrait(cle: str, duree: float, octets: bytes | None, genre: str = "") -> None:
    if len(PORTRAITS) >= PORTRAIT_MAX and cle not in PORTRAITS:
        del PORTRAITS[min(PORTRAITS, key=lambda k: PORTRAITS[k][0])]
    PORTRAITS[cle] = (time.monotonic(), duree, octets, genre)


def _portrait_de(carnet_id: str) -> tuple[bytes, str] | None:
    """Le portrait Immich de la personne de carnet, gardé en mémoire ; None si aucun (pas de lien, Immich ne le
    connaît pas, permission person.read absente, panne). Jamais d'exception : la carte montre alors l'initiale."""
    memo = PORTRAITS.get(carnet_id)
    if memo and time.monotonic() - memo[0] < memo[1]:
        return (memo[2], memo[3]) if memo[2] is not None else None
    try:
        personne = next((p for p in carnet.personnes(cfg()) if p["carnet_id"] == carnet_id), None)
        immich_id = (personne or {}).get("immich_id") or ""
        trouve = immich.portrait(cfg(), immich_id) if immich_id else None
    except Exception as e:                       # carnet ou Immich injoignable, clé sans person.read (403)
        logging.getLogger("douze-points").info("Portrait indisponible (%s)", type(e).__name__)
        _garder_portrait(carnet_id, PORTRAIT_ECHEC, None)
        return None
    _garder_portrait(carnet_id, PORTRAIT_DUREE, *(trouve if trouve else (None, "")))
    return trouve


SANS_VISAGE: dict[str, float] = {}           # 1.66 : photos où rien n'est à recadrer, ou essai raté (Immich éteint) : pas de nouvel essai avant dix minutes


def _centree(chemin: Path) -> Path:
    """1.66 : la photo prise au téléphone, en carré autour du visage, gardée à côté ; la photo elle-même si aucun visage n'est trouvé."""
    cible = chemin.with_name(f"cadre{ecran.CADRAGE}-{chemin.stem}.jpg")
    if cible.is_file():
        return cible
    if time.monotonic() - SANS_VISAGE.get(str(chemin), -1e9) < 600:
        return chemin
    try:
        if ecran.cadrer(chemin.read_bytes(), cible, None, seulement_visage=True):
            return cible
    except OSError:
        pass
    SANS_VISAGE[str(chemin)] = time.monotonic()
    return chemin


def _recadrer_choisie(r) -> None:
    """1.66 : une photo choisie avant la recherche du visage est relue dans Immich et recadrée, une fois. Immich éteint : l'ancienne reste."""
    cle = f"choisie-{r['id']}"
    if not r["photo_arrivee"] or r["cadrage"] == ecran.CADRAGE or time.monotonic() - SANS_VISAGE.get(cle, -1e9) < 600 or not immich.regle(cfg()):
        return
    SANS_VISAGE[cle] = time.monotonic()
    try:
        _, personne = _immich_de(r["id"])
        image = immich.vignette(cfg(), r["photo_arrivee"])
        try:
            cadre = immich.cadre_de(cfg(), r["photo_arrivee"], personne) if personne else None
        except immich.ImmichErreur:               # sans face.read
            cadre = None
        if not image or not ecran.cadrer(image[0], _fichier_arrivee(r["id"]), cadre, 1024, seulement_visage=True):
            return
        with base(cfg().data) as cx:
            cx.execute("UPDATE invite SET cadrage=? WHERE id=? AND photo_arrivee=?", (ecran.CADRAGE, r["id"], r["photo_arrivee"]))
    except Exception as e:  # noqa: BLE001 — la soirée n'attend pas : l'ancienne photo sert
        logging.getLogger("douze-points").info("Photo choisie pas encore recadrée (%s)", type(e).__name__)


def _reponse_portrait(soiree_id: int, participation_id: int, arrivee: bool = False):
    """`arrivee` (1.61, choix du propriétaire du 29/12/2026) : à l'entrée, la photo d'Immich choisie dans la régie passe devant celle du
    téléphone, qui sert le reste de la soirée. La photo de la carte d'un invité : la photo prise à l'arrivée (1.19, vignette gardée sur le NAS), sinon
    celle choisie dans la régie (1.62.1), sinon le portrait d'Immich de sa personne de carnet ; 404 sinon (la carte montre l'initiale)."""
    with lecture(cfg().data) as cx:
        r = cx.execute("SELECT i.id, i.carnet_id, i.photo_arrivee, i.cadrage FROM participation p JOIN invite i ON i.id=p.invite_id "
                       "WHERE p.id=? AND p.soiree_id=?", (participation_id, soiree_id)).fetchone()
        prise = cx.execute("SELECT ecran FROM photo WHERE soiree_id=? AND participation_id=? AND arrivee=1 "
                           "AND ecran IS NOT NULL ORDER BY id DESC LIMIT 1", (soiree_id, participation_id)).fetchone()
    if not r:
        raise HTTPException(404, "Pas de portrait.")
    _recadrer_choisie(r)
    if arrivee and r["photo_arrivee"] and _fichier_arrivee(r["id"]).is_file():
        return FileResponse(_fichier_arrivee(r["id"]), media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})
    if prise:
        chemin = cfg().data / "photos" / str(soiree_id) / prise["ecran"]
        if chemin.is_file():
            return FileResponse(_centree(chemin), media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})
    # 1.62.1 (remarque du propriétaire du 29/12/2026) : sans photo prise, la photo choisie sert aussi le reste de la soirée (générique,
    # invités, dévoilement) ; le portrait de la fiche Immich ne vient qu'après
    if r["photo_arrivee"] and _fichier_arrivee(r["id"]).is_file():
        return FileResponse(_fichier_arrivee(r["id"]), media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})
    if not r["carnet_id"] or not carnet.regle(cfg()) or not immich.regle(cfg()):
        raise HTTPException(404, "Pas de portrait.")
    trouve = _portrait_de(str(r["carnet_id"]))
    if not trouve:
        raise HTTPException(404, "Pas de portrait.")
    return Response(trouve[0], media_type=trouve[1])


@app.get("/api/soirees/{soiree_id}/invites/{participation_id}/portrait")
def portrait_invite(soiree_id: int, participation_id: int, arrivee: bool = False):
    """1.16 : la photo de la carte d'arrivée, pour l'écran du QR code de l'hôte (session). 1.19 : la photo prise à
    l'arrivée passe devant le portrait d'Immich ; les téléphones ont leur propre porte (`invite_portrait`)."""
    return _reponse_portrait(soiree_id, participation_id, arrivee)


# ================================================================ 1.61 : la photo d'arrivée, choisie dans Immich par l'hôte
# L'appli propose, l'hôte choisit (jamais de choix automatique devant tout le salon). La photo choisie est cadrée sur le visage et
# gardée sur le NAS : la soirée n'attend pas Immich. Rien n'est écrit dans Immich.
ARRIVEES_PROPOSEES: dict[int, dict[str, dict]] = {}     # invite_id → {photo Immich : {cadre, …}} de la dernière liste rendue


def _fichier_arrivee(invite_id: int) -> Path:
    return cfg().data / "photos_arrivee" / f"{invite_id}.jpg"


def _immich_de(invite_id: int) -> tuple[sqlite3.Row, str]:
    with lecture(cfg().data) as cx:
        r = cx.execute("SELECT id, prenom, carnet_id, photo_arrivee FROM invite WHERE id=?", (invite_id,)).fetchone()
    if not r:
        raise HTTPException(404, "Invité inconnu.")
    if not r["carnet_id"] or not carnet.regle(cfg()) or not immich.regle(cfg()):
        return r, ""
    personne = next((p for p in _carnet(carnet.personnes) if p["carnet_id"] == str(r["carnet_id"])), None)
    return r, (personne or {}).get("immich_id") or ""


def _photo_cadree(invite_id: int, asset: str, personne: str, cible: Path, cote: int) -> None:
    """Lit une photo proposée chez Immich et la cadre dans `cible`. Seules les photos proposées à l'hôte se lisent par ici."""
    p = ARRIVEES_PROPOSEES.get(invite_id, {}).get(asset)
    if not p:
        raise HTTPException(404, "Cette photo n'est plus proposée : relis la liste.")
    try:
        if not p["cadre"] and not p.get("cherche"):
            p["cherche"] = True
            try:
                p["cadre"] = immich.cadre_de(cfg(), asset, personne)
            except immich.ImmichErreur:            # sans face.read : le carré du haut
                pass
        image = immich.vignette(cfg(), asset)
    except (immich.ImmichErreur, httpx.HTTPError) as e:
        raise HTTPException(502, f"Immich ne donne pas cette photo ({type(e).__name__}).")
    if not image or not ecran.cadrer(image[0], cible, p["cadre"], cote):
        raise HTTPException(404, "Cette photo ne se lit pas.")


PEU_DE_PHOTOS = 10             # 1.65 : en dessous, l'écran explique pourquoi il y en a si peu


def _tag_cartes() -> str:
    """Le tag des photos « carte postale » du générique (Réglages › Ouverture), ou vide."""
    return str(_reglage_auto("hymne_tag") or "").strip()


def _conseils_photos(prenom: str, t: dict, doubles: int) -> list[str]:
    """1.65 (demande du propriétaire du 29/12/2026) : pourquoi il y a peu de photos, et quoi faire. En phrases, pour l'écran."""
    n, dire = t["reconnues"], []
    photos = lambda x: f"{x} photo{'s' if x > 1 else ''}"                                                                  # noqa: E731
    if n < PEU_DE_PHOTOS:
        dire.append(f"Immich ne reconnaît {prenom} sur aucune photo." if not n else f"Immich ne reconnaît {prenom} que sur {photos(n)}.")
        if doubles:
            dire.append(f"Il a {doubles + 1} fiches à ce nom : dans Immich, ouvre Personnes et fusionne-les, ses autres photos sont sous l'autre fiche.")
        else:
            dire.append("Dans Immich, ouvre Personnes : une fiche sans nom avec le même visage se fusionne avec la sienne. Les photos d'un autre compte Immich ne se voient pas ici.")
    return dire


def _taguer_pour(invite_id: int, asset: str, poser: bool) -> None:
    """Pose (ou retire) le tag du générique sur une photo proposée ; le passage des invités du film est à refaire."""
    exiger_ecriture("Immich")
    nom, p = _tag_cartes(), ARRIVEES_PROPOSEES.get(invite_id, {}).get(asset)
    if not nom:
        raise HTTPException(409, "Aucun tag réglé (Habillage › Sons communs).")
    if not p:
        raise HTTPException(404, "Cette photo n'est plus proposée : relis la liste.")
    if p["tag"] == poser:
        return
    try:
        if poser:
            immich.taguer(cfg(), nom, [asset])
        elif tag := immich.tag_id(cfg(), nom):
            immich.detaguer(cfg(), tag, [asset])
    except (immich.ImmichErreur, httpx.HTTPError) as e:
        raise HTTPException(502, f"Immich n'a pas changé le tag ({type(e).__name__}). Permissions tag.read, tag.create et tag.asset de la clé à vérifier dans Connexion.")
    p["tag"] = poser
    with base(cfg().data) as cx:
        cx.execute("UPDATE invite SET cartes_version=cartes_version+1 WHERE id=?", (invite_id,))
        journal(cx, "photo_taguee" if poser else "photo_detaguee", str(invite_id), {})


@app.get("/api/soirees/{soiree_id}/photos-arrivee")
def photos_arrivee_soiree(soiree_id: int):
    """Les invités attendus et l'état de leur photo d'arrivée, pour l'écran « Photos d'arrivée » de la régie."""
    with lecture(cfg().data) as cx:
        _soiree(cx, soiree_id)
        gens = cx.execute("SELECT i.id, i.prenom, i.jury, i.carnet_id, i.photo_arrivee FROM participation p JOIN invite i ON i.id=p.invite_id "
                          "WHERE p.soiree_id=? AND p.etat<>'ecarte' ORDER BY i.prenom COLLATE NOCASE", (soiree_id,)).fetchall()
    return {"immich": immich.regle(cfg()) and carnet.regle(cfg()),
            "invites": [{"id": g["id"], "prenom": g["prenom"], "jury": bool(g["jury"]), "relie": bool(g["carnet_id"]),
                         "choisie": g["photo_arrivee"] if g["photo_arrivee"] and _fichier_arrivee(g["id"]).is_file() else None} for g in gens]}


@app.get("/api/soirees/{soiree_id}/photos-manquantes")
def photos_manquantes(soiree_id: int):
    """1.72 (demande du propriétaire du 31/12/2026) : avant la soirée, qui a moins de photos choisies (tag du générique) que de places à sa
    présentation, et combien la télé en trouvera d'autres pour compléter. `lu` faux : Immich n'a pas répondu, on ne sait pas."""
    nom, rien = _tag_cartes(), {"lu": True, "places": CARTES_PAR_INVITE, "invites": []}
    if not nom or not immich.regle(cfg()) or not carnet.regle(cfg()):
        return rien
    with lecture(cfg().data) as cx:
        _soiree(cx, soiree_id)
        gens = cx.execute("SELECT i.id, i.prenom, i.carnet_id FROM participation p JOIN invite i ON i.id=p.invite_id "
                          "WHERE p.soiree_id=? AND p.etat<>'ecarte' ORDER BY i.prenom COLLATE NOCASE", (soiree_id,)).fetchall()
    try:
        personnes = {str(p.get("carnet_id")): p.get("immich_id") for p in carnet.personnes(cfg())}
        tag, sortie = immich.tag_id(cfg(), nom), []
        for g in gens:
            personne = personnes.get(str(g["carnet_id"])) if g["carnet_id"] else None
            choisies = len(immich.au_hasard(cfg(), personne, tag, CARTES_PAR_INVITE)) if personne and tag else 0
            if choisies < CARTES_PAR_INVITE:
                autres = max(0, len(immich.completer(cfg(), personne, CARTES_PAR_INVITE + choisies)) - choisies) if personne else 0
                sortie.append({"id": g["id"], "prenom": g["prenom"], "choisies": choisies, "relie": bool(personne),
                               "completees": min(CARTES_PAR_INVITE - choisies, autres)})
    except (immich.ImmichErreur, httpx.HTTPError, KeyError, ValueError) as e:
        logging.getLogger("douze-points").info("Photos manquantes : %s", type(e).__name__)
        return {**rien, "lu": False}
    return {**rien, "invites": sortie}


@app.get("/api/invites/{invite_id}/photos-arrivee")
def photos_arrivee(invite_id: int):
    r, personne = _immich_de(invite_id)
    choisie = r["photo_arrivee"] if _fichier_arrivee(invite_id).is_file() else None
    if not personne:
        return {"choisie": choisie, "photos": [], "message": "Pas de photo dans Immich : à l'entrée, la télé montrera celle de son téléphone."}
    nom = _tag_cartes()
    try:
        tag = immich.tag_id(cfg(), nom) if nom else None
    except (immich.ImmichErreur, httpx.HTTPError):               # sans tag.read : les photos se proposent quand même
        tag = None
    try:
        t = immich.pour_arrivee(cfg(), personne, tag)
    except (immich.ImmichErreur, httpx.HTTPError) as e:
        raise HTTPException(502, f"Immich ne répond pas ({type(e).__name__}). Permission asset.read de la clé à vérifier dans Connexion.")
    ARRIVEES_PROPOSEES[invite_id] = {p["id"]: p for p in t["photos"]}
    fiche = next((p for p in _carnet(carnet.personnes) if p["carnet_id"] == str(r["carnet_id"])), None) or {}
    doubles = immich.homonymes(cfg(), fiche.get("nom") or "", personne) if t["reconnues"] < PEU_DE_PHOTOS else 0
    return {"choisie": choisie, "photos": [{k: p[k] for k in ("id", "seul", "annee", "tag")} for p in t["photos"]],
            "tag": nom, "taguees": t["taguees"], "places": CARTES_PAR_INVITE, "conseils": _conseils_photos(r["prenom"], t, doubles),
            "message": "" if t["photos"] else "Immich n'a aucune photo de cette personne."}


@app.get("/api/invites/{invite_id}/photos-arrivee/{asset}")
def photo_arrivee_apercu(invite_id: int, asset: str):
    _, personne = _immich_de(invite_id)
    dossier = _fichier_arrivee(invite_id).parent
    dossier.mkdir(parents=True, exist_ok=True)
    essai = dossier / f"apercu-{uuid.uuid4().hex}.jpg"
    try:
        _photo_cadree(invite_id, asset, personne, essai, 320)
        return Response(essai.read_bytes(), media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})
    finally:
        essai.unlink(missing_ok=True)


@app.get("/api/invites/{invite_id}/photo-arrivee")
def photo_arrivee_lire(invite_id: int):
    f = _fichier_arrivee(invite_id)
    if not f.is_file():
        raise HTTPException(404, "Pas de photo d'arrivée.")
    return FileResponse(f, media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})


@app.put("/api/invites/{invite_id}/photo-arrivee")
def photo_arrivee_choisir(invite_id: int, corps: dict = Body(...)):
    """`photo` : une photo proposée ; null : revenir à celle du téléphone. Gardée d'une soirée à l'autre."""
    asset, f = corps.get("photo"), _fichier_arrivee(invite_id)
    if asset is None:
        with base(cfg().data) as cx:
            if not cx.execute("UPDATE invite SET photo_arrivee=NULL WHERE id=?", (invite_id,)).rowcount:
                raise HTTPException(404, "Invité inconnu.")
        f.unlink(missing_ok=True)
        return {"choisie": None}
    _, personne = _immich_de(invite_id)
    f.parent.mkdir(parents=True, exist_ok=True)
    _photo_cadree(invite_id, str(asset), personne, f, 1024)
    with base(cfg().data) as cx:
        cx.execute("UPDATE invite SET photo_arrivee=?, cadrage=? WHERE id=?", (str(asset), ecran.CADRAGE, invite_id))
        journal(cx, "photo_arrivee", str(invite_id), {})
    # 1.65 : une photo choisie rejoint aussi celles du générique ; si Immich refuse le tag, le choix reste
    refus = ""
    if _tag_cartes() and not cfg().lecture_seule:
        try:
            _taguer_pour(invite_id, str(asset), True)
        except HTTPException as e:
            refus = str(e.detail)
    return {"choisie": str(asset), "tag": bool(ARRIVEES_PROPOSEES.get(invite_id, {}).get(str(asset), {}).get("tag")), "refus": refus}


@app.put("/api/invites/{invite_id}/photos-arrivee/{asset}/tag")
def photo_taguer(invite_id: int, asset: str, corps: dict = Body(...)):
    """1.65 : `tag` vrai : la photo rejoint les cartes postales du générique (le tag est posé dans Immich) ; faux : il est retiré."""
    _immich_de(invite_id)
    _taguer_pour(invite_id, asset, bool(corps.get("tag")))
    return {"tag": bool(corps.get("tag"))}


def _type_son(contenu: bytes) -> str | None:
    """mp3 (ID3 ou trame MPEG), m4a (« ftyp » au 5e octet), ogg (OggS), wav (RIFF….WAVE) ; sinon None."""
    if contenu[:3] == b"ID3" or (len(contenu) > 1 and contenu[0] == 0xFF and contenu[1] & 0xE0 == 0xE0):
        return "mp3"
    if contenu[4:8] == b"ftyp":
        return "m4a"
    if contenu[:4] == b"OggS":
        return "ogg"
    if contenu[:4] == b"RIFF" and contenu[8:12] == b"WAVE":
        return "wav"
    return None


def _dossier_sons():
    return cfg().data / "sons"


def _fichier_son(nom: str):
    """Le fichier de l'hôte pour ce son, ou None. Nom inconnu : 404."""
    if nom not in SONS:
        raise HTTPException(404, "Son inconnu.")
    for ext in TYPES_SON:
        f = _dossier_sons() / f"{nom}.{ext}"
        if f.is_file():
            return f
    return None


def _nom_son(nom: str, emission: str | None) -> str:
    """1.75 : le fichier à jouer pour ce son et cette émission : le sien s'il est déposé, sinon le repli."""
    propre = f"{nom}_{emission}"
    return propre if propre in SONS and _fichier_son(propre) else nom


def _son_de(nom: str, emission: str | None):
    return _fichier_son(_nom_son(nom, emission))


def _original_son(nom: str):
    """1.21 : le fichier tel que l'hôte l'a déposé (gardé à côté du son mis au niveau), ou None."""
    for ext in TYPES_SON:
        f = _dossier_sons() / "originaux" / f"{nom}.{ext}"
        if f.is_file():
            return f
    return None


# ---------------------------------------------------------------- 1.41 : plusieurs fichiers gardés par son
# Demande du propriétaire (23/12/2026) : garder son fichier et ceux qui sont générés, et passer de l'un à l'autre. Chaque
# fichier déposé est gardé tel quel dans <données>/sons_gardes/<nom>/<empreinte>.<ext> (et son titre dans un .json) ;
# <données>/sons/ ne change pas : le son joué, mis au niveau, et son original. Le fichier joué est reconnu à son
# empreinte, sans pointeur à tenir à jour ; un fichier déposé avant la 1.41 rejoint la liste à la première lecture.
GARDES_MAX = 12
_EMPREINTES: dict[str, tuple[int, int, str]] = {}          # chemin → (mtime_ns, taille, empreinte)


def _empreinte_fichier(f: Path) -> str:
    e = f.stat()
    memo = _EMPREINTES.get(str(f))
    if not memo or memo[:2] != (e.st_mtime_ns, e.st_size):
        memo = _EMPREINTES[str(f)] = (e.st_mtime_ns, e.st_size, hashlib.sha256(f.read_bytes()).hexdigest()[:16])
    return memo[2]


def _dossier_gardes(nom: str) -> Path:
    if nom not in SONS:
        raise HTTPException(404, "Son inconnu.")
    return cfg().data / "sons_gardes" / nom


def _son_joue(nom: str) -> str:
    """L'empreinte du fichier joué (l'original déposé), ou vide : le son de l'appli."""
    f = _original_son(nom) or _fichier_son(nom)
    return _empreinte_fichier(f) if f and _fichier_son(nom) else ""


def _garder_son(nom: str, contenu: bytes, ext: str, titre: str) -> None:
    dossier = _dossier_gardes(nom)
    dossier.mkdir(parents=True, exist_ok=True)
    cle = hashlib.sha256(contenu).hexdigest()[:16]
    fiche = dossier / f"{cle}.json"
    if (dossier / f"{cle}.{ext}").is_file() and fiche.is_file():
        return                                             # le même fichier : déjà gardé, sous son premier titre
    provisoire = dossier / f".{cle}-{secrets.token_hex(4)}"
    provisoire.write_bytes(contenu)
    provisoire.replace(dossier / f"{cle}.{ext}")
    fiche.write_text(json.dumps({"titre": " ".join(titre.split())[:80] or "Sans titre", "le": maintenant()}, ensure_ascii=False))


# ---- 1.75 : la musique d'un hymne ou d'un dévoilement change : son calage ne vaut plus (choix du propriétaire du 31/12/2026 : celui du
# repli prend sa place, « à refaire »). Une musique déjà calée qui revient retrouve le sien.
def _reglage_du_calage(son: str) -> str:
    de, _, e = son.rpartition("_")
    de, e = (de, e) if e in EMISSIONS_A_PART else (son, "")
    return f"{de}_reperes{'_' + e if e else ''}" if de in ("hymne", "devoilement", "ouverture") else ""


def _son_du_calage(reglage: str) -> str:
    m = re.fullmatch(r"(hymne|devoilement|ouverture)_reperes(_demi1|_demi2|_finale)?", reglage)
    return f"{m[1]}{m[2] or ''}" if m else ""


def _musique_changee(son: str, avant: str) -> None:
    """Après un dépôt ou un choix. `avant` : l'empreinte jouée juste avant, ou vide."""
    reglage, apres = _reglage_du_calage(son), _son_joue(son)
    if not reglage or not apres or apres == avant:
        return
    musiques, refaire, calage = _lu_json("calages_musiques"), _lu_json("calages_a_refaire"), str(_reglage_auto(reglage) or "")
    connus = musiques.get(son, {})
    if apres in connus:
        nouveau = str(connus[apres])
        refaire.pop(son, None)
    else:
        # le calage en place est celui de la musique d'avant : gardé avec elle (retirée puis changée : on ne sait plus laquelle)
        if calage and avant and son not in refaire:
            musiques[son] = {**connus, avant: calage}
        nouveau = calage if son in SONS_COMMUNS else ""           # le repli n'a pas de repli : il garde ses repères en attendant
        if calage:
            refaire[son] = True
    ETAT["reglages"].changer({reglage: nouveau})
    _poser_json("calages_musiques", musiques)
    _poser_json("calages_a_refaire", refaire)


def _titrer(nom: str, titre: str) -> None:
    titre = " ".join(str(titre or "").split())[:80]
    titres = _lu_json("titres_fichiers")
    if titre:
        titres[nom] = titre
    else:
        titres.pop(nom, None)
    _poser_json("titres_fichiers", titres)


def _garder_le_joue(nom: str) -> None:
    """Le fichier en place qui n'est pas encore dans la liste (déposé avant la 1.41) y entre avant d'être remplacé."""
    f = _original_son(nom) or _fichier_son(nom)
    if f and _fichier_son(nom) and not (_dossier_gardes(nom) / f"{_empreinte_fichier(f)}{f.suffix}").is_file():
        _garder_son(nom, f.read_bytes(), f.suffix[1:], "Mon fichier")


def _gardes(nom: str) -> list[dict]:
    dossier, joue, sortie = _dossier_gardes(nom), _son_joue(nom), []
    if dossier.is_dir():
        for f in dossier.iterdir():
            if f.suffix[1:] not in TYPES_SON or f.name.startswith("."):
                continue
            try:
                fiche = json.loads((dossier / f"{f.stem}.json").read_text())
            except (OSError, ValueError):
                fiche = {}
            sortie.append({"id": f.stem, "titre": str(fiche.get("titre") or "Sans titre"), "le": str(fiche.get("le") or ""),
                           "taille": f.stat().st_size, "joue": f.stem == joue})
    return sorted(sortie, key=lambda x: (x["le"], x["id"]))


def _garde(nom: str, cle: str) -> Path:
    if re.fullmatch(r"[0-9a-f]{16}", cle):
        for ext in TYPES_SON:
            f = _dossier_gardes(nom) / f"{cle}.{ext}"
            if f.is_file():
                return f
    _dossier_gardes(nom)                                   # son inconnu : 404 avec son message
    raise HTTPException(404, "Ce fichier n'est plus gardé.")


def _niveler_anciens() -> None:
    try:
        faits = niveau.niveler_anciens(_dossier_sons(), SONS, TYPES_SON)
    except Exception as e:                       # jamais de démarrage cassé pour un son
        logging.getLogger("douze-points").warning("Mise au niveau des anciens sons impossible (%s)", type(e).__name__)
        return
    if faits:
        with base(cfg().data) as cx:
            for nom in faits:
                journal(cx, "son_nivele", nom, {"au_demarrage": True})


@app.get("/api/sons")
def sons_lire():
    """Les sons de l'appli, et pour chacun s'il est remplacé par un fichier de l'hôte (1.21 : `nivele` : mis au niveau)."""
    sortie = []
    for nom in SONS:
        if nom == "carte" and not cfg().terre_en_choix:      # 1.41.1 : seulement avec « La Terre la nuit »
            continue
        f = _fichier_son(nom)
        _garder_le_joue(nom)
        de, _, emission = nom.rpartition("_")
        if emission not in EMISSIONS_A_PART:
            de, emission = nom, ""
        sortie.append({"nom": nom, "de": de, "emission": emission, "version": f.stat().st_mtime_ns // 1_000_000 if f else 0, "fichier": bool(f), "taille": f.stat().st_size if f else 0,
                       "nivele": bool(f) and bool(_original_son(nom)), "gardes": _gardes(nom)})
        if de == "ouverture":                     # 1.76 : le calage qui vaut pour ce fichier
            sortie[-1]["reperes"] = json.loads(_calage("ouverture_reperes", "ouverture", emission) or "null")
    return sortie


@app.put("/api/sons/{nom}")
async def son_deposer(nom: str, request: Request, titre: str = ""):
    """Remplace un son de l'appli par un fichier (corps brut) : mp3, m4a, ogg ou wav, 5 Mo au plus. 1.21 : mis au
    niveau des autres (ffmpeg, −16 LUFS) ; l'original est gardé ; illisible ou silence : 400, rien n'est remplacé."""
    if nom not in SONS:
        raise HTTPException(404, "Son inconnu.")
    return await _remplacer_son(nom, await request.body(), titre=titre)


async def _remplacer_son(nom: str, contenu: bytes, origine: str = "", titre: str = "") -> dict:
    """Le dépôt d'un son (Réglages, ou 1.30 : import d'une configuration)."""
    if len(contenu) > SON_MAX:
        raise HTTPException(413, "Fichier trop lourd : 5 Mo au plus.")
    ext = _type_son(contenu)
    if not ext:
        raise HTTPException(415, "Format non reconnu : il faut un fichier mp3, m4a, ogg ou wav.")
    _garder_le_joue(nom)                         # 1.41 : celui d'avant reste dans la liste
    avant = _son_joue(nom)
    deja = {g["id"] for g in _gardes(nom)}
    if hashlib.sha256(contenu).hexdigest()[:16] not in deja and len(deja) >= GARDES_MAX:
        raise HTTPException(409, f"Déjà {GARDES_MAX} fichiers gardés pour ce son : supprime-en un d'abord.")
    dossier = _dossier_sons()
    originaux = dossier / "originaux"
    originaux.mkdir(parents=True, exist_ok=True)
    jeton = secrets.token_hex(6)
    recu, provisoire = originaux / f".recu-{nom}-{jeton}.{ext}", dossier / f".niveau-{nom}-{jeton}.m4a"
    recu.write_bytes(contenu)
    mesure = None
    try:
        if niveau.disponible():
            try:
                mesure = await asyncio.get_running_loop().run_in_executor(None, niveau.niveler, recu, provisoire)
            except niveau.SonIllisible as e:
                raise HTTPException(400, f"{e} Rien n'est remplacé.")
        for autre in TYPES_SON:                  # un seul fichier par son, un seul original
            (dossier / f"{nom}.{autre}").unlink(missing_ok=True)
            (originaux / f"{nom}.{autre}").unlink(missing_ok=True)
        if mesure is not None:
            provisoire.replace(dossier / f"{nom}.m4a")
            recu.replace(originaux / f"{nom}.{ext}")
        else:                                    # sans ffmpeg : gardé tel quel
            recu.replace(dossier / f"{nom}.{ext}")
    finally:
        recu.unlink(missing_ok=True)
        provisoire.unlink(missing_ok=True)
    f = _fichier_son(nom)
    _garder_son(nom, contenu, ext, titre or (origine == "import" and _lu_json("titres_fichiers").get(nom)) or ("Importé" if origine == "import" else "Mon fichier"))
    if origine != "import":                      # un import apporte aussi ses calages
        _musique_changee(nom, avant)
        _titrer(nom, titre or next((g["titre"] for g in _gardes(nom) if g["joue"]), ""))
    with base(cfg().data) as cx:
        journal(cx, "son_remplace", nom, {"format": ext, "taille": len(contenu), "nivele": mesure is not None,
                                          **({"methode": mesure["methode"]} if mesure else {}),
                                          **({"origine": origine} if origine else {})})
    return {"nom": nom, "fichier": True, "taille": f.stat().st_size if f else 0, "nivele": mesure is not None}


# ---------------------------------------------------------------- 1.28 : la police de l'hymne
# Demande du propriétaire (19/12/2026) : la police de l'Eurovision 2022 (Arsenica, Zetafonts) pour les textes de l'hymne.
# Police payante : jamais dans le dépôt (public) ; l'hôte dépose son fichier, rangé dans <données>/polices/hymne.<ext>.
# Sans fichier : Gloock (libre, OFL), embarquée dans l'appli.
POLICE_MAX = 5 * 1024 * 1024
TYPES_POLICE = {"woff2": "font/woff2", "woff": "font/woff", "otf": "font/otf", "ttf": "font/ttf"}


def _type_police(contenu: bytes) -> str | None:
    """Reconnue aux premiers octets, jamais au nom du fichier."""
    debut = contenu[:4]
    return {b"wOF2": "woff2", b"wOFF": "woff", b"OTTO": "otf", b"\x00\x01\x00\x00": "ttf", b"true": "ttf"}.get(debut)


def _fichier_police():
    dossier = cfg().data / "polices"
    for ext in TYPES_POLICE:
        f = dossier / f"hymne.{ext}"
        if f.is_file():
            return f
    return None


@app.put("/api/polices/hymne")
async def police_deposer(request: Request):
    contenu = await request.body()
    if len(contenu) > POLICE_MAX:
        raise HTTPException(413, "Fichier trop lourd : 5 Mo au plus.")
    ext = _type_police(contenu)
    if not ext:
        raise HTTPException(415, "Format non reconnu : il faut une police woff2, woff, otf ou ttf.")
    return _ecrire_police(contenu, ext)


def _ecrire_police(contenu: bytes, ext: str, origine: str = "") -> dict:
    dossier = cfg().data / "polices"
    dossier.mkdir(parents=True, exist_ok=True)
    for autre in TYPES_POLICE:
        (dossier / f"hymne.{autre}").unlink(missing_ok=True)
    (dossier / f"hymne.{ext}").write_bytes(contenu)
    with base(cfg().data) as cx:
        journal(cx, "police_deposee", "hymne", {"format": ext, "taille": len(contenu),
                                                **({"origine": origine} if origine else {})})
    return {"fichier": True, "format": ext, "taille": len(contenu)}


@app.get("/api/polices/hymne")
def police_lire():
    f = _fichier_police()
    if not f:
        raise HTTPException(404, "Aucune police déposée : l'hymne utilise Gloock.")
    return FileResponse(f, media_type=TYPES_POLICE[f.suffix[1:]], headers={"Cache-Control": "no-store"})


@app.get("/api/polices")
def polices_lire():
    f = _fichier_police()
    return {"hymne": {"fichier": bool(f), "format": f.suffix[1:] if f else "", "taille": f.stat().st_size if f else 0}}


@app.delete("/api/polices/hymne")
def police_retirer():
    f = _fichier_police()
    if f:
        f.unlink(missing_ok=True)
        with base(cfg().data) as cx:
            journal(cx, "police_retiree", "hymne")
    return {"fichier": False}


@app.get("/api/sons/{nom}")
def son_lire(nom: str):
    f = _fichier_son(nom)
    if not f:
        raise HTTPException(404, "Ce son n'est pas remplacé : la télé joue celui de l'appli.")
    return FileResponse(f, media_type=TYPES_SON[f.suffix[1:]], headers={"Cache-Control": "no-store"})


@app.get("/api/sons/{nom}/gardes/{cle}")
def son_garde_lire(nom: str, cle: str, telecharger: bool = False):
    """1.41 : un fichier gardé, tel que déposé (pour l'écouter avant de le choisir)."""
    f = _garde(nom, cle)
    if telecharger:                              # 1.75
        titre = next((g["titre"] for g in _gardes(nom) if g["id"] == cle), nom)
        return FileResponse(f, media_type=TYPES_SON[f.suffix[1:]], filename=f"{titre}{f.suffix}")
    return FileResponse(f, media_type=TYPES_SON[f.suffix[1:]], headers={"Cache-Control": "no-store"})


@app.post("/api/sons/{nom}/gardes/{cle}/choisir")
async def son_garde_choisir(nom: str, cle: str):
    """1.41 : ce fichier devient le son joué (remis au niveau à partir de l'original gardé)."""
    f = _garde(nom, cle)
    if cle == _son_joue(nom):
        return {"nom": nom, "fichier": True}
    return await _remplacer_son(nom, f.read_bytes(), origine="gardé", titre=next((g["titre"] for g in _gardes(nom) if g["id"] == cle), ""))


@app.delete("/api/sons/{nom}/gardes/{cle}")
def son_garde_supprimer(nom: str, cle: str):
    f = _garde(nom, cle)
    if cle == _son_joue(nom):
        raise HTTPException(409, "C'est le son joué : choisis-en un autre, ou celui de l'appli, avant de le supprimer.")
    f.unlink(missing_ok=True)
    f.with_suffix(".json").unlink(missing_ok=True)
    with base(cfg().data) as cx:
        journal(cx, "son_garde_supprime", nom)
    return {"nom": nom, "gardes": _gardes(nom)}


@app.delete("/api/sons/{nom}")
def son_retirer(nom: str):
    """Revient au son de l'appli. 1.41 : le fichier reste gardé dans la liste."""
    f = _fichier_son(nom)
    if f:
        _garder_le_joue(nom)
        f.unlink(missing_ok=True)
        if (o := _original_son(nom)):            # 1.21 : l'original gardé part aussi
            o.unlink(missing_ok=True)
        with base(cfg().data) as cx:
            journal(cx, "son_retire", nom)
    return {"nom": nom, "fichier": False, "taille": 0}


# ---------------------------------------------------------------- restaurer (sauvegardes gardées par l'Anneau)

def _lire_anneau(le: str = "") -> dict:
    """Une sauvegarde de Douze points chez l'Anneau ; erreurs traduites en messages clairs (404 / 503)."""
    try:
        r = maison.lire_sauvegarde(APPLI, le, lire=LIRE_ANNEAU)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise HTTPException(404, "L'Anneau n'a pas de sauvegarde de Douze points"
                                     + (f" pour le {le}." if le else "."))
        raise HTTPException(503, f"L'Anneau a refusé la demande ({e.code}) : rien n'est restauré.")
    except Exception as e:      # Anneau arrêté, réseau, réponse illisible : jamais d'erreur de page
        raise HTTPException(503, f"L'Anneau ne répond pas ({type(e).__name__}) : rien n'est restauré.")
    if not isinstance(r, dict):
        raise HTTPException(503, "L'Anneau a répondu quelque chose d'illisible : rien n'est restauré.")
    return r


def _date(le) -> str:
    le = str(le or "").strip()
    if not DATE.match(le):
        raise HTTPException(400, "Date attendue sous la forme AAAA-MM-JJ.")
    return le


def _sauves(le: str) -> dict:
    r = _lire_anneau(le)
    if not isinstance(r.get("reglages"), dict):
        raise HTTPException(404, f"L'Anneau n'a pas de réglages de Douze points pour le {le}.")
    return r


@app.get("/api/restaurer")
def restaurer_lire(le: str = ""):
    """Sans date : les jours sauvegardés chez l'Anneau. Avec une date : ce qui changerait (avant → sauvegardé)."""
    if not le:
        dates = _lire_anneau().get("dates") or []
        if not dates:
            raise HTTPException(404, "L'Anneau n'a encore aucune sauvegarde de Douze points.")
        return {"dates": [str(d) for d in dates]}
    le = _date(le)
    r = _sauves(le)
    with base(cfg().data) as cx:
        actuels = tous_reglages(cx)
    return {"le": le, "version": r.get("version", ""),
            "differences": maison.differences(actuels, r["reglages"], EXCLUS_SAUVEGARDE)}


@app.post("/api/restaurer")
def restaurer(corps: dict = Body(...)):
    """Applique les réglages sauvegardés ce jour-là qui diffèrent d'aujourd'hui (réglages seulement : ni soirée,
    ni invité, ni note). Permis même en lecture seule : rien n'est écrit chez un autre service."""
    le = _date(corps.get("le") if isinstance(corps, dict) else "")
    r = _sauves(le)
    with base(cfg().data) as cx:
        diffs = maison.differences(tous_reglages(cx), r["reglages"], EXCLUS_SAUVEGARDE)
        reglages = changer_reglages(cx, {d["cle"]: d["sauve"] for d in diffs}, restauration=le) if diffs else vue_reglages(cx)
    return {"le": le, "restaures": [d["cle"] for d in diffs], "reglages": reglages["reglages"]}


# ---------------------------------------------------------------- 1.30 : exporter et importer la configuration
# Demande du propriétaire (19/12/2026) : un fichier pour emporter la configuration ailleurs (le bac à sable par exemple).
# Un zip : configuration.json (les réglages, sans secret ni webhook : mêmes règles que la sauvegarde de l'Anneau),
# sons/<nom>.<ext> (l'original déposé par l'hôte quand il existe : remis au niveau à l'import), polices/hymne.<ext>,
# videos/<nom>.<ext>, logos/<édition>.<ext> (1.81.1). Ni soirée, ni invité, ni note. L'import montre d'abord ce qui changerait ; rien n'est retiré :
# un fichier absent du zip reste tel quel ici. Le zip reste privé (police sous licence, vidéo sous droits).
CONFIG_JSON = "configuration.json"
# 1.76 : tout ce qui s'exporte doit pouvoir revenir (avant : 464 Mo, une seule vidéo ; l'export du propriétaire en fait 617 depuis les vidéos par émission)
IMPORT_MAX = (12 * 400 + 200) * 1024 * 1024
IMPORT_DUREE = 30 * 60                               # un import en attente se périme au bout d'une demi-heure
IMPORTS: dict = {}                                   # jeton → {"chemin", "le", "contenu"} (un seul à la fois)


def _fichiers_config() -> list[tuple[str, Path]]:
    """(nom dans le zip, fichier sur le NAS) de tout ce qui s'exporte."""
    sortie = []
    for nom in SONS:
        f = _original_son(nom) or _fichier_son(nom)
        if f:
            sortie.append((f"sons/{nom}{f.suffix}", f))
    if (f := _fichier_police()):
        sortie.append((f"polices/hymne{f.suffix}", f))
    for nom in (*VIDEOS, *_films_decors(), *_films_decors("avant_devoilement")):
        # 1.84 : un film à assembler ne part pas dans l'export : trente films feraient plusieurs Go, et il se redépose tel quel
        if (f := _fichier_video(nom)) and not _etiquette(f):
            sortie.append((f"videos/{nom}{f.suffix}", f))
    sortie += [(f"logos/{f.name}", f) for f in logos.tous(cfg().data).values()]
    sortie += [(f"douze/{k}.{x}", cfg().data / "douze" / f"{k}.{x}") for k in douze_ville.tous(cfg().data) for x in ("json", "webp")
               if (cfg().data / "douze" / f"{k}.{x}").is_file()]          # 1.82
    return sortie


@app.get("/api/configuration/export")
def configuration_exporter():
    """Le zip de la configuration (session de l'hôte). Préparé dans le dossier des données, effacé après l'envoi."""
    import zipfile
    from starlette.background import BackgroundTask
    with base(cfg().data) as cx:
        reglages = maison.reglages_publics(tous_reglages(cx), EXCLUS_SAUVEGARDE)
        colles = habillages.colles(cx)                                # 1.51 : les habillages collés
        habits = list(colles.values())
    fichiers = _fichiers_config()
    entete = {"appli": APPLI, "version": __version__, "le": maintenant(), "reglages": reglages,
              "habillages": habits, "identifiants": list(colles), "fichiers": [n for n, _ in fichiers]}
    chemin = cfg().data / f".export-{secrets.token_hex(6)}.zip"
    try:
        with zipfile.ZipFile(chemin, "w", zipfile.ZIP_STORED) as z:       # sons, police et vidéo : déjà compressés
            z.writestr(CONFIG_JSON, json.dumps(entete, ensure_ascii=False, indent=2), zipfile.ZIP_DEFLATED)
            for nom, f in fichiers:
                z.write(f, nom)
    except Exception:
        chemin.unlink(missing_ok=True)
        raise
    with base(cfg().data) as cx:
        journal(cx, "configuration_exportee", "", {"reglages": len(reglages), "fichiers": entete["fichiers"]})
    jour = datetime.now().strftime("%Y-%m-%d")
    return FileResponse(chemin, media_type="application/zip", filename=f"douze-points-configuration-{jour}.zip",
                        headers={"Cache-Control": "no-store"}, background=BackgroundTask(chemin.unlink, missing_ok=True))


def _lire_import(chemin: Path) -> dict:
    """Vérifie le zip avant tout : noms permis seulement, tailles, formats reconnus aux premiers octets.
    Rend {"reglages", "version", "le", "fichiers": [{"zip", "sorte", "nom", "ext", "taille"}]}."""
    import zipfile
    try:
        z = zipfile.ZipFile(chemin)
    except (zipfile.BadZipFile, OSError):
        raise HTTPException(415, "Ce n'est pas un fichier de configuration de Douze points (zip attendu).")
    with z:
        noms = {i.filename: i for i in z.infolist() if not i.is_dir()}
        if CONFIG_JSON not in noms:
            raise HTTPException(415, "Ce zip n'a pas de configuration.json : ce n'est pas un export de Douze points.")
        if noms[CONFIG_JSON].file_size > 1024 * 1024:
            raise HTTPException(413, "configuration.json est trop lourd.")
        try:
            entete = json.loads(z.read(CONFIG_JSON).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise HTTPException(415, "configuration.json est illisible.")
        if not isinstance(entete, dict) or entete.get("appli") != APPLI or not isinstance(entete.get("reglages"), dict):
            raise HTTPException(415, "Ce fichier ne vient pas de Douze points.")
        fichiers = []
        for nom, info in sorted(noms.items()):
            if nom == CONFIG_JSON:
                continue
            if (m := re.fullmatch(r"douze/([a-z0-9-]{1,60})\.(webp|json)", nom)) and douze_ville.CLE.fullmatch(m[1]):                # 1.82
                if info.file_size > (douze_ville.OCTETS_MAX if m[2] == "webp" else 4096):
                    raise HTTPException(413, f"« {nom} » est trop lourd. Rien n'est importé.")
                if m[2] == "webp":
                    fichiers.append({"zip": nom, "sorte": "douze", "nom": m[1], "ext": "webp", "taille": info.file_size})
                continue
            if nom.startswith("logos/") and (m := logos.NOM.fullmatch(nom[6:])):                # 1.81.1
                if info.file_size > logos.IMAGE_MAX:
                    raise HTTPException(413, f"« {nom} » est trop lourd. Rien n'est importé.")
                with z.open(info) as f:
                    image = _format_image(f.read(16))
                if not image:
                    raise HTTPException(415, f"« {nom} » n'est pas reconnu. Rien n'est importé.")
                fichiers.append({"zip": nom, "sorte": "logos", "nom": f"{m[1].lower()}-{m[2]}", "ext": image[0], "taille": info.file_size})
                continue
            m = re.fullmatch(r"(sons|polices|videos)/([a-z0-9_-]+)\.([a-z0-9]+)", nom)
            sorte, base_nom, ext = m.groups() if m else ("", "", "")
            if sorte == "sons" and base_nom in SONS_RETIRES and ext in TYPES_SON:
                continue                                     # 1.41.1 : un export d'avant, avec des sons retirés
            permis = {"sons": (SONS, TYPES_SON, SON_MAX), "polices": (("hymne",), TYPES_POLICE, POLICE_MAX),
                      "videos": ((base_nom,) if _est_video(base_nom) else (), TYPES_VIDEO, VIDEO_MAX)}.get(sorte)
            if not permis or base_nom not in permis[0] or ext not in permis[1]:
                raise HTTPException(415, f"Fichier inattendu dans le zip : « {nom[:80]} ». Rien n'est importé.")
            if info.file_size > permis[2]:
                raise HTTPException(413, f"« {nom} » est trop lourd. Rien n'est importé.")
            with z.open(info) as f:
                debut = f.read(16)
            reconnu = {"sons": _type_son, "polices": _type_police, "videos": _type_video}[sorte](debut)
            if not reconnu:
                raise HTTPException(415, f"« {nom} » n'est pas reconnu. Rien n'est importé.")
            fichiers.append({"zip": nom, "sorte": sorte, "nom": base_nom, "ext": reconnu, "taille": info.file_size})
    habits = entete.get("habillages") if isinstance(entete.get("habillages"), list) else []
    ids = entete.get("identifiants") if isinstance(entete.get("identifiants"), list) else []
    return {"reglages": entete["reglages"], "version": str(entete.get("version", ""))[:20],
            "habillages": [d for d in habits[:HABILLAGES_MAX] if isinstance(d, dict) and not habillages.controler(d)],      # contrôlés comme un collage
            # 1.82 : leur ancien identifiant, pour que le film et la vidéo faits dans ce décor le retrouvent
            "anciens": {i: d for i, d in zip(ids, habits) if isinstance(i, str) and isinstance(d, dict)},
            "le": str(entete.get("le", ""))[:40], "fichiers": fichiers}


def _etat_fichiers(fichiers: list[dict]) -> list[dict]:
    """Pour l'écran : chaque fichier du zip, nouveau ici ou remplaçant celui d'ici."""
    def present(x):
        return {"sons": _fichier_son, "polices": lambda _n: _fichier_police(), "videos": _fichier_video, "logos": logos.tous(cfg().data).get, "douze": lambda n: douze_ville.trouver(cfg().data, n)}[x["sorte"]](x["nom"])
    return [{"sorte": x["sorte"], "nom": x["nom"], "taille": x["taille"],
             "etat": "remplace" if present(x) else "nouveau"} for x in fichiers]


def _purger_imports(sauf: str = "") -> None:
    for j in [j for j, v in IMPORTS.items() if j != sauf]:
        IMPORTS.pop(j)["chemin"].unlink(missing_ok=True)


@app.post("/api/configuration/import")
async def configuration_recevoir(request: Request):
    """Reçoit le zip (corps brut, en flux, jamais tout en mémoire) et dit ce qui changerait. Rien n'est appliqué."""
    annonce = request.headers.get("content-length")
    if annonce and annonce.isdigit() and int(annonce) > IMPORT_MAX:
        raise HTTPException(413, "Fichier trop lourd.")
    _purger_imports()
    # le zip, puis ses fichiers recopiés à côté : il faut deux fois sa taille, le temps de l'import
    if annonce and annonce.isdigit() and shutil.disk_usage(cfg().data).free < 2 * int(annonce):
        raise HTTPException(507, "Pas assez de place sur le NAS pour cet import.")
    jeton = secrets.token_urlsafe(12)
    chemin = cfg().data / f".import-{secrets.token_hex(6)}.zip"
    taille = 0
    try:
        with open(chemin, "wb") as sortie:
            async for morceau in request.stream():
                taille += len(morceau)
                if taille > IMPORT_MAX:
                    raise HTTPException(413, "Fichier trop lourd.")
                sortie.write(morceau)
        contenu = await asyncio.get_running_loop().run_in_executor(None, _lire_import, chemin)
    except BaseException:
        chemin.unlink(missing_ok=True)
        raise
    IMPORTS[jeton] = {"chemin": chemin, "le": time.time(), "contenu": contenu}
    with base(cfg().data) as cx:
        diffs = maison.differences(tous_reglages(cx), contenu["reglages"], EXCLUS_SAUVEGARDE)
    return {"jeton": jeton, "version": contenu["version"], "exporte_le": contenu["le"], "differences": diffs,
            "habillages": [d["nom"] for d in _habillages_nouveaux(contenu)], "fichiers": _etat_fichiers(contenu["fichiers"])}


def _habillages_nouveaux(contenu: dict) -> list[dict]:
    with lecture(cfg().data) as cx:
        ici = list(habillages.colles(cx).values())
    return [d for d in contenu["habillages"] if d not in ici]


@app.post("/api/configuration/import/{jeton}")
async def configuration_importer(jeton: str):
    """Applique l'import vu : réglages d'abord (tous vérifiés avant d'écrire), puis les fichiers un par un."""
    imp = IMPORTS.get(jeton)
    if not imp or time.time() - imp["le"] > IMPORT_DUREE:
        _purger_imports()
        raise HTTPException(410, "Cet import n'est plus en attente : renvoie le fichier.")
    import zipfile
    contenu = imp["contenu"]
    with base(cfg().data) as cx:
        diffs = maison.differences(tous_reglages(cx), contenu["reglages"], EXCLUS_SAUVEGARDE)
        if diffs:
            changer_reglages(cx, {d["cle"]: d["sauve"] for d in diffs}, importe=True)
        nouveaux = _habillages_nouveaux(contenu)
        ici = [(d, i) for i, d in habillages.colles(cx).items()]
        neufs = [_garder_habillage(cx, d) for d in nouveaux]
        places = [*ici, *zip(nouveaux, neufs)]
        suit = {ancien: i for ancien, d in contenu["anciens"].items() if ancien not in {i for _, i in places} and (i := next((i for x, i in places if x == d), ""))}
    if suit and (decors := _lu_json("decors_videos")):
        _poser_json("decors_videos", {k: suit.get(v, v) for k, v in decors.items()})
    for x in contenu["fichiers"]:
        debut, sep, decor = x["nom"].partition("--")
        if x["sorte"] == "videos" and sep and decor in suit:
            x["nom"] = f"{debut}--{suit[decor]}"
    faits, erreurs = [], []
    try:
        with zipfile.ZipFile(imp["chemin"]) as z:
            for x in contenu["fichiers"]:
                try:
                    if x["sorte"] == "sons":
                        await _remplacer_son(x["nom"], z.read(x["zip"]), origine="import")
                    elif x["sorte"] == "polices":
                        donnees = z.read(x["zip"])
                        if _type_police(donnees) != x["ext"]:
                            raise HTTPException(415, "police non reconnue")
                        _ecrire_police(donnees, x["ext"], origine="import")
                    elif x["sorte"] == "douze":
                        try:
                            texte = json.loads(z.read(f"douze/{x['nom']}.json"))
                            ville, pourquoi = str(texte["ville"])[:60], str(texte.get("pourquoi") or "")[:240]
                        except (KeyError, TypeError, ValueError):
                            ville, pourquoi = x["nom"].replace("-", " ").title(), ""
                        await run_in_threadpool(douze_ville.ranger, cfg().data, x["nom"], ville, z.read(x["zip"]), pourquoi)
                    elif x["sorte"] == "logos":
                        logos.ranger(cfg().data, x["nom"], z.read(x["zip"]), x["ext"])
                    else:
                        await asyncio.get_running_loop().run_in_executor(None, _importer_video, z, x)
                    faits.append(x["zip"])
                except (HTTPException, douze_ville.ImageRefusee) as e:
                    erreurs.append(f"{x['zip']} : {getattr(e, 'detail', e)}")
        _caler_connus()                                    # 1.76
    finally:
        IMPORTS.pop(jeton, None)
        imp["chemin"].unlink(missing_ok=True)
    with base(cfg().data) as cx:
        journal(cx, "configuration_importee", contenu["version"],
                {"cles": [d["cle"] for d in diffs], "fichiers": faits, "habillages": len(neufs), "erreurs": len(erreurs)})
    return {"reglages": [d["cle"] for d in diffs], "habillages": len(neufs), "fichiers": faits, "erreurs": erreurs}


def _importer_video(z, x: dict) -> None:
    """La vidéo, recopiée du zip par morceaux dans un fichier temporaire du dossier des vidéos, puis renommée."""
    dossier = _dossier_videos()
    dossier.mkdir(parents=True, exist_ok=True)
    temporaire = dossier / f".import-{x['nom']}-{secrets.token_hex(6)}"
    try:
        with z.open(x["zip"]) as source, open(temporaire, "wb") as cible:
            shutil.copyfileobj(source, cible, 1024 * 1024)
        with open(temporaire, "rb") as f:
            if _type_video(f.read(16)) != x["ext"]:
                raise HTTPException(415, "vidéo non reconnue")
        for autre in TYPES_VIDEO:
            (dossier / f"{x['nom']}.{autre}").unlink(missing_ok=True)
        temporaire.replace(dossier / f"{x['nom']}.{x['ext']}")
    finally:
        temporaire.unlink(missing_ok=True)
    with base(cfg().data) as cx:
        journal(cx, "video_deposee", x["nom"], {"format": x["ext"], "taille": x["taille"], "origine": "import"})


@app.delete("/api/configuration/import/{jeton}")
def configuration_annuler(jeton: str):
    imp = IMPORTS.pop(jeton, None)
    if imp:
        imp["chemin"].unlink(missing_ok=True)
    return {"annule": bool(imp)}


@app.get("/api/concours")
def concours_lire():
    """La liste des concours proposés à la création d'une soirée, avec le nombre de soirées de chacun."""
    with base(cfg().data) as cx:
        return [dict(r) for r in cx.execute(
            "SELECT c.id, c.nom, c.actif, (SELECT COUNT(*) FROM soiree s WHERE s.concours=c.nom) AS soirees "
            "FROM concours c ORDER BY c.nom COLLATE NOCASE")]


@app.post("/api/concours")
def concours_ajouter(corps: dict = Body(...)):
    nom = " ".join(str(corps.get("nom", "")).split())[:60]
    if not nom:
        raise HTTPException(422, "Il faut un nom de concours.")
    with base(cfg().data) as cx:
        existant = cx.execute("SELECT id, actif FROM concours WHERE nom=?", (nom,)).fetchone()
        if existant and existant["actif"]:
            raise HTTPException(409, "Ce concours est déjà dans la liste.")
        if existant:        # retiré auparavant : il revient
            cx.execute("UPDATE concours SET actif=1, nom=? WHERE id=?", (nom, existant["id"]))
            return {"id": existant["id"]}
        return {"id": cx.execute("INSERT INTO concours(nom) VALUES(?)", (nom,)).lastrowid}


@app.delete("/api/concours/{concours_id}")
def concours_retirer(concours_id: int):
    """Retiré de la liste proposée. Les soirées déjà créées gardent son nom ; sans soirée, il est effacé."""
    with base(cfg().data) as cx:
        c = cx.execute("SELECT nom FROM concours WHERE id=?", (concours_id,)).fetchone()
        if not c:
            raise HTTPException(404, "Concours inconnu.")
        if cx.execute("SELECT COUNT(*) FROM concours WHERE actif=1 AND id<>?", (concours_id,)).fetchone()[0] == 0:
            raise HTTPException(409, "Il faut garder au moins un concours dans la liste.")
        if cx.execute("SELECT 1 FROM soiree WHERE concours=?", (c["nom"],)).fetchone():
            cx.execute("UPDATE concours SET actif=0 WHERE id=?", (concours_id,))
        else:
            cx.execute("DELETE FROM concours WHERE id=?", (concours_id,))
        journal(cx, "concours_retire", "", {"nom": c["nom"]})
    return {"ok": True}


# ================================================================ régie : soirées

@app.get("/api/soirees")
def soirees():
    """Toutes les soirées, la plus récente d'abord. 1.33 : une soirée dévoilée porte aussi `cloturee_le`, `a_cloturer`,
    `manques`, `version`, `demi` (l'écran Soirées range les clôturées dans « Passées »)."""
    with lecture(cfg().data) as cx:        # 1.13.1 : lecture seule (aucun verrou d'écriture)
        return [_resume_cloture(cx, s) if s["etat"] in ("devoilee", "archivee") else _resume(s)
                for s in cx.execute("SELECT * FROM soiree ORDER BY id DESC")]


def _date_soiree(v) -> str | None:
    """La date de la soirée « AAAA-MM-JJ » ; vide : aucune."""
    v = str(v or "").strip()[:10]
    if not v:
        return None
    try:
        return date.fromisoformat(v).isoformat()
    except ValueError:
        raise HTTPException(422, "La date de la soirée s'écrit AAAA-MM-JJ.")


def _heure_soiree(v) -> str | None:
    """1.35 : l'heure de la soirée « HH:MM » (0 à 23 h) ; vide : aucune."""
    v = str(v or "").strip()
    if not v:
        return None
    if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", v):
        raise HTTPException(422, "L'heure de la soirée s'écrit HH:MM.")
    return v


@app.post("/api/soirees")
def soiree_creer(corps: dict = Body(...)):
    concours, emission = str(corps.get("concours", "")), str(corps.get("emission", ""))
    nom = " ".join(str(corps.get("nom", "")).split())[:80]
    ville = " ".join(str(corps.get("ville", "")).split())[:60]
    pays = lire_pays_hote(corps.get("pays_hote"))
    try:
        annee = int(corps.get("annee"))
    except (TypeError, ValueError):
        raise HTTPException(422, "Il faut une année.")
    if emission not in EMISSIONS or not 1956 <= annee <= 2100:
        raise HTTPException(422, "Concours, année et émission sont nécessaires.")
    date_soiree, heure = _date_soiree(corps.get("date")), _heure_soiree(corps.get("heure"))
    with base(cfg().data) as cx:
        connu = cx.execute("SELECT nom FROM concours WHERE nom=? AND actif=1", (concours,)).fetchone()
        if not connu:
            raise HTTPException(422, "Ce concours n'est pas dans la liste : ajoute-le dans les Réglages.")
        concours = connu["nom"]
        nom = nom or titre_evenement(concours, annee, emission, ville)[:80]      # sans titre écrit : il est fabriqué
        soiree_id = cx.execute(
            "INSERT INTO soiree(concours, annee, emission, date, heure, nom, ville, pays_hote, jeton_invite, cree_le) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (concours, annee, emission, date_soiree, heure, nom, ville or None, pays,
             secrets.token_urlsafe(18), maintenant())).lastrowid
        journal(cx, "soiree_creee", str(soiree_id))
    _poser_logo_officiel(soiree_id)
    return {"id": soiree_id}


def _poser_logo_officiel(soiree_id: int) -> None:
    """1.82 (choix du propriétaire du 01/01/2027) : le logo importé de l'édition se met tout seul sur les écrans. Un logo déjà là reste ; une
    image qui ne convient pas n'empêche rien. Hors de la boucle du serveur (route ordinaire, ou `to_thread`)."""
    with lecture(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
    if s["logo"] or not (chemin := _logo_edition(s)):
        return
    try:
        asyncio.run(_ranger_image(soiree_id, "logo", chemin.read_bytes()))
    except (HTTPException, OSError):
        pass


@app.get("/api/soirees/{soiree_id}")
def soiree_lire(soiree_id: int):
    """La régie ne voit aucune note ni aucun classement avant le dévoilement : l'hôte note lui aussi."""
    with lecture(cfg().data) as cx:        # 1.13.1 : lecture seule
        s = _soiree(cx, soiree_id)
        gens = _participants(cx, soiree_id)
        attendus = [g for g in gens if g["etat"] != "ecarte"]
        return {**_resume(s), "jeton_invite": s["jeton_invite"], "chanson_en_cours": s["chanson_en_cours"],
                "mode_devoilement": s["mode_devoilement"], "pas_devoilement": s["pas_devoilement"],
                # 1.12 : `hors_points` dit quelle chanson est notre pays (réglage avant le dévoilement, figé ensuite)
                "forcee": bool(s["forcee"]), "chansons": _avec_marque(ch := _chansons(cx, soiree_id), exclues(s, ch)),
                "participants": gens,
                "tous_envoye": bool(attendus) and all(g["etat"] == "envoye" for g in attendus),
                "ouverture_le": s["ouverture_le"],       # 1.21 : l'ouverture « tout le monde est là » déjà jouée
                "logo_edition": p.name + f"-{p.stat().st_mtime_ns}" if (p := _logo_edition(s)) else "",         # 1.81
                "titre_lignes": titre_lignes(s),     # 1.34 : le billet d'invitation écrit le titre sur trois lignes
                "lien": f"{lien}/invite/{s['jeton_invite']}" if (lien := adresse()) else ""}


@app.put("/api/soirees/{soiree_id}/image/{sorte}")
async def image_deposer(soiree_id: int, sorte: str, request: Request):
    """Logo, bannière ou poster de l'évènement, déposés par l'hôte. Gardés dans /data/images, jamais dans le dépôt.
    1.9 : la photo apéro passe par PUT /api/soirees/<id>/apero (HEIC accepté, copie réduite, envoi à Immich)."""
    if sorte not in IMAGES or sorte == "apero":
        raise HTTPException(404, "Image inconnue.")
    return await _ranger_image(soiree_id, sorte, await request.body())


async def _ranger_image(soiree_id: int, sorte: str, contenu: bytes) -> dict:
    trouve = _format_photo(contenu[:16])
    # 1.13.1 : une photo d'iPhone en HEIC est acceptée (25 Mo, comme les photos) et rangée en JPEG : ni la télé ni
    # Safari ailleurs que sur Apple ne lisent le HEIC. Les autres formats restent à 6 Mo.
    # 1.22.1 : au-delà de 512 Ko, ils sont rangés en WebP réduit (ecran.alleger) ; sinon, gardés tels quels.
    heic = bool(trouve) and trouve[0] == "heic"
    if len(contenu) > (PHOTO_MAX if heic else IMAGE_MAX):
        raise HTTPException(413, f"Image trop lourde : {'25' if heic else '6'} Mo au plus.")
    if not trouve:
        raise HTTPException(415, "Format non reconnu : il faut une image PNG, JPEG, WebP ou HEIC.")
    dossier = cfg().data / "images"
    dossier.mkdir(parents=True, exist_ok=True)
    nom = f"soiree-{soiree_id}-{sorte}-{secrets.token_hex(4)}.{'jpg' if heic else trouve[0]}"
    allege = False
    if not heic and len(contenu) > ecran.SEUIL_ALLEGER:
        brut = dossier / ("." + nom)
        brut.write_bytes(contenu)
        leger = nom.rsplit(".", 1)[0] + ".webp"
        try:
            allege = ecran.alleger(brut, dossier / leger)
        finally:
            brut.unlink(missing_ok=True)
        if allege:
            nom = leger
    if heic:
        brut = dossier / ("." + nom + ".heic")
        brut.write_bytes(contenu)
        try:
            lu = ecran.vignette(brut, dossier / nom, ecran.COTE_IMAGE)
        finally:
            brut.unlink(missing_ok=True)
        if not lu:
            raise HTTPException(415, "Cette photo HEIC ne se lit pas : enregistre-la en JPEG et réessaie.")
    with base(cfg().data) as cx:
        ancien = _soiree(cx, soiree_id)[sorte]
        if not heic and not allege:
            (dossier / nom).write_bytes(contenu)
        cx.execute(f"UPDATE soiree SET {sorte}=? WHERE id=?", (nom, soiree_id))
    if ancien:
        (dossier / ancien).unlink(missing_ok=True)
    if sorte == "logo":
        # 1.33.3 : un logo détouré trop proche du fond sombre reçoit une plaque, calculée une fois ici et gardée
        plaque = await asyncio.to_thread(ecran.plaque_logo, dossier / nom)
        with base(cfg().data) as cx:
            cx.execute("UPDATE soiree SET logo_plaque=? WHERE id=?", (plaque, soiree_id))
        return {"images": {sorte: nom, "logo_plaque": plaque}}
    return {"images": {sorte: nom}}


@app.delete("/api/soirees/{soiree_id}/image/{sorte}")
def image_retirer(soiree_id: int, sorte: str):
    if sorte not in IMAGES:
        raise HTTPException(404, "Image inconnue.")
    with base(cfg().data) as cx:
        ancien = _soiree(cx, soiree_id)[sorte]
        cx.execute(f"UPDATE soiree SET {sorte}=NULL{', logo_plaque=NULL' if sorte == 'logo' else ''} WHERE id=?", (soiree_id,))
        journal(cx, "image_retiree", str(soiree_id), {"sorte": sorte})
    if ancien:
        (cfg().data / "images" / ancien).unlink(missing_ok=True)
    return {"ok": True}


@app.get("/api/soirees/{soiree_id}/image/{sorte}")
def image_lire(soiree_id: int, sorte: str):
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
    return _servir_image(s, sorte)


# ---------------------------------------------------------------- 1.81 : les logos des éditions (app/logos.py)
def _logo_edition(s) -> Path | None:
    return logos.trouver(cfg().data, cle_pays(s["concours"] or ""), s["annee"])


def _logo_officiel(s) -> dict | None:
    """1.82 (demande du propriétaire du 01/01/2027) : { cle, version } du logo de l'édition ; version vide : pas importé ; None : aucun concours
    connu, ou pas d'année."""
    f, annee = logos.famille(cle_pays(s["concours"] or "")), int(s["annee"] or 0)
    if not f or not 1950 <= annee <= 2099:
        return None
    p = _logo_edition(s)
    return {"cle": f"{f}-{annee}", "version": f"{p.stat().st_mtime_ns // 1_000_000:x}" if p else ""}


@app.get("/api/logos-editions")
def logos_lire():
    return {"editions": list(logos.tous(cfg().data))}


@app.put("/api/logos-editions")
async def logos_importer(request: Request):
    """Un zip d'images nommées « esc-1985.png ». Les éditions déjà là sont remplacées, les autres restent."""
    if int(request.headers.get("content-length") or 0) > logos.ZIP_MAX:
        raise HTTPException(413, f"Fichier trop lourd : {logos.ZIP_MAX // 1024 // 1024} Mo au plus.")
    contenu = bytearray()
    async for morceau in request.stream():
        contenu += morceau
        if len(contenu) > logos.ZIP_MAX:
            raise HTTPException(413, f"Fichier trop lourd : {logos.ZIP_MAX // 1024 // 1024} Mo au plus.")
    try:
        r = await asyncio.to_thread(logos.importer, cfg().data, bytes(contenu), _format_image)
    except ValueError:
        raise HTTPException(415, "Ce n'est pas un fichier zip.")
    if not r["recus"]:
        raise HTTPException(422, "Aucun logo reconnu. Il faut des images nommées par édition : esc-1985.png, junior-2012.jpg, asia-2026.png, intervision-2025.png.")
    return {**r, "editions": list(logos.tous(cfg().data))}


@app.get("/api/logos-editions/{cle}")
def logo_officiel_lire(cle: str):
    if not (p := logos.tous(cfg().data).get(cle)):
        raise HTTPException(404, "Pas de logo pour cette édition.")
    return FileResponse(p, headers={"Cache-Control": "no-cache"})


@app.put("/api/logos-editions/{cle}")
async def logo_officiel_deposer(cle: str, request: Request):
    """1.82 : une seule image, pour une seule édition (le zip reste dans les Réglages)."""
    if not logos.NOM.fullmatch(f"{cle}.png") or cle != cle.lower():
        raise HTTPException(404, "Édition inconnue.")
    contenu = bytearray()
    async for morceau in request.stream():
        contenu += morceau
        if len(contenu) > logos.IMAGE_MAX:
            raise HTTPException(413, f"Image trop lourde : {logos.IMAGE_MAX // 1024 // 1024} Mo au plus.")
    if not (vrai := _format_image(bytes(contenu[:16]))):
        raise HTTPException(415, "Il faut une image png, jpeg ou webp.")
    await asyncio.to_thread(logos.ranger, cfg().data, cle, bytes(contenu), vrai[0])
    with lecture(cfg().data) as cx:              # les soirées de cette édition pas encore lancées, sans logo, le prennent
        attendent = [r["id"] for r in cx.execute("SELECT * FROM soiree WHERE etat='brouillon' AND logo IS NULL AND annee=?", (int(cle[-4:]),))
                     if (o := _logo_officiel(r)) and o["cle"] == cle]
    for i in attendent:
        await asyncio.to_thread(_poser_logo_officiel, i)
    return {"ok": True}


@app.delete("/api/logos-editions")
def logos_vider():
    return {"retires": logos.vider(cfg().data)}


@app.get("/api/soirees/{soiree_id}/logo-edition")
def logo_edition_lire(soiree_id: int):
    with lecture(cfg().data) as cx:
        chemin = _logo_edition(_soiree(cx, soiree_id))
    if not chemin:
        raise HTTPException(404, "Pas de logo pour cette édition.")
    return FileResponse(chemin, headers={"Cache-Control": "no-cache"})


@app.post("/api/soirees/{soiree_id}/logo-edition")
async def logo_edition_poser(soiree_id: int):
    """Le logo importé de cette édition devient celui de la soirée, comme s'il était déposé à la main."""
    with lecture(cfg().data) as cx:
        chemin = _logo_edition(_soiree(cx, soiree_id))
    if not chemin:
        raise HTTPException(404, "Pas de logo pour cette édition.")
    return await _ranger_image(soiree_id, "logo", chemin.read_bytes())


@app.get("/api/soirees/{soiree_id}/qr.svg")
def qr(soiree_id: int):
    """Le QR code du lien des invités, pour l'écran d'accueil. Clair sur fond sombre, bord compris."""
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
    lien = adresse()
    if not lien:
        raise HTTPException(409, SANS_ADRESSE)
    tampon = io.BytesIO()
    segno.make(f"{lien}/invite/{s['jeton_invite']}", error="m").save(
        tampon, kind="svg", scale=10, border=3, dark="#151311", light="#f2ece2", xmldecl=False)
    return Response(tampon.getvalue(), media_type="image/svg+xml")


# ---------------------------------------------------------------- 1.34 : inviter (message d'invitation et billets)

def _ia_du_pc():
    """La fonction qui interroge l'IA du PC, ou None si DOUZE_POINTS_OLLAMA_URL et DOUZE_POINTS_OLLAMA_MODELE ne sont pas
    tous deux réglés (aucun modèle n'est deviné)."""
    c = cfg()
    if not (c.ollama_url and c.ollama_modele):
        return None
    cable = {"secours": c.ollama_url_secours} if c.ollama_url_secours else {}
    return lambda consigne, delai: invitation.appeler_ollama(c.ollama_url, c.ollama_modele, consigne, delai, **cable)


@app.post("/api/soirees/{soiree_id}/invitation")
async def invitation_composer(soiree_id: int, corps: dict = Body(default={})):
    """Un message d'invitation pour toute la soirée : jury et public parmi les invités attendus, la date, le lien des
    invités. {ton, version} : `version` ne sert qu'aux messages tout prêts (« Autre version » passe au suivant). Rien n'est
    écrit dans la base. Le lien des invités est le seul jeton qui peut figurer dans le texte."""
    ton = str(corps.get("ton") or invitation.TONS[0])
    if ton not in invitation.TONS:
        raise HTTPException(422, "Ton inconnu.")
    try:
        version = int(corps.get("version") or 0)
    except (TypeError, ValueError):
        raise HTTPException(422, "Version illisible.")
    with lecture(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        gens, chansons = _participants(cx, soiree_id), _chansons(cx, soiree_id)
    lien = f"{adresse()}/invite/{s['jeton_invite']}" if adresse() else ""
    contexte = invitation.contexte_de(s, gens, lien, chansons)
    ia = _ia_du_pc()
    r = await invitation.composer(contexte, ton, version, ia)
    return {**r, "ton": ton, "ia_reglee": ia is not None, "modeles": invitation.NOMBRE_MODELES, "lien": lien,
            "jury": contexte["jury"], "public": contexte["public"], "date": contexte["date"]}


INVITATION_SON = "volume=0.55,afade=t=in:d=0.6"          # la musique d'attente, sous les écrans


@app.get("/api/soirees/{soiree_id}/invitation/video")
def invitation_video(soiree_id: int):
    """1.85 (demande du propriétaire du 02/01/2027) : les écrans des invités en une vidéo verticale, à joindre à l'invitation. Elle est livrée avec
    l'appli, une par écran de note (scripts/video_invites.py, tout y est inventé) ; la musique d'attente de l'émission s'y ajoute ici, sans réencoder l'image."""
    with lecture(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
    video = cfg().static / "invitation" / f"{_affichage_note()}.mp4"
    if not video.is_file():
        raise HTTPException(404, "Cette vidéo n'est pas dans l'appli.")
    son, nom = _son_de("attente", s["emission"]), "12 points - sur ton telephone.mp4"
    if not son:
        return FileResponse(video, media_type="video/mp4", filename=nom)
    dossier = cfg().data / "invitation"
    dossier.mkdir(parents=True, exist_ok=True)
    sortie = dossier / f"{assemblage.empreinte('invitation', _version_fichier(video), _version_fichier(son), INVITATION_SON)}.mp4"
    if not sortie.is_file():
        temporaire = dossier / f".{secrets.token_hex(6)}.mp4"
        try:
            d = montage.decrire(video)["duree"]
            montage._lancer(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(video), "-stream_loop", "-1", "-i", str(son), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-ac", "2",
                             "-ar", "48000", "-af", f"{INVITATION_SON},afade=t=out:st={max(0.0, d - 2.5):.2f}:d=2.5", "-t", f"{d:.3f}", "-movflags", "+faststart", str(temporaire)], 180)
            temporaire.replace(sortie)
        except (montage.MontageErreur, OSError, ValueError) as e:          # un son illisible : la vidéo part sans musique
            logging.getLogger("douze-points").warning("Vidéo de l'invitation sans musique : %s", e)
            return FileResponse(video, media_type="video/mp4", filename=nom)
        finally:
            temporaire.unlink(missing_ok=True)
        for vieux in sorted((f for f in dossier.glob("*.mp4") if f != sortie), key=lambda f: -f.stat().st_mtime)[5:]:
            vieux.unlink(missing_ok=True)
    return FileResponse(sortie, media_type="video/mp4", filename=nom)


def cle_pays(nom: str) -> str:
    """Un nom de pays sans accents ni majuscules (même règle que l'interface, frontend/src/lib/pays.js)."""
    import unicodedata
    simple = "".join(c for c in unicodedata.normalize("NFD", nom.casefold()) if unicodedata.category(c) != "Mn")
    return simple.replace("'", " ").replace("\u2019", " ").strip()


DRAPEAU_EN_TETE = re.compile("^\\s*([\U0001F1E6-\U0001F1FF]{2})\\s*")


def _nombre_colle(v: str, ligne: int, nom: str, bas: int, haut: int) -> int | None:
    """1.13 : une colonne de vrais votes dans la liste collée : vide (ou un tiret) = rien ; sinon un entier borné."""
    v = v.replace("\u202f", "").replace("\xa0", "").replace(" ", "").strip()
    if v in ("", "-", "—", "–"):
        return None
    if not v.isdigit() or not bas <= int(v) <= haut:
        raise HTTPException(422, f"Ligne {ligne} : {nom} est un nombre de {bas} à {haut}, ou rien.")
    return int(v)


def lire_statut(texte) -> str:
    """1.28 : « Big 5 », « big5 », « Big Five » → big5 ; « Hôte », « organisateur », « host » → hote ; sinon vide."""
    t = cle_pays(str(texte or "")).replace(" ", "")
    if t.startswith("big"):
        return "big5"
    if t.startswith(("hote", "host", "organis", "paysorganis", "paysh")):
        return "hote"
    return ""


def lire_collage(texte: str) -> list[dict]:
    """Une chanson par ligne ; champs séparés par une tabulation ou un point-virgule : pays, artiste, titre.
    1.13 : puis, si le concours a déjà eu lieu, les vrais votes : points du jury, points du public, rang final
    (colonnes vides sinon). Une ligne d'en-tête « Pays;Artiste;… » est ignorée.
    1.28 : puis le statut, « Big 5 » ou « Hôte » (qualifiés d'office), vide sinon.
    1.72 : puis les liens d'écoute (YouTube, Spotify, Apple Music), dans n'importe quel ordre ; un autre lien est ignoré.
    Un numéro de passage en tête de ligne est accepté et ignoré : c'est l'ordre des lignes qui compte.
    0.8 : une ligne copiée d'un site de fans, « 🇧🇹 Bhutan: Artiste - Titre », est aussi comprise : le drapeau
    donne le code du pays, puis le pays avant « : », l'artiste et le titre de part et d'autre de « - »."""
    chansons, passages = [], []
    for numero, ligne in enumerate(texte.splitlines(), start=1):
        champs = [c.strip() for c in (ligne.split("\t") if "\t" in ligne else ligne.split(";"))]
        passage = None
        if champs and champs[0].rstrip(".").isdigit():
            passage = int(champs[0].rstrip("."))
            champs = champs[1:]
        if champs and cle_pays(champs[0]) in ("pays", "country", "ordre", "passage", "n", "no", "n°", "#"):   # 1.13 : l'en-tête
            continue
        if ligne.strip().startswith("```"):                              # 1.13 : le bloc de code d'une IA
            continue
        champs = [c for c in champs] + ["", "", "", "", "", "", ""]
        pays, artiste, titre, code = champs[0], champs[1], champs[2], ""
        m = DRAPEAU_EN_TETE.match(pays)
        if m:
            code = "".join(chr(ord(x) - 0x1F1E6 + 65) for x in m.group(1))
            pays = pays[m.end():]
        if not artiste and not titre and ": " in pays:
            pays, suite = pays.split(": ", 1)
            artiste, _, titre = suite.partition(" - ")
        if pays.strip():
            chansons.append({"pays": pays.strip(), "artiste": artiste.strip(), "titre": titre.strip(), "code_pays": code,
                             "jury": _nombre_colle(champs[3], numero, "le jury", 0, 9999),
                             "public": _nombre_colle(champs[4], numero, "le public", 0, 9999),
                             "rang": _nombre_colle(champs[5], numero, "le rang", 1, 99),
                             "statut": lire_statut(champs[6]) if not champs[6].startswith(("http", "[")) else "",
                             "liens": liens.trier(champs[3:])})
            passages.append(passage)
    # 1.13.1 : l'ordre de passage en tête de ligne. Donné pour toutes les chansons, sans doublon : la liste est
    # rangée d'après lui ; sinon c'est l'ordre des lignes qui compte (comme avant).
    if chansons and None not in passages and len(set(passages)) == len(passages):
        chansons = [c for _, c in sorted(zip(passages, chansons), key=lambda x: x[0])]
    return chansons


def _entier_ou_rien(v) -> int | None:
    return v if isinstance(v, int) and not isinstance(v, bool) else None


@app.put("/api/soirees/{soiree_id}/chansons")
def chansons_remplacer(soiree_id: int, corps: dict = Body(...)):
    """Brouillon : la liste entière, dans l'ordre de passage (lignes, ou texte collé)."""
    return _remplacer_chansons(soiree_id, lire_collage(str(corps["texte"])) if "texte" in corps else list(corps.get("chansons") or []))


def _remplacer_chansons(soiree_id: int, chansons: list[dict]) -> dict:
    with base(cfg().data) as cx:      # les noms de pays déjà reliés par l'hôte reçoivent leur drapeau
        alias = {r["cle"]: r["code"] for r in cx.execute("SELECT cle, code FROM alias_pays")}
    for c in chansons:
        if not c.get("code_pays") and cle_pays(str(c.get("pays", ""))) in alias:
            c["code_pays"] = alias[cle_pays(str(c["pays"]))]
    if len(chansons) > 60:
        raise HTTPException(422, "Soixante chansons au plus.")
    with base(cfg().data) as cx:
        if _soiree(cx, soiree_id)["etat"] != "brouillon":
            raise HTTPException(409, "La soirée est ouverte : seuls les libellés se corrigent encore.")
        cx.execute("DELETE FROM chanson WHERE soiree_id=?", (soiree_id,))
        for i, c in enumerate(chansons):
            pays = " ".join(str(c.get("pays", "")).split())[:60]
            if not pays:
                raise HTTPException(422, f"Ligne {i + 1} : il manque le pays.")
            # 1.13 : les vrais votes collés avec la liste (concours déjà passé) sont enregistrés tout de suite
            cx.execute("INSERT INTO chanson(soiree_id, ordre, pays, code_pays, artiste, titre, officiel_jury, "
                       "officiel_public, officiel_rang, statut, lien_youtube, lien_spotify, lien_apple) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       (soiree_id, i + 1, pays, str(c.get("code_pays") or "")[:2].upper() or None,
                        str(c.get("artiste") or "").strip()[:120], str(c.get("titre") or "").strip()[:120],
                        _entier_ou_rien(c.get("jury")), _entier_ou_rien(c.get("public")), _entier_ou_rien(c.get("rang")),
                        lire_statut(c.get("statut")), *(liens.trier((c.get("liens") or {}).values()).get(x) for x in liens.SERVICES)))
        rendu = {"chansons": _chansons(cx, soiree_id)}
    if rendu["chansons"]:
        _liens_en_fond(soiree_id)
    return rendu


def _lire_oembed(adresse_: str) -> tuple[int, dict | None]:
    r = httpx.get(adresse_, timeout=6, follow_redirects=False)
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, None


def _verifier_liens(soiree_id: int, connus: dict[int, dict] | None = None) -> None:
    """1.72 : après le collage, hors de la route : un lien qui ne mène pas à la bonne chanson est effacé (la recherche le remplace)."""
    with lecture(cfg().data) as cx:
        chansons = _chansons(cx, soiree_id)
    def faux_lien(c, x) -> bool:
        lien = c[f"lien_{x}"]
        if lien == ((connus or {}).get(c["id"]) or {}).get(x):
            return not liens.vivant(x, lien, _lire_oembed)
        return liens.verifier(x, lien, c["artiste"], c["titre"], _lire_oembed) is False
    faux = [(c["id"], x, c[f"lien_{x}"]) for c in chansons for x in liens.OEMBED if c[f"lien_{x}"] and faux_lien(c, x)]
    if faux:
        with base(cfg().data) as cx:
            for cid, x, lien in faux:
                cx.execute(f"UPDATE chanson SET lien_{x}=NULL WHERE id=? AND lien_{x}=?", (cid, lien))
        logging.getLogger("douze_points").info("Liens d'écoute écartés : %s", len(faux))


# ================================================================ 1.73 : les éditions de l'Eurovision, lues sur GitHub

def _liens_du_catalogue(soiree_id: int) -> tuple[list[dict], dict[int, dict]]:
    """Les chansons de la soirée, et pour chacune les liens que le catalogue lui connaît (même pays, même chanson)."""
    with lecture(cfg().data) as cx:
        s, chansons = dict(_soiree(cx, soiree_id)), _chansons(cx, soiree_id)
    if not catalogue.famille(s["concours"]):
        return chansons, {}
    c = _catalogue()
    c.rafraichir()
    paires = c.apparier(chansons, s["concours"], s["annee"], s["emission"], code_de)
    return chansons, {x["id"]: paires[x["id"]]["liens"] for x in chansons if x["id"] in paires and catalogue.meme_chanson(x, paires[x["id"]])}


def _soigner_liens(soiree_id: int) -> int:
    """Hors de la route : écarte les liens faux, puis remplit ceux qui manquent d'après le catalogue. Un lien déjà là n'est jamais remplacé.
    Un lien du catalogue est cru sur la chanson (des titres de vidéo disent seulement « ESC 2001 Russia ») : seule une page absente l'écarte."""
    _, connus = _liens_du_catalogue(soiree_id)
    _verifier_liens(soiree_id, connus)
    with lecture(cfg().data) as cx:
        chansons = _chansons(cx, soiree_id)
    neufs = [(c["id"], x, connus[c["id"]][x]) for c in chansons for x in liens.OEMBED if not c[f"lien_{x}"] and x in connus.get(c["id"], {})]
    neufs = [n for n in neufs if liens.vivant(n[1], n[2], _lire_oembed)]
    if neufs:
        with base(cfg().data) as cx:
            for cid, x, lien in neufs:
                cx.execute(f"UPDATE chanson SET lien_{x}=? WHERE id=? AND lien_{x} IS NULL", (lien, cid))
        logging.getLogger("douze_points").info("Liens d'écoute trouvés dans le catalogue : %s", len(neufs))
    return len(neufs)


def _liens_en_fond(soiree_id: int) -> None:
    def soigner():
        try:
            _soigner_liens(soiree_id)
            _relire_paroles(soiree_id)                              # 1.74
        except (HTTPException, sqlite3.Error, KeyError) as e:       # soirée supprimée entre-temps, appli qui s'arrête
            logging.getLogger("douze_points").info("Liens d'écoute non complétés (%s)", type(e).__name__)
    _en_fond(soigner)


@app.get("/api/editions/{annee}")
def edition_lire(annee: int, concours: str = "Eurovision"):
    """1.75 : pour préremplir une nouvelle soirée : la ville (en français), le pays hôte et la date de chaque émission. Vide si inconnu.
    1.81 : le Junior, l'Eurovision Asia et l'Intervision, d'après app/editions.json (aucun dépôt ne les donne)."""
    vide = {"ville": "", "pays_hote": "", "dates": {}}
    if catalogue.famille(concours) != "europe":
        sorte = {"junior": "junior", "asia": "asie", "intervision": "intervision"}.get(logos.famille(cle_pays(concours)), "")
        if not (e := EDITIONS.get(sorte, {}).get(str(annee))):
            return vide
        return {"ville": e[0], "pays_hote": e[1], "dates": {"finale": e[2]}}
    c = _catalogue()
    c.rafraichir()
    e = c.edition(annee)
    if not e:
        return {**vide, "pays_hote": HOTES.get(annee, "")}
    dites = {cle_ville(e["ville"]), cle_ville(e["ville"].removesuffix(" City"))}          # « Luxembourg City »
    formes = next((f for f in VILLES.get(e["pays_hote"], []) if dites & set(map(cle_ville, f))), None)
    return {**e, "ville": formes[0] if formes else e["ville"]}


@app.get("/api/soirees/{soiree_id}/catalogue")
def catalogue_lire(soiree_id: int):
    """Ce que GitHub sait de cette émission. `etat` : `liste` (tout est là, dans l'ordre), `sans_ordre` (des chansons, pas l'ordre de
    passage), `absent`, `hors` (un concours que ces dépôts ne couvrent pas)."""
    with lecture(cfg().data) as cx:
        s, deja = dict(_soiree(cx, soiree_id)), _chansons(cx, soiree_id)
    if not catalogue.famille(s["concours"]):
        return {"etat": "hors", "nombre": 0, "sans_lien": 0}
    c = _catalogue()
    c.rafraichir()
    liste = c.liste(s["concours"], s["annee"], s["emission"])
    toutes = liste or c.pays(s["concours"], s["annee"])
    return {"etat": "liste" if liste else "sans_ordre" if toutes else "absent", "nombre": len(toutes),
            "youtube": sum("youtube" in x["liens"] for x in toutes), "spotify": sum("spotify" in x["liens"] for x in toutes),
            "votes": sum(x["rang"] is not None for x in liste),
            # 1.75 : l'Asie : la liste est complète, mais personne ne publie l'ordre de passage : elle arrive par pays
            "sans_passage": bool(liste) and catalogue.famille(s["concours"]) == "asie", "lu_le": c.lu_le(), "panne": bool(c.echecs),
            "sans_lien": sum(not x["lien_youtube"] for x in deja)}


@app.post("/api/soirees/{soiree_id}/catalogue")
def catalogue_importer(soiree_id: int):
    """La liste de l'émission remplace celle du brouillon, comme un collage."""
    with lecture(cfg().data) as cx:
        s = dict(_soiree(cx, soiree_id))
    c = _catalogue()
    c.rafraichir()
    liste = c.liste(s["concours"], s["annee"], s["emission"])
    if not liste:
        raise HTTPException(409, "L'ordre de passage de cette émission n'est pas encore connu.")
    return _remplacer_chansons(soiree_id, liste)


@app.post("/api/soirees/{soiree_id}/catalogue/liens")
def catalogue_liens(soiree_id: int):
    """Remplit les liens qui manquent. Rien d'autre ne change, même soirée ouverte."""
    return {"trouves": _soigner_liens(soiree_id)}


@app.get("/api/soirees/{soiree_id}/officiel/catalogue")
def catalogue_votes(soiree_id: int):
    """Les vrais votes trouvés sur GitHub, à relire avant d'enregistrer : rien n'est écrit ici."""
    with lecture(cfg().data) as cx:
        s, chansons = dict(_soiree(cx, soiree_id)), _chansons(cx, soiree_id)
    if not catalogue.famille(s["concours"]):
        return {"votes": {}, "source": "", "total": len(chansons)}
    c = _catalogue()
    c.rafraichir()
    votes, source = c.votes(s["concours"], s["annee"], s["emission"], chansons, code_de)
    return {"votes": votes, "source": source, "total": len(chansons)}


# ================================================================ 1.18 : modifier une soirée

MODIFIABLE = ("brouillon", "ouverte")        # chansons et informations jusqu'au dévoilement ; ensuite, le titre seul


@app.put("/api/soirees/{soiree_id}")
def soiree_modifier(soiree_id: int, corps: dict = Body(...)):
    """1.18 : les informations de la soirée (concours, ville, année, émission, titre ; 1.35 : date et heure). Jusqu'au dévoilement, tout ;
    ensuite le titre seul. Titre vide : refait d'après le concours, la ville, l'année et l'émission."""
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        autres = {"concours", "annee", "emission", "ville", "pays_hote", "date", "heure"} & set(corps)
        if autres and s["etat"] not in MODIFIABLE:
            raise HTTPException(409, "Le dévoilement a commencé : seul le titre se modifie encore.")
        concours, annee, emission, ville = s["concours"], s["annee"], s["emission"], s["ville"] or ""
        if "concours" in corps:
            connu = cx.execute("SELECT nom FROM concours WHERE nom=? AND actif=1", (str(corps["concours"]),)).fetchone()
            if not connu:
                raise HTTPException(422, "Ce concours n'est pas dans la liste : ajoute-le dans les Réglages.")
            concours = connu["nom"]
        if "annee" in corps:
            try:
                annee = int(corps["annee"])
            except (TypeError, ValueError):
                raise HTTPException(422, "Il faut une année.")
            if not 1956 <= annee <= 2100:
                raise HTTPException(422, "Année hors limites.")
        if "emission" in corps:
            emission = str(corps["emission"])
            if emission not in EMISSIONS:
                raise HTTPException(422, "Émission inconnue.")
        if "ville" in corps:
            ville = " ".join(str(corps["ville"] or "").split())[:60]
        pays = lire_pays_hote(corps["pays_hote"]) if "pays_hote" in corps else s["pays_hote"]
        date_soiree = _date_soiree(corps["date"]) if "date" in corps else s["date"]
        heure = _heure_soiree(corps["heure"]) if "heure" in corps else s["heure"]
        nom = s["nom"]
        if "nom" in corps:
            nom = " ".join(str(corps["nom"] or "").split())[:80] or titre_evenement(concours, annee, emission, ville)[:80]
        cx.execute("UPDATE soiree SET concours=?, annee=?, emission=?, ville=?, pays_hote=?, nom=?, date=?, heure=? WHERE id=?",
                   (concours, annee, emission, ville or None, pays, nom, date_soiree, heure, soiree_id))
        neuves = {"nom": nom, "date": date_soiree, "heure": heure}
        changes = [k for k in SOIREE_ANNULABLE if neuves[k] != s[k]]
        reste = (concours, annee, emission, ville, pays) != (s["concours"], s["annee"], s["emission"], s["ville"] or "", s["pays_hote"])
        if reste or not changes:
            journal(cx, "soiree_modifiee", str(soiree_id),
                    {"champs": sorted(set(corps) & {"concours", "annee", "emission", "ville", "pays_hote"})})
    if changes:                                         # après la transaction : la ligne ne précède jamais le geste
        _noter("soiree", f"Soirée « {nom} » modifiée : {', '.join(SOIREE_ANNULABLE[k] for k in changes)}.",
               avant={"soiree": soiree_id, **{k: s[k] for k in changes}},
               apres={"soiree": soiree_id, **{k: neuves[k] for k in changes}}, annulable=True,
               maintenir=any(not s[k] and neuves[k] for k in changes))
    return {"ok": True, "nom": nom}


def _soiree_modifiable(cx, soiree_id: int):
    s = _soiree(cx, soiree_id)
    if s["etat"] not in MODIFIABLE:
        raise HTTPException(409, "Le dévoilement a commencé : les chansons ne changent plus.")
    return s


def _renumeroter(cx, soiree_id: int, ids: list[int]) -> None:
    for i, cid in enumerate(ids):
        cx.execute("UPDATE chanson SET ordre=? WHERE id=?", (i + 1, cid))


@app.post("/api/soirees/{soiree_id}/chansons/ajouter")
def chanson_ajouter(soiree_id: int, corps: dict = Body(...)):
    """1.18 : une chanson oubliée, à sa place dans l'ordre de passage (`apres` : id de la précédente ; 0 : en premier ;
    absent : à la fin). Soirée ouverte : les invités qui avaient envoyé sont rouverts, avec un bandeau sur leur
    téléphone, pour la noter et renvoyer."""
    pays = " ".join(str(corps.get("pays") or "").split())[:60]
    if not pays:
        raise HTTPException(422, "Il faut le pays.")
    lue = lire_collage(f"{pays};{str(corps.get('artiste') or '').strip()};{str(corps.get('titre') or '').strip()}")
    c = lue[0] if lue else {"pays": pays}
    with base(cfg().data) as cx:
        s = _soiree_modifiable(cx, soiree_id)
        ids = [r["id"] for r in cx.execute("SELECT id FROM chanson WHERE soiree_id=? ORDER BY ordre", (soiree_id,))]
        if len(ids) >= 60:
            raise HTTPException(422, "Soixante chansons au plus.")
        apres = corps.get("apres")
        if apres is None:
            place = len(ids)
        elif int(apres) == 0:
            place = 0
        elif int(apres) in ids:
            place = ids.index(int(apres)) + 1
        else:
            raise HTTPException(404, "Chanson inconnue.")
        code = str(c.get("code_pays") or "").upper()[:2] or None
        if not code:
            alias = {r["cle"]: r["code"] for r in cx.execute("SELECT cle, code FROM alias_pays")}
            code = alias.get(cle_pays(pays))
        nouvelle = cx.execute("INSERT INTO chanson(soiree_id, ordre, pays, code_pays, artiste, titre) VALUES(?,?,?,?,?,?)",
                              (soiree_id, len(ids) + 1, str(c.get("pays") or pays)[:60], code,
                               str(c.get("artiste") or "").strip()[:120], str(c.get("titre") or "").strip()[:120])).lastrowid
        ids.insert(place, nouvelle)
        _renumeroter(cx, soiree_id, ids)
        rouverts = 0
        if s["etat"] == "ouverte":
            rouverts = cx.execute("UPDATE participation SET etat='en_cours', envoye_le=NULL, chanson_ajoutee=1 "
                                  "WHERE soiree_id=? AND etat='envoye'", (soiree_id,)).rowcount
            cx.execute("UPDATE soiree SET tous_envoye_le=NULL WHERE id=?", (soiree_id,))
        journal(cx, "chanson_ajoutee", str(soiree_id), {"chanson": nouvelle, "rouverts": rouverts})
        rendu = {"id": nouvelle, "rouverts": rouverts, "chansons": _chansons(cx, soiree_id)}
    _liens_en_fond(soiree_id)           # 1.73 : son lien d'écoute, si le catalogue le connaît
    return rendu


@app.get("/api/chansons/{chanson_id}/notes")
def chanson_notes(chanson_id: int):
    """1.18 : combien de notes la retirer effacerait (pour la confirmation). Jamais les valeurs."""
    with lecture(cfg().data) as cx:
        if not cx.execute("SELECT 1 FROM chanson WHERE id=?", (chanson_id,)).fetchone():
            raise HTTPException(404, "Chanson inconnue.")
        return {"notes": cx.execute("SELECT COUNT(*) FROM note WHERE chanson_id=?", (chanson_id,)).fetchone()[0]}


@app.delete("/api/chansons/{chanson_id}")
def chanson_retirer(chanson_id: int):
    """1.18 : retire une chanson (avant ou pendant la soirée) : ses notes et sa place dans les classements partent
    avec elle ; l'ordre de passage est renuméroté."""
    with base(cfg().data) as cx:
        c = cx.execute("SELECT * FROM chanson WHERE id=?", (chanson_id,)).fetchone()
        if not c:
            raise HTTPException(404, "Chanson inconnue.")
        _soiree_modifiable(cx, c["soiree_id"])
        notes = cx.execute("SELECT COUNT(*) FROM note WHERE chanson_id=?", (chanson_id,)).fetchone()[0]
        cx.execute("DELETE FROM chanson WHERE id=?", (chanson_id,))
        cx.execute("UPDATE soiree SET chanson_en_cours=NULL WHERE id=? AND chanson_en_cours=?", (c["soiree_id"], chanson_id))
        # un invité qui avait envoyé et n'a plus aucune note repasse « en cours »
        cx.execute("UPDATE participation SET etat='en_cours', envoye_le=NULL WHERE soiree_id=? AND etat='envoye' AND "
                   "NOT EXISTS (SELECT 1 FROM note n WHERE n.participation_id=participation.id)", (c["soiree_id"],))
        _renumeroter(cx, c["soiree_id"], [r["id"] for r in cx.execute(
            "SELECT id FROM chanson WHERE soiree_id=? ORDER BY ordre", (c["soiree_id"],))])
        journal(cx, "chanson_retiree", str(c["soiree_id"]), {"chanson": chanson_id, "notes_effacees": notes})
        return {"notes_effacees": notes, "chansons": _chansons(cx, c["soiree_id"])}


@app.put("/api/soirees/{soiree_id}/ordre")
def soiree_ordre(soiree_id: int, corps: dict = Body(...)):
    """1.18 : l'ordre de passage. Toutes les chansons, chacune une fois (une liste périmée est refusée)."""
    try:
        voulu = [int(x) for x in corps.get("chansons") or []]
    except (TypeError, ValueError):
        raise HTTPException(422, "Liste de chansons illisible.")
    with base(cfg().data) as cx:
        _soiree_modifiable(cx, soiree_id)
        actuelles = [r["id"] for r in cx.execute("SELECT id FROM chanson WHERE soiree_id=? ORDER BY ordre", (soiree_id,))]
        if sorted(voulu) != sorted(actuelles) or len(set(voulu)) != len(voulu):
            raise HTTPException(409, "La liste des chansons a changé : recharge et recommence.")
        _renumeroter(cx, soiree_id, voulu)
        journal(cx, "ordre_modifie", str(soiree_id))
        return {"chansons": _chansons(cx, soiree_id)}


@app.put("/api/chansons/{chanson_id}")
def chanson_corriger(chanson_id: int, corps: dict = Body(...)):
    """Corriger un libellé, à tout moment. L'ordre ne change plus une fois la soirée ouverte."""
    if "pays" in corps and not " ".join(str(corps["pays"] or "").split()):
        raise HTTPException(422, "Il faut le pays.")
    with base(cfg().data) as cx:
        if not cx.execute("SELECT 1 FROM chanson WHERE id=?", (chanson_id,)).fetchone():
            raise HTTPException(404, "Chanson inconnue.")
        for champ, taille in (("pays", 60), ("artiste", 120), ("titre", 120), ("code_pays", 2)):
            if champ in corps:
                cx.execute(f"UPDATE chanson SET {champ}=? WHERE id=?", (str(corps[champ] or "").strip()[:taille], chanson_id))
    return {"ok": True}


@app.put("/api/chansons/{chanson_id}/pays")
def chanson_pays(chanson_id: int, corps: dict = Body(...)):
    """Le drapeau d'une chanson dont le pays n'est pas reconnu, choisi par l'hôte. Avec `retenir`, le nom du pays
    (`nom`) est relié à ce code pour les prochaines listes collées. Possible à tout moment, même soirée ouverte."""
    code = str(corps.get("code") or "").strip().upper()
    if not re.fullmatch(r"[A-Z]{2}", code):
        raise HTTPException(422, "Il faut le code du pays, deux lettres (FR, KR…).")
    with base(cfg().data) as cx:
        if not cx.execute("SELECT 1 FROM chanson WHERE id=?", (chanson_id,)).fetchone():
            raise HTTPException(404, "Chanson inconnue.")
        cx.execute("UPDATE chanson SET code_pays=? WHERE id=?", (code, chanson_id))
        nom = cle_pays(str(corps.get("nom") or ""))
        if corps.get("retenir") and nom:
            cx.execute("INSERT INTO alias_pays(cle, code) VALUES(?,?) ON CONFLICT(cle) DO UPDATE SET code=excluded.code", (nom, code))
    return {"ok": True}


@app.get("/api/alias-pays")
def alias_pays():
    with base(cfg().data) as cx:
        return [dict(r) for r in cx.execute("SELECT cle, code FROM alias_pays ORDER BY cle")]


@app.delete("/api/alias-pays/{cle}")
def alias_pays_retirer(cle: str):
    with base(cfg().data) as cx:
        cx.execute("DELETE FROM alias_pays WHERE cle=?", (cle,))
    return {"ok": True}


@app.put("/api/soirees/{soiree_id}/attendus")
def attendus(soiree_id: int, corps: dict = Body(...)):
    """Les invités attendus. Retirer quelqu'un qui a déjà noté est refusé : on l'écarte au dévoilement."""
    voulus = {int(i) for i in corps.get("invites") or []}
    with base(cfg().data) as cx:
        if _soiree(cx, soiree_id)["etat"] not in ("brouillon", "ouverte"):
            raise HTTPException(409, "Le dévoilement a commencé.")
        actuels = {r["invite_id"]: r["id"] for r in
                   cx.execute("SELECT id, invite_id FROM participation WHERE soiree_id=?", (soiree_id,))}
        for invite_id in voulus - set(actuels):
            cx.execute("INSERT INTO participation(soiree_id, invite_id) VALUES(?,?)", (soiree_id, invite_id))
        for invite_id in set(actuels) - voulus:
            if cx.execute("SELECT 1 FROM note WHERE participation_id=?", (actuels[invite_id],)).fetchone():
                raise HTTPException(409, "Cet invité a déjà noté : il ne peut plus être retiré.")
            cx.execute("DELETE FROM participation WHERE id=?", (actuels[invite_id],))
        return {"participants": _participants(cx, soiree_id)}


@app.post("/api/soirees/{soiree_id}/attendus/{invite_id}")
def attendu_ajouter(soiree_id: int, invite_id: int):
    """1.17 : ajoute UN invité attendu (avant la soirée ou pendant, jusqu'au dévoilement) sans jamais en retirer.
    Le formulaire d'ajout passe par ici : la liste complète (`PUT …/attendus`) reste pour les pastilles d'avant la
    soirée. (Défaut évité : pendant la soirée, la liste des invités n'était pas chargée à l'écran et un ajout aurait
    retiré tous ceux qui n'avaient pas encore noté.)"""
    with base(cfg().data) as cx:
        if _soiree(cx, soiree_id)["etat"] not in ("brouillon", "ouverte"):
            raise HTTPException(409, "Le dévoilement a commencé.")
        if not cx.execute("SELECT 1 FROM invite WHERE id=?", (invite_id,)).fetchone():
            raise HTTPException(404, "Invité inconnu.")
        cx.execute("INSERT OR IGNORE INTO participation(soiree_id, invite_id) VALUES(?,?)", (soiree_id, invite_id))
        return {"participants": _participants(cx, soiree_id)}


@app.post("/api/soirees/{soiree_id}/papier")
def papier(soiree_id: int, corps: dict = Body(...)):
    """1.17 : l'invité note sur une grille papier (ou plus). Avant ou pendant la soirée seulement. Marqué papier : son
    prénom n'est plus proposé aux téléphones et le téléphone qui le tenait perd la main (notes et classement gardés,
    comme « Saisir sa grille ») ; il compte comme arrivé sur l'écran du QR code. L'hôte recopie sa grille (« Saisir sa
    grille »)."""
    marque = bool(corps.get("papier"))
    with base(cfg().data) as cx:
        if _soiree(cx, soiree_id)["etat"] not in ("brouillon", "ouverte"):
            raise HTTPException(409, "Le dévoilement a commencé.")
        p = cx.execute("SELECT * FROM participation WHERE id=? AND soiree_id=?",
                       (int(corps.get("participation_id", 0)), soiree_id)).fetchone()
        if not p or p["etat"] == "ecarte":
            raise HTTPException(404, "Invité inconnu pour cette soirée.")
        if marque:
            cx.execute("UPDATE participation SET papier=1, jeton_telephone=NULL WHERE id=?", (p["id"],))
        else:
            cx.execute("UPDATE participation SET papier=0 WHERE id=?", (p["id"],))
        journal(cx, "papier", str(soiree_id), {"participation": p["id"], "papier": marque,
                                                "telephone_remplace": bool(marque and p["jeton_telephone"])})
        return {"participants": _participants(cx, soiree_id)}


@app.post("/api/soirees/{soiree_id}/ouvrir")
def soiree_ouvrir(soiree_id: int):
    return _ouvrir(soiree_id)


def _ouvrir(soiree_id: int, lumieres_salon: bool = True) -> dict:
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        if s["etat"] != "brouillon":
            raise HTTPException(409, "La soirée est déjà ouverte.")
        if not _chansons(cx, soiree_id) or not _participants(cx, soiree_id):
            raise HTTPException(409, "Il faut au moins une chanson et un invité attendu.")
        cx.execute("UPDATE soiree SET etat='ouverte', ouverte_le=? WHERE id=?", (maintenant(), soiree_id))
        journal(cx, "soiree_ouverte", str(soiree_id))
    _signaler_soiree(soiree_id, lumieres_salon)               # 1.20 : Home Assistant met la garde HDMI 4 en pause jusqu'à 6 h
    return {"ok": True}


@app.post("/api/soirees/{soiree_id}/chanson-en-cours")
def chanson_en_cours(soiree_id: int, corps: dict = Body(...)):
    """Facultatif : l'hôte peut tenir la chanson en cours, ou ne jamais s'en servir."""
    with base(cfg().data) as cx:
        chanson = corps.get("chanson_id")
        if chanson is not None and not cx.execute("SELECT 1 FROM chanson WHERE id=? AND soiree_id=?",
                                                  (chanson, soiree_id)).fetchone():
            raise HTTPException(404, "Chanson inconnue.")
        cx.execute("UPDATE soiree SET chanson_en_cours=? WHERE id=?", (chanson, soiree_id))
    return {"ok": True}


@app.post("/api/soirees/{soiree_id}/liberer")
def liberer(soiree_id: int, corps: dict = Body(...)):
    """Téléphone changé, navigation privée, mauvais prénom touché : le prénom redevient libre.
    Les notes et le classement restent, et reviennent au téléphone qui reprend le prénom."""
    with base(cfg().data) as cx:
        cx.execute("UPDATE participation SET jeton_telephone=NULL WHERE id=? AND soiree_id=?",
                   (int(corps.get("participation_id", 0)), soiree_id))
        journal(cx, "prenom_libere", str(soiree_id), {"participation": corps.get("participation_id")})
    return {"ok": True}


@app.post("/api/soirees/{soiree_id}/saisie")
def saisie_papier(soiree_id: int, corps: dict = Body(...)):
    """1.3 : grille papier. L'hôte recopie la grille d'un invité : il reçoit un lien vers l'écran de notation au nom
    de cet invité (un jeton de téléphone neuf, dans la partie « # » du lien : jamais envoyé au serveur par le
    navigateur, jamais écrit dans le journal). Le téléphone qui tenait ce prénom le perd ; notes et classement
    déjà faits restent. Cette adresse ne rend aucune note : la régie ne voit rien avant le dévoilement."""
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        if s["etat"] != "ouverte":
            raise HTTPException(409, "La saisie d'une grille papier se fait pendant la soirée ouverte.")
        p = cx.execute("SELECT * FROM participation WHERE id=? AND soiree_id=?",
                       (int(corps.get("participation_id", 0)), soiree_id)).fetchone()
        if not p or p["etat"] == "ecarte":
            raise HTTPException(404, "Invité inconnu pour cette soirée.")
        jeton = secrets.token_urlsafe(24)
        cx.execute("UPDATE participation SET jeton_telephone=?, arrive_le=COALESCE(arrive_le, ?), "
                   "etat=CASE WHEN etat='attendu' THEN 'en_cours' ELSE etat END WHERE id=?",
                   (jeton, maintenant(), p["id"]))
        journal(cx, "saisie_papier", str(soiree_id), {"participation": p["id"], "telephone_remplace": bool(p["jeton_telephone"])})
    return {"lien": f"/invite/{s['jeton_invite']}#saisie={jeton}"}


# ================================================================ régie : dévoilement

def _retenus(cx, soiree_id: int, forcer: bool) -> tuple[list, list]:
    """Qui compte, qui est écarté. Sans forcer, tout le monde doit avoir envoyé."""
    retenus, ecartes = [], []
    for p in cx.execute("SELECT * FROM participation WHERE soiree_id=?", (soiree_id,)).fetchall():
        a_note = bool(cx.execute("SELECT 1 FROM note WHERE participation_id=?", (p["id"],)).fetchone())
        if p["etat"] == "envoye" and a_note:
            retenus.append(p)
        elif not forcer:
            raise HTTPException(409, "Tout le monde n'a pas envoyé son classement.")
        else:
            (retenus if a_note else ecartes).append(p)
    return retenus, ecartes


@app.get("/api/soirees/{soiree_id}/forcer")
def forcer_apercu(soiree_id: int):
    """Ce que « forcer » ferait, avant de confirmer : qui serait pris avec combien de chansons, qui serait écarté."""
    with base(cfg().data) as cx:
        _soiree(cx, soiree_id)
        retards = [g for g in _participants(cx, soiree_id) if g["etat"] != "envoye"]
        return {"pris": [{"prenom": g["prenom"], "notees": g["notees"]} for g in retards if g["notees"]],
                "ecartes": [g["prenom"] for g in retards if not g["notees"]],
                "papier": [g["prenom"] for g in retards if g["papier"]]}      # 1.17 : grilles papier pas recopiées


def _geler(cx, s, retenus: list, ecartes: list, jures: set, forcer: bool, mode: str, depart: float) -> None:
    """Calcule et écrit les points une fois pour toutes, et passe la soirée au dévoilement. 1.70 : aussi sur une copie en mémoire, pour
    préparer la vidéo (`_video_apercu`) : le même calcul, sans rien changer à la soirée."""
    soiree_id = s["id"]
    chansons = _chansons(cx, soiree_id)
    hors = exclues(s, chansons)           # 1.12 : notre pays, figé ici pour toujours
    cx.execute("UPDATE chanson SET hors_points=0 WHERE soiree_id=?", (soiree_id,))
    cx.executemany("UPDATE chanson SET hors_points=1 WHERE id=?", [(c,) for c in hors])
    cx.execute("UPDATE soiree SET habillage_fige=? WHERE id=?", (habillages.fige(s), soiree_id))       # 1.51
    cx.execute("DELETE FROM points WHERE soiree_id=?", (soiree_id,))
    for p in retenus:
        ordre = _ordre(cx, p, chansons)
        cx.executemany("INSERT INTO points(soiree_id, participation_id, chanson_id, rang, points) VALUES(?,?,?,?,?)",
                       [(soiree_id, p["id"], c, ordre.index(c) + 1, pts)
                        for c, pts in points_du_classement(ordre, hors).items()])
        _ecrire_ordre(cx, p["id"], ordre)           # le classement retenu est figé lui aussi
        cx.execute("UPDATE participation SET jury=? WHERE id=?", (1 if p["invite_id"] in jures else 0, p["id"]))
    for p in ecartes:
        cx.execute("UPDATE participation SET etat='ecarte' WHERE id=?", (p["id"],))
    passage = sorted(p["id"] for p in retenus)
    random.Random(f"{soiree_id}-{passage}").shuffle(passage)          # 1.70 : le même tirage pour la vidéo et pour le dévoilement
    # 1.3.1 : un double appui ne relance pas le tirage pendant l'animation
    if not cx.execute("UPDATE soiree SET etat='devoilement', forcee=?, mode_devoilement=?, ordre_devoilement=?, "
                      "pas_devoilement=0, pas_le=?, pause_auto=0, vu_le=? WHERE id=? AND etat='ouverte'",
                      (1 if forcer else 0, mode, json.dumps(passage), depart, horloge(), soiree_id)).rowcount:
        raise HTTPException(409, "Le dévoilement est déjà lancé.")


def _mode_auto(cx, retenus: list) -> tuple[str, set]:
    """1.0 : jury puis public dès qu'il y a un jury et un public, sinon tout le monde ensemble. Rend le mode et les jurés."""
    jures = {r["id"] for r in cx.execute("SELECT id FROM invite WHERE jury=1")}
    return ("jury" if 0 < sum(1 for p in retenus if p["invite_id"] in jures) < len(retenus) else "court"), jures


@app.post("/api/soirees/{soiree_id}/devoiler")
def devoiler(soiree_id: int, corps: dict = Body(default={})):
    """Gèle les points : calculés une fois, enregistrés, plus jamais recalculés. Sauvegarde la base avant."""
    forcer, mode = bool(corps.get("forcer")), str(corps.get("mode") or "auto")
    if mode not in ("auto", "court", "complet", "jury"):
        raise HTTPException(422, "Mode inconnu.")
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        if s["etat"] != "ouverte":
            raise HTTPException(409, "Le dévoilement n'est possible que pendant une soirée ouverte.")
        retenus, ecartes = _retenus(cx, soiree_id, forcer)
        if not retenus:
            raise HTTPException(409, "Personne n'a noté : rien à dévoiler.")
        auto, jures = _mode_auto(cx, retenus)
        nb_jury = sum(1 for p in retenus if p["invite_id"] in jures)
        mode = auto if mode == "auto" else mode
        if mode == "jury" and not 0 < nb_jury < len(retenus):
            raise HTTPException(409, "Pour « jury puis public », il faut au moins un membre du jury et un du public "
                                     "parmi ceux qui ont noté (Réglages › Invités).")
    sauvegarder(cfg().data, f"soiree-{soiree_id}-avant-devoilement.db")
    with base(cfg().data) as cx:
        _geler(cx, s, retenus, ecartes, jures, forcer, mode, horloge() + _attente_lumieres())
        journal(cx, "devoilement_lance", str(soiree_id),
                {"force": forcer, "retenus": len(retenus), "ecartes": len(ecartes)})
    _noter_video_jouee(soiree_id)
    _preparer_lumieres(soiree_id)             # 1.43 : les lampes se mettent en place avant le départ
    return {"ok": True}


def _temps_revelation(emission: str = "") -> dict:
    """1.41 : les temps du dernier vote, en ms : le compte à rebours, l'entrée des pays en lice, puis la remontée jusqu'à la
    victoire, toujours aussi longue quels que soient les votes (la musique tombe juste)."""
    rep, compte = reperes_devoilement(emission), int(COMPTE_REBOURS * 1000)
    return {"compte_ms": compte, "entree_ms": rep["remontee"] - rep["revelation"] - compte,
            "remontee_ms": rep["victoire"] - rep["remontee"]}


def _devoilement(cx, s) -> dict:
    """Tout ce qu'il faut pour jouer le dévoilement, à partir des points gelés.
    1.12 : `chansons` porte `hors_points` ; notre pays n'est pas dans `classement` (ni donc au podium) et passe dans
    `notre_pays` (moyenne du groupe, place aux notes)."""
    chansons = _chansons(cx, s["id"])
    hors = exclues(s, chansons)
    chansons = _avec_marque(chansons, hors)
    passage = {c["id"]: c["ordre"] for c in chansons}
    points: dict[int, dict[int, int]] = defaultdict(dict)
    for r in cx.execute("SELECT participation_id, chanson_id, points FROM points WHERE soiree_id=?", (s["id"],)):
        points[r["participation_id"]][r["chanson_id"]] = r["points"]
    # 1.71.1 : aussi celui qui n'a noté que notre pays : il ne donne aucun point, et le dévoilement tombait en panne
    notes = {p: _notes(cx, p) for p in json.loads(s["ordre_devoilement"] or "[]")}
    invites = []
    for pid in json.loads(s["ordre_devoilement"] or "[]"):
        p = cx.execute("SELECT p.etat, p.jury, i.prenom FROM participation p JOIN invite i ON i.id=p.invite_id WHERE p.id=?",
                       (pid,)).fetchone()
        commentaires = {r["chanson_id"]: r["commentaire"] for r in
                        cx.execute("SELECT chanson_id, commentaire FROM note WHERE participation_id=?", (pid,))}
        donnes = sorted(points[pid].items(), key=lambda cp: cp[1])      # du plus petit au douze
        invites.append({"id": pid, "prenom": p["prenom"], "jury": bool(p["jury"]), "notees": len(notes[pid]),
                        "envoye": p["etat"] == "envoye",
                        "points": [{"chanson": c, "points": pts, "note": notes[pid][c] / ECHELLE,
                                    "commentaire": commentaires.get(c, "")} for c, pts in donnes]})
    d = {"mode": s["mode_devoilement"], "pas": s["pas_devoilement"], "forcee": bool(s["forcee"]), "images": _images(s),
         "habillage": _habillage(s, cx), "douze": douze_de(s),                # 1.51, 1.62
         "chansons": chansons, "invites": invites, "etat": s["etat"],
         "classement": classement_groupe([c["id"] for c in chansons if c["id"] not in hors], points, notes, passage),
         "notre_pays": _notre_pays_bilan(chansons, hors, notes)}
    d["marche"] = _marche(d)
    d["pas"], d["auto"] = _pas_auto(s, d["marche"], horloge())
    d["emission"] = s["emission"]                        # 1.75 : la télé choisit la musique de l'émission
    d["revelation"] = _temps_revelation(s["emission"])
    rep = reperes_devoilement(s["emission"])
    d["musique_fin"] = _fin_musique(s["emission"])       # 1.84.2
    d["podium_ms"] = rep["fin"] - rep["podium"]          # « Et notre pays ? » arrive après ce temps
    # 1.43 : de quoi animer le fond de l'écran sur la musique (lib/fond.js)
    d["bords"] = {"debuts": _debuts(d["marche"], rep), "reperes": rep,
                  "drapeaux": {c["id"]: lumieres.drapeau(code_de(c)) for c in chansons}}
    return d


# ================================================================ 1.15 : les lumières du salon
# Dossier 1.15.0 (Ultron et conseil du 04/12/2026) : à chaque changement du pas effectif, l'état complet de la scène
# part au webhook de Home Assistant (app/lumieres.py). Les relectures (télé, régie, téléphones) appellent
# `_signaler_lumieres` avec le dévoilement déjà lu : la comparaison est en mémoire, l'envoi dans un autre fil ; jamais
# d'appel réseau dans une route, jamais pendant une connexion à la base.
LUMIERES = lumieres.Lumieres()            # remplacé dans les tests (faux Home Assistant)


def _avec_pilote(sc: dict | None) -> dict | None:
    """1.69.2 (demande du propriétaire du 30/12/2026) : dans tous les habillages, Home Assistant met le vrai drapeau sur toutes les lampes, sans
    la synchro Hue (1.59.1 : seulement avec un décor en scène). Un ancien fichier de Home Assistant ignore ce champ."""
    return {**sc, "pilote": "ha"} if sc else sc


def _signaler_lumieres(s, d: dict) -> None:
    if not _reglage_auto("lumieres_salon"):
        return
    url = str(_reglage_auto("ha_webhook") or "")
    if not url:
        return
    try:
        LUMIERES.signaler(s["id"], _avec_pilote(lumieres.scene(d, code_de, int(COMPTE_REBOURS * 1000), horloge())), url)
    except Exception:                       # les lumières ne doivent jamais casser le dévoilement
        logging.getLogger("douze_points").exception("Lumières du salon : scène non calculée")


# 1.43 (demande du propriétaire du 23/12/2026) : au lancement, Home Assistant garde l'état du salon, règle l'espace Hue et la
# synchro, puis le dit ici ; le dévoilement part alors. Pas de réponse : il part au bout d'ATTENTE_LUMIERES. À la fin (les
# jumeaux, ou l'essai fermé), le salon revient à son état d'avant. L'essai d'une soirée finie (1.42) a la clé -<id>.
ATTENTE_LUMIERES = 8.0          # s
DEPART_APRES = 1.3              # s entre la réponse et le départ : tous les écrans ont le temps de le lire (relecture : 1 s)


def _url_lumieres() -> str:
    return str(_reglage_auto("ha_webhook") or "") if _reglage_auto("lumieres_salon") else ""


def _attente_lumieres() -> float:
    return ATTENTE_LUMIERES if _url_lumieres() else 0.0


def _preparer_lumieres(cle: int) -> None:
    url = _url_lumieres()
    if not url:
        LUMIERES.oublier(cle)
        return
    jeton, attendus = secrets.token_urlsafe(24), ETAT.setdefault("lumieres_attendues", {})
    for j in [j for j, c in attendus.items() if c == cle]:
        del attendus[j]
    attendus[jeton] = cle
    try:
        base_url = adresse()
    except Exception:                       # noqa: BLE001 — Anneau injoignable : pas de retour, le délai suffit
        base_url = ""
    LUMIERES.preparer(cle, f"{base_url.rstrip('/')}/ha/lumieres-pretes/{jeton}" if base_url else "", url, "ha")


def _finir_lumieres(cle: int) -> None:
    url = str(_reglage_auto("ha_webhook") or "")
    if url:
        LUMIERES.finir(cle, url)


@app.post("/ha/lumieres-pretes/{jeton}")
def lumieres_pretes(jeton: str):
    """Home Assistant : les lampes sont en place. Adresse à usage unique, donnée dans le message de préparation ; elle ne
    peut qu'avancer un départ déjà demandé."""
    cle = ETAT.setdefault("lumieres_attendues", {}).pop(jeton, None)
    if cle is None:
        raise HTTPException(404, "Rien n'attend ces lumières.")
    depart = horloge() + DEPART_APRES
    if cle < 0:
        essai = ETAT.get("essais_devoilement", {}).get(-cle)
        if essai and essai["pas_devoilement"] == 0 and not essai["pause_auto"] and essai["pas_le"] > depart:
            essai["pas_le"] = depart
    else:
        with base(cfg().data) as cx:
            cx.execute("UPDATE soiree SET pas_le=? WHERE id=? AND etat='devoilement' AND pas_devoilement=0 AND pause_auto=0 "
                       "AND pas_le>?", (depart, cle, depart))
    return {"ok": True}


def _signaler_lumieres_soiree(soiree_id: int) -> None:
    """Après une écriture (dévoiler, pas) : relit le dévoilement et signale la scène."""
    if not _reglage_auto("lumieres_salon") or not _reglage_auto("ha_webhook"):
        return
    with lecture(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        if s["etat"] != "devoilement":
            return
        d = _devoilement(cx, s)
    _signaler_lumieres(s, d)


# ================================================================ 1.8 : les points du public sans cliquer
# Choix du propriétaire (20/11/2026, puis 23/12/2026) : tout passe seul, au rythme de la musique du dévoilement (repères
# REPERES_DEVOILEMENT, ou ceux calés dans Réglages › Calage). Le pas est tenu par le serveur
# (conseil 1.8.0) : il se calcule d'après l'heure du dernier changement (`pas_le`) ; les écrans envoient des actions,
# jamais un numéro. L'horloge s'arrête quand aucune régie ne regarde plus (`vu_le`, relevé par /regard) : après un
# trou (iPhone verrouillé, télé éteinte, reprise du lendemain), le défilement se retrouve en pause, jamais en avance.
COMPTE_REBOURS = 6.0      # 1.11 : le compte à rebours 5 → 0 avant la remontée du dernier pays (visuel 8b)
GARDE_REGIE = 4.0         # sans régie depuis ce temps, l'horloge s'arrête
# 1.62 : … et le dévoilement ne se met en pause qu'après ce temps. Un écran figé quelques secondes (scène 3D qui se
# charge) n'est pas parti : à son retour, le défilement rattrape la musique, qui a continué de jouer.
ABSENCE_REGIE = 12.0
NOTRE_PAYS_S = 10.0       # 1.12 : le temps de « Et notre pays ? » après le podium (en automatique)


def _bornes_auto(m: dict) -> tuple[int, int]:
    """Le premier et le dernier pas du public."""
    debut = 1 if m["jures"] else 0
    return debut + 1, debut + len(m["public"])


def _reglage_auto(cle: str):
    return ETAT["reglages"].get(cle) if "reglages" in ETAT else REGLAGES_DEFAUTS[cle]


def _debuts(m: dict, reperes: dict | None = None) -> list[float]:
    """1.41 : le début de chaque pas sur la musique du dévoilement, en secondes (dernière valeur : la fin). Pas 0 : « Stop
    voting » ; le jury ; chaque pays du public (le temps du public, partagé) ; le dernier vote (compte à rebours, pays en
    lice, remontée, victoire) ; le podium. Sans jury, le public commence au repère du jury."""
    rep = {k: v / 1000 for k, v in (reperes or reperes_devoilement()).items()}
    debuts, n = [0.0], len(m["public"])
    if m["jures"]:
        debuts.append(rep["jury"])
    depart = rep["public"] if m["jures"] else rep["jury"]
    avant_dernier = n - 1
    debuts += [depart + (rep["revelation"] - depart) * k / avant_dernier for k in range(avant_dernier)] if n > 1 else []
    if n:
        debuts.append(rep["revelation"])
    return debuts + [rep["podium"], rep["fin"]]


def _duree_pas(pas: int, m: dict, rep: dict | None = None) -> float:
    """Le temps d'un pas (1.41 : d'après les repères de la musique, jamais au toucher)."""
    rep = rep or reperes_devoilement()
    debuts = _debuts(m, rep)
    # un seul pays en public : le départ (ou le jury) garde son temps, la musique saute ensuite à la révélation
    d = debuts[pas + 1] - debuts[pas]
    if len(m["public"]) == 1 and pas == _bornes_auto(m)[1] - 1:
        d = ((rep["public"] - rep["jury"]) if m["jures"] else rep["jury"]) / 1000
    return d + (NOTRE_PAYS_S if pas == m["fin"] and m.get("notre_pays") else 0.0)      # 1.12 : « Et notre pays ? »


def _pas_auto(s, m: dict, t: float) -> tuple[int, dict]:
    """Le pas effectif et l'état du défilement : {actif, pause, prochain_dans (ms ou None), duree (ms), terminer}.
    1.9 : toutes les étapes s'enchaînent seules (1.41 : plus de mode manuel) ; après le podium, `terminer` dit que le
    dévoilement est à finir (fait par /regard ou par la télé). 1.41 : `musique_ms`, où doit en être la musique du
    dévoilement ; None en pause (la musique se tait ; à la reprise, le pas recommence et la musique avec lui)."""
    rep = reperes_devoilement(s["emission"])
    pas = max(0, min(int(s["pas_devoilement"] or 0), m["fin"]))
    # 1.11 : `ecoule_ms`, le temps déjà passé dans le pas effectif (d'après `pas_le`, l'heure du serveur) : la télé et
    # les téléphones y calent le compte à rebours du dernier pas (rechargés pendant le compte : au bon chiffre).
    auto = {"actif": False, "pause": bool(s["pause_auto"]), "prochain_dans": None, "duree": None, "terminer": False,
            "ecoule_ms": None, "musique_ms": None, "preparation_ms": 0}
    if s["etat"] != "devoilement" or s["pas_le"] is None:
        return pas, auto
    # 1.43 : un départ dans le futur : les lampes du salon se mettent en place, rien ne joue encore
    preparation = max(0.0, s["pas_le"] - t) if pas == 0 and not s["pause_auto"] else 0.0
    ref = t if s["vu_le"] is None else min(t, s["vu_le"] + GARDE_REGIE)
    ecoule = max(0.0, ref - s["pas_le"])
    if not s["pause_auto"]:
        while True:
            d = _duree_pas(pas, m, rep)
            if ecoule < d - 1e-6:
                auto["prochain_dans"] = int(round((d - ecoule) * 1000))
                break
            if pas >= m["fin"]:                   # le podium a eu son temps : place aux jumeaux
                auto["terminer"] = True
                break
            ecoule = max(0.0, ecoule - d)
            pas += 1
        auto["musique_ms"] = int(round((_debuts(m, rep)[pas] + ecoule) * 1000))
        if preparation:
            auto.update(preparation_ms=int(round(preparation * 1000)), musique_ms=None,
                        prochain_dans=auto["prochain_dans"] + int(round(preparation * 1000)))
    auto["ecoule_ms"] = int(round(max(0.0, ecoule) * 1000))
    auto["actif"] = True
    auto["duree"] = int(round(_duree_pas(pas, m, rep) * 1000))
    return pas, auto


def _marche(d: dict) -> dict:
    """Les pas du dévoilement, les mêmes sur la télé et sur chaque téléphone (1.0).
    Pas 0 : le départ (sur un téléphone, les points de l'invité). Pas 1, s'il y a un jury : tous les points du jury
    d'un coup. Puis un pas par chanson pour les points du public, comme au concours : de la chanson la plus mal
    placée par le jury à la mieux placée (1.6.1, demande du propriétaire du 19/11/2026 ; avant : par points du public
    croissants, ce qui révélait l'ordre du public). Égalité au jury : la dernière passée d'abord.
    Sans jury, ou si tout le monde est du jury, tous les invités forment le public : on part alors de la chanson qui
    reçoit le moins de points à celle qui en reçoit le plus. Dernier pas (`fin`) : le podium."""
    jures = [i["id"] for i in d["invites"] if i["jury"]]
    if len(jures) == len(d["invites"]):
        jures = []
    en_lice = [c for c in d["chansons"] if not c.get("hors_points")]      # 1.12 : notre pays n'est jamais appelé
    jury = {c["id"]: 0 for c in en_lice}
    total = {c["id"]: 0 for c in en_lice}
    for i in d["invites"]:
        for p in i["points"]:
            if p["chanson"] in total:
                (jury if i["id"] in jures else total)[p["chanson"]] += p["points"]
    passage = {c["id"]: c["ordre"] for c in en_lice}
    base_ordre = jury if jures else total
    public = sorted(base_ordre, key=lambda c: (base_ordre[c], -passage[c]))
    return {"jures": jures, "public": public, "fin": (1 if jures else 0) + len(public) + 1,
            "notre_pays": any(c.get("hors_points") for c in d["chansons"])}


@app.get("/api/soirees/{soiree_id}/devoilement")
def devoilement(soiree_id: int):
    with lecture(cfg().data) as cx:          # 1.8 : relu chaque seconde, sans prendre le tour d'écriture
        s = _soiree(cx, soiree_id)
        if s["etat"] not in ("devoilement", "devoilee", "archivee"):
            raise HTTPException(409, "Le dévoilement n'a pas commencé.")
        d = _devoilement(cx, s)
        d["film"] = _video_jouable(cx, s, d) if s["etat"] == "devoilement" else None          # 1.70
    _signaler_lumieres(s, d)                  # 1.15 : hors de la connexion à la base
    return d


ACTIONS_PAS = ("suivant", "revenir", "pause", "reprendre", "aller")


def _action_pas(s, m: dict, action: str, corps: dict, t: float) -> tuple[dict | None, int, bool]:
    """Ce que fait une action au pas effectif : (réponse toute faite si elle est ignorée, sinon None ; le pas ; la pause).
    N'écrit rien : la soirée en cours l'enregistre en base, l'essai (1.42) en mémoire."""
    effectif, deja = _pas_auto(s, m, t)
    pause = bool(s["pause_auto"])
    premier, dernier = _bornes_auto(m)
    if (action == "suivant" and corps.get("depuis") is None and m["public"] and effectif == dernier
            and deja["ecoule_ms"] is not None and deja["ecoule_ms"] < COMPTE_REBOURS * 1000):
        # 1.11 (conseil) : pendant le compte à rebours, « suivant » au toucher est ignoré
        return {"ok": True, "pas": effectif, "auto": deja, "ignore": "compte_a_rebours"}, effectif, pause
    if action == "pause" and m["public"] and effectif == dernier:
        # 1.41 : la révélation ne se coupe pas en deux (l'animation et la musique vont jusqu'à la victoire)
        return {"ok": True, "pas": effectif, "auto": deja, "ignore": "revelation"}, effectif, pause
    if action == "suivant":
        depuis = corps.get("depuis")
        if depuis is not None and int(depuis) != effectif:     # 1.9 : la télé a fini sa révélation trop tard
            return {"ok": True, "pas": effectif, "auto": deja}, effectif, pause
        nouveau = effectif + 1
    elif action == "revenir":
        nouveau, pause = effectif - 1, True
    elif action in ("pause", "reprendre"):
        nouveau, pause = effectif, action == "pause"
    else:
        nouveau = int(corps.get("pas", 0))
    nouveau = max(0, min(m["fin"], nouveau))
    if action in ("suivant", "aller", "revenir") and not premier <= effectif < dernier:
        pause = False                     # on entre dans le public depuis le jury ou le départ : il défile
    if action == "revenir" and not premier <= nouveau < dernier:
        pause = False                     # revenir au jury ou au départ ne laisse pas de pause en réserve
    return None, nouveau, pause


@app.post("/api/soirees/{soiree_id}/pas")
def pas(soiree_id: int, corps: dict = Body(...)):
    """Fait avancer le dévoilement. 1.8 : une action appliquée par le serveur au pas effectif (conseil 1.8.0) :
    `suivant`, `revenir` (met le défilement en pause), `pause`, `reprendre`, `aller` (avec `pas`, pour « Tout
    afficher »). L'ancien corps `{"pas": n}` vaut `aller`. Rend le pas et l'état du défilement."""
    action = str(corps.get("action") or "aller")
    if action not in ACTIONS_PAS:
        raise HTTPException(422, "Action inconnue.")
    t = horloge()
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        if s["etat"] != "devoilement":       # soirée déjà dévoilée (on rejoue une archive) : rien à garder
            return {"ok": True, "pas": None}
        m = _devoilement(cx, s)["marche"]
        reponse, nouveau, pause = _action_pas(s, m, action, corps, t)
        if reponse:
            return reponse
        cx.execute("UPDATE soiree SET pas_devoilement=?, pas_le=?, pause_auto=?, vu_le=? WHERE id=?",
                   (nouveau, t, 1 if pause else 0, t, soiree_id))
        s = _soiree(cx, soiree_id)
        p, auto = _pas_auto(s, m, t)
    _signaler_lumieres_soiree(soiree_id)      # 1.15 : après l'écriture, hors de la transaction
    return {"ok": True, "pas": p, "auto": auto}


@app.post("/api/soirees/{soiree_id}/regard")
def regard(soiree_id: int):
    """1.8 : une régie regarde le dévoilement (toutes les 2 s). Après un trou de plus d'ABSENCE_REGIE secondes, le
    défilement est figé au pas qu'il avait atteint et mis en pause : rien n'a défilé sans personne devant l'écran."""
    t = horloge()
    fini = False
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        if s["etat"] != "devoilement":
            return {"ok": True}
        if s["vu_le"] is not None and t - s["vu_le"] > ABSENCE_REGIE and not s["pause_auto"]:
            m = _devoilement(cx, s)["marche"]
            p, auto = _pas_auto(s, m, t)       # calculé jusqu'au départ de la dernière régie
            if auto["actif"]:
                cx.execute("UPDATE soiree SET pas_devoilement=?, pas_le=?, pause_auto=1 WHERE id=?", (p, t, soiree_id))
                journal(cx, "defilement_en_pause", str(soiree_id), {"pas": p})
        cx.execute("UPDATE soiree SET vu_le=? WHERE id=?", (t, soiree_id))
        s = _soiree(cx, soiree_id)
        if not s["pause_auto"]:
            m = _devoilement(cx, s)["marche"]
            _, auto = _pas_auto(s, m, t)
            if auto["terminer"]:                  # 1.9 : le podium a eu son temps : le dévoilement se termine seul
                cx.execute("UPDATE soiree SET etat='devoilee', devoilee_le=? WHERE id=? AND etat='devoilement'",
                           (maintenant(), soiree_id))
                journal(cx, "devoilement_termine_seul", str(soiree_id))
                fini = True
    if fini:
        _finir_lumieres(soiree_id)            # 1.43 : place aux jumeaux, le salon revient comme avant
    return {"ok": True}


@app.post("/api/soirees/{soiree_id}/terminer")
def terminer(soiree_id: int):
    """Fin du dévoilement : la synthèse s'ouvre aux invités. 1.9 : la soirée ne part plus à carnet ici, mais à la
    clôture (« À traiter », choix du propriétaire du 20/11/2026). Idempotent : déjà terminée, rien ne change."""
    with base(cfg().data) as cx:
        etat = _soiree(cx, soiree_id)["etat"]
        if etat in ("devoilee", "archivee"):
            return {"ok": True}
        if etat != "devoilement":
            raise HTTPException(409, "Aucun dévoilement en cours.")
        cx.execute("UPDATE soiree SET etat='devoilee', devoilee_le=? WHERE id=?", (maintenant(), soiree_id))
    _finir_lumieres(soiree_id)                # 1.43
    return {"ok": True}


# ================================================================ 1.42 : essayer le dévoilement (Réglages)
# Demande du propriétaire (23/12/2026) : rejouer une soirée déjà finie comme en direct, avec la musique et ses temps, pour
# vérifier le calage. L'état du défilement vit en mémoire : la soirée n'est jamais modifiée, ni les téléphones ni les
# lumières ni la télé ne bougent. Les mêmes règles que le vrai (`_pas_auto`, `_action_pas`).
FINIES = ("devoilee", "archivee")


def _soiree_essai(cx, soiree_id: int) -> dict:
    s = _soiree(cx, soiree_id)
    essai = ETAT.get("essais_devoilement", {}).get(soiree_id)
    if not essai or s["etat"] not in FINIES:
        raise HTTPException(409, "Cet essai n'est plus en cours : relance-le depuis Réglages.")
    return {**dict(s), **essai}


def _habillage_essai(cx, choisi) -> dict:
    """1.69.1 : un essai se joue dans l'habillage choisi dans les Réglages ; None : celui de la soirée."""
    if choisi is None:
        return {}
    d = habillages.trouver(cx, str(choisi)) if choisi else None
    if choisi and d is None:
        raise HTTPException(422, "Habillage inconnu.")
    return {"habillage": str(choisi) or None, "habillage_fige": json.dumps(d, ensure_ascii=False) if d else None}


def _noter_essai(soiree_id: int, **valeurs) -> None:
    ETAT["essais_devoilement"][soiree_id].update(valeurs)


@app.post("/api/devoilement/essai/{soiree_id}")
def essai_commencer(soiree_id: int, corps: dict = Body(default={})):
    """Repart du début (« Stop voting »). 1.43 : `lumieres` : avec les lumières du salon, comme en vrai."""
    avec = corps.get("lumieres") is True
    if avec and not _url_lumieres():
        raise HTTPException(409, "Les lumières du salon ne sont pas réglées : Connexion › Home Assistant.")
    with lecture(cfg().data) as cx:
        if _soiree(cx, soiree_id)["etat"] not in FINIES:
            raise HTTPException(409, "L'essai se fait sur une soirée déjà dévoilée.")
        porte = _habillage_essai(cx, corps.get("habillage"))
    t = horloge()
    ETAT.setdefault("essais_devoilement", {})[soiree_id] = {
        "etat": "devoilement", "pas_devoilement": 0, "pas_le": t + (_attente_lumieres() if avec else 0.0), "pause_auto": 0,
        "vu_le": t, "lumieres": avec, **porte}
    if avec:
        _preparer_lumieres(-soiree_id)
    else:
        _finir_lumieres(-soiree_id)           # un essai précédent les avait peut-être allumées
    return {"ok": True}


@app.get("/api/devoilement/essai/{soiree_id}/devoilement")
def essai_lire(soiree_id: int):
    with lecture(cfg().data) as cx:
        s = _soiree_essai(cx, soiree_id)
        d = _devoilement(cx, s)
    if s["lumieres"]:
        _signaler_lumieres({"id": -soiree_id}, d)
    return d


@app.post("/api/devoilement/essai/{soiree_id}/pas")
def essai_pas(soiree_id: int, corps: dict = Body(...)):
    action = str(corps.get("action") or "aller")
    if action not in ACTIONS_PAS:
        raise HTTPException(422, "Action inconnue.")
    t = horloge()
    with lecture(cfg().data) as cx:
        s = _soiree_essai(cx, soiree_id)
        if s["etat"] != "devoilement":
            return {"ok": True, "pas": None}
        m = _devoilement(cx, s)["marche"]
    reponse, nouveau, pause = _action_pas(s, m, action, corps, t)
    if reponse:
        return reponse
    suite = {"pas_devoilement": nouveau, "pas_le": t, "pause_auto": 1 if pause else 0, "vu_le": t}
    _noter_essai(soiree_id, **suite)
    p, auto = _pas_auto({**s, **suite}, m, t)
    if s["lumieres"]:                         # 1.43 : tout de suite, sans attendre la prochaine lecture
        with lecture(cfg().data) as cx:
            d = _devoilement(cx, _soiree_essai(cx, soiree_id))
        _signaler_lumieres({"id": -soiree_id}, d)
    return {"ok": True, "pas": p, "auto": auto}


@app.post("/api/devoilement/essai/{soiree_id}/regard")
def essai_regard(soiree_id: int):
    """Comme /regard : sans écran depuis ABSENCE_REGIE, l'essai s'est mis en pause au pas atteint."""
    t = horloge()
    with lecture(cfg().data) as cx:
        s = _soiree_essai(cx, soiree_id)
        if s["etat"] != "devoilement":
            return {"ok": True}
        m = _devoilement(cx, s)["marche"]
    if t - s["vu_le"] > ABSENCE_REGIE and not s["pause_auto"]:
        p, _ = _pas_auto(s, m, t)
        _noter_essai(soiree_id, pas_devoilement=p, pas_le=t, pause_auto=1)
    elif not s["pause_auto"] and _pas_auto({**s, "vu_le": t}, m, t)[1]["terminer"]:
        _noter_essai(soiree_id, etat="devoilee")          # le podium a eu son temps : place aux jumeaux, comme en direct
        _finir_lumieres(-soiree_id)
    _noter_essai(soiree_id, vu_le=t)
    return {"ok": True}


@app.post("/api/devoilement/essai/{soiree_id}/terminer")
def essai_terminer(soiree_id: int):
    with lecture(cfg().data) as cx:
        _soiree_essai(cx, soiree_id)
    _noter_essai(soiree_id, etat="devoilee")
    _finir_lumieres(-soiree_id)
    return {"ok": True}


# ================================================================ 1.5 : la soirée envoyée à carnet 3.1
#
# Décision du propriétaire du 19/11/2026 (dossier « coffre Contacts » v2) : après le dévoilement, la soirée part à l'adresse
# commune des événements de carnet (`PUT /evenements/douze-points/soiree-<id>`) : nom, date, lien de la soirée, et pour
# chaque invité son identifiant maison (sinon son prénom), sa note moyenne, son classement (rang, au classement du
# groupe, de sa chanson n° 1) et son podium. carnet range la soirée dans la fiche et le coffre Contacts. Un envoi raté
# est gardé et réessayé toutes les 10 minutes ; « Envoyer à carnet » (Réglages) reprend toutes les soirées dévoilées.

ENVOYER_CARNET = carnet.envoyer        # remplacé dans les tests


def _corps_soiree(cx, s) -> dict:
    f = _fiche(cx, s)
    ids_carnet = {r["id"]: (r["personne_id"], r["carnet_id"]) for r in cx.execute(
        "SELECT p.id, i.personne_id, i.carnet_id FROM participation p JOIN invite i ON i.id = p.invite_id WHERE p.soiree_id=?",
        (s["id"],))}
    par_carnet = {}
    if carnet.regle(cfg()) and any(c and not pid for pid, c in ids_carnet.values()):
        try:
            par_carnet = {p["carnet_id"]: p.get("personne_id") or "" for p in carnet.personnes(cfg())}
        except Exception:  # noqa: BLE001 — carnet arrêté : le prénom part seul, carnet le cherchera
            par_carnet = {}
    rang_groupe = {c["id"]: c["rang"] for c in f["chansons"]}
    pays = {c["id"]: c["pays"] for c in f["chansons"]}
    personnes = []
    j = _jumeaux(cx, s)                      # 1.6 : le jumeau de vote de chacun (prénom et tranche, jamais de note)
    prenoms = {x["id"]: x["prenom"] for d in j["duos"] for x in d["invites"]}
    album = {"nom": _nom_album(s), "lien": _lien_album(s["immich_album"])} if s["immich_album"] else None
    for i in f["invites"]:
        mes = sorted(((c["invites"][str(i["id"])]["rang"], c["id"]) for c in f["chansons"]
                      if str(i["id"]) in c["invites"] and c["invites"][str(i["id"])]["rang"]), key=lambda x: x[0])
        pid, cid = ids_carnet.get(i["id"], (None, None))
        # remarques laissées par l'invité, les plus sévères d'abord (points donnés de 12 à 0, puis note) : la Gazette
        # s'en sert pour ses brèves (« l'émissaire de … demande l'expulsion de … »)
        remarques = sorted(({"pays": c["pays"], "points": c["invites"][str(i["id"])]["points"],
                             "note": c["invites"][str(i["id"])]["note"],
                             "commentaire": " ".join(c["invites"][str(i["id"])]["commentaire"].split())[:160]}
                            for c in f["chansons"] if str(i["id"]) in c["invites"]
                            and c["invites"][str(i["id"])]["commentaire"].strip()),
                           key=lambda r: (r["points"], r["note"]))[:5]
        x = {"nom": i["prenom"], "role": "jury" if i["jury"] else "public",
             "donnees": {"moyenne": i["moyenne"],
                         # 1.12 : la première chanson de son classement qui a un rang au groupe (notre pays n'en a pas)
                         "classement": next((rang_groupe[c] for _, c in mes if rang_groupe.get(c) is not None), None),
                         "top3": [pays[c] for _, c in mes[:3]], "remarques": remarques}}
        jumeau = j["par_invite"].get(i["id"])
        if jumeau:
            duo = next(d for d in j["duos"] if {x["id"] for x in d["invites"]} == {i["id"], jumeau})
            x["donnees"]["jumeau"] = {"nom": prenoms.get(jumeau, ""), "accord": duo["tranche"]}
        if album:
            x["donnees"]["album"] = album
        if pid or par_carnet.get(cid or ""):
            x["personne_id"] = pid or par_carnet[cid]
        personnes.append(x)
    date_ = s["date"] or (s["devoilee_le"] or maintenant())[:10]
    lien = adresse()
    return {"type": "douze_points", "date": date_[:10], "titre": s["nom"],
            "resume": " · ".join(str(x) for x in (s["concours"], s["annee"], s["emission"]) if x),
            "lien": f"{lien}/#/soiree/{s['id']}" if lien.startswith(("http://", "https://")) else "",
            "personnes": personnes}


def envoyer_soiree(soiree_id: int) -> str:
    """Envoie une soirée dévoilée à carnet ; gardée pour un nouvel essai si carnet ne répond pas."""
    if not carnet.regle(cfg()):
        return "carnet pas réglé : rien n'est envoyé"
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        if s["test"] or s["etat"] not in ("devoilee", "archivee") or not s["cloturee_le"]:     # 1.9 : à la clôture seulement
            return ""
        corps = _corps_soiree(cx, s)
    erreur = ""
    try:
        statut, rep = ENVOYER_CARNET(cfg().carnet_url, cfg().carnet_jeton, "PUT", f"/evenements/douze-points/soiree-{soiree_id}", corps)
        if statut in (401, 404, 405) or statut >= 500:
            erreur = "carnet trop ancien (3.1 nécessaire)" if statut in (404, 405) else f"carnet a répondu {statut}"
    except Exception as e:  # noqa: BLE001 — carnet arrêté, réseau
        erreur = f"carnet injoignable ({type(e).__name__})"
    with base(cfg().data) as cx:
        if erreur:
            cx.execute("INSERT INTO envoi_carnet(soiree_id, essais, erreur, le) VALUES(?,1,?,?) ON CONFLICT(soiree_id) "
                       "DO UPDATE SET essais = essais + 1, erreur = excluded.erreur, le = excluded.le",
                       (soiree_id, erreur, maintenant()))
            journal(cx, "carnet_en_attente", str(soiree_id))
            return f"{erreur} : envoi gardé, nouvel essai dans 10 minutes"
        cx.execute("DELETE FROM envoi_carnet WHERE soiree_id=?", (soiree_id,))
        journal(cx, "carnet_envoye", str(soiree_id), {"statut": statut})
    if statut >= 400:
        return f"refusé par carnet ({rep.get('detail', statut)})"
    a_rattacher = rep.get("a_rattacher") or []
    return "envoyé à carnet" + (f" ({len(a_rattacher)} invité(s) à rattacher dans carnet)" if a_rattacher else "")


def renvoyer_a_carnet() -> int:
    """Nouvel essai des soirées en attente ; rend le nombre envoyé."""
    with base(cfg().data) as cx:
        ids = [r["soiree_id"] for r in cx.execute("SELECT soiree_id FROM envoi_carnet ORDER BY soiree_id")]
    return sum(1 for i in ids if envoyer_soiree(i).startswith(("envoyé", "refusé")))


async def _boucle_carnet() -> None:
    while True:
        await asyncio.sleep(600)
        try:
            await asyncio.to_thread(renvoyer_a_carnet)
        except Exception as e:  # noqa: BLE001 — la boucle ne s'arrête jamais
            logging.getLogger("douze-points").warning("Envoi vers carnet : %s", e)


@app.get("/api/carnet/envois")
def carnet_envois():
    """1.33 : les soirées clôturées que carnet n'a pas encore reçues (sous la fiche carnet de Connexion)."""
    with lecture(cfg().data) as cx:
        return {"en_attente": [{"soiree": _soiree_nommee(cx, r["soiree_id"]).strip("« »"), "erreur": r["erreur"], "essais": r["essais"]}
                               for r in cx.execute("SELECT soiree_id, erreur, essais FROM envoi_carnet ORDER BY soiree_id")]}


@app.post("/api/carnet/envoyer")
def carnet_envoyer_tout():
    """Réglages › « Envoyer à carnet » : toutes les soirées clôturées (reprise de l'historique)."""
    with base(cfg().data) as cx:
        ids = [r["id"] for r in cx.execute("SELECT id FROM soiree WHERE etat IN ('devoilee','archivee') "
                                           "AND cloturee_le IS NOT NULL AND test=0 ORDER BY id")]
    resultats = [envoyer_soiree(i) for i in ids]
    with base(cfg().data) as cx:
        attente = cx.execute("SELECT COUNT(*) FROM envoi_carnet").fetchone()[0]
    return {"soirees": len(ids), "envoyees": sum(1 for r in resultats if r.startswith("envoyé")), "en_attente": attente}


@app.post("/api/soirees/{soiree_id}/archiver")
def archiver(soiree_id: int):
    """Archiver : le lien des invités ne répond plus (1.9 : ce n'est pas la clôture, qui envoie à carnet)."""
    with base(cfg().data) as cx:
        if _soiree(cx, soiree_id)["etat"] != "devoilee":
            raise HTTPException(409, "Seule une soirée dévoilée s'archive.")
        cx.execute("UPDATE soiree SET etat='archivee' WHERE id=?", (soiree_id,))
        _effacer_vignettes(cx, soiree_id)
    return {"ok": True}


@app.delete("/api/soirees/{soiree_id}")
def soiree_supprimer(soiree_id: int, corps: dict = Body(default={})):
    """Supprime une soirée et tout ce qui lui appartient (chansons, notes, classements, points, images).
    Les invités restent dans la liste. La base est sauvegardée juste avant : une suppression par erreur se rattrape."""
    if corps.get("confirmation") is not True:
        raise HTTPException(409, "La suppression demande une confirmation.")
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
    if not s["test"]:                            # 1.49 : d'une soirée test, il ne reste rien
        sauvegarder(cfg().data, f"soiree-{soiree_id}-avant-suppression.db")
    with base(cfg().data) as cx:
        cx.execute("DELETE FROM soiree WHERE id=?", (soiree_id,))
        journal(cx, "soiree_supprimee", str(soiree_id), {"etat": s["etat"], "nom": s["nom"]})
    for sorte in IMAGES:
        if s[sorte]:
            (cfg().data / "images" / s[sorte]).unlink(missing_ok=True)
    # 1.6 : les photos encore en attente sont effacées ; celles déjà dans Immich y restent
    shutil.rmtree(cfg().data / "photos" / str(soiree_id), ignore_errors=True)
    _effacer_video(soiree_id)                    # 1.70
    _effacer_films(soiree_id)                    # 1.22 : le film de l'ouverture ; 1.58 : ceux des autres habillages aussi
    return {"ok": True}


# ================================================================ 1.49 : la soirée test
# Demande du propriétaire du 25/12/2026 : essayer l'appli en conditions réelles (télé, PC, lumières, téléphones), ce que le
# bac à sable ne permet pas. Une soirée comme une autre, copiée d'une vraie, qui ne laisse rien ailleurs : ni carnet, ni
# Immich, ni Gazette, ni tuile de l'Anneau. Effacée sept jours après son dernier usage.
TEST_JOURS = 7
REMARQUES_TEST = ("Remarque inventée pour l'essai.", "Très bien, vraiment très bien.", "J'ai préféré la chorégraphie.", "Le refrain reste en tête.",
                  "Beaucoup de fumée.", "Quel costume !")


def _fin_du_test(s) -> str:
    """Le jour où une soirée test s'efface toute seule."""
    dernier = max(x[:10] for x in (s["cree_le"], s["ouverte_le"], s["devoilee_le"]) if x)
    return (date.fromisoformat(dernier) + timedelta(days=TEST_JOURS)).isoformat()


@app.post("/api/soirees/{soiree_id}/test")
def test_creer(soiree_id: int, corps: dict | None = Body(default=None)):
    """Une soirée test copiée de celle-ci : pays, images, invités, vidéo de l'ouverture si elle est à jour ; aucun vote.
    1.52 : `habillage` (facultatif) : une autre allure que celle de la soirée copiée."""
    return {"id": _creer_test(soiree_id, None if not corps or corps.get("habillage") is None else str(corps["habillage"]))}


def _creer_test(soiree_id: int, habillage: str | None = None) -> int:
    images = cfg().data / "images"
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        if s["test"]:
            raise HTTPException(409, "Copie une vraie soirée, pas une soirée test.")
        copies = {}
        for sorte in IMAGES:
            source = images / s[sorte] if s[sorte] else None
            if source and source.is_file():
                copies[sorte] = source
        neuf = cx.execute(
            "INSERT INTO soiree(concours, annee, emission, nom, ville, pays_hote, jeton_invite, cree_le, logo_plaque, appli_emission, habillage, habillage_fige, douze_choix, test) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,1)", (s["concours"], s["annee"], s["emission"], s["nom"], s["ville"], s["pays_hote"],
                                            secrets.token_urlsafe(18), maintenant(), s["logo_plaque"], s["appli_emission"], s["habillage"],
                                            s["habillage_fige"] if (s["habillage"] or "").startswith("perso-") else None, s["douze_choix"])).lastrowid
        cx.execute("INSERT INTO chanson(soiree_id, ordre, pays, code_pays, artiste, titre, statut, lien_youtube, lien_spotify, lien_apple) "
                   "SELECT ?, ordre, pays, code_pays, artiste, titre, statut, lien_youtube, lien_spotify, lien_apple FROM chanson WHERE soiree_id=? ORDER BY ordre", (neuf, soiree_id))
        cx.execute("INSERT INTO participation(soiree_id, invite_id) SELECT ?, p.invite_id FROM participation p JOIN invite i "
                   "ON i.id=p.invite_id WHERE p.soiree_id=? AND i.actif=1 ORDER BY p.id", (neuf, soiree_id))
        for sorte, source in copies.items():
            nom = f"soiree-{neuf}-{sorte}-{secrets.token_hex(4)}{source.suffix}"
            shutil.copyfile(source, images / nom)
            cx.execute(f"UPDATE soiree SET {sorte}=? WHERE id=?", (nom, neuf))
        journal(cx, "soiree_test_creee", str(neuf), {"copie": soiree_id})
        if habillage is not None:
            _habiller(cx, neuf, habillage)
    _copier_film(soiree_id, neuf)
    return neuf


PAYS_INVENTES = ("Suède", "Italie", "Ukraine", "Grèce", "Suisse", "Finlande", "Norvège", "Estonie", "Portugal", "Bosnie-Herzégovine", "Islande", "Malte", "Autriche",
                 "Royaume-Uni", "Allemagne", "France", "Pays-Bas", "Lituanie", "Croatie", "Tchéquie")


def _test_invente(habillage: str) -> int:
    """1.52 : sans vraie soirée à copier, une soirée test inventée : vingt pays, et les invités de l'appli (huit au plus)."""
    with base(cfg().data) as cx:
        neuf = cx.execute("INSERT INTO soiree(concours, annee, emission, nom, ville, jeton_invite, cree_le, test) VALUES(?,?,?,?,?,?,?,1)",
                          ("Eurovision", date.today().year, "finale", "Soirée d'essai", "", secrets.token_urlsafe(18), maintenant())).lastrowid
        for i, pays in enumerate(PAYS_INVENTES, 1):
            cx.execute("INSERT INTO chanson(soiree_id, ordre, pays, artiste, titre) VALUES(?,?,?,?,?)", (neuf, i, pays, f"Artiste {i}", f"Chanson {i}"))
        cx.execute("INSERT INTO participation(soiree_id, invite_id) SELECT ?, id FROM invite WHERE actif=1 ORDER BY id LIMIT 8", (neuf,))
        journal(cx, "soiree_test_creee", str(neuf), {"copie": 0})
        _habiller(cx, neuf, habillage)
    return neuf


def _copier_film(source: int, cible: int) -> None:
    """La vidéo de l'ouverture montre les mêmes pays et les mêmes invités : à jour chez l'une, elle l'est chez l'autre."""
    try:
        a, b = _donnees_ouverture(source), _donnees_ouverture(cible)
        if not a["film"].get("a_jour") or [i["prenom"] for i in a["invites"]] != [i["prenom"] for i in b["invites"]]:
            return
        (f, m), (f2, m2) = _fichiers_film(source), _fichiers_film(cible)
        try:
            os.link(f, f2)                       # la même vidéo, sans prendre deux fois la place
        except OSError:
            shutil.copyfile(f, f2)
        meta = {**json.loads(m.read_text(encoding="utf-8")), "empreinte": b["empreinte"], "base": b["empreinte_base"], "socle": b["empreinte_socle"]}
        m2.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    except (OSError, ValueError, HTTPException) as e:       # sans vidéo, l'ouverture se joue en direct
        logging.getLogger("douze-points").info("Soirée test sans vidéo (%s)", type(e).__name__)


@app.post("/api/soirees/{soiree_id}/test/{geste}")
def test_simuler(soiree_id: int, geste: str):
    """`arriver` : les invités pas encore là arrivent ; `voter` : ceux qui n'ont pas de téléphone notent tout et envoient.
    Un invité entré sur son téléphone n'est jamais touché. Refusé pour une vraie soirée."""
    if geste not in ("arriver", "voter"):
        raise HTTPException(404, "Geste inconnu.")
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        if not s["test"]:
            raise HTTPException(409, "Seulement pour une soirée test.")
        _ouverte(s)
        absents = cx.execute("SELECT id FROM participation WHERE soiree_id=? AND jeton_telephone IS NULL AND papier=0 "
                             "AND etat IN ('attendu','en_cours')", (soiree_id,)).fetchall()
        if geste == "arriver":
            absents = [p for p in absents if cx.execute("SELECT 1 FROM participation WHERE id=? AND carte_le IS NULL", (p["id"],)).fetchone()]
        chansons, hasard = _chansons(cx, soiree_id), random.Random()
        gout = {c["id"]: hasard.uniform(7, 16) for c in chansons}               # des chansons plaisent plus que d'autres
        for p in absents:
            cx.execute("UPDATE participation SET arrive_le=COALESCE(arrive_le, ?), carte_le=COALESCE(carte_le, ?), "
                       "etat='en_cours' WHERE id=?", (maintenant(), maintenant(), p["id"]))
            if geste == "voter":
                for c in chansons:
                    valeur = round(min(20, max(0, hasard.gauss(gout[c["id"]], 3)))) * ECHELLE
                    mot = hasard.choice(REMARQUES_TEST) if hasard.random() < 0.2 else ""
                    cx.execute("INSERT OR IGNORE INTO note(participation_id, chanson_id, valeur, commentaire, modifie_le) VALUES(?,?,?,?,?)",
                               (p["id"], c["id"], valeur, mot, maintenant()))
                cx.execute("UPDATE participation SET etat='envoye', envoye_le=? WHERE id=?", (maintenant(), p["id"]))
        if geste == "voter" and not s["tous_envoye_le"] and not cx.execute(
                "SELECT 1 FROM participation WHERE soiree_id=? AND etat<>'envoye'", (soiree_id,)).fetchone():
            cx.execute("UPDATE soiree SET tous_envoye_le=? WHERE id=?", (maintenant(), soiree_id))
    return {"ok": True, "invites": len(absents)}


def effacer_tests(a: date | None = None) -> int:
    """Les soirées test arrivées au bout de leurs sept jours (jamais celle que montre la télé)."""
    a = a or date.today()
    with lecture(cfg().data) as cx:
        finies = [s["id"] for s in cx.execute("SELECT * FROM soiree WHERE test=1") if _fin_du_test(s) <= a.isoformat()]
    n = 0
    for sid in finies:
        if not _ecran_present(sid):
            soiree_supprimer(sid, {"confirmation": True})
            n += 1
    return n


async def _boucle_tests() -> None:
    while True:
        try:
            await asyncio.to_thread(effacer_tests)
        except Exception as e:  # noqa: BLE001 — un ménage raté se refait au tour suivant
            logging.getLogger("douze-points").warning("Soirées test : %s", type(e).__name__)
        await asyncio.sleep(3600)


# ================================================================ régie : fiche de la soirée et vrais votes

def _rangs(points: dict[int, int | None]) -> dict[int, int | None]:
    """Rang de chaque chanson d'après ses points (les ex æquo partagent le rang) ; sans points : pas de rang."""
    connus = sorted((v for v in points.values() if v is not None), reverse=True)
    return {c: (connus.index(v) + 1 if v is not None else None) for c, v in points.items()}


def _fiche(cx, s) -> dict:
    """Tout ce qui s'est dit pendant la soirée, à partir des points figés : notes, commentaires, classement du
    groupe, du jury, du public, et la comparaison avec les vrais votes quand ils ont été saisis."""
    d = _devoilement(cx, s)
    chansons, passage = d["chansons"], {c["id"]: c["ordre"] for c in d["chansons"]}
    ids = [c["id"] for c in chansons]
    # 1.12 : notre pays garde ses notes, ses commentaires et sa place dans chaque classement, mais il n'a ni points,
    # ni rang dans nos classements, ni place dans les comparaisons avec le vrai résultat (écarts, palmarès)
    hors = {c["id"] for c in chansons if c["hors_points"]}
    en_lice = [c for c in ids if c not in hors]
    points = {i["id"]: {p["chanson"]: p["points"] for p in i["points"]} for i in d["invites"]}
    notes = {i["id"]: _notes(cx, i["id"]) for i in d["invites"]}
    rangs = {i["id"]: {r["chanson_id"]: r["rang"] for r in cx.execute(
        "SELECT chanson_id, rang FROM classement WHERE participation_id=?", (i["id"],))} for i in d["invites"]}
    commentaires = {i["id"]: {r["chanson_id"]: r["commentaire"] for r in cx.execute(
        "SELECT chanson_id, commentaire FROM note WHERE participation_id=?", (i["id"],))} for i in d["invites"]}

    def partie(membres):        # classement d'une partie des invités (jury, ou public)
        lignes = classement_groupe(en_lice, {m: points[m] for m in membres}, {m: notes[m] for m in membres}, passage)
        sortie = {l["chanson"]: {"points": l["total"], "rang": l["rang"] if membres else None} for l in lignes}
        return {**sortie, **{c: {"points": 0, "rang": None} for c in hors}}

    jury = partie([i["id"] for i in d["invites"] if i["jury"]])
    public = partie([i["id"] for i in d["invites"] if not i["jury"]])
    groupe = {l["chanson"]: l for l in d["classement"]}
    bilan = {b["chanson"]: b for b in d["notre_pays"]}
    for c in hors:
        groupe[c] = {"chanson": c, "total": 0, "votants": 0, "moyenne": bilan[c]["moyenne"], "rang": None}
    off_jury = {c["id"]: c["officiel_jury"] for c in chansons}
    off_public = {c["id"]: c["officiel_public"] for c in chansons}
    off_total = {c: (None if off_jury[c] is None and off_public[c] is None else (off_jury[c] or 0) + (off_public[c] or 0)) for c in ids}
    rj, rp, rt = _rangs(off_jury), _rangs(off_public), _rangs(off_total)
    # 1.12 : pour comparer, les vrais rangs sans notre pays (rangs affichés : les vrais, notre pays compris)
    sans = lambda points: _rangs({c: points[c] for c in en_lice})
    rj_c, rp_c, rt_c = sans(off_jury), sans(off_public), sans(off_total)

    def comparer(nous: dict[int, int | None], eux: dict[int, int | None]):
        """Notre classement face au vrai : même gagnant, chansons communes dans les trois premières, écart moyen de rang."""
        communs = [c for c in en_lice if nous.get(c) is not None and eux.get(c) is not None]
        if not communs:
            return None
        premier = lambda r: {c for c in communs if r[c] == 1}
        trois = lambda r: {c for c in communs if r[c] <= 3}
        return {"meme_gagnant": bool(premier(nous) & premier(eux)), "trois_premieres": len(trois(nous) & trois(eux)),
                "ecart_moyen": round(sum(abs(nous[c] - eux[c]) for c in communs) / len(communs), 1), "chansons": len(communs)}

    a_jury = any(i["jury"] for i in d["invites"])
    # 1.3 : écarts et affinités, sur les classements figés au dévoilement (rendus par identifiants)
    ordres = {i: sorted(r, key=r.get) for i, r in rangs.items()}
    rangs_c = {i: rerang(r, hors) for i, r in rangs.items()}         # 1.12 : classements sans notre pays
    # 1.9 : palmarès des invités (plus proche du vrai classement = écart de rang moyen) et écarts jury / public,
    # mêmes calculs que le journal (app/resultat.py) ; ex æquo officiels au rang moyen, rang officiel saisi prioritaire
    saisis = {c["id"]: c["officiel_rang"] for c in chansons}
    off_moyen = resultat.sans_exclues(resultat.rangs_moyens(off_total, saisis), hors)
    off_moyen_j = resultat.sans_exclues(resultat.rangs_moyens(off_jury), hors)
    off_moyen_p = resultat.sans_exclues(resultat.rangs_moyens(off_public), hors)
    prenoms_f = {i["id"]: i["prenom"] for i in d["invites"]}
    palm = (resultat.palmares(rangs_c, off_moyen, len(en_lice), prenoms_f)
            if any(v is not None for v in off_moyen.values()) else [])
    def ecart_de(nous, eux):
        return abs(nous - eux) if nous is not None and eux is not None else None
    return {
        "palmares": [{**x, "prenom": prenoms_f.get(x["invite"], "?")} for x in palm],
        "soiree": {**_resume(s), "forcee": bool(s["forcee"])}, "a_jury": a_jury,
        "affinites": affinites(notes, ordres, points, passage),
        "invites": [{"id": i["id"], "prenom": i["prenom"], "jury": i["jury"], "notees": i["notees"],
                     "moyenne": round(sum(notes[i["id"]].values()) / len(notes[i["id"]]) / ECHELLE, 2)} for i in d["invites"]],
        "chansons": [{
            "id": c["id"], "ordre": c["ordre"], "pays": c["pays"], "code_pays": c["code_pays"], "artiste": c["artiste"],
            "titre": c["titre"], "moyenne": groupe[c["id"]]["moyenne"], "points": groupe[c["id"]]["total"],
            "rang": groupe[c["id"]]["rang"], "jury": jury[c["id"]], "public": public[c["id"]],
            "officiel": {"jury": off_jury[c["id"]], "public": off_public[c["id"]], "total": off_total[c["id"]],
                         "rang_jury": rj[c["id"]], "rang_public": rp[c["id"]], "rang": rt[c["id"]]},
            "hors_points": c["hors_points"],
            "ecart": {"rang": ecart_de(groupe[c["id"]]["rang"], off_moyen.get(c["id"])),
                      "jury": ecart_de(jury[c["id"]]["rang"], off_moyen_j.get(c["id"])) if a_jury else None,
                      "public": ecart_de(public[c["id"]]["rang"], off_moyen_p.get(c["id"])) if a_jury else None},
            "invites": {str(i["id"]): {"note": notes[i["id"]][c["id"]] / ECHELLE, "rang": rangs[i["id"]].get(c["id"]),
                                       "points": points[i["id"]].get(c["id"], 0),
                                       "commentaire": commentaires[i["id"]].get(c["id"], "")}
                        for i in d["invites"] if c["id"] in notes[i["id"]]},
        } for c in chansons],
        "comparaison": {
            "ensemble": comparer({c: groupe[c]["rang"] for c in ids}, rt_c),
            "jury": comparer({c: jury[c]["rang"] for c in ids}, rj_c) if a_jury else None,
            "public": comparer({c: public[c]["rang"] for c in ids}, rp_c) if a_jury else None,
        },
        "notre_pays": d["notre_pays"],
        # 1.72 : les chansons que chacun veut retrouver, avec où les écouter
        "ecoute": {c["id"]: liens.ecoute(c) for c in chansons},
        "envies": [x for x in ({"invite": i["id"], "prenom": i["prenom"], "chansons": _envies(cx, i["id"])} for i in d["invites"]) if x["chansons"]],
    }


def _soiree_devoilee(cx, soiree_id: int):
    s = _soiree(cx, soiree_id)
    if s["etat"] not in ("devoilement", "devoilee", "archivee"):
        raise HTTPException(409, "La fiche n'existe qu'une fois le dévoilement lancé : avant, personne ne voit les notes.")
    return s


@app.get("/api/soirees/{soiree_id}/fiche")
def fiche(soiree_id: int):
    with base(cfg().data) as cx:
        return _fiche(cx, _soiree_devoilee(cx, soiree_id))


@app.get("/api/soirees/{soiree_id}/fiche.csv")
def fiche_csv(soiree_id: int):
    """La même fiche en tableau, pour un tableur : une ligne par chanson, séparateur point-virgule."""
    with base(cfg().data) as cx:
        f = _fiche(cx, _soiree_devoilee(cx, soiree_id))
    fr = lambda v: "" if v is None else str(v).replace(".", ",")
    tete = ["Passage", "Pays", "Artiste", "Titre", "Moyenne /20", "Points", "Rang", "Points jury", "Rang jury",
            "Points public", "Rang public", "Vrai jury", "Rang vrai jury", "Vrai public", "Rang vrai public",
            "Vrai total", "Vrai rang"]
    for i in f["invites"]:
        role = " (jury)" if i["jury"] else ""
        tete += [f"{i['prenom']}{role} : note", f"{i['prenom']} : rang", f"{i['prenom']} : points", f"{i['prenom']} : commentaire"]
    sortie = io.StringIO()
    tableau = csv.writer(sortie, delimiter=";", lineterminator="\r\n")
    tableau.writerow([f["soiree"]["nom"]])
    tableau.writerow(tete)
    for c in f["chansons"]:
        o = c["officiel"]
        ligne = [c["ordre"], c["pays"], c["artiste"], c["titre"], fr(c["moyenne"]), c["points"], c["rang"],
                 c["jury"]["points"], fr(c["jury"]["rang"]), c["public"]["points"], fr(c["public"]["rang"]),
                 fr(o["jury"]), fr(o["rang_jury"]), fr(o["public"]), fr(o["rang_public"]), fr(o["total"]), fr(o["rang"])]
        for i in f["invites"]:
            v = c["invites"].get(str(i["id"]))
            ligne += [fr(v["note"]), fr(v["rang"]), v["points"], v["commentaire"]] if v else ["", "", "", ""]
        # une cellule qui commence par = + - @ serait lue comme une formule par un tableur : on la désamorce
        # 1.3.1 : une cellule vide restait « ' » (x[:1] vaut "" et "" est dans toute chaîne)
        tableau.writerow([("'" + x) if isinstance(x, str) and x and x[0] in "=+-@\t\r" else x for x in ligne])
    return Response("\ufeff" + sortie.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="douze-points-soiree-{soiree_id}.csv"'})


@app.put("/api/soirees/{soiree_id}/officiel")
def officiel(soiree_id: int, corps: dict = Body(...)):
    """Les vrais votes du concours, saisis après coup : points du jury et du public pour chaque chanson.
    Une case vide efface la valeur. Rien d'autre ne change : nos points restent figés."""
    def nombre(v):
        if v is None or v == "":
            return None
        try:
            n = int(v)
        except (TypeError, ValueError):
            raise HTTPException(422, "Les vrais votes sont des nombres de points.")
        if not 0 <= n <= 9999:
            raise HTTPException(422, "Les vrais votes sont des nombres de points.")
        return n
    def rang(v):
        n = nombre(v)
        if n is not None and not 1 <= n <= 99:
            raise HTTPException(422, "Le rang officiel va de 1 à 99.")
        return n
    def qualifie(v):
        return None if v is None or v == "" else (1 if v in (True, 1, "1", "oui") else 0)
    with base(cfg().data) as cx:
        _soiree(cx, soiree_id)
        for r in corps.get("resultats") or []:
            # 1.9 : rang officiel (ex æquo départagés par le concours) et qualifiée (demi-finale) ; une clé absente
            # ne change pas la valeur (les anciens écrans n'envoient que jury et public)
            cid = int(r.get("chanson_id", 0))
            cx.execute("UPDATE chanson SET officiel_jury=?, officiel_public=? WHERE id=? AND soiree_id=?",
                       (nombre(r.get("jury")), nombre(r.get("public")), cid, soiree_id))
            if "rang" in r:
                cx.execute("UPDATE chanson SET officiel_rang=? WHERE id=? AND soiree_id=?", (rang(r.get("rang")), cid, soiree_id))
            if "qualifie" in r:
                cx.execute("UPDATE chanson SET officiel_qualifie=? WHERE id=? AND soiree_id=?", (qualifie(r.get("qualifie")), cid, soiree_id))
    return {"ok": True}


# ================================================================ 1.9 : clôture, « À traiter », résultat officiel
# Choix du propriétaire du 20/11/2026 (deux conversations réunies, dossier docs/ajout-1.9.0.md, conseil docs/conseil-1.9.0.md) :
# la fin du dévoilement ouvre les résultats aux invités ; la soirée part à carnet seulement quand l'hôte la clôture,
# dans « À traiter », après avoir saisi les vrais votes (jury, public, rang officiel ; qualifiés pour une demi). La
# clôture fige un journal versionné (contrat docs/journal-exemple.json, format resultat.VERSION_CONTRAT) lu par Gazette
# sur /externe/ (jeton commun). Clôturer avec ce qui est saisi est permis ; reclôturer refait une version.

TYPES_SOIREE = {"finale": "Finale", "demi1": "1re demi-finale", "demi2": "2e demi-finale", "unique": "Finale"}


def _manques(s, chansons: list) -> list[str]:
    """Ce qui manque encore pour un résultat officiel complet (affiché, jamais exigé)."""
    if s["emission"] in ("demi1", "demi2"):
        sans = [c["pays"] for c in chansons if c["officiel_qualifie"] is None]
        n = sum(1 for c in chansons if c["officiel_qualifie"])
        return ([f"qualifiée ou non : {len(sans)} pays"] if sans else []) + ([] if n else ["aucun qualifié coché"])
    sans = [c["pays"] for c in chansons if c["officiel_jury"] is None and c["officiel_public"] is None]
    return [f"vrais votes : {len(sans)} pays sans points"] if sans else []


def _resume_cloture(cx, r) -> dict:
    """Ce que l'écran sait d'une soirée dévoilée : clôturée ou non, version du résultat officiel, ce qui manque encore."""
    ch = _chansons(cx, r["id"])
    v = cx.execute("SELECT MAX(version) FROM journal_soiree WHERE soiree_id=?", (r["id"],)).fetchone()[0]
    return {**_resume(r), "cloturee_le": r["cloturee_le"], "version": v, "manques": _manques(r, ch),
            "demi": r["emission"] in ("demi1", "demi2"), "a_cloturer": not r["cloturee_le"] and not r["test"]}


@app.get("/api/a-traiter")
def a_traiter():
    """La section « À traiter » (1.33) : seulement ce qui attend une décision. Les soirées dévoilées pas encore clôturées
    (`soirees`, `nombre`) ; l'hymne qui manque (`hymne`, 1.30) ; le dossier de données qui refuse l'écriture (`donnees`,
    jamais acceptable). Une soirée clôturée n'y est plus : elle est dans Soirées, liste « Passées » (`/api/soirees`)."""
    with lecture(cfg().data) as cx:
        sortie = [_resume_cloture(cx, r) for r in cx.execute(
            "SELECT * FROM soiree WHERE etat IN ('devoilee','archivee') AND cloturee_le IS NULL AND test=0 ORDER BY id DESC").fetchall()]
    manquant = _hymne_manquant()
    donnees = [] if ETAT.get("donnees_ecriture", True) else [{"nom": "Dossier de données"}]
    hymne = [{"nom": "Hymne d'ouverture"}] if manquant else []
    return {"soirees": sortie, "nombre": len(sortie), "hymne_manquant": manquant, "hymne": hymne, "donnees": donnees,
            "total": len(sortie) + len(hymne) + len(donnees)}


def _figer_images(s, version: int) -> dict:
    """Copie les images de la soirée à la clôture (le journal ne change plus si l'hôte remplace la photo apéro)."""
    dossier = cfg().data / "journaux" / str(s["id"]) / str(version)
    dossier.mkdir(parents=True, exist_ok=True)
    figees = {}
    for sorte in IMAGES:
        source = cfg().data / "images" / s[sorte] if s[sorte] else None
        if source and source.is_file():
            cible = dossier / f"{sorte}{source.suffix}"
            shutil.copyfile(source, cible)
            figees[sorte] = cible.name
    return figees


def _resultat(cx, s, version: int, le: str, images: dict, date_finale: str = "") -> dict:
    """Le journal d'une soirée clôturée : faits bruts (notes, points, vrais votes) et calculs (resultat.py)."""
    f = _fiche(cx, s)
    d = _devoilement(cx, s)
    ids = [c["id"] for c in f["chansons"]]
    ordre = {c["id"]: c["ordre"] for c in f["chansons"]}
    brut = {c["id"]: c for c in _chansons(cx, s["id"])}
    ident = {r["id"]: r for r in cx.execute(
        "SELECT p.id, i.prenom, i.carnet_id, i.personne_id FROM participation p JOIN invite i ON i.id=p.invite_id "
        "WHERE p.soiree_id=?", (s["id"],))}
    prenoms = {i: r["prenom"] for i, r in ident.items()}
    maison = {c["id"]: c["rang"] for c in f["chansons"]}
    off_total = {c["id"]: c["officiel"]["total"] for c in f["chansons"]}
    officiel = resultat.rangs_moyens(off_total, {c: brut[c]["officiel_rang"] for c in ids})
    off_jury = resultat.rangs_moyens({c["id"]: c["officiel"]["jury"] for c in f["chansons"]})
    off_public = resultat.rangs_moyens({c["id"]: c["officiel"]["public"] for c in f["chansons"]})
    # 1.12 : notre pays garde son vrai rang (affiché) mais sort des comparaisons : vrais rangs et classements des
    # invités renumérotés sans lui
    hors = {c["id"] for c in f["chansons"] if c["hors_points"]}
    en_lice = [c for c in ids if c not in hors]
    officiel_c = resultat.sans_exclues(officiel, hors)
    ecart = resultat.ecarts(maison, officiel_c)
    mieux, rates = resultat.mieux_et_moins_bien(ecart, ordre)
    classements = {i["id"]: {int(c): v["rang"] for c, v in ((c["id"], c["invites"].get(str(i["id"]))) for c in f["chansons"])
                             if v and v["rang"] is not None} for i in f["invites"]}
    classements_c = {i: rerang(r, hors) for i, r in classements.items()}
    demi = s["emission"] in ("demi1", "demi2")
    qualifies = {c for c in ids if brut[c]["officiel_qualifie"]}
    palm = resultat.palmares(classements_c, officiel_c, len(en_lice), prenoms) if not demi else []
    plus_proche = next((x["invite"] for x in palm if x["complet"]), None)
    j = _jumeaux(cx, s)
    photos_duo: dict[str, list] = defaultdict(list)
    for r in cx.execute("SELECT id, participation_id, duo_participation_id, immich_id FROM photo WHERE soiree_id=? "
                        "AND duo_participation_id IS NOT NULL AND apero=0 ORDER BY id", (s["id"],)):
        a, b = sorted((r["participation_id"], r["duo_participation_id"]))
        photos_duo[f"{a}-{b}"].append({"photo": r["id"], "immich_id": r["immich_id"]})
    apero = cx.execute("SELECT immich_id FROM photo WHERE soiree_id=? AND apero=1 ORDER BY id DESC LIMIT 1", (s["id"],)).fetchone()
    a_jury_off = any(c["officiel"]["jury"] is not None for c in f["chansons"])
    off_jury_c, off_public_c = resultat.sans_exclues(off_jury, hors), resultat.sans_exclues(off_public, hors)
    type_soiree = TYPES_SOIREE.get(s["emission"], "Finale")
    sortie = {
        "format": resultat.VERSION_CONTRAT, "version": version, "le": le, "appli": "douze-points", "version_appli": __version__,
        "soiree": {"id": s["id"], "nom": s["nom"], "concours": s["concours"], "annee": s["annee"], "emission": s["emission"],
                   "type": type_soiree, "ville": s["ville"], "date": s["date"] or (s["devoilee_le"] or "")[:10],
                   "numero": resultat.numero(s["annee"], s["concours"], type_soiree), "livret": "qualifies" if demi else "finale",
                   "avec_jury_maison": f["a_jury"], "avec_jury_officiel": a_jury_off},
        "images": {sorte: (f"/externe/soirees/{s['id']}/journal/{version}/image/{sorte}" if sorte in images else None)
                   for sorte in IMAGES},
        "apero_immich_id": apero["immich_id"] if apero else None,
        "invites": [{"id": i["id"], "prenom": i["prenom"], "carnet_id": ident[i["id"]]["carnet_id"],
                     "personne_id": ident[i["id"]]["personne_id"], "jury": i["jury"], "moyenne": i["moyenne"],
                     "complet": len(classements_c.get(i["id"], {})) >= len(en_lice)} for i in f["invites"]],
        "chansons": [{
            "id": c["id"], "ordre": c["ordre"], "pays": c["pays"], "code_pays": c["code_pays"], "artiste": c["artiste"],
            "titre": c["titre"], "hors_points": c["hors_points"],
            "maison": {"points": c["points"], "rang": c["rang"], "moyenne": c["moyenne"],
                       "jury": c["jury"], "public": c["public"]},
            "officiel": {**c["officiel"], "rang": officiel[c["id"]], "rang_jury": off_jury[c["id"]],
                         "rang_public": off_public[c["id"]], "rang_saisi": brut[c["id"]]["officiel_rang"],
                         "qualifie": None if brut[c["id"]]["officiel_qualifie"] is None else bool(brut[c["id"]]["officiel_qualifie"])},
            "ecart": {"rang": ecart.get(c["id"]),
                      "jury": abs(c["jury"]["rang"] - off_jury_c[c["id"]]) if c["jury"]["rang"] and off_jury_c.get(c["id"]) else None,
                      "public": abs(c["public"]["rang"] - off_public_c[c["id"]]) if c["public"]["rang"] and off_public_c.get(c["id"]) else None},
            "notes": [{"invite": int(k), **v} for k, v in c["invites"].items()],
        } for c in f["chansons"]],
        "podium_maison": [l["chanson"] for l in d["classement"][:3]],
        "podium_officiel": sorted((c for c in ids if officiel[c] is not None), key=lambda c: officiel[c])[:3],
        "mieux_devines": mieux, "plus_rates": rates,
        "palmares": palm, "plus_proche": plus_proche,
        "commentaires": [{"invite": int(k), "chanson": c["id"], "texte": v["commentaire"], "note": v["note"], "points": v["points"]}
                         for c in f["chansons"] for k, v in c["invites"].items() if v["commentaire"]],
        "duos": [{"cle": x["cle"], "invites": [y["id"] for y in x["invites"]], "reciproques": x["reciproques"],
                  "tranche": x["tranche"], "photos": photos_duo.get(x["cle"], [])} for x in j["duos"]],
        "demi": None,
        "notre_pays": f["notre_pays"],
    }
    if demi:
        moyennes = {c["id"]: c["moyenne"] for c in f["chansons"]}
        sortie["demi"] = {**resultat.demi_finale(maison, qualifies, classements_c, moyennes, prenoms),
                          "qualifies": sorted(qualifies, key=lambda c: brut[c]["pays"]), "date_finale": date_finale}
    return sortie


@app.post("/api/soirees/{soiree_id}/cloturer")
def cloturer(soiree_id: int, corps: dict = Body(default={})):
    """« Clôturer » (À traiter) : envoie la soirée à carnet, puis fige une nouvelle version du journal (après la
    réponse de carnet, conseil 1.9.0). Permis avec ce qui est saisi ; reclôturer refait une version et remplace la
    soirée dans carnet (même adresse)."""
    date_finale = str(corps.get("date_finale") or "").strip()[:10]
    if date_finale and not DATE.match(date_finale):
        raise HTTPException(422, "La date de la finale s'écrit AAAA-MM-JJ.")
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        if s["test"]:
            raise HTTPException(409, "Une soirée test ne se clôture pas : rien ne part vers carnet ni Gazette.")
        if s["etat"] not in ("devoilee", "archivee"):
            raise HTTPException(409, "On clôture une soirée une fois son dévoilement terminé.")
        cx.execute("UPDATE soiree SET cloturee_le=? WHERE id=?", (maintenant(), soiree_id))
    message = envoyer_soiree(soiree_id)
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        version = (cx.execute("SELECT MAX(version) FROM journal_soiree WHERE soiree_id=?", (soiree_id,)).fetchone()[0] or 0) + 1
        le = maintenant()
        contenu = _resultat(cx, s, version, le, _figer_images(s, version), date_finale)
        cx.execute("INSERT INTO journal_soiree(soiree_id, version, le, contenu) VALUES(?,?,?,?)",
                   (soiree_id, version, le, json.dumps(contenu, ensure_ascii=False)))
        journal(cx, "soiree_cloturee", str(soiree_id), {"version": version})
    film = " ".join(x for x in (_film_vers_album(soiree_id), _video_vers_album(soiree_id)) if x)
    return {"ok": True, "version": version, "carnet": message, "film": film}


def _film_vers_album(soiree_id: int) -> str:
    """1.29 (demande du propriétaire du 19/12/2026) : à la clôture, le film de l'ouverture (à jour) part dans l'album Immich
    de la soirée, avec les photos (même file d'envoi, au prochain tour). Une fois par soirée. Rend un message."""
    if not immich.regle(cfg()):
        return ""
    with lecture(cfg().data) as cx:
        if cx.execute("SELECT 1 FROM film_immich WHERE soiree_id=?", (soiree_id,)).fetchone():
            return "Film de l'ouverture déjà envoyé dans l'album."
    try:
        d = _donnees_ouverture(soiree_id)
    except HTTPException:
        return ""
    if not d["film"].get("a_jour"):
        return "Pas de film de l'ouverture à jour : rien à envoyer dans l'album."
    with base(cfg().data) as cx:
        cx.execute("INSERT OR IGNORE INTO film_immich(soiree_id, le) VALUES(?,?)", (soiree_id, maintenant()))
        journal(cx, "film_vers_album", str(soiree_id))
    threading.Thread(target=_envoyer_photos_sans_erreur, daemon=True).start()
    return "Film de l'ouverture envoyé dans l'album Immich de la soirée."


def _video_vers_album(soiree_id: int, au_demarrage: bool = False) -> str:
    """1.72 (demande du propriétaire du 31/12/2026) : à la clôture, la vidéo du dévoilement rejoint aussi l'album, avec sa musique. Seulement
    celle qui montre les vrais points : `jouee` est noté au lancement (absent : une vidéo d'avant la 1.72)."""
    if not immich.regle(cfg()):
        return ""
    m = _video_meta(soiree_id)
    if not m or m.get("jouee") is False:
        return ""
    with base(cfg().data) as cx:
        if not cx.execute("INSERT OR IGNORE INTO video_immich(soiree_id, le) VALUES(?,?)", (soiree_id, maintenant())).rowcount:
            return "" if au_demarrage else "Vidéo du dévoilement déjà envoyée dans l'album."
        journal(cx, "video_vers_album", str(soiree_id))
    if not au_demarrage:
        threading.Thread(target=_envoyer_photos_sans_erreur, daemon=True).start()
    return "Vidéo du dévoilement envoyée dans l'album."


def _videos_oubliees() -> None:
    """1.72 : au démarrage, les soirées clôturées avant la 1.72 dont la vidéo est encore sur le NAS ; l'envoi se fait au prochain tour."""
    try:
        with lecture(cfg().data) as cx:
            ids = [r["id"] for r in cx.execute("SELECT id FROM soiree WHERE cloturee_le IS NOT NULL AND test=0 "
                                               "AND id NOT IN (SELECT soiree_id FROM video_immich)")]
        for sid in ids:
            _video_vers_album(sid, au_demarrage=True)
        # 1.72.1 (retour du propriétaire du 31/12/2026) : celles parties sans la cloche des points ni le feutre repartent, une seule fois
        with base(cfg().data) as cx:
            for r in cx.execute("SELECT v.soiree_id, s.emission FROM video_immich v JOIN soiree s ON s.id=v.soiree_id "
                                "WHERE v.bruitages=0 AND v.immich_id IS NOT NULL").fetchall():
                if _fichiers_video(r["soiree_id"])[0].is_file() and _son_de("devoilement", r["emission"]):
                    cx.execute("UPDATE video_immich SET ancien=immich_id, immich_id=NULL, dans_album=0, decrit=0, tague=0, visages=0, envoye_le=NULL, "
                               "essais=0, erreur='', le=? WHERE soiree_id=?", (maintenant(), r["soiree_id"]))
    except (sqlite3.Error, OSError, KeyError) as e:
        logging.getLogger("douze-points").warning("Vidéos du dévoilement à envoyer : %s", type(e).__name__)


def _video_sonorisee(soiree_id: int) -> tuple[Path, Path | None]:
    """La vidéo du dévoilement avec sa musique et ses bruitages, et le fichier à effacer après l'envoi ; sans musique ou sans ffmpeg : la
    vidéo muette."""
    with lecture(cfg().data) as cx:
        r = cx.execute("SELECT emission FROM soiree WHERE id=?", (soiree_id,)).fetchone()
    video, musique = _fichiers_video(soiree_id)[0], _son_de("devoilement", r["emission"] if r else "")
    if video.is_file() and musique:
        sortie = video.with_name(f"album-devoilement-{soiree_id}.webm")
        piste = video.with_name(f"album-bruitages-{soiree_id}.wav")
        try:
            try:
                with lecture(cfg().data) as cx:
                    d = _devoilement(cx, _soiree(cx, soiree_id))
                bruitages.piste(bruitages.moments(d), d["bords"]["reperes"]["fin"] / 1000, piste)
            except (montage.MontageErreur, OSError, KeyError, ValueError) as e:
                logging.getLogger("douze-points").warning("Vidéo du dévoilement envoyée sans bruitages : %s", e)
                piste.unlink(missing_ok=True)
            montage.sonoriser(video, musique, sortie, piste if piste.is_file() else None)
            return sortie, sortie
        except (montage.MontageErreur, OSError) as e:
            logging.getLogger("douze-points").warning("Vidéo du dévoilement envoyée sans musique : %s", e)
        finally:
            piste.unlink(missing_ok=True)
    return video, None


def _envoyer_film(soiree_id: int, table: str = "film_immich") -> None:
    """Le film d'une soirée vers Immich, étape par étape (vidéo, album, description, tags), comme une photo ; le
    fichier reste sur le NAS (il sert encore à l'ouverture rejouée). 1.72 : `video_immich` : la vidéo du dévoilement."""
    c, devoilement, a_effacer = cfg(), table == "video_immich", None
    with base(c.data) as cx:
        fi = cx.execute(f"SELECT * FROM {table} WHERE soiree_id=?", (soiree_id,)).fetchone()
        s = _soiree(cx, soiree_id)
    if devoilement and not fi["immich_id"]:
        chemin, a_effacer = _video_sonorisee(soiree_id)
    else:
        chemin = (_fichiers_entier if _etat_entier(soiree_id) else _fichiers_film)(soiree_id)[0]        # 1.58 : avec le générique, si le film entier est prêt
    asset = fi["immich_id"]
    if not asset:
        if not chemin.is_file():
            with base(c.data) as cx:
                cx.execute(f"UPDATE {table} SET envoye_le=?, erreur='film disparu' WHERE soiree_id=?", (maintenant(), soiree_id))
            return
        try:
            asset, _ = immich.envoyer_image(c, chemin, "video/webm", fi["le"])
        finally:
            if a_effacer:
                a_effacer.unlink(missing_ok=True)
        with base(c.data) as cx:
            cx.execute(f"UPDATE {table} SET immich_id=?{', bruitages=1' if devoilement else ''} WHERE soiree_id=?", (asset, soiree_id))
    if not fi["dans_album"]:
        with base(c.data) as cx:
            album = cx.execute("SELECT immich_album FROM soiree WHERE id=?", (soiree_id,)).fetchone()["immich_album"]
        if not album or not immich.ajouter_album(c, album, [asset]):
            album = immich.creer_album(c, _nom_album(s), [asset])
            with base(c.data) as cx:
                cx.execute("UPDATE soiree SET immich_album=? WHERE id=?", (album, soiree_id))
        with base(c.data) as cx:
            cx.execute(f"UPDATE {table} SET dans_album=1 WHERE soiree_id=?", (soiree_id,))
    if not fi["decrit"]:
        immich.decrire(c, asset, f"Douze points – {s['nom']} – {'le dévoilement' if devoilement else 'film de l’ouverture'}")
        with base(c.data) as cx:
            cx.execute(f"UPDATE {table} SET decrit=1 WHERE soiree_id=?", (soiree_id,))
    if not fi["tague"]:
        immich.taguer(c, TAG_SOIREE, [asset])
        immich.taguer(c, TAG_DEVOILEMENT if devoilement else TAG_FILM, [asset])
        with base(c.data) as cx:
            cx.execute(f"UPDATE {table} SET tague=1 WHERE soiree_id=?", (soiree_id,))
    if not fi["visages"]:
        _visages_du_film(soiree_id, asset)
        with base(c.data) as cx:
            cx.execute(f"UPDATE {table} SET visages=1 WHERE soiree_id=?", (soiree_id,))
    if devoilement and fi["ancien"] and fi["ancien"] != asset:
        _retirer_ancienne_video(soiree_id, fi["ancien"])
    with base(c.data) as cx:
        cx.execute(f"UPDATE {table} SET envoye_le=?, erreur='' WHERE soiree_id=?", (maintenant(), soiree_id))


def _retirer_ancienne_video(soiree_id: int, ancien: str) -> None:
    """1.72.1 : la vidéo sans bruitages quitte l'album (jamais effacée d'Immich). Refus d'Immich : dit au journal, l'envoi est fini quand même."""
    with lecture(cfg().data) as cx:
        album = cx.execute("SELECT immich_album FROM soiree WHERE id=?", (soiree_id,)).fetchone()["immich_album"]
    refus = ""
    try:
        immich.retirer_album(cfg(), album, [ancien])
    except (immich.ImmichErreur, httpx.HTTPError) as e:
        refus = str(e)[:200] or type(e).__name__
    with base(cfg().data) as cx:
        journal(cx, "video_remplacee", str(soiree_id), {"refus": refus})


def _visages_du_film(soiree_id: int, asset: str) -> None:
    """1.30 (demande du propriétaire du 19/12/2026) : les personnes présentes à la soirée (arrivées par le QR code ou
    notées sur papier), liées à Immich par leur fiche carnet, rattachées au film comme visages. Sans carnet ou sans
    permission face.create : l'étape passe (noté au journal), le reste de l'envoi continue."""
    c = cfg()
    with lecture(c.data) as cx:
        presents = [r["carnet_id"] for r in cx.execute(
            "SELECT i.carnet_id FROM participation p JOIN invite i ON i.id=p.invite_id WHERE p.soiree_id=? "
            "AND p.etat != 'ecarte' AND (p.arrive_le IS NOT NULL OR p.papier=1) AND i.carnet_id IS NOT NULL "
            "AND i.carnet_id != ''", (soiree_id,))]
    poses, refus = 0, ""
    try:
        if presents and carnet.regle(c):
            liens = {str(p.get("carnet_id")): p.get("immich_id") for p in carnet.personnes(c)}
            personnes = list(dict.fromkeys(liens[str(x)] for x in presents if liens.get(str(x))))
            deja = immich.visages(c, asset) if personnes else set()
            for i, personne in enumerate(p for p in personnes if p not in deja):
                immich.ajouter_visage(c, asset, personne, len(deja) + i)
                poses += 1
    except immich.ImmichErreur as e:
        if e.statut not in (401, 403):
            raise                                     # Immich en panne : nouvel essai par la file d'envoi
        refus = "permission face.read ou face.create manquante"
    except httpx.HTTPError:
        raise
    except Exception as e:                            # carnet injoignable : le film part sans visages
        refus = f"carnet ({type(e).__name__})"
    with base(c.data) as cx:
        journal(cx, "film_visages", str(soiree_id), {"poses": poses, **({"refus": refus} if refus else {})})


def _porte_externe(request: Request) -> None:
    """Toutes les routes /externe/ du journal : jeton commun seul ; MAISON_JETON vide : porte fermée (404)."""
    acceptes = maison.jetons()
    if not acceptes or not maison.jeton_valide(maison.jeton_propose(request.headers), acceptes):
        raise HTTPException(404, "Introuvable.")


@app.get("/externe/soirees")
def externe_soirees(request: Request):
    """Pour Gazette : les soirées clôturées et la dernière version de leur journal (une reclôture se voit ici)."""
    _porte_externe(request)
    with lecture(cfg().data) as cx:
        return [{"id": r["id"], "nom": r["nom"], "emission": r["emission"], "annee": r["annee"], "version": r["v"], "le": r["le"]}
                for r in cx.execute("SELECT s.id, s.nom, s.emission, s.annee, j.version AS v, j.le FROM soiree s "
                                    "JOIN journal_soiree j ON j.soiree_id=s.id WHERE s.test=0 AND j.version=(SELECT MAX(version) "
                                    "FROM journal_soiree WHERE soiree_id=s.id) ORDER BY s.id")]


@app.get("/externe/calendrier")
def externe_calendrier(request: Request):
    """1.57, pour Registre (demande du propriétaire du 28/12/2026) : les soirées datées, à venir et passées, pour
    information. Jamais une soirée test. Registre ne garde rien : une soirée supprimée ici disparaît là-bas. Une fois le
    dévoilement commencé, seuls ceux qui sont venus (téléphone, grille papier ou classement envoyé) ; avant, tous les
    attendus. Ni note, ni vote, ni lien d'invité."""
    _porte_externe(request)
    with lecture(cfg().data) as cx:
        soirees_ = cx.execute("SELECT id, nom, concours, annee, emission, date, heure, etat, devoilee_le FROM soiree "
                              "WHERE test=0 AND (date IS NOT NULL OR devoilee_le IS NOT NULL) "
                              "ORDER BY COALESCE(date, devoilee_le), id").fetchall()
        gens = cx.execute("SELECT p.soiree_id, p.etat, p.arrive_le, p.papier, i.prenom, i.personne_id, i.carnet_id "
                          "FROM participation p JOIN invite i ON i.id=p.invite_id WHERE p.etat != 'ecarte' "
                          "ORDER BY i.prenom COLLATE NOCASE, p.id").fetchall()
    par_carnet = {}
    if carnet.regle(cfg()) and any(g["carnet_id"] and not g["personne_id"] for g in gens):
        try:
            par_carnet = {p["carnet_id"]: p.get("personne_id") or "" for p in carnet.personnes(cfg())}
        except Exception:  # noqa: BLE001 — carnet arrêté : le prénom part seul
            par_carnet = {}
    invites: dict[int, list] = defaultdict(list)
    commencees = {s["id"] for s in soirees_ if s["etat"] in ("devoilement", "devoilee", "archivee")}
    for g in gens:
        if g["soiree_id"] in commencees and not (g["arrive_le"] or g["papier"] or g["etat"] == "envoye"):
            continue
        invites[g["soiree_id"]].append({"prenom": g["prenom"],
                                        "personne_id": g["personne_id"] or par_carnet.get(g["carnet_id"] or "") or ""})
    # 1.62 : une soirée est en route (test comprise) : Comptoir ne fait plus travailler l'IA du PC, qui dessine l'écran de la télé
    return {"en_cours": _soiree_en_route(), "soirees": [{"id": s["id"], "nom": s["nom"], "concours": s["concours"], "annee": s["annee"],
                         "emission": s["emission"], "date": (s["date"] or s["devoilee_le"])[:10], "heure": s["heure"] or "",
                         "etat": s["etat"], "invites": invites[s["id"]]} for s in soirees_]}


def _journal_lu(soiree_id: int, version: int | None):
    with lecture(cfg().data) as cx:
        if version is None:
            r = cx.execute("SELECT contenu FROM journal_soiree WHERE soiree_id=? ORDER BY version DESC LIMIT 1", (soiree_id,)).fetchone()
        else:
            r = cx.execute("SELECT contenu FROM journal_soiree WHERE soiree_id=? AND version=?", (soiree_id, version)).fetchone()
    if not r:
        raise HTTPException(404, "Pas de journal pour cette soirée.")
    return json.loads(r["contenu"])


@app.get("/externe/soirees/{soiree_id}/journal")
def externe_journal(soiree_id: int, request: Request):
    _porte_externe(request)
    return _journal_lu(soiree_id, None)


@app.get("/externe/soirees/{soiree_id}/journal/{version}")
def externe_journal_version(soiree_id: int, version: int, request: Request):
    """Une version précise : un numéro de Gazette déjà paru renvoie à la version qu'il a mise en page."""
    _porte_externe(request)
    return _journal_lu(soiree_id, version)


@app.get("/externe/soirees/{soiree_id}/journal/{version}/image/{sorte}")
def externe_journal_image(soiree_id: int, version: int, sorte: str, request: Request):
    """Les images figées à la clôture (photo apéro, poster, logo, bannière)."""
    _porte_externe(request)
    if sorte not in IMAGES:
        raise HTTPException(404, "Pas d'image.")
    dossier = cfg().data / "journaux" / str(soiree_id) / str(version)
    trouve = next((f for f in dossier.glob(f"{sorte}.*") if f.is_file()), None) if dossier.is_dir() else None
    if trouve is None:
        raise HTTPException(404, "Pas d'image.")
    return FileResponse(trouve, headers={"X-Content-Type-Options": "nosniff"})


# ---------------------------------------------------------------- 1.9 : la photo apéro

@app.put("/api/soirees/{soiree_id}/apero")
async def apero_deposer(soiree_id: int, request: Request):
    """La photo apéro de l'hôte (JPEG, PNG, WebP, HEIC ; 25 Mo au plus) : une par soirée, remplaçable. Une copie JPEG
    réduite devient l'image « apero » (elle remplace le logo sur l'écran d'accueil, la liste, la fiche) ; l'original
    part dans l'album Immich de la soirée, tag « Apéro » (même file que les autres photos)."""
    contenu = await request.body()
    if len(contenu) > PHOTO_MAX:
        raise HTTPException(413, "Photo trop lourde (25 Mo au plus).")
    forme = _format_photo(contenu[:16])
    if not contenu or not forme:
        raise HTTPException(415, "Ce fichier n'est pas une photo (JPEG, PNG, WebP ou HEIC).")
    with base(cfg().data) as cx:
        _soiree(cx, soiree_id)                      # 404 si la soirée n'existe pas
    images = cfg().data / "images"
    images.mkdir(parents=True, exist_ok=True)
    jeton = secrets.token_hex(4)
    brut = images / f".apero-{soiree_id}-{jeton}.{forme[0]}"
    brut.write_bytes(contenu)
    nom = f"soiree-{soiree_id}-apero-{jeton}.jpg"
    ok = await asyncio.to_thread(ecran.vignette, brut, images / nom, 2400)
    if not ok:
        brut.unlink(missing_ok=True)
        raise HTTPException(415, "Cette photo ne se lit pas : essaie en JPEG.")
    envoi = None
    if immich.regle(cfg()):
        dossier = cfg().data / "photos" / str(soiree_id)
        dossier.mkdir(parents=True, exist_ok=True)
        envoi = f"{uuid.uuid4().hex}.{forme[0]}"
        brut.replace(dossier / envoi)
    else:
        brut.unlink(missing_ok=True)
    with base(cfg().data) as cx:
        ancien = _soiree(cx, soiree_id)["apero"]
        cx.execute("UPDATE soiree SET apero=? WHERE id=?", (nom, soiree_id))
        if envoi:
            cx.execute("INSERT INTO photo(soiree_id, participation_id, duo_participation_id, fichier, type, taille, recue_le, apero) "
                       "VALUES(?,0,NULL,?,?,?,?,1)", (soiree_id, envoi, forme[1], len(contenu), maintenant()))
        journal(cx, "photo_apero", str(soiree_id))
        _demander_film(cx, soiree_id)            # 1.39 : la vidéo se refait tout de suite, sur le PC
    if ancien:
        (images / ancien).unlink(missing_ok=True)
    if envoi:
        asyncio.get_running_loop().run_in_executor(None, _envoyer_photos_sans_erreur)
    return {"images": {"apero": nom}}



# ================================================================ porte invité

def _porte(cx, jeton: str):
    """La soirée de ce jeton, comparé en temps constant. Brouillon : le lien existe déjà (« ça commence bientôt »).
    Archivée : la porte est fermée."""
    trouvee = None
    for s in cx.execute("SELECT * FROM soiree WHERE etat<>'archivee'").fetchall():
        if hmac.compare_digest(s["jeton_invite"].encode(), jeton.encode()):
            trouvee = s
    if not jeton or trouvee is None:
        raise HTTPException(404, "Ce lien n'est plus valable.")
    return trouvee


def _moi(cx, s, request: Request, exiger: bool = True):
    """La participation du téléphone qui appelle, reconnue par son jeton personnel (en-tête X-Telephone)."""
    jeton = request.headers.get("x-telephone", "")
    if jeton:
        for p in cx.execute("SELECT * FROM participation WHERE soiree_id=? AND jeton_telephone IS NOT NULL",
                            (s["id"],)).fetchall():
            if hmac.compare_digest(p["jeton_telephone"].encode(), jeton.encode()):
                return p
    if exiger:
        raise HTTPException(403, "Choisis d'abord ton prénom.")
    return None


def _envies(cx, participation_id: int) -> list[int]:
    """1.72 : les chansons que cet invité veut retrouver après la soirée, dans l'ordre de passage."""
    return [r["id"] for r in cx.execute("SELECT c.id FROM envie e JOIN chanson c ON c.id=e.chanson_id WHERE e.participation_id=? ORDER BY c.ordre",
                                        (participation_id,))]


def _ma_copie(cx, s, p, chansons: list[dict]) -> dict:
    notes = {r["chanson_id"]: {"valeur": r["valeur"] / ECHELLE, "commentaire": r["commentaire"], "plus": dire_plus(r["plus"])} for r in
             cx.execute("SELECT chanson_id, valeur, commentaire, plus FROM note WHERE participation_id=?", (p["id"],))}
    prenom = cx.execute("SELECT prenom FROM invite WHERE id=?", (p["invite_id"],)).fetchone()["prenom"]
    return {"id": p["id"], "prenom": prenom, "etat": p["etat"], "classement_main": bool(p["classement_main"]),
            "notes": notes, "classement": _ordre(cx, p, chansons), "envies": _envies(cx, p["id"]),
            "chanson_ajoutee": bool(p["chanson_ajoutee"]),       # 1.18 : bandeau « une chanson a été ajoutée »
            "carte": bool(p["carte_le"])}                         # 1.19 : la photo de sa carte est choisie


@app.get("/invite/{jeton}/api/etat")
def invite_etat(jeton: str, request: Request):
    """Tout ce qu'un téléphone a le droit de savoir. Des autres : le prénom, arrivé ou non, envoyé ou non."""
    with lecture(cfg().data) as cx:          # 1.8 : relu toutes les 3 s par chaque téléphone
        s = _porte(cx, jeton)
        etat = {"nom": s["nom"], "concours": s["concours"], "annee": s["annee"], "emission": s["emission"],
                "etat": s["etat"], "ecran_note": _reglage_auto("ecran_note") or "fusion", "pas_note": PAS_NOTE, "bareme": [12, 10, 8, 7, 6, 5, 4, 3, 2, 1], "images": _images(s),
                "douze": douze_a_l_ecran(s),                                                        # 1.62 : le « 12 » de la ville
                "decor": (s["habillage"] or "") in CLINS or douze_de(s) is not None}      # 1.58 : l'icône « Pourquoi ce décor ? »
        if s["etat"] == "brouillon":
            return etat
        brutes = _chansons(cx, s["id"])
        hors = exclues(s, brutes)           # 1.12 : notre pays, noté et classé, sans points (marque sur le téléphone)
        chansons = [{**{k: c[k] for k in ("id", "ordre", "pays", "code_pays", "artiste", "titre")},
                     "hors_points": c["id"] in hors, "ecoute": liens.ecoute(c)} for c in brutes]
        p = _moi(cx, s, request, exiger=False)
        return {**etat, "chansons": chansons, "chanson_en_cours": s["chanson_en_cours"],
                "invites": [{"id": g["id"], "prenom": g["prenom"], "pris": g["pris"], "envoye": g["etat"] == "envoye",
                             "jury": g["jury"]}           # 1.19 : anneau or (jury) ou argent (public) sur « Qui es-tu ? »
                            for g in _participants(cx, s["id"]) if g["etat"] != "ecarte" and not g["papier"]],
                "moi": _ma_copie(cx, s, p, chansons) if p else None,
                "photos": _photos_compte(cx, s["id"], p["id"] if p else None)}


# 1.58 (demande du propriétaire du 28/12/2026) : sur le téléphone de chaque invité, ce que le décor de la télé doit à la ville qui a reçu
# l'Eurovision (depuis 2010), et les clins d'œil à repérer. Textes de l'appli (app/clins.json), par habillage fourni ; '' : « Cœurs ».
CLINS: dict[str, dict] = json.loads((Path(__file__).parent / "clins.json").read_text(encoding="utf-8"))
CLINS_DU_DEVOILEMENT = {"Le 12", "Fin des votes", "Les votes du public", "Le compte à rebours", "La remontée", "Le vainqueur", "Le podium",
                        "Toute la soirée"}


# ================================================================ 1.74 : paroles, traduction et informations sur l'écran de note
# Choix du propriétaire (31/12/2026) : trois onglets (Ma note, Paroles, Infos) ; sans français connu, l'IA du PC traduit, avant la soirée,
# et l'écran le dit. Les paroles sont protégées : servies aux seuls téléphones de la soirée et à la régie, jamais écrites dans le journal.

PAROLES_PERIODE_S = 300
PAROLES_ECHEC_S = 24 * 3600
PAROLES_DELAI_S = 180
PAROLES_VERROU = threading.Lock()


def _fiches(s: dict, chansons: list[dict]) -> dict[int, dict]:
    """Chanson de la soirée → sa fiche (paroles.fiche). Lecture des copies du NAS seulement : jamais de réseau ici."""
    if not catalogue.famille(s["concours"]):
        return {}
    connues = _paroles().edition(s["annee"]) if catalogue.famille(s["concours"]) == "europe" else []
    if not connues:
        connues = [{**f, "vo": paroles.propre(f["vo"]), "en": paroles.propre(f["en"])} for f in _catalogue().textes(s["concours"], s["annee"])]
    paires = catalogue.associer(chansons, connues, code_de)
    return {c["id"]: paires[c["id"]] for c in chansons if c["id"] in paires and catalogue.meme_chanson(c, paires[c["id"]])}


def _relire_paroles(soiree_id: int) -> None:
    with lecture(cfg().data) as cx:
        s = dict(_soiree(cx, soiree_id))
    f = catalogue.famille(s["concours"])
    if f == "europe":
        _paroles().rafraichir(s["annee"])
    if f and (f == "asie" or not _paroles().edition(s["annee"])):
        _catalogue().rafraichir(catalogue.AU_BESOIN)


def _traductions(cx, fiches) -> dict[str, str]:
    cles = list({paroles.empreinte(f["vo"]) for f in fiches if paroles.a_traduire(f)})
    return {r["empreinte"]: r["texte"] for i in range(0, len(cles), 500) for r in cx.execute(
        f"SELECT empreinte, texte FROM traduction WHERE empreinte IN ({','.join('?' * len(cles[i:i + 500]))})", cles[i:i + 500])}


def _demander_traduction(systeme: str, texte: str) -> str:          # remplacé dans les tests
    c = cfg()
    def sonder(u):
        httpx.get(f"{u}/api/tags", timeout=ia_adresses.CONNEXION_S).raise_for_status()
    url = ia_adresses.Adresses(c.ollama_url, c.ollama_url_secours).choisir(sonder)
    r = httpx.post(f"{url}/api/chat", timeout=httpx.Timeout(PAROLES_DELAI_S, connect=ia_adresses.CONNEXION_S), json={
        "model": c.ollama_modele, "stream": False, "options": {"temperature": 0.2, "num_ctx": 4096},
        "messages": [{"role": "system", "content": systeme}, {"role": "user", "content": texte}]})
    r.raise_for_status()
    return str(r.json().get("message", {}).get("content") or "")


def _soiree_en_cours() -> bool:
    """Une soirée ouverte depuis moins de dix-huit heures : le PC sert à la télé et aux vidéos, il ne traduit pas."""
    limite = (datetime.now().astimezone() - timedelta(hours=18)).isoformat()
    with lecture(cfg().data) as cx:
        lignes = [r["ouverte_le"] for r in cx.execute("SELECT ouverte_le FROM soiree WHERE etat IN ('ouverte', 'devoilement') AND ouverte_le IS NOT NULL")]
    return any(datetime.fromisoformat(x).astimezone() >= datetime.fromisoformat(limite) for x in lignes)


def _a_traduire(toutes: bool):
    """Les fiches sans français, celles des soirées en préparation d'abord, puis (réglage) chaque édition, de la plus récente à 1956."""
    with lecture(cfg().data) as cx:
        prevues = [(dict(s), _chansons(cx, s["id"])) for s in cx.execute("SELECT * FROM soiree WHERE etat='brouillon' ORDER BY id DESC").fetchall()]
    for s, chansons in prevues:
        yield from _fiches(s, chansons).values()
    if toutes:
        for a in _paroles().annees():
            yield from _paroles().edition(a)


def _tour_paroles(budget_s: float = 280, seule: int | None = None) -> dict:
    """Traduit ce qui manque, une chanson à la fois, tant que le PC répond et qu'aucune soirée n'est en cours. Rend {faites, arret}."""
    if not (cfg().ollama_url and cfg().ollama_modele):
        return {"faites": 0, "arret": "sans_ia"}
    if not PAROLES_VERROU.acquire(blocking=False):
        return {"faites": 0, "arret": "deja"}
    faites, debut, echecs, arret = 0, time.monotonic(), ETAT.setdefault("paroles_echecs", {}), "fini"
    try:
        if seule is not None:
            with lecture(cfg().data) as cx:
                fiches = list(_fiches(dict(_soiree(cx, seule)), _chansons(cx, seule)).values())
        else:
            fiches = _a_traduire(bool(_reglage_auto("paroles_toutes")))
        for f in fiches:
            if not paroles.a_traduire(f):
                continue
            k = paroles.empreinte(f["vo"])
            if seule is None and time.monotonic() - echecs.get(k, -PAROLES_ECHEC_S) < PAROLES_ECHEC_S:
                continue
            with lecture(cfg().data) as cx:
                if cx.execute("SELECT 1 FROM traduction WHERE empreinte=?", (k,)).fetchone():
                    continue
            if _soiree_en_cours():
                arret = "soiree"
                break
            if time.monotonic() - debut > budget_s:
                arret = "suite"
                break
            ETAT["paroles_en_cours"] = True
            try:
                texte = paroles.traduire(f, _demander_traduction)
            except ValueError:                                  # réponse trouée, deux fois : cette chanson attendra demain
                echecs[k] = time.monotonic()
                continue
            except (httpx.HTTPError, OSError) as e:             # PC éteint ou trop lent : on n'insiste pas
                arret = "pc"
                logging.getLogger("douze_points").info("Traduction des paroles : IA du PC injoignable (%s)", type(e).__name__)
                break
            with base(cfg().data) as cx:
                cx.execute("INSERT OR REPLACE INTO traduction(empreinte, texte, modele, le) VALUES(?,?,?,?)", (k, texte, cfg().ollama_modele, maintenant()))
            faites += 1
    finally:
        ETAT["paroles_en_cours"], ETAT["paroles_arret"] = False, arret
        PAROLES_VERROU.release()
    return {"faites": faites, "arret": arret}


async def _boucle_paroles() -> None:
    while True:
        await asyncio.sleep(PAROLES_PERIODE_S)
        try:
            await asyncio.to_thread(_preparer_paroles)
        except Exception as e:  # noqa: BLE001 — jamais les paroles n'arrêtent l'appli
            logging.getLogger("douze_points").warning("Paroles : %s", type(e).__name__)


def _preparer_paroles() -> None:
    """Toutes les cinq minutes : relit les textes si besoin (l'archive se surveille elle-même), puis traduit."""
    with lecture(cfg().data) as cx:
        prevues = [r["id"] for r in cx.execute("SELECT id FROM soiree WHERE etat='brouillon'")]
    for i in prevues:
        _relire_paroles(i)
    if _reglage_auto("paroles_toutes"):
        _paroles().rafraichir()
    _tour_paroles()


def _bilan_paroles(cx, fiches) -> dict:
    fiches = [f for f in fiches if f.get("vo")]
    faites = _traductions(cx, fiches)
    return {"paroles": len(fiches), "a_traduire": sum(paroles.a_traduire(f) and paroles.empreinte(f["vo"]) not in faites for f in fiches)}


@app.get("/api/soirees/{soiree_id}/paroles")
def paroles_soiree(soiree_id: int):
    """Où en sont les paroles de cette soirée (des nombres, jamais un texte)."""
    with lecture(cfg().data) as cx:
        s, chansons = dict(_soiree(cx, soiree_id)), _chansons(cx, soiree_id)
        bilan = _bilan_paroles(cx, _fiches(s, chansons).values())
    return {**bilan, "total": len(chansons), "ia": bool(cfg().ollama_url and cfg().ollama_modele),
            "en_cours": bool(ETAT.get("paroles_en_cours")), "arret": ETAT.get("paroles_arret", "")}


@app.post("/api/soirees/{soiree_id}/paroles/traduire")
def paroles_traduire(soiree_id: int):
    """Tout de suite, sans attendre le tour de cinq minutes ; retente aussi les chansons ratées."""
    with lecture(cfg().data) as cx:
        _soiree(cx, soiree_id)
    if not (cfg().ollama_url and cfg().ollama_modele):
        raise HTTPException(409, "L'IA du PC n'est pas réglée.")
    if _soiree_en_cours():
        raise HTTPException(409, "Une soirée est en cours : le PC est réservé à la télé.")
    def faire():
        try:
            _relire_paroles(soiree_id)
            _tour_paroles(budget_s=3600, seule=soiree_id)
        except (HTTPException, sqlite3.Error, KeyError) as e:
            ETAT["paroles_en_cours"] = False
            logging.getLogger("douze_points").info("Paroles non préparées (%s)", type(e).__name__)
    ETAT["paroles_en_cours"], ETAT["paroles_arret"] = True, ""
    _en_fond(faire)
    return {"ok": True}


@app.get("/api/paroles")
def paroles_toutes():
    """Réglages : l'avancement pour toutes les éditions."""
    fiches = [f for a in _paroles().annees() for f in _paroles().edition(a)]
    with lecture(cfg().data) as cx:
        return {**_bilan_paroles(cx, fiches), "ia": bool(cfg().ollama_url and cfg().ollama_modele),
                "en_cours": bool(ETAT.get("paroles_en_cours")), "arret": ETAT.get("paroles_arret", "")}


@app.get("/invite/{jeton}/api/paroles/{chanson_id}")
def invite_paroles(jeton: str, chanson_id: int, request: Request):
    """Pour un téléphone de la soirée : paroles, français et informations d'une chanson. Rien du résultat de l'année."""
    with lecture(cfg().data) as cx:
        s = dict(_porte(cx, jeton))
        if s["etat"] == "brouillon":
            raise HTTPException(409, "La soirée n'a pas commencé.")
        _moi(cx, s, request)
        chanson = next((c for c in _chansons(cx, s["id"]) if c["id"] == chanson_id), None)
        if chanson is None:
            raise HTTPException(404, "Chanson inconnue.")
        f = _fiches(s, [chanson]).get(chanson_id)
        code = code_de(chanson) or (f or {}).get("code", "")
        francais, origine = "", ""
        if f and f["fr"]:
            francais, origine = f["fr"], "depot"
        elif f and paroles.a_traduire(f):
            francais = _traductions(cx, [f]).get(paroles.empreinte(f["vo"]), "")
            origine = "ia" if francais else ""
    europe = catalogue.famille(s["concours"]) == "europe"
    return {"texte": paroles.paires(f["vo"], francais) if f and f["vo"] else [], "francais": origine,
            "langues": [paroles.langue(x) for x in f["langues"]] if f else [],
            "infos": {k: v for k, v in (f["infos"] if f else {}).items() if v},
            "pays": _catalogue().passe(code, s["annee"]) if europe and code else None,
            "ecoute": {k: v["lien"] for k, v in liens.ecoute(chanson).items() if v["sur"]}}


@app.get("/invite/{jeton}/api/decor")
def invite_decor(jeton: str):
    with lecture(cfg().data) as cx:
        s = _porte(cx, jeton)
    if not (d := _explication(s)):
        raise HTTPException(404, "Pas d'explication pour ce décor.")
    return d


def _explication(s) -> dict | None:
    """« Pourquoi ce décor ? », pour le téléphone des invités (1.84.2 : et pour son film), ou None."""
    clins, douze = CLINS.get(s["habillage"] or ""), douze_de(s)
    if not clins and douze:                    # un habillage collé : l'appli ne sait expliquer que le « 12 » (1.62)
        clins = {"ville": "", "annee": None, "hote": "", "lien": "", "clins": []}
    if not clins:
        return None
    nom = (habillages.resolu(s) or {}).get("donnees", {}).get("nom") or "Cœurs"
    # 1.59.1 (demande du propriétaire du 28/12/2026) : rien sur les effets du dévoilement tant qu'il n'est pas fini
    caches = s["etat"] not in FINIES
    montres = [c for c in clins["clins"] if not (caches and c["quand"] in CLINS_DU_DEVOILEMENT)]
    return {"id": s["habillage"] or "", "nom": nom, **clins, "clins": montres, "suite": len(montres) < len(clins["clins"]),
            "douze": {**douze, "pourquoi": (f"Un 12 prêté par {douze['de']}. " if douze.get("de") else "") + _pourquoi_12(douze["id"])} if douze else None}


def _ouverte(s) -> None:
    if s["etat"] != "ouverte":
        raise HTTPException(409, "Les notes sont closes." if s["etat"] != "brouillon" else "La soirée n'a pas commencé.")


@app.post("/invite/{jeton}/api/prenom")
def invite_prenom(jeton: str, request: Request, corps: dict = Body(...)):
    """Un téléphone, un prénom. Tant qu'il n'a rien noté, l'invité peut en changer lui-même."""
    with base(cfg().data) as cx:
        s = _porte(cx, jeton)
        _ouverte(s)
        cible = cx.execute("SELECT * FROM participation WHERE id=? AND soiree_id=?",
                           (int(corps.get("participation_id", 0)), s["id"])).fetchone()
        if not cible:
            raise HTTPException(404, "Prénom inconnu pour cette soirée.")
        if cible["papier"]:          # 1.17
            raise HTTPException(409, "Cet invité note sur une grille papier : l'hôte recopie sa grille.")
        ancien = _moi(cx, s, request, exiger=False)
        if ancien and ancien["id"] == cible["id"]:
            return {"jeton_telephone": ancien["jeton_telephone"]}
        if cible["jeton_telephone"]:
            raise HTTPException(409, "Ce prénom est déjà pris sur un autre téléphone : demande à l'hôte de le libérer.")
        if ancien:
            if cx.execute("SELECT 1 FROM note WHERE participation_id=?", (ancien["id"],)).fetchone():
                raise HTTPException(409, "Tu as déjà noté sous un autre prénom : demande à l'hôte.")
            cx.execute("UPDATE participation SET jeton_telephone=NULL, etat='attendu', arrive_le=NULL, carte_le=NULL WHERE id=?",
                       (ancien["id"],))
        nouveau = secrets.token_urlsafe(24)
        # 1.3.1 : deux téléphones sur le même prénom au même instant : seul le premier l'obtient
        pris = cx.execute("UPDATE participation SET jeton_telephone=?, arrive_le=COALESCE(arrive_le, ?), "
                          "etat=CASE WHEN etat='attendu' THEN 'en_cours' ELSE etat END "
                          "WHERE id=? AND jeton_telephone IS NULL",
                          (nouveau, maintenant(), cible["id"])).rowcount
        if not pris:
            raise HTTPException(409, "Ce prénom est déjà pris sur un autre téléphone : demande à l'hôte de le libérer.")
        return {"jeton_telephone": nouveau}


@app.put("/invite/{jeton}/api/note")
def invite_noter(jeton: str, request: Request, corps: dict = Body(...)):
    """Enregistrée tout de suite : un téléphone qui se verrouille ne perd rien.
    `valeur` de 0 à 20, au pas réglé (1, ½ ou ¼ point) ; `valeur` absente ou nulle : la note est retirée."""
    with base(cfg().data) as cx:
        s = _porte(cx, jeton)
        _ouverte(s)
        p = _moi(cx, s, request)
        chanson = cx.execute("SELECT id FROM chanson WHERE id=? AND soiree_id=?",
                             (int(corps.get("chanson_id", 0)), s["id"])).fetchone()
        if not chanson:
            raise HTTPException(404, "Chanson inconnue.")
        chansons = _chansons(cx, s["id"])
        if corps.get("valeur") is None:
            cx.execute("DELETE FROM note WHERE participation_id=? AND chanson_id=?", (p["id"], chanson["id"]))
            cx.execute("DELETE FROM classement WHERE participation_id=? AND chanson_id=?", (p["id"], chanson["id"]))
        else:
            message = "La note va de 0 à 20, au quart de point."
            try:
                unites = float(corps["valeur"]) * ECHELLE
            except (TypeError, ValueError):
                raise HTTPException(422, message)
            if not math.isfinite(unites) or unites != int(unites) or not 0 <= unites <= 20 * ECHELLE or unites % (PAS_NOTE * ECHELLE):
                raise HTTPException(422, message)

            commentaire = str(corps.get("commentaire") or "").strip()[:COMMENTAIRE_MAX]
            force = lambda: tuple(cx.execute("SELECT valeur, plus IS NOT NULL FROM note WHERE participation_id=? AND chanson_id=?",      # noqa: E731
                                             (p["id"], chanson["id"])).fetchone() or ())
            avant = force()
            cx.execute("INSERT INTO note(participation_id, chanson_id, valeur, commentaire, modifie_le) VALUES(?,?,?,?,?) "
                       "ON CONFLICT(participation_id, chanson_id) DO UPDATE SET valeur=excluded.valeur, "
                       "commentaire=excluded.commentaire, modifie_le=excluded.modifie_le",
                       (p["id"], chanson["id"], int(unites), commentaire, maintenant()))
            if "plus" in corps:             # 1.72 ; absent (grille papier, ancien écran) : le petit plus ne change pas
                cx.execute("UPDATE note SET plus=? WHERE participation_id=? AND chanson_id=?", (lire_plus(corps["plus"]), p["id"], chanson["id"]))
            if p["classement_main"]:        # l'ordre fait à la main ne bouge pas : seule la chanson notée, ou renotée (1.83), s'y range
                if avant != force() and _reglage_auto("ecran_note") == "fusion":          # les écrans d'avant gardent leur règle
                    cx.execute("DELETE FROM classement WHERE participation_id=? AND chanson_id=?", (p["id"], chanson["id"]))
                _ecrire_ordre(cx, p["id"], _ordre(cx, p, chansons))
        _rouvrir(cx, p)
        return {"moi": _ma_copie(cx, s, cx.execute("SELECT * FROM participation WHERE id=?", (p["id"],)).fetchone(), chansons)}


@app.put("/invite/{jeton}/api/envie")
def invite_envie(jeton: str, request: Request, corps: dict = Body(...)):
    """1.72 : ajoute une chanson à sa liste « à télécharger », ou l'en retire. Possible jusqu'à l'archivage : rien à voir avec les votes,
    un classement envoyé reste envoyé."""
    with base(cfg().data) as cx:
        s = _porte(cx, jeton)
        if s["etat"] == "brouillon":
            raise HTTPException(409, "La soirée n'a pas commencé.")
        p = _moi(cx, s, request)
        try:
            chanson = int(corps.get("chanson_id", 0))
        except (TypeError, ValueError):
            chanson = 0
        if not cx.execute("SELECT 1 FROM chanson WHERE id=? AND soiree_id=?", (chanson, s["id"])).fetchone():
            raise HTTPException(404, "Chanson inconnue.")
        if corps.get("voulue"):
            cx.execute("INSERT OR IGNORE INTO envie(participation_id, chanson_id) VALUES(?,?)", (p["id"], chanson))
        else:
            cx.execute("DELETE FROM envie WHERE participation_id=? AND chanson_id=?", (p["id"], chanson))
        return {"envies": _envies(cx, p["id"])}


def _rouvrir(cx, p) -> None:
    """Toucher à une copie envoyée la rouvre : « pas encore renvoyé » jusqu'au nouvel envoi."""
    if p["etat"] == "envoye":
        cx.execute("UPDATE participation SET etat='en_cours', envoye_le=NULL WHERE id=?", (p["id"],))


@app.put("/invite/{jeton}/api/classement")
def invite_classer(jeton: str, request: Request, corps: dict = Body(...)):
    """`ordre` : toutes les chansons notées, dans l'ordre voulu. `auto` : revenir au classement des notes."""
    with base(cfg().data) as cx:
        s = _porte(cx, jeton)
        _ouverte(s)
        p = _moi(cx, s, request)
        chansons = _chansons(cx, s["id"])
        if corps.get("auto"):
            cx.execute("DELETE FROM classement WHERE participation_id=?", (p["id"],))
            cx.execute("UPDATE participation SET classement_main=0 WHERE id=?", (p["id"],))
        else:
            ordre = [int(c) for c in corps.get("ordre") or []]
            if sorted(ordre) != sorted(_notes(cx, p["id"])):
                raise HTTPException(409, "Le classement doit contenir chaque chanson notée, une seule fois.")
            _ecrire_ordre(cx, p["id"], ordre)
            cx.execute("UPDATE participation SET classement_main=1 WHERE id=?", (p["id"],))
        _rouvrir(cx, p)
        return {"moi": _ma_copie(cx, s, cx.execute("SELECT * FROM participation WHERE id=?", (p["id"],)).fetchone(), chansons)}


@app.post("/invite/{jeton}/api/envoyer")
def invite_envoyer(jeton: str, request: Request):
    a_dire = False
    with base(cfg().data) as cx:
        s = _porte(cx, jeton)
        _ouverte(s)
        p = _moi(cx, s, request)
        if not cx.execute("SELECT 1 FROM note WHERE participation_id=?", (p["id"],)).fetchone():
            raise HTTPException(409, "Note au moins une chanson avant d'envoyer.")
        cx.execute("UPDATE participation SET etat='envoye', envoye_le=?, chanson_ajoutee=0 WHERE id=?", (maintenant(), p["id"]))
        restants = cx.execute("SELECT COUNT(*) FROM participation WHERE soiree_id=? AND etat<>'envoye'", (s["id"],)).fetchone()[0]
        if restants == 0 and not s["tous_envoye_le"]:
            cx.execute("UPDATE soiree SET tous_envoye_le=? WHERE id=?", (maintenant(), s["id"]))
            a_dire = not s["test"]
    if a_dire:          # 1.75 : une notification sur le téléphone de l'hôte (même message « rappel » que « Tout est prêt ? » : rien à changer chez HA)
        _maison_dire("rappel", titre="Tout le monde a voté", message=f"{s['nom']} : tous les classements sont là. Tu peux lancer le dévoilement.")
    return {"ok": True, "tous_envoye": restants == 0}


@app.post("/invite/{jeton}/api/modifier")
def invite_reprendre_ses_notes(jeton: str, request: Request):
    with base(cfg().data) as cx:
        s = _porte(cx, jeton)
        _ouverte(s)
        _rouvrir(cx, _moi(cx, s, request))
    return {"ok": True}


@app.get("/invite/{jeton}/image/{sorte}")
def invite_image(jeton: str, sorte: str):
    """Les images de l'évènement, pour le téléphone des invités. Rien d'autre que l'image."""
    with base(cfg().data) as cx:
        s = _porte(cx, jeton)
    return _servir_image(s, sorte)


@app.get("/invite/{jeton}/api/devoilement")
def invite_devoilement(jeton: str, request: Request):
    """Le dévoilement sur le téléphone d'un invité (1.0), au pas où l'hôte l'a mené et pas plus loin : ni les points
    du jury avant leur pas, ni ceux du public d'une chanson pas encore appelée, ni notes ni commentaires.
    Chaque ligne additionne les points de l'invité, ceux du jury et ceux des autres invités (les siens ne sont
    jamais comptés deux fois)."""
    with lecture(cfg().data) as cx:          # 1.8 : relu chaque seconde par chaque téléphone
        s = _porte(cx, jeton)
        if s["etat"] not in ("devoilement", "devoilee"):
            raise HTTPException(409, "Le dévoilement n'a pas commencé.")
        d = _devoilement(cx, s)
        p = _moi(cx, s, request, exiger=False)
    _signaler_lumieres(s, d)                  # 1.15 : les téléphones relisent aussi (télé éteinte : ça suit)
    m = d["marche"]
    moi = next((i for i in d["invites"] if p and i["id"] == p["id"]), None)
    pas = m["fin"] if s["etat"] == "devoilee" else max(0, min(d["pas"], m["fin"]))
    debut = 1 if m["jures"] else 0

    def somme(du_jury: bool, chanson: int, sans_moi: bool = True) -> int:
        return sum(x["points"] for i in d["invites"] if (i["id"] in m["jures"]) == du_jury and not (sans_moi and i is moi)
                   for x in i["points"] if x["chanson"] == chanson)

    ids = [c["id"] for c in d["chansons"]]
    appelees = m["public"][:max(0, min(len(m["public"]), pas - debut))]
    sortie = {
        "etat": s["etat"], "pas": pas, "fin": m["fin"], "avec_jury": bool(m["jures"]), "nb_public": len(m["public"]),
        "chansons": [{k: c[k] for k in ("id", "ordre", "pays", "code_pays", "artiste", "titre", "hors_points")}
                     for c in d["chansons"]],
        "moi": {"prenom": moi["prenom"], "jury": moi["id"] in m["jures"],
                "points": {str(x["chanson"]): x["points"] for x in moi["points"]}} if moi else None,
        "jury": {str(c): somme(True, c) for c in ids} if m["jures"] and pas >= 1 else None,
        "public": [{"chanson": c, "autres": somme(False, c), "total": somme(False, c, sans_moi=False)} for c in appelees],
    }
    sortie["auto"] = d["auto"]
    # 1.11 : « Regardez la télé » pendant le compte à rebours ; 1.41 : puis les mêmes temps que la télé
    sortie.update(d["revelation"])
    if pas >= m["fin"]:
        sortie["classement"] = d["classement"]
        sortie["notre_pays"] = d["notre_pays"]          # 1.12 : « Et notre pays ? », après le podium
    elif pas == m["fin"] - 1 and m["public"]:
        # 1.8 : au dernier vote, le vainqueur du classement (départage d'une égalité au sommet), pour l'animation
        sortie["gagnant"] = d["classement"][0]["chanson"]
    return sortie


@app.get("/invite/{jeton}/api/resultats")
def invite_resultats(jeton: str, request: Request):
    """Fermé tant que le dévoilement n'est pas fini. Avec les vrais votes du concours dès que l'hôte les a saisis.
    1.6 : `jumeaux`, les duos de ce téléphone (son jumeau, et ceux qui l'ont choisi), avec leur photo reçue ou non."""
    with base(cfg().data) as cx:
        s = _porte(cx, jeton)
        if s["etat"] != "devoilee":
            raise HTTPException(409, "Les résultats ne sont pas encore dévoilés.")
        f = _fiche(cx, s)
        p = _moi(cx, s, request, exiger=False)
        j = _jumeaux(cx, s)
        miens = [d for d in j["duos"] if p and p["id"] in (x["id"] for x in d["invites"])] if p else []
        return {**_devoilement(cx, s), "vrais": [{"chanson": c["id"], **c["officiel"], "notre_rang": c["rang"]}
                                                 for c in f["chansons"]],
                "comparaison": f["comparaison"], "affinites": f["affinites"],
                "jumeaux": {"miens": miens, "a_jumeau": bool(p and p["id"] in j["par_invite"])}}


@app.get("/invite/{jeton}/api/notes")
def invite_notes(jeton: str):
    """1.58 (demande du propriétaire du 28/12/2026) : toutes les notes et tous les mots de chacun, pas seulement ses dix pays à
    points, pour les explorer sur les téléphones. Fermé tant que le dévoilement n'est pas fini, comme `resultats`."""
    with lecture(cfg().data) as cx:
        s = _porte(cx, jeton)
        if s["etat"] != "devoilee":
            raise HTTPException(409, "Les notes ne sont pas encore dévoilées.")
        gens: dict[int, dict] = {}
        for r in cx.execute("SELECT p.id, i.prenom, p.jury, n.chanson_id, n.valeur, n.commentaire, n.plus, coalesce(pt.points, 0) points "
                            "FROM participation p JOIN invite i ON i.id=p.invite_id JOIN note n ON n.participation_id=p.id "
                            "LEFT JOIN points pt ON pt.participation_id=p.id AND pt.chanson_id=n.chanson_id "
                            "WHERE p.soiree_id=? ORDER BY i.prenom COLLATE NOCASE, n.valeur DESC, points DESC, n.chanson_id", (s["id"],)):
            g = gens.setdefault(r["id"], {"id": r["id"], "prenom": r["prenom"], "jury": bool(r["jury"]), "notes": []})
            g["notes"].append({"chanson": r["chanson_id"], "note": r["valeur"] / ECHELLE, "points": r["points"],
                               "commentaire": r["commentaire"] or "", "plus": dire_plus(r["plus"])})
        return list(gens.values())


# ================================================================ 1.6 : jumeaux de vote et photos de la soirée
#
# Demande du propriétaire du 19/11/2026 (docs/ajout-1.6.0.md, conseil docs/conseil-1.6.0.md) : une fois le classement figé,
# chaque invité a son jumeau de vote (l'invité dont les notes ressemblent le plus aux siennes) ; la télé montre tous les
# duos après le podium, chaque téléphone propose d'« immortaliser » ses duos. Une icône photo sur les téléphones, de
# l'ouverture à l'archivage. Toutes les photos partent dans un album Immich « AAAA-MM-JJ titre », créé par l'appli.
# Le téléphone envoie au NAS (gardé dans /data/photos) ; le NAS envoie à Immich, étape par étape, et réessaie toutes
# les 10 minutes. Les invités ne voient jamais les photos des autres dans l'appli.

PHOTO_MAX = 25 * 1024 * 1024
PHOTOS_PAR_INVITE = 150                 # plafond par invité et par soirée
TACHE_IMMICH, PERIODE_IMMICH = "envoi-immich", 600
TAG_SOIREE, TAG_DUO, TAG_APERO = "Douze points", "Jumeaux de vote", "Apéro"
TAG_DEVOILEMENT = "Dévoilement"             # 1.72
TAG_FILM = "Ouverture"                       # 1.29 : le film de l'ouverture, dans l'album de la soirée
TAG_ARRIVEE = "Arrivée"                 # 1.19 : la photo prise à l'arrivée (Gazette peut la reprendre)
MARQUES_HEIF = (b"heic", b"heix", b"heim", b"heis", b"hevc", b"hevx", b"heif", b"mif1", b"msf1")
_VERROU_IMMICH = threading.Lock()       # un seul envoi à la fois : jamais deux albums pour une soirée


def _format_photo(debut: bytes):
    """JPEG, PNG, WebP ou HEIC/HEIF (iPhone), reconnus à leurs premiers octets."""
    if debut[4:8] == b"ftyp" and debut[8:12] in MARQUES_HEIF:
        return "heic", "image/heic"
    return _format_image(debut)


def _jumeaux(cx, s) -> dict:
    """Jumeaux et duos d'une soirée, sur les notes des invités retenus au dévoilement (ceux qui ont des points).
    Rend {"duos": [{"cle", "invites": [{id, prenom}], "reciproques", "tranche", "photos"}], "par_invite": {id: jumeau}}.
    Jamais de note ni d'écart chiffré : la tranche seule (conseil du 19/11/2026)."""
    ids = [r["participation_id"] for r in cx.execute(
        "SELECT DISTINCT participation_id FROM points WHERE soiree_id=?", (s["id"],))]
    js = jumeaux({p: _notes(cx, p) for p in ids})
    prenoms = {r["id"]: r["prenom"] for r in cx.execute(
        "SELECT p.id, i.prenom FROM participation p JOIN invite i ON i.id=p.invite_id WHERE p.soiree_id=?", (s["id"],))}
    photos: dict[tuple[int, int], int] = defaultdict(int)
    vignettes: dict[tuple[int, int], int] = {}             # 1.8 : le dernier selfie du duo qui a sa vignette d'écran
    for r in cx.execute("SELECT id, participation_id, duo_participation_id, ecran FROM photo WHERE soiree_id=? "
                        "AND duo_participation_id IS NOT NULL ORDER BY id", (s["id"],)):
        cle = tuple(sorted((r["participation_id"], r["duo_participation_id"])))
        photos[cle] += 1
        if r["ecran"]:
            vignettes[cle] = r["id"]
    sortie = []
    for d in duos(js):
        a, b = d["invites"]
        sortie.append({"cle": f"{min(a, b)}-{max(a, b)}", "invites": [{"id": x, "prenom": prenoms.get(x, "?")} for x in (a, b)],
                       "reciproques": d["reciproques"], "tranche": d["tranche"], "photos": photos[(min(a, b), max(a, b))],
                       "photo": vignettes.get((min(a, b), max(a, b)))})
    return {"duos": sortie, "par_invite": {g: v["jumeau"] for g, v in js.items()}}


def _photos_compte(cx, soiree_id: int, participation_id: int | None) -> dict:
    """Ce que voit un téléphone : l'icône est-elle là, combien de photos ce soir, combien des siennes. Jamais d'image."""
    n = cx.execute("SELECT COUNT(*), SUM(participation_id=?) FROM photo WHERE soiree_id=? AND apero=0 AND arrivee=0",
                   (participation_id or -1, soiree_id)).fetchone()
    return {"actives": immich.regle(cfg()), "soiree": n[0] or 0, "miennes": int(n[1] or 0), "plafond": PHOTOS_PAR_INVITE}


def _nom_album(s) -> str:
    """« 2027-05-15 Eurovision Vienne 2027, finale » : la date de la soirée, sinon le jour de son ouverture."""
    jour = (s["date"] or s["ouverte_le"] or s["cree_le"] or maintenant())[:10]
    return f"{jour} {s['nom']}".strip()


def _lien_album(album: str | None) -> str:
    """Lien de l'album pour l'hôte (adresse d'Immich lue dans l'annuaire de l'Anneau, tuile « Immich »)."""
    if not album:
        return ""
    racine = ANNUAIRE.adresse("Immich", prive=True)
    return f"{racine}/albums/{album}" if racine.startswith(("http://", "https://")) else ""


def _description(cx, s, ph) -> str:
    if ph["apero"]:                       # 1.9 : la photo apéro de l'hôte
        return f"Douze points – {s['nom']} – photo apéro"
    prenom = lambda pid: (cx.execute("SELECT i.prenom FROM participation p JOIN invite i ON i.id=p.invite_id "
                                     "WHERE p.id=?", (pid,)).fetchone() or {"prenom": "?"})["prenom"]
    if ph["arrivee"]:                     # 1.19 : la photo de la carte, prise à l'arrivée
        return f"Douze points – {s['nom']} – arrivée de {prenom(ph['participation_id'])}"
    if ph["duo_participation_id"]:
        j = _jumeaux(cx, s)
        cle = "-".join(str(x) for x in sorted((ph["participation_id"], ph["duo_participation_id"])))
        duo = next((d for d in j["duos"] if d["cle"] == cle), None)
        tranche = f" ({duo['tranche'].lower()})" if duo else ""
        return (f"Douze points – {s['nom']} – jumeaux de vote : {prenom(ph['participation_id'])} et "
                f"{prenom(ph['duo_participation_id'])}{tranche}")
    return f"Douze points – {s['nom']} – photo de {prenom(ph['participation_id'])}"


async def _recevoir_photo(request: Request, soiree_id: int, vide_permis: bool = False):
    """La photo envoyée par un téléphone, écrite sur le disque au fil de la réception (le serveur ne se fige pas).
    Rend (dossier, nom du fichier, (extension, type), taille) ; (dossier, None, None, 0) si le corps est vide et que
    c'est permis (1.19 : arrivée avec la photo de l'album)."""
    dossier = cfg().data / "photos" / str(soiree_id)
    dossier.mkdir(parents=True, exist_ok=True)
    provisoire = dossier / f".{uuid.uuid4().hex}.part"
    taille, debut = 0, b""
    try:
        with open(provisoire, "wb") as f:
            async for morceau in request.stream():
                taille += len(morceau)
                if taille > PHOTO_MAX:
                    raise HTTPException(413, "Photo trop lourde (25 Mo au plus).")
                if len(debut) < 16:
                    debut += morceau[:16 - len(debut)]
                f.write(morceau)
        if not taille and vide_permis:
            provisoire.unlink(missing_ok=True)
            return dossier, None, None, 0
        forme = _format_photo(debut)
        if not taille or not forme:
            raise HTTPException(415, "Ce fichier n'est pas une photo (JPEG, PNG, WebP ou HEIC).")
        nom = f"{uuid.uuid4().hex}.{forme[0]}"
        provisoire.rename(dossier / nom)
    except BaseException:
        provisoire.unlink(missing_ok=True)
        raise
    return dossier, nom, forme, taille


@app.put("/invite/{jeton}/api/arrivee")
async def invite_arrivee(jeton: str, request: Request):
    """1.19 : l'invité a choisi la photo de sa carte. Corps vide : la photo de l'album (le portrait d'Immich relié à
    carnet). Corps = une photo prise sur le téléphone (JPEG, PNG, WebP, HEIC ; 25 Mo au plus) : elle devient la photo
    de sa carte pour cette soirée (vignette gardée pour la télé) et part dans l'album Immich de la soirée avec le tag
    « Arrivée » (gardée et renvoyée si Immich ne répond pas ; jamais envoyée si Immich n'est pas réglé).
    Marque l'invité « arrivé » : c'est ce qui fait sortir sa carte du sachet sur l'écran du QR code."""
    with base(cfg().data) as cx:
        s = _porte(cx, jeton)
        if s["etat"] not in ("brouillon", "ouverte"):
            raise HTTPException(409, "La soirée est passée au dévoilement.")
        p = _moi(cx, s, request)
    dossier, nom, forme, taille = await _recevoir_photo(request, s["id"], vide_permis=True)
    nom_ecran = None
    if nom:
        nom_ecran = f"{nom.rsplit('.', 1)[0]}.ecran.jpg"
        if not await asyncio.to_thread(ecran.vignette, dossier / nom, dossier / nom_ecran):
            (dossier / nom).unlink(missing_ok=True)
            raise HTTPException(415, "Cette photo ne se lit pas : reprends-la.")
    try:
        with base(cfg().data) as cx:
            if nom:
                cx.execute("INSERT INTO photo(soiree_id, participation_id, fichier, type, taille, recue_le, ecran, arrivee) "
                           "VALUES(?,?,?,?,?,?,?,1)", (s["id"], p["id"], nom, forme[1], taille, maintenant(), nom_ecran))
            cx.execute("UPDATE participation SET carte_le=? WHERE id=?", (maintenant(), p["id"]))
            journal(cx, "arrivee", str(s["id"]), {"participation": p["id"], "photo": "prise" if nom else "album"})
    except BaseException:
        if nom:
            (dossier / nom).unlink(missing_ok=True)
            (dossier / nom_ecran).unlink(missing_ok=True)
        raise
    if nom:
        asyncio.get_running_loop().run_in_executor(None, _envoyer_photos_sans_erreur)
        _film_en_fond(s["id"])            # 1.69.1 : sa photo entre dans la vidéo tout de suite, pas à la fin avec toutes les autres
    return {"ok": True, "photo": "prise" if nom else "album"}


@app.get("/invite/{jeton}/api/portrait/{participation_id}")
def invite_portrait(jeton: str, participation_id: int):
    """1.19 : la photo d'un invité sur « Qui es-tu ? » (choix du propriétaire du 05/12/2026 : les téléphones de la soirée voient
    les photos de tous les invités ; le lien des invités ne marche que sur le Wi-Fi de la maison). La photo prise à
    l'arrivée si elle existe, sinon le portrait d'Immich relié à carnet ; 404 : l'initiale."""
    with lecture(cfg().data) as cx:
        s = _porte(cx, jeton)
        if s["etat"] not in ("brouillon", "ouverte", "devoilee"):          # 1.72 : aussi en explorant les notes, une fois tout dévoilé
            raise HTTPException(404, "Pas de portrait.")
    return _reponse_portrait(s["id"], participation_id)


@app.put("/invite/{jeton}/api/photo")
async def invite_photo(jeton: str, request: Request):
    """Une photo de la soirée, corps brut (JPEG, PNG, WebP, HEIC ; 25 Mo au plus). En-tête facultatif `X-Duo` :
    l'identifiant de l'autre invité du duo (après le dévoilement, seulement pour un de ses duos).
    La photo est écrite sur le disque au fil de la réception (le serveur ne se fige pas), puis enregistrée, puis
    envoyée à Immich en fond. Rend le compte des photos, jamais rien des autres."""
    if not immich.regle(cfg()):
        raise HTTPException(409, "Les photos ne sont pas réglées sur cette installation.")
    duo_brut = request.headers.get("x-duo", "").strip()
    with base(cfg().data) as cx:
        s = _porte(cx, jeton)
        if s["etat"] == "brouillon":
            raise HTTPException(409, "La soirée n'a pas commencé.")
        p = _moi(cx, s, request)
        if cx.execute("SELECT COUNT(*) FROM photo WHERE soiree_id=? AND participation_id=?",
                      (s["id"], p["id"])).fetchone()[0] >= PHOTOS_PAR_INVITE:
            raise HTTPException(429, f"{PHOTOS_PAR_INVITE} photos, c'est le maximum par invité pour une soirée.")
        duo = None
        if duo_brut:
            if s["etat"] != "devoilee" or not duo_brut.isdigit():
                raise HTTPException(422, "Ce duo n'existe pas.")
            duo = int(duo_brut)
            par = _jumeaux(cx, s)["par_invite"]
            if duo == p["id"] or not (par.get(p["id"]) == duo or par.get(duo) == p["id"]):
                raise HTTPException(422, "Ce duo n'existe pas.")
    dossier, nom, forme, taille = await _recevoir_photo(request, s["id"])
    # 1.8 : un selfie de duo gagne sa vignette d'écran (JPEG réduit) pour la télé
    nom_ecran = None
    if duo and await asyncio.to_thread(ecran.vignette, dossier / nom, dossier / f"{nom.rsplit('.', 1)[0]}.ecran.jpg"):
        nom_ecran = f"{nom.rsplit('.', 1)[0]}.ecran.jpg"
    try:
        with base(cfg().data) as cx:
            cx.execute("INSERT INTO photo(soiree_id, participation_id, duo_participation_id, fichier, type, taille, "
                       "recue_le, ecran) VALUES(?,?,?,?,?,?,?,?)",
                       (s["id"], p["id"], duo, nom, forme[1], taille, maintenant(), nom_ecran))
            journal(cx, "photo_recue", str(s["id"]), {"duo": bool(duo), "taille": taille})
            compte = _photos_compte(cx, s["id"], p["id"])
    except BaseException:
        (dossier / nom).unlink(missing_ok=True)
        if nom_ecran:
            (dossier / nom_ecran).unlink(missing_ok=True)
        raise
    asyncio.get_running_loop().run_in_executor(None, _envoyer_photos_sans_erreur)
    return {"ok": True, "photos": compte}


def _etape(cx, ph, colonne: str, valeur=1) -> None:
    cx.execute(f"UPDATE photo SET {colonne}=? WHERE id=?", (valeur, ph["id"]))


PAS_UN_TEST = "soiree_id NOT IN (SELECT id FROM soiree WHERE test=1)"      # 1.49 : les photos d'un test restent ici


def envoyer_photos() -> dict:
    """Envoie à Immich les photos pas encore arrivées, étape par étape (image, album, description, tags), en reprenant
    à l'étape où chacune s'était arrêtée. S'arrête au premier Immich injoignable (nouvel essai au prochain tour).
    Rend {"envoyees", "en_attente", "erreur"}."""
    if not immich.regle(cfg()):
        return {"envoyees": 0, "en_attente": 0, "erreur": "Immich pas réglé"}
    with _VERROU_IMMICH:
        envoyees, erreur = 0, ""
        with base(cfg().data) as cx:
            ids = [r["id"] for r in cx.execute(f"SELECT id FROM photo WHERE envoyee_le IS NULL AND {PAS_UN_TEST} ORDER BY id")]
        for pid in ids:
            try:
                _envoyer_une(pid)
                envoyees += 1
            except (httpx.HTTPError, OSError) as e:
                erreur = f"Immich injoignable ({type(e).__name__})"
            except immich.ImmichErreur as e:
                erreur = str(e)
            if erreur:
                with base(cfg().data) as cx:
                    cx.execute("UPDATE photo SET essais=essais+1, erreur=? WHERE id=?", (erreur[:200], pid))
                    journal(cx, "photo_en_attente", str(pid))
                break
        # 1.29 : les films de l'ouverture des soirées clôturées, après les photos
        if not erreur:
            with base(cfg().data) as cx:
                films = [(r["soiree_id"], t) for t in ("film_immich", "video_immich")
                         for r in cx.execute(f"SELECT soiree_id FROM {t} WHERE envoye_le IS NULL AND {PAS_UN_TEST}")]
            for sid, table in films:
                try:
                    _envoyer_film(sid, table)
                except (httpx.HTTPError, OSError) as e:
                    erreur = f"Immich injoignable ({type(e).__name__})"
                except immich.ImmichErreur as e:
                    erreur = str(e)
                if erreur:
                    with base(cfg().data) as cx:
                        cx.execute(f"UPDATE {table} SET essais=essais+1, erreur=? WHERE soiree_id=?", (erreur[:200], sid))
                    break
        with base(cfg().data) as cx:
            attente = (cx.execute(f"SELECT COUNT(*) FROM photo WHERE envoyee_le IS NULL AND {PAS_UN_TEST}").fetchone()[0]
                       + sum(cx.execute(f"SELECT COUNT(*) FROM {t} WHERE envoye_le IS NULL AND {PAS_UN_TEST}").fetchone()[0] for t in ("film_immich", "video_immich")))
    return {"envoyees": envoyees, "en_attente": attente, "erreur": erreur}


def _envoyer_une(photo_id: int) -> None:
    c = cfg()
    with base(c.data) as cx:
        ph = cx.execute("SELECT * FROM photo WHERE id=?", (photo_id,)).fetchone()
        s = _soiree(cx, ph["soiree_id"])
        if s["test"]:
            return
        description = _description(cx, s, ph)
    chemin = c.data / "photos" / str(ph["soiree_id"]) / ph["fichier"]
    asset = ph["immich_id"]
    if not asset:
        asset, _ = immich.envoyer_image(c, chemin, ph["type"], ph["recue_le"])
        with base(c.data) as cx:          # enregistré tout de suite : un nouvel essai ne renvoie pas l'image
            _etape(cx, ph, "immich_id", asset)
    if not ph["dans_album"]:
        with base(c.data) as cx:
            album = cx.execute("SELECT immich_album FROM soiree WHERE id=?", (ph["soiree_id"],)).fetchone()["immich_album"]
        if not album or not immich.ajouter_album(c, album, [asset]):
            album = immich.creer_album(c, _nom_album(s), [asset])
            with base(c.data) as cx:
                cx.execute("UPDATE soiree SET immich_album=? WHERE id=?", (album, ph["soiree_id"]))
                journal(cx, "album_cree", str(ph["soiree_id"]))
        with base(c.data) as cx:
            _etape(cx, ph, "dans_album")
    if not ph["decrite"]:
        immich.decrire(c, asset, description)
        with base(c.data) as cx:
            _etape(cx, ph, "decrite")
    if not ph["taguee"]:
        immich.taguer(c, TAG_SOIREE, [asset])
        if ph["duo_participation_id"]:
            immich.taguer(c, TAG_DUO, [asset])
        if ph["apero"]:
            immich.taguer(c, TAG_APERO, [asset])
        if ph["arrivee"]:
            immich.taguer(c, TAG_ARRIVEE, [asset])
        with base(c.data) as cx:
            _etape(cx, ph, "taguee")
    with base(c.data) as cx:
        cx.execute("UPDATE photo SET envoyee_le=?, erreur='' WHERE id=?", (maintenant(), ph["id"]))
    chemin.unlink(missing_ok=True)       # Immich l'a : la copie du NAS n'est plus utile


def _envoyer_photos_sans_erreur() -> None:
    try:
        with maison.TACHES.tour(TACHE_IMMICH):
            r = envoyer_photos()
            if r["erreur"] and r["en_attente"]:
                raise RuntimeError(r["erreur"])
    except Exception as e:  # noqa: BLE001 — l'envoi en fond ne fait jamais tomber une demande
        logging.getLogger("douze-points").warning("Envoi vers Immich : %s", e)


async def _boucle_immich() -> None:
    await asyncio.to_thread(_envoyer_photos_sans_erreur)    # au démarrage : ce qui attendait avant l'arrêt
    while True:
        await asyncio.sleep(PERIODE_IMMICH)
        await asyncio.to_thread(_envoyer_photos_sans_erreur)


def nettoyer_photos() -> None:
    """Au démarrage : fichiers sans ligne (arrêt en pleine réception) effacés ; lignes en attente sans fichier
    (et jamais envoyées) retirées."""
    c = cfg()
    racine = c.data / "photos"
    if not racine.is_dir():
        return
    with base(c.data) as cx:
        connus = set()
        for r in cx.execute("SELECT soiree_id, fichier, ecran FROM photo"):
            connus.add((str(r["soiree_id"]), r["fichier"]))
            if r["ecran"]:                                   # 1.8 : vignette d'écran d'un selfie de duo
                connus.add((str(r["soiree_id"]), r["ecran"]))
        for dossier in racine.iterdir():
            if not dossier.is_dir():
                continue
            for f in dossier.iterdir():
                if f.name.startswith(".") or (dossier.name, f.name) not in connus:
                    f.unlink(missing_ok=True)
        for r in cx.execute("SELECT id, soiree_id, fichier, immich_id FROM photo WHERE envoyee_le IS NULL").fetchall():
            if not r["immich_id"] and not (racine / str(r["soiree_id"]) / r["fichier"]).is_file():
                cx.execute("DELETE FROM photo WHERE id=?", (r["id"],))
                journal(cx, "photo_perdue", str(r["id"]))


@app.get("/api/soirees/{soiree_id}/photos/{photo_id}")
def photo_ecran(soiree_id: int, photo_id: int):
    """1.8 : la vignette d'écran d'un selfie de duo, pour la télé (mot de passe commun). Seulement les selfies de duo,
    jamais les autres photos de la soirée."""
    with lecture(cfg().data) as cx:
        r = cx.execute("SELECT ecran FROM photo WHERE id=? AND soiree_id=? AND duo_participation_id IS NOT NULL",
                       (photo_id, soiree_id)).fetchone()
    chemin = cfg().data / "photos" / str(soiree_id) / r["ecran"] if r and r["ecran"] else None
    if chemin is None or not chemin.is_file():
        raise HTTPException(404, "Pas de photo à montrer.")
    return FileResponse(chemin, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})


def _effacer_vignettes(cx, soiree_id: int) -> None:
    """1.8 : à l'archivage, les vignettes d'écran des selfies de duo sont effacées (les originaux sont dans Immich)."""
    for r in cx.execute("SELECT id, ecran FROM photo WHERE soiree_id=? AND ecran IS NOT NULL", (soiree_id,)).fetchall():
        (cfg().data / "photos" / str(soiree_id) / r["ecran"]).unlink(missing_ok=True)
        cx.execute("UPDATE photo SET ecran=NULL WHERE id=?", (r["id"],))


@app.get("/api/soirees/{soiree_id}/jumeaux")
def jumeaux_regie(soiree_id: int):
    """L'écran « Jumeaux de vote » de la télé (après le podium) et la fiche : tous les duos, leur photo reçue ou non,
    et où en sont les photos de la soirée."""
    with lecture(cfg().data) as cx:          # 1.8 : relu par la télé
        s = _soiree_devoilee(cx, soiree_id)
        j = _jumeaux(cx, s)
        n = cx.execute("SELECT COUNT(*), SUM(envoyee_le IS NOT NULL), MAX(erreur) FROM photo WHERE soiree_id=?",
                       (soiree_id,)).fetchone()
        sans = [r["prenom"] for r in cx.execute(
            "SELECT DISTINCT i.prenom FROM points pt JOIN participation p ON p.id=pt.participation_id "
            "JOIN invite i ON i.id=p.invite_id WHERE pt.soiree_id=?", (soiree_id,))
            if r["prenom"] not in {x["prenom"] for d in j["duos"] for x in d["invites"]}]
        return {"duos": j["duos"], "sans_jumeau": sans,
                "photos": {"actives": immich.regle(cfg()) and not s["test"], "possibles": immich.regle(cfg()), "total": n[0] or 0, "dans_immich": int(n[1] or 0),
                           "erreur": n[2] or ""},
                "album": {"nom": _nom_album(s), "id": s["immich_album"] or "", "lien": _lien_album(s["immich_album"])}}


@app.post("/api/photos/envoyer")
def photos_envoyer():
    """Régie : « Renvoyer maintenant » les photos en attente."""
    return envoyer_photos()


# ================================================================ 1.20 : écran télé et télécommande
#
# Choix du propriétaire (06/12/2026, dossier douze-points-1.20.0-dossier.md, arbitrages d'Ultron) : l'image de la soirée part
# d'un « écran télé » (`#/tele`, ouvert sur le PC et recopié sur la télé) ; l'hôte le pilote depuis la télécommande de
# son téléphone, qui montre un aperçu miniature (`#/tele?apercu=1`, strictement passif : aucune écriture, aucun son).
# Un seul écran télé pour toute l'appli, état en mémoire (un seul processus uvicorn) : au redémarrage, « veille ».
# Le dernier écran allumé gagne : l'ancien se tait (« Écran repris ailleurs »). « Connecté » = un écran allumé (clic
# « Allumer l'écran télé », qui débloque le son) a lu l'état il y a moins de TELE_VU_S secondes.
# Les pas du dévoilement ne passent pas par ici : la télécommande appelle POST …/pas, que l'écran télé relit déjà.
# Une soirée démarrée (ouverture, ou démarrage rejoué) est annoncée à Home Assistant (message « soiree » du contrat 1,
# sur le webhook des lumières) : douze_points_lumieres.yaml v1.5 met en pause la garde HDMI 4 du salon jusqu'à 6 h.

ECRANS_TELE = ("veille", "eteint", "projecteurs", "accueil", "devoilement", "preparation", "emission",
               "controle")   # 1.46 : preparation et emission ; 1.48 : l'essai du salon avant la soirée
# l'état de la soirée que demande chaque écran (veille : aucune soirée)
ETATS_DE_L_ECRAN = {"eteint": ("brouillon", "ouverte"), "projecteurs": ("ouverte",),
                    "accueil": ("brouillon", "ouverte"), "devoilement": ("devoilement",),
                    "preparation": ("ouverte",), "emission": ("ouverte",), "controle": ("brouillon",)}
ACTIONS_TELE = ("allumer", "afficher", "demarrer", "rejouer", "devoiler", "jumeaux",
                "ouverture")       # 1.21 : sauter une étape de l'ouverture « tout le monde est là », ou toute la séquence
TELE_VU_S = 5.0            # sans lecture d'un écran allumé depuis ce temps : « Aucun écran télé »
horloge_tele = time.monotonic   # Ultron (phase 4) : insensible au recalage de l'horloge du NAS ; remplacée dans les tests
PROJECTEURS_S = 3.0        # l'ouverture dure 2,6 s (lib/Ouverture.svelte) : ensuite l'écran télé passe à l'accueil


def _tele() -> dict:
    """L'écran télé. 1.46 : gardé en base (Ultron, 24/12/2026) : le serveur redémarré en pleine soirée retrouve l'écran,
    sa version (qui ne recule jamais) et l'onglet allumé."""
    if "tele" not in ETAT:
        with lecture(cfg().data) as cx:
            r = cx.execute("SELECT * FROM tele WHERE id=1").fetchone()
        ETAT.setdefault("tele", {"soiree_id": r["soiree_id"] if r else None, "ecran": r["ecran"] if r else "veille",
                                 "depuis": horloge_tele(), "version": r["version"] if r else 0,
                                 "maitre": r["maitre"] if r else None, "vu": float("-inf"), "verrou": threading.Lock(),
                                 "joue": float("-inf"), "regard": float("-inf"), "vue": None, "vue_le": float("-inf")})
    return ETAT["tele"]


def _tele_garder(t: dict) -> None:
    with base(cfg().data) as cx:
        cx.execute("INSERT INTO tele(id, soiree_id, ecran, version, maitre) VALUES(1,?,?,?,?) ON CONFLICT(id) DO UPDATE SET "
                   "soiree_id=excluded.soiree_id, ecran=excluded.ecran, version=excluded.version, maitre=excluded.maitre",
                   (t["soiree_id"], t["ecran"], t["version"], t["maitre"]))


def _tele_changer(t: dict, ecran: str, soiree_id: int | None) -> None:
    t.update(ecran=ecran, soiree_id=soiree_id, depuis=horloge_tele(), version=t["version"] + 1)
    _tele_garder(t)


def _tele_etat(onglet: str = "") -> dict:
    """L'état lu par l'écran télé et la télécommande. Les projecteurs passent seuls à l'accueil au bout de
    PROJECTEURS_S (aucun aller-retour de l'écran, rien de bloqué si l'écran est absent). Ultron (phase 4, constat 3) :
    l'écran est recalé sur la soirée : passée au dévoilement (par la régie, écran pas vu), il passe au dévoilement ;
    tout autre désaccord (soirée supprimée, archivée…) le renvoie en veille. `onglet` (l'écran télé allumé) note sa
    lecture : une écriture dans un GET, voulue. La base est lue avant de prendre le verrou (constat 5)."""
    t = _tele()
    if onglet and onglet == t["maitre"]:       # 1.46 : vu avant de faire avancer le déroulé (il attend un écran)
        with t["verrou"]:
            t["vu"] = horloge_tele()
    if t["soiree_id"] is not None:
        t["essai"] = None                      # 1.75 : une soirée arrive à la télé : l'essai d'une émission s'efface
        _deroule_avancer(t["soiree_id"])
        _controle_avancer()
    soiree_id = t["soiree_id"]
    etat_soiree = habillage = None
    if soiree_id is not None:
        with lecture(cfg().data) as cx:
            r = cx.execute("SELECT * FROM soiree WHERE id=?", (soiree_id,)).fetchone()
            habillage, douze = (_habillage(r, cx), douze_a_l_ecran(r)) if r else (None, None)
        etat_soiree = r["etat"] if r else None
    maintenant_s = horloge_tele()
    with t["verrou"]:
        if t["soiree_id"] is not None and t["soiree_id"] == soiree_id:
            if t["ecran"] == "projecteurs" and maintenant_s - t["depuis"] >= PROJECTEURS_S:
                t.update(ecran="accueil", depuis=t["depuis"] + PROJECTEURS_S)   # même version : pas d'animation rejouée
            if etat_soiree not in ETATS_DE_L_ECRAN.get(t["ecran"], ()):
                if etat_soiree == "devoilement" and t["ecran"] in ("eteint", "projecteurs", "accueil", "preparation", "emission"):
                    _tele_changer(t, "devoilement", soiree_id)
                elif not (t["ecran"] == "devoilement" and etat_soiree == "devoilee"):   # le podium, puis les jumeaux
                    _tele_changer(t, "veille", None)
        etat = {"soiree_id": t["soiree_id"], "ecran": t["ecran"], "version": t["version"],
                "ecoule_ms": int((maintenant_s - t["depuis"]) * 1000),
                "connecte": t["maitre"] is not None and maintenant_s - t["vu"] < TELE_VU_S}
        if onglet:
            etat["maitre"] = onglet == t["maitre"]
    etat["habillage"] = habillage if etat["soiree_id"] is not None else None            # 1.51
    m = horloge_tele()
    essai = t.get("essai")
    etat["essai"] = {"emission": essai["emission"], "version": essai["version"]} if essai and m - essai["depuis"] < ESSAI_EMISSION_S else None      # 1.75
    etat["regarde"] = m - t["regard"] < REGARD_S                                        # 1.62
    etat["vue"] = int(t["vue_le"] * 10) if t["vue"] is not None and m - t["vue_le"] < VUE_S else 0
    etat["douze"] = douze if etat["soiree_id"] is not None else None                    # 1.62 : le « 12 » de la ville
    # 1.21 : l'ouverture de la soirée affichée (étape annoncée par l'écran qui la joue, sauts de la télécommande)
    etat["ouverture"] = _etat_ouverture(etat["soiree_id"]) if etat["soiree_id"] is not None else None
    etat["controle"] = _controle_public(soiree_id) if etat["ecran"] == "controle" else None                            # 1.48
    etat["deroule"] = _deroule_public(etat["soiree_id"]) if etat["soiree_id"] is not None and etat_soiree else None    # 1.46
    return etat


@app.get("/api/tele")
def tele_lire(onglet: str = "", joue: bool = False, regarde: bool = False):
    t = _tele()
    etat = _tele_etat(onglet[:64])
    with t["verrou"]:
        if joue and etat.get("maitre"):          # 1.62 : une animation lourde est à l'écran : le tournage du film s'efface
            t["joue"] = horloge_tele()
        if regarde:                              # la télécommande est ouverte : la télé envoie ce qu'elle montre
            t["regard"] = horloge_tele()
    return etat


# 1.62 (remarque du propriétaire du 29/12/2026) : avec un décor en 3D, la télécommande montrait les écrans habituels, pas ceux de la télé.
# La télé envoie donc une petite image de sa scène, seulement quand une télécommande est ouverte ; en mémoire, jamais sur le disque.
VUE_S, REGARD_S, VUE_MAX = 6.0, 8.0, 300_000


@app.post("/api/tele/vue")
async def tele_vue_deposer(request: Request, onglet: str = ""):
    t, brut = _tele(), b""
    if onglet[:64] != t["maitre"]:
        raise HTTPException(409, "Un autre écran télé a été allumé.")
    async for morceau in request.stream():
        brut += morceau
        if len(brut) > VUE_MAX:
            raise HTTPException(413, "Image trop lourde.")
    if not brut.startswith(b"\xff\xd8\xff"):
        raise HTTPException(422, "Une image JPEG est attendue.")
    with t["verrou"]:
        t.update(vue=brut, vue_le=horloge_tele())
    return {"ok": True}


@app.get("/api/tele/vue")
def tele_vue_lire():
    t = _tele()
    if t["vue"] is None or horloge_tele() - t["vue_le"] > VUE_S:
        raise HTTPException(404, "Pas d'image de la télé.")
    return Response(t["vue"], media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@app.post("/api/tele")
def tele_route(request: Request, corps: dict = Body(...)):
    # 1.47 : la session de l'écran ne pilote pas la soirée, elle s'inscrit seulement
    if corps.get("action") != "allumer" and not ETAT["sessions"].connecte(request.cookies):
        raise HTTPException(403, "Cet écran ne pilote pas la soirée.")
    return tele_commande(corps)


def tele_commande(corps: dict):
    """Une commande de la télécommande (ou de l'écran télé : `allumer`). Refuse un écran qui ne va pas avec l'état de
    la soirée (Ultron, constat 9) ; `demarrer` et `devoiler` passent par les fonctions des boutons de la régie."""
    action = str(corps.get("action") or "")
    if action not in ACTIONS_TELE:
        raise HTTPException(422, "Commande inconnue.")
    t = _tele()
    if action == "allumer":
        onglet = str(corps.get("onglet") or "")[:64]
        if not onglet:
            raise HTTPException(422, "Onglet manquant.")
        with t["verrou"]:
            t.update(maitre=onglet, vu=horloge_tele())
            _tele_garder(t)
        # Ultron (phase 4, constat 1) : la recopie Miracast commence juste après ce clic (Windows + K), avant
        # « Démarrer » : la garde HDMI 4 est mise en pause dès maintenant, pour la soirée qu'il va montrer
        # (1.45 : pas les lampes : l'écran n'est pas encore sur la télé)
        _signaler_soiree(t["soiree_id"] or 0, lumieres_salon=False)
        return _tele_etat(onglet)
    try:
        soiree_id = int(corps.get("soiree_id") or 0)
    except (TypeError, ValueError):
        raise HTTPException(422, "Soirée inconnue.")
    ecran = str(corps.get("ecran") or "")
    if action == "afficher" and ecran == "veille":
        with t["verrou"]:
            _tele_changer(t, "veille", None)
        return _tele_etat()
    with lecture(cfg().data) as cx:
        etat_soiree = _soiree(cx, soiree_id)["etat"]           # 404 si elle n'existe pas
    if action == "afficher":
        if ecran not in ECRANS_TELE:
            raise HTTPException(422, "Écran inconnu.")
        if etat_soiree not in ETATS_DE_L_ECRAN[ecran]:
            raise HTTPException(409, "Cet écran ne va pas avec l'état de la soirée.")
    elif action == "rejouer":
        ecran = "eteint"
        if etat_soiree not in ETATS_DE_L_ECRAN[ecran]:
            raise HTTPException(409, "La soirée n'est plus avant son dévoilement.")
    elif action == "demarrer":
        if etat_soiree == "brouillon":
            soiree_ouvrir(soiree_id)           # ouvre, journalise et prévient Home Assistant (409 si incomplète)
        elif etat_soiree == "ouverte":
            _signaler_soiree(soiree_id)        # démarrage rejoué : la pause de la garde repart
        else:
            raise HTTPException(409, "La soirée n'est plus avant son dévoilement.")
        ecran = "projecteurs"
    elif action == "devoiler":
        if etat_soiree != "devoilement":       # déjà lancé (double appui, régie) : l'écran passe quand même au dévoilement
            devoiler(soiree_id, {"forcer": bool(corps.get("forcer")), "mode": str(corps.get("mode") or "auto")})
        ecran = "devoilement"
    elif action == "ouverture":
        geste = str(corps.get("geste") or "")
        if geste not in OUVERTURE_GESTES:
            raise HTTPException(422, "Geste inconnu.")
        if geste == "rejouer":                 # l'écran télé voit une nouvelle version à l'étape « generique » et la joue
            if not ouverture_lancer(soiree_id, {"rejouer": True})["lancer"]:
                raise HTTPException(409, "La soirée n'est plus avant son dévoilement.")
            if etat_soiree == "ouverte":       # 1.46 : rejouée depuis « Dépannage », même pendant l'émission
                _deroule_poser(soiree_id, "ouverture")
            return _tele_etat()
        o = _ouverture(soiree_id)
        with o["verrou"]:
            if o["etape"] == "fini":
                raise HTTPException(409, "Aucune ouverture en cours.")
            o.update(saut=o["saut"] + 1, geste=geste)
        return _tele_etat()
    elif action == "jumeaux":
        if t["soiree_id"] not in (None, soiree_id):
            raise HTTPException(409, "La télé montre une autre soirée.")
        terminer(soiree_id)                    # l'écran télé voit la soirée dévoilée et passe aux jumeaux de vote
        return _tele_etat()
    with t["verrou"]:
        _tele_changer(t, ecran, soiree_id)
    return _tele_etat()


def _en_fond(fonction) -> None:                # remplacé dans les tests (appel direct)
    threading.Thread(target=fonction, name="ha-soiree", daemon=True).start()


def _signaler_soiree(soiree_id: int, lumieres_salon: bool = True) -> None:
    """1.20 : « une soirée démarre » au webhook de Home Assistant (contrat 1, phase « soiree »), hors de la route et
    sans jamais la casser. Envoyé même si « Lumières du salon » est non (pause de la garde HDMI 4) ; 1.45 : `lumieres` dit si
    le salon peut passer en synchro avec l'écran (espace Hue « TV »)."""
    url = str(_reglage_auto("ha_webhook") or "")
    if not url:
        return
    charge = {"type": "douze_points", "contrat": lumieres.CONTRAT, "phase": "soiree", "soiree": soiree_id,
              "lumieres": lumieres_salon and bool(_reglage_auto("lumieres_salon"))}

    def envoyer():
        try:
            code = LUMIERES.poster(url, charge)
            if code >= 300:                     # webhook absent (404), etc. : jamais l'adresse dans le journal
                logging.getLogger("douze_points").warning("Home Assistant : « soirée démarrée » refusée (%s)", code)
        except Exception:                       # Home Assistant éteint : la soirée continue
            logging.getLogger("douze_points").warning("Home Assistant : « soirée démarrée » non reçue")
    _en_fond(envoyer)


# ================================================================ 1.46 : le déroulé de la soirée (la frise en cinq étapes)
#
# Dossier douze-points-2.0.0-soiree-dossier.md (24/12/2026, Conseil et Ultron). Partie 1 : tout se fait à la main, sans
# programme sur le PC ni réponse de Home Assistant. La phase est en base (app/deroule.py) ; elle avance seule quand un écran
# télé la lit (décompte, mode d'emploi), sinon par les boutons. Chaque geste porte la version qu'il a vue (`vu`) : un double
# appui ou une deuxième télécommande en retard est refusé (409), jamais joué deux fois.

DEPART_S = 30.0            # tout le monde est là : le temps de s'asseoir avant le générique (choix du propriétaire)
MODE_PLUS_S = 30.0         # 1.58 : le mode d'emploi attend le film qui se finit, ce temps-là au plus (choix du propriétaire, 28/12/2026)
DEROULE_VERROU = threading.RLock()
ACTIONS_DEROULE = ("lancer", "continuer", "attendre", "maintenant", "passer", "devoiler", "annuler", "partir", "fin", "aller",
                   "rester", "tele", "relancer", "reculer", "etape")
BASCULE_S = 10.0           # « On passe à la télé » : le temps de lire (ou de toucher « Rester ici »)
SALON_ATTENTE_S = 60.0     # Home Assistant attend la recopie 45 s : au-delà, il est muet
APPLIS_EMISSION = ("france•tv", "CANAL+", "Plex")        # noms exacts dans l'Apple TV (relevés le 24/12/2026 ; Plex : déjà ouvert ainsi par Home Assistant)


# ---------------------------------------------------------------- partie 2 : le salon suit les étapes (contrat 3)
# Un ordre part au webhook de Home Assistant (douze_points_lumieres.yaml v3.0) avec une date de péremption et une adresse de
# réponse à usage unique. La réponse dit si la recopie est à la télé. Sans webhook, sans réponse ou sur un refus, rien ne
# bloque : la frise garde son bouton pour continuer à la main.

def _salon_demander(soiree_id: int, quoi: str, essai: int = 1) -> None:
    url = str(_reglage_auto("ha_webhook") or "")
    salons = ETAT.setdefault("salon", {})
    if not url:
        salons.pop(soiree_id, None)
        return
    jeton = secrets.token_urlsafe(24)
    salons[soiree_id] = {"quoi": quoi, "etat": "attente", "depuis": horloge(), "jeton": jeton, "essai": essai}
    with lecture(cfg().data) as cx:
        appli = _soiree(cx, soiree_id)["appli_emission"] or APPLIS_EMISSION[0]
    try:
        base_url = adresse().rstrip("/")
    except Exception:                       # noqa: BLE001 — Anneau injoignable : Home Assistant agit, sans pouvoir répondre
        base_url = ""
    charge = {"type": "douze_points", "contrat": lumieres.CONTRAT_SALON, "soiree": soiree_id, "salon": quoi, "appli": appli,
              "lumieres": bool(_reglage_auto("lumieres_salon")), "expire": round(horloge() + SALON_ATTENTE_S, 1),
              "retour": f"{base_url}/ha/salon/{jeton}" if base_url else ""}

    def envoyer():
        try:
            recu = LUMIERES.poster(url, charge) < 300
        except Exception:                   # noqa: BLE001 — éteint : jamais l'adresse dans le journal
            recu = False
        d = salons.get(soiree_id)
        if not recu and d and d["jeton"] == jeton:
            d.update(etat="muet")
            logging.getLogger("douze_points").warning("Home Assistant : étape « %s » non reçue", quoi)
    _en_fond(envoyer)


def _maison_dire(quoi: str, **plus) -> bool:
    """1.48 : un message à Home Assistant hors des étapes, sans réponse attendue : « reveil » (le PC, par le paquet Wake-on-LAN
    de l'Anneau) et « rappel » (une notification). Paquet douze_points_lumieres.yaml v3.2 ; un plus ancien l'ignore."""
    url = str(_reglage_auto("ha_webhook") or "")
    if not url:
        return False
    charge = {"type": "douze_points", "contrat": lumieres.CONTRAT_SALON, "salon": quoi, "expire": round(horloge() + SALON_ATTENTE_S, 1), **plus}

    def envoyer():
        try:
            recu = LUMIERES.poster(url, charge) < 300
        except Exception:                   # noqa: BLE001 — éteint : jamais l'adresse dans le journal
            recu = False
        if not recu:
            logging.getLogger("douze_points").warning("Home Assistant : « %s » non reçu", quoi)
    _en_fond(envoyer)
    return True


def _salon_etat(soiree_id: int) -> dict | None:
    """Où en est le dernier ordre : attente, pret, refus (la recopie n'est pas là) ou muet ; None : pas de Home Assistant."""
    d = ETAT.get("salon", {}).get(soiree_id)
    if not d:
        return None
    muet = d["etat"] == "attente" and horloge() - d["depuis"] > SALON_ATTENTE_S
    return {"quoi": d["quoi"], "etat": "muet" if muet else d["etat"]}


@app.post("/ha/salon/{jeton}")
def salon_repond(jeton: str, corps: dict = Body(default={})):
    """La réponse de Home Assistant. Usage unique ; celle d'un ordre remplacé depuis est refusée."""
    for soiree_id, d in ETAT.get("salon", {}).items():
        if d["etat"] == "attente" and hmac.compare_digest(d["jeton"].encode(), jeton.encode()):
            ok = corps.get("ok") is True
            if not ok and d["quoi"] in ("lancement", "preparation") and d["essai"] == 1 and _pc().present():
                # la recopie n'est pas arrivée (Apple TV qui se réveillait) : le PC recommence une fois
                _pc_recopier()
                _salon_demander(soiree_id, d["quoi"], essai=2)
                return {"ok": True}
            d.update(etat="pret" if ok else "refus")
            if d["quoi"] == "fin" or (ok and d["quoi"] == "emission"):       # l'émission est à la télé : le PC se libère
                _pc().ordonner("couper")
            _deroule_avancer(soiree_id)
            _controle_avancer()
            return {"ok": True}
    raise HTTPException(404, "Rien n'attend cette réponse.")


# ---------------------------------------------------------------- partie 3 : le programme du PC (app/pc.py)

def _pc() -> pc.Poste:
    return ETAT.setdefault("pc", pc.Poste(lambda: horloge()))


def _pc_empreinte() -> str:
    with lecture(cfg().data) as cx:
        r = cx.execute("SELECT empreinte FROM pc WHERE id=1").fetchone()
    return r["empreinte"] if r else ""


def _pc_public() -> dict:
    return _pc().public(bool(_pc_empreinte()))


def _pc_recopier() -> None:
    """L'écran et AirParrot ; 1.48 : PC endormi, Home Assistant le réveille et l'ordre repart dès qu'il répond (pc_tour)."""
    p = _pc()
    if _pc_empreinte() and not p.present() and not p.se_reveille() and _maison_dire("reveil"):
        p.reveil_le = horloge()
    p.ordonner("recopier")


# ---------------------------------------------------------------- 1.48 : « Tout est prêt ? », l'essai du salon avant la soirée
# Le même chemin que la vraie soirée, sans l'ouvrir : le PC (réveillé s'il dort), l'écran, la recopie et les lampes, le son
# (réponse sur le téléphone), puis l'appli de l'émission et le salon remis comme avant. En mémoire : redémarré, on recommence.

CONTROLE_ECRAN_S = 75.0
CONTROLE_SON_S = 180.0


def _controle_public(soiree_id: int) -> dict | None:
    c = ETAT.get("controle")
    if not c or c["soiree_id"] != soiree_id:
        return None
    return {k: c[k] for k in ("etape", "pc", "ecran", "recopie", "son", "appli", "fini_le")}


def _controle_passer(c: dict, etape: str) -> None:
    c.update(etape=etape, depuis=horloge())
    soiree_id = c["soiree_id"]
    if etape == "recopie":
        t = _tele()
        with t["verrou"]:
            _tele_changer(t, "controle", soiree_id)
        _pc().ordonner("recopier")
        _salon_demander(soiree_id, "lancement")
    elif etape == "appli":
        _salon_demander(soiree_id, "fin")
    elif etape == "fini":
        c["fini_le"] = maintenant()
        ETAT.get("salon", {}).pop(soiree_id, None)
        t = _tele()
        with t["verrou"]:
            if t["ecran"] == "controle":
                _tele_changer(t, "veille", None)


def _controle_avancer() -> None:
    with DEROULE_VERROU:
        c = ETAT.get("controle")
        if not c or c["etape"] == "fini":
            return
        soiree_id, age, p = c["soiree_id"], horloge() - c["depuis"], _pc()
        salon = _salon_etat(soiree_id)
        if c["etape"] == "pc":
            pret = p.present() and not p.dit.get("verrouille")
            if pret or not p.se_reveille():
                c["pc"] = "ok" if pret else "verrouille" if p.present() else "echec"
                _controle_passer(c, "recopie")
        elif c["etape"] == "recopie":
            if _ecran_present(soiree_id):
                c["ecran"] = "ok"
            if salon and salon["etat"] == "attente":
                return
            if salon:
                c["recopie"] = "ok" if salon["etat"] == "pret" else salon["etat"]
            if c["ecran"] != "ok":
                if age < CONTROLE_ECRAN_S:
                    return
                c["ecran"] = "echec"
            c["recopie"] = c["recopie"] or "sans"
            if c["ecran"] == "ok":
                _controle_passer(c, "son")
            else:
                c["son"] = "sans"
                _controle_passer(c, "appli")
        elif c["etape"] == "son":
            if not c["son"] and age >= CONTROLE_SON_S:
                c["son"] = "echec"
            if c["son"]:
                _controle_passer(c, "appli")
        elif c["etape"] == "appli" and (not salon or salon["etat"] != "attente"):
            c["appli"] = "sans" if not salon else "ok" if salon["etat"] == "pret" else salon["etat"]
            if not salon:
                _pc().ordonner("couper")
            _controle_passer(c, "fini")


@app.get("/api/soirees/{soiree_id}/controle")
def controle_lire(soiree_id: int):
    _controle_avancer()
    return {"controle": _controle_public(soiree_id), "pc": _pc_public()}


@app.post("/api/soirees/{soiree_id}/controle")
def controle_commande(soiree_id: int, corps: dict = Body(...)):
    action = str(corps.get("action") or "")
    with DEROULE_VERROU:
        c = ETAT.get("controle")
        if action == "lancer":
            if _deroule_ligne(soiree_id)["phase"] != "programmation":
                raise HTTPException(409, "La soirée est déjà lancée : l'essai se fait avant.")
            p = _pc()
            c = ETAT["controle"] = {"soiree_id": soiree_id, "etape": "pc", "depuis": horloge(), "pc": "", "ecran": "", "recopie": "",
                                    "son": "", "appli": "", "fini_le": None}
            if not _pc_empreinte():
                c["pc"] = "sans"
                _controle_passer(c, "recopie")
            elif not p.present() and _maison_dire("reveil"):
                p.reveil_le = horloge()
        elif action in ("son_ok", "son_non"):
            if not c or c["soiree_id"] != soiree_id or c["etape"] != "son":
                raise HTTPException(409, "L'essai n'en est pas au son.")
            c["son"] = "ok" if action == "son_ok" else "echec"
        elif action == "arreter":
            if c and c["soiree_id"] == soiree_id and c["etape"] != "fini":
                if c["etape"] != "pc":          # le salon a bougé : il revient comme avant
                    _controle_passer(c, "appli")
                else:
                    ETAT.pop("controle", None)
        else:
            raise HTTPException(422, "Geste inconnu.")
        _controle_avancer()
    return {"controle": _controle_public(soiree_id), "pc": _pc_public()}


RAPPEL_MIN = 60


def _rappeler(a: datetime | None = None) -> int:
    """Une heure avant une soirée pas encore lancée : une notification sur le téléphone (par Home Assistant), une seule fois."""
    a = a or datetime.now()
    envoyes = 0
    with lecture(cfg().data) as cx:
        lignes = cx.execute("SELECT id, nom, date, heure, rappel_pour FROM soiree WHERE etat='brouillon' AND test=0 AND date=? AND heure IS NOT NULL",
                            (a.date().isoformat(),)).fetchall()
    for s in lignes:
        pour = f"{s['date']} {s['heure']}"
        reste = (datetime.fromisoformat(pour) - a).total_seconds() / 60
        if 0 < reste <= RAPPEL_MIN and s["rappel_pour"] != pour and _maison_dire(
                "rappel", titre="Tout est prêt ?", message=f"{s['nom']} commence à {s['heure'].replace(':', ' h ')} : essaie le PC, "
                "la télé, le son et les lampes dans Douze points."):
            with base(cfg().data) as cx:
                cx.execute("UPDATE soiree SET rappel_pour=? WHERE id=?", (pour, s["id"]))
            envoyes += 1
    return envoyes


JOUR_H = 11


def _annoncer_jour(a: datetime | None = None) -> int:
    """1.58 (demande du propriétaire du 28/12/2026) : le jour d'une soirée, à 11 h, « jour » part à Home Assistant, une seule fois par date :
    Comptoir ouvre alors sa carte des invités. NAS éteint à 11 h : dès qu'il revient, dans la journée."""
    a = a or datetime.now()
    if a.hour < JOUR_H:
        return 0
    jour, dits = a.date().isoformat(), 0
    with lecture(cfg().data) as cx:
        lignes = cx.execute("SELECT id FROM soiree WHERE etat IN ('brouillon', 'ouverte') AND test=0 AND date=? AND coalesce(jour_dit, '')<>?",
                            (jour, jour)).fetchall()
    for s in lignes:
        if _maison_dire("jour"):
            with base(cfg().data) as cx:
                cx.execute("UPDATE soiree SET jour_dit=? WHERE id=?", (jour, s["id"]))
            dits += 1
    return dits


async def _boucle_rappels() -> None:
    while True:
        await asyncio.sleep(60)
        try:
            await asyncio.to_thread(_rappeler)
            await asyncio.to_thread(_annoncer_jour)
        except Exception as e:  # noqa: BLE001 — jamais un rappel n'arrête l'appli
            logging.getLogger("douze-points").warning("Rappel : %s", type(e).__name__)


@app.get("/api/pc")
def pc_lire():
    return _pc_public()


@app.post("/api/pc/programme")
def pc_programme():
    """Fabrique le programme avec une clé neuve ; l'ancien PC, s'il y en avait un, ne vaut plus."""
    try:
        cle = secrets.token_urlsafe(32)
        fichier = pc.programme(adresse(), cle)
    except Exception:                       # noqa: BLE001 — Anneau injoignable, ou adresse inattendue
        raise HTTPException(503, "L'adresse de Douze points n'est pas lisible dans l'Anneau : réessaie plus tard.")
    with base(cfg().data) as cx:
        cx.execute("INSERT INTO pc(id, empreinte, cree_le) VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET "
                   "empreinte=excluded.empreinte, cree_le=excluded.cree_le", (pc.empreinte(cle), horloge()))
    ETAT.pop("pc", None)
    return Response(fichier, media_type="application/octet-stream",
                    headers={"Content-Disposition": 'attachment; filename="douze-points-pc.cmd"', "Cache-Control": "no-store"})


@app.delete("/api/pc")
def pc_oublier():
    with base(cfg().data) as cx:
        cx.execute("DELETE FROM pc")
    ETAT.pop("pc", None)
    return _pc_public()


@app.post("/api/pc/essai")
def pc_essai(corps: dict = Body(...)):
    """« Essayer » (Réglages) et « Dépannage » : un ordre à la main."""
    quoi = str(corps.get("ordre") or "")
    if quoi not in pc.ORDRES:
        raise HTTPException(422, "Ordre inconnu.")
    if not _pc_public()["present"]:
        raise HTTPException(409, "Le programme du PC ne répond pas.")
    _pc().ordonner(quoi)
    return _pc_public()


def _soiree_en_route() -> bool:
    t = _tele()
    if t["soiree_id"] is None:
        return False
    try:
        return _deroule_ligne(t["soiree_id"])["phase"] not in ("programmation", "conclusion")
    except HTTPException:
        return False


@app.post("/ha/pc")
def pc_tour(request: Request, corps: dict = Body(default={})):
    attendu = _pc_empreinte()
    if not attendu or not hmac.compare_digest(attendu, pc.empreinte(request.headers.get("x-jeton-pc") or "")):
        raise HTTPException(404, "Introuvable.")
    # le PC ne se met pas en veille tant que la soirée est à l'écran ou à la télé
    rendu = _pc().tour(corps, _soiree_en_route() or (ETAT.get("controle") or {"etape": "fini"})["etape"] != "fini")
    if _pc().a_refaire():                   # 1.48 : réveillé trop tard pour son ordre : il repart, et le salon avec lui
        for soiree_id, d in list(ETAT.get("salon", {}).items()):
            phase = _deroule_ligne(soiree_id)["phase"]
            if (phase, d["quoi"]) in (("preparation", "lancement"), ("preparation_devoilement", "preparation")) and d["etat"] != "pret":
                _pc_recopier()
                _salon_demander(soiree_id, d["quoi"])
    _controle_avancer()
    return rendu


@app.get("/ha/pc/ecran/{billet}")
def pc_ecran(request: Request, billet: str):
    if not _pc().depenser(billet):
        raise HTTPException(404, "Ce lien a déjà servi : relance l'écran depuis le téléphone.")
    r = RedirectResponse("/?ecran=auto#/tele", status_code=303)
    r.set_cookie(auth.COOKIE_ECRAN, ETAT["sessions"].creer_ecran(), max_age=auth.DUREE_ECRAN, httponly=True, samesite="lax",
                 secure=auth.en_https(request))
    return r


@app.get("/api/habillages")
def habillages_liste(donnees: bool = False):
    with lecture(cfg().data) as cx:
        prises = {r["habillage"] for r in cx.execute("SELECT DISTINCT habillage FROM soiree WHERE habillage IS NOT NULL AND test=0 "
                                                     "AND etat IN ('brouillon', 'ouverte')")}
        # 1.82 (demande du propriétaire du 01/01/2027) : les soirées qui l'ont choisi, toutes années, sans les soirées test, la plus récente d'abord
        par = {}
        for r in cx.execute("SELECT id, nom, habillage, emission, annee, concours FROM soiree WHERE habillage IS NOT NULL AND test=0 ORDER BY annee DESC, id DESC"):
            par.setdefault(r["habillage"], []).append({k: r[k] for k in ("id", "nom", "emission", "annee", "concours")})
        return {"habillages": [{**h, "prise": h["id"] in prises, "soirees": par.get(h["id"], [])} for h in habillages.liste(cx, donnees)], "lieux": habillages.lieux()}


# ---- 1.53 (demande du propriétaire du 26/12/2026) : « Voir animé » montre tous les écrans, avec une soirée inventée (app/visite.py)
def _visite(emission: str = "finale", entier: bool = False, habillage: str = "", douze: dict | None = None) -> dict:
    """La soirée inventée de la visite, calculée comme une vraie (mêmes points, même marche) ; rien n'est lu ni écrit en base.
    1.77 : `entier` : le dévoilement aux temps de la vraie musique de l'émission, et la durée de ses sons.
    1.84.2 : `douze` : le « 12 » de tous ses écrans, et du film du mode d'emploi ; None : celui de chaque décor."""
    chansons = [{"id": k, "ordre": k, "pays": p, "code_pays": CODES_PAYS.get(cle_pays(p), ""), "artiste": f"Artiste {k}", "titre": f"Chanson {k}", "statut": statut,
                 "officiel_jury": None, "officiel_public": None, "officiel_rang": None, "officiel_qualifie": None, "hors_points": 0,
                 "lien_youtube": None, "lien_spotify": None, "lien_apple": None}
                for k, (p, statut) in enumerate(visite.PAYS, 1)]
    hors = {c["id"] for c in chansons if code_de(c) == (notre_pays() or "FR")}
    chansons, passage, notes = _avec_marque(chansons, hors), {c["id"]: c["ordre"] for c in chansons}, visite.notes()
    points = {i: points_du_classement(classement_par_notes(n, passage), hors) for i, n in notes.items()}
    invites = [{"id": i, "prenom": p, "jury": j, "notees": len(chansons), "envoye": True,
                "points": [{"chanson": c, "points": pts, "note": notes[i][c] / ECHELLE, "commentaire": ""} for c, pts in sorted(points[i].items(), key=lambda x: x[1])]}
               for i, (p, j) in enumerate(visite.INVITES, 1)]
    images = {**{sorte: None for sorte in IMAGES}, "logo_plaque": ""}
    d = {"mode": "jury", "pas": 0, "forcee": False, "images": images, "habillage": None, "douze": douze, "chansons": chansons, "invites": invites, "etat": "devoilement",
         "classement": classement_groupe([c["id"] for c in chansons if c["id"] not in hors], points, notes, passage), "notre_pays": _notre_pays_bilan(chansons, hors, notes)}
    d["marche"] = _marche(d)
    rep = reperes_devoilement(emission) if entier else visite.REPERES
    d["revelation"] = {"compte_ms": int(COMPTE_REBOURS * 1000), "entree_ms": rep["remontee"] - rep["revelation"] - int(COMPTE_REBOURS * 1000),
                       "remontee_ms": rep["victoire"] - rep["remontee"]}
    d["podium_ms"], d["auto"], d["emission"] = (rep["fin"] - rep["podium"] if entier else visite.PODIUM_MS), None, emission
    d["musique_fin"] = _fin_musique(emission) if entier else None
    d["film"] = None                                       # 1.70 : pas de vidéo dans la visite
    d["bords"] = {"debuts": _debuts(d["marche"], rep), "reperes": rep, "drapeaux": {c["id"]: lumieres.drapeau(code_de(c)) for c in chansons}}
    gens = [{"id": i["id"], "prenom": i["prenom"], "jury": i["jury"], "etat": "attendu", "arrive": False} for i in invites]
    prenoms = {g["id"]: g["prenom"] for g in gens}
    paires = [{"cle": f"{min(x['invites'])}-{max(x['invites'])}", "invites": [{"id": k, "prenom": prenoms[k]} for k in x["invites"]], "reciproques": x["reciproques"],
               "tranche": x["tranche"], "photos": 0, "photo": None} for x in duos(jumeaux(notes))]
    chez_moi, pays = {"lat": 46.0, "lon": 2.0, "precision": "ville"}, _pays_de_la_soiree(chansons)
    return {"soiree": {"id": visite.SOIREE, "nom": "Finale de démonstration", "concours": "Eurovision", "annee": 2027, "emission": emission, "ville": "", "pays_hote": "AT", "etat": "ouverte",
                       "images": images, "habillage": None, "douze": douze, "test": True, "lien": "visite", "chansons": chansons, "participants": gens},
            "devoilement": d,
            "jumeaux": {"duos": paires, "sans_jumeau": [], "photos": {"actives": False, "possibles": True, "total": 0, "dans_immich": 0, "erreur": ""}, "album": {}},
            "ouverture": {**_medias_ouverture(), "soiree_id": visite.SOIREE, "nom": "Finale de démonstration", "essai": True, "douze": douze, "notre_pays": notre_pays() or "FR", "pays": pays, "hote": None,
                          "logo": "", "apero": "", "logo_plaque": "", "titre_lignes": ["Finale", "de démonstration"],
                          "invites": [{**g, "lieu": None, "portrait": ""} for g in gens], "groupes": [], "sans_lieu": [], "chez_moi": chez_moi,
                          # la visite montre l'hymne, sans son ni vidéo : c'est lui qui porte l'habillage
                          "generique": {"present": False, "version": 0, "nom": "generique"}, "son_carte": False, "tuiles": "", "ouverture_style": "hymne",
                          "hymne": {"present": True, "version": 0, "decalage_ms": 0, "reperes": None, "police": 0}, "film": None},
            # 1.75 : « Montrer l'application » (avec le son) : l'hymne, les vidéos et les repères de la vraie musique de cette émission
            "son": {"hymne": _medias_ouverture(emission)["hymne"], "hymne_nom": _nom_son("hymne", emission), "reperes": reperes_devoilement(emission),
                    "durees": {n: _duree_fichier(f) for n in ("attente", "chant", "hymne") if (f := _son_de(n, emission))} if entier else {},
                    "sachet": json.loads(_calage("ouverture_reperes", "ouverture", emission) or "null"),
                    "videos": {de: {"nom": nom, "version": v[1]} for de in ("mode_emploi", "generique")
                               for nom in (_mode_emploi_de(emission, habillage, (), douze and douze["id"]) if de == "mode_emploi" else _nom_video(de, emission),)
                               if (v := _film_pret(nom, douze and douze["id"]))}          # 1.84.1
                    | ({"avant": a} if (a := _avant_devoilement(emission, habillage)) else {})}}


@app.get("/api/visite")
def visite_lire(emission: str = "", entier: bool = False, habillage: str = ""):
    """Avec `emission` (« Essayer », « Montrer l'application ») : le « 12 » de sa prochaine soirée, comme elle le montrera dans cet habillage.
    Sans elle (« Voir animé », Les décors) : celui de chaque décor."""
    s = _prochaine(emission)
    s = {"concours": "Eurovision", "annee": 0, "ville": "", "pays_hote": "", "etat": "ouverte", "douze_choix": None, **(dict(s) if s else {}), "habillage": habillage, "habillage_fige": None}
    douze = douze_de(s) if s["annee"] else None
    return {**_visite(emission if emission in LIBELLES else "finale", entier, habillage, douze), "decor": _explication(s), "ecran_note": _reglage_auto("ecran_note") or "fusion"}


@app.get("/api/visite/cartes")
def visite_cartes():
    """1.53.1 (demande du propriétaire du 27/12/2026) : les photos autour des prénoms, dans « Voir animé » : de vraies photos du tag des
    réglages, tirées au hasard et partagées entre les invités inventés. Sans photo, l'écran en dessine ; `message` dit pourquoi."""
    tag_nom, vide = str(_reglage_auto("hymne_tag") or "").strip(), lambda m: JSONResponse({"cartes": {}, "message": m}, headers=AUCUN_CACHE)
    if not tag_nom:
        return vide("Aucun tag réglé (Habillage › Sons communs).")
    if not immich.regle(cfg()):
        return vide("Immich n'est pas relié.")
    try:
        tag = immich.tag_id(cfg(), tag_nom)
        if not tag:
            return vide(f"Le tag « {tag_nom} » n'existe pas dans Immich.")
        ids = immich.au_hasard(cfg(), None, tag, CARTES_PAR_INVITE * len(visite.INVITES))
    except (immich.ImmichErreur, httpx.HTTPError) as e:
        logging.getLogger("douze-points").info("Photos de la visite : %s", type(e).__name__)
        return vide("Immich ne répond pas.")
    if not ids:
        return vide(f"Aucune photo avec le tag « {tag_nom} ».")
    for a in ids:
        _autoriser_vignette(a)
    n = len(visite.INVITES)                # peu de photos : chacun en a, quitte à revoir la même chez un autre
    parts = [[ids[(i * CARTES_PAR_INVITE + j) % len(ids)] for j in range(min(CARTES_PAR_INVITE, len(ids)))] for i in range(n)]
    return JSONResponse({"cartes": {str(i + 1): [f"/api/ouverture/vignettes/{a}" for a in p] for i, p in enumerate(parts)}, "message": ""}, headers=AUCUN_CACHE)


@app.post("/api/habillages/prompt")
def habillage_prompt(corps: dict = Body(...)):
    """Le texte à coller dans une IA qui cherche sur le web. L'appli, elle, n'appelle ni YouTube ni une IA."""
    with lecture(cfg().data) as cx:
        depart = habillages.trouver(cx, str(corps.get("depart") or ""))
    return {"prompt": habillages.prompt(str(corps.get("demande") or ""), depart)}


def _lire_habillage(corps: dict):
    texte = str(corps.get("texte") or "")
    d, pourquoi = habillages.extraire(texte)
    erreurs = [pourquoi] if pourquoi else habillages.controler(d)
    return texte, d, erreurs


@app.post("/api/habillages/controle")
def habillage_controler(corps: dict = Body(...)):
    """Lit la réponse d'une IA et dit ce qui ne va pas. Rien n'est enregistré."""
    texte, d, erreurs = _lire_habillage(corps)
    if erreurs:
        return {"ok": False, "erreurs": erreurs, "correction": habillages.correction(texte, erreurs, d)}
    return {"ok": True, "erreurs": [], "ia": habillages.ia(d), "donnees": habillages.complet("", d)}


HABILLAGES_MAX = 60


def _garder_habillage(cx, d: dict, essai: bool = False) -> str:
    noms = {h["nom"].casefold() for h in habillages.liste(cx)}
    nom, n = d["nom"], 2
    while d["nom"].casefold() in noms:                      # le même nom deux fois dans la liste : on ne saurait plus lequel choisir
        d = {**d, "nom": f"{nom[:36]} {n}"}
        n += 1
    neuf = habillages.neuf()
    cx.execute("INSERT INTO habillage(id, nom, donnees, cree_le, essai) VALUES(?,?,?,?,?)", (neuf, d["nom"], json.dumps(d, ensure_ascii=False), maintenant(), int(essai)))
    return neuf


@app.post("/api/habillages")
def habillage_garder(corps: dict = Body(...)):
    _, d, erreurs = _lire_habillage(corps)
    if erreurs:
        raise HTTPException(422, erreurs[0])
    with base(cfg().data) as cx:
        if cx.execute("SELECT COUNT(*) FROM habillage").fetchone()[0] >= HABILLAGES_MAX:
            raise HTTPException(409, f"{HABILLAGES_MAX} habillages au plus : supprimes-en un d'abord.")
        neuf = _garder_habillage(cx, d)
        nom = json.loads(cx.execute("SELECT donnees FROM habillage WHERE id=?", (neuf,)).fetchone()[0])["nom"]
        journal(cx, "habillage_garde", neuf, {"nom": nom})
    return {"id": neuf, "nom": nom}


# ---- 1.52 (demande du propriétaire du 26/12/2026) : essayer un habillage dans une soirée test, puis le valider ou le faire corriger
def _essai(cx, habillage_id: str):
    r = cx.execute("SELECT * FROM habillage WHERE id=?", (habillage_id,)).fetchone()
    if not r:
        raise HTTPException(404, "Cet habillage n'existe plus.")
    return r


@app.post("/api/habillages/essayer")
def habillage_essayer(corps: dict = Body(...)):
    """Lit la réponse de l'IA et crée une soirée test qui la porte. `remplace` : la version d'avant, encore à l'essai, laisse sa place
    (sa soirée test garde sa copie). `modele` : la soirée à copier ; sinon la dernière vraie soirée, sinon une soirée inventée."""
    _, d, erreurs = _lire_habillage(corps)
    if erreurs:
        raise HTTPException(422, erreurs[0])
    avant = str(corps.get("remplace") or "")
    with base(cfg().data) as cx:
        if avant:
            cx.execute("DELETE FROM habillage WHERE id=? AND essai=1", (avant,))
        if cx.execute("SELECT COUNT(*) FROM habillage").fetchone()[0] >= HABILLAGES_MAX:
            raise HTTPException(409, f"{HABILLAGES_MAX} habillages au plus : supprimes-en un d'abord.")
        neuf = _garder_habillage(cx, d, essai=True)
        try:
            modele = int(corps.get("modele") or 0)
        except (TypeError, ValueError):
            modele = 0
        vraie = cx.execute("SELECT id FROM soiree WHERE test=0 AND id=?", (modele,)).fetchone() or cx.execute(
            "SELECT s.id FROM soiree s WHERE test=0 AND EXISTS(SELECT 1 FROM chanson WHERE soiree_id=s.id) ORDER BY id DESC LIMIT 1").fetchone()
        journal(cx, "habillage_essaye", neuf, {"nom": d["nom"]})
    return {"id": neuf, "soiree": _creer_test(vraie["id"], neuf) if vraie else _test_invente(neuf)}


@app.get("/api/habillages/{habillage_id}/essai")
def habillage_essai(habillage_id: str):
    """Pour l'écran de la soirée test : est-il encore à l'essai, et ce qu'on a déjà écrit."""
    with lecture(cfg().data) as cx:
        r = _essai(cx, habillage_id)
    return {"id": r["id"], "nom": r["nom"], "essai": bool(r["essai"]), "bilan": json.loads(r["bilan"] or "{}"),
            "sections": [{"cle": k, "nom": nom} for k, nom, _ in habillages.SECTIONS]}


@app.post("/api/habillages/{habillage_id}/valider")
def habillage_valider(habillage_id: str):
    with base(cfg().data) as cx:
        r = _essai(cx, habillage_id)
        cx.execute("UPDATE habillage SET essai=0, bilan=NULL WHERE id=?", (habillage_id,))
        if r["essai"]:
            journal(cx, "habillage_garde", habillage_id, {"nom": r["nom"]})
    return {"ok": True}


@app.post("/api/habillages/{habillage_id}/bilan")
def habillage_bilan(habillage_id: str, corps: dict = Body(...)):
    """Les changements voulus, par section ; rend le texte à coller à la suite de la conversation avec l'IA."""
    lu = corps.get("bilan") if isinstance(corps.get("bilan"), dict) else {}
    bilan = {k: " ".join(str(lu.get(k) or "").split())[:600] for k, _, _ in habillages.SECTIONS}
    bilan = {k: v for k, v in bilan.items() if v}
    if not bilan:
        raise HTTPException(422, "Écris au moins un changement.")
    with base(cfg().data) as cx:
        r = _essai(cx, habillage_id)
        cx.execute("UPDATE habillage SET bilan=? WHERE id=?", (json.dumps(bilan, ensure_ascii=False), habillage_id))
    return {"prompt": habillages.suite(json.loads(r["donnees"]), bilan)}


@app.delete("/api/habillages/{habillage_id}")
def habillage_supprimer(habillage_id: str):
    """Seulement un habillage collé. Les soirées qui l'ont déjà gardent leur copie."""
    with base(cfg().data) as cx:
        r = cx.execute("SELECT nom FROM habillage WHERE id=?", (habillage_id,)).fetchone()
        if not r:
            raise HTTPException(404, "Cet habillage n'existe pas, ou il est fourni avec l'appli.")
        cx.execute("DELETE FROM habillage WHERE id=?", (habillage_id,))
        journal(cx, "habillage_supprime", habillage_id, {"nom": r["nom"]})
    return {"ok": True}


def _habiller(cx, soiree_id: int, choisi: str) -> None:
    """Un habillage collé est copié tout de suite dans la soirée ; un habillage fourni, au début du dévoilement."""
    d = habillages.trouver(cx, choisi) if choisi else None
    if choisi and d is None:
        raise HTTPException(422, "Habillage inconnu.")
    fige = json.dumps(d, ensure_ascii=False) if choisi.startswith("perso-") else None
    cx.execute("UPDATE soiree SET habillage=?, habillage_fige=? WHERE id=?", (choisi or None, fige, soiree_id))
    journal(cx, "habillage_choisi", str(soiree_id), {"habillage": choisi, "nom": d["nom"] if d else "Cœurs"})


@app.put("/api/soirees/{soiree_id}/habillage")
def habillage_choisir(soiree_id: int, corps: dict = Body(...)):
    """1.51 : l'allure des écrans de la télé, jusqu'au dévoilement ; l'écran la prend à sa lecture suivante (une seconde)."""
    choisi = str(corps.get("habillage") or "")
    with base(cfg().data) as cx:
        if _soiree(cx, soiree_id)["etat"] not in MODIFIABLE:
            raise HTTPException(409, "Le dévoilement a commencé : l'habillage ne change plus.")
        _habiller(cx, soiree_id, choisi)
    return {"ok": True, "habillage": choisi}


@app.post("/api/soirees/{soiree_id}/habillage/coeurs")
def habillage_coeurs(soiree_id: int):
    """La sortie de secours, à tout moment, même pendant le dévoilement : les temps et les points ne bougent pas."""
    with base(cfg().data) as cx:
        _soiree(cx, soiree_id)
        _habiller(cx, soiree_id, "")
    return {"ok": True, "habillage": ""}


@app.put("/api/soirees/{soiree_id}/emission")
def emission_choisir(soiree_id: int, corps: dict = Body(...)):
    appli = str(corps.get("appli") or "")
    if appli not in APPLIS_EMISSION:
        raise HTTPException(422, "Appli inconnue.")
    with base(cfg().data) as cx:
        _soiree(cx, soiree_id)
        cx.execute("UPDATE soiree SET appli_emission=? WHERE id=?", (appli, soiree_id))
    return _deroule_public(soiree_id)




def _deroule_ligne(soiree_id: int) -> dict:
    """La phase gardée, recalée sur l'état de la soirée (rien n'est écrit ici)."""
    with lecture(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        r = cx.execute("SELECT * FROM deroule WHERE soiree_id=?", (soiree_id,)).fetchone()
        gens = [g for g in _participants(cx, soiree_id) if g["etat"] != "ecarte"]
        chansons = cx.execute("SELECT COUNT(*) FROM chanson WHERE soiree_id=?", (soiree_id,)).fetchone()[0]
        cartes = [r["carte_le"] for r in cx.execute("SELECT carte_le FROM participation WHERE soiree_id=? AND etat != 'ecarte' AND carte_le IS NOT NULL", (soiree_id,))]
    finie = bool(s["cloturee_le"])
    if r:
        d = {"phase": r["phase"], "version": r["version"], "depuis": r["depuis"], "attendre": bool(r["attendre"]),
             "sans": bool(r["sans"])}
    else:
        d = {"phase": deroule.depart(s["etat"], bool(s["ouverture_le"]), finie), "version": 0, "depuis": horloge(),
             "attendre": False, "sans": False}
    phase = deroule.recaler(d["phase"], s["etat"], finie)
    if phase != d["phase"]:
        d.update(phase=phase, depuis=horloge())
    return {**d, "etat": s["etat"], "emission": s["emission"], "fermee": finie or s["etat"] == "archivee", "forcee": bool(s["forcee"]), "cartes": cartes, "gens": gens, "chansons": chansons, "logo": bool(s["logo"]), "test": bool(s["test"]),
            "habillage": s["habillage"] or "", "douze_manque": _douze_manque(s) if s["etat"] == "brouillon" else None, "appli": s["appli_emission"] or APPLIS_EMISSION[0]}


def _deroule_poser(soiree_id: int, phase: str, attendre: bool = False, sans: bool = False, prendre: bool = False) -> None:
    """Écrit la phase et met l'écran télé en accord. `prendre` : l'écran passe à cette soirée même s'il en montrait une autre."""
    with DEROULE_VERROU:
        with base(cfg().data) as cx:
            cx.execute("INSERT INTO deroule(soiree_id, phase, version, depuis, attendre, sans) VALUES(?,?,1,?,?,?) "
                       "ON CONFLICT(soiree_id) DO UPDATE SET phase=excluded.phase, version=version+1, depuis=excluded.depuis, "
                       "attendre=excluded.attendre, sans=excluded.sans",
                       (soiree_id, phase, horloge(), int(attendre), int(sans)))
        voulu, t = deroule.PHASES[phase][1], _tele()
        with t["verrou"]:
            if voulu and (prendre or t["soiree_id"] in (None, soiree_id)):
                cible = None if voulu == "veille" else soiree_id
                if (t["ecran"], t["soiree_id"]) != (voulu, cible):
                    _tele_changer(t, voulu, cible)


def _ecran_present(soiree_id: int) -> bool:
    """Un écran télé allumé lit l'état et montre cette soirée."""
    t = _tele()
    return t["maitre"] is not None and horloge_tele() - t["vu"] < TELE_VU_S and t["soiree_id"] == soiree_id


def _manquants(gens: list[dict]) -> list[dict]:
    """Ceux dont le classement manque (même règle que `_retenus` : envoyé, avec au moins une note)."""
    return [g for g in gens if g["etat"] != "envoye" or not g["notees"]]


def _entrer_ouverture(soiree_id: int, sans: bool) -> None:
    """Le serveur lance l'ouverture, l'écran la joue. Sans fichier d'hymne : tout de suite la suite (1.58 : l'émission)."""
    _deroule_poser(soiree_id, "ouverture", sans=sans)
    if not ouverture_lancer(soiree_id, {"rejouer": True})["lancer"]:
        _deroule_poser(soiree_id, _apres_ouverture(), sans=sans)


def _apres_ouverture() -> str:
    """« On passe à la télé » si Home Assistant peut ouvrir l'émission ; sinon l'émission, à la main."""
    return "bascule" if _reglage_auto("ha_webhook") else "emission"


def _entrer_mode_emploi(soiree_id: int, sans: bool) -> None:
    """1.58 : « Comment ça marche » ; en fond, le film de l'ouverture se met à jour s'il ne l'est pas."""
    _deroule_poser(soiree_id, "mode_emploi", sans=sans)
    _film_en_fond(soiree_id)


# 1.71 (demande du propriétaire du 30/12/2026) : le mode d'emploi en chanson, une vidéo déposée dans les Réglages. Elle remplace les deux
# téléphones et « Tout le monde est là » : elle finit sur « Générique », et le générique part. Sans elle, ou si la télé n'arrive pas à la
# lire, le mode d'emploi et le décompte d'avant.
CHANSON_AVANT_S = 10.0     # « Regardez la télé » : le temps de s'installer (demande du propriétaire)


def _chanson(soiree_id: int, sauf: tuple | list = ()) -> dict | None:
    with lecture(cfg().data) as cx:
        r = cx.execute("SELECT * FROM soiree WHERE id=?", (soiree_id,)).fetchone()
    douze = _id_douze(r)
    nom = _mode_emploi_de(r["emission"] if r else "", r["habillage"] if r else None, sauf, douze)          # 1.82 : le film du décor d'abord
    pret = _film_pret(nom, douze)                         # 1.84 : avec le téléphone et le « 12 » de la soirée
    if not pret:
        return None
    f, adresse = pret
    version = _version_fichier(f)
    gardes = ETAT.setdefault("chanson", {})
    garde = gardes.get(nom)
    if not garde or garde["cle"] != version or (not garde["duree"] and time.monotonic() - garde["lue"] > 20):      # 1.71.1 : NAS occupé : on réessaie
        try:
            duree = montage.decrire(f)["duree"]
        except (montage.MontageErreur, ValueError) as e:
            logging.getLogger("douze-points").warning("Mode d'emploi en chanson : durée non lue : %s", e)
            duree = 0.0
        garde = gardes[nom] = {"nom": nom, "cle": version, "duree": duree, "version": adresse, "lue": time.monotonic()}
    return garde if garde["duree"] > 1 else None


def _chanson_dite(d: dict, soiree_id: int) -> str:
    """Ce que la télé a dit de la chanson de cette étape : « finie », « panne », ou rien encore."""
    dit = ETAT.get("chansons", {}).get(soiree_id)
    return dit["etat"] if dit and dit["version"] == d["version"] else ""


def _chanson_jouee(d: dict, soiree_id: int) -> dict | None:
    """La chanson, si c'est elle qui sert de mode d'emploi à cette étape."""
    if _chanson_dite(d, soiree_id) == "panne":
        return None
    dit = ETAT.get("chansons", {}).get(soiree_id)
    return _chanson(soiree_id, dit["sauf"] if dit and dit["version"] == d["version"] else ())


@app.post("/api/soirees/{soiree_id}/deroule/chanson")
def deroule_chanson(soiree_id: int, corps: dict = Body(...)):
    """L'écran de la télé : la chanson est finie, ou ne se lit pas (`panne`). 1.82 : si c'est le film du décor (`nom`) qui ne se lit pas, la
    vidéo en cœurs prend la suite, à la même seconde ; si c'est elle, l'ancien mode d'emploi."""
    if corps.get("etat") not in ("finie", "panne"):
        raise HTTPException(422, "État inconnu.")
    d = _deroule_ligne(soiree_id)
    if d["phase"] == "mode_emploi" and corps.get("version") == d["version"]:
        nom, dit = str(corps.get("nom") or ""), ETAT.get("chansons", {}).get(soiree_id)
        sauf = dit["sauf"] if dit and dit["version"] == d["version"] else []
        if corps["etat"] == "panne" and FILM_DECOR.fullmatch(nom):
            if nom not in sauf:
                sauf = [*sauf, nom]
                with base(cfg().data) as cx:
                    journal(cx, "film_decor_illisible", nom)
            ETAT.setdefault("chansons", {})[soiree_id] = {"version": d["version"], "etat": "", "sauf": sauf}
            return {"ok": True}
        ETAT.setdefault("chansons", {})[soiree_id] = {"version": d["version"], "etat": corps["etat"], "sauf": sauf}
        _deroule_avancer(soiree_id)            # 1.72 : le générique part maintenant, pas à la lecture suivante
        if corps["etat"] == "finie" and (film := _film_se_prepare(soiree_id)) and _deroule_ligne(soiree_id)["phase"] == "mode_emploi":
            with base(cfg().data) as cx:           # le journal dit pourquoi la télé attend
                journal(cx, "generique_attend", str(soiree_id), {"etat": film["etat"]})
    return {"ok": True}


CARTE_LUE_S = 4.5          # 1.58 : la télé lit la salle toutes les trois secondes : le temps de voir la dernière arrivée


def _sachets_en_cours(soiree_id: int, cartes: list[str]) -> bool:
    """Une carte d'arrivée est à l'écran (la télé le dit), ou vient d'arriver et la télé ne l'a pas encore lue."""
    if ETAT.get("sachets", {}).get(soiree_id, 0.0) > horloge():
        return True
    try:
        derniere = max((datetime.fromisoformat(c).timestamp() for c in cartes), default=0.0)
    except (TypeError, ValueError):
        return False
    return 0 <= time.time() - derniere < CARTE_LUE_S


@app.post("/api/soirees/{soiree_id}/deroule/sachet")
def deroule_sachet(soiree_id: int, corps: dict = Body(...)):
    """1.58 : l'écran de la télé ouvre un sachet d'arrivées qui dure `ms` : le mode d'emploi attendra sa fin."""
    ETAT.setdefault("sachets", {})[soiree_id] = horloge() + _nombre(corps.get("ms"), "Durée", 60000) / 1000
    return {"ok": True}


def _deroule_avancer(soiree_id: int) -> None:
    """Les passages qui se font seuls. Appelé à chaque lecture : n'écrit que si la phase change."""
    with DEROULE_VERROU:
        try:
            d = _deroule_ligne(soiree_id)
        except HTTPException:                  # soirée supprimée : l'écran revient en veille (_tele_etat)
            return
        film = _film_se_prepare(soiree_id) if d["phase"] in ("mode_emploi", "depart") else None
        chanson = _chanson_jouee(d, soiree_id) if d["phase"] == "mode_emploi" else None
        suite = deroule.suivante(
            d["phase"], horloge() - d["depuis"], tous_la=bool(d["gens"]) and all(g["arrive"] for g in d["gens"]),
            attendre=d["attendre"], ecran=_ecran_present(soiree_id), ouverture_finie=_ouverture(soiree_id)["etape"] == "fini",
            depart_s=DEPART_S, mode_s=MODE_EMPLOI_S, sans=d["sans"], plus_s=MODE_PLUS_S,
            sachets=d["phase"] == "accueil" and _sachets_en_cours(soiree_id, d["cartes"]), film=bool(film), film_reste=_film_reste(film),
            pret=(_salon_etat(soiree_id) or {}).get("etat") == "pret",
            bascule_s=BASCULE_S if _reglage_auto("ha_webhook") else None,
            chanson_s=chanson and CHANSON_AVANT_S + chanson["duree"], chanson_finie=_chanson_dite(d, soiree_id) == "finie")
        if suite == "ouverture":
            _entrer_ouverture(soiree_id, d["sans"])
        elif suite == "mode_emploi":
            _entrer_mode_emploi(soiree_id, d["sans"])
        elif suite == "devoilement":           # l'écran et les lampes sont prêts : le dévoilement part seul
            try:
                _partir(soiree_id, d)
            except HTTPException:              # un classement s'est rouvert : le bouton le dira
                ETAT.get("salon", {}).pop(soiree_id, None)
        elif suite == "emission" and d["phase"] == "bascule":
            _deroule_poser(soiree_id, suite, sans=d["sans"])
            _salon_demander(soiree_id, "emission")
        elif suite:
            _deroule_poser(soiree_id, suite, sans=d["sans"])


def _partir(soiree_id: int, d: dict) -> None:
    if _manquants(d["gens"]) and not d["sans"]:
        raise HTTPException(409, "Un classement vient de se rouvrir : attends-le, ou reviens en arrière.")
    devoiler(soiree_id, {"forcer": d["sans"]})
    _deroule_poser(soiree_id, "devoilement", sans=d["sans"], prendre=True)


def _reculer(soiree_id: int, d: dict, cible: str | None) -> None:
    """Revient en arrière. Les notes, les classements, les arrivées et les photos restent toujours ; seuls les points figés
    d'un dévoilement sont effacés (la base est sauvée avant), ils seront recalculés."""
    if d["fermee"]:
        raise HTTPException(409, "Cette soirée est clôturée : elle ne revient plus en arrière.")
    if cible is None or cible == d["phase"]:
        raise HTTPException(409, "C'est déjà la première étape.")
    if cible == "ouverture" and not _ecran_present(soiree_id):
        cible = "accueil"                      # sans écran allumé, le générique ne finirait jamais
    if d["etat"] in ("devoilement", "devoilee") and cible != "jumeaux":
        sauvegarder(cfg().data, f"soiree-{soiree_id}-avant-retour.db")
        with base(cfg().data) as cx:
            cx.execute("DELETE FROM points WHERE soiree_id=?", (soiree_id,))
            cx.execute("UPDATE chanson SET hors_points=0 WHERE soiree_id=?", (soiree_id,))
            cx.execute("UPDATE participation SET etat=CASE WHEN arrive_le IS NULL THEN 'attendu' ELSE 'en_cours' END "
                       "WHERE soiree_id=? AND etat='ecarte'", (soiree_id,))
            cx.execute("UPDATE soiree SET etat='ouverte', forcee=0, pas_devoilement=0, pas_le=NULL, pause_auto=0, "
                       "devoilee_le=NULL WHERE id=?", (soiree_id,))
        if d["etat"] == "devoilement":
            _finir_lumieres(soiree_id)
    if cible == "programmation":
        with base(cfg().data) as cx:
            cx.execute("UPDATE soiree SET etat='brouillon', ouverte_le=NULL, ouverture_le=NULL WHERE id=?", (soiree_id,))
        ETAT.get("salon", {}).pop(soiree_id, None)
        _pc().annuler()
    if cible == "ouverture":
        _entrer_ouverture(soiree_id, d["sans"])
    elif cible in ("mode_emploi", "depart"):   # 1.58 : revenir au décompte attend un geste, sinon il repartirait aussitôt
        _deroule_poser(soiree_id, cible, attendre=cible == "depart", prendre=True,
                       sans=d["sans"] or d["forcee"] or not all(g["arrive"] for g in d["gens"]))
    else:
        _deroule_poser(soiree_id, cible, attendre=cible == "accueil",
                       sans=cible not in ("programmation", "preparation", "accueil") and (d["sans"] or d["forcee"]), prendre=True)
    t = _tele()
    with t["verrou"]:
        if cible == "programmation":
            _tele_changer(t, "veille", None)
        elif cible == "jumeaux":
            _tele_changer(t, "devoilement", soiree_id)
    if cible == "emission":
        _pc().annuler()
        _salon_demander(soiree_id, "emission")
    elif cible in ("preparation", "preparation_devoilement") or d["phase"] in ("emission", "conclusion"):
        _pc_recopier()                         # la télé était passée ailleurs : l'écran revient
        _salon_demander(soiree_id, "preparation" if cible == "preparation_devoilement" else "lancement")
    with base(cfg().data) as cx:
        journal(cx, "etape_precedente", str(soiree_id), {"de": d["phase"], "vers": cible})


def _deroule_public(soiree_id: int) -> dict:
    """Ce que montrent la frise, le téléphone et la télé : des prénoms et des nombres, jamais une note."""
    d = _deroule_ligne(soiree_id)
    ecoule = max(0.0, horloge() - d["depuis"])
    duree = {"depart": DEPART_S, "bascule": BASCULE_S, "mode_emploi": MODE_EMPLOI_S}.get(d["phase"])
    chanson = _chanson_jouee(d, soiree_id) if d["phase"] in ("accueil", "mode_emploi") else None
    if d["phase"] == "mode_emploi" and chanson:
        duree = CHANSON_AVANT_S + chanson["duree"]
    if d["phase"] == "depart" and d["attendre"]:
        duree = None                           # « Attendre » : plus de décompte, le générique part au bouton
    film = _film_se_prepare(soiree_id) if d["phase"] in ("accueil", "mode_emploi", "depart") else None
    if d["phase"] == "depart" and film and duree is not None and ecoule >= duree:
        duree = None                           # 1.69.2 : le film finit quelques secondes trop tard : « On commence bientôt », pas un zéro
    manquants, t = _manquants(d["gens"]), _tele()
    return {"phase": d["phase"], "etape": deroule.PHASES[d["phase"]][0], "version": d["version"], "attendre": d["attendre"],
            "reste_ms": None if duree is None else int(max(0.0, duree - ecoule) * 1000),
            "attendus": len(d["gens"]), "arrives": sum(1 for g in d["gens"] if g["arrive"]),
            "absents": [g["prenom"] for g in d["gens"] if not g["arrive"]],
            "envoyes": len(d["gens"]) - len(manquants),
            "manquants": [{"prenom": g["prenom"], "notees": g["notees"], "papier": g["papier"]} for g in manquants],
            "film": film and {k: film[k] for k in ("etat", "pourcent")}, "video": _video_etat(soiree_id, d),
            "chanson": chanson and {"nom": chanson["nom"], "version": chanson["version"], "duree_ms": int(chanson["duree"] * 1000),
                                     "decor": bool(FILM_DECOR.fullmatch(chanson["nom"]))},
            "chansons": d["chansons"], "logo": d["logo"], "appli": d["appli"], "applis": APPLIS_EMISSION,
            "precedente": None if d["fermee"] else deroule.PRECEDENTE.get(d["phase"]), "fermee": d["fermee"],
            "allers": deroule.allers(d["phase"], d["etat"], d["fermee"], bool(d["chansons"] and d["gens"]), any(g["notees"] for g in d["gens"]),
                                     [g["prenom"] for g in manquants]),
            "avant": _avant_devoilement(d["emission"], d["habillage"]) if d["phase"] in ("emission", "preparation_devoilement") else None,           # 1.75
            "habillage_emission": _resume_habillage(d["emission"], d["habillage"], d["douze_manque"]) if d["phase"] == "programmation" else None,
            "test": d["test"], "sans_telephone": sum(1 for g in d["gens"] if not g["pris"] and not g["papier"] and not g["arrive"]),
            "a_voter": sum(1 for g in manquants if not g["pris"] and not g["papier"]),
            "pc": _pc_public(), "salon": _salon_etat(soiree_id), "maison": bool(_reglage_auto("ha_webhook")),
            "ecran": t["maitre"] is not None and horloge_tele() - t["vu"] < TELE_VU_S}


@app.get("/api/soirees/{soiree_id}/deroule")
def deroule_lire(soiree_id: int):
    _deroule_avancer(soiree_id)
    return _deroule_public(soiree_id)


@app.post("/api/soirees/{soiree_id}/deroule")
def deroule_commande(soiree_id: int, corps: dict = Body(...)):
    """Un geste de la frise. `vu` : la version que montrait l'écran au moment du geste."""
    action = str(corps.get("action") or "")
    if action not in ACTIONS_DEROULE:
        raise HTTPException(422, "Geste inconnu.")
    with DEROULE_VERROU:
        d = _deroule_ligne(soiree_id)
        if corps.get("vu") is not None and corps["vu"] != d["version"]:
            raise HTTPException(409, "La soirée a déjà avancé : regarde l'écran avant de recommencer.")
        phase = d["phase"]

        def exiger(*phases):
            if phase not in phases:
                raise HTTPException(409, "Ce geste ne va pas avec l'étape en cours.")

        if action == "etape":                  # 1.49 : une étape touchée dans la frise, confirmée sur l'écran
            cible = str(corps.get("cible") or "")
            aller = deroule.allers(phase, d["etat"], d["fermee"], bool(d["chansons"] and d["gens"]), any(g["notees"] for g in d["gens"]),
                                   []).get(cible)
            if not aller or not aller["possible"]:
                raise HTTPException(409, aller["dit"] if aller else "C'est déjà l'étape en cours.")
            recul = deroule.ETAPES.index(cible) < deroule.ETAPES.index(deroule.PHASES[phase][0])
            if recul:
                _reculer(soiree_id, d, deroule.RETOUR[cible])
            elif cible == "lancement":
                action = "lancer"
            elif cible == "emission":
                if d["etat"] == "brouillon":
                    _ouvrir(soiree_id, lumieres_salon=False)
                with (o := _ouverture(soiree_id))["verrou"]:
                    o.update(etape="fini")         # le générique s'arrête s'il passait
                _pc().annuler()
                _deroule_poser(soiree_id, "emission", sans=d["sans"], prendre=True)
                _salon_demander(soiree_id, "emission")
            elif cible == "devoilement":
                action, corps = "devoiler", {"sans": True}
            else:
                action = "fin"

        if action == "lancer":
            exiger("programmation")
            _ouvrir(soiree_id, lumieres_salon=False)      # 409 s'il manque les chansons ou les invités ; les lampes : étape « lancement »
            _deroule_poser(soiree_id, "preparation", prendre=True)
            _pc_recopier()
            _salon_demander(soiree_id, "lancement")
            _film_en_fond(soiree_id)               # 1.58 : pendant que les invités arrivent
            with base(cfg().data) as cx:
                journal(cx, "soiree_lancee", str(soiree_id))
        elif action == "continuer":
            exiger("preparation")
            _deroule_poser(soiree_id, "accueil", prendre=True)
        elif action == "relancer":             # 1.47 : « Réessayer » : le PC et le salon recommencent l'étape
            exiger("preparation", "preparation_devoilement")
            _pc_recopier()
            _salon_demander(soiree_id, "lancement" if phase == "preparation" else "preparation")
        elif action == "attendre":
            exiger("accueil", "depart")            # 1.58 : pendant le décompte, on y reste, sans décompte
            _deroule_poser(soiree_id, phase, attendre=True, sans=d["sans"])
        elif action == "maintenant":
            exiger("accueil", "depart")
            absents = sum(1 for g in d["gens"] if not g["arrive"])
            if absents and not corps.get("sans") and not d["sans"]:
                raise HTTPException(409, "Il manque encore quelqu'un.")
            if not _ecran_present(soiree_id):
                raise HTTPException(409, "Aucun écran télé allumé sur cette soirée : personne ne verrait le générique.")
            if absents and not d["sans"]:
                with base(cfg().data) as cx:
                    journal(cx, "commencee_sans", str(soiree_id), {"absents": absents})
            # 1.58 : depuis l'accueil, d'abord le mode d'emploi ; depuis le décompte, le générique
            (_entrer_ouverture if phase == "depart" else _entrer_mode_emploi)(soiree_id, bool(absents) or d["sans"])
        elif action == "passer":
            exiger("ouverture", "mode_emploi")
            if phase == "ouverture":
                o = _ouverture(soiree_id)
                with o["verrou"]:
                    o.update(etape="fini")
            if phase == "mode_emploi" and _ecran_present(soiree_id) and _chanson_jouee(d, soiree_id):          # 1.71 : pas de décompte après elle
                _entrer_ouverture(soiree_id, d["sans"])
            else:
                _deroule_poser(soiree_id, "depart" if phase == "mode_emploi" else _apres_ouverture(), sans=d["sans"])
        elif action == "rester":               # « Rester ici » : la télé garde l'écran, le bouton « Passer à la télé » reste
            exiger("bascule")
            _deroule_poser(soiree_id, "emission", sans=d["sans"])
        elif action == "tele":                 # tout de suite, ou de nouveau si l'appli ne s'est pas ouverte
            exiger("bascule", "emission")
            if phase == "bascule":
                _deroule_poser(soiree_id, "emission", sans=d["sans"])
            _salon_demander(soiree_id, "emission")
        elif action == "aller":                # « Dépannage » : revenir à l'accueil, ou passer à l'émission
            cible = str(corps.get("cible") or "")
            if d["etat"] != "ouverte" or cible not in ("accueil", "emission"):
                raise HTTPException(409, "Ce geste ne va pas avec l'étape en cours.")
            _deroule_poser(soiree_id, cible, attendre=cible == "accueil", prendre=True)
        elif action == "devoiler":             # prépare seulement : aucun point n'est figé avant « partir »
            if d["etat"] != "ouverte" or phase == "preparation_devoilement":
                raise HTTPException(409, "Ce geste ne va pas avec l'étape en cours.")
            if not any(g["notees"] for g in d["gens"]):
                raise HTTPException(409, "Personne n'a noté : rien à dévoiler.")
            if _manquants(d["gens"]) and not corps.get("sans"):
                raise HTTPException(409, "Il manque encore des classements.")
            _deroule_poser(soiree_id, "preparation_devoilement", sans=bool(corps.get("sans")), prendre=True)
            _pc_recopier()
            _salon_demander(soiree_id, "preparation")
        elif action == "annuler":
            exiger("preparation_devoilement")
            _deroule_poser(soiree_id, "emission", prendre=True)
            _pc().annuler()
            _salon_demander(soiree_id, "emission")
        elif action == "partir":
            exiger("preparation_devoilement")
            if not _ecran_present(soiree_id):  # sinon le défilement se mettrait en pause au bout d'ABSENCE_REGIE
                raise HTTPException(409, "Aucun écran télé allumé : le dévoilement ne se verrait pas.")
            _partir(soiree_id, d)
        elif action == "reculer":              # 1.47 : « Dépannage » : l'étape d'avant, ou tout au début (`debut`)
            _reculer(soiree_id, d, "programmation" if corps.get("debut") is True else deroule.PRECEDENTE.get(phase))
        elif action == "fin":
            exiger("jumeaux")
            _deroule_poser(soiree_id, "conclusion")
            _salon_demander(soiree_id, "fin")
            if not _salon_etat(soiree_id):     # sans Home Assistant : le PC coupe tout de suite
                _pc().ordonner("couper")
            with base(cfg().data) as cx:
                journal(cx, "fin_de_soiree", str(soiree_id))
    return _deroule_public(soiree_id)


# ================================================================ 1.21 : l'ouverture « tout le monde est là »
#
# Choix du propriétaire (11/12/2026, dossier douze-points-1.21.0-ouverture-dossier.md, verdicts d'Ultron) : quand le dernier
# invité attendu est arrivé, la télé enchaîne le générique (vidéo déposée dans Réglages › Vidéos), la carte (un faisceau
# aux couleurs du drapeau part de chaque pays de la soirée vers notre pays), les zooms sur la maison de chaque invité
# (un lieu après l'autre ; plusieurs invités à la même adresse = un seul faisceau, toutes leurs photos), la convergence
# des photos vers chez le propriétaire, le « 12 », puis le mode d'emploi.
# Les lieux viennent de carnet ≥ 3.9 (point de l'adresse, jamais l'adresse écrite) ; ils ne vont qu'à la session de
# l'hôte (no-store), jamais aux téléphones, à /health, à la fiche ni au magazine. Un invité sans lieu : sa photo est
# posée chez le propriétaire. La séquence part une seule fois par soirée, décidée ici (colonne soiree.ouverture_le, Ultron 4) ;
# « redémarrer » et « Essayer l'ouverture » la rejouent. La télécommande saute une étape ou toute la séquence.

OUVERTURE_ETAPES = ("generique", "carte", "zooms", "convergence", "douze", "fini")
OUVERTURE_GESTES = ("etape", "tout", "rejouer")
# 1.72 (demande du propriétaire du 31/12/2026) : un générique par émission ; « generique » (celui d'avant) sert de repli
GENERIQUES = ("generique_demi1", "generique_demi2", "generique_finale", "generique")
# 1.71 : le mode d'emploi en chanson ; 1.75 (demande du propriétaire du 31/12/2026) : un par émission, comme les génériques
MODES_EMPLOI = ("mode_emploi_demi1", "mode_emploi_demi2", "mode_emploi_finale", "mode_emploi")
# 1.75 (demande du propriétaire du 31/12/2026) : la vidéo en boucle avant le dévoilement, à la place de « On veut les notes ! »
AVANT_DEVOILEMENT = ("avant_devoilement_demi1", "avant_devoilement_demi2", "avant_devoilement_finale", "avant_devoilement")
VIDEOS = (*GENERIQUES, *MODES_EMPLOI, *AVANT_DEVOILEMENT)
# 1.82 (choix du propriétaire du 01/01/2027) : le mode d'emploi en chanson dans le décor de la soirée, un film tout fait par émission et par
# décor : « mode_emploi_demi1--lot-et-garonne ». La version en cœurs garde sa place et sert de secours.
FILM_DECOR = re.compile(r"mode_emploi_(demi1|demi2|finale)--([a-z0-9][a-z0-9-]{0,79})")
# 1.84 : « Avant le dévoilement » a aussi une place par décor : y déposer une vidéo n'écrase plus celle en cœurs
AVANT_DECOR = re.compile(r"avant_devoilement_(demi1|demi2|finale)--([a-z0-9][a-z0-9-]{0,79})")
# 1.84 : les trois écrans de note que les films savent montrer. Le réglage « ecran_note » (1.83) dit lequel : celui des téléphones, et donc des films
AFFICHAGES_NOTE = {"fusion": "Fusion", "onglets": "Onglets", "historique": "Historique"}


def _est_video(nom: str) -> bool:
    if nom in VIDEOS:
        return True
    m = FILM_DECOR.fullmatch(nom) or AVANT_DECOR.fullmatch(nom)
    return bool(m and (m[2] in habillages.FOURNIS or m[2].startswith("perso-")))


def _films_decors(de: str = "mode_emploi") -> list[str]:
    """Les films déposés pour un décor, dans l'ordre des noms ; `de` : « mode_emploi » ou « avant_devoilement »."""
    d = _dossier_videos()
    return sorted({f.stem for f in d.glob(f"{de}_*--*") if f.suffix[1:] in TYPES_VIDEO and _est_video(f.stem)}) if d.is_dir() else []


def _nom_film_decor(emission: str, habillage: str | None, de: str = "mode_emploi") -> str | None:
    """La place du film de cette émission dans ce décor ; un décor en 3D ou en photo prend celui de la même édition, en graphique."""
    h = habillages.graphique_de(habillage or "")
    return f"{de}_{emission}--{h}" if h and emission in EMISSIONS_A_PART else None


def _mode_emploi_de(emission: str, habillage: str | None, sauf: tuple | list = (), douze: str | None = None) -> str:
    """Le mode d'emploi à jouer : le film du décor, sinon la vidéo de l'émission, sinon celle du repli. 1.84 : un film à assembler ne compte
    que lorsqu'une de ses versions est prête (`_film_pret`) : un téléphone vide ne passe jamais à la télé."""
    for nom in (_nom_film_decor(emission, habillage), f"mode_emploi_{emission}"):
        if nom and nom not in sauf and _est_video(nom) and _film_pret(nom, douze):
            return nom
    return "mode_emploi"


def _nom_video(de: str, emission: str | None) -> str:
    """La vidéo de cette émission si elle est déposée, sinon celle de repli."""
    nom = f"{de}_{emission}"
    return nom if nom in VIDEOS and _fichier_video(nom) else de


def _avant_devoilement(emission: str | None, habillage: str | None = None) -> dict | None:
    """La vidéo à jouer avant le dévoilement, ou None : un son (celui de l'émission passe devant la vidéo de repli), ou le chant de l'appli."""
    decor = _nom_film_decor(emission or "", habillage, "avant_devoilement")          # 1.84 : celle du décor d'abord
    if decor and (f := _fichier_video(decor)):
        return {"nom": decor, "version": _version_fichier(f)}
    for nom, son in ((f"avant_devoilement_{emission}", f"chant_{emission}"), ("avant_devoilement", "")):
        if nom in VIDEOS and (f := _fichier_video(nom)):
            return {"nom": nom, "version": _version_fichier(f)}
        if son in SONS and _fichier_son(son):
            return None
    return None


def _nom_generique(emission: str) -> str:
    """Le générique de cette émission s'il est déposé, sinon celui de repli."""
    return _nom_video("generique", emission)


def _fichier_generique(soiree_id: int):
    with lecture(cfg().data) as cx:
        r = cx.execute("SELECT emission FROM soiree WHERE id=?", (soiree_id,)).fetchone()
    return _fichier_video(_nom_generique(r["emission"] if r else ""))
VIDEO_MAX = 400 * 1024 * 1024
TYPES_VIDEO = {"mp4": "video/mp4", "webm": "video/webm"}
VIDEO_MORCEAU = 1024 * 1024
# invités inventés de « Essayer l'ouverture » sans soirée (aucune personne réelle)
ESSAI_INVITES = (("Lou", True, 48.8566, 2.3522), ("Max", False, 45.764, 4.8357), ("Inès", False, 45.764, 4.8357),
                 ("Paul", True, 43.6047, 1.4442), ("Zoé", False, None, None))
ESSAI_PAYS = ("SE", "IT", "UA", "ES", "FR", "GB", "PT", "AU", "IL", "NO")


def _ouverture(soiree_id: int) -> dict:
    """L'état en mémoire de l'ouverture d'une soirée (un seul processus uvicorn) : version de la séquence jouée,
    étape annoncée par l'écran qui la joue, sauts demandés par la télécommande."""
    return ETAT.setdefault("ouverture", {}).setdefault(
        soiree_id, {"version": 0, "etape": "fini", "saut": 0, "geste": "", "verrou": threading.Lock()})


def _etat_ouverture(soiree_id: int) -> dict:
    o = _ouverture(soiree_id)
    return {"version": o["version"], "etape": o["etape"], "saut": o["saut"], "geste": o["geste"]}


def _distance_km(a: dict, b: dict) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(min(1.0, math.sqrt(h)))


def grouper_lieux(invites: list[dict], chez_moi: dict | None) -> tuple[list[dict], list[int]]:
    """Les invités regroupés par lieu (même point = même adresse : un seul zoom, un seul faisceau, toutes les photos),
    du plus loin de chez le propriétaire au plus proche (la séquence finit près de la maison) ; et les invités sans lieu.
    Un invité qui habite chez le propriétaire (même point) est compté sans lieu : sa photo est déjà à l'arrivée."""
    groupes: dict[tuple[float, float], dict] = {}
    sans: list[int] = []
    for g in invites:
        lieu = g.get("lieu")
        if not lieu or (chez_moi and (lieu["lat"], lieu["lon"]) == (chez_moi["lat"], chez_moi["lon"])):
            sans.append(g["id"])
            continue
        cle_lieu = (lieu["lat"], lieu["lon"])
        groupe = groupes.setdefault(cle_lieu, {"lieu": dict(lieu), "invites": []})
        groupe["invites"].append(g["id"])
        if lieu["precision"] == "maison":
            groupe["lieu"]["precision"] = "maison"
    ordre = list(groupes.values())
    if chez_moi:
        ordre.sort(key=lambda gr: -_distance_km(gr["lieu"], chez_moi))
    return ordre, sans


def _pays_de_la_soiree(chansons: list[dict]) -> list[dict]:
    """Un faisceau par pays de la soirée (ordre de passage, sans doublon), aux couleurs de son drapeau
    (app/drapeaux.json, la même table que les lumières du salon ; repli pour un pays absent)."""
    vus, sortie = set(), []
    for c in chansons:
        code = code_de(c)
        if not code or code in vus:
            continue
        vus.add(code)
        d = lumieres.drapeau(code)
        sortie.append({"code": code, "nom": c.get("pays") or code, "couleurs": d["couleurs"], "sens": d["sens"],
                       "artiste": c.get("artiste") or "",   # 1.27 : affiché quand le pays s'allume sur le globe
                       "titre": c.get("titre") or "",       # 1.28.3 : le titre de la chanson (défilé de l'hymne)
                       "statut": c.get("statut") or ""})     # 1.28 : big5, hote (regroupés dans le défilé de l'hymne)
    return sortie


BIG5 = ("DE", "ES", "FR", "IT", "GB")


# Le pays hôte (1.54, 1.55) : celui que l'hôte a choisi, sinon celui de la ville (app/villes.json), sinon l'année de l'Eurovision (HOTES).
VILLES: dict[str, list[list[str]]] = json.loads((Path(__file__).parent / "villes.json").read_text(encoding="utf-8"))
HOTES = {2010: "NO", 2011: "DE", 2012: "AZ", 2013: "SE", 2014: "DK", 2015: "AT", 2016: "SE", 2017: "UA", 2018: "PT", 2019: "IL",
         2021: "NL", 2022: "IT", 2023: "GB", 2024: "SE", 2025: "CH", 2026: "AT", 2027: "BG"}
LETTRES = str.maketrans({"ø": "o", "ł": "l", "đ": "d", "ð": "d", "þ": "th", "æ": "ae", "œ": "oe", "ı": "i", "-": " ", ".": " "})


def cle_ville(nom: str) -> str:
    """« Saint-Étienne », « saint etienne » : la même ville (même règle que l'interface, frontend/src/lib/villes.js)."""
    return " ".join(cle_pays(nom).translate(LETTRES).split())


# 1.81 : ville, pays hôte et jour de la finale, pour les concours que le catalogue ne connaît pas (Wikipédia, relevé le 01/01/2027)
EDITIONS: dict[str, dict[str, list[str]]] = json.loads((Path(__file__).parent / "editions.json").read_text(encoding="utf-8"))
PAYS_DES_VILLES = {cle_ville(f): code for code, villes in VILLES.items() for formes in villes for f in formes}


@app.get("/api/villes")
def villes_lire():
    """1.55 : les villes connues (toutes leurs écritures) par pays : l'écran choisit le pays pendant qu'on tape la ville."""
    return VILLES


def lire_pays_hote(valeur) -> str | None:
    """Un code de pays reçu de l'écran ; vide : d'après la ville."""
    code = str(valeur or "").strip().upper()
    if code and code not in CODES_PAYS.values():
        raise HTTPException(422, "Pays inconnu.")
    return code or None


# 1.80 (choix du propriétaire du 01/01/2027) : deux pays disparus, pour l'édition et la ville où ils recevaient (Prague et Bratislava gardent le leur)
_DOUZE_DISPARUS = {("eurovision", 1990): ("yougoslavie", "Zagreb"), ("intervision", 1968): ("tchecoslovaquie", "Karlovy Vary")}
# 1.81 : le pays de l'époque, même si la ville dit la Croatie, la Tchéquie ou la Slovaquie : c'est lui qui chante
_HOTES_DISPARUS = {("esc", 1990): ("YU", {"HR"}), **{("intervision", a): ("XT", {"CZ", "SK"}) for a in (1965, 1966, 1967, 1968)}}


def code_hote(s) -> str:
    c = cle_pays(s["concours"] or "")
    disparu, actuels = _HOTES_DISPARUS.get((logos.famille(c), int(s["annee"] or 0)), ("", ()))
    if disparu and (s["pays_hote"] or PAYS_DES_VILLES.get(cle_ville(s["ville"] or "")) or disparu) in {disparu, *actuels}:
        return disparu
    return (s["pays_hote"] or PAYS_DES_VILLES.get(cle_ville(s["ville"] or ""))
            or ("eurovision" in c and not re.search("junior|asia|asie", c) and HOTES.get(int(s["annee"] or 0))) or "")


# 1.62 (demande du propriétaire du 28/12/2026) : le « 12 » de la ville hôte, une matière par ville. app/douze.json : 18 éditions (« 2024-malmo »)
# et les capitales (1.80 : aussi celles de l'Intervision et de l'Eurovision Asia, et deux pays disparus) ; images dans frontend/public/douze (<id>.webp, et <id>-petit.webp pour les cartes).
DOUZE: dict[str, dict] = json.loads((Path(__file__).parent / "douze.json").read_text(encoding="utf-8"))


def _formes(ville: str) -> set[str]:
    return next(({cle_ville(f) for f in formes} for villes in VILLES.values() for formes in villes if cle_ville(ville) in map(cle_ville, formes)),
                {cle_ville(ville)})


# de l'édition la plus récente à la plus ancienne, puis les capitales
_DOUZE_FORMES = [(i, _formes(DOUZE[i]["ville"])) for i in sorted(DOUZE, key=lambda i: (not i[0].isdigit(), -int(i[:4]) if i[0].isdigit() else 0))]
# un pays sans ville écrite : sa capitale (Israël : Tel-Aviv, la seule de ses villes à avoir ici reçu le concours)
_DOUZE_PAYS = {"IL": "2019-tel-aviv"}
for _i, _f in _DOUZE_FORMES:
    _p = PAYS_DES_VILLES.get(next(iter(_f)))
    if _p and (_i[0].isdigit() is False or _p in {"AT", "AZ", "DK", "NO", "PT", "SE", "UA"} and DOUZE[_i]["ville"] not in ("Malmö",)):
        _DOUZE_PAYS.setdefault(_p, _i)
_DOUZE_PAYS.update(YU="yougoslavie", XT="tchecoslovaquie", CS="belgrade", SU="moscou", DD="berlin")           # 1.81


def _douze_depose(ville: str) -> dict | None:
    """1.82 : `id` change avec l'image (« v-lille-18f… ») : un écran ne garde jamais l'ancienne, et le film sait qu'il est à refaire."""
    if "cfg" not in ETAT:                     # l'appli n'est pas démarrée (un calcul seul)
        return None
    ident = next((i for f in sorted(_formes(ville)) if (i := douze_ville.cle(f)) and douze_ville.trouver(cfg().data, i)), "")
    la = ident and douze_ville.trouver(cfg().data, ident)
    return {"id": f"v-{ident}-{la['version']}", "ville": la["ville"]} if la else None


def _pourquoi_12(ident: str) -> str:
    if ident in DOUZE:
        return DOUZE[ident]["pourquoi"]
    la = (m := re.fullmatch(r"v-(.+)-[0-9a-f]+", ident)) and douze_ville.trouver(cfg().data, m[1])
    return la["pourquoi"] if la else ""


def _douze_manque(s) -> dict | None:
    """1.82 (demande du propriétaire du 01/01/2027) : la ville de la soirée n'a pas son « 12 » (celui de la capitale le remplace, ou celui de
    l'appli) ; None : rien à faire, ou l'hôte a choisi un autre « 12 » (1.82.1). { cle, ville, pays, de }"""
    if _douze_choisi(s) != "ville":
        return None
    ville, d = (s["ville"] or "").strip(), douze_de(s)
    if not ville or (d and not d.get("de")) or not (ident := douze_ville.cle(cle_ville(ville))):
        return None
    return {"cle": ident, "ville": ville, "pays": code_hote(s), "de": d["de"] if d else ""}


# 1.82.1 (demande du propriétaire du 01/01/2027) : dans tous les décors, le « 12 » de la ville, celui du pays ou celui du décor, au choix pour
# chaque soirée ; sans choix, ou si le choisi n'existe pas, le premier qui existe, dans cet ordre.
DOUZE_CHOIX = ("ville", "pays", "decor")


def _douze_choisi(s) -> str:
    choix = dict(s).get("douze_choix") or ""
    return choix if choix in DOUZE_CHOIX else "ville"


def _douze_de_la_ville(s) -> dict | None:
    """Celui de l'édition, ou de la ville (déposé par l'hôte, sinon fourni)."""
    c, annee, ville = cle_pays(s["concours"] or ""), int(s["annee"] or 0), cle_ville(s["ville"] or "")
    grand = "eurovision" in c and not re.search("junior|asia|asie", c)
    disparu, sa_ville = _DOUZE_DISPARUS.get(("eurovision" if grand else "intervision" if "intervision" in c else "", annee), ("", ""))
    if disparu and ville in ("", cle_ville(sa_ville)):
        return {"id": disparu, "ville": sa_ville}
    if ville:
        if depose := _douze_depose(ville):                       # 1.82 : celui que l'hôte a déposé pour cette ville
            return depose
        siens = [i for i, f in _DOUZE_FORMES if ville in f]
        ici = next((i for i in siens if grand and i.startswith(f"{annee}-")), siens[0] if siens else None)
    else:
        ici = next((i for i in DOUZE if grand and i.startswith(f"{annee}-")), None) if not s["pays_hote"] or s["pays_hote"] == HOTES.get(annee) else None
    return {"id": ici, "ville": DOUZE[ici]["ville"]} if ici else None


def _douze_du_pays(s) -> dict | None:
    """Celui de la capitale du pays hôte. Une ville inconnue, sans pays choisi, n'en a pas : l'année ne suffit pas à le deviner."""
    ville = cle_ville(s["ville"] or "")
    connu = not ville or s["pays_hote"] or ville in PAYS_DES_VILLES
    ici = _DOUZE_PAYS.get(code_hote(s)) if connu else None
    return {"id": ici, "ville": DOUZE[ici]["ville"]} if ici else None


def _douze_du_decor(s) -> dict | None:
    """Celui du lieu dont parle l'habillage (le graphique, la 3D et la photo d'une édition ont le même) ; None : Cœurs et les habillages de l'hôte,
    qui ont celui de l'appli."""
    decor = dict(s).get("habillage") or ""
    lieu = cle_ville((CLINS.get(decor) or {}).get("ville") or "")
    ici = next((i for i in (decor, habillages.graphique_de(decor)) if i in DOUZE), None) or next((i for i, f in _DOUZE_FORMES if lieu and lieu in f), None)
    return {"id": ici, "ville": DOUZE[ici]["ville"]} if ici else None


_DOUZE_LIRE = {"ville": _douze_de_la_ville, "pays": _douze_du_pays, "decor": _douze_du_decor}


def douze_de(s) -> dict | None:
    """Le « 12 » de la soirée : celui que l'hôte a choisi (`douze_choix`), sinon le premier qui existe : la ville, le pays, le décor (1.82.1).
    Une ville dont ce n'est pas le « 12 » garde son nom dessous (`de` : la ville du « 12 » prêté). Aucun : le « 12 » de l'appli (None)."""
    choix, ville = _douze_choisi(s), (s["ville"] or "").strip()
    sien = _douze_de_la_ville(s)
    if choix == "decor":
        d = _douze_du_decor(s)                    # Cœurs : celui de l'appli, voulu
    else:
        d = next((x for c in (choix, *DOUZE_CHOIX) if (x := _DOUZE_LIRE[c](s))), None)
    if d and ville and (not sien or d["id"] != sien["id"]):
        return {"id": d["id"], "ville": ville, "de": d["ville"]}
    return d


def _douze_options(s) -> dict:
    """Ce que l'hôte peut choisir : { choix, options: [{ cle, id, ville }] } ; `id` vide : il n'y en a pas (pour le décor : celui de l'appli)."""
    options = [{"cle": c, **(_DOUZE_LIRE[c](s) or {"id": "", "ville": ""})} for c in DOUZE_CHOIX]
    return {"choix": _douze_choisi(s), "options": options, "montre": douze_de(s)}


@app.get("/api/soirees/{soiree_id}/douze")
def douze_choix_lire(soiree_id: int):
    with lecture(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        return {**_douze_options(s), "modifiable": s["etat"] in MODIFIABLE}


@app.put("/api/soirees/{soiree_id}/douze")
def douze_choisir(soiree_id: int, corps: dict = Body(...)):
    """Jusqu'au dévoilement ; l'écran le prend à sa lecture suivante, et l'ouverture déjà tournée est à refaire."""
    choix = str(corps.get("choix") or "")
    if choix not in DOUZE_CHOIX:
        raise HTTPException(422, "Choix inconnu.")
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        if s["etat"] not in MODIFIABLE:
            raise HTTPException(409, "Le dévoilement a commencé : le 12 ne change plus.")
        if choix != "decor" and not _DOUZE_LIRE[choix](s):
            raise HTTPException(422, "Cette soirée n'a pas ce 12.")
        cx.execute("UPDATE soiree SET douze_choix=? WHERE id=?", (choix, soiree_id))
        journal(cx, "douze_choisi", str(soiree_id), {"choix": choix})
        return {**_douze_options(_soiree(cx, soiree_id)), "modifiable": True}


def douze_a_l_ecran(s) -> dict | None:
    """Demande du propriétaire (29/12/2026) : avant le démarrage, le « 12 » classique ; celui de la ville une fois la soirée démarrée. Le
    générique, tourné d'avance, prend `douze_de`."""
    return douze_de(s) if s["etat"] != "brouillon" else None


def statuts_devines(pays: list[dict], concours: str, hote: str = "") -> list[dict]:
    """1.28 : une liste collée avant la 1.28 n'a pas de statut ; pour l'Eurovision (pas le Junior), les cinq grands
    sont connus d'avance. Une liste qui a au moins un statut les garde.
    1.55 : `hote` (code_hote) l'emporte sur la liste ; vide : la liste seule."""
    c = cle_pays(concours or "")
    if "eurovision" in c and "junior" not in c and not any(p.get("statut") for p in pays):
        pays = [{**p, "statut": "big5" if p["code"] in BIG5 else ""} for p in pays]
    if hote:
        pays = [{**p, "statut": "hote" if p["code"] == hote else ("big5" if p["code"] in BIG5 else "") if p.get("statut") == "hote" else p.get("statut", "")}
                for p in pays]
    return pays


def pays_hote(pays: list[dict], hote: str) -> dict | None:
    """1.54 : le pays hôte à montrer avant le logo quand il ne chante pas ce soir (demi-finale) ; None : il est dans la liste, ou inconnu.
    L'écran met son nom (lib/pays.js)."""
    if not hote or any(p.get("statut") == "hote" for p in pays):
        return None
    return {"code": hote, "nom": "", "statut": "hote", "couleurs": lumieres.drapeau(hote)["couleurs"]}


def _medias_ouverture(emission: str = "") -> dict:
    nom = _nom_generique(emission)
    v = _fichier_video(nom)
    son, hymne = _fichier_son("carte"), _son_de("hymne", emission)
    return {"hymne_nom": _nom_son("hymne", emission),          # 1.75 ; hors de `hymne`, dont dépend l'empreinte des films déjà tournés
            "generique": {"present": bool(v), "version": int(v.stat().st_mtime) if v else 0, "nom": nom},
            "son_carte": bool(son), "son_carte_version": int(son.stat().st_mtime) if son else 0,
            "tuiles": cfg().tuiles,
            # 1.26 : fond satellite (adresses des tuiles : photos IGN de la France, Sentinel-2 d'EOX pour le monde)
            "fond_carte": _reglage_auto("fond_carte"),
            "zooms_maisons": bool(_reglage_auto("zooms_maisons")),
            "signature": str(_reglage_auto("signature") or ""),
            # 1.28 : l'ouverture jouée (terre ou hymne), le fichier de l'hymne et le recalage des affichages
            "ouverture_style": _style_ouverture(),
            "terre_en_choix": cfg().terre_en_choix,          # 1.30
            "hymne": {"present": bool(hymne),
                      "version": int(hymne.stat().st_mtime) if hymne else 0,
                      # 1.75 : le décalage corrige le calage du repli ; un fichier calé pour lui-même n'en a pas besoin
                      "decalage_ms": 0 if _nom_son("hymne", emission) != "hymne" and _reglage_auto(f"hymne_reperes_{emission}")
                      else int(_reglage_auto("hymne_decalage_ms") or 0),
                      "reperes": json.loads(_calage("hymne_reperes", "hymne", emission) or "null"),      # 1.31
                      # la police déposée par l'hôte (Arsenica) ; 0 : Gloock, embarquée
                      "police": int(_fichier_police().stat().st_mtime) if _fichier_police() else 0},
            "satellite": {"france": cfg().satellite_france, "monde": cfg().satellite_monde}}


def _donnees_ouverture(soiree_id: int) -> dict:
    """Tout ce que l'écran qui joue l'ouverture doit savoir. Les lieux : carnet lu (dix minutes en mémoire) ; carnet
    injoignable ou trop ancien : aucun lieu, la séquence se joue sans zoom (les photos sont posées chez le propriétaire)."""
    with lecture(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        chansons = _chansons(cx, soiree_id)
        lignes = cx.execute(
            "SELECT p.id, i.id AS invite_id, i.prenom, i.jury, i.carnet_id, i.photo_arrivee, i.cartes_version FROM participation p JOIN invite i ON i.id=p.invite_id "
            "WHERE p.soiree_id=? AND p.etat != 'ecarte' ORDER BY i.prenom COLLATE NOCASE", (soiree_id,)).fetchall()
        # 1.59.1 : la photo prise à l'arrivée est dans le film : elle change son empreinte (et l'adresse du portrait)
        prises = {r["participation_id"]: r["ecran"] for r in cx.execute(
            "SELECT participation_id, ecran FROM photo WHERE soiree_id=? AND arrivee=1 AND ecran IS NOT NULL ORDER BY id", (soiree_id,))}
    for r in lignes:              # 1.62.1 : sans photo prise, celle choisie dans la régie ; en changer refait le passage du film
        if r["id"] not in prises and r["photo_arrivee"] and _fichier_arrivee(r["invite_id"]).is_file():
            prises[r["id"]] = "choisie-" + hashlib.sha256(r["photo_arrivee"].encode()).hexdigest()[:12]
    lieux, chez_moi = {}, None
    if carnet.regle(cfg()):
        try:
            lieux = {p["carnet_id"]: p.get("lieu") for p in carnet.personnes(cfg())}
            moi = carnet.moi(cfg())
            chez_moi = (moi or {}).get("lieu")
        except Exception as e:                   # carnet éteint : l'ouverture se joue quand même, sans zoom
            logging.getLogger("douze-points").info("Ouverture sans lieux (%s)", type(e).__name__)
    invites = [{"id": r["id"], "prenom": r["prenom"], "jury": bool(r["jury"]),
                "lieu": lieux.get(str(r["carnet_id"])) if r["carnet_id"] else None,
                "portrait": f"/api/soirees/{soiree_id}/invites/{r['id']}/portrait" + (f"?v={prises[r['id']]}-c{ecran.CADRAGE}" if r["id"] in prises else "")} for r in lignes]
    groupes, sans = grouper_lieux(invites, chez_moi)
    pays = statuts_devines(_pays_de_la_soiree(chansons), s["concours"], code_hote(s))
    d = {"soiree_id": soiree_id, "nom": s["nom"], "essai": False, "notre_pays": notre_pays() or "FR",
         "pays": pays, "hote": pays_hote(pays, code_hote(s)),
         # 1.28 : le logo de la soirée (ouverture de l'hymne) et la photo de l'apéro (« tous ensemble »)
         "logo": f"/api/soirees/{soiree_id}/image/logo?v={s['logo']}" if s["logo"] else "",
         "apero": f"/api/soirees/{soiree_id}/image/apero?v={s['apero']}" if s["apero"] else "",
         "logo_plaque": _images(s)["logo_plaque"], "titre_lignes": titre_lignes(s), "douze": douze_de(s), "habillage": _habillage(s, codes=[c["code"] for c in _pays_de_la_soiree(chansons)]), "invites": invites, "groupes": groupes, "sans_lieu": sans,
         "chez_moi": chez_moi, **_medias_ouverture(s["emission"]), "etat": _etat_ouverture(soiree_id)}
    d["arrivees"] = sorted(prises[r["id"]] for r in lignes if r["id"] in prises)
    # 1.65 : ses photos taguées ont changé ici : le passage des invités se retourne, pas le reste du film
    d["arrivees"] += sorted(f"cartes-{r['id']}-{r['cartes_version']}" for r in lignes if r["cartes_version"])
    if d["arrivees"]:              # 1.66 : cadrées sur le visage ; un film d'avant refait le passage des invités
        d["arrivees"].append(f"cadrage-{ecran.CADRAGE}")
    d["empreinte"] = empreinte_film(d)
    d["empreinte_base"] = empreinte_base(d)          # 1.39 : la même, sans la photo apéro
    d["empreinte_socle"] = empreinte_socle(d)        # 1.59.1 : ni celles des arrivées
    _rappeler_film(soiree_id, d["empreinte"], s["habillage"] or "")          # 1.58
    d["film"] = _etat_film(soiree_id, d["empreinte"], d["empreinte_base"], d["empreinte_socle"])
    d["film"]["raccord"] = d["film"]["raccord"] if d["ouverture_style"] == "hymne" else False
    return d


AUCUN_CACHE = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}


@app.get("/api/soirees/{soiree_id}/ouverture")
def ouverture_lire(soiree_id: int):
    """1.21 : les données de l'ouverture (session de l'hôte seulement, jamais gardées par le navigateur)."""
    return JSONResponse(_donnees_ouverture(soiree_id), headers=AUCUN_CACHE)


@app.post("/api/soirees/{soiree_id}/ouverture/lancer")
def ouverture_lancer(soiree_id: int, corps: dict = Body(default={})):
    """« Tout le monde est là » : l'ouverture part si elle n'a jamais été jouée pour cette soirée (`lancer` vrai) ;
    sinon `lancer` faux (l'écran montre directement le mode d'emploi). `rejouer` (icône « redémarrer ») la rejoue."""
    rejouer = bool(corps.get("rejouer"))
    with base(cfg().data) as cx:
        s = _soiree(cx, soiree_id)
        if s["etat"] not in ("brouillon", "ouverte"):
            return {"lancer": False, "version": _ouverture(soiree_id)["version"]}
        if s["ouverture_le"] and not rejouer:
            return {"lancer": False, "version": _ouverture(soiree_id)["version"]}
        if _hymne_manquant(s["emission"]):          # 1.30 : pas d'ouverture sans hymne ; elle partira quand le fichier sera déposé
            return {"lancer": False, "version": _ouverture(soiree_id)["version"], "manque": "hymne"}
        cx.execute("UPDATE soiree SET ouverture_le=? WHERE id=?", (maintenant(), soiree_id))
        journal(cx, "ouverture", str(soiree_id), {"rejouee": rejouer})
    o = _ouverture(soiree_id)
    with o["verrou"]:
        o.update(version=o["version"] + 1, etape="generique", saut=0, geste="")
        version = o["version"]
    if s["etat"] == "ouverte":                 # 1.46 : lancée aussi par un appareil (« Jouer sur cet appareil »)
        with DEROULE_VERROU:
            if _deroule_ligne(soiree_id)["phase"] in ("accueil", "depart"):
                _deroule_poser(soiree_id, "ouverture")
    return {"lancer": True, "version": version}


@app.post("/api/soirees/{soiree_id}/ouverture/etape")
def ouverture_etape(soiree_id: int, corps: dict = Body(...)):
    """L'écran qui joue l'ouverture annonce son étape (la télécommande et l'aperçu la lisent dans GET /api/tele).
    Une version périmée (séquence relancée entre-temps) est ignorée."""
    etape = str(corps.get("etape") or "")
    if etape not in OUVERTURE_ETAPES:
        raise HTTPException(422, "Étape inconnue.")
    o = _ouverture(soiree_id)
    with o["verrou"]:
        if corps.get("version") == o["version"]:
            o["etape"] = etape
        return _etat_ouverture(soiree_id)


def _porter(soiree_id: int, choisi: str, codes: list) -> dict:
    """1.69.1 : l'habillage et le « 12 » de l'essai de l'ouverture."""
    with lecture(cfg().data) as cx:
        s = dict(_soiree(cx, soiree_id)) if soiree_id else {"concours": "Eurovision", "annee": 0, "ville": "", "pays_hote": ""}
        s |= _habillage_essai(cx, choisi)
    return {"habillage": _habillage(s, codes=codes), "douze": douze_de(s)}


@app.get("/api/ouverture/essai")
def ouverture_essai(soiree_id: int = 0, habillage: str | None = None):
    """Réglages › « Essayer l'ouverture » : la séquence avec les invités et les lieux d'une soirée (pour vérifier les
    zooms avant le jour J), ou, sans soirée, des invités et des lieux inventés. Rien n'est écrit."""
    if soiree_id:
        d = _donnees_ouverture(soiree_id)
        if habillage is not None and habillage != ((d["habillage"] or {}).get("id") or ""):          # 1.69.1 : joué en direct, jamais le film de l'autre
            d = {**d, **_porter(soiree_id, habillage, [p["code"] for p in d["pays"]]), "film": {"present": False, "a_jour": False, "raccord": False, "entier": None}}
        return JSONResponse({**d, "essai": True, "etat": {"version": 0, "etape": "fini", "saut": 0, "geste": ""}},
                            headers=AUCUN_CACHE)
    invites = [{"id": -(i + 1), "prenom": prenom, "jury": jury, "portrait": "",
                "lieu": {"lat": lat, "lon": lon, "precision": "ville"} if lat is not None else None}
               for i, (prenom, jury, lat, lon) in enumerate(ESSAI_INVITES)]
    chez_moi = {"lat": 46.0, "lon": 2.0, "precision": "ville"}
    groupes, sans = grouper_lieux(invites, chez_moi)
    pays = [{"code": c, "nom": c, **{k: v for k, v in (("couleurs", lumieres.drapeau(c)["couleurs"]),
                                                       ("sens", lumieres.drapeau(c)["sens"]))}} for c in ESSAI_PAYS]
    pays = statuts_devines(pays, "Eurovision")          # 1.28 : le défilé de l'hymne regroupe les Big 5
    return JSONResponse({"soiree_id": 0, "nom": "Essai de l'ouverture", "essai": True, "notre_pays": notre_pays() or "FR",
                         "pays": pays, "logo": "", "apero": "", "invites": invites, "groupes": groupes, "sans_lieu": sans, "chez_moi": chez_moi,
                         **_porter(0, habillage or "", ESSAI_PAYS), **_medias_ouverture(), "etat": {"version": 0, "etape": "fini", "saut": 0, "geste": ""}},
                        headers=AUCUN_CACHE)


# ---------------------------------------------------------------- 1.28 : les photos « carte postale » de l'hymne
# Choix du propriétaire (19/12/2026) : autour du prénom de chaque invité, des photos où Immich le reconnaît et qui portent le
# tag des réglages (« 12points » par défaut), tirées au hasard. Immich n'est appelé que par le serveur ; l'écran reçoit
# des adresses de vignettes servies ici, seulement pour les photos tirées (aucune autre photo ne passe).
CARTES_PAR_INVITE = 4          # 1.28.3 : quatre places autour du prénom
VIGNETTES: dict[str, float] = {}             # id de photo Immich tirée → moment du tirage
VIGNETTES_MAX = 400


def _autoriser_vignette(asset: str) -> None:
    if len(VIGNETTES) >= VIGNETTES_MAX and asset not in VIGNETTES:
        del VIGNETTES[min(VIGNETTES, key=VIGNETTES.get)]
    VIGNETTES[asset] = time.monotonic()


@app.get("/api/soirees/{soiree_id}/ouverture/cartes")
def ouverture_cartes(soiree_id: int):
    """Pour chaque invité (id de participation) : les adresses de ses photos « carte postale » (vide sans Immich, sans
    tag, sans personne Immich liée dans carnet, ou sans photo). `message` dit pourquoi il n'y en a aucune."""
    tag_nom = str(_reglage_auto("hymne_tag") or "").strip()
    if not tag_nom:
        return {"cartes": {}, "message": "Aucun tag réglé (Habillage › Sons communs)."}
    if not immich.regle(cfg()) or not carnet.regle(cfg()):
        return {"cartes": {}, "message": "Immich ou carnet n'est pas relié."}
    with lecture(cfg().data) as cx:
        _soiree(cx, soiree_id)
        lignes = cx.execute("SELECT p.id, i.carnet_id FROM participation p JOIN invite i ON i.id=p.invite_id "
                            "WHERE p.soiree_id=? AND p.etat != 'ecarte'", (soiree_id,)).fetchall()
    try:
        personnes = {str(p.get("carnet_id")): p.get("immich_id") for p in carnet.personnes(cfg())}
        tag = immich.tag_id(cfg(), tag_nom)
        cartes = {}
        for r in lignes:
            personne = personnes.get(str(r["carnet_id"])) if r["carnet_id"] else None
            if not personne:
                continue
            ids = immich.au_hasard(cfg(), personne, tag, CARTES_PAR_INVITE) if tag else []
            # 1.72 (demande du propriétaire du 31/12/2026) : trop peu de photos avec le tag : les plus appropriées des autres complètent
            if len(ids) < CARTES_PAR_INVITE:
                ids += [x for x in immich.completer(cfg(), personne, CARTES_PAR_INVITE + len(ids)) if x not in ids][:CARTES_PAR_INVITE - len(ids)]
            for a in ids:
                _autoriser_vignette(a)
            cartes[str(r["id"])] = [f"/api/ouverture/vignettes/{a}" for a in ids]
    except (immich.ImmichErreur, httpx.HTTPError) as e:
        logging.getLogger("douze-points").info("Cartes postales de l'hymne : %s", type(e).__name__)
        return {"cartes": {}, "message": "Immich ou carnet ne répond pas."}
    dit = f"Le tag « {tag_nom} » n'existe pas dans Immich." if not tag else "" if any(cartes.values()) else "Aucune photo trouvée avec ce tag."
    return JSONResponse({"cartes": cartes, "message": dit},
                        headers=AUCUN_CACHE)


@app.get("/api/ouverture/vignettes/{asset}")
def ouverture_vignette(asset: str):
    """Une photo tirée pour l'hymne (seulement celles-là), en taille d'aperçu."""
    if asset not in VIGNETTES:
        raise HTTPException(404, "Photo inconnue.")
    try:
        trouve = immich.vignette(cfg(), asset)
    except (immich.ImmichErreur, httpx.HTTPError):
        raise HTTPException(502, "Immich ne répond pas.")
    if not trouve:
        raise HTTPException(404, "Photo inconnue.")
    octets, genre = trouve
    return Response(octets, media_type=genre, headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"})


# ---------------------------------------------------------------- 1.22 : le film de l'ouverture, préparé avant
# Choix du propriétaire (12/12/2026, dossier douze-points-1.22.0-film-dossier.md) : le navigateur du PC filme l'ouverture
# image par image avant la soirée (faisceaux → zooms → convergence → plongée, musique de la carte comprise), chaque
# image n'étant prise qu'une fois ses cartes chargées ; le film est joué à la place de l'animation en direct. Si ce qui
# le compose a changé depuis (invités, lieux, pays, musique, fonds de carte : l'empreinte), il est « à refaire » et
# l'animation en direct reprend. Rangé dans <données>/films/ (session de l'hôte seulement : les maisons des proches y
# sont), supprimé avec la soirée.
FILM_MAX = 400 * 1024 * 1024


def empreinte_film(d: dict) -> str:
    """Ce qui change le film : si l'un de ces éléments bouge, le film est à refaire."""
    contenu = {
        "pays": [(p["code"], p["couleurs"]) for p in d["pays"]],
        "invites": [(g["id"], g["prenom"], g["jury"]) for g in d["invites"]],
        "groupes": [(gr["lieu"], gr["invites"]) for gr in d["groupes"]],
        "sans": d["sans_lieu"], "chez_moi": d["chez_moi"], "notre": d["notre_pays"],
        "son": d.get("son_carte_version", 0), "tuiles": d.get("tuiles", ""), "format": 13,   # 1.67 : les cœurs au contour du 12, la photo dans la pierre ; 1.58 : le décor au plus près des textes ; 1.24 : vue de la France ; 1.24.2 : faisceaux élargis ; 1.25 : tour à 360° ; 1.26 : minute pile ; 1.27 : Terre la nuit ; 1.40 : Big 5 et hôte sur un écran ; 1.45 : le 12 parmi les cœurs ; 1.48 : tout en cœurs ; 1.48.2 : photo apéro entière, allées entre les drapeaux ; 1.54.0 : musique jamais coupée, pays hôte connu par l'année
        "fond": d.get("fond_carte", "dessin"), "zooms": bool(d.get("zooms_maisons")),
        # 1.28 : l'hymne (fichier, recalage), le nom, le logo, l'apéro et les statuts changent le film
        "style": d.get("ouverture_style", "terre"), "hymne": d.get("hymne", {}), "nom": d.get("nom", ""),
        "logo": d.get("logo", ""), "logo_plaque": d.get("logo_plaque", ""), "titre_lignes": d.get("titre_lignes", []),
        "apero": d.get("apero", ""), "statuts": [p.get("statut", "") for p in d["pays"]],
        "artistes": [p.get("artiste", "") for p in d["pays"]],
    }
    if d.get("signature"):          # 1.67
        contenu["signature"] = d["signature"]
    if d.get("hote"):
        contenu["hote"] = d["hote"]["code"]
    if d.get("arrivees"):           # 1.59.1 : rien de plus sans photo d'arrivée : les films déjà tournés restent bons
        contenu["arrivees"] = d["arrivees"]
    if d.get("douze"):              # 1.62 : le « 12 » de la ville ; rien de plus sans lui
        contenu["douze"] = d["douze"]["id"]
    if d.get("habillage"):          # 1.51 : rien de plus pour « Cœurs » : les films déjà tournés restent bons
        contenu["habillage"] = d["habillage"]
        if d["habillage"] and habillages.a_scene(d["habillage"]):          # 1.79.1 : les photos des invités à côté de leur portrait ; 1.59.1 : drapeaux nets
            contenu["volume"] = 3
    return hashlib.sha256(json.dumps(contenu, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]


def empreinte_base(d: dict) -> str:
    """1.39 : l'empreinte sans la photo apéro. Un film qui a la même base ne diffère que par « tous ensemble » : le PC
    ne refait que ce passage (lib/filmHymne.js)."""
    return empreinte_film({**d, "apero": ""})


def empreinte_socle(d: dict) -> str:
    """1.59.1 : sans aucune photo prise pendant la soirée. Un film de même socle ne diffère que des invités au 12 : le PC refait ce passage."""
    return empreinte_film({**d, "apero": "", "arrivees": []})


def _dossier_films():
    return cfg().data / "films"


def _fichiers_film(soiree_id: int):
    d = _dossier_films()
    return d / f"ouverture-{soiree_id}.webm", d / f"ouverture-{soiree_id}.json"


def _etat_film(soiree_id: int, empreinte: str, base_film: str = "", socle: str = "") -> dict:
    f, m = _fichiers_film(soiree_id)
    if not f.is_file() or not m.is_file():
        return {"present": False, "a_jour": False, "raccord": False, "entier": None}
    try:
        meta = json.loads(m.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"present": False, "a_jour": False, "raccord": False, "entier": None}
    a_jour = meta.get("empreinte") == empreinte
    # 1.39 : seul le passage de la photo apéro est à refaire (un film d'avant la 1.39 n'a pas de `base` : fait sans photo
    # apéro, son empreinte est justement la base)
    raccord = bool(base_film) and not a_jour and base_film in (meta.get("base"), meta.get("empreinte"))
    if socle and not a_jour and not raccord and socle in (meta.get("socle"), meta.get("base"), meta.get("empreinte")):
        raccord = "invites"
    return {"present": True, "a_jour": a_jour, "raccord": raccord, "duree": meta.get("duree", 0),
            "reperes": meta.get("reperes", {}), "fait_le": meta.get("fait_le", ""), "taille": f.stat().st_size,
            "incompletes": meta.get("incompletes", 0), "version": int(f.stat().st_mtime),
            "entier": _etat_entier(soiree_id) if a_jour else None}      # 1.58 : le générique et l'ouverture en un seul film


# 1.58 (demandes du propriétaire du 28/12/2026) : un seul film, le générique déposé puis l'ouverture (app/montage.py), et un film
# gardé par habillage : en changer, puis revenir, ne refait rien. Les trois derniers restent, tous effacés avec la soirée.
FILMS_GARDES = 3
MONTAGE_VERROU = threading.Lock()              # un seul travail de ffmpeg à la fois
FILMS_VERROU = threading.Lock()                # les échanges de fichiers entre habillages


def _fichiers_entier(soiree_id: int):
    d = _dossier_films()
    return d / f"ouverture-{soiree_id}-entier.webm", d / f"ouverture-{soiree_id}-entier.json"


def _version_fichier(f) -> str:
    st = f.stat()
    return f"{st.st_mtime_ns}-{st.st_size}"


def _etat_entier(soiree_id: int) -> dict | None:
    """Le film entier, seulement s'il est fait du générique et de l'ouverture d'aujourd'hui."""
    f, m = _fichiers_entier(soiree_id)
    film, g = _fichiers_film(soiree_id)[0], _fichier_generique(soiree_id)
    try:
        if not g or not f.is_file():
            return None
        meta = json.loads(m.read_text(encoding="utf-8"))
        if meta.get("film") != _version_fichier(film) or meta.get("generique") != _version_fichier(g):
            return None
        return {"version": int(f.stat().st_mtime), "decalage": float(meta["decalage"]), "duree": float(meta["duree"]), "taille": f.stat().st_size}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _montages() -> dict:
    return ETAT.setdefault("montages", {})


def _generique_pret(generique, f: dict):
    """Le générique au format du film (gardé tant que le générique ne change pas)."""
    dossier = cfg().data / "montage"
    dossier.mkdir(parents=True, exist_ok=True)
    pret = dossier / f"generique-{_version_fichier(generique)}-{f['codec']}-{f['largeur']}x{f['hauteur']}-{f['fps']}.webm"
    if not pret.is_file():
        montage.mettre_au_format(generique, pret, f)
    actuels = {_version_fichier(g) for g in (generique, *map(_fichier_video, GENERIQUES)) if g}
    for x in dossier.glob("generique-*.webm"):          # un ancien générique
        if not any(x.name.startswith(f"generique-{v}-") for v in actuels):
            x.unlink(missing_ok=True)
    return pret


def _monter(soiree_id: int) -> None:
    generique, (film, _) = _fichier_generique(soiree_id), _fichiers_film(soiree_id)
    if not generique or not film.is_file() or _etat_entier(soiree_id):
        return
    entier, meta = _fichiers_entier(soiree_id)
    with MONTAGE_VERROU:
        versions = {"film": _version_fichier(film), "generique": _version_fichier(generique)}
        meta.unlink(missing_ok=True)                    # pendant l'échange, l'écran joue les deux l'un après l'autre
        r = montage.coller(_generique_pret(generique, montage.decrire(film)), film, entier)
        meta.write_text(json.dumps({**versions, **r}), encoding="utf-8")


def _monter_en_fond(soiree_id: int) -> None:
    """Colle le générique et l'ouverture, hors de la requête. Un échec se note dans le journal du conteneur : l'écran s'en passe."""
    if not _fichier_generique(soiree_id) or not _fichiers_film(soiree_id)[0].is_file():
        return
    marque = secrets.token_hex(4)
    _montages()[soiree_id] = marque

    def travail():
        try:
            _monter(soiree_id)
        except (montage.MontageErreur, OSError, HTTPException, KeyError) as e:           # KeyError : l'appli s'arrête
            if "cfg" not in ETAT:
                return
            logging.getLogger("douze-points").warning("Film entier non monté (soirée %s) : %s", soiree_id, e)
        finally:
            if _montages().get(soiree_id) == marque:
                _montages().pop(soiree_id, None)
    threading.Thread(target=travail, daemon=True).start()


def _preparer_generique(nom: str) -> None:
    """Un générique vient d'être déposé : le mettre tout de suite au format habituel du film (le plus long du travail)."""
    def travail():
        try:
            with MONTAGE_VERROU:
                if "cfg" in ETAT and (g := _fichier_video(nom)):
                    _generique_pret(g, {"codec": "vp9", "largeur": 1920, "hauteur": 1080, "fps": 30})
        except (montage.MontageErreur, OSError) as e:
            logging.getLogger("douze-points").warning("Générique non préparé : %s", e)
    threading.Thread(target=travail, daemon=True).start()


def _film_en_fond(soiree_id: int) -> None:
    """Au lancement et au mode d'emploi : le film de l'ouverture se met à jour s'il ne l'est pas (un écran du PC le tourne), puis
    le générique s'y colle. Lire les lieux peut attendre carnet : jamais dans la requête."""
    def travail():
        try:
            film = _donnees_ouverture(soiree_id)["film"]
            if film["a_jour"]:
                if not film["entier"]:
                    _monter_en_fond(soiree_id)
                return
            with base(cfg().data) as cx:
                demande = _soiree(cx, soiree_id)["film_demande"]
                t = _tournages()
                with t["verrou"]:
                    epuisee = bool(demande) and _suivi(t, soiree_id, demande)["essais"] >= TOURNAGE_ESSAIS
                if not demande or epuisee:
                    _demander_film(cx, soiree_id)
        except (HTTPException, sqlite3.Error, KeyError) as e:
            logging.getLogger("douze-points").info("Film de l'ouverture : %s", type(e).__name__)
    threading.Thread(target=travail, daemon=True).start()


def _film_se_prepare(soiree_id: int) -> dict | None:
    """Ce qui se prépare en ce moment pour cette soirée : { etat: tournage | montage, pourcent }. Une demande que personne ne tourne
    (aucun PC capable) n'est jamais attendue."""
    if soiree_id in _montages():
        return {"etat": "montage", "pourcent": 100}
    with lecture(cfg().data) as cx:
        r = cx.execute("SELECT film_demande FROM soiree WHERE id=?", (soiree_id,)).fetchone()
    if not r or not r["film_demande"]:
        return None
    t = _tournages()
    with t["verrou"]:
        p = _suivi(t, soiree_id, r["film_demande"])
        return {"etat": "tournage", "pourcent": int(p["pourcent"]), "mesures": list(p.get("mesures", ()))} if _pris(p) else None


FILM_FIN_S = 5.0          # 1.69.2 : après la dernière image : l'envoi au NAS et le collage du générique


def _film_reste(film: dict | None) -> float | None:
    """1.69.2 : les secondes qu'il faut encore au film, d'après son avancée des douze dernières ; None : on ne sait pas dire."""
    if not film:
        return None
    if film["etat"] == "montage":
        return FILM_FIN_S
    m = film.get("mesures") or []
    if len(m) < 2 or m[-1][0] - m[0][0] < 2 or m[-1][1] - m[0][1] < 3:
        return None
    (t0, p0), (t1, p1) = m[0], m[-1]
    return max(0.0, (95 - p1) * (t1 - t0) / (p1 - p0) - (time.monotonic() - t1)) + FILM_FIN_S          # 95 % : toutes les images sont faites


def _archives_film(soiree_id: int) -> list:
    """Les films des autres habillages, le plus récent d'abord : (vidéo, fiche, ce que dit la fiche)."""
    sortie = []
    for m in _dossier_films().glob(f"ouverture-{soiree_id}--*.json"):
        try:
            meta = json.loads(m.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            meta = {}
        if m.with_suffix(".webm").is_file():
            sortie.append((m.with_suffix(".webm"), m, meta))
    return sorted(sortie, key=lambda x: str(x[2].get("fait_le", "")), reverse=True)


def _ranger_film(soiree_id: int, habillage: str) -> None:
    """Avant qu'un film de l'habillage `habillage` prenne la place : celui d'un autre habillage est mis de côté."""
    f, m = _fichiers_film(soiree_id)
    if not f.is_file() or not m.is_file():
        return
    try:
        meta = json.loads(m.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if "habillage" in meta and meta["habillage"] != habillage and re.fullmatch(r"[0-9a-f]{20}", str(meta.get("empreinte"))):
        cote = f.with_name(f"ouverture-{soiree_id}--{meta['empreinte']}.webm")
        f.replace(cote)
        m.replace(cote.with_suffix(".json"))


def _elaguer_films(soiree_id: int, habillage: str) -> None:
    garder = 0
    for f, m, meta in _archives_film(soiree_id):
        garder += meta.get("habillage") != habillage
        if meta.get("habillage") == habillage or garder >= FILMS_GARDES:
            f.unlink(missing_ok=True)
            m.unlink(missing_ok=True)


def _rappeler_film(soiree_id: int, empreinte: str, habillage: str) -> None:
    """Revenir à un habillage déjà tourné : son film reprend sa place, sans rien refaire."""
    with FILMS_VERROU:
        f, m = _fichiers_film(soiree_id)
        cote = f.with_name(f"ouverture-{soiree_id}--{empreinte}.webm")
        if not cote.is_file() or not cote.with_suffix(".json").is_file():
            return
        _ranger_film(soiree_id, habillage)
        cote.replace(f)
        cote.with_suffix(".json").replace(m)


def _nombre(texte: str, nom: str, maxi: float) -> float:
    try:
        v = float(texte)
    except (TypeError, ValueError):
        raise HTTPException(422, f"{nom} invalide.")
    if not (0 <= v <= maxi):
        raise HTTPException(422, f"{nom} invalide.")
    return v


@app.put("/api/soirees/{soiree_id}/ouverture/film")
async def film_deposer(soiree_id: int, request: Request, empreinte: str = "", duree: str = "0", reperes: str = "{}",
                       incompletes: int = 0, base_film: str = "", socle: str = ""):
    """Le film tourné par le navigateur du PC (WebM, en flux, 400 Mo au plus), avec l'empreinte des données qui ont
    servi au tournage, sa durée (s) et ses repères (s depuis le début : zooms, convergence, plongee)."""
    with lecture(cfg().data) as cx:
        habillage = _soiree(cx, soiree_id)["habillage"] or ""
    if not re.fullmatch(r"[0-9a-f]{20}", empreinte or ""):
        raise HTTPException(422, "Empreinte invalide.")
    if any(x and not re.fullmatch(r"[0-9a-f]{20}", x) for x in (base_film, socle)):
        raise HTTPException(422, "Empreinte invalide.")
    d = _nombre(duree, "Durée", 900)
    try:
        r = json.loads(reperes)
        r = {k: round(_nombre(r[k], "Repère", 900), 3) for k in ("zooms", "convergence", "tour", "plongee") if k in r}   # 1.25 : tour
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(422, "Repères invalides.")
    annonce = request.headers.get("content-length")
    if annonce and annonce.isdigit() and int(annonce) > FILM_MAX:
        raise HTTPException(413, "Film trop lourd : 400 Mo au plus.")
    dossier = _dossier_films()
    dossier.mkdir(parents=True, exist_ok=True)
    f, m = _fichiers_film(soiree_id)
    temporaire = dossier / f".envoi-{soiree_id}-{secrets.token_hex(6)}"
    taille, debut = 0, b""
    try:
        with open(temporaire, "wb") as sortie:
            async for morceau in request.stream():
                taille += len(morceau)
                if taille > FILM_MAX:
                    raise HTTPException(413, "Film trop lourd : 400 Mo au plus.")
                if len(debut) < 4:
                    debut += morceau[:4]
                sortie.write(morceau)
        if _type_video(debut + b"\0" * 8) != "webm":
            raise HTTPException(415, "Le film doit être une vidéo WebM.")
        with FILMS_VERROU:                     # 1.58 : un film gardé par habillage
            _ranger_film(soiree_id, habillage)
            temporaire.replace(f)
            _elaguer_films(soiree_id, habillage)
    finally:
        temporaire.unlink(missing_ok=True)
    m.write_text(json.dumps({"habillage": habillage, "empreinte": empreinte, "base": base_film, "socle": socle, "duree": round(d, 3), "reperes": r, "fait_le": maintenant(),
                             "incompletes": max(0, int(incompletes))}, ensure_ascii=False), encoding="utf-8")
    with base(cfg().data) as cx:
        journal(cx, "film_ouverture", str(soiree_id), {"taille": taille, "duree": round(d, 1)})
    _monter_en_fond(soiree_id)                 # 1.58 : avant de rendre la demande : le mode d'emploi attend les deux d'affilée
    await asyncio.to_thread(_demande_servie, soiree_id)
    return _etat_film(soiree_id, empreinte)


@app.get("/api/soirees/{soiree_id}/ouverture/film")
def film_lire(soiree_id: int, entier: bool = False):
    f, _ = _fichiers_entier(soiree_id) if entier else _fichiers_film(soiree_id)
    if not f.is_file():
        raise HTTPException(404, "Pas de film de l'ouverture.")
    return FileResponse(f, media_type="video/webm", headers={"Cache-Control": "private, no-cache"})


def _effacer_films(soiree_id: int) -> None:
    for x in (*_fichiers_film(soiree_id), *_fichiers_entier(soiree_id), *_dossier_films().glob(f"ouverture-{soiree_id}--*")):
        x.unlink(missing_ok=True)


@app.delete("/api/soirees/{soiree_id}/ouverture/film")
def film_retirer(soiree_id: int):
    _effacer_films(soiree_id)
    with base(cfg().data) as cx:
        journal(cx, "film_retire", str(soiree_id))
    return {"present": False, "a_jour": False}


# ---------------------------------------------------------------- 1.39 : le film refait tout seul après la photo apéro
# Demande du propriétaire (23/12/2026) : la photo apéro arrive en dernier ; la vidéo se fait aussitôt. Le NAS ne fabrique pas
# de vidéo (décision du 12/12/2026) : il note une demande (`soiree.film_demande`, un jeton neuf par photo), et un écran
# de l'hôte ouvert sur le PC (régie ou écran télé, en https) la prend, tourne et dépose le film. Une seule page à la
# fois : celle qui tourne donne des nouvelles ; muette depuis TOURNAGE_MUET_S, sa place est libre.
TOURNAGE_MUET_S = 45.0
TOURNAGE_ESSAIS = 3                       # par demande : ensuite, « Refaire la vidéo » à la main
TOURNAGE_ETATS = ("brouillon", "ouverte", "devoilee")      # pas pendant le dévoilement (le PC est sur la télé)
ATTENTE_DEMANDE_MAX_S = 8.0


def _tournages() -> dict:
    return ETAT.setdefault("tournages", {"verrou": threading.Lock(), "par_soiree": {}})


def _demander_film(cx, soiree_id: int) -> None:
    """Dans la transaction de la photo apéro. Seulement pour l'hymne : sans son fichier, aucun film possible."""
    r = cx.execute("SELECT emission FROM soiree WHERE id=?", (soiree_id,)).fetchone()
    if _style_ouverture() == "hymne" and r and _son_de("hymne", r["emission"]):
        cx.execute("UPDATE soiree SET film_demande=? WHERE id=?", (secrets.token_hex(6), soiree_id))


def _demande_servie(soiree_id: int) -> None:
    """Un film vient d'arriver : s'il est à jour, la demande est servie ; sinon (une photo de plus entre-temps), elle reste."""
    try:
        if not _donnees_ouverture(soiree_id)["film"]["a_jour"]:
            return
        with base(cfg().data) as cx:
            cx.execute("UPDATE soiree SET film_demande=NULL WHERE id=?", (soiree_id,))
    except HTTPException:                     # soirée supprimée pendant l'envoi
        return
    _tournages()["par_soiree"].pop(soiree_id, None)


def _suivi(t: dict, soiree_id: int, demande: str) -> dict:
    """Sous le verrou : le suivi de la demande en cours (remis à zéro pour une demande neuve)."""
    p = t["par_soiree"].get(soiree_id)
    if not p or p["demande"] != demande:
        p = t["par_soiree"][soiree_id] = {"demande": demande, "onglet": "", "vu": 0.0, "pourcent": 0, "essais": 0, "erreur": ""}
    return p


def _pris(p: dict) -> bool:
    return bool(p["onglet"]) and time.monotonic() - p["vu"] < TOURNAGE_MUET_S


def _tele_joue() -> bool:
    """1.62 (remarque du propriétaire du 29/12/2026 : l'arrivée saccadait) : une arrivée ou le générique est à l'écran, peut-être dans une
    autre fenêtre du même PC : le film attend, la carte graphique est à la télé."""
    t = ETAT.get("tele")                     # demandé sans arrêt par le PC : jamais de lecture de la base pour ça
    return t is not None and horloge_tele() - t["joue"] < 4.0


def _place_au_film(soiree_id: int) -> bool:
    """1.82 : pendant une soirée, le PC ne tourne que pour elle (la photo de l'apéro et les arrivées refont son ouverture pendant le mode
    d'emploi) ; le film d'une autre attend."""
    t = ETAT.get("tele")
    if t is None or t["soiree_id"] in (None, soiree_id) or not _ecran_present(t["soiree_id"]):
        return True
    try:                                     # les jumeaux de vote : tout est dévoilé, une soirée laissée là ne retient plus les autres
        return _deroule_ligne(t["soiree_id"])["phase"] in ("programmation", "jumeaux", "conclusion")
    except HTTPException:
        return True


def _film_a_tourner() -> dict:
    if _tele_joue():
        return {"soiree_id": None}
    if (video := _video_a_tourner()):          # 1.70 : pendant l'émission, elle passe devant
        return {"soiree_id": None, "devoilement": video}
    with lecture(cfg().data) as cx:
        rangs = cx.execute("SELECT id, film_demande FROM soiree WHERE film_demande IS NOT NULL AND cloturee_le IS NULL "
                           f"AND etat IN ({','.join('?' * len(TOURNAGE_ETATS))}) ORDER BY id DESC", TOURNAGE_ETATS).fetchall()
    rangs = [r for r in rangs if _place_au_film(r["id"])]
    t = _tournages()
    with t["verrou"]:
        for r in rangs:
            p = _suivi(t, r["id"], r["film_demande"])
            if not _pris(p) and p["essais"] < TOURNAGE_ESSAIS:
                return {"soiree_id": r["id"], "demande": r["film_demande"]}
    return {"soiree_id": None}


# 1.69.1 (demande du propriétaire du 29/12/2026) : la vidéo se prépare d'avance. Une soirée proche, pas encore commencée, dont le film n'est
# pas à jour et dont rien n'a bougé depuis AVANCE_STABLE_S : il est demandé, une seule fois pour ce contenu ; un écran du PC le tourne.
AVANCE_JOURS, AVANCE_STABLE_S, AVANCE_PAUSE_S = 7, 180.0, 60.0


def _film_d_avance() -> None:
    a = ETAT.setdefault("film_avance", {"vu": -1e9, "stable": {}, "fait": set(), "verrou": threading.Lock()})
    with a["verrou"]:
        if time.monotonic() - a["vu"] < AVANCE_PAUSE_S:
            return
        a["vu"] = time.monotonic()
    if _style_ouverture() != "hymne":
        return
    jour = date.today()
    with lecture(cfg().data) as cx:
        proches = [r["id"] for r in cx.execute("SELECT id FROM soiree WHERE etat='brouillon' AND test=0 AND cloturee_le IS NULL AND film_demande IS NULL AND date BETWEEN ? AND ?",
                                               (jour.isoformat(), (jour + timedelta(days=AVANCE_JOURS)).isoformat()))]
    for sid in proches:
        try:
            d = _donnees_ouverture(sid)
        except HTTPException:
            continue
        cle = (sid, d["empreinte"])
        if not d["hymne"]["present"] or not d["pays"] or not d["invites"] or d["film"]["a_jour"] or cle in a["fait"]:
            continue
        e, depuis = a["stable"].get(sid, ("", 0.0))
        if e != d["empreinte"]:
            a["stable"][sid] = (d["empreinte"], depuis := time.monotonic())
        if time.monotonic() - depuis >= AVANCE_STABLE_S:
            a["fait"].add(cle)
            _film_en_fond(sid)


@app.get("/api/ouverture/a-tourner")
async def film_a_tourner(request: Request, attendre: float = 0):
    """La soirée dont le film est demandé et que personne ne tourne. La réponse attend (8 s au plus) qu'il y en ait une :
    un onglet à l'arrière-plan, dont le navigateur ralentit les minuteries, l'apprend quand même tout de suite."""
    fin = time.monotonic() + (min(max(attendre, 0.0), ATTENTE_DEMANDE_MAX_S) if math.isfinite(attendre) else 0.0)
    if "cfg" in ETAT:
        ETAT["film_guet"] = time.monotonic()
        await asyncio.to_thread(_film_d_avance)
    while True:
        if "cfg" not in ETAT:                          # le serveur s'arrête
            return JSONResponse({"soiree_id": None}, headers=AUCUN_CACHE)
        r = await asyncio.to_thread(_film_a_tourner)
        if r["soiree_id"] is not None or r.get("devoilement") or time.monotonic() >= fin or await request.is_disconnected():
            return JSONResponse(r, headers=AUCUN_CACHE)
        await asyncio.sleep(0.5)


@app.get("/api/soirees/{soiree_id}/ouverture/film/tournage")
def tournage_lire(soiree_id: int):
    """Où en est le film demandé (affiché sur le téléphone de l'hôte)."""
    with lecture(cfg().data) as cx:
        demande = _soiree(cx, soiree_id)["film_demande"]
    if not demande:
        return {"demande": False, "en_cours": False, "pourcent": 0, "erreur": ""}
    t = _tournages()
    with t["verrou"]:
        p = _suivi(t, soiree_id, demande)
        return {"demande": True, "en_cours": _pris(p), "pourcent": p["pourcent"],
                "erreur": p["erreur"] if p["essais"] >= TOURNAGE_ESSAIS and not _pris(p) else ""}


@app.post("/api/soirees/{soiree_id}/ouverture/film/tournage")
def tournage_suivre(soiree_id: int, corps: dict = Body(...)):
    """La page qui tourne : `prendre` (`force` : le bouton de l'hôte passe devant), `avance` (donne des nouvelles),
    `echec` (rend la place, avec la raison), `lacher`. `continuer` faux : une photo plus récente ou une autre page."""
    action, onglet = str(corps.get("action") or ""), str(corps.get("onglet") or "")[:64]
    if action not in ("prendre", "avance", "echec", "lacher") or not onglet:
        raise HTTPException(422, "Demande inconnue.")
    with lecture(cfg().data) as cx:
        demande = _soiree(cx, soiree_id)["film_demande"]
    if not demande:                                    # rien de demandé : le bouton de l'hôte tourne sans suivi
        return {"continuer": False}
    if action == "prendre" and not corps.get("force") and _donnees_ouverture(soiree_id)["film"]["a_jour"]:
        _demande_servie(soiree_id)                     # déjà fait
        return {"continuer": False}
    place = _place_au_film(soiree_id)          # avant le verrou : la base se lit
    t = _tournages()
    with t["verrou"]:
        p = _suivi(t, soiree_id, demande)
        if action != "prendre" and corps.get("demande") != demande:
            return {"continuer": False}
        if _pris(p) and p["onglet"] != onglet and not (action == "prendre" and corps.get("force")):
            return {"continuer": False}
        if action in ("echec", "lacher"):
            p.update(onglet="", pourcent=0)
            if action == "echec":
                p["erreur"] = str(corps.get("erreur") or "")[:200]
            return {"continuer": False}
        if action == "prendre":
            p.update(essais=p["essais"] + 1, pourcent=0, mesures=[])
        try:
            p["pourcent"] = max(0, min(100, int(corps.get("pourcent") or 0)))
        except (TypeError, ValueError, OverflowError):
            raise HTTPException(422, "Avancement invalide.")
        p.update(onglet=onglet, vu=time.monotonic())
        p["mesures"] = [x for x in p.get("mesures", []) if x[0] > p["vu"] - 12][-30:] + [(p["vu"], p["pourcent"])]
        return {"continuer": True, "demande": demande, "attendre": _tele_joue() or not place}


# ================================================================ 1.70 : le dévoilement en vidéo
# Demande du propriétaire (30/12/2026) : dès que tous les classements sont là, un écran du PC filme le dévoilement (lib/filmDevoilement.js) ; la
# télécommande dit où il en est. Au lancement, si la vidéo est là et porte la même empreinte que les points figés, la télé la joue ; sinon,
# et au moindre ennui, le direct, comme avant. Réglage `devoilement_video` : non, tout reste en direct.
VIDEO_PHASES = ("emission", "preparation_devoilement")
VIDEO_CACHE_S = 4.0
VIDEO_VERROU = threading.Lock()


def _fichiers_video(soiree_id: int):
    return _dossier_films() / f"devoilement-{soiree_id}.webm", _dossier_films() / f"devoilement-{soiree_id}.json"


def _effacer_video(soiree_id: int) -> None:
    for x in _fichiers_video(soiree_id):
        x.unlink(missing_ok=True)


def _video_possible(s) -> bool:
    """1.86 : tous les habillages se filment (avant : « Cœurs » et les décors en scène ; les éditions dessinées se jouaient en direct)."""
    return bool(_reglage_auto("devoilement_video"))


def _empreinte_video(cx, soiree_id: int, d: dict) -> str:
    """Tout ce qui se voit dans la vidéo : les points, les pays, l'ordre, les temps, les photos, l'habillage."""
    photos = {str(r["participation_id"]): r["ecran"] for r in cx.execute(
        "SELECT participation_id, ecran FROM photo WHERE soiree_id=? AND arrivee=1 AND ecran IS NOT NULL ORDER BY id", (soiree_id,))}
    choisies = {str(r["id"]): r["photo_arrivee"] for r in cx.execute(
        "SELECT p.id, i.photo_arrivee FROM participation p JOIN invite i ON i.id=p.invite_id WHERE p.soiree_id=?", (soiree_id,)) if r["photo_arrivee"]}
    contenu = {"format": 1, "mode": d["mode"], "invites": [(i["id"], i["prenom"], i["jury"], [(p["chanson"], p["points"]) for p in i["points"]]) for i in d["invites"]],
               "chansons": [(c["id"], c["ordre"], c["pays"], c.get("code_pays"), c["artiste"], c["titre"], bool(c.get("hors_points"))) for c in d["chansons"]],
               "classement": [c["chanson"] for c in d["classement"]], "marche": d["marche"], "reperes": d["bords"]["reperes"], "revelation": d["revelation"],
               "habillage": (d["habillage"] or {}).get("id", ""), "photos": photos, "choisies": choisies, "cadrage": ecran.CADRAGE}
    return hashlib.sha256(json.dumps(contenu, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]


def _video_apercu(soiree_id: int) -> dict | None:
    """Le dévoilement tel qu'il serait si on le lançait maintenant, calculé sur une copie de la base en mémoire ; None : rien à filmer."""
    garde = ETAT.setdefault("video_apercu", {})
    with VIDEO_VERROU:
        if soiree_id in garde and time.monotonic() - garde[soiree_id][0] < VIDEO_CACHE_S:
            return garde[soiree_id][1]
        d, copie = None, sqlite3.connect(":memory:", check_same_thread=False)
        try:
            with lecture(cfg().data) as cx:
                s = cx.execute("SELECT * FROM soiree WHERE id=?", (soiree_id,)).fetchone()
                possible = bool(s) and s["etat"] == "ouverte" and _video_possible(s)
                if possible:
                    cx.backup(copie)
            if possible:
                copie.row_factory = sqlite3.Row
                retenus, ecartes = _retenus(copie, soiree_id, True)
                if retenus:
                    mode, jures = _mode_auto(copie, retenus)
                    _geler(copie, s, retenus, ecartes, jures, False, mode, horloge())
                    d = _devoilement(copie, _soiree(copie, soiree_id))
                    d["empreinte"], d["soiree_id"] = _empreinte_video(copie, soiree_id, d), soiree_id
        except Exception:                   # noqa: BLE001 — 1.71.1 : la télé et la télécommande passent par ici chaque seconde : jamais une panne pour une vidéo
            logging.getLogger("douze-points").exception("Vidéo du dévoilement : aperçu non calculé")
            d = None
        finally:
            copie.close()
        garde.clear()
        garde[soiree_id] = (time.monotonic(), d)
        return d


def _video_meta(soiree_id: int) -> dict:
    f, m = _fichiers_video(soiree_id)
    try:
        return {**json.loads(m.read_text(encoding="utf-8")), "version": f.stat().st_mtime_ns // 1_000_000}
    except (OSError, ValueError):
        return {}


def _video_jouable(cx, s, d: dict) -> dict | None:
    """La vidéo à jouer pour ce dévoilement figé, ou None : en direct."""
    m = _video_meta(s["id"]) if _reglage_auto("devoilement_video") else {}
    return {"version": m["version"], "duree": m["duree"]} if m and m.get("empreinte") == _empreinte_video(cx, s["id"], d) else None


def _noter_video_jouee(soiree_id: int) -> None:
    """1.72 : au lancement, la vidéo préparée porte-t-elle bien ces points-là ? Seule une vidéo juste ira dans l'album."""
    m = _fichiers_video(soiree_id)[1]
    try:
        meta = json.loads(m.read_text(encoding="utf-8"))
        with lecture(cfg().data) as cx:
            s = _soiree(cx, soiree_id)
            meta["jouee"] = meta.get("empreinte") == _empreinte_video(cx, soiree_id, _devoilement(cx, s))
        m.write_text(json.dumps(meta), encoding="utf-8")
    except (OSError, ValueError, KeyError):         # pas de vidéo : en direct
        pass


def _video_voulue(soiree_id: int, tous: bool) -> dict | None:
    """L'aperçu à filmer maintenant : tous les classements sont là, ou l'hôte l'a demandé pour ces votes-là. None : rien."""
    demandee = ETAT.setdefault("video_demandes", {}).get(soiree_id)
    d = _video_apercu(soiree_id) if tous or demandee else None
    return d if d and (tous or demandee == d["empreinte"]) else None


def _video_a_tourner() -> dict | None:
    with lecture(cfg().data) as cx:
        ids = [r["id"] for r in cx.execute("SELECT id FROM soiree WHERE etat='ouverte' AND cloturee_le IS NULL ORDER BY id DESC LIMIT 4")]
    for sid in ids:
        d = _deroule_ligne(sid)
        if d["phase"] not in VIDEO_PHASES:
            continue
        a = _video_voulue(sid, not _manquants(d["gens"]))
        if not a or _video_meta(sid).get("empreinte") == a["empreinte"]:
            continue
        t = _tournages()
        with t["verrou"]:
            p = _suivi(t, f"d{sid}", a["empreinte"])
            if not _pris(p) and p["essais"] < TOURNAGE_ESSAIS:
                return {"soiree_id": sid, "demande": a["empreinte"]}
    return None


def _video_etat(soiree_id: int, d: dict) -> dict | None:
    """Pour la télécommande : { etat: attente | cherche | sans_pc | tournage | prete | perimee | echec, pourcent }, ou None (en direct)."""
    if d["phase"] not in VIDEO_PHASES:
        return None
    with lecture(cfg().data) as cx:
        if not _video_possible(_soiree(cx, soiree_id)):
            return None
    tous, m = not _manquants(d["gens"]), _video_meta(soiree_id)
    if not tous and soiree_id not in ETAT.setdefault("video_demandes", {}):
        return {"etat": "attente", "pourcent": 0}
    a = _video_apercu(soiree_id)
    if a is None:
        return {"etat": "attente", "pourcent": 0}
    if m.get("empreinte") == a["empreinte"]:
        return {"etat": "prete", "pourcent": 100, "version": m["version"]}
    if _video_voulue(soiree_id, tous) is None:
        return {"etat": "perimee", "pourcent": 0}
    t = _tournages()
    with t["verrou"]:
        p = _suivi(t, f"d{soiree_id}", a["empreinte"])
        if _pris(p):
            return {"etat": "tournage", "pourcent": int(p["pourcent"])}
        if p["essais"] >= TOURNAGE_ESSAIS:
            return {"etat": "echec", "pourcent": 0, "erreur": p["erreur"]}
    return {"etat": "cherche" if time.monotonic() - ETAT.get("film_guet", -1e9) < 25 else "sans_pc", "pourcent": 0}


@app.get("/api/soirees/{soiree_id}/devoilement/apercu")
def video_apercu(soiree_id: int):
    """Ce que le PC filme (session de l'hôte ou écran télé). Aucune note, aucun commentaire."""
    d = _video_apercu(soiree_id)
    if not d:
        raise HTTPException(409, "Rien à filmer pour l'instant.")
    gens = [{**{k: i[k] for k in ("id", "prenom", "jury")}, "points": [{"chanson": p["chanson"], "points": p["points"]} for p in i["points"]],
             "portrait": f"/api/soirees/{soiree_id}/invites/{i['id']}/portrait?v={d['empreinte']}"} for i in d["invites"]]
    return JSONResponse({**{k: d[k] for k in ("mode", "habillage", "douze", "chansons", "classement", "marche", "revelation", "bords", "empreinte", "soiree_id")}, "invites": gens}, headers=AUCUN_CACHE)


@app.post("/api/soirees/{soiree_id}/devoilement/film/preparer")
def video_preparer(soiree_id: int):
    """Le bouton de la télécommande : filmer avec les votes du moment, ou recommencer."""
    ETAT.setdefault("video_apercu", {}).pop(soiree_id, None)
    d = _video_apercu(soiree_id)
    if not d:
        raise HTTPException(409, "Personne n'a encore noté, ou la vidéo du dévoilement est décochée dans les Réglages.")
    ETAT.setdefault("video_demandes", {})[soiree_id] = d["empreinte"]
    if _video_meta(soiree_id).get("empreinte") == d["empreinte"]:
        _effacer_video(soiree_id)              # « Refaire »
    _tournages()["par_soiree"].pop(f"d{soiree_id}", None)
    return {"ok": True}


@app.post("/api/soirees/{soiree_id}/devoilement/film/tournage")
def video_suivre(soiree_id: int, corps: dict = Body(...)):
    """La page qui filme : `prendre`, `avance`, `echec`, `lacher`, comme pour l'ouverture. Un vote qui change, ou le dévoilement lancé : elle arrête."""
    action, onglet = str(corps.get("action") or ""), str(corps.get("onglet") or "")[:64]
    if action not in ("prendre", "avance", "echec", "lacher") or not onglet:
        raise HTTPException(422, "Demande inconnue.")
    try:
        ligne = _deroule_ligne(soiree_id)
        d = _video_voulue(soiree_id, not _manquants(ligne["gens"])) if ligne["phase"] in VIDEO_PHASES else None
    except HTTPException:
        d = None
    demande = str(corps.get("demande") or (d or {}).get("empreinte") or "")
    if not d or demande != d["empreinte"]:
        return {"continuer": False}
    t = _tournages()
    with t["verrou"]:
        p = _suivi(t, f"d{soiree_id}", demande)
        if _pris(p) and p["onglet"] != onglet:
            return {"continuer": False}
        if action in ("echec", "lacher"):
            p.update(onglet="", pourcent=0)
            if action == "echec":
                p["erreur"] = str(corps.get("erreur") or "")[:200]
            return {"continuer": False}
        if action == "prendre":
            p["essais"] += 1
        p.update(onglet=onglet, vu=time.monotonic(), pourcent=int(_nombre(corps.get("pourcent") or 0, "Avancement", 100)))
        return {"continuer": True, "demande": demande}


@app.put("/api/soirees/{soiree_id}/devoilement/film")
async def video_devoilement_deposer(soiree_id: int, request: Request, empreinte: str = "", duree: str = "0"):
    with lecture(cfg().data) as cx:
        _soiree(cx, soiree_id)
    if not re.fullmatch(r"[0-9a-f]{20}", empreinte or ""):
        raise HTTPException(422, "Empreinte invalide.")
    d, dossier = _nombre(duree, "Durée", 3600), _dossier_films()
    dossier.mkdir(parents=True, exist_ok=True)
    f, m = _fichiers_video(soiree_id)
    temporaire, taille, debut = dossier / f".envoi-d{soiree_id}-{secrets.token_hex(6)}", 0, b""
    try:
        with open(temporaire, "wb") as sortie:
            async for morceau in request.stream():
                taille += len(morceau)
                if taille > FILM_MAX:
                    raise HTTPException(413, "Vidéo trop lourde : 400 Mo au plus.")
                if len(debut) < 4:
                    debut += morceau[:4]
                sortie.write(morceau)
        if _type_video(debut + b"\0" * 8) != "webm":
            raise HTTPException(415, "La vidéo doit être en WebM.")
        m.unlink(missing_ok=True)
        temporaire.replace(f)
    finally:
        temporaire.unlink(missing_ok=True)
    m.write_text(json.dumps({"empreinte": empreinte, "duree": round(d, 3), "fait_le": maintenant()}), encoding="utf-8")
    with base(cfg().data) as cx:
        journal(cx, "film_devoilement", str(soiree_id), {"taille": taille, "duree": round(d, 1)})
    return {"ok": True, "taille": taille}


@app.get("/api/soirees/{soiree_id}/devoilement/film")
def video_devoilement_lire(soiree_id: int):
    f, _ = _fichiers_video(soiree_id)
    if not f.is_file():
        raise HTTPException(404, "Pas de vidéo du dévoilement.")
    return FileResponse(f, media_type="video/webm", headers={"Cache-Control": "private, no-cache"})


# ---------------------------------------------------------------- 1.21 : la vidéo du générique
# Une vidéo de l'hôte (mp4 ou webm, 400 Mo au plus), rangée dans <données>/videos/generique.<ext>. Reçue en flux, par
# morceaux d'un mégaoctet, dans un fichier temporaire du même dossier, puis renommée (Ultron 5 : jamais toute en
# mémoire ni dans /tmp du conteneur). Lue avec les plages d'octets (Range) : la télé avance et saute. Pas dans la
# sauvegarde des réglages ; jamais dans le dépôt (vidéo sous droits).

def _type_video(debut: bytes) -> str | None:
    if debut[4:8] == b"ftyp":
        return "mp4"
    if debut[:4] == b"\x1a\x45\xdf\xa3":           # EBML (Matroska / WebM)
        return "webm"
    return None


def _dossier_videos():
    return cfg().data / "videos"


def _fichier_video(nom: str):
    if not _est_video(nom):
        raise HTTPException(404, "Vidéo inconnue.")
    for ext in TYPES_VIDEO:
        f = _dossier_videos() / f"{nom}.{ext}"
        if f.is_file():
            return f
    return None


@app.get("/api/videos")
def videos_lire():
    sortie = []
    for nom in (*VIDEOS, *_films_decors(), *_films_decors("avant_devoilement")):
        f = _fichier_video(nom)
        sortie.append({"nom": nom, "fichier": bool(f), "taille": f.stat().st_size if f else 0,
                       "format": f.suffix[1:] if f else "", "version": int(f.stat().st_mtime) if f else 0})
    return sortie


@app.put("/api/videos/{nom}")
async def video_deposer(nom: str, request: Request, titre: str = ""):
    """Dépose la vidéo (corps brut, en flux) : mp4 ou webm, 400 Mo au plus. Rien n'est remplacé si l'envoi échoue."""
    if not _est_video(nom):
        raise HTTPException(404, "Vidéo inconnue.")
    film = bool(FILM_DECOR.fullmatch(nom) or AVANT_DECOR.fullmatch(nom))
    annonce = request.headers.get("content-length")
    if annonce and annonce.isdigit() and int(annonce) > VIDEO_MAX:
        raise HTTPException(413, "Vidéo trop lourde : 400 Mo au plus.")
    dossier = _dossier_videos()
    dossier.mkdir(parents=True, exist_ok=True)
    temporaire = dossier / f".envoi-{nom}-{secrets.token_hex(6)}"
    taille, ext, tampon = 0, None, b""
    try:
        with open(temporaire, "wb") as sortie:
            async for morceau in request.stream():
                taille += len(morceau)
                if taille > VIDEO_MAX:
                    raise HTTPException(413, "Vidéo trop lourde : 400 Mo au plus.")
                if ext is None:
                    tampon += morceau
                    if len(tampon) < 12:
                        continue
                    ext = _type_video(tampon)
                    if not ext:
                        raise HTTPException(415, "Format non reconnu : il faut une vidéo mp4 ou webm.")
                    sortie.write(tampon)
                    tampon = b""
                else:
                    sortie.write(morceau)
        if ext is None:
            raise HTTPException(415, "Format non reconnu : il faut une vidéo mp4 ou webm.")
        if film or nom in MODES_EMPLOI or nom in AVANT_DEVOILEMENT:      # 1.71 : sa durée mène la soirée : illisible, elle n'entre pas
            try:
                decrit = await asyncio.to_thread(montage.decrire, temporaire)
                if decrit["duree"] <= 1:
                    raise montage.MontageErreur("durée inconnue")
            except montage.MontageErreur as e:
                raise HTTPException(415, "Cette vidéo ne se lit pas : dépose un mp4 ou un webm complet.") from e
            _verifier_place(nom, temporaire)               # 1.84 : un film sait où il va
            if film and nom.startswith("mode_emploi") and not decrit.get("son"):          # 1.82 : une chanson muette : panne invisible le soir même
                raise HTTPException(415, "Ce film n'a pas de son : rien n'est déposé.")
        for autre in TYPES_VIDEO:                # une seule vidéo par nom
            (dossier / f"{nom}.{autre}").unlink(missing_ok=True)
        temporaire.replace(dossier / f"{nom}.{ext}")
    finally:
        temporaire.unlink(missing_ok=True)
    with base(cfg().data) as cx:
        journal(cx, "video_deposee", nom, {"format": ext, "taille": taille})
    _titrer(nom, titre)
    if nom in AVANT_DEVOILEMENT and nom in (decors := _lu_json("decors_videos")):          # une autre vidéo : on ne sait plus son décor
        _poser_json("decors_videos", {k: v for k, v in decors.items() if k != nom})
    if nom in GENERIQUES:
        _preparer_generique(nom)               # 1.58
    _assembler_bientot()                       # 1.84
    return {"nom": nom, "fichier": True, "taille": taille, "format": ext}


@app.get("/api/videos/{nom}")
def video_lire(nom: str, telecharger: bool = False, v: str = ""):
    f = _fichier_video(nom)
    if f and not telecharger and _etiquette(f):          # 1.84 : la version demandée, sinon une version prête, sinon le film tel qu'il est arrivé
        assemble = _dossier_assembles() / f"{v}.mp4"
        pret = (assemble,) if re.fullmatch(r"[0-9a-f]{20}", v) and assemble.is_file() else _film_pret(nom, _douze_prochain(nom))
        return FileResponse(pret[0] if pret else f, media_type="video/mp4", headers={"Cache-Control": "private, no-cache"})
    if f and telecharger:                       # 1.75 : l'icône de l'habillage des émissions rend le fichier déposé
        return FileResponse(f, media_type=TYPES_VIDEO[f.suffix[1:]], filename=f"{_lu_json('titres_fichiers').get(nom) or nom}{f.suffix}")
    if not f and nom == "generique":           # 1.72 : pas de repli : n'importe lequel suffit pour amorcer le lecteur de la télé (lib/generique.js)
        f = next((x for x in map(_fichier_video, GENERIQUES) if x), None)
    if not f:
        raise HTTPException(404, "Pas de vidéo déposée.")
    return FileResponse(f, media_type=TYPES_VIDEO[f.suffix[1:]], headers={"Cache-Control": "private, no-cache"})


@app.get("/api/videos/{nom}/image")
def video_image(nom: str):
    """1.82 : une image de la vidéo déposée, au tiers de sa durée : la vignette de l'onglet Habillage. Gardée en mémoire tant que le fichier ne change pas."""
    f = (_film_pret(nom, _douze_prochain(nom)) or (_fichier_video(nom),))[0]          # 1.84 : avec son téléphone, dès qu'une version est prête
    if not f:
        raise HTTPException(404, "Pas de vidéo déposée.")
    cle, gardees = _version_fichier(f), ETAT.setdefault("images_videos", {})
    if gardees.get(nom, ("",))[0] != cle:
        try:
            gardees[nom] = (cle, montage.image(f, _duree_fichier(f) / 3))
        except montage.MontageErreur:
            gardees[nom] = (cle, b"")
    if not gardees[nom][1]:
        raise HTTPException(404, "Pas d'image dans cette vidéo.")
    return Response(gardees[nom][1], media_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})


@app.put("/api/videos/{nom}/decor")
def video_decor(nom: str, corps: dict = Body(...)):
    """1.82 : dans quel décor est une vidéo d'avant le dévoilement : « » (Cœurs), un habillage, ou « tous » (elle va partout)."""
    decor = str(corps.get("decor") or "")
    if not nom.startswith("avant_devoilement") or not _fichier_video(nom):
        raise HTTPException(404, "Pas de vidéo déposée.")
    with base(cfg().data) as cx:
        if decor and decor != TOUT_DECOR and habillages.trouver(cx, decor) is None:
            raise HTTPException(422, "Habillage inconnu.")
    _poser_json("decors_videos", {**{k: v for k, v in _lu_json("decors_videos").items() if k != nom}, **({nom: decor} if decor else {})})
    return {"ok": True, "decor": decor}


@app.delete("/api/videos/{nom}")
def video_retirer(nom: str):
    f = _fichier_video(nom)
    if f:
        f.unlink(missing_ok=True)
        with base(cfg().data) as cx:
            journal(cx, "video_retiree", nom)
    return {"nom": nom, "fichier": False, "taille": 0}


# ================================================================ 1.75 : « Habillage des émissions » (Réglages)
# Demande du propriétaire du 31/12/2026 : tout ce qui se joue pour chaque émission, à un seul endroit, dans l'ordre de la soirée. Cet habillage
# est le même chaque année ; celui de la ville se choisit toujours dans la soirée. « repli » : les fichiers sans émission.
HABILLAGES_EMISSIONS = {"demi1": ("1re demi-finale", "Le rituel"), "demi2": ("2e demi-finale", "La fièvre"), "finale": ("Finale", "Le sacre"),
                        "repli": ("Repli", "Classique")}
ELEMENTS = ({"cle": "attente", "titre": "Musique d'attente", "genre": "Son, en boucle", "son": "attente", "appli": "La musique de l'appli"},
            {"cle": "ouverture", "titre": "Ouverture du sachet", "genre": "Son, à chaque arrivée", "son": "ouverture", "appli": "Le sachet de l'appli", "calage": "calage-sachet"},
            {"cle": "mode_emploi", "titre": "Mode d'emploi en chanson", "genre": "Vidéo", "video": "mode_emploi", "vide": "Aucune vidéo : le mode d'emploi dessiné"},
            {"cle": "generique", "titre": "Générique", "genre": "Vidéo", "video": "generique", "vide": "Aucune vidéo : l'hymne commence tout de suite"},
            {"cle": "hymne", "titre": "Hymne d'ouverture", "genre": "Son", "son": "hymne", "vide": "Aucun fichier : pas d'ouverture", "calage": "calage"},
            {"cle": "avant", "titre": "Avant le dévoilement", "genre": "Vidéo en boucle, ou un son", "video": "avant_devoilement", "son": "chant",
             "appli": "« On veut les notes ! », le chant de l'appli"},
            {"cle": "devoilement", "titre": "Dévoilement", "genre": "Son", "son": "devoilement", "vide": "Aucun fichier : les sons de l'appli",
             "calage": "calage-devoilement"})
ESSAI_EMISSION_S = 180.0
_DUREES: dict[str, tuple[int, int, float]] = {}


def _duree_fichier(f: Path) -> float:
    """La durée d'un son ou d'une vidéo (s), relue seulement si le fichier change ; 0 : inconnue."""
    e = f.stat()
    memo = _DUREES.get(str(f))
    if not memo or memo[:2] != (e.st_mtime_ns, e.st_size):
        try:
            duree = montage.duree(f)
        except (montage.MontageErreur, ValueError):
            duree = 0.0
        memo = _DUREES[str(f)] = (e.st_mtime_ns, e.st_size, duree)
    return memo[2]


def _suite(emission: str) -> str:
    return f"_{emission}" if emission in EMISSIONS_A_PART else ""


def _nom_habillage(emission: str) -> str:
    cle = emission if emission in EMISSIONS_A_PART else "repli"
    return _lu_json("noms_habillages").get(cle) or HABILLAGES_EMISSIONS[cle][1]


def _propres(e: dict, suite: str) -> list[tuple[str, str]]:
    """Les fichiers déposés à cette place, dans l'ordre où ils se jouent : [("video" | "son", nom)]."""
    return [(s, f"{e[s]}{suite}") for s in ("video", "son") if s in e and (_fichier_video if s == "video" else _fichier_son)(f"{e[s]}{suite}")]


TOUT_DECOR = "tous"          # une vidéo sans décor à elle : elle va avec tous


def _decor_video(nom: str) -> str:
    """1.82 : le décor d'une vidéo d'avant le dévoilement : « » (Cœurs, le cas de celles d'aujourd'hui), un habillage, ou TOUT_DECOR."""
    return str(_lu_json("decors_videos").get(nom) or "")


def _manque(e: dict, cle: str, habillage: str) -> dict | None:
    """1.82 (choix du propriétaire du 01/01/2027) : ce qui manque à cet élément pour cette émission dans ce décor ; None : rien. Le seul
    endroit qui le décide : l'onglet Habillage et la télécommande comptent pareil. Le repli ne manque jamais de rien.
      fichier : rien de déposé pour l'émission, même si le repli ou l'appli prend la place ;
      film    : le mode d'emploi n'a pas de film dans ce décor, la version en cœurs le remplace ;
      coeurs  : une vidéo faite pour un autre décor ;
      calage  : la musique de l'émission n'est pas calée."""
    if cle not in EMISSIONS_A_PART:
        return None
    suite, film = _suite(cle), e["cle"] == "mode_emploi" and _nom_film_decor(cle, habillage)
    if film and _fichier_video(film):
        return _manque_assemblage(film)
    if e["cle"] == "avant" and (place := _nom_film_decor(cle, habillage, "avant_devoilement")) and _fichier_video(place):
        return None
    propres = _propres(e, suite)
    if not propres:
        return {"cause": "fichier", "dit": "Manque : celui du repli sert" if _propres(e, "") else "Manque : le son de l'appli sert" if "appli" in e else "Manque", "geste": "Déposer"}
    if e["cle"] == "mode_emploi" and habillage:
        return {"cause": "film", "dit": "En cœurs, pas dans ce décor", "geste": "Déposer" if film else ""}
    if e["cle"] == "avant" and habillage and propres[0][0] == "video":
        d = _decor_video(propres[0][1])
        if d != TOUT_DECOR and (not d or habillages.graphique_de(d) != habillages.graphique_de(habillage)):
            return {"cause": "coeurs", "dit": "En cœurs, pas dans ce décor" if not d else "Faite pour un autre décor", "geste": "Déposer"}          # 1.84 : un seul mot : rien n'est écrasé
    if "calage" in e:
        c = _calage_etat(propres[0][1], propres[0][1])
        if c and c["etat"] in ("a_refaire", "herite"):
            return {"cause": "calage", "dit": "Calage à refaire" if c["etat"] == "a_refaire" else "Pas encore calé", "geste": "Caler"}
    return None


def _resume_habillage(emission: str, habillage: str | None = None, douze: dict | None = None) -> dict:
    """`douze` : le « 12 » qui manque à la ville de la soirée (_douze_manque) : un de plus à récupérer."""
    cle = emission if emission in EMISSIONS_A_PART else "repli"
    causes = [m["cause"] for e in ELEMENTS if (m := _manque(e, cle, habillage or ""))] + (["douze"] if douze and cle != "repli" else [])
    return {"cle": cle, "nom": _nom_habillage(cle), "prets": sum(bool(_propres(e, _suite(cle))) for e in ELEMENTS), "total": len(ELEMENTS),
            "manques": len(causes), "films": causes.count("film")}


def _decor_de(emission: str) -> dict:
    """La prochaine soirée de cette émission et son décor : { id, nom, soiree } ; sans soirée à venir, Cœurs."""
    with lecture(cfg().data) as cx:
        r = emission in EMISSIONS_A_PART and cx.execute(
            "SELECT id, nom, habillage, douze_choix, etat, ville, pays_hote, concours, annee FROM soiree WHERE emission=? AND test=0 AND etat IN ('brouillon','ouverte') "
            "ORDER BY date IS NULL, date, id DESC LIMIT 1", (emission,)).fetchone()
        ident = r["habillage"] or "" if r else ""
        d = habillages.trouver(cx, ident) if ident else None
    return {"id": ident if d else "", "nom": d["nom"] if d else habillages.COEURS["nom"], "soiree": {"id": r["id"], "nom": r["nom"], "ville": (r["ville"] or "").strip()} if r else None,
            "douze": {"montre": douze_de(r), "manque": _douze_manque(r), "choix": _douze_choisi(r)} if r else None, "logo": _logo_officiel(r) if r else None}


def _villes_sans_12(vues: dict) -> list[dict]:
    """1.82 : les villes sans « 12 » des autres soirées à venir (émission unique, deuxième finale, soirée test), une ligne par ville."""
    deja = {d["douze"]["manque"]["cle"] for d in vues.values() if d["douze"] and d["douze"]["manque"]}
    with lecture(cfg().data) as cx:
        rangs = cx.execute("SELECT id, nom, habillage, douze_choix, ville, pays_hote, concours, annee FROM soiree WHERE etat IN ('brouillon','ouverte') AND ville<>'' "
                           "ORDER BY date IS NULL, date, id DESC").fetchall()
    sortie = []
    for r in rangs:
        if (m := _douze_manque(r)) and m["cle"] not in deja:
            deja.add(m["cle"])
            sortie.append({"soiree": {"id": r["id"], "nom": r["nom"], "ville": m["ville"]}, "douze": {"montre": douze_de(r), "manque": m}})
    return sortie


def _calage_etat(son: str, joue: str) -> dict | None:
    """`son` : la place de l'émission ; `joue` : le fichier qui s'entend (le sien, ou celui du repli)."""
    if not joue:
        return None
    if joue != son:
        return {"etat": "repli"}
    if _lu_json("calages_a_refaire").get(son):
        return {"etat": "a_refaire"}
    return {"etat": "fait" if _reglage_auto(_reglage_du_calage(son)) else "herite" if son not in SONS_COMMUNS else "appli"}


def _fichier_decrit(sorte: str, nom: str) -> dict:
    f = _fichier_video(nom) if sorte == "video" else _fichier_son(nom)
    if sorte == "video":
        titre, lien = _lu_json("titres_fichiers").get(nom) or "Vidéo", f"/api/videos/{nom}"
        recuperer = f"{lien}?telecharger=true"
    else:
        g = next((g for g in _gardes(nom) if g["joue"]), None)
        titre, lien = _lu_json("titres_fichiers").get(nom) or (g and g["titre"]) or "Mon fichier", f"/api/sons/{nom}"
        recuperer = f"{lien}/gardes/{g['id']}?telecharger=true" if g else lien
    o = f if sorte == "video" else _original_son(nom) or f
    return {"sorte": sorte, "nom": nom, "titre": f"{titre}{o.suffix}", "duree": round(_duree_fichier(f), 1), "taille": f.stat().st_size,
            "adresse": f"{lien}?v={(sorte == 'video' and _film_pret(nom, _douze_prochain(nom)) or (f, f.stat().st_mtime_ns // 1_000_000))[1]}", "recuperer": recuperer,
            "assemblage": _dire_assemblage(nom) if sorte == "video" else None}          # 1.84


def _element(e: dict, cle: str, habillage: str = "") -> dict:
    suite = _suite(cle)
    propres = _propres(e, suite)
    place_decor = _nom_film_decor(cle, habillage, "avant_devoilement") if e["cle"] == "avant" else None          # 1.84
    if place_decor and _fichier_video(place_decor):
        propres = [("video", place_decor), *propres]
    joue = propres or (_propres(e, "") if suite else [])
    etat = "propre" if propres else "repli" if joue else "appli" if "appli" in e else "vide"
    sortie = {"cle": e["cle"], "titre": e["titre"], "genre": e["genre"], "places": {s: place_decor if s == "video" and place_decor else f"{e[s]}{suite}" for s in ("video", "son") if s in e}, "etat": etat,
              "fichier": _fichier_decrit(*joue[0]) if joue else None, "dit": "" if joue else e.get("appli") or e["vide"],
              # ce que chaque icône récupère : le fichier déposé ici, sinon celui du repli s'il est joué
              "fichiers": {s: _fichier_decrit(s, n) for s, n in (joue if propres else joue[:1])},
              "gardes": [g for g in _gardes(f"{e['son']}{suite}") if not g["joue"]] if "son" in e else [], "calage": None,
              "manque": _manque(e, cle, habillage), "film": None, "films": [], "decor": None}
    if e["cle"] == "mode_emploi" and cle in EMISSIONS_A_PART:          # 1.82 : les films des décors
        place = _nom_film_decor(cle, habillage)
        sortie["film"] = place and {"place": place, "fichier": _fichier_decrit("video", place) if _fichier_video(place) else None}
        sortie["films"] = [{**_fichier_decrit("video", n), "habillage": n.partition("--")[2]} for n in _films_decors() if n.startswith(f"mode_emploi_{cle}--")]
    if e["cle"] == "avant" and propres and propres[0][0] == "video" and propres[0][1] != place_decor:
        sortie["decor"] = _decor_video(propres[0][1])
    if "calage" in e:
        c = _calage_etat(f"{e['son']}{suite}", joue[0][1] if joue else "")
        sortie["calage"] = c and {**c, "page": f"#/habillage/{e['calage']}{suite if c['etat'] != 'repli' else ''}"}
    return sortie


def _essai_refuse() -> str:
    """Pourquoi l'essai ne peut pas passer à la télé ; vide : il peut."""
    with lecture(cfg().data) as cx:
        r = cx.execute("SELECT nom FROM soiree WHERE etat IN ('ouverte','devoilement') ORDER BY test, id DESC LIMIT 1").fetchone()
    t = _tele()
    if r:
        return f"Une soirée est en cours : {r['nom']}."
    if t["soiree_id"] is not None:
        return "La télé montre une soirée."
    if t["maitre"] is None or horloge_tele() - t["vu"] >= TELE_VU_S:
        return "L'écran de la télé n'est pas allumé."
    return ""


@app.get("/api/emissions")
def emissions_lire(habillage: str | None = None):
    """`habillage` : le décor dans lequel on regarde ; absent : celui de la prochaine soirée de chaque émission."""
    for nom in SONS:                             # un fichier d'avant la 1.41 rejoint la liste des fichiers gardés
        _garder_le_joue(nom)
    with ThreadPoolExecutor(max_workers=4) as fils:          # les durées, lues d'avance (une fois par fichier)
        list(fils.map(_duree_fichier, [f for f in (*map(_fichier_son, SONS), *map(_fichier_video, (*VIDEOS, *_films_decors(), *_films_decors("avant_devoilement")))) if f]))
    with lecture(cfg().data) as cx:
        vu = habillages.trouver(cx, habillage) if habillage else None
    if habillage and vu is None:
        raise HTTPException(404, "Habillage inconnu.")
    decors = {cle: _decor_de(cle) for cle in HABILLAGES_EMISSIONS}
    if habillage is not None:
        decors = {cle: {**d, "id": habillage, "nom": vu["nom"] if vu else habillages.COEURS["nom"]} for cle, d in decors.items()}          # le « 12 » reste celui de la soirée
    refus, essai = _essai_refuse(), _tele().get("essai")
    return {"emissions": [{**_resume_habillage(cle, decors[cle]["id"], (decors[cle]["douze"] or {}).get("manque")), "emission": titre, "decor": decors[cle], "elements": [_element(e, cle, decors[cle]["id"]) for e in ELEMENTS]}
                          for cle, (titre, _) in HABILLAGES_EMISSIONS.items()],
            "villes": _villes_sans_12(decors), "telephones": _telephones_etat(),
            "essai": {"possible": not refus, "raison": refus,
                      "en_cours": essai["emission"] if essai and horloge_tele() - essai["depuis"] < ESSAI_EMISSION_S else ""}}


@app.post("/api/emissions/{cle}/essai")
def emission_essayer(cle: str):
    """Un court extrait de chaque moment à la télé, avec des invités inventés : aucune soirée créée, aucune touchée."""
    if cle not in HABILLAGES_EMISSIONS:
        raise HTTPException(404, "Émission inconnue.")
    if (refus := _essai_refuse()):
        raise HTTPException(409, refus)
    t = _tele()
    with t["verrou"]:
        t["essai"] = {"emission": "unique" if cle == "repli" else cle, "depuis": horloge_tele(), "version": secrets.token_hex(4)}
    return {"ok": True}


@app.post("/api/tele/essai-fini")
def emission_essai_fini():
    t = _tele()
    with t["verrou"]:
        t["essai"] = None
    return {"ok": True}


# ================================================================ sauvegarde des réglages (pour l'Anneau)

@app.get("/externe/sauvegarde")
def externe_sauvegarde(request: Request):
    """Les réglages d'usage, collectés chaque nuit par l'Anneau. Porte ouverte par le jeton commun seul ;
    MAISON_JETON vide : porte fermée. Jamais de variable, de chemin ni de secret (ha_webhook exclu)."""
    acceptes = maison.jetons()
    if not acceptes or not maison.jeton_valide(maison.jeton_propose(request.headers), acceptes):
        raise HTTPException(404, "Introuvable.")
    with base(cfg().data) as cx:
        reglages = tous_reglages(cx)
    return maison.sauvegarde(APPLI, __version__, reglages, exclus=EXCLUS_SAUVEGARDE)


# ================================================================ Journal commun : les routes du socle (1.33)
# Montées AVANT la route fourre-tout qui sert l'interface (adresse « {…:path} »).
historique.monter(app, lambda r: "sessions" in ETAT and ETAT["sessions"].connecte(r.cookies), exiger_ecriture)


# ================================================================ 1.82 : le « 12 » d'une ville, déposé par l'hôte (app/douze_ville.py)

@app.get("/api/douze")
def douze_lire(ville: str = "", pays_hote: str = "", concours: str = "", annee: int = 0, habillage: str = ""):
    """Le « 12 » qu'aurait une soirée dans cette ville (Nouvelle soirée, Modifier la soirée), et s'il manque."""
    s = {"ville": ville[:60], "pays_hote": pays_hote[:2].upper(), "concours": concours[:60], "annee": annee, "habillage": habillage}
    return {"douze": douze_de(s), "manque": _douze_manque(s), "logo": _logo_officiel(s)}


@app.get("/api/douze/{cle}/demande")
def douze_demande(cle: str, ville: str, pays: str = ""):
    """Le texte pour ChatGPT. `pays` : son nom, tel que l'écran l'écrit."""
    if not douze_ville.CLE.fullmatch(cle):
        raise HTTPException(404, "Ville inconnue.")
    propre = lambda x: re.sub(r"[^\w '’.,()-]", "", x).strip()[:60]  # noqa: E731
    return {"texte": douze_ville.demande(propre(ville), propre(pays), cle)}


@app.put("/api/douze/{cle}")
async def douze_deposer(cle: str, request: Request, ville: str, pourquoi: str = ""):
    """L'image rendue par l'IA (corps brut) : le fond part, le « 12 » prend la taille des autres. Rien n'est remplacé si elle est refusée."""
    if not douze_ville.CLE.fullmatch(cle) or len(cle) > 60 or cle not in {douze_ville.cle(f) for f in (cle_ville(ville), *_formes(cle_ville(ville)))}:
        raise HTTPException(404, "Ville inconnue.")
    octets = b""
    async for morceau in request.stream():
        octets += morceau
        if len(octets) > douze_ville.OCTETS_MAX:
            raise HTTPException(413, "Image trop lourde : 15 Mo au plus.")
    try:
        await run_in_threadpool(douze_ville.ranger, cfg().data, cle, ville.strip()[:60], octets, " ".join(pourquoi.split())[:240])
    except douze_ville.ImageRefusee as e:
        raise HTTPException(415, str(e)) from e
    with base(cfg().data) as cx:
        journal(cx, "douze_depose", cle, {"ville": ville.strip()[:60]})
    return {"douze": _douze_depose(cle_ville(ville))}


@app.delete("/api/douze/{cle}")
def douze_retirer(cle: str):
    la = douze_ville.trouver(cfg().data, cle)
    if la and douze_ville.retirer(cfg().data, cle):
        with base(cfg().data) as cx:
            journal(cx, "douze_retire", cle, {"ville": la["ville"]})
    return {"ok": True}


# ================================================================ 1.84 : les films du mode d'emploi, assemblés d'avance (app/assemblage.py)
# Demande du propriétaire (02/01/2027) : un film arrive sans écran de téléphone et sans « 12 ». L'appli y pose l'écran de note réglé et le
# « 12 » de la soirée, avant la soirée, comme pour le générique : la télé lit une vidéo ordinaire. Changer de ville, d'écran ou de décor ne
# demande rien à redéposer. Pas prêt, ou pas de « 12 » : la version avec celui du film, préparée dès le dépôt, prend la place.
ASSEMBLES_GARDES = 12                          # versions d'une ville gardées en plus de celles des soirées à venir et du repli
PASSAGES_JOURS = 60
ASSEMBLAGE_PAUSE_S = 20.0
ASSEMBLAGE_REESSAI_S = 3600.0
NOMS_TELEPHONE = re.compile(r"(demi1|demi2|finale|repli)--([a-z0-9_]{1,30})")


def _dossier_assembles():
    return _dossier_videos() / "assembles"


def _etiquette(f) -> dict | None:
    """L'étiquette d'une vidéo déposée, relue seulement si le fichier change ; illisible : None, et la vidéo ne compte pas comme un film."""
    gardees, cle = ETAT.setdefault("etiquettes", {}), _version_fichier(f)
    if gardees.get(str(f), ("",))[0] != cle:
        try:
            gardees[str(f)] = (cle, assemblage.etiquette(f))
        except montage.MontageErreur as e:
            logging.getLogger("douze-points").warning("Étiquette de %s : %s", f.name, e)
            gardees[str(f)] = (cle, {"sorte": "illisible"})
    return gardees[str(f)][1]


def _id_douze(s) -> str | None:
    """L'identifiant du « 12 » de la soirée (celui que montrent ses écrans), ou None : celui du film."""
    d = douze_de(s) if s else None
    return d["id"] if d else None


def _image_douze(ident: str):
    """L'image d'un « 12 » : livrée avec l'appli, ou déposée par l'hôte (`v-<clé>-<version>`)."""
    if (m := re.fullmatch(r"v-(.+)-[0-9a-f]+", ident)):
        f = cfg().data / "douze" / f"{m[1]}.webp"
    else:
        f = cfg().static / "douze" / f"{ident}.webp" if ident in DOUZE else None
    return f if f and f.is_file() else None


def _telephone(emission: str, affichage: str):
    f = _dossier_videos() / "telephones" / f"{emission}--{affichage}.mp4"
    return f if f.is_file() else None


def _affichage_note() -> str:
    a = _reglage_auto("ecran_note")
    return a if a in AFFICHAGES_NOTE else "fusion"


def _version_assemblee(f, e: dict, douze: str | None, affichage: str) -> tuple[str, Path | None, Path | None] | None:
    """(empreinte, téléphone, image du « 12 ») d'une version du film ; None : il manque la vidéo du téléphone."""
    tel = _telephone(e["emission"], affichage) if (e.get("telephone") or {}).get("places") else None
    if (e.get("telephone") or {}).get("places") and not tel:
        return None
    image = _image_douze(douze) if douze else None
    return assemblage.empreinte("film", _version_fichier(f), tel and _version_fichier(tel), image and f"{douze}|{_version_fichier(image)}"), tel, image


def _prochaine(nom: str):
    """La prochaine soirée de l'émission de cette vidéo (`nom` : une vidéo, ou l'émission elle-même), ou None."""
    m = re.fullmatch(r"(?:mode_emploi_)?(demi1|demi2|finale)(?:--.*)?", nom)
    if not m:
        return None
    with lecture(cfg().data) as cx:
        return cx.execute("SELECT * FROM soiree WHERE emission=? AND test=0 AND etat IN ('brouillon','ouverte') ORDER BY date IS NULL, date, id DESC LIMIT 1", (m[1],)).fetchone()


def _douze_prochain(nom: str) -> str | None:
    """1.84.1 : le « 12 » de la prochaine soirée, pour tout ce qui se regarde d'avance : « Essayer », « Voir », les vignettes. Sans lui,
    l'aperçu montrait le « 12 » du film, ou les cœurs quand seule la version de la soirée était prête."""
    return _id_douze(_prochaine(nom))


def _film_pret(nom: str, douze: str | None = None):
    """(fichier, version) de la vidéo à jouer, ou None. Une vidéo ordinaire est toujours prête ; un film à assembler l'est quand une version
    existe : celle de la soirée, sinon celle du repli, d'abord avec l'écran de note réglé, sinon avec un autre."""
    f = _fichier_video(nom)
    if not f:
        return None
    e = _etiquette(f)
    if not e:
        return f, f.stat().st_mtime_ns // 1_000_000
    if e.get("sorte") != "film":
        return None
    ecran = _affichage_note()
    for a in (ecran, *(x for x in AFFICHAGES_NOTE if x != ecran)):
        for d in dict.fromkeys((douze, None)):
            v = _version_assemblee(f, e, d, a)
            if v and (g := _dossier_assembles() / f"{v[0]}.mp4").is_file():
                return g, v[0]
    return None


def _verifier_place(nom: str, fichier) -> None:
    """Un film dit de quelle émission et de quel décor il est : le déposer ailleurs est une erreur de case."""
    try:
        e = assemblage.etiquette(fichier)
    except montage.MontageErreur as x:
        raise HTTPException(415, str(x)) from x
    if not e:
        return
    if e["sorte"] == "telephone":
        raise HTTPException(415, "C'est une vidéo de l'écran du téléphone : dépose-la avec « Déposer des films ».")
    if (juste := _place_du_film(e)) != nom:
        raise HTTPException(415, f"Ce film va ailleurs : {_dire_video(juste)}.")


def _place_du_film(e: dict) -> str:
    emission, decor = str(e.get("emission") or ""), str(e.get("decor") or "")
    if emission == "repli" and not decor:          # 1.85 : la vidéo de secours, en cœurs, pour une émission sans la sienne
        return "mode_emploi"
    nom = f"mode_emploi_{emission}" + (f"--{decor}" if decor else "")
    if emission not in EMISSIONS_A_PART or not _est_video(nom):
        raise HTTPException(415, "Ce film est fait pour un décor que l'appli ne connaît pas.")
    return nom


@app.post("/api/films/annonce")
async def film_annoncer(request: Request):
    """Avant d'envoyer un film : où il ira, et s'il en remplace un. Le navigateur n'envoie que l'étiquette (la fin du fichier)."""
    octets = b""
    async for morceau in request.stream():
        octets += morceau
        if len(octets) > assemblage.ETIQUETTE_MAX:
            raise HTTPException(413, "Étiquette trop lourde.")
    try:
        e = await asyncio.to_thread(assemblage.lire, octets.removeprefix(assemblage.SIGNE))
    except montage.MontageErreur as x:
        raise HTTPException(415, str(x)) from x
    return _rangement(e)


def _rangement(e: dict) -> dict:
    """{ nom, sorte, dit, deja } : la place d'un film ou d'une vidéo de téléphone, d'après son étiquette."""
    if e["sorte"] == "telephone":
        nom = f"{e.get('emission')}--{e.get('affichage')}"
        if not NOMS_TELEPHONE.fullmatch(nom) or e["affichage"] not in AFFICHAGES_NOTE:
            raise HTTPException(415, "Cet écran de téléphone n'existe pas dans l'appli.")
        dit, deja = f"écran « {AFFICHAGES_NOTE[e['affichage']]} », {LIBELLES.get(e['emission'], 'repli')}", _telephone(e["emission"], e["affichage"])
    else:
        nom = _place_du_film(e)
        dit, deja = _dire_video(nom), _fichier_video(nom)
    return {"nom": nom, "sorte": e["sorte"], "dit": dit[0].upper() + dit[1:], "deja": bool(deja)}


@app.put("/api/films")
async def film_ranger(request: Request, titre: str = ""):
    """Un film du mode d'emploi ou une vidéo de l'écran du téléphone : l'étiquette du fichier dit où il va. Une vidéo ordinaire est refusée."""
    dossier = _dossier_videos()
    (dossier / "telephones").mkdir(parents=True, exist_ok=True)
    temporaire, taille = dossier / f".envoi-film-{secrets.token_hex(6)}", 0
    try:
        with open(temporaire, "wb") as sortie:
            async for morceau in request.stream():
                taille += len(morceau)
                if taille > VIDEO_MAX:
                    raise HTTPException(413, "Vidéo trop lourde : 400 Mo au plus.")
                sortie.write(morceau)
        try:
            e = await asyncio.to_thread(assemblage.etiquette, temporaire)
            if not e:
                raise HTTPException(415, "Ce fichier ne dit pas où il va : dépose-le dans la case de son émission.")
            d = await asyncio.to_thread(montage.decrire, temporaire)
        except montage.MontageErreur as x:
            raise HTTPException(415, f"Ce film ne se lit pas : {x}") from x
        if d["codec"] != "h264" or d["duree"] <= 1 or (e["sorte"] == "film" and not d["son"]):
            raise HTTPException(415, "Ce film est incomplet : rien n'est déposé.")
        place = _rangement(e)
        nom = place["nom"]
        if e["sorte"] == "telephone":
            temporaire.replace(dossier / "telephones" / f"{nom}.mp4")
        else:
            (dossier / f"{nom}.webm").unlink(missing_ok=True)
            temporaire.replace(dossier / f"{nom}.mp4")
            _titrer(nom, titre)
    finally:
        temporaire.unlink(missing_ok=True)
    with base(cfg().data) as cx:
        journal(cx, "video_deposee", nom, {"format": "mp4", "taille": taille})
    _assembler_bientot()
    return {**place, "taille": taille}


def _telephones_etat() -> dict:
    """Les vidéos de l'écran du téléphone : lesquelles sont là, et l'écran réglé."""
    f = _fichier_video("mode_emploi")
    voulues = [*EMISSIONS_A_PART, *(["repli"] if f and (_etiquette(f) or {}).get("sorte") == "film" else [])]          # 1.85
    return {"affichage": _affichage_note(), "voulues": voulues, "ecrans": [{"cle": a, "nom": n, "la": [e for e in voulues if _telephone(e, a)]} for a, n in AFFICHAGES_NOTE.items()],
            "en_cours": (ETAT.get("assemblage") or {}).get("en_cours") or ""}


def _dire_assemblage(nom: str) -> dict | None:
    """Où en est un film à assembler : { etat: pret | en_cours | attente | telephone | echec, dit }."""
    f = _fichier_video(nom)
    e = _etiquette(f) if f else None
    if not e:
        return None
    if e.get("sorte") != "film":
        return {"etat": "echec", "dit": "Ce film ne se lit pas : redépose-le."}
    # 1.84.1 : la version que la prochaine soirée jouera, si ce film est dans son décor (ou en cœurs) ; sinon celle avec le « 12 » du film
    s = _prochaine(nom)
    sienne = s and ("--" not in nom or nom == _nom_film_decor(s["emission"], s["habillage"]))
    a, v = ETAT.get("assemblage") or {}, _version_assemblee(f, e, _id_douze(s) if sienne else None, _affichage_note())
    if not v:
        return {"etat": "telephone", "dit": f"Il manque la vidéo de l'écran « {AFFICHAGES_NOTE[_affichage_note()]} »"}
    if (_dossier_assembles() / f"{v[0]}.mp4").is_file():
        return {"etat": "pret", "dit": "Prêt"}
    if v[0] in a.get("echecs", {}):
        return {"etat": "echec", "dit": "La préparation a échoué : nouvel essai dans l'heure."}
    return {"etat": "en_cours", "dit": "En préparation"} if a.get("en_cours") == nom else {"etat": "attente", "dit": "Préparation en attente"}


def _manque_assemblage(nom: str) -> dict | None:
    a = _dire_assemblage(nom)
    return {"cause": "assemblage", "dit": a["dit"], "geste": "Déposer" if a["etat"] == "telephone" else ""} if a and a["etat"] in ("telephone", "echec") else None


def _a_assembler() -> list[dict]:
    """Ce qui devrait être prêt, du plus pressé au moins pressé : les soirées à venir, puis le repli de chaque film."""
    sortie, vus, ecran = [], set(), _affichage_note()
    with lecture(cfg().data) as cx:
        soirees = cx.execute("SELECT * FROM soiree WHERE cloturee_le IS NULL AND etat IN ('brouillon','ouverte') AND (date IS NULL OR date='' OR date>=?) "
                             "ORDER BY etat='ouverte' DESC, coalesce(nullif(date,''),'9999'), id DESC LIMIT 12", ((date.today() - timedelta(days=1)).isoformat(),)).fetchall()
        demandes = []
        for s in soirees:          # 1.85 : sans film à elle, une émission prend celui du repli, avec le « 12 » de sa soirée
            siens = [n for n in (_nom_film_decor(s["emission"], s["habillage"]), f"mode_emploi_{s['emission']}") if n and _est_video(n) and _fichier_video(n)]
            demandes += [(n, _id_douze(s), s["etat"] == "ouverte") for n in siens or ["mode_emploi"]]
    demandes += [(n, None, False) for n in (*MODES_EMPLOI, *_films_decors())]
    for nom, douze, presse in demandes:
        f = _fichier_video(nom) if _est_video(nom) else None
        e = _etiquette(f) if f else None
        if not e or e.get("sorte") != "film" or not (v := _version_assemblee(f, e, douze, ecran)) or v[0] in vus:
            continue
        vus.add(v[0])
        sortie.append({"nom": nom, "film": f, "cle": v[0], "telephone": v[1], "douze": douze if v[2] else None, "image": v[2], "presse": presse})
    return sortie


def _tour_assemblage() -> str:
    """Prépare une version, la plus pressée. Rend son film, ou « » : tout est prêt."""
    a = ETAT.setdefault("assemblage", {"en_cours": "", "echecs": {}})
    voulus, dossier = _a_assembler(), _dossier_assembles()
    with lecture(cfg().data) as cx:
        occupe = cx.execute("SELECT 1 FROM soiree WHERE etat IN ('ouverte','devoilement') AND cloturee_le IS NULL AND test=0 LIMIT 1").fetchone()
    for x in voulus:
        if occupe and not x["presse"]:          # pendant une soirée, le NAS ne travaille que pour elle
            continue
        sortie = dossier / f"{x['cle']}.mp4"
        if sortie.is_file() or time.monotonic() - a["echecs"].get(x["cle"], -1e9) < ASSEMBLAGE_REESSAI_S:
            continue
        a["en_cours"] = x["nom"]
        try:
            with MONTAGE_VERROU:
                bilan = assemblage.assembler(x["film"], _version_fichier(x["film"]), sortie, dossier / "passages", x["telephone"] and (x["telephone"], _version_fichier(x["telephone"])),
                                             x["image"] and (x["image"].read_bytes(), f"{x['douze']}|{_version_fichier(x['image'])}"), lambda: "cfg" not in ETAT)
            a["echecs"].pop(x["cle"], None)
            logging.getLogger("douze-points").info("Film assemblé : %s (%s passages refaits, %s repris)", x["nom"], bilan["refaits"], bilan["gardes"])
        except (montage.MontageErreur, OSError, KeyError, TypeError, ValueError) as e:
            if "cfg" not in ETAT:
                return ""
            a["echecs"][x["cle"]] = time.monotonic()
            logging.getLogger("douze-points").warning("Film non assemblé (%s) : %s", x["nom"], e)
        finally:
            a["en_cours"] = ""
        return x["nom"]
    _ranger_assembles({x["cle"] for x in voulus})
    return ""


def _ranger_assembles(voulus: set[str]) -> None:
    """Le ménage : jamais un film déposé, jamais une version dont une soirée à venir ou le repli a besoin."""
    dossier = _dossier_assembles()
    if not dossier.is_dir():
        return
    autres = sorted((f for f in dossier.glob("*.mp4") if f.stem not in voulus), key=lambda f: -f.stat().st_mtime)
    for f in autres[ASSEMBLES_GARDES:]:
        f.unlink(missing_ok=True)
    limite = time.time() - PASSAGES_JOURS * 86400
    for f in (dossier / "passages").glob("*.h264"):
        if f.stat().st_mtime < limite:
            f.unlink(missing_ok=True)


def _assembler_bientot() -> None:
    ETAT["assemblage_vite"] = True


async def _boucle_assemblage() -> None:
    while True:
        fait = ""
        try:
            fait = await asyncio.to_thread(_tour_assemblage)
        except Exception as e:  # noqa: BLE001 — la boucle ne s'arrête jamais : un tour raté se refait
            logging.getLogger("douze-points").warning("Assemblage des films : %s", type(e).__name__)
        fin = time.monotonic() + (0.5 if fait else ASSEMBLAGE_PAUSE_S)
        while time.monotonic() < fin and not ETAT.pop("assemblage_vite", False):
            await asyncio.sleep(0.5)


@app.get("/douze/v-{nom}.webp")
def douze_image(nom: str):
    """L'image d'un « 12 » déposé, à côté de celles de l'appli : publique comme elles (les téléphones des invités la montrent)."""
    m = re.fullmatch(r"(.+)-[0-9a-f]+(-petit)?", nom)
    if not m or not douze_ville.trouver(cfg().data, m[1]):
        raise HTTPException(404, "Pas de « 12 » pour cette ville.")
    return FileResponse(cfg().data / "douze" / f"{m[1]}{m[2] or ''}.webp", media_type="image/webp", headers={"Cache-Control": "public, max-age=31536000, immutable"})


# ================================================================ interface

PREFIXES_MACHINE = ("api", "ha", "externe")   # socle 0.12.5 : adresses lues par des programmes, jamais la page d'accueil


@app.get("/{chemin:path}")
def interface(chemin: str):
    # socle 0.12.5 : une adresse de programme inconnue répond 404 en JSON. Avant, elle recevait index.html en 200 :
    # l'écran n'arrivait pas à lire le JSON et restait sur « Lecture… » (audit du 12/12/2026).
    if chemin.split("/", 1)[0] in PREFIXES_MACHINE:
        raise HTTPException(404, "Adresse inconnue.")
    statique = cfg().static
    fichier = (statique / chemin).resolve() if chemin else None
    if fichier and fichier.is_file() and statique.resolve() in fichier.parents:
        return FileResponse(fichier)
    index = statique / "index.html"
    if index.is_file():
        return FileResponse(index, headers={"Cache-Control": "no-cache"})
    return JSONResponse({"detail": "Interface non compilée."}, status_code=404)
