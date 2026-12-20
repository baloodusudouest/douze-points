"""1.31 : les repères de l'hymne calés dans Réglages (réglage `hymne_reperes`, texte JSON) : vérifiés, rendus à
l'ouverture, gardés dans l'export et dans l'empreinte du film. Aucun réseau."""
from __future__ import annotations

import json

from tests.conftest import Soiree, connecter


def test_131_reperes_verifies_et_rendus(client):
    s = Soiree(client)
    d0 = client.get(f"/api/soirees/{s.id}/ouverture").json()
    assert d0["hymne"]["reperes"] is None
    r = client.put("/api/reglages", json={"hymne_reperes": {"drop": 17358.4, "finDefile": 54692, "coups": [230, 880], "inconnu": 5}})
    assert r.status_code == 200
    assert json.loads(r.json()["reglages"]["hymne_reperes"]) == {"drop": 17358, "finDefile": 54692, "coups": [230, 880]}
    d = client.get(f"/api/soirees/{s.id}/ouverture").json()
    assert d["hymne"]["reperes"] == {"drop": 17358, "finDefile": 54692, "coups": [230, 880]}
    assert d["empreinte"] != d0["empreinte"]                         # le film est à refaire
    for faux in ({"drop": -1}, {"drop": "beaucoup"}, {"drop": True}, {"coups": "x"}, "pas du json", [1, 2], {"noir": 999999}):
        assert client.put("/api/reglages", json={"hymne_reperes": faux}).status_code == 400, faux
    assert client.put("/api/reglages", json={"hymne_reperes": ""}).status_code == 200
    assert client.get(f"/api/soirees/{s.id}/ouverture").json()["hymne"]["reperes"] is None


def test_131_reperes_dans_l_export(client):
    connecter(client)
    client.put("/api/reglages", json={"hymne_reperes": {"competition": 13928}})
    import io
    import zipfile
    z = zipfile.ZipFile(io.BytesIO(client.get("/api/configuration/export").content))
    assert json.loads(json.loads(z.read("configuration.json"))["reglages"]["hymne_reperes"]) == {"competition": 13928}
