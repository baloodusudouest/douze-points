"""1.33.0, partie serveur (charte commune 0.17.0) : socle 0.17.1 (/health, changelog, état du dossier de données, même
origine), secrets jamais renvoyés (§ 3.9), Journal commun (reprise sans perte, lignes, annulation), fiches Connexion
et réglages du lien. Personnes inventées, aucun réseau."""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import __version__, main, maison
from app.config import Config
from tests.conftest import MOT_DE_PASSE, Soiree, connecter, faux_annuaire
from tests.journal_aide import lignes, phrases

COMMUN = "jeton-commun-de-test-0133"
CLE_ANNEAU = "cle-anneau-secrete-0133"
WEBHOOK = "http://ha.exemple:8123/api/webhook/secret-0133-abcd"
RACINE = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("MAISON_JETON", COMMUN)
    monkeypatch.setenv("ANNEAU_CLE", CLE_ANNEAU)
    monkeypatch.delenv("DOUZE_POINTS_HA_WEBHOOK", raising=False)
    monkeypatch.setattr(main, "ANNUAIRE", faux_annuaire([]))


def demarrer(dossier, **plus) -> TestClient:
    main.ETAT.clear()
    main.ETAT["reprise_synchrone"] = True
    main.ETAT["cfg"] = Config(password=MOT_DE_PASSE, data=dossier, static=dossier / "static", attente_connexion=False,
                              limite_invite=100000, **plus)
    c = TestClient(main.app)
    c.__enter__()
    connecter(c)
    return c


@pytest.fixture()
def appli(tmp_path):
    c = demarrer(tmp_path)
    yield c
    c.__exit__(None, None, None)
    main.ETAT.clear()


def test_sante_changelog_et_fichiers_communs(appli):
    h = appli.get("/health").json()
    assert h["version"] == __version__ and h["version_socle"] == maison.VERSION_SOCLE == "0.17.1"
    assert "fichiers_communs" in h
    r = appli.get("/api/changelog").json()
    assert r["version"] == __version__ and r["versions"]
    assert r["versions"][0]["version"] == __version__
    assert "<" not in json.dumps(r["versions"][0]["texte"]) or "Jamais essayé" in r["versions"][0]["texte"]


def test_le_dockerfile_copie_le_changelog_dans_l_image():
    assert "COPY CHANGELOG.md ./CHANGELOG.md" in (RACINE / "Dockerfile").read_text()


def test_etat_et_tuile_donnees(appli, monkeypatch):
    assert appli.get("/api/etat").json() == {"donnees_ecriture": True, "lecture_seule": False, "origine_lecture_seule": ""}
    monkeypatch.setattr(main, "_essai_ecriture", lambda d: "ecriture")
    with pytest.raises(OSError):
        main.verifier_donnees()
    assert appli.get("/api/etat").json()["donnees_ecriture"] is False
    a = appli.get("/api/a-traiter").json()
    assert a["donnees"] and a["total"] >= 1
    tuiles = {t["id"]: t for t in appli.get("/api/maison/a-traiter", headers={"Authorization": f"Bearer {CLE_ANNEAU}"}).json()["tuiles"]}
    assert tuiles["donnees"]["nombre"] == 1
    monkeypatch.setattr(main, "_essai_ecriture", lambda d: "ok")
    assert main.verifier_donnees() is True
    assert appli.get("/api/a-traiter").json()["donnees"] == []


def test_essai_d_ecriture_vrai_dossier_et_boucle_horaire(appli, tmp_path):
    assert main._essai_ecriture(tmp_path) == "ok" and not (tmp_path / ".essai-ecriture").exists()
    assert main._essai_ecriture(tmp_path / "absent") == "ecriture"
    t = {x["nom"]: x for x in appli.get("/health").json()["taches"]}["ecriture-du-dossier"]
    assert t["type"] == "reguliere" and t["periode_s"] == 3600


def test_ecriture_venue_d_un_autre_site_refusee_partout(appli):
    mauvais = {"Origin": "http://pirate.exemple", "Sec-Fetch-Site": "cross-site"}
    for methode, chemin, corps in (("put", "/api/reglages", {"pas_note": 1}), ("post", "/api/soirees", {"concours": "x", "annee": 2027, "emission": "f"}),
                                   ("post", "/api/restaurer", {"le": "2026-01-01"}), ("post", "/api/journal/1/annuler", None),
                                   ("post", "/api/services/carnet/verifier", None),
                                   ("post", "/api/maison/services/carnet/verifier", None)):      # la vraie route des fiches (D6)
        r = getattr(appli, methode)(chemin, headers=mauvais, **({"json": corps} if corps is not None else {}))
        assert r.status_code == 403, (chemin, r.status_code)
    assert appli.put("/api/reglages", json={"pas_note": 1}, headers={"Sec-Fetch-Site": "same-origin"}).status_code == 200
    assert appli.put("/api/reglages", json={"pas_note": 0.5}).status_code == 200            # sans en-tête : permis


def test_aucune_valeur_secrete_dans_les_reponses_get(tmp_path, monkeypatch):
    monkeypatch.setenv("MAISON_PASSWORD", MOT_DE_PASSE)
    c = demarrer(tmp_path)
    try:
        assert c.put("/api/reglages", json={"ha_webhook": WEBHOOK}).status_code == 200
        s = Soiree(c, n=3)
        secrets = [WEBHOOK, "ha.exemple", COMMUN, CLE_ANNEAU, MOT_DE_PASSE, "secret-0133-abcd"]
        chemins = ["/api/reglages", "/api/session", "/api/etat", "/api/changelog", "/api/journal", "/api/a-traiter",
                   "/api/soirees", f"/api/soirees/{s.id}", "/api/maison/services", "/health",
                   "/api/carnet/envois", "/api/configuration/export"]
        for ch in chemins:
            r = c.get(ch)
            if r.status_code >= 500:
                pytest.fail(f"{ch} : {r.status_code}")
            for v in secrets:
                assert v not in r.text, (ch, v[:8])
        assert c.get("/api/reglages").json()["reglages"]["ha_webhook"] == {"regle": True, "fin": WEBHOOK[-4:]}
    finally:
        c.__exit__(None, None, None)
        main.ETAT.clear()


def _ancienne_base(dossier: Path, lignes_: list[tuple]) -> None:
    from app import base
    with base.ouvrir(dossier) if hasattr(base, "ouvrir") else sqlite3.connect(base.fichier(dossier)) as cx:
        cx.executemany("INSERT INTO journal(id, date, action, cible, detail) VALUES (?,?,?,?,?)", lignes_)


def test_reprise_de_l_ancien_historique_sans_perte_sans_doublon_meme_apres_retour_arriere(tmp_path):
    c = demarrer(tmp_path)
    c.__exit__(None, None, None)
    from app import base
    cx = sqlite3.connect(base.fichier(tmp_path))
    cx.executemany("INSERT INTO journal(id, date, action, cible, detail) VALUES (?,?,?,?,?)",
                   [(1, "2026-12-01T20:00:00", "soiree_creee", "1", "{}"), (2, "2026-12-01T21:00:00", "reglage", "pas_note", "{}")])
    cx.commit()
    cx.close()
    c = demarrer(tmp_path)
    n1 = len(lignes(c))
    assert n1 >= 2
    c.__exit__(None, None, None)
    c = demarrer(tmp_path)                      # redémarrage : aucun doublon
    assert len(lignes(c)) == n1
    c.__exit__(None, None, None)
    # retour arrière : la base d'avant revient avec d'AUTRES lignes sous les mêmes numéros
    cx = sqlite3.connect(base.fichier(tmp_path))
    cx.execute("DELETE FROM journal")
    cx.executemany("INSERT INTO journal(id, date, action, cible, detail) VALUES (?,?,?,?,?)",
                   [(1, "2026-12-02T08:00:00", "soiree_creee", "2", "{}")])
    cx.commit()
    cx.close()
    c = demarrer(tmp_path)
    assert len(lignes(c)) == n1 + 1             # la nouvelle ligne est reprise, les anciennes restent
    c.__exit__(None, None, None)
    main.ETAT.clear()


def test_reglages_au_journal_annulables_seulement_si_inchanges(appli):
    appli.put("/api/reglages", json={"pas_note": 0.25})
    ligne = next(x for x in lignes(appli) if "Pas de la note" in x["phrase"])
    assert ligne["origine"] == "ecran" and ligne["annulable"]
    appli.put("/api/reglages", json={"pas_note": 1})
    r = appli.post(f"/api/journal/{ligne['id']}/annuler")
    assert r.status_code == 409                                # changé depuis : rien n'est remis
    assert appli.get("/api/reglages").json()["reglages"]["pas_note"] == 1.0
    derniere = next(x for x in lignes(appli) if x["annulable"] and "Pas de la note" in x["phrase"])
    assert appli.post(f"/api/journal/{derniere['id']}/annuler").status_code == 200
    assert appli.get("/api/reglages").json()["reglages"]["pas_note"] == 0.25


def test_le_secret_change_n_est_jamais_dans_le_journal_ni_annulable(appli):
    appli.put("/api/reglages", json={"ha_webhook": WEBHOOK})
    appli.put("/api/reglages", json={"ha_webhook": None})
    t = appli.get("/api/journal").text
    assert WEBHOOK not in t and "secret-0133" not in t
    ls = [x for x in lignes(appli) if "webhook" in x["phrase"].lower()]
    assert len(ls) == 2 and not any(x["annulable"] for x in ls)


def test_gestes_de_l_ecran_ecrits_au_journal_origine_ecran(appli):
    s = Soiree(appli, n=3)
    assert any("Finale de démonstration" in p for p in phrases(appli, "ecran"))
    # jamais de prénom d'invité dans le journal
    for p in ("Aglaé", "Barnabé", "Célestine", "Désiré"):
        assert p not in appli.get("/api/journal").text


def test_origine_automatique_hors_requete_et_ecran_dans_une_requete(appli):
    main._noter("essai", "Essai hors requête.")
    assert next(x for x in lignes(appli) if x["phrase"] == "Essai hors requête.")["origine"] == "automatique"


def test_une_panne_du_journal_n_empeche_aucun_geste(appli, monkeypatch):
    def casse(*a, **k):
        raise sqlite3.OperationalError("disque plein")
    monkeypatch.setattr(main.ETAT["journal"], "ecrire", casse)
    assert appli.put("/api/reglages", json={"pas_note": 0.25}).status_code == 200
    assert appli.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "finale"}).status_code in (200, 201)


def test_journal_absent_l_appli_demarre_quand_meme(tmp_path):
    (tmp_path / "journal.db").mkdir()               # un dossier à la place du fichier : l'ouverture échoue
    c = demarrer(tmp_path)
    try:
        assert c.get("/health").json()["ok"] is True
        assert c.put("/api/reglages", json={"pas_note": 0.25}).status_code == 200
        assert c.get("/api/journal").status_code == 503
    finally:
        c.__exit__(None, None, None)
        main.ETAT.clear()


def test_fiches_de_connexion_reglages_du_lien_et_geste_carnet(appli):
    fiches = {f["id"]: f for f in appli.get("/api/maison/services").json()["services"]}
    assert {"carnet", "immich", "home-assistant"} <= set(fiches)
    assert [g["id"] for g in fiches["carnet"]["gestes"]] == ["renvoyer"]
    cles = [x["cle"] for x in fiches["home-assistant"]["reglages"]]
    assert cles == ["ha_webhook", "lumieres_salon"]
    assert [x["cle"] for x in fiches["immich"]["reglages"]] == ["hymne_tag"]
    # une adresse n'apparaît dans aucune fiche
    assert "192.0.2" not in json.dumps(fiches) and "http://" not in json.dumps(fiches)


def test_aucun_prenom_reel_dans_le_depot_public():
    reels = re.compile(r"\b(" + "|".join(("Oc" + "éane", "Mick" + "aël", "Ana" + "ïs", "Viol" + "ène")) + r")\b", re.I)
    for d in ("app", "tests", "frontend/src", "docs"):
        for f in (RACINE / d).rglob("*"):
            if f.is_file() and f.suffix in {".py", ".svelte", ".js", ".md", ".ts"}:
                assert not reels.search(f.read_text(errors="ignore")), f


def test_reprise_en_fond_par_lots(tmp_path):
    import asyncio
    from app import base
    c = demarrer(tmp_path)
    cx = sqlite3.connect(base.fichier(tmp_path))
    cx.executemany("INSERT INTO journal(id, date, action, cible, detail) VALUES (?,?,?,?,?)",
                   [(i, "2026-12-01T20:00:00", "soiree_creee", "1", "{}") for i in range(1, 8)])
    cx.commit()
    cx.close()
    j = main.ETAT["journal"]
    avant = len(lignes(c))
    assert asyncio.run(main._reprendre_en_fond(j, lot=3)) == 7
    assert len(lignes(c)) == avant + 7
    assert asyncio.run(main._reprendre_en_fond(j, lot=3)) == 0          # aucun doublon
    c.__exit__(None, None, None)
    main.ETAT.clear()


def test_le_controle_des_boutons_refuse_un_bouton_nu_non_liste(tmp_path):
    """1.33 : BoutonNu n'est permis que dans les fichiers de tools/boutons_nus_permis.txt ; une ligne périmée échoue aussi."""
    import importlib.util
    from pathlib import Path
    racine = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("controle_boutons", racine / "tools/controle_boutons.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.controler(racine) == []
    src = tmp_path / "frontend/src/pages"
    src.mkdir(parents=True)
    (src / "Hote.svelte").write_text("<script>import BoutonNu from 'x'</script>\n<BoutonNu>Ok</BoutonNu>\n", encoding="utf-8")
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools/boutons_nus_permis.txt").write_text("pages/Disparu.svelte  # raison\n", encoding="utf-8")
    problemes = m.controler(tmp_path)
    assert any("Hote.svelte" in p and "BoutonNu" in p for p in problemes)
    assert any("Disparu.svelte" in p for p in problemes)


def test_annuler_le_devoilement_automatique_remet_l_horloge_comme_le_changement(appli):
    """D8 : annuler « Dévoilement automatique » depuis le Journal refait le même UPDATE de `pas_le` que le changement."""
    from app.base import base
    s = Soiree(appli, n=3)
    with base(main.cfg().data) as cx:
        cx.execute("UPDATE soiree SET etat='devoilement', pas_le=1.0 WHERE id=?", (s.id,))
    assert appli.put("/api/reglages", json={"devoilement_auto": False}).status_code == 200
    with base(main.cfg().data) as cx:
        assert cx.execute("SELECT pas_le FROM soiree WHERE id=?", (s.id,)).fetchone()[0] > 1000      # remise à maintenant
        cx.execute("UPDATE soiree SET pas_le=2.0 WHERE id=?", (s.id,))
    ligne = next(x for x in lignes(appli) if "Dévoilement automatique" in x["phrase"] and x["annulable"])
    assert appli.post(f"/api/journal/{ligne['id']}/annuler").status_code == 200
    assert appli.get("/api/reglages").json()["reglages"]["devoilement_auto"] is True
    with base(main.cfg().data) as cx:
        assert cx.execute("SELECT pas_le FROM soiree WHERE id=?", (s.id,)).fetchone()[0] > 1000


def test_retirer_un_concours_une_image_un_film_un_invite_est_note_au_journal(appli):
    s = Soiree(appli, n=3)
    nom = appli.post("/api/concours", json={"nom": "Concours de passage"}).json()
    cid = nom["id"] if isinstance(nom, dict) and "id" in nom else next(c["id"] for c in appli.get("/api/concours").json() if c["nom"] == "Concours de passage")
    assert appli.delete(f"/api/concours/{cid}").status_code == 200
    assert appli.delete(f"/api/soirees/{s.id}/image/logo").status_code == 200
    assert appli.delete(f"/api/soirees/{s.id}/ouverture/film").status_code == 200
    iid = appli.get("/api/invites").json()[0]["id"]
    assert appli.put(f"/api/invites/{iid}", json={"actif": False}).status_code == 200
    ph = phrases(appli)
    assert any("Concours de passage" in x and "retiré" in x for x in ph)
    assert any("Image « logo » retirée" in x for x in ph)
    assert any("Film de l'ouverture" in x and "retiré" in x for x in ph)
    assert "Un invité retiré de la liste (gardé dans les archives)." in ph
