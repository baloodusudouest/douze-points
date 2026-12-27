"""1.55 : le pays hôte, choisi par la ville (table de l'appli), par l'hôte, ou par l'année ; son drapeau avant le logo."""
import json
from pathlib import Path

from app import base, main
from tests.conftest import connecter

# toutes les villes de l'Eurovision (1956-2027) et du Junior, telles qu'on les écrit en français ou en anglais
CONCOURS = {"CH": "Lugano Lausanne Bâle Basel", "DE": "Francfort Frankfurt Munich Düsseldorf", "NL": "Hilversum Amsterdam La_Haye The_Hague Rotterdam",
            "FR": "Cannes Paris Nice", "GB": "Londres London Édimbourg Edinburgh Brighton Harrogate Birmingham Liverpool", "LU": "Luxembourg",
            "DK": "Copenhague Copenhagen", "IT": "Naples Rome Turin", "AT": "Vienne Vienna Wien", "ES": "Madrid", "IE": "Dublin Millstreet",
            "SE": "Stockholm Göteborg Gothenburg Malmö Malmo", "IL": "Jérusalem Tel-Aviv Tel_Aviv", "NO": "Bergen Oslo Bærum Lillehammer", "BE": "Bruxelles Hasselt",
            "HR": "Zagreb", "EE": "Tallinn", "LV": "Riga", "TR": "Istanbul", "UA": "Kiev Kyiv", "GR": "Athènes Athens", "FI": "Helsinki", "RS": "Belgrade",
            "RU": "Moscou", "AZ": "Bakou Baku", "PT": "Lisbonne Lisbon", "BG": "Burgas Sofia", "RO": "Bucarest", "CY": "Limassol", "BY": "Minsk", "AM": "Erevan Yerevan",
            "MT": "Marsa La_Valette", "GE": "Tbilissi Tbilisi", "PL": "Gliwice Varsovie Lodz", "TH": "Bangkok"}


def test_la_table_des_villes():
    for code, villes in CONCOURS.items():
        for v in villes.split():
            assert main.PAYS_DES_VILLES.get(main.cle_ville(v.replace("_", " "))) == code, v
    vues = {}
    for code, villes in main.VILLES.items():
        assert code in main.CODES_PAYS.values() and villes, code
        for forme in (f for formes in villes for f in formes):
            assert vues.setdefault(main.cle_ville(forme), code) == code, f"{forme} : deux pays"
    europe = "AL AD AT AM AZ BY BE BA BG HR CY CZ DK EE FI FR GE DE GR HU IS IE IT LV LI LT LU MT MD MC ME NL MK NO PL PT RO RU SM RS SK SI ES SE CH TR UA GB VA XK"
    assert not set(europe.split()) - set(main.VILLES)
    assert main.cle_ville("  Saint-Étienne ") == main.cle_ville("saint etienne") == "saint etienne"


def creer(c, **infos):
    r = c.post("/api/soirees", json={"concours": "Eurovision", "annee": 2026, "emission": "finale", **infos})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def ouverture(c, sid):
    d = c.get(f"/api/soirees/{sid}/ouverture").json()
    return {p["code"]: p["statut"] for p in d["pays"]}, d["hote"] and d["hote"]["code"]


def coller(c, sid, *pays):
    with base.base(main.cfg().data) as cx:
        for k, p in enumerate(pays, 1):
            cx.execute("INSERT INTO chanson(soiree_id, ordre, pays, artiste, titre) VALUES(?,?,?,'A','T')", (sid, k, p))


def test_le_pays_hote_d_une_soiree(client):
    c = client
    connecter(c)
    sid = creer(c, ville="Vienna")
    assert c.get(f"/api/soirees/{sid}").json()["pays_hote"] == "AT"                                  # par la ville
    coller(c, sid, "Suède", "Autriche", "France")
    assert ouverture(c, sid) == ({"SE": "", "AT": "hote", "FR": "big5"}, None)
    assert c.put(f"/api/soirees/{sid}", json={"ville": "Trifouilly", "pays_hote": "FR"}).status_code == 200      # choisi à la main
    assert ouverture(c, sid) == ({"SE": "", "AT": "", "FR": "hote"}, None)
    copie = c.post(f"/api/soirees/{sid}/test").json()["id"]                                          # une soirée test garde ce choix
    assert c.get(f"/api/soirees/{copie}").json()["pays_hote"] == "FR"
    c.put(f"/api/soirees/{sid}", json={"ville": "Tallinn", "pays_hote": ""})                         # l'hôte ne chante pas ce soir
    assert ouverture(c, sid) == ({"SE": "", "AT": "", "FR": "big5"}, "EE")
    c.put(f"/api/soirees/{sid}", json={"ville": ""})                                                 # sans ville : par l'année
    assert c.get(f"/api/soirees/{sid}").json()["pays_hote"] == "AT"
    assert c.put(f"/api/soirees/{sid}", json={"annee": 2031, "ville": "Trifouilly"}).status_code == 200
    assert c.get(f"/api/soirees/{sid}").json()["pays_hote"] == "" and ouverture(c, sid)[1] is None
    assert c.put(f"/api/soirees/{sid}", json={"pays_hote": "ZZ"}).status_code == 422
    assert c.get("/api/villes").json()["AT"][0] == ["Vienne", "Vienna", "Wien"]


def test_la_liste_garde_ses_statuts():
    p = [{"code": "SE", "statut": "hote"}, {"code": "DE", "statut": "big5"}, {"code": "AT", "statut": ""}]
    assert [x["statut"] for x in main.statuts_devines(p, "Eurovision")] == ["hote", "big5", ""]
    assert [x["statut"] for x in main.statuts_devines(p, "Eurovision", "AT")] == ["", "big5", "hote"]
    assert [x["statut"] for x in main.statuts_devines([{"code": "GB", "statut": "hote"}, {"code": "AT", "statut": ""}], "Eurovision", "AT")] == ["big5", "hote"]


def test_la_table_du_depot_est_celle_de_l_appli():
    assert json.loads((Path(main.__file__).parent / "villes.json").read_text(encoding="utf-8")) == main.VILLES
