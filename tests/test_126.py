"""1.26 : fond de carte de l'ouverture au choix (satellite par défaut, ou dessin), donné à l'écran avec les adresses des
tuiles satellite ; changer de fond rend le film à refaire. Aucun réseau."""
from __future__ import annotations

from app import config, main
from tests.test_ouverture_121 import avec_carnet, soiree_avec  # noqa: F401  (fixture réutilisée)


def test_126_fond_de_carte_reglage_et_donnees(avec_carnet):
    c = avec_carnet
    sid = soiree_avec(c)
    r = c.get("/api/reglages").json()["reglages"]
    assert r["fond_carte"] == "satellite"                                   # par défaut
    d = c.get(f"/api/soirees/{sid}/ouverture").json()
    assert d["fond_carte"] == "satellite"
    assert d["satellite"] == {"france": config.SATELLITE_FRANCE, "monde": config.SATELLITE_MONDE}
    assert "TILEMATRIX={z}&TILEROW={y}&TILECOL={x}" in d["satellite"]["france"]
    emp = d["empreinte"]
    assert c.put("/api/reglages", json={"fond_carte": "photo"}).status_code == 400
    assert c.put("/api/reglages", json={"fond_carte": "dessin"}).json()["reglages"]["fond_carte"] == "dessin"
    d2 = c.get(f"/api/soirees/{sid}/ouverture").json()
    assert d2["fond_carte"] == "dessin" and d2["empreinte"] != emp               # le film est à refaire
    essai = c.get("/api/ouverture/essai").json()
    assert essai["fond_carte"] == "dessin" and "satellite" in essai


def test_126_adresses_satellite_par_variable(monkeypatch, tmp_path):
    monkeypatch.setenv("MAISON_PASSWORD", "mot-de-passe-assez-long")
    monkeypatch.setenv("DOUZE_POINTS_SATELLITE_FRANCE", "https://local/{z}/{x}/{y}.jpg")
    monkeypatch.setenv("DOUZE_POINTS_SATELLITE_MONDE", "")
    cfg = config.charger()
    assert cfg.satellite_france == "https://local/{z}/{x}/{y}.jpg" and cfg.satellite_monde == ""
    assert main.FONDS_CARTE == ("satellite", "dessin")
