"""1.58 : « Pourquoi ce décor ? » : chaque habillage fourni a son explication, et le téléphone la reçoit."""
import json
import re

from app import habillages, main
from tests.conftest import Soiree


def test_chaque_habillage_fourni_a_ses_clins_d_oeil():
    assert set(main.CLINS) == {"", *habillages.FOURNIS}
    for identifiant, c in main.CLINS.items():
        assert set(c) == {"ville", "annee", "hote", "lien", "clins"} and c["hote"] and c["lien"] and len(c["clins"]) >= 3, identifiant
        assert len({x["quand"] for x in c["clins"]}) == len(c["clins"]), identifiant          # la clé de la liste à l'écran
        assert all(set(x) == {"quand", "quoi"} and 20 < len(x["quoi"]) < 260 for x in c["clins"]), identifiant
        if identifiant and not identifiant[0].isdigit() and identifiant not in habillages.THEMES:      # 1.78 : une capitale, sans année
            assert c["annee"] == "" and habillages.FOURNIS[identifiant]["nom"].startswith(c["ville"]), identifiant
        elif identifiant and identifiant not in habillages.THEMES:
            annee = int(identifiant[:4])
            assert c["annee"] == annee and habillages.FOURNIS[identifiant]["nom"].startswith(str(annee))
            # la ville racontée est bien celle du pays hôte de cette année-là
            if annee in main.HOTES:
                assert main.PAYS_DES_VILLES[main.cle_ville(c["ville"])] == main.HOTES[annee], identifiant
        assert not re.search(r"[<>{}]|\s\s", json.dumps(c, ensure_ascii=False).replace("{", "").replace("}", "")), identifiant


def test_le_telephone_lit_l_explication_du_decor(client):
    s = Soiree(client, n=3)
    assert client.get(s.url("etat")).json()["decor"] is True
    d = client.get(s.url("decor")).json()
    assert d["id"] == "" and d["nom"] == "Cœurs"
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET habillage='2014-copenhague' WHERE id=?", (s.id,))
    client.cookies.clear()                                            # un invité n'a pas la session de l'hôte
    d = client.get(s.url("decor")).json()
    assert (d["ville"], d["annee"], d["nom"]) == ("Copenhague", 2014, "2014 Copenhague")
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET habillage='perso-abc' WHERE id=?", (s.id,))
    d = client.get(s.url("decor")).json()                             # 1.62 : un habillage collé : le « 12 » de la ville, rien d'autre
    assert client.get(s.url("etat")).json()["decor"] is True and d["douze"]["id"] == "2027-burgas" and d["clins"] == [] and d["hote"] == ""
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET ville='Trifouilly' WHERE id=?", (s.id,))
    assert client.get(s.url("etat")).json()["decor"] is False         # ni décor ni ville connus : l'icône ne se montre pas
    assert client.get(s.url("decor")).status_code == 404
    assert client.get("/invite/inconnu/api/decor").status_code == 404


def test_rien_sur_le_devoilement_avant_qu_il_ait_lieu(client):
    """1.59.1 : l'icône ne raconte les effets du dévoilement qu'une fois qu'il est fini."""
    tous = {c["quand"] for v in main.CLINS.values() for c in v["clins"]}
    assert main.CLINS_DU_DEVOILEMENT <= tous
    s = Soiree(client, n=3)
    for h in main.CLINS:
        vus = {}
        for etat in ("ouverte", "devoilement", "devoilee"):
            with main.base(main.cfg().data) as cx:
                cx.execute("UPDATE soiree SET habillage=?, etat=? WHERE id=?", (h or None, etat, s.id))
            d = client.get(s.url("decor")).json()
            vus[etat] = {c["quand"] for c in d["clins"]}
            assert d["suite"] is (etat != "devoilee"), h
        assert vus["ouverte"] == vus["devoilement"] == vus["devoilee"] - main.CLINS_DU_DEVOILEMENT and vus["ouverte"], h
