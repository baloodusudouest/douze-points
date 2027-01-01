"""1.51 : l'habillage d'une soirée, côté serveur : choisi jusqu'au dévoilement, figé ensuite, sans effet sur « Cœurs »."""
import json

from app import habillages
from app.main import empreinte_film
from tests.conftest import Soiree, connecter


def test_choisir_puis_figer(client):
    s = Soiree(client, n=12)
    url = f"/api/soirees/{s.id}/habillage"
    assert client.get(f"/api/soirees/{s.id}").json()["habillage"] is None                       # rien choisi : « Cœurs »
    assert client.put(url, json={"habillage": "inconnu"}).status_code == 422
    assert client.put(url, json={"habillage": "../main"}).status_code == 422
    assert client.put(url, json={"habillage": "2026-vienne"}).status_code == 200
    lu = client.get(f"/api/soirees/{s.id}").json()["habillage"]
    assert lu["id"] == "2026-vienne" and lu["donnees"]["nom"] == "2026 Vienne"
    neuf = client.post(f"/api/soirees/{s.id}/test").json()["id"]                                # la soirée test prend la même allure
    assert client.get(f"/api/soirees/{neuf}").json()["habillage"]["id"] == "2026-vienne"
    s.tout_le_monde()
    assert client.post(f"/api/soirees/{s.id}/devoiler", json={}).status_code == 200
    assert client.put(url, json={"habillage": ""}).status_code == 409
    garde = dict(habillages.FOURNIS)
    try:                                                                                        # l'original disparaît : la soirée garde sa copie
        habillages.FOURNIS.clear()
        assert client.get(f"/api/soirees/{s.id}/devoilement").json()["habillage"]["donnees"] == garde["2026-vienne"]
        assert client.get(f"/api/soirees/{neuf}").json()["habillage"] is None                   # pas figée : « Cœurs », sans erreur
    finally:
        habillages.FOURNIS.update(garde)


def test_l_ecran_tele_recoit_l_habillage(client):
    s = Soiree(client, n=3)
    client.post("/api/tele", json={"action": "allumer", "onglet": "x"})
    assert client.get("/api/tele?onglet=x").json()["habillage"] is None
    client.put(f"/api/soirees/{s.id}/habillage", json={"habillage": "2024-malmo"})
    assert client.post("/api/tele", json={"action": "afficher", "soiree_id": s.id, "ecran": "accueil"}).status_code in (200, 409, 422)
    client.post(f"/api/soirees/{s.id}/deroule", json={"action": "lancer"})
    lu = client.get("/api/tele?onglet=x").json()
    assert lu["soiree_id"] == s.id and lu["habillage"]["id"] == "2024-malmo"


def test_la_liste_commence_par_coeurs(client):
    connecter(client)
    ids = [h["id"] for h in client.get("/api/habillages").json()["habillages"]]
    themes, capitales = list(habillages.THEMES), [i for i in sorted(habillages.FOURNIS, reverse=True) if not i[0].isdigit() and i not in habillages.THEMES]
    assert ids == ["", *themes, *(i for i in sorted(habillages.FOURNIS, reverse=True) if i[0].isdigit()), *capitales]      # 1.78 : les capitales après les éditions


def test_les_films_en_coeurs_restent_bons(client):
    d = {"pays": [], "invites": [], "groupes": [], "sans_lieu": [], "chez_moi": None, "notre_pays": "FR"}
    assert empreinte_film(d) == empreinte_film({**d, "habillage": None})
    assert empreinte_film(d) != empreinte_film({**d, "habillage": habillages.resolu({"habillage": "2026-vienne", "habillage_fige": None})})


def luminance(c):
    v = [int(c[k:k + 2], 16) / 255 for k in (1, 3, 5)]
    v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contraste(a, b):
    x, y = sorted((luminance(a), luminance(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def test_les_textes_se_lisent():
    for nom, d in habillages.FOURNIS.items():
        assert json.dumps(d) and d["version"] == 2, nom
        t, decor = d["textes"], d["decor"]
        for fond in (decor["nuit"], decor["clairiere"]):
            assert contraste(t["texte"], fond) >= 7 and min(contraste(t[k], fond) for k in ("texte_doux", "or", "accent")) >= 4.5, nom
        if v := decor["vif"]:
            assert min(contraste(v[k], v[f]) for k in ("texte", "texte_doux") for f in ("nuit", "clairiere")) >= 7, nom
    # les colonnes de Malmö portent le texte à même leurs couleurs : lisible sur chacune
    malmo = habillages.FOURNIS["2024-malmo"]["decor"]
    assert min(contraste(malmo["vif"]["texte"], c) for c in (*malmo["attente"][:2], malmo["or"][0])) >= 6


def test_les_pays_de_la_soiree_suivent_l_habillage(tmp_path):
    """2021 Rotterdam pose les pays de la soirée sur sa carte : leurs codes partent avec l'habillage, pas dans la copie gardée."""
    import app.main as m
    s = {"id": 1, "habillage": "2021-rotterdam", "habillage_fige": None}
    assert m._habillage(s, codes=["SE", "UA"])["pays"] == ["SE", "UA"] and "pays" not in m._habillage(s)
    assert m._habillage({**s, "habillage": None}, codes=["SE"]) is None and "pays" not in json.loads(habillages.fige(s))
