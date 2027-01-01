"""1.51 (demande du propriétaire du 26/12/2026) : l'habillage des écrans de la télé, choisi pour chaque soirée.

Un habillage est une donnée (couleurs, décor, motif, police, carte, sachet), jamais du code. Deux sortes : les éditions de
l'Eurovision (app/habillages/*.json) et ceux que l'hôte colle dans les Réglages (table `habillage`, identifiant « perso-… » ; les
huit styles fournis par la 1.51 sont partis en 1.53, à sa demande). Vide : « Cœurs », l'allure de la 1.50 (frontend/src/lib/habillage.js, DEPART).

Un habillage collé est copié dans la soirée dès qu'on le choisit ; les autres, au début du dévoilement. Une soirée jouée ne change donc
plus d'allure, même si l'original disparaît. Un habillage illisible ou disparu : « Cœurs », la soirée continue.

Un habillage collé prend le monde d'une édition avec ses couleurs à lui : `natif` joint les couleurs d'origine de ce monde, que l'écran remplace
(habillage.js, `nuance`)."""
from __future__ import annotations

import json
import re
import secrets
from pathlib import Path

DOSSIER = Path(__file__).parent / "habillages"
COEURS = {"id": "", "nom": "Cœurs", "description": "La trame de cœurs de l'appli.", "groupe": "coeurs", "ia": ""}
LOURD = 20 * 1024


def _charger(dossier: Path) -> dict[str, dict]:
    return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted(dossier.glob("*.json"), key=lambda f: f.stem, reverse=True)}


FOURNIS = _charger(DOSSIER)                                         # les éditions, de la plus récente à la plus ancienne
# 1.59 : les mises en scène en volume, sur les photos du lieu (frontend/src/lib/spectacles) ; leur décor s'appelle « photo »
SCENES = ("malmo-2024", "copenhague-2014", "malmo-2024-notice", "copenhague-2014-papier", "lot-et-garonne",
          # 1.78 : les villes en photo (frontend/src/lib/spectacles/villes), et Paris les toits, Athènes l'atelier
          "burgas-2027", "vienne-2026", "bale-2025", "liverpool-2023", "turin-2022", "rotterdam-2021", "rotterdam-2020",
          "tel-aviv-2019", "lisbonne-2018", "kyiv-2017", "stockholm-2016", "vienne-2015", "malmo-2013", "bakou-2012",
          "dusseldorf-2011", "oslo-2010", "londres", "paris-toits", "paris-cabaret", "paris-vitrines", "rome",
          "athenes-atelier", "athenes-theatre", "helsinki-brise-glace", "helsinki-sauna",
          # 1.79 : les mondes tout en 3D (frontend/src/lib/spectacles/mondes)
          "burgas-2027-3d", "vienne-2026-3d", "bale-2025-3d", "liverpool-2023-3d", "turin-2022-3d", "rotterdam-2021-3d",
          "rotterdam-2020-3d", "tel-aviv-2019-3d", "lisbonne-2018-3d", "kyiv-2017-3d", "stockholm-2016-3d", "vienne-2015-3d",
          "malmo-2013-3d", "bakou-2012-3d", "dusseldorf-2011-3d", "oslo-2010-3d", "paris-3d")
# 1.63 (demande du propriétaire du 29/12/2026) : trois modes par lieu, graphique, 3D et photo réaliste. `habillage` : vide tant qu'il
# n'est pas fait ; l'écran montre alors son image, « En cours » en filigrane (frontend/public/modes/<image>.webp).
MODES = ("graphique", "volume", "photo")
# 1.69 (demande du propriétaire du 29/12/2026) : les thèmes personnels, sans lien avec une édition ni un pays, rangés à côté de « Cœurs »
THEMES = ("lot-et-garonne",)
LIEUX = json.loads((Path(__file__).parent / "modes.json").read_text(encoding="utf-8"))
NATIFS = {d["decor"]["nom"]: k for k, d in FOURNIS.items() if "scene" not in d["decor"]}         # monde → l'édition qui l'a dessiné
VIFS = {n for n, k in NATIFS.items() if FOURNIS[k]["decor"]["vif"]}


def a_scene(d: dict | None) -> bool:
    """1.59.1 : un habillage résolu qui se joue en photo et en 3D ; l'écran n'y est plus un aplat de couleur (les lampes le savent)."""
    return bool(((d or {}).get("donnees", d or {}).get("decor") or {}).get("scene"))


def colles(cx) -> dict[str, dict]:
    sortie = {}
    for r in cx.execute("SELECT id, donnees FROM habillage ORDER BY cree_le DESC, id"):
        try:
            sortie[r["id"]] = json.loads(r["donnees"])
        except ValueError:
            continue
    return sortie


def a_l_essai(cx) -> set[str]:
    return {r["id"] for r in cx.execute("SELECT id FROM habillage WHERE essai=1")}


def liste(cx=None, donnees: bool = False) -> list[dict]:
    """Ce qui se choisit : « Cœurs », les thèmes personnels, les éditions de la plus récente à la plus ancienne, puis ceux de l'hôte."""
    sortie, essais = [dict(COEURS)], a_l_essai(cx) if cx is not None else set()
    themes = {k: FOURNIS[k] for k in THEMES if k in FOURNIS}
    for groupe, tous in (("themes", themes), ("editions", dict(sorted(((k, d) for k, d in FOURNIS.items() if k not in themes), key=lambda x: not x[0][0].isdigit()))), ("perso", colles(cx) if cx is not None else {})):
        for k, d in tous.items():
            sortie.append({"id": k, "nom": d["nom"], "description": d["description"], "groupe": groupe, "ia": ia(d), "sources": d.get("sources") or [], "essai": k in essais,
                           **({"donnees": complet(k, d)} if donnees else {})})
    return sortie


def lieux() -> list[dict]:
    """Les éditions puis les capitales, avec leurs trois modes. Un habillage annoncé mais absent des éditions reste « en cours »."""
    return [{**x, **{m: [{**v, "habillage": v["habillage"] if v["habillage"] in FOURNIS else None} for v in x[m]] for m in MODES}} for x in LIEUX]


_GRAPHIQUES = {v["habillage"]: (x["graphique"][0]["habillage"] if x["graphique"] else "") for x in LIEUX for m in MODES for v in x[m] if v["habillage"]}


def graphique_de(identifiant: str) -> str:
    """1.82 : l'habillage graphique de la même édition (« 2024-malmo-3d » : « 2024-malmo ») ; lui-même pour un thème ou un habillage de l'hôte ;
    vide pour une capitale, qui n'en a pas, et pour Cœurs."""
    return _GRAPHIQUES.get(identifiant, identifiant) or ""


def ia(d: dict) -> str:
    """L'IA qui a rendu ce fichier, d'après elle ; vide si elle ne l'a pas dit (ou a laissé le modèle tel quel)."""
    nom = str(d.get("ia") or "").strip()
    return "" if nom.upper().startswith("À REMPLACER") else nom


def trouver(cx, identifiant: str) -> dict | None:
    return FOURNIS.get(identifiant) or colles(cx).get(identifiant)


def complet(identifiant: str, donnees: dict) -> dict:
    """Les données prêtes pour l'écran : un habillage collé reçoit les couleurs d'origine du monde qu'il emprunte."""
    origine = NATIFS.get(donnees["decor"]["nom"])
    if identifiant == origine or origine not in FOURNIS:
        return donnees
    return {**donnees, "natif": {k: FOURNIS[origine][k] for k in ("decor", "textes", "motif")}}


def resolu(s) -> dict | None:
    """L'habillage d'une soirée, prêt pour l'écran : { id, donnees }, ou None (« Cœurs »)."""
    identifiant = s["habillage"] or ""
    if not identifiant:
        return None
    donnees = None
    if s["habillage_fige"]:
        try:
            donnees = json.loads(s["habillage_fige"])
        except ValueError:
            donnees = None
    donnees = donnees or FOURNIS.get(identifiant)
    return {"id": identifiant, "donnees": complet(identifiant, donnees)} if donnees else None


def fige(s) -> str | None:
    """La copie gardée dans la soirée au début du dévoilement."""
    r = resolu(s)
    return json.dumps(r["donnees"], ensure_ascii=False) if r else None


# ---------------------------------------------------------------- lire et contrôler un habillage collé
POLICES = {"Federo": 400, "Outfit": 600, "Rubik": 800, "Fredoka": 600, "Josefin Sans": 700, "Unbounded": 700, "Red Hat Display": 800,
           "Bodoni Moda": 700, "Barlow Condensed": 700, "Inter Tight": 800, "Lexend": 700, "Cinzel": 700, "Montserrat": 700,
           "Space Grotesk": 600, "Plus Jakarta Sans": 700, "Cormorant Garamond": 700, "Syne": 700, "Figtree": 700}
# 1.52 : ce qu'on voit vraiment à l'écran, pour que l'IA choisisse en connaissance de cause (et dise si rien ne convient)
MONDES = {"motif": "ton motif répété en grille, qui grossit et rétrécit en vagues lentes ; aucun dessin de plus",
          "trainees": "des feuillets empilés qui ondulent, des traits d'or qui dessinent une architecture, une feuille d'arbre",
          "trame": "de grandes nappes de soie qui flottent, bords défaits en points d'imprimerie ; croix",
          "colonnes": "une aurore boréale en colonnes de lumière verticales",
          "barres": "une onde sonore en barres, comme un égaliseur",
          "voiles": "un soleil rond au milieu et des broderies de lignes très fines, comme un jardin vu du ciel",
          "lignes": "un ruban de papier par pays, aux couleurs de son drapeau, qui rayonne depuis le milieu ; un ruban plié",
          "eventail": "des éventails de lames plates et colorées qui s'ouvrent",
          "facettes": "des triangles de métal qui tournent dans la nuit, des néons en triangle",
          "filaments": "le fond de la mer : méduses, étoiles de mer et plancton dessinés au trait, vagues transparentes",
          "perles": "des colliers de grosses perles brodées qui se balancent, des rayons derrière",
          "houle": "de larges vagues en couches, comme du papier découpé, qui déferlent de deux coins",
          "graines": "des aigrettes de pissenlit lumineuses qui volent et se rassemblent en un globe",
          "prisme": "une pierre taillée vue de face, qui tourne : des facettes de verre autour des textes, des éclats de lumière",
          "ponts": "des rubans de boules lumineuses arc-en-ciel qui se tordent et traversent l'écran",
          "papillons": "des papillons aux ailes toutes différentes, qui battent dans un nuage de poussière colorée",
          "flammes": "des langues de feu comme des pétales, qui montent du bas et s'ouvrent dans les coins, avec des braises",
          "battements": "un grand cœur tracé à la lumière, en pose longue, qui bat ; des traits lumineux qui filent",
          "spheres": "de grosses perles brillantes et une foule de petites billes qui se rassemblent"}
PASSAGES = ("onde", "balayage", "trame", "colonnes", "barres", "disque", "bandes", "eventail", "pavage", "bulles")
HEX = re.compile(r"#[0-9a-f]{6}")
LIEN = re.compile(r"https://(www\.youtube\.com|youtube\.com|youtu\.be)/[\w\-?=&/.%]{1,200}")
C, P = "couleur", "trace"
SCHEMA = {
    "format": ("douze-points-habillage",), "version": (2,), "nom": ("texte", 40), "ia": ("texte", 60), "description": ("texte", 320), "sources": "liens",
    "motif": {"nom": ("texte", 40), "trace": P}, "decoupe": {"nom": ("texte", 40), "trace": P},
    "mouvement": {"style": ("vagues", "pulsation", "pluie", "spirale", "diagonale"), "vitesse": (0.5, 2.0), "creux": (0.05, 0.5), "plein": (0.7, 1.2)},
    "decor": {"nom": tuple(MONDES), "passage_forme": PASSAGES, "nuit": C, "clairiere": C, "lumiere": (0.1, 0.6), "attente": [C, 3, 3], "passage": [C, 2, 2],
              "or": [C, 2, 2], "fetes": [C, 5, 5], "rebours": {"fond": C, "chiffre": C}, "vif": "vif"},
    "textes": {"texte": C, "texte_doux": C, "or": C, "accent": C, "police": {"famille": tuple(POLICES), "graisse": (100.0, 900.0)}},
    "invites": [[C, 2, 2], 7, 7],
    "carte": {"modele": ("photo", "collection"), "detachement": ("lumiere", "battement"), "sortie": ("tombe", "glisse", "fond"), "arrondi": (0.0, 12.0), "semis": (0.0, 0.6),
              "cadre_public": [C, 3, 3], "cadre_jury": [C, 3, 3], "encre": C, "pointilles": C, "lumiere": C},
    "sachet": {"matiere": [C, 3, 6], "reflets": [C, 3, 3], "encre": C, "lueur": C},
}
FACULTATIFS = ("ia",)                          # 1.53 : l'IA qui a rendu le fichier ; les éditions et les réponses d'avant ne l'ont pas
VIF = {"nuit": C, "clairiere": C, "texte": C, "texte_doux": C}


def rvb(c: str) -> list[int]:
    return [int(c[k:k + 2], 16) for k in (1, 3, 5)]


def luminance(c: str) -> float:
    r = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in (v / 255 for v in rvb(c))]
    return 0.2126 * r[0] + 0.7152 * r[1] + 0.0722 * r[2]


def contraste(a: str, b: str) -> float:
    x, y = sorted((luminance(a), luminance(b)))
    return (y + 0.05) / (x + 0.05)


def clarte(c: str) -> float:
    v = rvb(c)
    return (max(v) + min(v)) / 510


def points(trace: str) -> list[tuple[float, float]] | None:
    """Les points d'un contour M, L, C, Z ; None s'il n'est pas permis."""
    if not re.fullmatch(r"M[\d.,\s-]+(?:[LC][\d.,\s-]+)+Z\s*", trace) or len(trace) > 3000:
        return None
    sortie, de, segments = [], (0.0, 0.0), 0
    for op, args in re.findall(r"([MLC])([^MLCZ]*)", trace):
        n = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?|-?\.\d+", args)]
        pas = 6 if op == "C" else 2
        if not n or len(n) % pas or any(not -0.5 <= x <= 100.5 for x in n) or (op == "M" and len(n) != 2):
            return None
        for i in range(0, len(n), pas):
            segments += op != "M"
            if op == "C":
                (x0, y0), (x1, y1, x2, y2, x3, y3) = de, n[i:i + 6]
                for k in range(1, 13):
                    t, s = k / 12, 1 - k / 12
                    sortie.append((s ** 3 * x0 + 3 * s * s * t * x1 + 3 * s * t * t * x2 + t ** 3 * x3, s ** 3 * y0 + 3 * s * s * t * y1 + 3 * s * t * t * y2 + t ** 3 * y3))
                de = (x3, y3)
            else:
                de = (n[i], n[i + 1])
                sortie.append(de)
    return sortie if 2 <= segments <= 40 else None


def aire(p) -> float:
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 20000


def _dedans(x: float, y: float, p) -> bool:
    c = False
    for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def visage(p) -> bool:
    """Le visage (un cercle de rayon 23 autour de 50, 48) tient dans la découpe."""
    from math import cos, pi, sin
    return all(_dedans(50 + 23 * cos(a * pi / 18), 48 + 23 * sin(a * pi / 18), p) for a in range(36))


def _forme(d, m, ou: str, err: list[str]) -> None:
    ici = ou or "le fichier"
    if isinstance(m, dict):
        if not isinstance(d, dict):
            err.append(f"« {ici} » doit être un objet {{ … }}.")
            return
        for k in m:
            if k not in d:
                if not ou and k in FACULTATIFS:
                    continue
                err.append(f"Il manque « {ou + '.' if ou else ''}{k} ».")
            else:
                _forme(d[k], m[k], f"{ou}.{k}" if ou else k, err)
        for k in d:
            if k not in m:
                err.append(f"« {str(ou + '.' if ou else '')}{str(k)[:40]} » est en trop : retire cette clé.")
    elif isinstance(m, list):
        genre, mini, maxi = m
        if not isinstance(d, list) or not mini <= len(d) <= maxi:
            err.append(f"« {ici} » doit avoir {mini if mini == maxi else f'{mini} à {maxi}'} éléments{f' (il y en a {len(d)})' if isinstance(d, list) else ''}.")
            return
        for i, x in enumerate(d):
            _forme(x, genre, f"{ici}[{i + 1}]", err)
    elif m == C:
        if not isinstance(d, str) or not HEX.fullmatch(d):
            err.append(f"« {ici} » doit être une couleur \"#rrggbb\" en minuscules.")
    elif m == P:
        if not isinstance(d, str) or points(d) is None:
            err.append(f"« {ici} » : un seul contour fermé, avec seulement M, L, C et Z en majuscules, des nombres de 0 à 100 et 40 segments au plus.")
    elif m == "liens":
        if not isinstance(d, list) or len(d) > 5 or any(not isinstance(x, str) or not LIEN.fullmatch(x) for x in d):
            err.append("« sources » : 5 liens au plus, en https://www.youtube.com/ ou https://youtu.be/.")
    elif m == "vif":
        if d is not None:
            _forme(d, VIF, ici, err)
    elif m[0] == "texte":
        if not isinstance(d, str) or not d.strip() or len(d) > m[1] or re.search(r"[<>\x00-\x1f]", d):
            err.append(f"« {ici} » : un texte de {m[1]} caractères au plus, sans « < » ni « > ».")
    elif isinstance(m[0], float):
        if isinstance(d, bool) or not isinstance(d, (int, float)) or not m[0] <= d <= m[1]:
            err.append(f"« {ici} » doit être un nombre de {m[0]:g} à {m[1]:g}.")
    elif isinstance(d, bool) or d not in m:
        err.append(f"« {ici} » doit être {' ou '.join(json.dumps(x, ensure_ascii=False) for x in m)}.")


def controler(d) -> list[str]:
    """Ce qui empêche de garder cet habillage, en français ; une liste vide : il est bon."""
    err: list[str] = []
    decor = d.get("decor") if isinstance(d, dict) else None
    if isinstance(decor, dict) and decor.get("nom") == "photo" and decor.get("scene") in SCENES:       # le reste se contrôle comme un autre
        d = {**d, "decor": {**{k: v for k, v in decor.items() if k != "scene"}, "nom": "motif"}}
    _forme(d, SCHEMA, "", err)
    if err:
        return err
    t, decor = d["textes"], d["decor"]
    for nom in ("nuit", "clairiere"):
        if clarte(decor[nom]) > 0.25:
            err.append(f"« decor.{nom} » ({decor[nom]}) est trop clair : reste sous 25 % de luminosité.")
        for k, mini in (("texte", 7), ("texte_doux", 4.5), ("or", 4.5), ("accent", 4.5)):
            if (c := contraste(t[k], decor[nom])) < mini:
                err.append(f"« textes.{k} » se lit mal sur « decor.{nom} » : contraste {c:.1f}, il faut {mini:g}. Éclaircis {t[k]}.")
    if contraste(decor["rebours"]["chiffre"], decor["rebours"]["fond"]) < 3:
        err.append("« decor.rebours » : le chiffre se lit mal sur son fond (contraste d'au moins 3).")
    if v := decor["vif"]:
        if decor["nom"] not in VIFS:
            err.append(f"« decor.vif » n'existe que pour {', '.join(sorted(VIFS))} : mets null.")
        for f in ("nuit", "clairiere"):
            if clarte(v[f]) < 0.45:
                err.append(f"« decor.vif.{f} » ({v[f]}) est trop sombre pour un fond vif : au moins 45 % de luminosité.")
            for k in ("texte", "texte_doux"):
                if (c := contraste(v[k], v[f])) < 7:
                    err.append(f"« decor.vif.{k} » se lit mal sur « decor.vif.{f} » : contraste {c:.1f}, il faut 7. Fonce {v[k]}.")
    a = decor["attente"]
    proches = [(x, y) for i, x in enumerate(a) for y in (*a[i + 1:], *decor["or"][:1]) if sum((p - q) ** 2 for p, q in zip(rvb(x), rvb(y))) < 45 ** 2]
    if proches:
        err.append(f"« decor.attente » : {proches[0][0]} et {proches[0][1]} se ressemblent trop (les trois couleurs entre elles, et avec « or »).")
    motif = points(d["motif"]["trace"])
    if aire(motif) < 0.4:
        err.append(f"« motif.trace » ne remplit que {aire(motif) * 100:.0f} % du carré : il en faut 40 au moins, sinon les drapeaux sont illisibles.")
    if not visage(points(d["decoupe"]["trace"])):
        err.append("« decoupe.trace » coupe le visage : un cercle de rayon 23 centré en (50, 48) doit y tenir entièrement.")
    return err


def convertir(d):
    """Une empreinte d'avant (version 1) : sa forme répétée en grille."""
    if not isinstance(d, dict) or d.get("format") != "douze-points-empreinte":
        return d
    decor = d.get("decor") if isinstance(d.get("decor"), dict) else {}
    return {**d, "format": "douze-points-habillage", "version": 2, "sources": [], "decor": {"nom": "motif", "passage_forme": "onde", **decor, "vif": None}}


def extraire(texte: str):
    """Le JSON dans la réponse entière d'une IA. Rend (données, None) ou (None, pourquoi)."""
    if len(texte.encode()) > 6 * LOURD:
        return None, "Ce texte est trop long : colle seulement la réponse de l'IA."
    morceaux = re.findall(r"```[a-zA-Z]*\s*\n(.*?)```", texte, re.S)
    if "{" in texte:
        morceaux.append(texte[texte.index("{"):texte.rindex("}") + 1] if "}" in texte else texte[texte.index("{"):])
    pourquoi = "Je ne trouve pas de fichier JSON dans ce texte : colle toute la réponse de l'IA, bloc de code compris."
    trouves = []
    for m in morceaux:
        try:
            d = json.loads(m)
        except (ValueError, RecursionError) as e:
            if m.lstrip().startswith("{"):
                pourquoi = f"Le JSON est mal écrit, ligne {getattr(e, 'lineno', '?')} : il manque peut-être la fin, une virgule ou un guillemet."
            continue
        if isinstance(d, dict):
            trouves.append((m, d))
    for m, d in reversed(trouves):                                 # le dernier bloc est le résultat, un exemple peut précéder
        if len(m.encode()) > LOURD:
            return None, "Ce fichier dépasse 20 Ko."
        if "format" in d or "decor" in d:
            return convertir(d), None
    return None, pourquoi


# 1.52 : ce que l'hôte peut commenter après une soirée test, et ce qui agit dessus dans le fichier
SECTIONS = (("ensemble", "Couleurs, lettres, ambiance", "decor.attente, decor.passage, decor.or, decor.fetes, decor.nuit, decor.clairiere, decor.lumiere, textes, decor.nom"),
            ("accueil", "Accueil et QR code", "decor.nom, decor.attente, decor.nuit, decor.clairiere, invites, decoupe"),
            ("arrivee", "Arrivée d'un invité", "sachet, carte, decoupe, invites, motif"),
            ("ouverture", "Générique et ouverture", "decor.nom, decor.fetes, textes.police"),
            ("mode", "Mode d'emploi", "decor.attente, decor.vif, textes"),
            ("vote", "Stop, jury et public", "decor.passage, decor.passage_forme, decor.vif, textes.or, textes.accent, motif"),
            ("rebours", "Compte à rebours", "decor.rebours, decor.nom"),
            ("remontee", "Remontée du dernier pays", "decor.nom, decor.or, textes.accent"),
            ("podium", "Vainqueur et podium", "decor.or, decor.fetes, decor.vif"),
            ("jumeaux", "Jumeaux de vote", "decoupe, invites, textes"))


def suite(d: dict, bilan: dict) -> str:
    """Le texte à coller à la suite de la conversation avec l'IA, après une soirée test."""
    remarques = "\n".join(f"- **{nom}** : {bilan[k]}\n  (ce qui agit dessus : {cles})" for k, nom, cles in SECTIONS if bilan.get(k))
    return (f"Je viens de voir ton habillage « {d['nom']} » sur la télé, pendant une soirée test. Voici ce que je veux changer, écran par écran :\n\n{remarques}\n\n"
            "Change ce que je demande, et garde le reste tel quel. Les écrans, leur ordre, leurs textes, leur mise en page et leurs temps sont fixes. "
            "Si une remarque demande autre chose que ce que le fichier règle (un dessin nouveau, une animation, un texte), ne fais pas semblant : dis-le en une phrase, "
            "et propose ce qui s'en approche le plus, par exemple un autre décor.\n\n"
            f"L'habillage que j'ai vu, dont tu pars :\n\n{_bloc(d)}\n\nRéponds d'abord en quelques lignes : ce que tu as changé pour chaque remarque, et ce qui n'est pas possible. "
            f"Puis rends le fichier JSON entier, corrigé, dans un seul bloc de code.\n\n{_regles()}")


def neuf() -> str:
    return f"perso-{secrets.token_hex(4)}"


# ---------------------------------------------------------------- le texte à donner à une IA
def _regles() -> str:
    return (DOSSIER / "regles.txt").read_text(encoding="utf-8").replace("{{POLICES}}", ", ".join(f'"{n}" (graisse {g})' for n, g in POLICES.items())) \
        .replace("{{MONDES}}", "\n".join(f'  - "{n}" : {t}{" ; accepte « vif »" if n in VIFS else ""}' for n, t in MONDES.items())) \
        .replace("{{PASSAGES}}", ", ".join(f'"{x}"' for x in PASSAGES)).replace("{{VIFS}}", ", ".join(f'"{x}"' for x in sorted(VIFS)))


def _bloc(d: dict) -> str:
    return "```json\n" + json.dumps(d, ensure_ascii=False, indent=1) + "\n```"


def prompt(demande: str, depart: dict | None = None) -> str:
    demande = " ".join(demande.split())[:400] or "[écris ici l'édition ou le style, par exemple « Eurovision 2016 à Stockholm »]"
    actuel = f"\nPars de cet habillage et change seulement ce que je demande :\n\n{_bloc(depart)}\n" if depart else ""
    return (DOSSIER / "prompt.txt").read_text(encoding="utf-8").replace("{{REGLES}}", _regles()).replace("{{DEMANDE}}", demande).replace("{{ACTUEL}}", actuel)


def correction(texte: str, erreurs: list[str], d=None) -> str:
    """De quoi faire corriger le fichier, même dans une nouvelle conversation."""
    fichier = _bloc(d) if isinstance(d, dict) else f"```\n{texte.strip()[:LOURD]}\n```"
    return ("Corrige ce fichier d'habillage pour « Douze points », une appli privée de soirée entre amis. L'appli l'a refusé pour ces raisons :\n\n"
            + "\n".join(f"- {e}" for e in erreurs) + f"\n\nLe fichier :\n\n{fichier}\n\nGarde tout le reste tel quel et rends le fichier JSON entier, corrigé, dans un seul bloc de code.\n\n{_regles()}")
