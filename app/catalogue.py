"""1.73 (demande du propriétaire du 31/12/2026) : les éditions de l'Eurovision, lues sur GitHub.

Quatre dépôts publics, sans clé ni compte :
- `jekrch/eurovision-ranker` (MIT), la source principale : chansons, ordres de passage, votes, une vidéo YouTube par chanson, de 1956 à
  l'édition en cours (`mainCurrent.csv`, rempli dès février) ; Eurovision Asia ; pays organisateurs ; paroles (voir `paroles.py`) ;
- `robertbozsik/eurovision-songs-audio-features` : des titres Spotify, finales de 1956 à 2019 seulement, figé en 2020 ;
- `EurovisionAPI/dataset` : les votes d'une édition récente, là quelques jours après la finale (la source principale les a eus bien plus tard) ;
- `dora727/esc-json` (1.75) : le classement d'Eurovision Asia.

Chaque fichier est gardé dans `<données>/catalogue/` : GitHub muet ou fichier abîmé, la dernière bonne copie sert. Rien n'est écrit ailleurs ;
les paroles ne sont lues que pour `paroles.py`. Module sans FastAPI : `lire(adresse)` rend des octets ou lève une exception."""
from __future__ import annotations

import csv
import io
import json
import logging
import re
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

BRUT = "https://raw.githubusercontent.com/"
RANKER = BRUT + "jekrch/eurovision-ranker/HEAD/public/"
VOTES = BRUT + "EurovisionAPI/dataset/HEAD/data/senior/"
CONCURRENTS = "https://api.github.com/repos/EurovisionAPI/dataset/contents/data/senior/"
HEURE = 3600
# nom : (adresse, âge au-delà duquel on relit, colonnes obligatoires, lignes au moins)
FICHIERS = {
    "historique": (RANKER + "main.csv", 24 * HEURE, ("year", "to_country_id", "performer", "song", "running_final", "youtube_url"), 1500),
    "courant": (RANKER + "mainCurrent.csv", HEURE, ("year", "to_country_id", "performer", "song", "running_final", "youtube_url"), 1),
    # 1.75 : le classement d'Eurovision Asia (un JSON, mis à plat par `_analyser`)
    "asie_rangs": (BRUT + "dora727/esc-json/HEAD/esca.json", 24 * HEURE, ("year", "code", "rang"), 1),
    "asie": (RANKER + "asia.csv", 24 * HEURE, ("year", "to_country_id", "performer", "song", "youtube_url"), 1),
    "editions": (RANKER + "contestInfo.csv", 24 * HEURE, ("year", "status", "host_country_id"), 60),
    "spotify": (BRUT + "robertbozsik/eurovision-songs-audio-features/HEAD/data/eurovision_with_uris.csv", 30 * 24 * HEURE,
                ("Year", "Song", "uri"), 1000),
    # 1.74 : lus au besoin seulement (paroles.py) : une édition que l'archive des paroles n'a pas encore
    "textes": (RANKER + "lyrics.csv", 6 * HEURE, ("id", "year", "lyrics", "eng_lyrics"), 1000),
    "textes_asie": (RANKER + "lyricsAsia.csv", 24 * HEURE, ("id", "year", "lyrics", "eng_lyrics"), 1),
    "participants": (BRUT + "jekrch/eurovision-scraper/HEAD/data/participants.csv", 24 * HEURE, ("year", "country_id", "languages", "songwriters"), 1000),
}
AU_BESOIN = ("asie_rangs", "textes", "textes_asie", "participants")
TOUJOURS = tuple(n for n in FICHIERS if n not in AU_BESOIN)
NOUVEL_ESSAI_S = 300           # après un échec, on ne redemande pas avant cinq minutes
TAILLE_MAX = 6 * 1024 * 1024
JURY_ET_PUBLIC = 2016          # avant, un seul total : rien à ranger dans « jury » et « public »
PLACES_D_OFFICE = 2004         # l'année des premières demi-finales
BIG5 = ("DE", "ES", "FR", "GB", "IT")
NOMS = {"AD": "Andorre", "AL": "Albanie", "AM": "Arménie", "AT": "Autriche", "AU": "Australie", "AZ": "Azerbaïdjan", "BA": "Bosnie-Herzégovine",
        "BD": "Bangladesh", "BE": "Belgique", "BG": "Bulgarie", "BT": "Bhoutan", "BY": "Bélarus", "CH": "Suisse", "CS": "Serbie-et-Monténégro",
        "CY": "Chypre", "CZ": "Tchéquie", "DE": "Allemagne", "DK": "Danemark", "EE": "Estonie", "ES": "Espagne", "FI": "Finlande", "FR": "France",
        "GB": "Royaume-Uni", "GE": "Géorgie", "GR": "Grèce", "HR": "Croatie", "HU": "Hongrie", "IE": "Irlande", "IL": "Israël", "IS": "Islande",
        "IT": "Italie", "KH": "Cambodge", "KR": "Corée du Sud", "KZ": "Kazakhstan", "LA": "Laos", "LT": "Lituanie", "LU": "Luxembourg",
        "LV": "Lettonie", "MA": "Maroc", "MC": "Monaco", "MD": "Moldavie", "ME": "Monténégro", "MK": "Macédoine du Nord", "MN": "Mongolie",
        "MT": "Malte", "MY": "Malaisie", "NL": "Pays-Bas", "NO": "Norvège", "NP": "Népal", "PH": "Philippines", "PL": "Pologne",
        "PT": "Portugal", "RO": "Roumanie", "RS": "Serbie", "RU": "Russie", "SE": "Suède", "SI": "Slovénie", "SK": "Slovaquie",
        "SM": "Saint-Marin", "TH": "Thaïlande", "TR": "Turquie", "UA": "Ukraine", "VN": "Viêt Nam", "YU": "Yougoslavie"}
DISPARUS = ("CS", "YU")        # sans drapeau dans l'appli : le nom seul
LOG = logging.getLogger("douze_points")


def cle(texte) -> str:
    """Un titre ou un nom réduit à ses lettres et chiffres, sans accents ni casse."""
    t = "".join(c for c in unicodedata.normalize("NFD", str(texte or "")) if not unicodedata.combining(c)).casefold()
    return re.sub(r"[\W_]+", "", t)


def _mots(texte) -> set[str]:
    t = "".join(c for c in unicodedata.normalize("NFD", str(texte or "")) if not unicodedata.combining(c)).casefold()
    return set(re.findall(r"\w+", t))


def meme_chanson(c: dict, x: dict) -> bool:
    """La chanson de la soirée et celle du catalogue : même titre, ou même artiste, à l'orthographe près. Une ligne sans titre ni artiste passe."""
    paires = [(c.get("titre"), x["titre"]), (c.get("artiste"), x["artiste"])]
    paires = [(a, b) for a, b in paires if cle(a) and cle(b)]
    return not paires or any(cle(a) == cle(b) or len(_mots(a) & _mots(b)) * 2 >= max(len(_mots(a)), len(_mots(b))) for a, b in paires)


def famille(concours) -> str:
    """« europe », « asie », ou vide : un concours que ces dépôts ne connaissent pas (Intervision, Eurovision Junior…)."""
    return {"eurovision": "europe", "eurovisionsongcontest": "europe", "concourseurovisiondelachanson": "europe",
            "eurovisionasia": "asie", "eurovisionasie": "asie", "eurovisionsongcontestasia": "asie"}.get(cle(concours), "")


def _entier(v, maxi: int = 9999) -> int | None:
    try:
        n = int(float(str(v).strip()))
    except (ValueError, OverflowError):
        return None
    return n if 0 <= n <= maxi else None


def _youtube(v) -> str | None:
    """L'adresse complète, à partir d'un identifiant ou d'une adresse (les deux se trouvent dans la source)."""
    m = re.search(r"(?:^|v=|youtu\.be/|embed/)([\w-]{11})(?:$|[?&])", str(v or "").strip())
    return f"https://www.youtube.com/watch?v={m[1]}" if m else None


def _texte(v) -> str:
    return " ".join(str(v or "").split())[:120]


def associer(chansons: list[dict], connues: list[dict], code_de) -> dict[int, dict]:
    """Chanson de la soirée → la même chez `connues` ({code, titre, artiste…}), par le pays ; deux chansons du même pays (1956) : par le titre."""
    par: dict[str, list[dict]] = {}
    for x in connues:
        par.setdefault(x["code"], []).append(x)
    noms = {cle(v): k for k, v in NOMS.items()}
    sortie = {}
    for c in chansons:
        candidats = par.get(code_de(c) or noms.get(cle(c.get("pays")), ""), [])
        bons = candidats if len(candidats) == 1 else [x for x in candidats if meme_chanson(c, x)]
        if len(bons) == 1:
            sortie[c["id"]] = bons[0]
    return sortie


class Catalogue:
    def __init__(self, dossier: Path, lire, horloge=time.time):
        self.dossier, self.lire, self.horloge = Path(dossier), lire, horloge
        self.echecs: dict[str, tuple[float, str]] = {}
        self._lues: dict[str, tuple[int, list[dict]]] = {}
        self._votes: dict[tuple, tuple[float, dict | None]] = {}
        self._verrou = threading.Lock()

    # ------------------------------------------------ les copies
    def _chemin(self, nom: str) -> Path:
        return self.dossier / f"{nom}.csv"

    @staticmethod
    def _analyser(nom: str, octets: bytes) -> list[dict]:
        _, _, colonnes, mini = FICHIERS[nom]
        if nom == "asie_rangs":
            lignes = [{"year": a, "code": k, "rang": x.get("GF")} for a, pays in json.loads(octets).items() for k, x in pays.items()]
        else:
            lignes = list(csv.DictReader(io.StringIO(octets.decode("utf-8-sig"))))
        if not lignes or not set(colonnes) <= set(lignes[0]):
            raise ValueError("colonnes inattendues")
        if len(lignes) < mini:
            raise ValueError(f"{len(lignes)} lignes seulement")
        return lignes

    def _relire(self, nom: str, force: bool) -> None:
        adresse, age, _, _ = FICHIERS[nom]
        chemin, t = self._chemin(nom), self.horloge()
        if not force:
            if chemin.is_file() and 0 <= t - chemin.stat().st_mtime < age:
                return
            if nom in self.echecs and t - self.echecs[nom][0] < NOUVEL_ESSAI_S:
                return
        try:
            octets = self.lire(adresse)
            self._analyser(nom, octets)
            self.dossier.mkdir(parents=True, exist_ok=True)
            essai = chemin.with_suffix(".tmp")
            essai.write_bytes(octets)
            essai.replace(chemin)
            self.echecs.pop(nom, None)
        except Exception as e:              # noqa: BLE001 — GitHub muet ou fichier abîmé : la copie d'avant reste
            self.echecs[nom] = (t, type(e).__name__)
            LOG.info("Catalogue Eurovision : %s non relu (%s)", nom, type(e).__name__)

    def rafraichir(self, noms=TOUJOURS, force: bool = False) -> None:
        with self._verrou, ThreadPoolExecutor(max_workers=len(FICHIERS)) as fils:
            list(fils.map(lambda n: self._relire(n, force), noms))

    def lignes(self, nom: str) -> list[dict]:
        chemin = self._chemin(nom)
        try:
            quand = chemin.stat().st_mtime_ns
            if self._lues.get(nom, (None,))[0] != quand:
                self._lues[nom] = (quand, self._analyser(nom, chemin.read_bytes()))
            return self._lues[nom][1]
        except (OSError, ValueError, AttributeError, csv.Error):
            return []

    def lu_le(self) -> str | None:
        """Quand la copie de l'édition en cours a été relue (la plus fraîche)."""
        try:
            return datetime.fromtimestamp(self._chemin("courant").stat().st_mtime, timezone.utc).isoformat(timespec="seconds")
        except OSError:
            return None

    # ------------------------------------------------ une édition
    def _edition(self, concours, annee: int) -> list[dict]:
        """Les lignes de cette année, une par chanson : l'édition en cours passe devant l'historique."""
        noms = {"europe": ("courant", "historique"), "asie": ("asie",)}.get(famille(concours), ())
        vues, sortie = set(), []
        for nom in noms:
            for r in self.lignes(nom):
                k = (str(r.get("to_country_id") or "").upper(), cle(r.get("song")))
                if str(r.get("year")) == str(annee) and k not in vues:
                    vues.add(k)
                    sortie.append(r)
        return sortie

    def edition(self, annee: int) -> dict | None:
        """1.75 : la ville, le pays hôte et les dates d'une édition ; None si elle n'est pas connue ou n'a pas eu lieu."""
        r = next((r for r in self.lignes("editions") if str(r.get("year")) == str(annee) and r.get("status") != "cancelled"), None)
        if not r:
            return None
        jours = {e: str(r.get(k) or "") for e, k in (("demi1", "sf1_date"), ("demi2", "sf2_date"), ("finale", "final_date"))}
        return {"ville": _texte(r.get("host_city"))[:60], "pays_hote": str(r.get("host_country_id") or "").upper()[:2],
                "dates": {e: j for e, j in jours.items() if re.fullmatch(r"\d{4}-\d{2}-\d{2}", j)}}

    def _hote(self, annee: int) -> str:
        return next((str(r.get("host_country_id") or "").upper() for r in self.lignes("editions") if str(r.get("year")) == str(annee)), "")

    def _chanson(self, r: dict, annee: int, demi: bool, spotify: dict, hote: str) -> dict:
        code = str(r.get("to_country_id") or "").upper()[:2]
        cote = "sf" if demi else "final"
        rang = _entier(r.get(f"place_{cote}"), 99) or None
        if annee == 1956 and rang != 1:      # seul le vainqueur a été annoncé
            rang = None
        deux = annee >= JURY_ET_PUBLIC
        office = not demi and annee >= PLACES_D_OFFICE and code
        titre = _texte(r.get("song"))
        titre = "" if titre.casefold() in ("tba", "tbd") else titre
        return {"code": code, "code_pays": "" if code in DISPARUS else code, "pays": NOMS.get(code) or _texte(r.get("to_country")),
                "artiste": "" if _texte(r.get("performer")).casefold() in ("tba", "tbd") else _texte(r.get("performer")), "titre": titre,
                "jury": _entier(r.get(f"points_jury_{cote}")) if deux else None, "public": _entier(r.get(f"points_tele_{cote}")) if deux else None,
                "rang": rang, "statut": ("Big 5" if code in BIG5 else "Hôte" if code == hote else "") if office else "",
                "liens": {k: v for k, v in (("youtube", _youtube(r.get("youtube_url"))), ("spotify", spotify.get((str(annee), cle(titre))))) if v}}

    def _spotify(self) -> dict:
        return {(str(r["Year"]), cle(r["Song"])): f"https://open.spotify.com/track/{r['uri']}"
                for r in self.lignes("spotify") if re.fullmatch(r"[A-Za-z0-9]{22}", str(r.get("uri") or "")) and cle(r["Song"])}

    def pays(self, concours, annee: int, emission: str = "finale") -> list[dict]:
        """Toutes les chansons de l'édition, sans ordre."""
        if famille(concours) == "asie":
            self.rafraichir(("asie_rangs",))
            rangs = {str(r["code"]).upper(): _entier(r.get("rang"), 99) or None for r in self.lignes("asie_rangs") if str(r["year"]) == str(annee)}
            sortie = [self._chanson(r, annee, False, {}, "") for r in self._edition(concours, annee)]
            return [{**x, "statut": "", "rang": rangs.get(x["code"])} for x in sortie]
        s, h = self._spotify(), self._hote(annee)
        return [self._chanson(r, annee, emission in ("demi1", "demi2"), s, h) for r in self._edition(concours, annee)]

    def liste(self, concours, annee: int, emission: str) -> list[dict]:
        """Les chansons d'une émission dans l'ordre de passage ; vide si cet ordre n'est pas (tout entier) connu."""
        demi = emission in ("demi1", "demi2")
        if famille(concours) == "asie":          # 1.75 : l'ordre de passage n'est publié nulle part : par pays, une fois le concours passé
            toutes = sorted(self.pays(concours, annee), key=lambda x: cle(x["pays"]))
            return toutes if not demi and toutes and all(x["rang"] for x in toutes) else []
        colonne = "running_sf" if demi else "running_final"
        # une seule demi-finale de 2004 à 2007 (numéro 0) : c'est la « première »
        numeros = {"demi1": ("0", "1"), "demi2": ("2",)}.get(emission)
        ordre = {}
        for r in self._edition(concours, annee):
            n = _entier(r.get(colonne), 99)
            if n and (not numeros or str(r.get("sf_num") or "").strip() in numeros):
                if n in ordre:                    # deux chansons au même numéro : liste en cours d'écriture
                    return []
                ordre[n] = r
        mini = (10 if demi else 20) if annee >= PLACES_D_OFFICE else 7
        # un numéro peut manquer (pays disqualifié la veille), pas plus de deux
        if len(ordre) < mini or max(ordre) - len(ordre) > 2:
            return []
        s, h = self._spotify(), self._hote(annee)
        liste = [self._chanson(ordre[n], annee, demi, s, h) for n in sorted(ordre)]
        # concours passé : une ligne sans rang est un pays retiré après le tirage (Pays-Bas, finale 2024) ; 1956 n'a que son vainqueur
        classees = [x for x in liste if x["rang"]]
        return classees if len(classees) * 2 > len(liste) else liste

    def apparier(self, chansons: list[dict], concours, annee: int, emission: str, code_de) -> dict[int, dict]:
        """Chanson de la soirée → chanson du catalogue, par le pays ; deux chansons du même pays (1956) : par le titre."""
        return associer(chansons, self.pays(concours, annee, emission), code_de)

    # ------------------------------------------------ pour les paroles (1.74)
    def textes(self, concours, annee: int) -> list[dict]:
        """Paroles et auteurs d'une édition récente, dans la forme de `paroles.fiche` (sans traduction française : il n'y en a pas ici)."""
        asie = famille(concours) == "asie"
        dits = {r["id"]: r for r in self.lignes("textes_asie" if asie else "textes") if r.get("id")}
        gens = {str(r.get("country_id") or "").upper(): r for r in self.lignes("participants") if str(r.get("year")) == str(annee)} if not asie else {}
        sortie = []
        for r in self._edition(concours, annee):
            code, t = str(r.get("to_country_id") or "").upper()[:2], dits.get(r.get("id")) or {}
            g = gens.get(code) or {}
            auteurs = [x.strip()[:80] for x in re.split(r"[|;]", g.get("songwriters") or f"{r.get('composers') or ''};{r.get('lyricists') or ''}") if x.strip()]
            sortie.append({"code": code, "artiste": _texte(r.get("performer")), "titre": _texte(r.get("song")), "vo": t.get("lyrics") or "", "fr": "",
                           "en": t.get("eng_lyrics") or "", "langues": [x.strip().casefold() for x in (g.get("languages") or "").split("|") if x.strip()],
                           "infos": {"auteurs": list(dict.fromkeys(auteurs))[:30]}})
        return sortie

    def passe(self, code: str, annee: int) -> dict:
        """Ce pays à l'Eurovision avant cette édition : jamais son résultat de l'année, un invité ne l'a peut-être pas vu."""
        lignes = [r for n in ("historique", "courant") for r in self.lignes(n)
                  if str(r.get("to_country_id") or "").upper() == code and str(r.get("year")).isdigit() and int(r["year"]) < annee and str(r["year"]) != "2020"]
        rangs = {int(r["year"]): _entier(r.get("place_final"), 99) for r in lignes if _entier(r.get("place_final"), 99) and not (r["year"] == "1956" and r["place_final"] != "1")}
        meilleur = min(rangs.values(), default=None)
        return {"participations": len({r["year"] for r in lignes}), "victoires": sorted(a for a, p in rangs.items() if p == 1),
                "meilleur": meilleur, "meilleur_annee": max((a for a, p in rangs.items() if p == meilleur), default=None)}

    # ------------------------------------------------ les vrais votes d'une édition récente
    def _json(self, adresse: str):
        return json.loads(self.lire(adresse).decode("utf-8"))

    def _manche(self, annee: int, manche: str, codes: dict[int, str]) -> dict[str, dict]:
        sortie = {}
        for p in self._json(f"{VOTES}{annee}/rounds/{manche}.json").get("performances") or []:
            points = {s.get("name"): _entier(s.get("points")) for s in p.get("scores") or []}
            code, rang = codes.get(p.get("contestantId")), _entier(p.get("place"), 99)
            if code and rang:
                seul = "jury" not in points and "public" not in points      # demi-finales de 2023 à 2025 : le public seul
                sortie[code] = {"rang": rang, "jury": points.get("jury"), "public": points.get("total") if seul and annee >= 2023 else points.get("public")}
        return sortie

    def votes(self, concours, annee: int, emission: str, chansons: list[dict], code_de) -> tuple[dict[int, dict], str]:
        """Les vrais votes par chanson ({jury, public, rang, qualifie}) et leur source. Vides tant qu'aucun dépôt ne les a."""
        demi = emission in ("demi1", "demi2")
        finalistes = {str(r.get("to_country_id") or "").upper() for r in self._edition(concours, annee) if _entier(r.get("running_final"), 99)}
        trouves = {i: {**{k: x[k] for k in ("jury", "public", "rang")}, "qualifie": x["code"] in finalistes if finalistes else None}
                   for i, x in self.apparier(chansons, concours, annee, emission, code_de).items() if x["rang"]}
        if trouves:
            return trouves, "esc-json" if famille(concours) == "asie" else "eurovision-ranker"
        if famille(concours) != "europe" or annee < JURY_ET_PUBLIC:
            return {}, ""
        cle_ = (annee, demi and emission)
        if cle_ not in self._votes or self.horloge() - self._votes[cle_][0] >= (HEURE if self._votes[cle_][1] else NOUVEL_ESSAI_S):
            try:
                codes = {}
                for d in self._json(f"{CONCURRENTS}{annee}/contestants"):
                    if m := re.fullmatch(r"(\d+)_([a-z]{2})", str(d.get("name") or "")):
                        codes[int(m[1])] = m[2].upper()
                manche = self._manche(annee, {"demi1": "semifinal1", "demi2": "semifinal2"}.get(emission, "final"), codes)
                if demi:
                    try:
                        final = set(self._manche(annee, "final", codes))
                    except Exception:       # noqa: BLE001 — la finale n'est pas encore là : les qualifiés non plus
                        final = set()
                    manche = {k: {**v, "qualifie": k in final if final else None} for k, v in manche.items()}
                self._votes[cle_] = (self.horloge(), manche)
            except Exception as e:          # noqa: BLE001 — pas encore publié, ou GitHub muet
                LOG.info("Catalogue Eurovision : votes %s non lus (%s)", annee, type(e).__name__)
                self._votes[cle_] = (self.horloge(), None)
        manche = self._votes[cle_][1] or {}
        return {c["id"]: manche[code_de(c)] for c in chansons if code_de(c) in manche}, "EurovisionAPI" if manche else ""
