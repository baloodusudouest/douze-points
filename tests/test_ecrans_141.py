"""1.41 à l'écran : la musique du dévoilement mène la télé du « Stop voting » aux jumeaux (vrai AudioContext, vrai fichier),
et la page « Calage du dévoilement »."""
from __future__ import annotations

import json
import math
import struct

import httpx
import pytest

from tests.conftest import Soiree, connecter
from tests.test_ecrans import ouvrir_pave, MOT_DE_PASSE, PC, TELEPHONE, Ecran, navigateur, serveur, sons_demandes  # noqa: F401

TELE = {"width": 1920, "height": 1080}
COURTS = {"jury": 7500, "public": 10000, "revelation": 14000, "remontee": 20600, "victoire": 24600, "podium": 26600, "fin": 29600}


def wav_long(secondes: float) -> bytes:
    n = int(8000 * secondes)
    d = b"".join(struct.pack("<h", int(6000 * math.sin(2 * math.pi * 220 * i / 8000))) for i in range(n))
    return (b"RIFF" + struct.pack("<I", 36 + len(d)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 8000, 16000, 2, 16)
            + b"data" + struct.pack("<I", len(d)) + d)


@pytest.fixture()
def api(serveur):
    with httpx.Client(base_url=serveur, timeout=60) as c:
        connecter(c)
        yield c
        c.put("/api/reglages", json={"devoilement_reperes": ""})
        c.delete("/api/sons/devoilement")


def entrer(p, adresse):
    p.goto(adresse)
    p.get_by_label("Mot de passe").fill(MOT_DE_PASSE)
    p.get_by_role("button", name="Se connecter").click()


def test_141_la_musique_mene_la_tele(serveur, navigateur, api):
    assert api.put("/api/sons/devoilement", content=wav_long(28)).status_code == 200
    assert api.put("/api/reglages", json={"devoilement_reperes": COURTS}).status_code == 200
    s = Soiree(api, n=5)
    for i in api.get("/api/invites").json():
        api.put(f"/api/invites/{i['id']}", json={"jury": i["prenom"] == "Aglaé"})
    s.tout_le_monde()
    pc = Ecran(navigateur, TELE)
    pc.contexte.add_init_script("""window.__DOUZE_POINTS_SONS = []; window.__MUSIQUE = [];
      const o = AudioBufferSourceNode.prototype.start
      AudioBufferSourceNode.prototype.start = function (t, d) { if (this.buffer.duration > 25) window.__MUSIQUE.push(d); return o.call(this, t, d) }""")
    p = pc.page
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        p.wait_for_timeout(1500)
        assert api.post("/api/tele", json={"action": "devoiler", "soiree_id": s.id, "forcer": True}).status_code == 200
        stop = p.locator("[data-stop-vote]")
        stop.wait_for(timeout=6000)
        p.wait_for_timeout(6300)
        assert stop.inner_text().split() == "Europe, euh… LE SALON, Stop voting now! Les votes sont clos. Place aux points du jury.".split()
        pc.verifier("tele-141-stop-voting")
        p.get_by_role("list", name="Top 5 du jury").wait_for(timeout=5000)
        p.locator(".pays-public").first.wait_for(timeout=5000)
        p.get_by_role("timer", name="La révélation dans").first.wait_for(timeout=8000)
        p.locator(".grande .vainqueur").wait_for(timeout=15000)
        p.locator(".fin-soiree .m1").wait_for(timeout=5000)
        p.wait_for_timeout(1500)
        demandes = sons_demandes(p)
        assert demandes[-1] != "attente", demandes                           # 1.59.1 : le triomphe reste pendant le podium
        assert demandes.count("feutre") == 1, demandes                      # 1.42.1 : le trait et « euh… le salon »
        assert demandes.count("devoilement") == 1, demandes                 # une seule musique, jamais recalée
        assert demandes.count("cloche") >= 3                                # une par pays du public (pas le dernier)
        for ancien in ("jury", "point", "douze", "tambour", "depasse", "fanfare", "applaudissements"):
            assert ancien not in demandes, demandes
        assert p.evaluate("window.__MUSIQUE.length") == 1 and p.evaluate("window.__MUSIQUE[0]") < 4                # la position de départ ; une machine lente la lit plus tard
        p.get_by_role("heading", name="Les jumeaux de vote").wait_for(timeout=20000)
        assert sons_demandes(p)[-1] == "attente"                             # la musique d'attente a pris la suite
    finally:
        pc.contexte.close()


@pytest.mark.parametrize("taille, nom", [(PC, "pc"), (TELEPHONE, "tel")])
def test_141_calage_du_devoilement(serveur, navigateur, api, taille, nom):
    assert api.put("/api/sons/devoilement", content=wav_long(30)).status_code == 200
    e = Ecran(navigateur, taille)
    p = e.page
    try:
        entrer(p, serveur + "/#/habillage")
        p.locator("[data-onglet-emission='repli']").click()          # 1.75 : le calage s'ouvre depuis la ligne du dévoilement
        ouvrir_pave(p, "devoilement")
        p.locator("[data-caler='devoilement']").click()
        p.get_by_role("heading", name="Calage du dévoilement").wait_for()
        p.locator("#cal-jury").wait_for()
        p.wait_for_function("document.querySelector('#cal-public').value === '23.00'")
        assert p.locator(".piste .drapeau").count() == 8 and p.locator("#mesures").count() == 0
        assert p.locator("#cal-stop").is_disabled()
        p.locator("#cal-public").fill("21.50")
        p.locator("#cal-public").dispatch_event("change")
        e.verifier(f"{nom}-141-calage-devoilement")
        p.locator("[data-enregistrer-calage]").click()
        p.locator("[data-calage-message]").filter(has_text="prochain dévoilement").wait_for()
        lus = json.loads(api.get("/api/reglages").json()["reglages"]["devoilement_reperes"])
        assert lus["public"] == 21500 and lus["jury"] == 10000 and "stop" not in lus and "coups" not in lus
        p.locator("#cal-remontee").fill("123")                               # trop près de la révélation : refusé, et dit
        p.locator("#cal-remontee").dispatch_event("change")
        p.locator("[data-enregistrer-calage]").click()
        p.locator("[data-calage-message]").filter(has_text="6,5 s après la révélation").wait_for()
        p.reload()
        p.wait_for_function("document.querySelector('#cal-public')?.value === '21.50'")
        p.locator("#appli").click()
        p.locator("[data-calage-message]").filter(has_text="remis").wait_for()
        assert api.get("/api/reglages").json()["reglages"]["devoilement_reperes"] == ""
    finally:
        e.contexte.close()


@pytest.mark.parametrize("taille, nom", [(PC, "pc"), (TELEPHONE, "tel")])
def test_142_essayer_le_devoilement(serveur, navigateur, api, taille, nom):
    """Réglages › Dévoilement › « Essayer le dévoilement » : une soirée finie rejouée avec la musique, sans rien changer."""
    assert api.put("/api/sons/devoilement", content=wav_long(28)).status_code == 200
    assert api.put("/api/reglages", json={"devoilement_reperes": COURTS}).status_code == 200
    finies = [x["id"] for x in api.get("/api/soirees").json() if x["etat"] == "devoilee"]
    if not finies:                                                             # lancé seul : le serveur est commun aux tests
        s = Soiree(api, n=5)
        for i in api.get("/api/invites").json():
            api.put(f"/api/invites/{i['id']}", json={"jury": i["prenom"] == "Aglaé"})
        s.tout_le_monde()
        assert api.post(f"/api/soirees/{s.id}/devoiler", json={"forcer": True}).status_code == 200
        api.post(f"/api/soirees/{s.id}/terminer")
        finies = [s.id]
    e = Ecran(navigateur, taille)
    e.contexte.add_init_script("window.__DOUZE_POINTS_SONS = []")
    p = e.page
    try:
        entrer(p, serveur + "/#/habillage/decors")
        p.get_by_label("Soirée finie à rejouer").select_option(str(finies[0]))
        p.locator("[data-essayer-devoilement]").scroll_into_view_if_needed()
        e.verifier(f"{nom}-142-essai")
        p.locator("[data-essayer-devoilement]").click()
        if taille is TELEPHONE:
            p.set_viewport_size({"width": taille["height"], "height": taille["width"]})      # l'iPhone tourné en paysage
        p.locator("[data-stop-vote]").wait_for(timeout=8000)
        p.wait_for_timeout(1500)
        # 1.43, 1.44 : le fond que la Sync Box recopie (les cœurs) : rose pendant « Stop voting »
        point = """([x, y]) => { const c = document.querySelector('canvas[data-coeurs]'); return [...c.getContext('2d').getImageData(x, y, 1, 1).data] }"""
        bord = p.evaluate(point, [120, 4])
        assert bord[0] > 100 and bord[1] < bord[0] - 40 and bord[2] > 60, bord        # une onde le blanchit un peu
        assert not p.locator("[data-essai-lumieres] input").is_checked()
        e.verifier(f"{nom}-142-essai-stop")
        assert sons_demandes(p).count("devoilement") == 1
        p.get_by_text("Les points du jury : le top 5" if taille is TELEPHONE else "Le jury a parlé").wait_for(timeout=12000)
        p.wait_for_timeout(700)
        # 1.42.1 : en haut à gauche, la légende et le temps qui reste ne se chevauchent pas, ni avec les boutons
        boites = p.evaluate("""() => { const v = (e) => e.getBoundingClientRect()
          return [...document.querySelectorAll('[data-ligne-haut] > span, .nu-devoilement-commande, .classement .total')].map(v)
            .filter((b) => b.width > 0).map((b) => [b.left, b.top, b.right, b.bottom]) }""")
        assert len(boites) >= 6
        assert taille is not TELEPHONE or p.locator("[data-ligne-haut] [role=timer]").inner_text().startswith("Suite dans")
        for n, a in enumerate(boites):
            for b in boites[n + 1:]:
                assert a[2] <= b[0] + 0.5 or b[2] <= a[0] + 0.5 or a[3] <= b[1] + 0.5 or b[3] <= a[1] + 0.5, (a, b)
        e.verifier(f"{nom}-1421-jury")
        p.get_by_role("timer", name="La révélation dans").first.wait_for(timeout=20000, state="attached")
        p.get_by_role("button", name="Tout afficher").click()
        p.get_by_role("button", name="Voir les jumeaux de vote").wait_for(timeout=5000, state="attached")
        p.get_by_role("heading", name="Les jumeaux de vote").wait_for(timeout=20000)      # seul, au bout du podium
        p.get_by_role("button", name="Fermer").last.click()
        p.get_by_role("heading", name="Les jumeaux de vote").wait_for(state="detached")
        if taille is TELEPHONE:
            p.set_viewport_size(taille)
        p.locator("[data-essayer-devoilement]").wait_for()                                # de retour dans Réglages
        assert api.get(f"/api/soirees/{finies[0]}/devoilement").json()["etat"] == "devoilee"
    finally:
        e.contexte.close()


def test_143_les_lumieres_se_preparent_puis_le_depart(serveur, navigateur, api):
    """La case « Avec les lumières du salon » : l'écran d'attente, puis le départ même si Home Assistant ne répond pas."""
    assert api.put("/api/sons/devoilement", content=wav_long(28)).status_code == 200
    finie = next((x["id"] for x in api.get("/api/soirees").json() if x["etat"] == "devoilee"), None)
    if finie is None:
        pytest.skip("aucune soirée finie : ce test suit test_142")
    assert api.put("/api/reglages", json={"ha_webhook": "http://127.0.0.1:9/api/webhook/essai"}).status_code == 200
    e = Ecran(navigateur, PC)
    e.contexte.add_init_script("window.__DOUZE_POINTS_SONS = []")
    p = e.page
    try:
        entrer(p, serveur + "/#/habillage/decors")
        p.get_by_label("Soirée finie à rejouer").select_option(str(finie))
        p.locator("[data-essai-lumieres] input").check()
        p.locator("[data-essayer-devoilement]").click()
        p.locator("[data-preparation]").wait_for(timeout=8000)
        p.wait_for_timeout(1500)
        assert "devoilement" not in sons_demandes(p) and p.locator("[data-stop-vote]").count() == 0
        assert p.locator('[data-preparation] canvas[data-coeurs="attente"]').count() == 1    # 1.45 : les vagues de cœurs
        e.verifier("pc-143-preparation")
        p.locator("[data-stop-vote]").wait_for(timeout=12000)
        p.wait_for_timeout(800)
        assert sons_demandes(p).count("devoilement") == 1 and p.locator("[data-preparation]").count() == 0
        p.get_by_role("button", name="Fermer").click()
        p.locator("[data-essayer-devoilement]").wait_for()
    finally:
        e.contexte.close()
        api.put("/api/reglages", json={"ha_webhook": None})
