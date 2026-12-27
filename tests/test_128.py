"""1.28 : l'hymne d'ouverture côté serveur : colonne Statut de la liste collée (Big 5, Hôte), Big 5 devinés pour une
ancienne liste de l'Eurovision, réglages (style, décalage, tag), photos « carte postale » tirées dans Immich (faux
Immich), vignettes servies seulement pour les photos tirées, empreinte du film. Aucun réseau."""
from __future__ import annotations

import dataclasses
import json

import httpx

from app import carnet, immich, main
from tests.conftest import connecter
from tests.test_ouverture_121 import PERSONNES, avec_carnet, soiree_avec  # noqa: F401  (fixture réutilisée)


def test_128_statut_de_la_liste_collee():
    l = main.lire_collage("1;Italie;A;T;;;;Big 5\n2;Autriche;B;T;;;;Hôte\n3;Suède;C;T;;;;\n4;France;D;T;;;;big five")
    assert [c["statut"] for c in l] == ["big5", "hote", "", "big5"]
    assert main.lire_collage("Suède;A;T")[0]["statut"] == ""
    assert main.lire_statut("Pays organisateur") == "hote" and main.lire_statut("") == ""


def test_128_statut_garde_et_big5_devines(avec_carnet):
    c = avec_carnet
    sid = soiree_avec(c, pays=("Suède", "Italie", "France"))
    pays = c.get(f"/api/soirees/{sid}/ouverture").json()["pays"]
    assert {p["code"]: p["statut"] for p in pays} == {"SE": "", "IT": "big5", "FR": "big5"}      # devinés (Eurovision)
    assert main.statuts_devines([{"code": "FR", "statut": ""}], "Intervision") == [{"code": "FR", "statut": ""}]
    assert main.statuts_devines([{"code": "FR", "statut": ""}], "Junior Eurovision")[0]["statut"] == ""


def test_1532_pays_hote_connu_par_l_annee():
    p = lambda *codes: [{"code": c, "statut": ""} for c in codes]                                        # noqa: E731
    def lu(pays, annee, concours="Eurovision"):
        r = main.statuts_devines(pays, concours, annee)
        h = main.pays_hote(r, concours, annee)
        return {x["code"]: x["statut"] for x in r}, h and h["code"]
    assert lu(p("SE", "AT", "FR"), 2026) == ({"SE": "", "AT": "hote", "FR": "big5"}, None)
    assert lu(p("SE", "GB", "FR"), 2023) == ({"SE": "", "GB": "hote", "FR": "big5"}, None)                # un des cinq grands qui reçoit
    assert lu(p("SE", "EE"), 2026) == ({"SE": "", "EE": ""}, "AT")                                        # demi-finale : l'hôte n'y chante pas
    assert lu([{"code": "SE", "statut": "hote"}, {"code": "AT", "statut": ""}], 2026) == ({"SE": "hote", "AT": ""}, None)     # la liste a raison
    assert lu([{"code": "FR", "statut": "big5"}, {"code": "AT", "statut": ""}], 2026) == ({"FR": "big5", "AT": "hote"}, None)
    assert lu(p("SE", "AT"), 2020) == ({"SE": "", "AT": ""}, None)
    assert lu(p("SE", "AT"), 2026, "Eurovision Junior") == ({"SE": "", "AT": ""}, None) and lu(p("AT"), 2026, "Intervision") == ({"AT": ""}, None)


def test_128_reglages_et_donnees(avec_carnet):
    c = avec_carnet
    sid = soiree_avec(c)
    r = c.get("/api/reglages").json()["reglages"]
    assert r["ouverture_style"] == "terre" and r["hymne_decalage_ms"] == 0 and r["hymne_tag"] == "12points"
    emp = c.get(f"/api/soirees/{sid}/ouverture").json()["empreinte"]
    assert c.put("/api/reglages", json={"ouverture_style": "autre"}).status_code == 400
    assert c.put("/api/reglages", json={"hymne_decalage_ms": 9000}).status_code == 400
    assert c.put("/api/reglages", json={"ouverture_style": "hymne", "hymne_decalage_ms": -120, "hymne_tag": "  12  points "}).status_code == 200
    d = c.get(f"/api/soirees/{sid}/ouverture").json()
    assert d["ouverture_style"] == "hymne" and d["hymne"] == {"present": False, "version": 0, "decalage_ms": -120, "police": 0, "reperes": None}
    assert c.get("/api/reglages").json()["reglages"]["hymne_tag"] == "12 points"
    assert d["empreinte"] != emp and d["logo"] == "" and d["apero"] == ""
    c.put("/api/reglages", json={"ouverture_style": "terre", "hymne_decalage_ms": 0, "hymne_tag": "12points"})


def test_128_cartes_postales_et_vignettes(avec_carnet, monkeypatch):
    c = avec_carnet
    personnes = [dict(p, immich_id=f"personne-{p['carnet_id']}") if p["carnet_id"] in ("C-1", "C-3") else p for p in PERSONNES]
    monkeypatch.setattr(carnet, "appeler", lambda url, jeton: json.loads(json.dumps(personnes)))
    carnet.oublier()
    appels = []

    def faux(req: httpx.Request) -> httpx.Response:
        appels.append((req.method, req.url.path))
        if req.url.path == "/api/tags":
            return httpx.Response(200, json=[{"id": "t-1", "name": "12points", "value": "12points"}])
        if req.url.path == "/api/search/random":
            corps = json.loads(req.content)
            assert corps["tagIds"] == ["t-1"] and corps["size"] in (immich.TIRAGE, 40) and corps["withPeople"] is True
            p = corps.get("personIds", ["tous"])[0]
            return httpx.Response(200, json=[{"id": f"{p}-photo-{i}"} for i in range(3)])
        if req.url.path.startswith("/api/assets/") and req.url.path.endswith("/thumbnail"):
            return httpx.Response(200, content=b"\xff\xd8jpeg", headers={"content-type": "image/jpeg"})
        return httpx.Response(404)

    monkeypatch.setattr(immich, "CLIENT", httpx.Client(transport=httpx.MockTransport(faux)))
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], immich_url="http://immich.exemple", immich_cle="cle-de-test")
    sid = soiree_avec(c)
    r = c.get(f"/api/soirees/{sid}/ouverture/cartes").json()
    assert len(r["cartes"]) == 2 and all(len(v) == 3 for v in r["cartes"].values()) and r["message"] == ""
    url = next(iter(r["cartes"].values()))[0]
    v = c.get(url)
    assert v.status_code == 200 and v.headers["content-type"] == "image/jpeg"
    assert c.get("/api/ouverture/vignettes/une-photo-pas-tiree").status_code == 404     # seulement les photos tirées
    # 1.53.1 : « Voir animé » : les photos du tag, sans personne, partagées entre les dix invités inventés
    v = c.get("/api/visite/cartes").json()
    assert v["message"] == "" and len(v["cartes"]) == 10 and all(len(set(x)) == 3 and "tous-photo-" in x[0] for x in v["cartes"].values())
    assert c.get(v["cartes"]["7"][0]).status_code == 200
    # pas de tag réglé : aucune photo, sans appeler Immich
    c.put("/api/reglages", json={"hymne_tag": ""})
    n = len(appels)
    assert c.get(f"/api/soirees/{sid}/ouverture/cartes").json() == {"cartes": {}, "message": "Aucun tag réglé (Réglages › Ouverture)."}
    assert len(appels) == n
    c.put("/api/reglages", json={"hymne_tag": "inconnu"})
    assert "n'existe pas" in c.get(f"/api/soirees/{sid}/ouverture/cartes").json()["message"]
    assert c.get("/api/visite/cartes").json() == {"cartes": {}, "message": "Le tag « inconnu » n'existe pas dans Immich."}
    c.put("/api/reglages", json={"hymne_tag": "12points"})
    connecter(c)


def test_128_police_de_l_hymne(avec_carnet):
    c = avec_carnet
    sid = soiree_avec(c)
    emp = c.get(f"/api/soirees/{sid}/ouverture").json()["empreinte"]
    assert c.get("/api/polices").json() == {"hymne": {"fichier": False, "format": "", "taille": 0}}
    assert c.get("/api/polices/hymne").status_code == 404
    assert c.put("/api/polices/hymne", content=b"pas une police").status_code == 415
    assert c.put("/api/polices/hymne", content=b"wOF2" + b"\x00" * 100).json() == {"fichier": True, "format": "woff2", "taille": 104}
    assert c.put("/api/polices/hymne", content=b"OTTO" + b"\x00" * 60).json()["format"] == "otf"      # remplace
    r = c.get("/api/polices/hymne")
    assert r.status_code == 200 and r.headers["content-type"] == "font/otf"
    d = c.get(f"/api/soirees/{sid}/ouverture").json()
    assert d["hymne"]["police"] > 0 and d["empreinte"] != emp                                     # le film est à refaire
    assert c.delete("/api/polices/hymne").json() == {"fichier": False}
    assert c.get("/api/polices").json()["hymne"]["fichier"] is False


def test_129_film_dans_l_album_a_la_cloture(avec_carnet, monkeypatch):
    c = avec_carnet
    appels = []

    def faux(req: httpx.Request) -> httpx.Response:
        appels.append((req.method, req.url.path))
        if req.url.path == "/api/assets" and req.method == "POST":
            assert b"video/webm" in req.content
            return httpx.Response(201, json={"id": "film-1", "status": "created"})
        if req.url.path == "/api/albums" and req.method == "POST":
            return httpx.Response(201, json={"id": "album-1"})
        if req.url.path == "/api/tags" and req.method == "PUT":
            return httpx.Response(200, json=[{"id": "t", "value": json.loads(req.content)["tags"][0]}])
        return httpx.Response(200, json=[] if "assets" in req.url.path else {})

    monkeypatch.setattr(immich, "CLIENT", httpx.Client(transport=httpx.MockTransport(faux)))
    main.ETAT["cfg"] = dataclasses.replace(main.ETAT["cfg"], immich_url="http://immich.exemple", immich_cle="cle-de-test")
    sid = soiree_avec(c)
    assert "Pas de film" in main._film_vers_album(sid)                 # aucun film tourné
    film, meta = main._fichiers_film(sid)
    film.parent.mkdir(parents=True, exist_ok=True)
    film.write_bytes(b"\x1a\x45\xdf\xa3" + b"\x00" * 500)
    meta.write_text(json.dumps({"empreinte": main._donnees_ouverture(sid)["empreinte"], "duree": 60, "reperes": {}}))
    monkeypatch.setattr(main, "_envoyer_photos_sans_erreur", lambda: None)   # l'envoi se fait ci-dessous, à la main
    assert "envoyé" in main._film_vers_album(sid)
    assert "déjà" in main._film_vers_album(sid)                        # une fois par soirée
    r = main.envoyer_photos()
    assert r["erreur"] == "" and r["en_attente"] == 0
    assert ("POST", "/api/assets") in appels and ("PUT", "/api/assets/film-1") in appels
    assert film.is_file()                                               # le film reste sur le NAS
    with main.lecture(main.cfg().data) as cx:
        assert cx.execute("SELECT envoye_le FROM film_immich WHERE soiree_id=?", (sid,)).fetchone()[0]
