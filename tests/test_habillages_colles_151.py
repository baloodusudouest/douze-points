"""1.51 : coller un habillage rendu par une IA. Le serveur relit tout ; un fichier douteux est refusé avec une phrase utile."""
import copy
import io
import json
import re
import zipfile
from pathlib import Path

import pytest

from app import habillages as H
from app.main import app  # noqa: F401
from tests.conftest import Soiree, connecter

MODELE = json.loads((Path(__file__).parent / "donnees" / "prismatique.json").read_text(encoding="utf-8"))


def neuf(**c):
    d = copy.deepcopy(MODELE)
    d["nom"] = "Essai inventé"
    d.update(c)
    return d


def pose(chemin, valeur):
    def f(d):
        o = d
        *avant, fin = chemin
        for k in avant:
            o = o[k]
        o[fin] = valeur
    return f


MAUVAIS = {
    "clé en trop": (pose(["script"], "alert(1)"), "en trop"),
    "clé absente": (lambda d: d.pop("carte"), "Il manque « carte »"),
    "mauvais format": (pose(["format"], "autre"), "format"),
    "couleur en mots": (pose(["textes", "texte"], "white"), "#rrggbb"),
    "couleur CSS": (pose(["textes", "or"], "url(https://exemple.invalid/x)"), "#rrggbb"),
    "couleur majuscule": (pose(["decor", "nuit"], "#0A0A0A"), "minuscules"),
    "trop de couleurs": (pose(["decor", "attente"], ["#ff0000"] * 4), "3 éléments"),
    "nombre hors bornes": (pose(["mouvement", "vitesse"], 40), "0.5 à 2"),
    "nombre infini": (pose(["decor", "lumiere"], float("inf")), "0.1 à 0.6"),
    "vrai pour un nombre": (pose(["carte", "arrondi"], True), "0 à 12"),
    "décor inconnu": (pose(["decor", "nom"], "licorne"), "decor.nom"),
    "police inconnue": (pose(["textes", "police", "famille"], "Comic Sans MS"), "famille"),
    "arc dans un tracé": (pose(["motif", "trace"], "M50 2A48 48 0 1 1 49 2Z"), "M, L, C et Z"),
    "tracé hors du carré": (pose(["motif", "trace"], "M50 -60L160 50L50 160L-60 50Z"), "0 à 100"),
    "deux contours": (pose(["motif", "trace"], "M0 0L100 0L100 100ZM10 10L20 10L20 20Z"), "un seul contour"),
    "motif trop fin": (pose(["motif", "trace"], "M48 2L52 2L52 98L48 98Z"), "illisibles"),
    "découpe qui coupe le visage": (pose(["decoupe", "trace"], "M50 4L97 95L3 95Z"), "visage"),
    "texte illisible": (pose(["textes", "texte"], "#333333"), "contraste"),
    "fond clair": (pose(["decor", "nuit"], "#f0f0f0"), "trop clair"),
    "couleurs jumelles": (pose(["decor", "attente"], ["#ff0000", "#fe0101", "#00ff00"]), "se ressemblent"),
    "vif interdit": (lambda d: d["decor"].update(nom="facettes", vif={"nuit": "#00d0ff", "clairiere": "#40e0ff", "texte": "#000010", "texte_doux": "#000020"}), "decor.vif"),
    "lien ailleurs": (pose(["sources"], ["https://exemple.invalid/film"]), "youtube"),
    "lien piégé": (pose(["sources"], ["javascript:alert(1)//youtube.com"]), "youtube"),
    "balise dans le nom": (pose(["nom"], "<img src=x>"), "sans « < »"),
    "carte en liste": (pose(["carte"], []), "un objet"),
}


@pytest.mark.parametrize("cas", MAUVAIS)
def test_refuse(client, cas):
    connecter(client)
    d = neuf()
    MAUVAIS[cas][0](d)
    texte = "Voici :\n```json\n" + json.dumps(d) + "\n```"
    r = client.post("/api/habillages/controle", json={"texte": texte}).json()
    assert not r["ok"] and MAUVAIS[cas][1].lower() in " ".join(r["erreurs"]).lower(), r["erreurs"]
    assert r["erreurs"][0] in r["correction"] and "Les règles du fichier" in r["correction"]
    assert client.post("/api/habillages", json={"texte": texte}).status_code == 422
    assert not [h for h in client.get("/api/habillages").json()["habillages"] if h["groupe"] == "perso"]


@pytest.mark.parametrize("texte,mot", [("", "ne trouve pas"), ("Je n'ai rien trouvé.", "ne trouve pas"), ('```json\n{"format": "douze', "mal écrit"), ("[" * 9000, "ne trouve pas"),
                                       ("{" * 9000, "mal écrit"), ("x" * 200000, "trop long"), ('{"format":"a","b":"' + "z" * 30000 + '"}', "20 Ko")])
def test_textes_illisibles(client, texte, mot):
    connecter(client)
    r = client.post("/api/habillages/controle", json={"texte": texte})
    assert r.status_code == 200 and mot in r.json()["erreurs"][0]


def test_les_fournis_passent_le_controle():
    assert H.controler(MODELE) == []
    for k, d in H.FOURNIS.items():
        assert H.controler(d) == [], k


def test_le_prompt(client):
    connecter(client)
    p = client.post("/api/habillages/prompt", json={"demande": "Eurovision 2016 à Stockholm"}).json()["prompt"]
    assert "Eurovision 2016 à Stockholm" in p and "YouTube" in p and "{{" not in p
    assert all(f'"{m}"' in p for m in (*H.MONDES, *H.POLICES, *H.PASSAGES))
    # le modèle montré dans le prompt est lui-même accepté : une IA qui le suit rend un fichier bon
    d, pourquoi = H.extraire(p)
    assert pourquoi is None and H.controler(d) == []
    assert "2016 Stockholm" in client.post("/api/habillages/prompt", json={"depart": "2016-stockholm"}).json()["prompt"]


def test_garder_choisir_supprimer(client):
    s = Soiree(client, n=5)
    ancien = {**neuf(), "format": "douze-points-empreinte", "version": 1}                     # une empreinte d'avant : convertie
    ancien.pop("sources")
    ancien["decor"] = {k: v for k, v in ancien["decor"].items() if k not in ("nom", "vif", "passage_forme")}
    r = client.post("/api/habillages", json={"texte": "Mon analyse {supposée}.\n```json\n" + json.dumps(ancien, ensure_ascii=False) + "\n```\nVoilà."})
    assert r.status_code == 200, r.text
    ident = r.json()["id"]
    assert client.post("/api/habillages", json={"texte": json.dumps(neuf())}).json()["nom"] == "Essai inventé 2"
    url = f"/api/soirees/{s.id}/habillage"
    assert client.put(url, json={"habillage": ident}).status_code == 200
    liste = {h["id"]: h for h in client.get("/api/habillages?donnees=1").json()["habillages"]}
    assert liste[ident]["prise"] and liste[ident]["donnees"]["decor"]["nom"] == "motif" and list(liste)[:3] == ["", "lot-et-garonne", "2027-burgas-photo"] and list(liste)[-1].startswith("perso-")
    essai = client.post(f"/api/soirees/{s.id}/test").json()["id"]
    assert client.delete(f"/api/habillages/{ident}").status_code == 200                       # la soirée et son test gardent leur copie
    for x in (s.id, essai):
        assert client.get(f"/api/soirees/{x}").json()["habillage"]["donnees"]["nom"] == "Essai inventé"
    assert client.delete("/api/habillages/2026-vienne").status_code == 404
    assert client.put(url, json={"habillage": ident}).status_code == 422
    lignes = json.dumps(client.get("/api/journal").json(), ensure_ascii=False)
    assert "« Essai inventé » ajouté" in lignes and "« Essai inventé » supprimé" in lignes


def test_revenir_aux_coeurs_pendant_le_devoilement(client):
    s = Soiree(client, n=12)
    ident = client.post("/api/habillages", json={"texte": json.dumps(MODELE)}).json()["id"]
    client.put(f"/api/soirees/{s.id}/habillage", json={"habillage": ident})
    s.tout_le_monde()
    assert client.post(f"/api/soirees/{s.id}/devoiler", json={}).status_code == 200
    avant = client.get(f"/api/soirees/{s.id}/devoilement").json()
    assert avant["habillage"]["donnees"]["natif"]["decor"]["nom"] == "colonnes"
    assert client.post(f"/api/soirees/{s.id}/habillage/coeurs").status_code == 200
    apres = client.get(f"/api/soirees/{s.id}/devoilement").json()
    assert apres["habillage"] is None and apres["marche"] == avant["marche"]
    assert client.put(f"/api/soirees/{s.id}/habillage", json={"habillage": "2026-vienne"}).status_code == 409


def test_exporter_puis_importer(client):
    connecter(client)
    ident = client.post("/api/habillages", json={"texte": json.dumps(neuf())}).json()["id"]
    z = client.get("/api/configuration/export").content
    entete = json.loads(next(zipfile.ZipFile(io.BytesIO(z)).read(n) for n in zipfile.ZipFile(io.BytesIO(z)).namelist() if n.endswith(".json")))
    assert [d["nom"] for d in entete["habillages"]] == ["Essai inventé"]
    vu = client.post("/api/configuration/import", content=z).json()
    assert vu["habillages"] == []                                                             # déjà ici : rien à ajouter
    client.delete(f"/api/habillages/{ident}")
    vu = client.post("/api/configuration/import", content=z).json()
    assert vu["habillages"] == ["Essai inventé"]
    assert client.post(f"/api/configuration/import/{vu['jeton']}").json()["habillages"] == 1
    assert [h["nom"] for h in client.get("/api/habillages").json()["habillages"] if h["groupe"] == "perso"] == ["Essai inventé"]
    assert re.fullmatch(r"perso-[0-9a-f]{8}", ident)


def test_rien_ne_sort():
    code = open(H.__file__, encoding="utf-8").read()
    assert not re.search(r"import (httpx|requests|urllib|socket)", code)


# ---------------------------------------------------------------- 1.52 : essayer dans une soirée test, garder ou faire corriger
def test_essayer_corriger_garder(client):
    s = Soiree(client, n=5)
    r = client.post("/api/habillages/essayer", json={"texte": json.dumps(neuf())}).json()
    essai = client.get(f"/api/soirees/{r['soiree']}").json()
    assert essai["test"] and essai["habillage"]["id"] == r["id"] and len(essai["chansons"]) == 5 and essai["id"] != s.id
    assert client.get(f"/api/soirees/{s.id}").json()["habillage"] is None                                   # la vraie soirée ne change pas
    etat = client.get(f"/api/habillages/{r['id']}/essai").json()
    assert etat["essai"] and etat["bilan"] == {} and {"arrivee", "vote", "podium"} <= {x["cle"] for x in etat["sections"]}
    assert client.post(f"/api/habillages/{r['id']}/bilan", json={"bilan": {"vote": "  "}}).status_code == 422
    p = client.post(f"/api/habillages/{r['id']}/bilan", json={"bilan": {"arrivee": "Un sachet plus doré", "vote": "Moins de violet", "inconnu": "x"}}).json()["prompt"]
    assert "Un sachet plus doré" in p and "Moins de violet" in p and "Podium" not in p.split("L'habillage que j'ai vu")[0] and "sachet, carte" in p and "{{" not in p
    assert client.get(f"/api/habillages/{r['id']}/essai").json()["bilan"] == {"arrivee": "Un sachet plus doré", "vote": "Moins de violet"}
    # la nouvelle version prend la place de l'ancienne, sous le même nom ; la première soirée test garde ce qu'elle a montré
    d = neuf()
    d["decor"]["attente"][0] = "#00c853"
    r2 = client.post("/api/habillages/essayer", json={"texte": json.dumps(d), "remplace": r["id"]}).json()
    perso = [h for h in client.get("/api/habillages").json()["habillages"] if h["groupe"] == "perso"]
    assert [(h["id"], h["nom"], h["essai"]) for h in perso] == [(r2["id"], "Essai inventé", True)]
    assert client.get(f"/api/soirees/{r['soiree']}").json()["habillage"]["donnees"]["decor"]["attente"][0] == MODELE["decor"]["attente"][0]
    assert client.post(f"/api/habillages/{r2['id']}/valider").status_code == 200
    assert not client.get(f"/api/habillages/{r2['id']}/essai").json()["essai"]
    # gardé : « remplace » ne l'efface plus
    client.post("/api/habillages/essayer", json={"texte": json.dumps(neuf()), "remplace": r2["id"]})
    assert r2["id"] in [h["id"] for h in client.get("/api/habillages").json()["habillages"]]
    assert client.post("/api/habillages/essayer", json={"texte": "rien"}).status_code == 422
    assert client.get("/api/habillages/perso-absent/essai").status_code == 404


def test_essayer_sans_vraie_soiree(client):
    connecter(client)
    r = client.post("/api/habillages/essayer", json={"texte": json.dumps(neuf())}).json()
    essai = client.get(f"/api/soirees/{r['soiree']}").json()
    assert essai["test"] and len(essai["chansons"]) == 20 and essai["habillage"]["donnees"]["nom"] == "Essai inventé"


def test_soiree_test_avec_un_autre_habillage(client):
    s = Soiree(client, n=5)
    client.put(f"/api/soirees/{s.id}/habillage", json={"habillage": "2026-vienne"})
    habit = lambda corps: (client.get(f"/api/soirees/{client.post(f'/api/soirees/{s.id}/test', json=corps).json()['id']}").json()["habillage"] or {}).get("id")       # noqa: E731
    assert habit({}) == "2026-vienne" and habit({"habillage": "2016-stockholm"}) == "2016-stockholm" and habit({"habillage": ""}) is None


def test_la_suite_garde_un_fichier_lisible():
    p = H.suite(neuf(), {"podium": "Plus d'or"})
    assert H.extraire(p.split("Réponds d'abord")[0])[0] == neuf()
    assert set(H.MONDES) - {"motif"} == set(H.NATIFS)                                                        # chaque décor décrit à l'IA existe


def test_l_ia_signe(client):
    """1.53 : le texte demande à l'IA d'écrire son nom ; l'appli le montre. Un fichier d'avant, sans nom, reste bon."""
    connecter(client)
    p = client.post("/api/habillages/prompt", json={"demande": "Eurovision 2016"}).json()["prompt"]
    assert "« ia » : qui tu es" in p and '"ia": "À REMPLACER"' in p
    for d, attendu in ((neuf(), ""), (neuf(ia="Modèle Inventé 3"), "Modèle Inventé 3"), (neuf(ia="À REMPLACER"), "")):
        r = client.post("/api/habillages/controle", json={"texte": json.dumps(d)}).json()
        assert r["ok"] and r["ia"] == attendu
    assert not client.post("/api/habillages/controle", json={"texte": json.dumps(neuf(ia="<b>"))}).json()["ok"]
    ident = client.post("/api/habillages", json={"texte": json.dumps(neuf(ia="Modèle Inventé 3"))}).json()["id"]
    assert {h["id"]: h["ia"] for h in client.get("/api/habillages").json()["habillages"]}[ident] == "Modèle Inventé 3"
