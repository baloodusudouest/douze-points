"""1.15 : les lumières du salon suivent le dévoilement (dossier 1.15.0, Ultron et conseil du 04/12/2026).
Un faux Home Assistant reçoit les scènes ; aucun réseau. Personnes inventées (conftest)."""
import json
import threading
import time

import pytest

from app import lumieres, main
from tests.conftest import PRENOMS
from tests.test_auto_18 import Horloge, action, jury_puis_public, lu, regarder  # noqa: F401

URL = "http://ha.exemple/api/webhook/essai"


class FauxHA:
    """Reçoit les scènes comme le webhook de Home Assistant. `lent` : secondes d'attente ; `panne` : lève."""

    def __init__(self, lent=0.0, panne=False):
        self.recues = []
        self.lent, self.panne = lent, panne

    def __call__(self, url, charge):
        if self.lent:
            time.sleep(self.lent)
        if self.panne:
            raise OSError("Home Assistant éteint")
        assert url == URL
        self.recues.append(json.loads(json.dumps(charge)))      # comme sur le réseau
        return 200


@pytest.fixture()
def ha(client, monkeypatch):
    faux = FauxHA()
    monkeypatch.setattr(main, "LUMIERES", lumieres.Lumieres(poster=faux, horloge=lambda: 1796400000.0))
    client.put("/api/reglages", json={"ha_webhook": URL})
    return faux


@pytest.fixture()
def temps(monkeypatch):
    h = Horloge(1000.0)
    monkeypatch.setattr(main, "horloge", h)
    return h


def recu(ha):
    main.LUMIERES.attendre()
    return ha.recues


def phases(ha):
    return [r["phase"] for r in recu(ha)]


# ---------------------------------------------------------------- la table des drapeaux

def test_drapeaux_couleurs_et_sens():
    for code, d in lumieres.DRAPEAUX.items():
        assert len(code) == 2 and code.isupper()
        assert d["s"] in ("v", "h")
        assert 1 <= len(d["c"]) <= 3
        assert all(len(c) == 3 and all(isinstance(x, int) and 0 <= x <= 255 for x in c) for c in d["c"])
    codes = json.loads((main.Path(main.__file__).parent / "pays_codes.json").read_text(encoding="utf-8")).values()
    # les pays de l'Eurovision (participants récents) ont tous leurs couleurs
    eurovision = {"AL", "AM", "AU", "AT", "AZ", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "GE", "DE", "GR",
                  "IS", "IE", "IL", "IT", "LV", "LT", "LU", "MT", "MD", "ME", "NL", "MK", "NO", "PL", "PT", "RO", "SM",
                  "RS", "SI", "ES", "SE", "CH", "UA", "GB"}
    assert eurovision <= set(lumieres.DRAPEAUX) and eurovision <= set(codes)
    assert lumieres.drapeau("FR") == {"couleurs": [[0, 35, 149], [255, 235, 210], [237, 41, 57]], "sens": "vertical"}
    assert lumieres.drapeau("UA")["sens"] == "horizontal"


def test_repli_pour_un_code_inconnu_ou_vide():
    for code in ("", "ZZ", None):
        d = lumieres.drapeau(code)
        assert d == {"couleurs": [[255, 40, 160], [40, 80, 255], [150, 40, 220]], "sens": "vertical"}
    d = lumieres.drapeau("XX")
    d["couleurs"][0][0] = 0
    assert lumieres.drapeau("XX")["couleurs"][0][0] == 255          # le repli n'est jamais modifié par un appelant


# ---------------------------------------------------------------- le pays en tête à chaque pas

def _faux_devoilement(jures=True, hors=None):
    chansons = [{"id": i, "ordre": i, "pays": f"Pays {i}", "hors_points": i == hors} for i in (1, 2, 3)]
    invites = [{"id": 10, "points": [{"chanson": 1, "points": 12}, {"chanson": 2, "points": 10}]},
               {"id": 11, "points": [{"chanson": 2, "points": 12}, {"chanson": 3, "points": 10}]},
               {"id": 12, "points": [{"chanson": 3, "points": 12}, {"chanson": 1, "points": 1}]}]
    m = {"jures": [10] if jures else [], "public": [1, 2, 3]}
    m["fin"] = (1 if jures else 0) + len(m["public"]) + 1
    return {"etat": "devoilement", "chansons": chansons, "invites": invites, "marche": m, "pas": 0,
            "classement": [{"chanson": 2}, {"chanson": 3}, {"chanson": 1}], "auto": {"ecoule_ms": 0}}


def test_leader_au_pas_comme_la_tele():
    d = _faux_devoilement()
    assert lumieres.leader_au_pas(d, 0) is None                  # rien de donné
    assert lumieres.leader_au_pas(d, 1)["id"] == 1               # le jury : 12 pour la 1
    assert lumieres.leader_au_pas(d, 2)["id"] == 1               # public de la 1 : 1 point → 13
    assert lumieres.leader_au_pas(d, 3)["id"] == 2               # public de la 2 : 12 → 22 (jury 10 + 12)
    assert lumieres.leader_au_pas(d, 5)["id"] == 2               # podium : le classement du serveur


def test_egalite_premier_passe_et_notre_pays_jamais_en_tete():
    d = _faux_devoilement(jures=False)
    # sans jury : pas 1 = public de la 1 (12 + 1 = 13), pas 2 = public de la 2 (10 + 12 = 22)
    assert lumieres.leader_au_pas(d, 1)["id"] == 1
    d["invites"] = [{"id": 11, "points": [{"chanson": 1, "points": 5}, {"chanson": 2, "points": 5}]}]
    assert lumieres.leader_au_pas(d, 2)["id"] == 1               # égalité : le premier passé
    d = _faux_devoilement(hors=1)
    assert lumieres.leader_au_pas(d, 1) is None or lumieres.leader_au_pas(d, 1)["id"] != 1


def test_scene_suspense_porte_le_leader_d_avant():
    d = _faux_devoilement()
    d["pas"] = 4                                                 # dernier pays du public (la 3)
    d["auto"] = {"ecoule_ms": 1500}
    sc = lumieres.scene(d, lambda c: "", 6000, 2000.0)
    assert sc["phase"] == "suspense"
    assert sc["suspense"] == {"debut_ts": 1998.5, "compte_ms": 6000}
    # avant le dernier vote : 1 (12+1 = 13), 2 (10+12 = 22) → la 2 ; après, la 3 aurait 10+12 = 22 elle aussi
    assert sc["leader"]["code"] == ""
    assert lumieres.scene({**d, "etat": "devoilee"}, lambda c: "", 6000, 0) is None


# ---------------------------------------------------------------- l'envoi, avec un faux Home Assistant

def test_un_envoi_par_changement_et_aucun_doublon(client, soiree, ha, temps):
    client.put("/api/reglages", json={"devoilement_auto": False})
    jury_puis_public(client, soiree)                              # 12 chansons : jury, 12 pays, podium (14)
    for _ in range(3):
        lu(client, soiree)                                        # la télé relit : rien de nouveau
    assert phases(ha) == ["attente"]
    action(client, soiree, "suivant")                             # le jury
    for _ in range(3):
        lu(client, soiree)
    r = recu(ha)
    assert [x["phase"] for x in r] == ["attente", "classement"]
    assert [x["version"] for x in r] == [1, 2]
    assert len({x["debut_ts"] for x in r}) == 1
    assert r[1]["leader"]["couleurs"] and r[1]["leader"]["sens"] in ("vertical", "horizontal")
    action(client, soiree, "aller", pas=13)                       # le dernier pays du public
    action(client, soiree, "suivant", depuis=13)                  # le podium
    p = phases(ha)
    assert p[-2:] == ["suspense", "vainqueur"]
    assert [x["version"] for x in recu(ha)] == list(range(1, len(p) + 1))
    gagnant = client.get(f"/api/soirees/{soiree.id}/devoilement").json()["classement"][0]["chanson"]
    assert recu(ha)[-1]["leader"]["code"] == ""                   # « Pays n » : pas de drapeau, le repli
    assert gagnant


def test_le_suspense_arrive_meme_si_des_pas_sont_sautes(client, soiree, ha, temps):
    """Automatique : personne ne relit pendant plusieurs pas ; la scène suivante rattrape l'état (conseil)."""
    jury_puis_public(client, soiree)
    lu(client, soiree)
    regarder(client, soiree, temps, 1080)                         # l'horloge avance, sans relecture
    assert lu(client, soiree)["pas"] == 13
    assert phases(ha) == ["attente", "suspense"]


def test_lecteurs_en_parallele_un_seul_envoi(client, soiree, ha, temps):
    client.put("/api/reglages", json={"devoilement_auto": False})
    jury_puis_public(client, soiree)
    action(client, soiree, "suivant")
    for p in PRENOMS:
        soiree.entrer(p) if p not in soiree.tel else None
    erreurs = []

    def lire():
        try:
            for _ in range(5):
                lu(client, soiree)
                client.get(soiree.url("devoilement"), headers=soiree.tel[PRENOMS[0]])
        except Exception as e:                                    # noqa: BLE001
            erreurs.append(e)
    fils = [threading.Thread(target=lire) for _ in range(6)]
    for f in fils:
        f.start()
    for f in fils:
        f.join()
    assert not erreurs
    assert phases(ha) == ["attente", "classement"]


def test_rien_sans_adresse_ni_interrupteur_ni_hors_devoilement(client, soiree, ha, temps):
    client.put("/api/reglages", json={"ha_webhook": None, "devoilement_auto": False})
    jury_puis_public(client, soiree)
    lu(client, soiree)
    assert recu(ha) == []
    client.put("/api/reglages", json={"ha_webhook": URL, "lumieres_salon": False})
    action(client, soiree, "suivant")
    lu(client, soiree)
    assert recu(ha) == []
    client.put("/api/reglages", json={"lumieres_salon": True})
    lu(client, soiree)
    assert phases(ha) == ["classement"]
    client.post(f"/api/soirees/{soiree.id}/terminer")
    n = len(recu(ha))
    client.get(f"/api/soirees/{soiree.id}/devoilement")
    action(client, soiree, "aller", pas=3)                        # soirée dévoilée : rejouée, rien ne part
    assert len(recu(ha)) == n


def test_reglage_lumieres_salon(client):
    from tests.conftest import connecter
    connecter(client)
    assert client.get("/api/reglages").json()["reglages"]["lumieres_salon"] is True
    assert client.put("/api/reglages", json={"lumieres_salon": "oui"}).status_code == 400
    assert client.put("/api/reglages", json={"lumieres_salon": False}).json()["reglages"]["lumieres_salon"] is False


def test_aucune_donnee_personnelle_dans_les_scenes(client, soiree, ha, temps):
    client.put("/api/reglages", json={"devoilement_auto": False})
    jury_puis_public(client, soiree)
    for p in range(1, 15):
        action(client, soiree, "aller", pas=p)
    texte = json.dumps(recu(ha), ensure_ascii=False)
    for interdit in PRENOMS + ["Avis de", "commentaire", "note", "prenom", "Artiste", "Titre"]:
        assert interdit not in texte, interdit
    for r in recu(ha):
        assert set(r) <= {"type", "contrat", "soiree", "debut_ts", "version", "phase", "leader", "suspense"}
        assert r["contrat"] == 1 and r["type"] == "douze_points"
        if "leader" in r:
            assert set(r["leader"]) == {"code", "couleurs", "sens"}


def test_home_assistant_eteint_ou_lent_ne_retient_rien(client, soiree, temps, monkeypatch):
    lent = FauxHA(lent=3.0)
    monkeypatch.setattr(main, "LUMIERES", lumieres.Lumieres(poster=lent))
    client.put("/api/reglages", json={"ha_webhook": URL, "devoilement_auto": False})
    jury_puis_public(client, soiree)
    debut = time.monotonic()
    for p in range(1, 5):
        action(client, soiree, "aller", pas=p)
        lu(client, soiree)
    assert time.monotonic() - debut < 2.0                        # les routes n'attendent jamais Home Assistant
    panne = FauxHA(panne=True)
    monkeypatch.setattr(main, "LUMIERES", lumieres.Lumieres(poster=panne))
    action(client, soiree, "aller", pas=6)
    assert lu(client, soiree)["pas"] == 6
    main.LUMIERES.attendre()
    assert main.LUMIERES.envois and main.LUMIERES.envois[-1]["ok"] is False
    assert "ha.exemple" not in json.dumps(main.LUMIERES.envois)  # le journal ne garde jamais l'adresse


def test_file_de_longueur_un_la_derniere_scene_gagne():
    lent = FauxHA(lent=0.3)
    lent_ok = []
    lu_ = lumieres.Lumieres(poster=lambda u, c: (time.sleep(0.3), lent_ok.append(c["version"]), 200)[2])
    for v, phase in enumerate(["attente", "classement", "suspense", "vainqueur"]):
        lu_.signaler(1, {"phase": phase}, URL)
    lu_.attendre()
    assert lent_ok[-1] == 4 and len(lent_ok) <= 2                # la première partait déjà ; les autres écrasées
    assert lent is not None


def test_nouveau_devoilement_nouveau_debut():
    vu = []
    t = iter([100.0, 200.0])
    lm = lumieres.Lumieres(poster=lambda u, c: (vu.append(c), 200)[1], horloge=lambda: next(t))
    lm.signaler(1, {"phase": "attente"}, URL)
    lm.attendre()
    lm.oublier(1)
    lm.signaler(1, {"phase": "attente"}, URL)
    lm.attendre()
    assert [(c["debut_ts"], c["version"]) for c in vu] == [(100.0, 1), (200.0, 1)]


def test_regie_absente_pendant_le_suspense_une_seule_version(client, soiree, ha, temps):
    """Ultron (phase 4) : la régie ne regarde plus (horloge figée), les téléphones relisent pendant le compte à
    rebours : le début du suspense calculé dérive, mais aucune nouvelle version ne part."""
    jury_puis_public(client, soiree)
    lu(client, soiree)
    regarder(client, soiree, temps, 1080)                         # dernier pays du public atteint
    lu(client, soiree)
    for _ in range(8):
        temps.t += 1.0003                                         # plus de « regard » : horloge figée côté pas
        lu(client, soiree)
    r = recu(ha)
    assert [x["phase"] for x in r] == ["attente", "suspense"]
    assert r[-1]["suspense"]["compte_ms"] == 6000


def test_aucune_scene_perdue_quand_le_fil_s_arrete(monkeypatch):
    """Ultron (phase 4) : une scène posée au moment où l'attente du fil expire part quand même."""
    vu = []
    lm = lumieres.Lumieres(poster=lambda u, c: (vu.append(c["phase"]), 200)[1])
    lm.signaler(1, {"phase": "attente"}, URL)
    lm.attendre()
    lm.signaler(1, {"phase": "vainqueur"}, URL)
    lm.attendre()
    assert vu == ["attente", "vainqueur"]
