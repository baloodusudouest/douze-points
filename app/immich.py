"""1.6 : les photos de la soirée envoyées à Immich, côté serveur (clé DOUZE_POINTS_IMMICH_CLE, jamais vue des téléphones).

Chaque fonction fait un seul appel et laisse remonter les erreurs réseau : la file d'envoi (main.envoyer_photos) décide
du nouvel essai. `CLIENT` se remplace dans les tests par un faux Immich (httpx.MockTransport).

Permissions de la clé : asset.upload, asset.update, album.read, album.create, albumAsset.create, tag.read, tag.create,
tag.asset, apiKey.read (contrôle de l'écran Connexion). 1.16 : person.read en plus pour le portrait de la carte
d'arrivée (facultative : sans elle, la carte montre l'initiale et l'écran Connexion le dit). 1.28 : asset.read et
asset.view (photos « carte postale »), 1.30 : face.read et face.create (visages des présents sur le film), facultatives.
"""
from __future__ import annotations

import unicodedata
from datetime import date
from pathlib import Path

import httpx

PERMISSIONS = ("asset.upload", "asset.update", "album.read", "album.create", "albumAsset.create",
               "tag.read", "tag.create", "tag.asset")
PERMISSIONS_PORTRAITS = ("person.read",)                # 1.16 : facultative (portraits des cartes d'arrivée)
PERMISSIONS_CARTES = ("asset.read", "asset.view")        # 1.28 : facultatives (photos « carte postale » de l'hymne)
PERMISSIONS_VISAGES = ("face.read", "face.create")       # 1.30 : facultatives (visages des présents sur le film)
TIRAGE = 24                                              # 1.30 : photos tirées pour en garder 4 (seul d'abord)
DELAI = httpx.Timeout(10.0, read=60.0, write=120.0)     # une photo de 25 Mo sur le réseau de la stack
DELAI_PORTRAIT = httpx.Timeout(3.0)                     # 1.16 : la carte n'attend pas un Immich lent
CLIENT: httpx.Client | None = None                      # tests : un faux Immich


class ImmichErreur(Exception):
    """Immich a répondu, mais pas ce qu'il fallait (statut inattendu). `statut` dit lequel."""

    def __init__(self, message: str, statut: int = 0):
        super().__init__(message)
        self.statut = statut


def regle(cfg) -> bool:
    return bool(cfg.immich_url and cfg.immich_cle)


def _appel(cfg, methode: str, chemin: str, **kw) -> httpx.Response:
    entetes = {"x-api-key": cfg.immich_cle, "Accept": "application/json"}
    if CLIENT is not None:
        r = CLIENT.request(methode, cfg.immich_url + chemin, headers=entetes, **kw)
    else:
        with httpx.Client(timeout=DELAI) as c:
            r = c.request(methode, cfg.immich_url + chemin, headers=entetes, **kw)
    return r


def _json(r: httpx.Response, *attendus: int):
    if r.status_code not in attendus:
        try:
            detail = r.json().get("message")
        except (ValueError, AttributeError):
            detail = ""
        if isinstance(detail, list):
            detail = " ; ".join(str(x) for x in detail)
        raise ImmichErreur(f"Immich a répondu {r.status_code}{(' : ' + str(detail)[:120]) if detail else ''}",
                           r.status_code)
    try:
        return r.json()
    except ValueError:
        return {}


def envoyer_image(cfg, chemin: Path, type_mime: str, quand: str) -> tuple[str, bool]:
    """Envoie une image ; rend (identifiant Immich, doublon). Une image déjà connue d'Immich (même contenu) rend
    l'identifiant de celle qui existe (statut « duplicate ») : un nouvel essai après une coupure ne crée rien.
    Ni deviceAssetId ni deviceId : Immich 3.4 et 4.0 ne les connaissent plus (ignorés) ; le dédoublonnage vient du
    contenu, côté Immich."""
    with open(chemin, "rb") as f:
        r = _appel(cfg, "POST", "/api/assets",
                   data={"fileCreatedAt": quand, "fileModifiedAt": quand},
                   files={"assetData": (chemin.name, f, type_mime)})
    d = _json(r, 200, 201)
    if not d.get("id"):
        raise ImmichErreur("Immich n'a pas rendu d'identifiant pour la photo.")
    return str(d["id"]), d.get("status") == "duplicate"


def creer_album(cfg, nom: str, ids: list[str]) -> str:
    d = _json(_appel(cfg, "POST", "/api/albums", json={"albumName": nom, "assetIds": ids}), 200, 201)
    if not d.get("id"):
        raise ImmichErreur("Immich n'a pas rendu d'identifiant pour l'album.")
    return str(d["id"])


def ajouter_album(cfg, album: str, ids: list[str]) -> bool:
    """Ajoute à un album existant. Rend False si l'album n'existe plus (supprimé dans Immich : à recréer).
    Une photo déjà dans l'album n'est pas une erreur."""
    r = _appel(cfg, "PUT", f"/api/albums/{album}/assets", json={"ids": ids})
    if r.status_code in (400, 404):
        return False
    for x in _json(r, 200, 201) or []:
        if isinstance(x, dict) and not x.get("success") and x.get("error") not in ("duplicate", None):
            raise ImmichErreur(f"Ajout à l'album refusé ({x.get('error')}).")
    return True


def retirer_album(cfg, album: str, ids: list[str]) -> None:
    """1.72.1 : ces photos ou vidéos quittent l'album ; elles restent dans Immich."""
    _json(_appel(cfg, "DELETE", f"/api/albums/{album}/assets", json={"ids": ids}), 200, 204)


def decrire(cfg, asset: str, description: str) -> None:
    _json(_appel(cfg, "PUT", f"/api/assets/{asset}", json={"description": description}), 200)


def taguer(cfg, nom: str, ids: list[str]) -> None:
    """Le tag est créé s'il n'existe pas (PUT /api/tags : création ou reprise), puis posé sur les photos."""
    tags = _json(_appel(cfg, "PUT", "/api/tags", json={"tags": [nom]}), 200, 201) or []
    tag = next((t for t in tags if isinstance(t, dict) and (t.get("value") == nom or t.get("name") == nom)), None)
    if not tag:
        raise ImmichErreur(f"Immich n'a pas rendu le tag « {nom} ».")
    _json(_appel(cfg, "PUT", f"/api/tags/{tag['id']}/assets", json={"ids": ids}), 200, 201)


def portrait(cfg, immich_id: str) -> tuple[bytes, str] | None:
    """1.16 : la vignette d'une personne d'Immich (un seul appel). None si Immich ne la connaît pas (400, 404) ;
    toute autre réponse (clé sans person.read : 403) ou erreur réseau remonte : l'appelant garde l'échec un moment."""
    r = _appel(cfg, "GET", f"/api/people/{immich_id}/thumbnail", timeout=DELAI_PORTRAIT)
    if r.status_code in (400, 404):
        return None
    if r.status_code != 200:
        _json(r, 200)
    genre = r.headers.get("content-type", "").split(";")[0].strip()
    if not genre.startswith("image/") or not r.content:
        return None
    return r.content, genre


def tag_id(cfg, nom: str) -> str | None:
    """1.28 : l'identifiant du tag `nom` (valeur ou nom exact), ou None s'il n'existe pas."""
    tags = _json(_appel(cfg, "GET", "/api/tags"), 200) or []
    t = next((t for t in tags if isinstance(t, dict) and nom in (t.get("value"), t.get("name"))), None)
    return str(t["id"]) if t else None


def au_hasard(cfg, personne: str | None, tag: str, n: int) -> list[str]:
    """1.28 : jusqu'à `n` photos tirées au hasard où Immich reconnaît `personne` et qui portent le tag. 1.30 (demande
    du propriétaire du 19/12/2026) : les photos où la personne est seule d'abord, puis celles des plus petits groupes, pour
    en avoir toujours `n` (Immich ne compte que les visages reconnus et nommés ou non : `people` de la photo).
    1.53.1 : sans `personne`, toutes les photos du tag (« Voir animé », où les invités sont inventés)."""
    r = _json(_appel(cfg, "POST", "/api/search/random",
                     json={**({"personIds": [personne]} if personne else {}), "tagIds": [tag], "type": "IMAGE", "size": max(n, TIRAGE),
                           "withPeople": True}), 200) or []
    photos = [a for a in r if isinstance(a, dict) and a.get("id")]
    def nombre(a):
        gens = a.get("people")
        return len(gens) if isinstance(gens, list) and gens else 1
    photos.sort(key=nombre)                                # tri stable : le hasard reste entre photos du même nombre
    return [str(a["id"]) for a in photos][:n]


def _cadre(face: dict) -> tuple[float, float, float, float] | None:
    """1.61 : le visage en fractions de l'image (gauche, haut, droite, bas), ou None si Immich ne donne pas de quoi le placer."""
    try:
        l, h = float(face["imageWidth"]), float(face["imageHeight"])
        x1, y1, x2, y2 = (float(face[k]) for k in ("boundingBoxX1", "boundingBoxY1", "boundingBoxX2", "boundingBoxY2"))
    except (KeyError, TypeError, ValueError):
        return None
    if l <= 0 or h <= 0 or x2 <= x1 or y2 <= y1:
        return None
    return x1 / l, y1 / h, x2 / l, y2 / h


TIRAGE_INVITE = 250                                      # 1.65 : photos lues pour un invité ; au-delà, un tirage au hasard


def _tirer(cfg, personne: str, tag: str | None = None) -> list[dict]:
    r = _json(_appel(cfg, "POST", "/api/search/random",
                     json={"personIds": [personne], **({"tagIds": [tag]} if tag else {}), "type": "IMAGE", "size": TIRAGE_INVITE, "withPeople": True}), 200) or []
    return [a for a in r if isinstance(a, dict) and a.get("id")]


def pour_arrivee(cfg, personne: str, tag: str | None = None, n: int = 12) -> dict:
    """1.61 : les photos d'Immich proposées pour un invité, les plus appropriées d'abord : la personne seule, un visage assez grand
    pour la télé et entier, une photo favorite, une photo récente. 1.65 : `tag` (identifiant) sépare celles qui le portent déjà ;
    jusqu'à `n` de chaque sorte. `reconnues` : combien Immich en a rendu (`plafond` : il y en a sans doute plus)."""
    toutes, taguees = _tirer(cfg, personne), _tirer(cfg, personne, tag) if tag else []
    marque = {str(a["id"]) for a in taguees}
    lues = {str(a["id"]): a for a in (*toutes, *taguees)}
    sortie = []
    for a in lues.values():
        gens = [g for g in a.get("people") or [] if isinstance(g, dict)]
        autres = sum(1 for g in gens if str(g.get("id")) != personne) + len(a.get("unassignedFaces") or [])
        faces = next((g.get("faces") or [] for g in gens if str(g.get("id")) == personne), [])
        cadre = _cadre(faces[0]) if faces and isinstance(faces[0], dict) else None
        note = 1.0 - 0.35 * min(autres, 3) + (0.3 if a.get("isFavorite") else 0)
        if cadre:
            haut = cadre[3] - cadre[1]
            note += 1.2 * min(1.0, haut / 0.3)                                # à 30 % de la hauteur, le visage est net à la télé
            if min(cadre[0], cadre[1], 1 - cadre[2], 1 - cadre[3]) < 0.02:       # visage coupé par le bord
                note -= 0.8
        annee = str(a.get("fileCreatedAt") or "")[:4]
        if annee.isdigit():
            note += 0.5 * max(0.0, 1 - max(0, date.today().year - int(annee)) / 8)
        sortie.append({"id": str(a["id"]), "cadre": cadre, "seul": not autres, "annee": annee, "tag": str(a["id"]) in marque, "note": note})
    sortie.sort(key=lambda p: -p["note"])
    return {"photos": [p for p in sortie if not p["tag"]][:n] + [p for p in sortie if p["tag"]][:n],
            "reconnues": len(lues), "plafond": len(toutes) >= TIRAGE_INVITE, "taguees": len(marque)}


def completer(cfg, personne: str, n: int) -> list[str]:
    """1.72 : jusqu'à `n` photos de la personne, sans regarder le tag, les plus appropriées d'abord (seule, visage grand et entier).
    Un refus d'Immich ici ne fait pas perdre les photos choisies : rien de plus, c'est tout."""
    try:
        return [p["id"] for p in pour_arrivee(cfg, personne, None, n)["photos"]]
    except (ImmichErreur, httpx.HTTPError):
        return []


def _nom_nu(nom) -> str:
    return " ".join("".join(c for c in unicodedata.normalize("NFD", str(nom or "")) if not unicodedata.combining(c)).casefold().split())


def homonymes(cfg, nom: str, personne: str) -> int:
    """1.65 : combien d'autres fiches d'Immich portent ce nom (permission person.read, facultative : 0 si Immich refuse).
    Une personne en double garde ses photos sous l'autre fiche : l'invité n'en a alors qu'une ou deux."""
    if not _nom_nu(nom):
        return 0
    try:
        r = _json(_appel(cfg, "GET", "/api/search/person", params={"name": nom, "withHidden": "true"}, timeout=DELAI_PORTRAIT), 200) or []
    except (ImmichErreur, httpx.HTTPError):
        return 0
    return sum(1 for p in r if isinstance(p, dict) and str(p.get("id")) != personne and _nom_nu(p.get("name")) == _nom_nu(nom))


def detaguer(cfg, tag: str, ids: list[str]) -> None:
    """1.65 : retire le tag (identifiant) de ces photos ; les photos restent."""
    _json(_appel(cfg, "DELETE", f"/api/tags/{tag}/assets", json={"ids": ids}), 200, 204)


def cadre_de(cfg, asset: str, personne: str) -> tuple[float, float, float, float] | None:
    """1.61 : la place du visage de `personne`, quand le tirage ne l'a pas donnée (permission face.read, facultative)."""
    r = _json(_appel(cfg, "GET", "/api/faces", params={"id": asset}), 200) or []
    return next((_cadre(f) for f in r if isinstance(f, dict) and str((f.get("person") or {}).get("id")) == personne), None)


def visages(cfg, asset: str) -> set[str]:
    """1.30 : les personnes déjà rattachées à un visage de cette photo ou vidéo."""
    r = _json(_appel(cfg, "GET", "/api/faces", params={"id": asset}), 200) or []
    return {str((f.get("person") or {}).get("id")) for f in r if isinstance(f, dict) and (f.get("person") or {}).get("id")}


def ajouter_visage(cfg, asset: str, personne: str, case: int) -> None:
    """1.30 : un visage posé à la main sur le film (case `case` d'une grille de 10 × 10 sur une image de 1000 × 1000),
    rattaché à la personne : le film apparaît dans ses souvenirs. Immich n'a pas trouvé ce visage lui-même."""
    x, y = 10 + (case % 10) * 98, 10 + (case // 10 % 10) * 98
    _json(_appel(cfg, "POST", "/api/faces", json={"assetId": asset, "personId": personne, "imageWidth": 1000,
                                                 "imageHeight": 1000, "x": x, "y": y, "width": 80, "height": 80}),
          200, 201, 204)


def vignette(cfg, asset: str) -> tuple[bytes, str] | None:
    """1.28 : l'aperçu d'une photo (taille « preview »), ou None si Immich ne la connaît pas."""
    r = _appel(cfg, "GET", f"/api/assets/{asset}/thumbnail", params={"size": "preview"}, timeout=DELAI_PORTRAIT)
    if r.status_code in (400, 404):
        return None
    if r.status_code != 200:
        _json(r, 200)
    genre = r.headers.get("content-type", "").split(";")[0].strip()
    return (r.content, genre) if genre.startswith("image/") and r.content else None


def verifier(cfg) -> dict:
    """Pour l'écran Connexion : version d'Immich, permissions de la clé, celles qui manquent."""
    if not regle(cfg):
        return {"regle": False}
    try:
        v = _json(_appel(cfg, "GET", "/api/server/version"), 200)
        cle = _json(_appel(cfg, "GET", "/api/api-keys/me"), 200)
    except ImmichErreur as e:
        return {"regle": True, "ok": False, "message": str(e)}
    except httpx.HTTPError as e:
        return {"regle": True, "ok": False, "message": f"Immich injoignable ({type(e).__name__})"}
    perms = list(cle.get("permissions") or [])
    manque = [] if "all" in perms else [p for p in PERMISSIONS if p not in perms]
    version = ".".join(str(v.get(k, "")) for k in ("major", "minor", "patch")) if v else ""
    sans_portraits = [] if "all" in perms else [p for p in PERMISSIONS_PORTRAITS if p not in perms]
    sans_cartes = [] if "all" in perms else [p for p in PERMISSIONS_CARTES if p not in perms]
    sans_visages = [] if "all" in perms else [p for p in PERMISSIONS_VISAGES if p not in perms]
    message = "" if not manque else "Permissions manquantes : " + ", ".join(manque)
    if sans_portraits:       # 1.16 : facultative, ne rend pas la fiche rouge
        message = (message + " " if message else "") + ("Portraits des cartes d'arrivée : permission "
                                                        + ", ".join(sans_portraits) + " manquante (initiale à la place).")
    if sans_cartes:          # 1.28 : facultatives aussi
        message = (message + " " if message else "") + ("Photos « carte postale » de l'hymne : permission(s) "
                                                        + ", ".join(sans_cartes) + " manquante(s).")
    if sans_visages:         # 1.30 : facultatives aussi
        message = (message + " " if message else "") + ("Visages des présents sur le film : permission(s) "
                                                        + ", ".join(sans_visages) + " manquante(s).")
    return {"regle": True, "ok": not manque, "version": version, "manque": manque, "sans_portraits": sans_portraits,
            "sans_cartes": sans_cartes, "sans_visages": sans_visages, "message": message}
