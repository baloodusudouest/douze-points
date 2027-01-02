"""1.66 (remarque du propriétaire du 29/12/2026) : sur iPhone, un long titre de chanson élargissait la liste et la page des invités
débordait ; le cadre et la liste n'avaient plus le même bord. Tout s'aligne maintenant, à gauche comme à droite."""
import io

from PIL import Image

from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import CAPTURES, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api  # noqa: F401
from tests.test_ecrans_arrivees_161 import Reprise


def test_memes_bords_sur_la_page_des_invites(serveur, navigateur, api):  # noqa: F811
    s = Soiree(Reprise(api), n=3, ouvrir=False)
    s.c = api
    long = "Une chanson au titre vraiment interminable, chantée par un groupe au nom plus long encore"
    texte = "\n".join(f"{p}\t{long} {i}\t{long}" for i, p in enumerate(("Suède", "Italie", "France")))
    assert api.put(f"/api/soirees/{s.id}/chansons", json={"texte": texte}).status_code == 200
    t = io.BytesIO()
    Image.new("RGB", (900, 500), (160, 30, 160)).save(t, "PNG")
    assert api.put(f"/api/soirees/{s.id}/image/banniere", content=t.getvalue()).status_code == 200
    assert api.post(f"/api/soirees/{s.id}/ouvrir").status_code == 200
    e = Ecran(navigateur, TELEPHONE, tactile=True)
    p = e.page
    try:
        p.goto(f"{serveur}/invite/{s.jeton}")
        p.get_by_role("button", name=PRENOMS[0]).click()
        p.locator('[data-source=album]').click()
        p.get_by_role("button", name="C'est moi").click()
        cadre, lignes = p.get_by_text("Note chaque chanson sur 20"), p.locator("main ol > li")
        cadre.wait_for()
        assert "compte. Comme au concours" in cadre.inner_text()
        b = [cadre.bounding_box(), *(lignes.nth(i).bounding_box() for i in range(3)), p.locator("main header").bounding_box(), p.locator("[data-banniere]").bounding_box()]
        assert len({round(x["x"]) for x in b}) == 1 and len({round(x["x"] + x["width"]) for x in b}) == 1, b
        assert round(b[0]["x"]) == round(TELEPHONE["width"] - b[0]["x"] - b[0]["width"])                       # même marge des deux côtés
        assert cadre.evaluate("e => getComputedStyle(e).textAlign") == "justify"
        e.verifier("166-bords-invite")
    finally:
        e.contexte.close()
        api.delete(f"/api/soirees/{s.id}")


# tout ce qui se voit et sort de l'écran, sauf dans un bloc qui défile ou coupe exprès
DEHORS = """() => { const W = %d, sortie = [];
  for (const e of document.body.querySelectorAll('*')) { const r = e.getBoundingClientRect(); if (r.width < 2 || r.height < 2 || getComputedStyle(e).visibility === 'hidden') continue
    if (r.right <= W + 1 && r.left >= -1) continue
    let p = e.parentElement, coupe = false; while (p && p !== document.body) { if (getComputedStyle(p).overflowX !== 'visible' && p.getAttribute('role') !== 'dialog') { coupe = true; break } p = p.parentElement }
    if (!coupe && getComputedStyle(e).position !== 'fixed') sortie.push(`${e.tagName}.${String(e.className).slice(0, 60)} ${Math.round(r.left)}-${Math.round(r.right)} « ${e.textContent.trim().slice(0, 40)} »`) }
  return sortie.slice(0, 6) }""" % TELEPHONE["width"]


def test_tous_les_ecrans_des_invites(serveur, navigateur, api):  # noqa: F811
    """Demande du propriétaire : les autres écrans aussi. Des noms et des titres très longs, chaque écran, chaque onglet."""
    s = Soiree(Reprise(api), n=3, ouvrir=False)
    s.c = api
    long, mur = "Une chanson au titre vraiment interminable, chantée par un groupe au nom plus long encore", "Donaudampfschifffahrtsgesellschaftskapitaen"
    pays = ("Bosnie-Herzégovine", "Macédoine du Nord", "Royaume-Uni", "France", "Italie", "Suède", "Azerbaïdjan", "Tchéquie", "Islande", "Norvège", "Finlande", "Pologne")
    r = api.put(f"/api/soirees/{s.id}/chansons", json={"texte": "\n".join(f"{p}\t{long} {i}\t{mur}{mur}" for i, p in enumerate(pays))})
    s.chansons = [c["id"] for c in r.json()["chansons"]]
    assert api.put(f"/api/soirees/{s.id}/habillage", json={"habillage": "2014-copenhague"}).status_code == 200
    assert api.post(f"/api/soirees/{s.id}/ouvrir").status_code == 200
    e = Ecran(navigateur, TELEPHONE, tactile=True)
    p, rates = e.page, []

    def voir(nom):
        p.wait_for_timeout(500)
        d = p.evaluate(DEHORS)
        large = p.evaluate("document.scrollingElement.scrollWidth")
        if d or large > TELEPHONE["width"]:
            rates.append((nom, large, d))
        if CAPTURES:
            p.screenshot(path=f"{CAPTURES}/166-tous-{nom}.png")
    try:
        p.goto(f"{serveur}/invite/{s.jeton}")
        p.get_by_role("button", name=PRENOMS[0]).wait_for()
        voir("01-qui-es-tu")
        p.get_by_role("button", name=PRENOMS[0]).click()
        voir("02-photo-de-la-carte")
        p.locator("[data-source=album]").click()
        p.get_by_role("button", name="C'est moi").click()
        p.locator("main > ol > li").first.wait_for()
        voir("03-chansons")
        p.locator(".nu-clins-icone").click()
        p.locator(".feuille-clins").wait_for()
        voir("04-decor")
        p.keyboard.press("Escape")
        p.locator("main ol > li button").first.click(force=True)
        p.get_by_role("dialog").wait_for()
        voir("05-noter")
        p.keyboard.press("Escape")
        tel = {"X-Telephone": p.evaluate("k => localStorage.getItem(k)", f"douze-points:{s.jeton}")}
        for i, c in enumerate(s.chansons[:-1]):
            assert api.put(s.url("note"), headers=tel, json={"chanson_id": c, "valeur": 20 - i, "commentaire": f"{mur} {long} {mur}"}).status_code == 200
        p.reload()
        p.locator("main > ol > li").first.wait_for()
        voir("06-chansons-notees")
        p.locator("main ol > li button").nth(5).click()
        p.get_by_role("dialog").wait_for()
        voir("07-noter-entre-deux")
        p.locator("[data-voisine] >> nth=1").click()          # 1.83 : la feuille d'une chanson, puis sa correction ; le petit plus
        voir("07-revoir")
        p.locator("[data-revoir]").get_by_role("button", name="Corriger").click()
        voir("07-corriger")
        p.get_by_role("button", name="Annuler").click()
        p.locator("[data-plus]").click()
        voir("07-petit-plus")
        p.reload()
        p.get_by_role("button", name="Mon classement").click()
        voir("08-classement")
        p.locator(".nu-rang-ligne").first.click()
        voir("09-commentaire")
        p.locator('[data-tri="passage"]').click()
        voir("09-passage")
        for cle in ("onglets", "historique"):          # 1.83 : les écrans d'avant, au choix
            assert api.put("/api/reglages", json={"ecran_note": cle}).status_code == 200
            p.reload()
            p.locator("main ol > li button").nth(5).click()
            p.get_by_role("dialog").wait_for()
            voir(f"09-{cle}-noter")
            p.reload()
            p.get_by_role("button", name="Mon classement").click()
            voir(f"09-{cle}-classement")
        assert api.put("/api/reglages", json={"ecran_note": "fusion"}).status_code == 200
        p.reload()
        p.get_by_role("button", name="Mon classement").click()
        p.get_by_role("button", name="Envoyer mon classement").click()
        voir("10-confirmer")
        p.reload()
        p.get_by_role("button", name="Les invités").click()
        voir("11-invites")
        assert api.post(s.url("envoyer"), headers=tel).status_code == 200
        p.reload()
        p.locator("main > ol > li").first.wait_for()
        voir("12-envoye")
        for k, x in enumerate(PRENOMS[1:]):
            s.noter(x, {i: ((i * (k + 3)) % 41) / 2 for i in range(1, len(pays) + 1)}, commentaire=f"{mur} {long}")
            s.envoyer(x)
        assert api.post(f"/api/soirees/{s.id}/devoiler", json={"forcer": True}).status_code == 200
        p.reload()
        voir("13-devoilement")
        assert api.post(f"/api/soirees/{s.id}/terminer").status_code == 200
        p.reload()
        p.wait_for_timeout(1500)
        passer = p.get_by_role("button", name="Passer l'ouverture")
        if passer.count():
            passer.click()
        p.get_by_role("heading", name="Le podium de la soirée").wait_for()
        voir("14-resultats")
        l = p.evaluate("[...document.querySelectorAll('.grille.compact > *')].map(e => Math.round(e.getBoundingClientRect().width))")
        assert l and max(l) - min(l) <= 1, l                                     # les colonnes d'« Écarts et affinités » sont égales
        assert p.evaluate("[...document.querySelectorAll('.grille.compact > *')].every(e => e.scrollWidth <= e.clientWidth + 1)")
        p.evaluate("scrollTo(0, document.body.scrollHeight)")
        voir("15-resultats-bas")
        for k, b in enumerate(p.locator("nav button").all()):
            b.click()
            voir(f"16-explorer-{k}")
        assert rates == [], "\n".join(map(str, rates))
    finally:
        e.contexte.close()
        api.delete(f"/api/soirees/{s.id}")
