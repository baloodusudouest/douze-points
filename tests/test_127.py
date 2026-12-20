"""1.27 : ouverture « La Terre la nuit » : le réglage des zooms un par un (non par défaut), l'artiste de chaque pays
donné à l'écran (cartouche du globe), et l'empreinte du film qui change avec eux. Aucun réseau."""
from __future__ import annotations

from tests.test_ouverture_121 import avec_carnet, soiree_avec  # noqa: F401  (fixture réutilisée)


def test_127_zooms_un_par_un_reglage_et_donnees(avec_carnet):
    c = avec_carnet
    sid = soiree_avec(c)
    assert c.get("/api/reglages").json()["reglages"]["zooms_maisons"] is False           # non par défaut (maquette choisie)
    d = c.get(f"/api/soirees/{sid}/ouverture").json()
    assert d["zooms_maisons"] is False
    emp = d["empreinte"]
    assert c.put("/api/reglages", json={"zooms_maisons": "oui"}).status_code == 400
    assert c.put("/api/reglages", json={"zooms_maisons": True}).json()["reglages"]["zooms_maisons"] is True
    d2 = c.get(f"/api/soirees/{sid}/ouverture").json()
    assert d2["zooms_maisons"] is True and d2["empreinte"] != emp            # le film est à refaire
    assert c.get("/api/ouverture/essai").json()["zooms_maisons"] is True
    c.put("/api/reglages", json={"zooms_maisons": False})


def test_127_artiste_de_chaque_pays(avec_carnet):
    c = avec_carnet
    sid = soiree_avec(c)
    pays = c.get(f"/api/soirees/{sid}/ouverture").json()["pays"]
    assert pays and all("artiste" in p and isinstance(p["artiste"], str) for p in pays)
