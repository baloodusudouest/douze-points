"""1.77 à l'écran : « Essayer sur cet appareil » joue chaque moment jusqu'au bout de sa musique ou de sa section, puis le film des écrans des invités."""
import pytest

from tests.conftest import connecter
from tests.test_chanson_171 import video
from tests.test_ecrans import PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer, wav_long  # noqa: F401
from tests.test_ecrans_montrer_175 import ESPION

HYMNE = {"cesoir": 300, "titre": 1000, "impact": 2000, "montee": 3000, "competition": 4000, "drop": 5000, "finDefile": 17000, "cartes": 18000, "finCartes": 22000, "ensemble": 23000,
         "noir": 25000, "accord": 26000, "sting": 27000}
DEVOILEMENT = {"jury": 4000, "public": 8000, "revelation": 13000, "remontee": 20000, "victoire": 24000, "podium": 26000, "fin": 30000}
FILMS = ["noter", "commentaire", "paroles", "infos", "decor", "classement", "envoyer", "jumeaux", "explorer"]


@pytest.fixture()
def rituel(api, tmp_path):  # noqa: F811
    connecter(api)
    sons = {"attente": 8, "ouverture": 13, "hymne": 30, "devoilement": 34}
    for n, s in sons.items():
        assert api.put(f"/api/sons/{n}_demi1", content=wav_long(s)).status_code == 200
    for n in ("mode_emploi", "avant_devoilement"):
        assert api.put(f"/api/videos/{n}_demi1", content=video(tmp_path / f"{n}.webm", 3)).status_code == 200
    assert api.put("/api/reglages", json={"hymne_reperes_demi1": HYMNE, "devoilement_reperes_demi1": DEVOILEMENT}).status_code == 200
    yield
    for n in sons:
        api.delete(f"/api/sons/{n}_demi1")
    for n in ("mode_emploi", "avant_devoilement"):
        api.delete(f"/api/videos/{n}_demi1")
    api.put("/api/reglages", json={"hymne_reperes_demi1": "", "devoilement_reperes_demi1": "", "calages_a_refaire": "", "calages_musiques": ""})


def ouvrir(navigateur, serveur, taille, tactile):  # noqa: F811
    e = Ecran(navigateur, taille, tactile=tactile)
    e.contexte.add_init_script(ESPION)
    p = e.page
    entrer(p, f"{serveur}/#/habillage?emission=demi1")
    p.get_by_role("button", name="Essayer sur cet appareil").click()
    p.locator("[data-montrer='accueil']").wait_for(timeout=20000)
    choix = p.locator("[data-montrer-ecran]")
    return e, p, lambda nom: choix.select_option(label=next(o for o in choix.locator("option").all_inner_texts() if o.endswith(nom)))


def test_177_chaque_section_jusqu_au_bout(serveur, navigateur, api, rituel):  # noqa: F811
    e, p, aller = ouvrir(navigateur, serveur, PC, False)
    # l'écran montré, et depuis quand
    p.evaluate("""() => { window.__SUITE = []; setInterval(() => { const c = document.querySelector('[data-montrer]')?.dataset.montrer; if (c && window.__SUITE.at(-1)?.[0] !== c) window.__SUITE.push([c, performance.now()]) }, 50) }""")
    durees = lambda: (lambda s: {a[0]: (b[1] - a[1]) / 1000 for a, b in zip(s, s[1:])})(p.evaluate("window.__SUITE"))  # noqa: E731
    attendre = lambda cle, s: p.wait_for_function(f"window.__SUITE.some((x) => x[0] === '{cle}')", timeout=s * 1000)  # noqa: E731
    try:
        attendre("arrivee", 20)                                                          # la musique d'attente (8 s), entière
        aller("L'hymne : ce soir")
        attendre("attente", 60)                                                          # tout l'hymne s'enchaîne, puis la vidéo d'avant
        attendre("notre-pays", 60)                                                       # elle finit, et tout le dévoilement passe
        d = durees()
        for cle, voulu in (("hymne-titre", 5), ("hymne-defile", 12), ("hymne-invites", 6), ("hymne-ensemble", 2), ("stop", 4), ("jury", 4), ("public", 5), ("compte", 6), ("podium", 8)):
            assert abs(d[cle] - voulu) < 2, (cle, d)
        # la musique de l'hymne n'est lancée qu'une fois : aucun saut entre les sections
        lus = p.evaluate("window.__LUS")
        assert [x for x in lus if x[0] == 30] == [[30, 0]], lus
        e.verifier("177-essai-fin")
    finally:
        e.contexte.close()


@pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)), ids=["pc", "telephone"])
def test_177_le_film_des_invites(serveur, navigateur, api, rituel, taille, tactile):  # noqa: F811
    e, p, aller = ouvrir(navigateur, serveur, taille, tactile)
    ecrits = []
    p.on("request", lambda r: ecrits.append(r.url) if r.method != "GET" else None)
    try:
        aller("Invité : noter")
        for k, cle in enumerate(FILMS):
            p.locator(f"[data-film='{cle}']").wait_for(timeout=30000)
            tel = p.frame_locator("[data-film] iframe")
            if cle == "noter":
                tel.get_by_role("dialog").locator(".chiffre", has_text="17,5").first.wait_for(timeout=15000)
            elif cle == "commentaire":
                p.wait_for_function("document.querySelector('[data-film] iframe')?.contentDocument?.querySelector('textarea')?.value === 'Le refrain me reste en tête !'", timeout=15000)
            elif cle == "paroles":
                tel.get_by_text("Douze étoiles au-dessus de la mer").wait_for(timeout=15000)
            elif cle == "infos":
                tel.locator("[data-infos]").wait_for(timeout=15000)
            elif cle == "decor":
                tel.locator("[data-clins-feuille]").get_by_text("Les clins d'œil à repérer").wait_for(timeout=15000)
            elif cle == "classement":
                tel.locator("[data-liste-triee='passage']").wait_for(timeout=15000)
                tel.locator("[data-liste-triee='classement']").wait_for(timeout=15000)
                tel.get_by_text("Suivre mes notes").wait_for(timeout=20000)
            elif cle == "envoyer":
                tel.get_by_text("Vote envoyé, et brouillé").wait_for(timeout=15000)
            elif cle == "jumeaux":
                tel.get_by_text("jumeau de vote").first.wait_for(timeout=15000)
                tel.get_by_text("Le podium de la soirée").wait_for()
            else:
                tel.locator("[data-explorer='pays']").wait_for(timeout=15000)
                tel.locator("[data-explorer='invites']").wait_for(timeout=15000)
            p.wait_for_timeout(350)
            e.verifier(f"177-{cle}-{taille['width']}")
        assert ecrits == []
    finally:
        e.contexte.close()


def test_1821_un_extrait_ouvert_seul_ne_joue_que_le_sien(serveur, navigateur, api, rituel):  # noqa: F811
    """1.82.1 (demande du propriétaire du 01/01/2027) : « Avant le dévoilement » s'ouvrait avec la musique d'attente par-dessus."""
    e = Ecran(navigateur, PC)
    e.contexte.add_init_script(ESPION)
    p = e.page
    try:
        entrer(p, f"{serveur}/#/habillage?emission=demi1")
        for _ in range(2):
            p.locator("[data-lire=avant]").click()
            p.locator("[data-montrer=attente] video").wait_for(timeout=20000)
            p.locator("[data-montrer-rester]").click()
            p.wait_for_timeout(5000)
            assert p.evaluate("window.__LUS") == []          # la vidéo porte son propre son
            p.get_by_role("button", name="Fermer").click()
        # l'accueil quitté pendant qu'il se charge ne relance rien derrière l'écran suivant
        p.locator("[data-lire=attente]").click()
        p.locator("[data-montrer=accueil]").wait_for(timeout=20000)
        p.frame_locator("[data-montrer] iframe").locator("body").wait_for()
        p.locator("[data-montrer-ecran]").select_option(label=next(o for o in p.locator("[data-montrer-ecran] option").all_inner_texts() if o.endswith("Avant le dévoilement")))
        p.locator("[data-montrer-rester]").click()
        p.wait_for_timeout(600)
        n = len(p.evaluate("window.__LUS"))
        p.wait_for_timeout(5000)
        assert len(p.evaluate("window.__LUS")) == n
    finally:
        e.contexte.close()
