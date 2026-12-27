"""1.56 : l'invitation fait des clins d'œil aux titres des chansons de la soirée (titres et prénoms inventés)."""
import asyncio

from app import invitation as i

SOIREE = {"nom": "Finale d'essai", "date": "2027-05-15", "heure": "20:30"}
GENS = [{"prenom": "Aglaé", "jury": True}, {"prenom": "Marina", "jury": False}]
TITRES = ["Feu de joie", "Minuit", "Ne pars pas", "Pluie d'or", "feu de joie", "", "Pour Marina", "www.exemple.com", "Le [LIEN] perdu", "T" * 60]


def contexte(titres=TITRES):
    return i.contexte_de(SOIREE, GENS, "http://192.0.2.10/invite/x", [{"titre": t} for t in titres])


def test_les_titres_qu_on_peut_citer():
    # sans doublon, sans vide, sans adresse ni repère, sans le prénom d'un invité
    assert contexte()["titres"] == ["Feu de joie", "Minuit", "Ne pars pas", "Pluie d'or", "T" * 60]


def test_un_message_tout_pret_cite_des_titres():
    c = contexte()
    for ton in i.TONS:
        assert len(i.CLINS[ton]) == i.NOMBRE_MODELES
        vus = set()
        for v in range(i.NOMBRE_MODELES):
            t = i.modele(c, ton, v)
            assert t == i.modele(c, ton, v) and i.cites(t, c["titres"]) >= 1 and "{" not in t and "T" * 60 not in t
            assert "Au jury : Aglaé." in t and t.count("http") == 1 and "\n\n\n" not in t
            vus.add(t)
        assert len(vus) == i.NOMBRE_MODELES
    peu = i.modele(contexte(["Minuit", "Ne pars pas"]), "Court", 0)               # trop peu de titres : comme avant
    assert "Minuit" not in peu and peu.count("\n\n") == 2


def test_l_ia_recoit_les_titres_et_doit_jouer_avec():
    c = contexte()
    assert "Feu de joie | Minuit" in i.consigne(c, "Drôle") and "Marina" not in i.consigne(c, "Drôle")
    assert "clins d'œil" not in i.consigne(contexte([]), "Drôle")
    plat, joli = "Venez le [DATE] à 20 h 30 !\n[QUI]\n[LIEN]", "On allume un Feu de joie le [DATE] à 20 h 30 !\n[QUI]\n[LIEN]"

    def jouer(*reponses):
        suite = list(reponses)

        async def ia(consigne, delai):
            r = suite.pop(0)
            if r is None:
                raise OSError
            return r
        return asyncio.run(i.composer(c, "Drôle", 0, ia)), len(reponses) - len(suite)

    r, n = jouer(plat, joli)                                                      # sans clin d'œil : redemandé une fois
    assert r["source"] == "ia" and "Feu de joie" in r["texte"] and n == 2
    r, n = jouer(joli)
    assert r["source"] == "ia" and n == 1
    for seconde in (plat, None, ""):                                              # la seconde ne vaut pas mieux : le premier texte sert
        r, n = jouer(plat, seconde)
        assert r["source"] == "ia" and "Venez le samedi 15 mai 2027" in r["texte"] and n == 2
