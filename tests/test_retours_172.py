"""1.72 : les retours de la soirée du 30/12/2026 (serveur) : petit plus, chansons à télécharger, liens d'écoute, dévoilement lancé à la main."""
import pytest

from app import deroule, liens, main
from app.points import classement_par_notes, inserer
from tests.conftest import PRENOMS


def noter(s, prenom, passage, valeur, **plus):
    tel = s.tel.get(prenom) or s.entrer(prenom)
    return s.c.put(s.url("note"), headers=tel, json={"chanson_id": s.chansons[passage - 1], "valeur": valeur, "commentaire": "", **plus})


def test_le_petit_plus_departage_les_egalites():
    notes, passage = {1: 40, 2: 40, 3: 40, 4: 60}, {1: 1, 2: 2, 3: 3, 4: 4}
    assert classement_par_notes(notes, passage) == [4, 1, 2, 3]
    assert classement_par_notes(notes, passage, {3}) == [4, 3, 1, 2]                 # devant à égalité, jamais devant une meilleure note
    assert inserer([4, 1, 2], 3, notes, {3}) == [4, 3, 1, 2] and inserer([4, 1, 2], 3, notes) == [4, 1, 2, 3]
    assert inserer([4, 1, 2], 3, notes, {1, 3}) == [4, 1, 3, 2]


def test_petit_plus_sur_le_telephone(soiree):
    s, p = soiree, PRENOMS[0]
    a, b, c = s.chansons[:3]
    for i in (1, 2, 3):
        assert noter(s, p, i, 12).status_code == 200
    assert s.etat(p)["moi"]["classement"] == [a, b, c]
    moi = noter(s, p, 3, 12, plus=["voix", "artiste"]).json()["moi"]
    assert moi["notes"][str(c)]["plus"] == ["artiste", "voix"] and moi["classement"] == [c, a, b]
    assert noter(s, p, 2, 12, plus=[]).json()["moi"]["classement"] == [b, c, a]      # un plus sans raison compte aussi
    assert noter(s, p, 3, 12).json()["moi"]["notes"][str(c)]["plus"] == ["artiste", "voix"]      # pas envoyé (grille papier) : gardé
    assert noter(s, p, 3, 12, plus=None).json()["moi"]["notes"][str(c)]["plus"] is None
    assert noter(s, p, 3, 12, plus=["hacker"]).status_code == 422 and noter(s, p, 3, 12, plus="voix").status_code == 422
    # rangé à la main : un petit plus posé après coup ne déplace rien
    s.c.put(s.url("classement"), headers=s.tel[p], json={"ordre": [a, b, c]})
    assert s.c.put("/api/reglages", json={"ecran_note": "onglets"}).status_code == 200
    assert noter(s, p, 3, 12, plus=["voix"]).json()["moi"]["classement"] == [a, b, c]
    # 1.83 : avec le nouvel écran, la chanson renotée change de place, elle seule ; un mot corrigé ne déplace rien
    assert s.c.put("/api/reglages", json={"ecran_note": "fusion"}).status_code == 200
    assert noter(s, p, 3, 12, plus=["voix"], commentaire="Un mot").json()["moi"]["classement"] == [a, b, c]
    assert noter(s, p, 3, 20, plus=["voix"]).json()["moi"]["classement"] == [c, a, b]
    assert "plus" not in str(s.etat(PRENOMS[1]).get("invites"))                      # rien des autres avant la fin


def test_envies_a_part_des_votes(soiree):
    s, p = soiree, PRENOMS[0]
    s.tout_le_monde()
    vouloir = lambda c, v, code=200: (lambda r: (r.status_code == code, r.json()))(                                             # noqa: E731
        s.c.put(s.url("envie"), headers=s.tel[p], json={"chanson_id": c, "voulue": v}))
    assert vouloir(s.chansons[4], True)[0] and vouloir(s.chansons[1], True) == (True, {"envies": [s.chansons[1], s.chansons[4]]})
    assert vouloir(s.chansons[1], True)[1]["envies"] == [s.chansons[1], s.chansons[4]]
    assert s.etat(p)["moi"]["etat"] == "envoye" and s.etat(PRENOMS[1])["moi"]["envies"] == []       # le classement reste envoyé
    assert vouloir(999999, True, 404)[0] and vouloir("x", True, 404)[0]
    assert s.c.put(s.url("envie"), json={"chanson_id": s.chansons[0], "voulue": True}).status_code == 403
    noter(s, PRENOMS[1], 1, 15, plus=["emotion"])
    s.envoyer(PRENOMS[1])
    assert s.c.post(f"/api/soirees/{s.id}/devoiler").status_code == 200
    assert s.c.post(f"/api/soirees/{s.id}/terminer").status_code == 200
    assert vouloir(s.chansons[0], True)[0] and vouloir(s.chansons[4], False)[1]["envies"] == s.chansons[:2]       # aussi après le dévoilement
    f = s.c.get(f"/api/soirees/{s.id}/fiche").json()
    assert [(g["prenom"], g["chansons"]) for g in f["envies"]] == [(p, s.chansons[:2])]
    assert f["ecoute"][str(s.chansons[0])]["youtube"]["lien"].startswith("https://www.youtube.com/results?search_query=Artiste%201")
    lui = next(g for g in s.c.get(s.url("notes"), headers=s.tel[p]).json() if g["prenom"] == PRENOMS[1])
    assert next(n for n in lui["notes"] if n["chanson"] == s.chansons[0])["plus"] == ["emotion"]


@pytest.mark.parametrize("lien, service", [
    ("https://www.youtube.com/watch?v=abc", "youtube"), ("https://youtu.be/abc", "youtube"), ("https://open.spotify.com/track/1", "spotify"),
    ("https://music.apple.com/fr/album/1", "apple"), ("http://www.youtube.com/watch?v=abc", ""), ("javascript:alert(1)", ""),
    ("https://youtube.com.pirate.example/x", ""), ("https://moi@youtu.be/abc", ""), ("https://pirate.example/youtu.be/", ""), ("https://youtu.be/", ""),
    ("https://youtu.be/a\"onclick=", ""), ("https://youtu.be:99999/abc", ""), (None, "")])
def test_liens_permis(lien, service):
    assert liens.service_de(lien) == service


def test_liens_de_la_liste_collee(client, monkeypatch):
    from tests.conftest import Soiree
    vus = []

    def faux(adresse):
        vus.append(adresse)
        if "invente" in adresse:
            return 404, None
        return 200, {"title": "Une autre chanson" if "autre" in adresse else "Étoile du soir (Official Video)", "author_name": "Aglaé"}
    monkeypatch.setattr(main, "_lire_oembed", faux)
    monkeypatch.setattr(main, "_en_fond", lambda f: f())
    s = Soiree(client, n=1, ouvrir=False)
    texte = ("1;Suède;Aglaé;Étoile du soir;100;120;1;;https://youtu.be/bon;https://open.spotify.com/track/autre;https://music.apple.com/fr/song/1\n"
             "2;Italie;Barnabé;Étoile;;;;Big 5;https://youtu.be/invente;https://pirate.example/x;\n"
             "3;Grèce;Zoé;Vague;;;;")
    r = client.put(f"/api/soirees/{s.id}/chansons", json={"texte": texte})
    assert r.status_code == 200 and [c["statut"] for c in r.json()["chansons"]] == ["", "big5", ""] and r.json()["chansons"][0]["officiel_public"] == 120
    client.post(f"/api/soirees/{s.id}/ouvrir")
    a, b, c = [x["ecoute"] for x in client.get(f"/invite/{s.jeton}/api/etat").json()["chansons"]]
    assert a["youtube"] == {"lien": "https://youtu.be/bon", "sur": True} and a["apple"]["sur"] and not a["spotify"]["sur"]
    assert not b["youtube"]["sur"] and not any(x["sur"] for x in c.values())
    assert all(v.startswith(("https://www.youtube.com/oembed?", "https://open.spotify.com/oembed?")) for v in vus) and len(vus) == 3


def test_un_lien_sans_reponse_reste():
    def panne(_):
        raise OSError
    assert liens.verifier("youtube", "https://youtu.be/a", "A", "B", panne) is None
    assert liens.verifier("apple", "https://music.apple.com/a", "A", "B", panne) is None
    assert liens.verifier("youtube", "https://youtu.be/a", "A", "B", lambda _: (500, None)) is None


def test_le_devoilement_ne_part_jamais_seul():
    vide = dict(tous_la=True, attendre=False, ouverture_finie=True, depart_s=30, mode_s=30)
    for ecoule in (0, 5, 60, 3600):
        assert deroule.suivante("preparation_devoilement", ecoule, ecran=True, pret=True, **vide) is None
    assert deroule.suivante("preparation", 1, ecran=True, pret=True, **vide) == "accueil"        # le lancement, lui, part toujours seul
