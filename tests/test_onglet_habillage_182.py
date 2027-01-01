"""1.82 : l'onglet « Habillage » côté serveur : le mode d'emploi dans le décor de la soirée et son vrai secours, ce qui manque (un seul calcul),
les décors déjà pris, les films par décor dans l'export, l'écran télé qui dépose ce qu'il filme, le tournage pendant une soirée. Tout est inventé."""
import json
import zipfile
from io import BytesIO

import pytest

from app import auth, habillages, main
from tests.conftest import PRENOMS, Soiree, connecter
from tests.test_deroule_146 import arriver, temps  # noqa: F401
from tests.test_habillage_emissions_175 import WEBM, emission, leger, onglet, son, video  # noqa: F401

LG, FILM = "lot-et-garonne", "mode_emploi_demi1--lot-et-garonne"


def habiller(s, quoi, annee=None, etat=None, test=0):
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET habillage=?, annee=COALESCE(?, annee), etat=COALESCE(?, etat), test=? WHERE id=?", (quoi or None, annee, etat, test, s.id))


def dans(client, cle, habillage):
    o = next(x for x in client.get("/api/emissions", params={"habillage": habillage}).json()["emissions"] if x["cle"] == cle)
    return o, {e["cle"]: e for e in o["elements"]}


def test_le_graphique_de_la_meme_edition():
    assert [habillages.graphique_de(x) for x in ("2024-malmo-3d", "2024-malmo-photo", "2013-malmo", LG, "perso-abc", "londres-photo", "paris-3d", "")] == \
        ["2024-malmo", "2024-malmo", "2013-malmo", LG, "perso-abc", "", "", ""]


def test_un_film_par_decor(client):
    connecter(client)
    video(client, FILM, "Rituel")
    assert client.get(f"/api/videos/{FILM}").content.startswith(WEBM) and main._films_decors() == [FILM]
    for nom in ("mode_emploi_demi1--inconnu", "mode_emploi--lot-et-garonne", "generique_demi1--lot-et-garonne", "mode_emploi_demi1--..%2Fx"):
        assert client.put(f"/api/videos/{nom}", content=WEBM * 9).status_code in (404, 405), nom
    f = dans(client, "demi1", LG)[1]["mode_emploi"]
    assert f["film"]["fichier"]["titre"] == "Rituel.webm" and [x["habillage"] for x in f["films"]] == [LG] and f["manque"] is None
    assert "décor Lot-et-Garonne" in json.dumps(client.get("/api/journal").json(), ensure_ascii=False)
    client.delete(f"/api/videos/{FILM}")
    assert main._films_decors() == []


def test_un_film_muet_n_entre_pas(client, monkeypatch):
    connecter(client)
    monkeypatch.setattr(main.montage, "decrire", lambda f: {"duree": 34.0, "son": False})
    r = client.put(f"/api/videos/{FILM}", content=WEBM * 9)
    assert r.status_code == 415 and "pas de son" in r.json()["detail"] and main._films_decors() == []
    assert client.put("/api/videos/avant_devoilement_demi1", content=WEBM * 9).status_code == 200, "une boucle peut être muette"


def test_la_soiree_joue_le_film_de_son_decor(client):
    s = Soiree(client, n=3)
    connecter(client)
    emission(s, "demi1")
    video(client, "mode_emploi_demi1")
    video(client, FILM)
    video(client, "mode_emploi_demi1--2024-malmo")
    joue = lambda: main._chanson(s.id)["nom"]  # noqa: E731
    assert joue() == "mode_emploi_demi1"
    for h, attendu in ((LG, FILM), ("2024-malmo-3d", "mode_emploi_demi1--2024-malmo"), ("2013-malmo", "mode_emploi_demi1"), ("londres-photo", "mode_emploi_demi1")):
        habiller(s, h)
        assert joue() == attendu, h
    habiller(s, LG)
    emission(s, "finale")
    assert main._chanson(s.id) is None, "ni celui d'une autre émission, ni celui d'un autre décor"
    v = client.get("/api/visite", params={"emission": "demi1", "habillage": LG}).json()["son"]["videos"]["mode_emploi"]["nom"]
    assert v == FILM and client.get("/api/visite", params={"emission": "demi1"}).json()["son"]["videos"]["mode_emploi"]["nom"] == "mode_emploi_demi1"


def test_un_film_illisible_laisse_la_place_aux_coeurs(client, temps):  # noqa: F811
    s = Soiree(client, n=3)
    connecter(client)
    arriver(s, *PRENOMS)
    emission(s, "demi1")
    habiller(s, LG)
    video(client, "mode_emploi_demi1")
    video(client, FILM)
    main._deroule_poser(s.id, "mode_emploi")
    lire = lambda: client.get(f"/api/soirees/{s.id}/deroule").json()  # noqa: E731
    d = lire()
    assert d["chanson"]["nom"] == FILM and d["chanson"]["decor"]
    dire = lambda **k: client.post(f"/api/soirees/{s.id}/deroule/chanson", json={"version": d["version"], **k}).status_code  # noqa: E731
    assert dire(etat="panne", nom=FILM) == 200
    e = lire()
    assert (e["phase"], e["version"], e["chanson"]["nom"], e["chanson"]["decor"]) == ("mode_emploi", d["version"], "mode_emploi_demi1", False)
    assert "a pris la suite" in json.dumps(client.get("/api/journal").json(), ensure_ascii=False)
    dire(etat="panne", nom=FILM)
    assert lire()["chanson"]["nom"] == "mode_emploi_demi1", "dit deux fois : rien de plus"
    dire(etat="panne", nom="mode_emploi_demi1")
    assert lire()["chanson"] is None, "les cœurs aussi en panne : le mode d'emploi dessiné"
    # la soirée suivante repart avec le film
    main._deroule_poser(s.id, "mode_emploi")
    assert lire()["chanson"]["nom"] == FILM


def test_ce_qui_manque(client):
    connecter(client)
    causes = lambda cle, h: {k: e["manque"]["cause"] for k, e in dans(client, cle, h)[1].items() if e["manque"]}  # noqa: E731
    tous = ["attente", "ouverture", "mode_emploi", "generique", "hymne", "avant", "devoilement"]
    assert causes("demi1", "") == dict.fromkeys(tous, "fichier") and causes("repli", LG) == {}
    for n in ("attente", "ouverture", "hymne", "devoilement"):
        son(client, f"{n}_demi1", n.encode())
    for n in ("mode_emploi", "generique", "avant_devoilement"):
        video(client, f"{n}_demi1")
    # jamais calé pour cette musique : à faire ; en cœurs, rien d'autre
    assert causes("demi1", "") == dict.fromkeys(("ouverture", "hymne", "devoilement"), "calage")
    client.put("/api/reglages", json={"hymne_reperes_demi1": {"titre": 5000}, "devoilement_reperes_demi1": {"public": 24000},
                                      "ouverture_reperes_demi1": dict(main.REPERES_OUVERTURE)})
    assert causes("demi1", "") == {}
    o, e = dans(client, "demi1", LG)
    assert causes("demi1", LG) == {"mode_emploi": "film", "avant": "coeurs"} and (o["manques"], o["films"]) == (2, 1)
    assert e["mode_emploi"]["manque"]["geste"] == "Déposer" and dans(client, "demi1", "londres-photo")[1]["mode_emploi"]["manque"]["geste"] == ""
    video(client, FILM)
    client.put("/api/reglages", json={"decors_videos": {"avant_devoilement_demi1": "tous"}})
    assert causes("demi1", LG) == {} and causes("demi1", "2024-malmo") == {"mode_emploi": "film"}
    client.put("/api/reglages", json={"decors_videos": {"avant_devoilement_demi1": "2024-malmo"}})
    assert causes("demi1", LG) == {"avant": "coeurs"} and "avant" not in causes("demi1", "2024-malmo-photo")
    # une autre vidéo : son décor n'est plus connu
    video(client, "avant_devoilement_demi1")
    assert onglet(client, "demi1")[1]["avant"]["decor"] == "" and client.get("/api/emissions", params={"habillage": "rien"}).status_code == 404
    son(client, "hymne_demi1", b"autre")
    assert causes("demi1", "") == {"hymne": "calage"} and dans(client, "demi1", "")[1]["hymne"]["manque"]["dit"] == "Calage à refaire"


def test_la_telecommande_compte_pareil(client):
    s = Soiree(client, n=2, ouvrir=False)
    connecter(client)
    for cle in ("demi1", "finale", "unique"):
        emission(s, cle)
        for h in ("", LG):
            habiller(s, h)
            o = next(x for x in client.get("/api/emissions").json()["emissions"] if x["cle"] == ("repli" if cle == "unique" else cle))
            d = client.get(f"/api/soirees/{s.id}/deroule").json()["habillage_emission"]
            assert (d["manques"], d["films"]) == (o["manques"], o["films"]) == (sum(bool(e["manque"]) for e in o["elements"]), o["films"]), (cle, h)
            if cle != "unique":
                assert o["decor"]["id"] == h and o["decor"]["soiree"]["id"] == s.id


def test_les_decors_deja_pris(client):
    a, b, c, d = (Soiree(client, n=2, ouvrir=False) for _ in range(4))
    connecter(client)
    habiller(a, LG, annee=2025, etat="archivee")
    habiller(b, LG, annee=2027)
    habiller(c, "2024-malmo", test=1)
    habiller(d, "", annee=2026)
    h = {x["id"]: x for x in client.get("/api/habillages").json()["habillages"]}
    assert [x["annee"] for x in h[LG]["soirees"]] == [2027, 2025] and h[LG]["prise"]
    assert h["2024-malmo"]["soirees"] == h["2024-malmo-3d"]["soirees"] == h[""]["soirees"] == []


def test_les_films_des_decors_dans_l_export(client):
    connecter(client)
    video(client, FILM, "Rituel")
    zip_ = client.get("/api/configuration/export").content
    assert f"videos/{FILM}.webm" in zipfile.ZipFile(BytesIO(zip_)).namelist()
    client.delete(f"/api/videos/{FILM}")
    r = client.post("/api/configuration/import", content=zip_)
    assert r.status_code == 200, r.text
    assert client.post(f"/api/configuration/import/{r.json()['jeton']}").json()["erreurs"] == []
    assert main._films_decors() == [FILM]


def test_l_ecran_de_la_tele_depose_ses_films_et_rien_d_autre(client):
    s = Soiree(client, n=2)
    connecter(client)
    video(client, FILM)
    client.cookies.clear()
    client.cookies.set(auth.COOKIE_ECRAN, main.ETAT["sessions"].creer_ecran())
    assert client.get(f"/api/videos/{FILM}").status_code == 200
    for quoi in ("ouverture", "devoilement"):
        assert client.put(f"/api/soirees/{s.id}/{quoi}/film", content=b"x").status_code != 401, quoi
    for chemin in (f"/api/videos/{FILM}", "/api/videos/generique", "/api/sons/attente", "/api/reglages", f"/api/soirees/{s.id}/habillage"):
        assert client.put(chemin, content=b"{}").status_code == 401, chemin


def test_le_film_d_une_autre_soiree_attend(client, monkeypatch):
    a, b = Soiree(client, n=2), Soiree(client, n=2, ouvrir=False)
    connecter(client)
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET film_demande='x' WHERE id=?", (b.id,))
    assert main._film_a_tourner()["soiree_id"] == b.id
    client.post("/api/tele", json={"action": "afficher", "ecran": "accueil", "soiree_id": a.id})
    main._deroule_poser(a.id, "mode_emploi")
    assert main._film_a_tourner()["soiree_id"] == b.id, "aucune télé allumée : rien à ménager"
    monkeypatch.setattr(main, "_ecran_present", lambda i: i == a.id)
    assert main._film_a_tourner()["soiree_id"] is None
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET etat='devoilee' WHERE id=?", (a.id,))
    main._deroule_poser(a.id, "jumeaux")
    assert main._film_a_tourner()["soiree_id"] == b.id, "une soirée laissée sur les jumeaux ne retient plus les autres"
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET etat='ouverte' WHERE id=?", (a.id,))
    main._deroule_poser(a.id, "mode_emploi")
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET film_demande='y' WHERE id=?", (a.id,))
    assert main._film_a_tourner()["soiree_id"] == a.id, "le sien se refait pendant le mode d'emploi"


def test_le_film_suit_son_habillage_dans_l_import(client):
    """Un habillage à lui reçoit un autre identifiant à l'import : son film et sa vidéo d'avant le dévoilement le suivent."""
    connecter(client)
    with main.lecture(main.cfg().data) as cx:
        d = habillages.liste(cx, True)[1]["donnees"]
    avant = client.post("/api/habillages", json={"texte": json.dumps({**d, "nom": "Chez nous"})}).json()["id"]
    video(client, f"mode_emploi_demi1--{avant}", "Rituel")
    main._poser_json("decors_videos", {"avant_devoilement": avant})
    zip_ = client.get("/api/configuration/export").content
    client.delete(f"/api/videos/mode_emploi_demi1--{avant}")
    with main.base(main.cfg().data) as cx:
        cx.execute("DELETE FROM habillage")
        cx.execute("DELETE FROM reglage WHERE cle='decors_videos'")
    jeton = client.post("/api/configuration/import", content=zip_).json()["jeton"]
    assert client.post(f"/api/configuration/import/{jeton}").json()["erreurs"] == []
    with main.lecture(main.cfg().data) as cx:
        (neuf,) = habillages.colles(cx)
    assert neuf != avant and main._films_decors() == [f"mode_emploi_demi1--{neuf}"]
    assert main._lu_json("decors_videos") == {"avant_devoilement": neuf}
