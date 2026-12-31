"""1.72 (demande du propriétaire du 31/12/2026) : les chansons à retrouver après la soirée.

Un lien d'écoute vient de la liste collée (une IA l'a cherché) ; il n'est gardé que s'il mène chez YouTube, Spotify ou Apple Music. Une IA
invente parfois une adresse : `verifier` demande à YouTube et à Spotify ce qu'il y a derrière. Sans lien sûr, l'invité reçoit une recherche
(artiste et titre), qui marche toujours. L'appli ne télécharge ni ne garde aucune musique."""
from __future__ import annotations

import re
import unicodedata
from urllib.parse import quote, urlsplit

SERVICES = {"youtube": ("www.youtube.com", "youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"),
            "spotify": ("open.spotify.com",),
            "apple": ("music.apple.com",)}
RECHERCHES = {"youtube": "https://www.youtube.com/results?search_query=", "spotify": "https://open.spotify.com/search/",
              "apple": "https://music.apple.com/fr/search?term="}
OEMBED = {"youtube": "https://www.youtube.com/oembed?format=json&url=", "spotify": "https://open.spotify.com/oembed?url="}
LIEN_MAX = 300


def service_de(lien) -> str:
    """« youtube », « spotify », « apple », ou vide : une adresse https d'un de ces services, rien d'autre."""
    texte = str(lien or "").strip()
    if not texte or len(texte) > LIEN_MAX or re.search(r"[\s<>\"'\\]", texte):
        return ""
    try:
        u = urlsplit(texte)
        if u.scheme != "https" or u.username or u.password or u.port not in (None, 443) or len(u.path) < 2:
            return ""
    except ValueError:
        return ""
    return next((s for s, hotes in SERVICES.items() if (u.hostname or "") in hotes), "")


def trier(champs) -> dict[str, str]:
    """Les liens reconnus parmi des colonnes, quel que soit leur ordre ; le premier de chaque service gagne."""
    sortie: dict[str, str] = {}
    for c in champs:
        c = re.sub(r"^\[[^\]]*\]\((.*)\)$", r"\1", str(c or "").strip()).strip("<>")          # une IA écrit parfois [YouTube](https://…)
        if s := service_de(c):
            sortie.setdefault(s, c)
    return sortie


def ecoute(c: dict) -> dict[str, dict]:
    """Pour chaque service : l'adresse, et si c'est le lien de la chanson (`sur`) ou une recherche."""
    mots = quote(" ".join(x for x in (c.get("artiste"), c.get("titre")) if x) or f"{c.get('pays') or ''} Eurovision", safe="")
    return {s: ({"lien": c[f"lien_{s}"], "sur": True} if service_de(c.get(f"lien_{s}")) == s else {"lien": RECHERCHES[s] + mots, "sur": False})
            for s in SERVICES}


def _mots(texte) -> set[str]:
    t = "".join(x for x in unicodedata.normalize("NFD", str(texte or "")) if not unicodedata.combining(x)).casefold()
    return {m for m in re.findall(r"\w+", t) if len(m) > 1}


def verifier(service: str, lien: str, artiste: str, titre: str, lire) -> bool | None:
    """Vrai : la bonne chanson ; faux : page absente ou autre chanson ; None : on ne sait pas (pas de réponse, service sans contrôle).
    `lire(adresse)` rend (statut, objet JSON)."""
    if service not in OEMBED:
        return None
    try:
        statut, d = lire(OEMBED[service] + quote(lien, safe=""))
    except Exception:                       # noqa: BLE001 — pas de réseau : le lien reste, sans avoir été contrôlé
        return None
    if statut in (400, 401, 403, 404):
        return False
    if statut != 200 or not isinstance(d, dict):
        return None
    vu = _mots(f"{d.get('title') or ''} {d.get('author_name') or ''}")
    voulu = _mots(titre) or _mots(artiste)
    return bool(voulu) and len(voulu & vu) * 2 >= len(voulu)


def vivant(service: str, lien: str, lire) -> bool:
    """1.73 : pour un lien de confiance (le catalogue) : faux seulement si la page n'existe pas (404, ou 400 pour un identifiant faux).
    Une vidéo qui refuse l'incrustation (401, 403) se regarde quand même ; pas de réponse : le lien reste."""
    if service not in OEMBED:
        return True
    try:
        return lire(OEMBED[service] + quote(lien, safe=""))[0] not in (400, 404)
    except Exception:                       # noqa: BLE001 — pas de réseau
        return True
