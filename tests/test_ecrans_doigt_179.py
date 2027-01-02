"""1.79.2 (remarque du propriétaire : « au niveau des clics et du curseur ils sautent ») : le doigt du film des écrans des invités avance image
par image, touche ce qu'il montre, et reste sur le bouton du curseur."""
import pytest

from tests.conftest import connecter
from tests.test_ecrans import TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401
from tests.test_ecrans_essai_177 import FILMS, PC, ouvrir, rituel  # noqa: F401

# à chaque image, dans le cadre du téléphone : où est le doigt, s'il se voit, s'il appuie, et où est le bouton du curseur
RELEVE = """(() => { if (!location.hash.includes('film=')) return
  const r = (window.top.__DOIGT = { film: new URLSearchParams(location.hash.split('?')[1]).get('film'), images: [], clics: [] })
  const milieu = (e) => { const b = e.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2] }
  const voir = () => { const d = document.querySelector('.doigt-film'), c = document.querySelector('input.curseur')
    if (d) { const b = c?.getBoundingClientRect(); r.images.push({ t: performance.now(), p: milieu(d), vu: +getComputedStyle(d).opacity > 0.05, appuie: d.classList.contains('appuie'),
      c: b && [b.left, b.top + b.height / 2, b.width, +c.value] }) }
    requestAnimationFrame(voir) }
  requestAnimationFrame(voir)
  addEventListener('click', (e) => { const d = document.querySelector('.doigt-film'); if (!d) return
    const b = e.target.getBoundingClientRect(), p = milieu(d); r.clics.push({ dedans: p[0] >= b.left - 1 && p[0] <= b.right + 1 && p[1] >= b.top - 1 && p[1] <= b.bottom + 1, quoi: e.target.outerHTML.slice(0, 80), p, b: [b.left, b.top, b.right, b.bottom] }) }, true)
})()"""


@pytest.mark.parametrize("cle", FILMS)
def test_179_le_doigt_ne_saute_pas(serveur, navigateur, api, rituel, cle):  # noqa: F811
    e, p, aller = ouvrir(navigateur, serveur, PC, False)
    e.contexte.add_init_script(RELEVE)
    try:
        nom = next(o for o in p.locator("[data-montrer-ecran] option").all_inner_texts() if "Invité" in o and o.split("· ")[1] == NOMS[cle])
        p.get_by_role("button", name="Rester sur cet écran").click()
        aller(nom.split("· ")[1])
        p.wait_for_function("(c) => window.__DOIGT?.film === c && window.__DOIGT.images.length > 20", arg=cle, timeout=20000)
        p.evaluate("() => { window.__A = window.__DOIGT }")
        p.wait_for_function("() => window.__DOIGT !== window.__A", timeout=40000)          # le film est fini : il recommence
        r = p.evaluate("({ images: window.__A.images, clics: window.__A.clics })")
        im = r["images"]
        for a, b in zip(im, im[1:]):
            if a["vu"] and b["vu"]:
                pas = ((a["p"][0] - b["p"][0]) ** 2 + (a["p"][1] - b["p"][1]) ** 2) ** 0.5
                assert pas <= 32, (cle, a, b)          # au plus 24 ms de trajet par image, même quand la page traîne
        assert all(c["dedans"] for c in r["clics"]), r["clics"]
        assert len(r["clics"]) == CLICS[cle]
        if cle in ("noter", "commentaire"):
            tenus = [x for x in im if x["appuie"] and x["c"] and abs(x["p"][1] - x["c"][1]) < 30]
            assert len({x["c"][3] for x in tenus}) >= 12, "la note monte cran par cran"
            for x in tenus[2:]:
                if x["p"][0] < x["c"][0] + x["c"][2]:
                    assert abs(x["p"][1] - x["c"][1]) < 3, x
    finally:
        e.contexte.close()


NOMS = {"noter": "Invité : noter", "commentaire": "Invité : commenter", "paroles": "Invité : les paroles", "infos": "Invité : les infos", "decor": "Invité : les clins d'œil", "classement": "Invité : son classement",
        "envoyer": "Invité : envoyer", "jumeaux": "Invité : son jumeau de vote", "explorer": "Invité : explorer les notes"}
CLICS = {"noter": 2, "commentaire": 2, "paroles": 0, "infos": 1, "decor": 2, "classement": 2, "envoyer": 2, "jumeaux": 0, "explorer": 3}


ECOUTE = "addEventListener('message', (e) => { const m = e.data?.visite; if (m && 'habillage' in m) window.top.__HABILLAGE = m.habillage?.id ?? '' })"


@pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)), ids=["pc", "telephone"])
def test_179_le_decor_de_l_essai_se_choisit(serveur, navigateur, api, taille, tactile):  # noqa: F811
    """Demande du propriétaire du 01/01/2027 : l'habillage de « Essayer sur cet appareil » se choisit sur place, et l'appareil le retient."""
    connecter(api)
    voulu = next(v["habillage"] for x in api.get("/api/habillages").json()["lieux"] for v in x["volume"] if v["habillage"])
    avant = api.get("/api/habillages").json()["habillages"]
    e = Ecran(navigateur, taille, tactile=tactile)
    e.contexte.add_init_script(ECOUTE)
    p = e.page
    try:
        entrer(p, f"{serveur}/#/habillage?emission=demi2")
        bloc = p.locator("[data-decor-essai]")
        assert bloc.get_attribute("data-decor-essai") == "coeurs"
        p.locator("[data-changer-decor]").click()
        p.wait_for_timeout(600)
        e.verifier(f"179-decor-essai-{taille['width']}")
        p.locator(f"[data-habillage='{voulu}']").click()
        p.locator(f"[data-decor-essai='{voulu}']").wait_for()
        assert p.locator("[data-habillage]").count() == 0          # choisi : la grille se referme
        p.reload()
        p.locator(f"[data-decor-essai='{voulu}']").wait_for()
        p.locator("[data-essayer-ici]").click()
        p.locator("[data-montrer='accueil']").wait_for(timeout=15000)
        p.wait_for_function("(v) => window.__HABILLAGE === v", arg=voulu, timeout=15000)
        p.wait_for_timeout(3000)
        e.verifier(f"179-essai-decor-{taille['width']}")
        assert api.get("/api/habillages").json()["habillages"] == avant          # aucune soirée n'a changé
    finally:
        e.contexte.close()
