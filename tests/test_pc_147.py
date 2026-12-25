"""1.47 : le programme du PC (partie 3) : jeton, ordres numérotés et périssables, écran ouvert par un billet, second essai."""
import os
import re
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from app import auth, lumieres, main, pc
from tests.conftest import Soiree, connecter
from tests.test_deroule_146 import allumer, etat, geste, temps, tout_envoyer  # noqa: F401


@pytest.fixture()
def poste(client, monkeypatch):
    """Le programme installé : rend une fonction qui joue un tour du PC."""
    monkeypatch.setattr(main, "adresse", lambda: "http://exemple.local:8088")
    connecter(client)
    r = client.post("/api/pc/programme")
    assert r.status_code == 200 and "douze-points-pc.cmd" in r.headers["content-disposition"]
    cle = re.search(rb"\$Jeton = '([^']+)'", r.content)[1].decode()

    def tour(numero=0, etat="", code=200, cle=cle, **dit):
        r = client.post("/ha/pc", headers={"X-Jeton-PC": cle}, json={"version": pc.VERSION, "numero": numero, "etat": etat, **dit})
        assert r.status_code == code, r.text
        return r.json()
    tour.cle, tour.fichier = cle, r.content
    return tour


@pytest.fixture()
def salon(client, monkeypatch):
    ordres = []
    connecter(client)
    monkeypatch.setattr(main, "LUMIERES", lumieres.Lumieres(poster=lambda u, m: ordres.append(m) or 200))
    monkeypatch.setattr(main, "_en_fond", lambda f: f())
    assert client.put("/api/reglages", json={"ha_webhook": "http://ha.exemple/api/webhook/essai"}).status_code == 200

    def repondre(quoi, ok):
        m = [x for x in ordres if x["contrat"] == 3][-1]
        assert m["salon"] == quoi
        assert client.post("/ha/salon/" + m["retour"].rsplit("/", 1)[1], json={"ok": ok}).status_code == 200
    return repondre


def test_le_fichier(poste):
    texte = poste.fichier.decode()
    assert "@@" not in texte and "http://exemple.local:8088" in texte
    assert "\r\n" in texte and "\n" not in texte.replace("\r\n", "") and not texte.startswith("\ufeff")
    with main.lecture(main.cfg().data) as cx:                    # jamais le jeton dans la base
        assert poste.cle not in str(dict(cx.execute("SELECT * FROM pc").fetchone()))
    for mauvaise in ("http://x'; calc; '", "file:///x", "http://x$(y)"):
        with pytest.raises(ValueError):
            pc.programme(mauvaise, "x")


def test_la_porte(client, poste, temps):
    poste(cle="faux", code=404)
    poste(cle="", code=404)
    assert client.get("/api/pc").json()["present"] is False
    poste()
    assert client.get("/api/pc").json()["present"] is True
    client.post("/api/pc/programme")                             # un nouveau téléchargement remplace la clé
    poste(code=404)
    assert client.delete("/api/pc").json()["installe"] is False
    anonyme = TestClient(client.app)
    for r in (anonyme.get("/api/pc"), anonyme.post("/api/pc/programme"), anonyme.post("/api/pc/essai", json={"ordre": "couper"})):
        assert r.status_code == 401


def test_un_ordre_une_seule_fois_et_perissable(client, poste, temps):
    s = Soiree(client, n=3, ouvrir=False)
    assert poste() == {"numero": 0, "veille": False}
    geste(s, "lancer")
    o = poste()
    assert o["ordre"] == "recopier" and o["billet"] and o["veille"] is True
    assert etat(s)["pc"]["etat"] == "attente"
    assert poste(o["numero"], "en_cours")["numero"] == 0
    assert etat(s)["pc"]["etat"] == "en_cours"
    temps.t += 40
    assert etat(s)["pc"]["present"] is True                      # occupé, pas absent
    assert poste(o["numero"], "fait")["numero"] == 0 and etat(s)["pc"]["etat"] == "fait"
    assert poste(0)["numero"] == 0                               # programme relancé : l'ordre pris ne repart pas
    n = geste(s, "relancer")["pc"]
    assert n["etat"] == "attente"
    temps.t += pc.PEREMPTION_S + 1                               # PC réveillé trop tard
    assert poste()["numero"] == 0 and etat(s)["pc"]["etat"] == "perime"


def test_refus_essaie_encore_puis_coupe_a_l_emission(client, poste, salon, temps):
    s = Soiree(client, n=3, ouvrir=False)
    geste(s, "lancer")
    premier = poste()["numero"]
    poste(premier, "fait")
    salon("lancement", False)
    assert etat(s)["salon"]["etat"] == "attente"
    second = poste(premier, "fait")
    assert second["ordre"] == "recopier" and second["numero"] > premier
    poste(second["numero"], "fait")
    salon("lancement", False)                                    # deux essais, pas plus
    assert etat(s)["salon"]["etat"] == "refus" and poste(second["numero"], "fait")["numero"] == 0
    geste(s, "relancer")
    dernier = poste(second["numero"], "fait")["numero"]
    poste(dernier, "fait")
    allumer(s)
    salon("lancement", True)
    assert etat(s)["phase"] == "accueil"
    geste(s, "aller", cible="emission")
    geste(s, "tele")
    assert poste(dernier, "fait")["numero"] == 0                 # pas avant que l'émission soit à la télé
    salon("emission", True)
    o = poste(dernier, "fait")
    assert o["ordre"] == "couper" and "billet" not in o
    poste(o["numero"], "fait")
    tout_envoyer(s)
    geste(s, "devoiler")
    assert poste(o["numero"], "fait")["ordre"] == "recopier"
    geste(s, "annuler")
    assert poste(o["numero"], "fait")["numero"] == 0             # annulé avant d'être pris


def test_sans_pc_un_refus_reste_un_refus(client, salon, temps):
    s = Soiree(client, n=3, ouvrir=False)
    geste(s, "lancer")
    salon("lancement", False)
    assert etat(s)["salon"]["etat"] == "refus" and etat(s)["pc"]["installe"] is False


def test_essai_a_la_main(client, poste, temps):
    assert client.post("/api/pc/essai", json={"ordre": "recopier"}).status_code == 409
    poste(verrouille=True)
    assert client.get("/api/pc").json()["verrouille"] is True
    assert client.post("/api/pc/essai", json={"ordre": "format c:"}).status_code == 422
    assert client.post("/api/pc/essai", json={"ordre": "ecran"}).json()["etat"] == "attente"
    assert poste()["ordre"] == "ecran"


def test_la_session_de_l_ecran_ne_fait_que_l_ecran(client, poste, temps):
    s = Soiree(client, n=3, ouvrir=False)
    geste(s, "lancer")
    billet = poste()["billet"]
    ecran = TestClient(client.app, follow_redirects=False)
    assert ecran.get("/ha/pc/ecran/faux").status_code == 404
    r = ecran.get(f"/ha/pc/ecran/{billet}")
    assert r.status_code == 303 and r.headers["location"] == "/?ecran=auto#/tele"
    assert "httponly" in r.headers["set-cookie"].lower()
    assert TestClient(client.app).get(f"/ha/pc/ecran/{billet}").status_code == 404                    # usage unique
    assert ecran.get("/api/session").json() == {"connecte": True, "ecran": True, "version": main.__version__}
    assert ecran.post("/api/tele", json={"action": "allumer", "onglet": "kiosque"}).status_code == 200
    for bon in ("/api/tele", f"/api/soirees/{s.id}", f"/api/soirees/{s.id}/ouverture", "/api/sons"):
        assert ecran.get(bon).status_code == 200, bon
    for mauvais in ("/api/soirees", "/api/invites", "/api/pc", "/api/maison/a-traiter", f"/api/soirees/{s.id}/deroule"):
        assert ecran.get(mauvais).status_code == 401, mauvais
    assert ecran.post("/api/tele", json={"action": "afficher", "ecran": "veille"}).status_code == 403
    assert ecran.post(f"/api/soirees/{s.id}/deroule", json={"action": "continuer"}).status_code == 401
    assert ecran.put("/api/reglages", json={"sons": False}).status_code == 401
    # sa session ne se rejoue pas comme session de l'hôte
    jeton = ecran.cookies[auth.COOKIE_ECRAN]
    vole = TestClient(client.app, cookies={main.ETAT["sessions"].cookie: jeton, auth.COMMUN: jeton})
    assert vole.get("/api/soirees").status_code == 401
    main.ETAT["sessions"].generation += 1                        # « Se déconnecter » ferme aussi l'écran
    assert ecran.get("/api/tele").status_code == 401


PWSH = os.environ.get("PWSH") or shutil.which("pwsh")


@pytest.mark.skipif(not PWSH, reason="pas de PowerShell ici")
def test_le_programme_pour_de_vrai(poste, tmp_path):
    """Le vrai script, sous PowerShell ; seuls les gestes de Windows et le réseau sont remplacés."""
    texte = poste.fichier.decode().replace("$Demarrage = Join-Path ([Environment]::GetFolderPath('Startup'))", "$Demarrage = Join-Path '/tmp'")
    (tmp_path / "p.ps1").write_text("\ufeff" + texte, encoding="utf-8")
    (tmp_path / "essai.ps1").write_text("\ufeff" + r"""
$env:LOCALAPPDATA = $args[0]
[void](New-Item -ItemType Directory -Force (Join-Path $args[0] 'DouzePoints'))
. (Join-Path $args[0] 'p.ps1') -Essai
$gestes = [Collections.Generic.List[string]]::new(); $dits = [Collections.Generic.List[string]]::new()
$reponses = [Collections.Queue]::new()
function Verrouille { $global:verrou }
function Veille-Bloquee([bool]$oui) { $gestes.Add("veille $oui") }
function Ouvrir-Ecran([string]$b) { $gestes.Add("ecran $b") }
function Recopier { if ($global:casse) { throw 'fenêtre' }; $gestes.Add('recopier') }
function Couper { $gestes.Add('couper') }
function Appeler($c) { $dits.Add("$($c.numero)/$($c.etat)/$($c.detail)"); if ($c.etat -eq 'en_cours') { return @{ numero = 0 } }; ($reponses.Dequeue() | ConvertFrom-Json) }
$global:verrou = $false; $global:casse = $false
$m = @{ numero = 0; etat = ''; detail = ''; veille = $false }
'{"numero":0,"veille":false}', '{"numero":1796400060001,"ordre":"recopier","billet":"b1","veille":true}', '{"numero":1796400060001,"ordre":"recopier","billet":"b2","veille":true}',
'{"numero":1796400060002,"ordre":"recopier","billet":"b3","veille":true}', '{"numero":1796400060003,"ordre":"recopier","billet":"b4","veille":true}',
'{"numero":1796400060004,"ordre":"calc.exe","veille":true}', '{"numero":1796400060005,"ordre":"couper","veille":false}', '{"numero":0,"veille":false}' | ForEach-Object { $reponses.Enqueue($_) }
Un-Tour $m; Un-Tour $m; Un-Tour $m
$global:casse = $true; Un-Tour $m; $global:casse = $false
$global:verrou = $true; Un-Tour $m; $global:verrou = $false
Un-Tour $m; Un-Tour $m; Un-Tour $m
$gestes -join ';'
$dits -join ';'
""", encoding="utf-8")
    r = subprocess.run([PWSH, "-NoProfile", "-File", str(tmp_path / "essai.ps1"), str(tmp_path)], capture_output=True, text=True,
                       timeout=90, env={**os.environ, "DOTNET_SYSTEM_GLOBALIZATION_INVARIANT": "1"})
    lignes = r.stdout.strip().splitlines()
    assert len(lignes) == 2, r.stdout + r.stderr
    assert lignes[0] == "veille True;ecran b1;recopier;ecran b3;veille False;couper"
    n = 179640006000
    assert lignes[1].split(";") == [
        "0//", "0//", f"{n}1/en_cours/", f"{n}1/fait/", f"{n}1/fait/", f"{n}2/en_cours/", f"{n}2/echec/fenêtre",
        f"{n}3/echec/La session Windows est verrouillée.", f"{n}4/echec/Ordre inconnu : mets le programme à jour.",
        f"{n}5/en_cours/", f"{n}5/fait/"]
