"""1.9.0 : tout s'enchaîne seul ; le podium écoulé termine le dévoilement sans carnet. 1.41 : plus de mode manuel ; les temps
sont les repères de la musique du dévoilement (Réglages › Calage), le temps du public est partagé entre les pays."""
from tests.test_auto_18 import Horloge, action, jury_puis_public, lu, regarder  # noqa: F401
import pytest

from app import main


@pytest.fixture()
def temps(monkeypatch):
    h = Horloge(1000.0)
    monkeypatch.setattr(main, "horloge", h)
    return h


def test_tout_s_enchaine_jusqu_aux_jumeaux(client, soiree, temps):
    jury_puis_public(client, soiree)                          # dévoilé à 1000 (12 chansons, jury puis public)
    d = lu(client, soiree)
    assert d["pas"] == 0 and d["auto"]["actif"] and d["auto"]["prochain_dans"] == 10000
    regarder(client, soiree, temps, 1010)
    assert lu(client, soiree)["pas"] == 1                     # le top 5 du jury, seul après 10 s
    regarder(client, soiree, temps, 1025)
    assert lu(client, soiree)["pas"] == 2                     # 15 s de jury
    regarder(client, soiree, temps, 1080)
    d = lu(client, soiree)
    assert d["pas"] == 13                                     # 11 pays à 5 s : le dernier vote du public
    plafond = 73.2                                            # révélation → podium : fixe, quels que soient les votes
    assert d["auto"]["duree"] == 73200
    regarder(client, soiree, temps, 1080 + plafond)
    assert lu(client, soiree)["pas"] == 14                    # le podium
    regarder(client, soiree, temps, 1080 + plafond + 14.9)
    assert lu(client, soiree)["etat"] == "devoilement"
    regarder(client, soiree, temps, 1080 + plafond + 15)
    assert lu(client, soiree)["etat"] == "devoilee"           # les jumeaux : terminé seul
    assert client.post(f"/api/soirees/{soiree.id}/terminer").json() == {"ok": True}   # la télé aussi : sans effet


def test_la_tele_finit_la_revelation_plus_tot(client, soiree, temps):
    jury_puis_public(client, soiree)
    action(client, soiree, "aller", pas=13)
    assert action(client, soiree, "suivant", depuis=12)["pas"] == 13       # trop tard : déjà ailleurs, ignoré
    assert action(client, soiree, "suivant", depuis=13)["pas"] == 14       # animation finie : podium tout de suite


@pytest.mark.parametrize("n", [3, 12, 25])
def test_reperes_de_l_appli_et_temps_du_public_partage(client, temps, n):
    """Sans calage : les repères de l'appli. Le public dure toujours autant, quel que soit le nombre de pays."""
    from tests.conftest import Soiree
    r = main.REPERES_DEVOILEMENT
    s = Soiree(client, n=n)
    for i in client.get("/api/invites").json():
        client.put(f"/api/invites/{i['id']}", json={"jury": i["prenom"] == "Aglaé"})
    s.tout_le_monde()
    assert client.post(f"/api/soirees/{s.id}/devoiler").status_code == 200
    debut, vus, pas = temps.t, [], -1
    while lu(client, s)["etat"] == "devoilement" and temps.t < debut + 400:
        d = lu(client, s)
        if d["pas"] != pas:
            pas = d["pas"]
            vus.append(round(temps.t - debut, 1))
            assert abs(d["auto"]["musique_ms"] / 1000 - (temps.t - debut)) < 0.11      # la musique suit l'horloge
        temps.t = round(temps.t + 0.1, 1)
        client.post(f"/api/soirees/{s.id}/regard")
    attendus = [0, r["jury"]] + [r["public"] + (r["revelation"] - r["public"]) * k / (n - 1) for k in range(n - 1)]
    attendus += [r["revelation"], r["podium"]]
    assert len(vus) == len(attendus) == n + 3 and all(abs(a - b / 1000) <= 0.11 for a, b in zip(vus, attendus)), (n, vus)
    assert abs(temps.t - debut - r["fin"] / 1000) <= 0.3


def test_reperes_cales_et_refuses(client, soiree, temps):
    r = client.put("/api/reglages", json={"devoilement_reperes": {"public": 20000}})        # un seul repère : les autres restent
    assert r.status_code == 200 and main.reperes_devoilement() == {**main.REPERES_DEVOILEMENT, "public": 20000}
    for faux in ({"public": 9000}, {"remontee": 125000}, {"fin": 1}, {"jury": "10"}, {"jury": True}, {"fin": 4_000_000}, "pas du json", [1]):
        assert client.put("/api/reglages", json={"devoilement_reperes": faux}).status_code == 400, faux
    jury_puis_public(client, soiree)                                                         # (repose ceux des tests)
    action(client, soiree, "aller", pas=13)
    d = lu(client, soiree)
    assert d["revelation"] == {"compte_ms": 6000, "entree_ms": 2200, "remontee_ms": 60000} and d["podium_ms"] == 15000
    assert d["auto"]["musique_ms"] == 80000
    assert client.put("/api/reglages", json={"devoilement_reperes": ""}).status_code == 200
    assert main.reperes_devoilement() == main.REPERES_DEVOILEMENT


def test_la_musique_se_tait_en_pause_et_la_revelation_ne_se_coupe_pas(client, soiree, temps):
    jury_puis_public(client, soiree)
    action(client, soiree, "aller", pas=4)
    assert action(client, soiree, "pause")["auto"]["musique_ms"] is None
    temps.t += 3
    assert action(client, soiree, "reprendre")["auto"]["musique_ms"] == 35000                # le pays repart du début
    action(client, soiree, "aller", pas=13)
    r = action(client, soiree, "pause")
    assert r["ignore"] == "revelation" and not r["auto"]["pause"]


@pytest.mark.parametrize("jury", [True, False])
def test_un_seul_pays(client, temps, jury):
    from tests.conftest import Soiree
    s = Soiree(client, n=1)
    for i in client.get("/api/invites").json():
        client.put(f"/api/invites/{i['id']}", json={"jury": jury and i["prenom"] == "Aglaé"})
    s.tout_le_monde()
    assert client.post(f"/api/soirees/{s.id}/devoiler").status_code == 200
    vus = set()
    for _ in range(200):
        d = lu(client, s)
        vus.add(d["pas"])
        temps.t += 1
        client.post(f"/api/soirees/{s.id}/regard")
    assert vus >= set(range(d["marche"]["fin"] + 1)) and lu(client, s)["etat"] == "devoilee"
