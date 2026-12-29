"""1.51 : chaque édition joue toute la soirée sur la télé, avec 26 pays aux noms longs et 14 invités : aucune erreur, rien de coupé,
la remontée de l'édition, et l'hymne. Les temps sont ceux de « Cœurs » : ils viennent du serveur et ne passent pas par l'habillage."""
import copy
import json
import re
from pathlib import Path

import pytest

from tests.conftest import PRENOMS, Soiree, connecter
from tests.test_ecrans import FAUX_AUDIO, PC, TELEPHONE, Ecran, navigateur, serveur, supprimer_maintenu  # noqa: F401
from tests.test_ecrans_141 import COURTS, api, entrer, wav_long  # noqa: F401
from tests.test_ecrans_148 import MOMENTS, lisible
from tests.test_ecrans_hymne_128 import lieux, ouvrir_accueil, soiree_finale, wav_de_demo  # noqa: F401

EDITIONS = {"2027-burgas": ("houle", False), "2026-vienne": ("courbe", False), "2025-bale": ("cadres", True), "2024-malmo": ("colonne", True), "2023-liverpool": ("onde", True), "2022-turin": ("spirale", False),
            "2021-rotterdam": ("pistes", False), "2020-rotterdam": ("eventail", False), "2019-tel-aviv": ("pyramide", False), "2018-lisbonne": ("meduses", True), "2017-kyiv": ("collier", False),
            "2016-stockholm": ("pissenlit", False), "2015-vienne": ("pont", False), "2014-copenhague": ("diamant", False), "2013-malmo": ("vol", False), "2012-bakou": ("brasier", False), "2011-dusseldorf": ("battement", False), "2010-oslo": ("bulles", False)}
# un habillage collé prend le monde d'une édition avec ses couleurs et sa police (tests/donnees ; les styles fournis sont partis en 1.53)
MODELE = json.loads((Path(__file__).parent / "donnees" / "prismatique.json").read_text(encoding="utf-8"))
EDITIONS["colle"] = ("colonne", False)
# 1.59 : un habillage à photo sans 3D (panne) : les écrans habituels, posés sur la photo du lieu ; avec 3D : tests/test_ecrans_volume_159.py
EDITIONS["2024-malmo-photo"] = ("colonne", False)
PAYS = ["Suède", "Italie", "Ukraine", "Grèce", "Suisse", "Finlande", "Norvège", "Estonie", "Portugal", "Bosnie-Herzégovine", "Islande", "Malte", "Autriche",
        "Royaume-Uni", "Macédoine du Nord", "Azerbaïdjan", "Allemagne", "Pays-Bas", "Belgique", "Chypre", "Lituanie", "Lettonie", "Saint-Marin", "Serbie", "Croatie", "Tchéquie"]
AUTRES = ["Marie-Capucine", "Octave", "Philémon", "Anne-Bérengère", "Zoé", "Isidore", "Suzanne", "Barnabé", "Léonie", "Gustave"]          # inventés
COUPES = """(q) => [...document.querySelectorAll(q)].filter((x) => { const r = x.getBoundingClientRect(); return r.width && (x.scrollWidth > x.clientWidth + 2 && getComputedStyle(x).overflowX !== 'visible'
  || r.left < -2 || r.right > innerWidth + 2 || r.top < -2 || r.bottom > innerHeight + 2) }).map((x) => x.textContent.trim().slice(0, 30))"""


class Grande(Soiree):
    """26 pays et 14 invités ; le serveur sert aux deux éditions : un invité déjà connu est repris."""

    def __init__(self, client):
        self.c = client
        connecter(client)
        self.id = client.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "finale", "nom": "Finale de démonstration"}).json()["id"]
        texte = "\n".join(f"{x}\tArtiste {i}\tTitre {i}" for i, x in enumerate(PAYS))
        self.chansons = [c["id"] for c in client.put(f"/api/soirees/{self.id}/chansons", json={"texte": texte}).json()["chansons"]]
        connus = {i["prenom"]: i["id"] for i in client.get("/api/invites").json()}
        for x in (*PRENOMS, *AUTRES):
            if x not in connus:
                connus[x] = client.post("/api/invites", json={"prenom": x}).json()["id"]
        for x, i in connus.items():
            client.put(f"/api/invites/{i}", json={"jury": x in ("Aglaé", "Octave")})
        gens = client.put(f"/api/soirees/{self.id}/attendus", json={"invites": [connus[x] for x in (*PRENOMS, *AUTRES)]}).json()["participants"]
        self.part, self.tel = {g["prenom"]: g["id"] for g in gens}, {}
        self.jeton = client.get(f"/api/soirees/{self.id}").json()["jeton_invite"]


def porte(api, edition):
    """L'identifiant à donner à la soirée : l'édition, ou l'habillage collé, gardé la première fois."""
    if edition != "colle":
        return edition
    connecter(api)
    deja = [h["id"] for h in api.get("/api/habillages").json()["habillages"] if h["nom"] == "Prismatique"]
    return deja[0] if deja else api.post("/api/habillages", json={"texte": json.dumps(MODELE)}).json()["id"]


@pytest.mark.parametrize("edition", EDITIONS)
def test_toute_la_soiree(serveur, navigateur, api, edition):
    genre, vif = EDITIONS[edition]
    assert api.put("/api/sons/devoilement", content=wav_long(28)).status_code == 200
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"devoilement_reperes": COURTS, "ouverture_style": "hymne"}).status_code == 200
    s = Grande(api)
    # la soirée du test d'avant est encore à l'écran : « data-veille » ne se voyait que le temps de la première lecture
    assert api.post("/api/tele", json={"action": "afficher", "ecran": "veille"}).status_code == 200
    assert api.put(f"/api/soirees/{s.id}/habillage", json={"habillage": porte(api, edition)}).status_code == 200
    geste = lambda a, **k: api.post(f"/api/soirees/{s.id}/deroule", json={"action": a, **k})            # noqa: E731
    e = Ecran(navigateur, {"width": 1920, "height": 1080})
    e.contexte.add_init_script(FAUX_AUDIO + ("window.__DOUZE_POINTS_SPECTACLE = { sans: true };" if edition.endswith(("-photo", "-3d")) else ""))
    p, vue = e.page, lambda n: e.verifier(f"151-{edition}-{n}")                                       # noqa: E731
    clair = (lambda: p.wait_for_timeout(1300)) if vif else (lambda: lisible(p))                        # texte sombre à même les couleurs vives
    try:
        entrer(p, serveur + "/#/tele")
        p.locator("[data-allumer]").click()
        p.locator("[data-veille]").wait_for()
        assert geste("lancer").status_code == 200
        p.locator("[data-preparation-tele]").wait_for(timeout=6000)
        lisible(p)
        vue("01-se-prepare")
        assert geste("continuer").status_code == 200
        p.get_by_alt_text("QR code du lien des invités").wait_for(timeout=6000)
        p.locator("[data-case]").first.wait_for()               # l'écran a lu la salle : l'invité qui vient ensuite est une arrivée
        s.noter(PRENOMS[0], {1: 14})
        p.locator("[data-sachet]").wait_for(timeout=6000)
        for ms, n in ((1000, "03-sachets"), (2100, "04-ouverture"), (2100, "05-dos"), (2600, "06-carte")):
            p.wait_for_timeout(ms)
            vue(n)
        p.locator("[data-sachet]").wait_for(state="detached", timeout=9000)
        for x in (*PRENOMS[1:], *AUTRES[:4]):
            s.noter(x, {1: 12})
        p.locator("[data-sachet]").wait_for(timeout=9000)
        p.locator("[data-sachet]").wait_for(state="detached", timeout=40000)
        lisible(p)
        vue("08-accueil")
        for x in AUTRES[4:]:
            s.noter(x, {1: 12})
        # 1.58 : tout le monde est là : le mode d'emploi, puis le départ et le générique, puis l'émission
        p.get_by_role("region", name="Mode d'emploi").wait_for(timeout=60000)
        p.wait_for_timeout(2600)
        clair()
        vue("09-mode-d-emploi")
        assert geste("passer").status_code == 200
        p.locator("[data-depart]").wait_for(timeout=9000)
        lisible(p)
        vue("10-depart")
        assert geste("maintenant").status_code == 200
        p.locator("[data-ouverture]").first.wait_for(state="attached", timeout=40000)
        assert geste("passer").status_code == 200
        p.locator("[data-emission]").wait_for(timeout=6000)
        n = len(s.chansons)
        for k, x in enumerate((*PRENOMS, *AUTRES)):
            s.noter(x, {i: ((i * (k + 3)) % 41) / 2 for i in range(1, n + 1)}, commentaire="Avis inventé")
        assert all(s.envoyer(x).status_code == 200 for x in (*PRENOMS, *AUTRES))
        r = geste("devoiler")
        assert r.status_code == 200, r.text
        p.locator("[data-preparation-tele]").wait_for(timeout=9000)
        lisible(p)
        assert geste("partir").status_code == 200
        p.locator("[data-stop-vote]").wait_for(timeout=9000)
        p.wait_for_timeout(5200)
        vue("11-stop")
        p.get_by_text("Le jury a parlé").wait_for(timeout=20000)
        lisible(p)
        vue("12-jury")
        p.locator(".pays-public").wait_for(timeout=15000)
        lisible(p)
        vue("13-public")
        p.locator(".compte").first.wait_for(state="attached", timeout=60000)
        p.wait_for_timeout(2500)
        vue("14-compte")
        r = p.locator(f'[data-remontee="{genre}"]')
        r.wait_for(timeout=20000)
        p.locator("[data-remontee] .nombre").first.wait_for(timeout=10000)
        p.wait_for_timeout(700)
        assert p.evaluate(COUPES, "[data-remontee] p, [data-remontee] p span, [data-remontee] .valeur") == []
        vue("15-remontee")
        p.locator(".grande .vainqueur").wait_for(timeout=20000)                 # la victoire, la même pour tous
        p.wait_for_timeout(700)
        vue("16-vainqueur")
        p.locator(".fin-soiree .m1").wait_for(timeout=10000)
        p.wait_for_timeout(2200)
        assert p.evaluate(COUPES, ".fin-soiree .marche .pays") == []
        vue("17-podium")
        p.get_by_role("heading", name="Tout le monde debout !").wait_for(timeout=25000)
        p.wait_for_timeout(2500)
        clair()
        vue("18-debout")
        p.get_by_role("heading", name="Les jumeaux de vote").wait_for(timeout=15000)
        p.wait_for_timeout(4500)
        vue("19-jumeaux")
        assert p.evaluate(COUPES, ".cadre .noms, .cadre .tranche, .cadre .invite, .cadre h1") == []
        assert p.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--e-nuit')")                  # toujours l'habillage : aucun retour de secours
    finally:
        e.contexte.close()


@pytest.mark.parametrize("edition", EDITIONS)
def test_l_hymne(serveur, navigateur, api, lieux, edition):
    sid = soiree_finale(api)
    assert api.put(f"/api/soirees/{sid}/habillage", json={"habillage": porte(api, edition)}).status_code == 200
    assert api.put("/api/sons/hymne", content=wav_de_demo()).status_code == 200
    assert api.put("/api/reglages", json={"ouverture_style": "hymne"}).status_code == 200
    e = Ecran(navigateur, {"width": 1920, "height": 1080})
    e.contexte.add_init_script(FAUX_AUDIO + "\nwindow.quand = 'ce_soir'; window.__DOUZE_POINTS_HYMNE_FIGE = (d) => (" + MOMENTS + ")[window.quand]"
                                 + ("; window.__DOUZE_POINTS_SPECTACLE = { sans: true }" if edition.endswith(("-photo", "-3d")) else ""))
    p = e.page
    copie = "() => document.querySelector('[data-hymne]').toDataURL('image/jpeg', 0.5)"
    try:
        ouvrir_accueil(e, serveur, sid)
        p.locator('[data-hymne="21"]').wait_for(state="attached", timeout=30000)
        for k, nom in enumerate(re.findall(r"(\w+): d\.", MOMENTS)):
            p.evaluate("q => { window.quand = q }", nom)
            p.wait_for_timeout(500)
            un = p.evaluate(copie)
            p.wait_for_timeout(200)
            assert p.evaluate(copie) == un, nom                               # même temps, même image : le film est celui du direct
            e.verifier(f"151-{edition}-h{k:02}-{nom}")
    finally:
        e.contexte.close()
        api.put("/api/reglages", json={"ouverture_style": "terre"})
        api.delete("/api/sons/hymne")


def test_les_habillages_dans_les_reglages(serveur, navigateur, api):
    """Réglages › Habillages : voir, copier le texte, coller une réponse fausse puis bonne, garder, choisir, supprimer. PC et iPhone."""
    connecter(api)
    sid = api.post("/api/soirees", json={"concours": "Eurovision", "annee": 2027, "emission": "finale", "nom": "Soirée des habillages"}).json()["id"]
    for k, taille in enumerate((PC, TELEPHONE)):
        e = Ecran(navigateur, taille)
        p = e.page
        d = copy.deepcopy(MODELE)
        d["nom"] = f"Essai inventé {k}"
        d["ia"] = "Modèle Inventé 3"
        d["decor"].update(nom=("motif", "houle")[k], passage_forme="onde")
        faux = copy.deepcopy(d)
        faux["textes"]["texte"] = "#222222"
        try:
            entrer(p, serveur + "/#/reglages")
            bloc = p.locator("[data-habillages]")
            bloc.scroll_into_view_if_needed()
            bloc.locator("summary").click()
            bloc.get_by_role("button", name="Voir « 2027 Burgas » animé").click()
            p.frame_locator("[data-habillage-vu] iframe").locator("[data-controle] canvas").wait_for(timeout=15000)
            p.wait_for_timeout(2500)
            e.verifier(f"151-reglages-{k}-vu")
            bloc.locator("[data-habillage-vu]").get_by_role("button", name="Fermer").click()
            bloc.locator("[data-demande]").fill("Eurovision 2016 à Stockholm")
            with p.expect_response("**/api/habillages/prompt") as r:
                bloc.locator("[data-copier-prompt]").click()
            assert "Stockholm" in r.value.json()["prompt"]
            bloc.get_by_role("status").filter(has_text="Copié").or_(bloc.get_by_role("status").filter(has_text="Sélectionné")).wait_for()
            for texte, etat in ((json.dumps(faux), "mauvais"), ("Voici.\n```json\n" + json.dumps(d) + "\n```", "bon")):
                bloc.locator("[data-coller]").fill(texte)
                bloc.locator("[data-verifier]").click()
                bloc.locator(f'[data-controle="{etat}"]').wait_for()
                bloc.locator(f'[data-controle="{etat}"]').scroll_into_view_if_needed()
                p.wait_for_timeout(1500)
                e.verifier(f"151-reglages-{k}-{etat}")
            assert bloc.locator("[data-controle] [data-ia]").inner_text() == "Fait par Modèle Inventé 3."
            bloc.locator("[data-garder]").click()
            bloc.get_by_text(f"« {d['nom']} » est gardé").wait_for()
            ident = next(h["id"] for h in api.get("/api/habillages").json()["habillages"] if h["nom"] == d["nom"])
            assert api.put(f"/api/soirees/{sid}/habillage", json={"habillage": ident}).status_code == 200
            assert api.post(f"/api/soirees/{sid}/habillage/coeurs").status_code == 200
            p.reload()
            bloc.locator("summary").click()
            supprimer_maintenu(p, bloc.get_by_role("button", name="Supprimer").first)
            bloc.locator("ul[aria-label='Les tiens'] li", has_text=d["nom"]).wait_for(state="detached")
            assert ident not in [h["id"] for h in api.get("/api/habillages").json()["habillages"]]
            e.verifier(f"151-reglages-{k}-fin")
        finally:
            e.contexte.close()
    api.delete(f"/api/soirees/{sid}")


def test_essayer_puis_corriger(serveur, navigateur, api):
    """1.52 : coller, essayer dans une soirée test, demander un changement, essayer la version corrigée, garder. Et choisir l'habillage dans la soirée."""
    s = Grande(api)
    d = copy.deepcopy(MODELE)
    d["nom"] = "Essai du salon"
    for k, taille in enumerate((PC, TELEPHONE)):
        e = Ecran(navigateur, taille)
        p = e.page
        try:
            entrer(p, serveur + "/#/reglages")
            p.locator("[data-coller]").fill(json.dumps(d))
            p.locator("[data-verifier]").click()
            p.locator("[data-essayer]").click()
            p.locator('[data-essai-habillage="en-cours"]').wait_for(timeout=15000)
            assert "Essai du salon" in p.locator("[data-essai-habillage]").inner_text()
            p.wait_for_timeout(800)
            e.verifier(f"152-essai-{k}-debut")
            p.locator("[data-changements]").click()
            p.locator('[data-remarque="arrivee"]').fill("Un sachet plus doré")
            with p.expect_response("**/bilan") as r:
                p.locator("[data-copier-suite]").click()
            assert "Un sachet plus doré" in r.value.json()["prompt"]
            p.locator("[data-coller-suite]").fill('{"format": "douze-points-habillage"}')
            p.locator("[data-relancer]").click()
            p.locator("[data-refus]").wait_for()
            e.verifier(f"152-essai-{k}-refus")
            d2 = copy.deepcopy(d)
            d2["sachet"]["reflets"][0] = "#ffd700"
            p.locator("[data-coller-suite]").fill(json.dumps(d2))
            with p.expect_response("**/api/habillages/essayer") as r:
                p.locator("[data-relancer]").click()
            sid = r.value.json()["soiree"]
            p.locator("[data-changements]", has_text="Demander").wait_for(timeout=9000)
            # toute la soirée test est jouée : l'écran demande s'il plaît
            assert api.post(f"/api/soirees/{sid}/deroule", json={"action": "lancer"}).status_code == 200
            assert api.post(f"/api/soirees/{sid}/deroule", json={"action": "aller", "cible": "accueil"}).status_code == 200
            assert api.post(f"/api/soirees/{sid}/test/voter").status_code == 200
            assert api.post(f"/api/soirees/{sid}/devoiler", json={}).status_code == 200
            assert api.post(f"/api/soirees/{sid}/terminer", json={}).status_code == 200
            p.evaluate("location.reload()")
            p.locator('[data-essai-habillage="fini"]').wait_for(timeout=9000)
            e.verifier(f"152-essai-{k}-fini")
            p.locator("[data-valider-habillage]").click()
            p.locator("[data-essai-garde]").wait_for()
            e.verifier(f"152-essai-{k}-garde")
            # la vraie soirée : le choix, avec ses vignettes
            p.goto("about:blank")
            p.goto(serveur + f"/#/soiree/{s.id}")
            bloc = p.locator("[data-choix-habillage]")
            bloc.locator("[data-changer-habillage]").click()
            p.wait_for_timeout(2500)
            bloc.scroll_into_view_if_needed()
            p.evaluate("document.querySelector('[data-choix-habillage]').scrollIntoView()")
            p.wait_for_timeout(1500)
            e.verifier(f"152-choix-{k}")
            bloc.locator('[data-habillage="2016-stockholm"]').click()
            bloc.locator("[data-habillage-actuel]", has_text="2016 Stockholm").wait_for()
            assert api.get(f"/api/soirees/{s.id}").json()["habillage"]["id"] == "2016-stockholm"
            api.put(f"/api/soirees/{s.id}/habillage", json={"habillage": ""})
        finally:
            e.contexte.close()
