"""1.47 : « Revenir en arrière » (Dépannage) : étape précédente, ou préparation de la soirée ; rien de noté ne se perd."""
from app import main
from tests.conftest import PRENOMS, Soiree
from tests.test_deroule_146 import allumer, arriver, attendre, etat, geste, temps, tout_envoyer  # noqa: F401
from tests.test_tele_120 import lire


def base_de(s, requete):
    with main.lecture(main.cfg().data) as cx:
        return [tuple(r) for r in cx.execute(requete, (s.id,)).fetchall()]


NOTES = "SELECT n.participation_id, n.chanson_id, n.valeur FROM note n JOIN participation p ON p.id=n.participation_id WHERE p.soiree_id=? ORDER BY 1,2"


def test_pas_a_pas_jusqu_au_debut(client, temps):
    s = Soiree(client, n=3, ouvrir=False)
    allumer(s)
    assert etat(s)["precedente"] is None
    geste(s, "reculer", code=409)
    geste(s, "lancer")
    geste(s, "continuer")
    tout_envoyer(s)
    notes = base_de(s, NOTES)
    geste(s, "aller", cible="emission")
    lire(client, "pc")
    vus = []
    while etat(s)["precedente"]:
        d = geste(s, "reculer", vu=etat(s)["version"])
        vus.append((d["phase"], lire(client, "pc")["ecran"]))
    assert vus == [("ouverture", "accueil"), ("depart", "accueil"), ("mode_emploi", "accueil"), ("accueil", "accueil"), ("preparation", "preparation"),
                   ("programmation", "veille")]
    assert client.get(f"/api/soirees/{s.id}").json()["etat"] == "brouillon"
    assert notes and base_de(s, NOTES) == notes
    geste(s, "lancer")                                            # et elle repart
    geste(s, "continuer")
    assert etat(s)["arrives"] == 4


def test_accueil_attend_apres_un_retour(client, temps):
    s = Soiree(client, n=3, ouvrir=False)
    allumer(s)
    geste(s, "lancer")
    geste(s, "continuer")
    arriver(s, *PRENOMS)
    lire(client, "pc")
    geste(s, "passer")
    geste(s, "maintenant")
    assert etat(s)["phase"] == "ouverture"
    while etat(s)["phase"] != "accueil":
        geste(s, "reculer")
    attendre(s, temps, 60)
    assert etat(s)["phase"] == "accueil" and etat(s)["attendre"] is True      # le générique ne repart pas tout seul


def test_un_devoilement_annule_puis_refait(client, temps):
    s = Soiree(client, n=3, ouvrir=False)
    allumer(s)
    geste(s, "lancer")
    geste(s, "continuer")
    arriver(s, *PRENOMS[:3])
    geste(s, "aller", cible="emission")
    geste(s, "devoiler", sans=True)
    lire(client, "pc")
    geste(s, "partir")
    points = base_de(s, "SELECT * FROM points WHERE soiree_id=?")
    assert points and etat(s)["phase"] == "devoilement"
    vu = etat(s)["version"]
    d = geste(s, "reculer", vu=vu)
    assert d["phase"] == "emission" and not base_de(s, "SELECT * FROM points WHERE soiree_id=?")
    assert d["attendus"] == 4                                     # celui qui était écarté est revenu
    geste(s, "reculer", code=409, vu=vu)                          # deux appuis : un seul pas
    geste(s, "devoiler", sans=True)
    lire(client, "pc")
    geste(s, "partir")
    assert sorted(base_de(s, "SELECT * FROM points WHERE soiree_id=?")) == sorted(points)
    assert client.post(f"/api/soirees/{s.id}/terminer").status_code == 200
    assert etat(s)["phase"] == "jumeaux"
    geste(s, "fin")
    d = geste(s, "reculer")
    assert d["phase"] == "jumeaux" and lire(client, "pc")["ecran"] == "devoilement"
    d = geste(s, "reculer")                                       # rejouer le dévoilement
    assert d["phase"] == "preparation_devoilement" and lire(client, "pc")["ecran"] == "preparation"
    geste(s, "partir")
    assert etat(s)["phase"] == "devoilement"
    d = geste(s, "reculer", debut=True)
    assert d["phase"] == "programmation" and client.get(f"/api/soirees/{s.id}").json()["etat"] == "brouillon"


def test_cloturee_ne_revient_pas(client, temps):
    s = Soiree(client, n=3, ouvrir=False)
    geste(s, "lancer")
    with main.base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET etat='devoilee', cloturee_le='2026-12-25' WHERE id=?", (s.id,))
    assert etat(s)["precedente"] is None
    geste(s, "reculer", code=409)
    geste(s, "reculer", code=409, debut=True)
