"""1.83 à l'écran : le nouvel écran de note des invités (bande qui glisse, voisines, petit plus, chanson d'avant) et « Mon classement » (deux
ordres, poignée, envoi avec une note manquante). Personnes inventées."""
from __future__ import annotations

import pytest

from tests.conftest import PRENOMS, Soiree
from tests.test_ecrans import PC, TELEPHONE, Ecran, navigateur, serveur  # noqa: F401
from tests.test_ecrans_141 import api, entrer  # noqa: F401
from tests.test_ecrans_retours_172 import PETIT, telephone

BARRE = {"width": 390, "height": 664}          # un iPhone avec les barres de Safari
MINI = {"width": 320, "height": 568}
LONG = ("Je danse déjà dans le canapé. Le début est un peu lent, mais quand la batterie arrive tout le monde se lève. Les danseurs sont "
        "incroyables, et cette dernière note tenue m'a donné des frissons. Ma favorite pour l'instant !")


def doigt(page, points, tenir=0):
    """Un vrai glisser au doigt, par le protocole du navigateur."""
    c = page.context.new_cdp_session(page)
    dire = lambda quoi, p: c.send("Input.dispatchTouchEvent", {"type": quoi, "touchPoints": [{"x": p[0], "y": p[1]}] if p else []})      # noqa: E731
    dire("touchStart", points[0])
    for a, b in zip(points, points[1:]):
        for k in range(1, 13):
            dire("touchMove", (a[0] + (b[0] - a[0]) * k / 12, a[1] + (b[1] - a[1]) * k / 12))
            page.wait_for_timeout(16)
    page.wait_for_timeout(tenir or 120)
    dire("touchEnd", None)


def notes(s, moi):
    return {k: v["valeur"] for k, v in s.etat(moi)["moi"]["notes"].items()}


@pytest.mark.parametrize("taille", (PETIT, BARRE, TELEPHONE, MINI))
def test_noter_de_bout_en_bout(serveur, navigateur, api, taille):  # noqa: F811
    s, moi = Soiree(api, n=8), PRENOMS[0]
    s.noter(moi, {1: 15}, LONG)
    s.noter(moi, {2: 16.25, 3: 16.25, 4: 9}, "Quelle voix !")
    f = telephone(navigateur, serveur, s, moi, taille)
    t, nom = f.page, f"{taille['width']}x{taille['height']}"
    try:
        t.get_by_role("button", name="Pays 5 ").first.click()
        d = t.get_by_role("dialog", name="Noter Pays 5")
        d.wait_for()
        # aucune note proposée ; « Suivante » refuse, et le dit ; rien n'est écrit
        assert d.locator("[data-note]").inner_text() == "—"
        d.locator("[data-suite]").click()
        d.get_by_text("Note Pays 5 pour continuer").wait_for()
        assert str(s.chansons[4]) not in notes(s, moi) and t.get_by_text("Passer sans noter").count() == 0 and t.get_by_text("Retirer ma note").count() == 0
        t.wait_for_timeout(300)
        f.verifier(f"183-vide-{nom}")
        # la bande suit le doigt : un point vers la droite de la bande, c'est quatre quarts de 20 pixels
        b = d.locator(".fenetre").bounding_box()
        x, y = b["x"] + b["width"] / 2, b["y"] + 80
        doigt(t, [(x, y), (x - 86, y)], 200)
        t.wait_for_timeout(600)
        assert d.locator("[data-note]").inner_text() == "11"
        # l'échelle entière : tout de suite à 16,25 près, puis au quart de point
        b = d.locator(".apercu").bounding_box()
        t.touchscreen.tap(b["x"] + 18 + (b["width"] - 36) * 16 / 20, b["y"] + 15)
        t.wait_for_timeout(600)
        t.get_by_label("Note sur 20").fill("16")
        d.get_by_label("Un cran de plus").click()
        assert d.locator("[data-note]").inner_text() == "16,25"
        t.wait_for_timeout(600)
        assert d.locator("[data-place]").inner_text() == "3e de ta soirée, à égalité avec Pays 2 et Pays 3."
        # le petit plus, sur fond violet ; la note reste réglable dessous
        d.locator("[data-plus]").click()
        d.locator('[data-raison="voix"]').click()
        d.locator('[data-raison="scenique"]').click()
        assert "1re de ta soirée" in d.locator("[data-place]").inner_text() and "met devant" in d.locator("[data-place]").inner_text()
        t.wait_for_timeout(300)
        f.verifier(f"183-plus-{nom}")
        menu = d.locator("[data-menu-plus]")
        assert menu.evaluate("e => e.scrollHeight - e.clientHeight") <= 0, "le menu tient en entier"
        assert menu.bounding_box()["y"] + menu.bounding_box()["height"] <= d.locator("[data-bande]").bounding_box()["y"] + 1
        d.locator("[data-plus-bon]").click()
        with t.expect_response("**/api/envie"):
            d.locator("[data-envie]").click()
        d.get_by_text("Ajoutée à ta liste à télécharger").wait_for()
        d.get_by_label("Un mot sur cette chanson").fill("Ce piano, puis toute la salle qui s'allume.")
        t.wait_for_timeout(300)
        f.verifier(f"183-mot-{nom}")
        d.get_by_label("Un mot sur cette chanson").blur()
        t.wait_for_timeout(2400)
        # tout tient, et les boutons restent à l'écran
        bas = d.locator("[data-suite]").bounding_box()
        assert bas["y"] + bas["height"] <= taille["height"], bas
        assert d.evaluate("(n) => n.scrollHeight - n.clientHeight") <= 0
        petits = d.evaluate("(n) => [...n.querySelectorAll('button')].map((b) => [b.textContent.trim().slice(0, 20), b.getBoundingClientRect()]).filter(([, r]) => r.width && (r.width < 44 || r.height < 43.5)).map(([t, r]) => [t, r.width, r.height])")
        assert petits == [], petits
        f.verifier(f"183-note-{nom}")
        with t.expect_response("**/api/note"):
            d.locator("[data-suite]").click()
        n = s.etat(moi)["moi"]["notes"][str(s.chansons[4])]
        assert n["valeur"] == 16.25 and n["plus"] == ["scenique", "voix"] and n["commentaire"].startswith("Ce piano")
        # la chanson d'avant : on la relit, on corrige, on annule, on corrige pour de bon ; la note en cours n'est pas perdue
        d = t.get_by_role("dialog", name="Noter Pays 6")
        d.get_by_label("Un cran de plus").click()
        d.locator("[data-precedent]").click()
        r = t.locator("[data-revoir]")
        assert "16,25" in r.inner_text() and "Ce piano" in r.inner_text() and "voix" in r.inner_text()
        t.wait_for_timeout(300)
        f.verifier(f"183-revoir-{nom}")
        r.get_by_role("button", name="Corriger").click()
        r.get_by_label("Un cran de plus").click()
        r.locator("textarea").fill("Autre mot")
        t.wait_for_timeout(500)
        f.verifier(f"183-corriger-{nom}")
        r.get_by_role("button", name="Annuler").click()
        assert notes(s, moi)[str(s.chansons[4])] == 16.25
        d.locator("[data-precedent]").click()
        r.get_by_role("button", name="Corriger").click()
        r.get_by_label("Un cran de plus").click()
        with t.expect_response("**/api/note"):
            r.get_by_role("button", name="Enregistrer").click()
        n = s.etat(moi)["moi"]["notes"][str(s.chansons[4])]
        assert n["valeur"] == 16.5 and n["plus"] == ["scenique", "voix"] and n["commentaire"].startswith("Ce piano")
        assert d.locator("[data-note]").inner_text() == "10,25"
        # un mot sans note : gardé si l'on revient, jamais noté par mégarde
        d.locator("[data-suite]").click()
        d = t.get_by_role("dialog", name="Noter Pays 7")
        d.get_by_label("Un mot sur cette chanson").fill("À revoir")
        d.get_by_role("button", name="Retour à la liste").click()
        d.wait_for(state="detached")
        assert str(s.chansons[6]) not in notes(s, moi)
        t.locator("[data-ma-liste]").click()
        assert t.locator(".nu-invite-chanson").count() == 1
        t.locator("[data-ma-liste]").click()
        t.get_by_role("button", name="Pays 7 ").first.click()
        assert d.get_by_label("Un mot sur cette chanson").input_value() == "À revoir"
    finally:
        f.contexte.close()


@pytest.mark.parametrize("taille", (PETIT, TELEPHONE))
def test_le_classement_et_l_envoi(serveur, navigateur, api, taille):  # noqa: F811
    s, moi = Soiree(api, n=26), PRENOMS[0]
    s.noter(moi, {i: 20 - i * 0.25 for i in range(1, 26)}, "Correct.")          # il manque Pays 26
    f = telephone(navigateur, serveur, s, moi, taille)
    t, nom = f.page, taille["width"]
    ids = s.chansons
    ordre = lambda: [ids.index(x) + 1 for x in s.etat(moi)["moi"]["classement"]]                      # noqa: E731
    try:
        t.get_by_role("button", name="Mon classement").click()
        lignes = t.locator("li.rang")
        assert lignes.count() == 25 and "À noter" in t.locator("[data-sans-note]").inner_text()
        t.wait_for_timeout(300)
        f.verifier(f"183-classement-{nom}")
        # au doigt, par la poignée : la 3e passe première
        p = t.locator(f'[data-poignee="{ids[2]}"]').bounding_box()
        h = lignes.first.bounding_box()["height"]
        x, y = p["x"] + 20, p["y"] + 28
        with t.expect_response("**/api/classement"):
            doigt(t, [(x, y), (x, y - 2 * h - 4)])
        assert ordre()[:4] == [3, 1, 2, 4]
        # jusqu'en bas : la page défile sous le doigt
        p = t.locator(f'[data-poignee="{ids[2]}"]').bounding_box()
        y = p["y"] + 28
        with t.expect_response("**/api/classement", timeout=15000):
            doigt(t, [(x, y), (x, taille["height"] - 150)], 5000)
        assert ordre()[-1] == 3
        # au clavier aussi ; puis l'ordre des notes revient
        t.evaluate("scrollTo(0, 0)")
        with t.expect_response("**/api/classement"):
            t.locator(f'[data-poignee="{ids[1]}"]').press("ArrowUp")
        assert ordre()[:2] == [2, 1]
        # une note corrigée ne déplace que sa chanson
        t.locator(f'li.rang:has([data-poignee="{ids[9]}"]) .nu-rang-ligne').click()
        assert "Correct." in t.locator("[data-deplie]").inner_text()
        t.locator("[data-deplie]").get_by_role("button", name="Modifier le mot").click()
        r = t.locator("[data-revoir='corriger']")
        for _ in range(3):
            r.get_by_label("Un cran de plus").click()
        with t.expect_response("**/api/note"):
            r.get_by_role("button", name="Enregistrer").click()
        o = ordre()
        assert o[:2] == [2, 1] and o[-1] == 3 and o.index(10) < o.index(8), o
        with t.expect_response("**/api/classement"):
            t.get_by_role("button", name="Suivre mes notes").click()
        assert ordre()[:3] == [1, 2, 3] and s.etat(moi)["moi"]["classement_main"] is False
        # l'ordre du passage : numéros, points, rien à ranger
        t.locator('[data-tri="passage"]').click()
        assert t.locator("[data-poignee]").count() == 0 and "12" in t.locator("li.rang .donnes").first.inner_text()
        t.wait_for_timeout(200)
        f.verifier(f"183-passage-{nom}")
        # l'envoi prévient qu'il manque une note, et mène à la chanson
        t.get_by_role("button", name="Envoyer mon classement").click()
        a = t.get_by_role("alertdialog")
        assert "Il te manque une note" in a.inner_text() and "Pays 26" in a.inner_text() and "Non notée" in a.inner_text()
        f.verifier(f"183-manque-{nom}")
        a.locator("[data-noter-manquante]").click()
        t.get_by_role("dialog", name="Noter Pays 26").get_by_role("button", name="Retour à la liste").click()
        t.get_by_role("button", name="Envoyer mon classement").click()
        a.locator("[data-envoyer-quand-meme]").click()
        t.locator("[data-envoye]").wait_for()
        e = s.etat(moi)["moi"]
        assert e["etat"] == "envoye" and len(e["notes"]) == 25
        t.locator('[data-tri="classement"]').click()
        dernier = t.locator("[data-liste-triee] > li").last
        assert "Pays 26" in dernier.inner_text() and "Non notée" in dernier.inner_text() and t.locator("[data-poignee]").count() == 0
        dernier.scroll_into_view_if_needed()
        t.evaluate("scrollTo(0, document.body.scrollHeight)")
        t.wait_for_timeout(200)
        f.verifier(f"183-envoye-{nom}")
        assert dernier.bounding_box()["y"] + 50 <= t.locator("[data-envoye]").bounding_box()["y"], "la dernière ligne n'est pas cachée"
        # un vote parti ne change pas sans le rouvrir
        t.get_by_role("button", name="Chansons 25/26").click()
        t.get_by_role("button", name="Pays 1 ").first.click()
        t.get_by_label("Un cran de moins").click()
        r = t.get_by_role("alertdialog", name="Ton classement est envoyé")
        r.get_by_role("button", name="Le laisser comme ça").click()
        assert s.etat(moi)["moi"]["etat"] == "envoye" and t.locator("[data-note]").inner_text() == "19,75"
        t.get_by_label("Un cran de moins").click()
        with t.expect_response("**/api/modifier"):
            r.get_by_role("button", name="Rouvrir mon classement").click()
        t.get_by_label("Un cran de moins").click()
        t.get_by_text("19,5", exact=True).first.wait_for()
        with t.expect_response("**/api/note"):
            t.get_by_role("button", name="Retour à la liste").click()
        assert notes(s, moi)[str(ids[0])] == 19.5
    finally:
        f.contexte.close()


def test_le_vote_complet(serveur, navigateur, api):  # noqa: F811
    s, moi = Soiree(api, n=4), PRENOMS[0]
    s.noter(moi, {1: 12, 2: 18, 3: 9})
    f = telephone(navigateur, serveur, s, moi, TELEPHONE)
    t = f.page
    try:
        t.get_by_role("button", name="Pays 4 ").first.click()
        t.get_by_label("Un cran de plus").click()
        t.get_by_role("button", name="Voir mon classement").click()
        t.locator("li.rang").nth(3).wait_for()
        t.get_by_role("button", name="Envoyer mon classement").click()
        a = t.get_by_role("alertdialog")
        assert "Nos douze points vont à… Pays 2" in a.inner_text().replace("\xa0", " ")
        f.verifier("183-antenne")
        a.get_by_role("button", name="Envoyer mon classement").click()
        t.locator("[data-envoye]").wait_for()
        f.verifier("183-parti")
    finally:
        f.contexte.close()


# ---------------------------------------------------------------- les écrans d'avant, au choix dans les Réglages

@pytest.fixture()
def ecran(api):  # noqa: F811
    yield lambda cle: api.put("/api/reglages", json={"ecran_note": cle}).raise_for_status()
    api.put("/api/reglages", json={"ecran_note": "fusion"})


@pytest.mark.parametrize("cle", ("onglets", "historique"))
def test_les_ecrans_d_avant(serveur, navigateur, api, ecran, cle):  # noqa: F811
    s, moi = Soiree(api, n=5), PRENOMS[0]
    s.noter(moi, {1: 15, 2: 9}, "Quelle voix !")
    f = telephone(navigateur, serveur, s, moi, PETIT)
    t = f.page
    try:
        # un écran ouvert ne change pas sous les doigts ; le suivant, oui
        t.get_by_role("button", name="Pays 3 ").first.click()
        t.locator("[data-bande]").wait_for()
        ecran(cle)
        t.get_by_label("Un cran de plus").click()
        t.wait_for_timeout(3500)
        assert t.locator("[data-bande]").count() == 1 and t.locator("[data-note]").inner_text() == "10,25"
        t.get_by_role("button", name="Retour à la liste").click()
        t.wait_for_timeout(3500)
        t.get_by_role("button", name="Pays 4 ").first.click()
        d = t.get_by_role("dialog", name="Noter Pays 4")
        assert d.get_attribute("data-ecran-note") == cle and t.locator("[data-bande]").count() == 0
        assert d.locator("[data-plus]").count() == d.locator("[data-envie]").count() == (1 if cle == "onglets" else 0)
        # les règles d'alors : confirmer 10, passer sans noter, retirer sa note
        d.locator("[data-suite]").click()
        assert "Laisser 10 ? Confirmer" in d.locator("[data-suite]").inner_text()
        t.get_by_label("Note sur 20").fill("12.5")
        d.locator("textarea").fill("Un mot")
        t.wait_for_timeout(200)
        f.verifier(f"183-ancien-{cle}")
        bas = d.locator("[data-suite]").bounding_box()
        assert bas["y"] + bas["height"] <= PETIT["height"]
        with t.expect_response("**/api/note"):
            d.locator("[data-suite]").click()
        d = t.get_by_role("dialog", name="Noter Pays 5")
        d.get_by_role("button", name="Corriger la note de Pays 4").click()
        t.get_by_role("dialog", name="Noter Pays 4").get_by_role("button", name="Retirer ma note").click()
        t.get_by_role("button", name="Mon classement").click()
        lignes = t.locator("li.rang")
        assert lignes.count() == 3 and t.locator("[data-tri]").count() == (3 if cle == "onglets" else 0)
        t.get_by_role("button", name="Descendre Pays 1").click()
        t.get_by_role("button", name="Reclasser d'après mes notes").wait_for()
        assert [s.chansons.index(x) + 1 for x in s.etat(moi)["moi"]["classement"]] == [3, 1, 2]
        p = t.get_by_role("button", name="Glisser Pays 2").bounding_box()
        with t.expect_response("**/api/classement"):
            doigt(t, [(p["x"] + 20, p["y"] + 20), (p["x"] + 20, p["y"] + 20 - 146)])
        assert [s.chansons.index(x) + 1 for x in s.etat(moi)["moi"]["classement"]] == [2, 3, 1]
        t.wait_for_timeout(300)
        f.verifier(f"183-ancien-classement-{cle}")
        # l'avertissement d'une note manquante vaut pour tous les écrans
        t.get_by_role("button", name="Envoyer mon classement").click()
        t.locator("[data-envoyer-quand-meme]").click()
        t.locator("[data-envoye]").wait_for()
    finally:
        f.contexte.close()


@pytest.mark.parametrize("taille,tactile", ((PC, False), (TELEPHONE, True)))
def test_le_choix_dans_les_reglages(serveur, navigateur, api, ecran, taille, tactile):  # noqa: F811
    f = Ecran(navigateur, taille, tactile=tactile)
    p = f.page
    try:
        entrer(p, f"{serveur}/#/reglages")
        choix = p.locator("[data-ecrans-note]")
        choix.wait_for(state="attached")
        if not choix.is_visible():
            p.get_by_role("button", name="Tout déplier").click()
        choix.scroll_into_view_if_needed()
        p.wait_for_function("[...document.querySelectorAll('[data-ecrans-note] img')].every((i) => i.naturalWidth > 0)")
        assert choix.locator("input:checked").get_attribute("value") == "fusion"
        with p.expect_response("**/api/reglages"):
            choix.locator('input[value="historique"]').check()
        assert api.get("/api/reglages").json()["reglages"]["ecran_note"] == "historique"
        p.wait_for_timeout(200)
        f.verifier(f"183-reglages-{taille['width']}")
    finally:
        f.contexte.close()
